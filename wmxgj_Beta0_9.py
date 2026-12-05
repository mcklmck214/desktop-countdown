#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
无名小工具  Beta 0.9
Python 3.8+ + tkinter + pystray + Pillow
"""

print("请勿关闭这个窗口(^_^)")      #这行代码在以py文件的方式运行时显示

import os
import sys
import threading
import queue
import shutil
import uuid
from datetime import datetime
import tkinter as tk
from tkinter import messagebox, filedialog

import config
import dialogs
from config import (
    APP_VERSION, UI_FONT, BG_DARK, BG_PANEL, FG_MAIN, FG_SUB, ACCENT,
    OVERDUE, TRANSPARENT_KEY, GLASS_EDGE, BTN_HOVER, default_color_for,
    FONT_SIZE_MIN, FONT_SIZE_MAX, FONT_SIZE_DEFAULT,
    CLOCK_SIZE_MIN, CLOCK_SIZE_MAX, CLOCK_SIZE_DEFAULT,
    LOCK_MARKS, SNAP_DISTANCE, ALPHA_MIN, ALPHA_DEFAULT,
    LOCK_FADE_MIN, LOCK_FADE_DEFAULT,
    TASK_CHECK_FIRST_MS, TASK_CHECK_MS,
)
from i18n import LanguageManager
from dialogs import (
    NameItemDialog, TimeItemDialog, AddItemDialog, SettingsWindow,
    AboutWindow, TextSettingsWindow, GuideWindow, ToolboxWindow,
)
from utils import (
    app_dir, resource_dir, today, item_remaining,
    enable_dpi_awareness, enable_dwm_shadow, enable_rounded_corners,
    clamp_to_work_area, work_area_for, setup_logging, set_click_through,
    list_running_processes, shutdown_logging, get_log_path,
    LOG,
)
from storage import (
    load_config, save_config, get_config_path, get_save_dir,
    migrate_legacy_config, get_log_dir,
    acquire_instance_lock, release_instance_lock,
)

try:
    import pystray
    from PIL import Image, ImageDraw
    HAS_TRAY = True
except ImportError:
    HAS_TRAY = False
    pystray = None
    Image = None
    ImageDraw = None


# --------------------------------------------------------------------------- #
# 界面辅助
# --------------------------------------------------------------------------- #
def _sink_key(item):
    """排序键：剩余天数升序，已过期沉底（越早过期越靠后）。"""
    try:
        r = item_remaining(item)
    except Exception:
        return (2, 0)
    if r >= 0:
        return (0, r)
    return (1, -r)




# --------------------------------------------------------------------------- #
# 主应用
# --------------------------------------------------------------------------- #
class CountdownApp:
    def __init__(self):
        # 存档文件不存在即视为第一次启动
        self._first_launch = not os.path.exists(get_config_path())
        self.cfg = load_config()
        # Beta 0.9：主题色板必须在创建任何控件之前应用
        config.apply_theme(self.cfg.get("theme", "dark"))
        self._sync_theme_globals()
        self._lang_mgr = LanguageManager.instance(self.cfg.get("language", "zh"))
        self._hidden = bool(self.cfg.get("hidden", False))
        self._auto_hidden = False  # Beta 0.6：标记是否由自动隐藏机制隐藏
        # Beta 0.9：任务系统状态（多规则；条目级隐藏/锁定为运行时状态）
        self._task_runtime = {}
        self._task_hidden_items = set()
        self._task_locked_items = set()
        self._drag_anchor = None
        self.settings_win = None
        self.about_win = None
        self.text_settings_win = None
        self.guide_win = None
        self.toolbox_win = None
        self.right_menu = None
        self.tray_icon = None
        self._tray_queue = queue.Queue()
        self.row_name_labels = []
        self.row_days_labels = []
        self._purge_prompting = False
        self._purge_declined = set()

        self.root = tk.Tk()
        # 字体按平台可用性动态探测；高分屏按实际 DPI 校正 Tk 缩放
        global UI_FONT
        UI_FONT = config.set_ui_font(self.root)
        dialogs.UI_FONT = UI_FONT  # 弹窗模块同步运行时字体
        try:
            self.root.tk.call("tk", "scaling", self.root.winfo_fpixels("1i") / 72.0)
        except tk.TclError:
            pass
        self.root.title(self._lang_mgr.get("app_title"))
        self.root.overrideredirect(True)
        try:
            self.root.attributes("-topmost", bool(self.cfg.get("topmost", True)))
        except tk.TclError:
            pass

        self.bg = BG_DARK
        if sys.platform.startswith("win") and self.cfg.get("bg_mode") == "transparent":
            self.bg = TRANSPARENT_KEY
        self.root.configure(bg=self.bg)

        self._refresh_days_basis()
        self._build_ui()
        self._apply_bg_and_alpha()
        self._apply_dwm_shadow()
        self.rebuild_rows()
        self._restore_position()
        self._tick()
        self._start_tray()
        self.root.after(80, self._poll_tray_queue)
        self.root.after(TASK_CHECK_FIRST_MS, self._task_check)  # Beta 0.9：任务设置

        # Windows 托盘通常可靠；Linux 上托盘后端常缺失，快捷键兜底常驻
        if not HAS_TRAY or not sys.platform.startswith("win"):
            self._bind_fallback_shortcuts()

        if self._is_locked():
            # 启动即处于锁定：整窗鼠标穿透（仅 Windows 生效）
            set_click_through(self.root, True)

        if self._hidden:
            self.root.withdraw()
        elif self._first_launch:
            # 第一次启动：先落盘配置（下次启动便不再算首次），再弹出引导
            save_config(self.cfg)
            self.root.after(400, self.open_guide)

    # ---------------- 基础 ---------------- #
    @property
    def lang(self):
        """取翻译文案的快捷方式：self.lang("key", **kwargs)。"""
        return self._lang_mgr.get

    def _refresh_days_basis(self):
        t = today().isoformat()
        changed = False
        for it in self.cfg.get("items", []):
            # 只在旧数据缺 base 时补默认值；已有基准日绝不覆盖，
            # 否则每次启动都会把「n 天后」重新续到今天，倒计时永远不减
            if it.get("mode") == "days" and not it.get("base"):
                it["base"] = t
                changed = True
        if changed:
            save_config(self.cfg)

    def _is_locked(self):
        return bool(self.cfg.get("locked", False))

    def _poll_tray_queue(self):
        try:
            while True:
                fn = self._tray_queue.get_nowait()
                try:
                    fn()
                except Exception as exc:
                    print("托盘回调错误:", exc, file=sys.stderr)
                    LOG.error("托盘回调错误: %s", exc)
        except queue.Empty:
            pass
        try:
            self.root.after(80, self._poll_tray_queue)
        except tk.TclError:
            pass

    # ---------------- 界面 ---------------- #
    def _build_ui(self):
        self.shell = tk.Frame(self.root, bg=GLASS_EDGE, bd=0, highlightthickness=0)
        self.shell.pack(fill="both", expand=True)
        self.container = tk.Frame(self.shell, bg=self.bg, bd=0, highlightthickness=0)
        self.container.pack(fill="both", expand=True, padx=1, pady=1)

        # Beta 0.9：顶部时间行（可隐藏；锁标可按设置放在时间前/后）
        self.clock_row = tk.Frame(self.container, bg=self.bg)
        self.clock_row.pack(fill="x", padx=15, pady=(8, 0))
        try:
            clock_size = int(self.cfg.get("clock_size", CLOCK_SIZE_DEFAULT))
        except (TypeError, ValueError):
            clock_size = CLOCK_SIZE_DEFAULT
        clock_size = max(CLOCK_SIZE_MIN, min(CLOCK_SIZE_MAX, clock_size))
        self.clock_label = tk.Label(
            self.clock_row, text="", font=(UI_FONT, clock_size),
            fg=self.cfg.get("time_color") or FG_SUB, bg=self.bg, anchor="w",
        )
        self.clock_label.pack(side="left")
        self.clock_lock = tk.Label(
            self.clock_row, text="🔒", font=(UI_FONT, clock_size),
            fg=FG_SUB, bg=self.bg,
        )
        self._bind_drag(self.clock_row)
        self.clock_label.bind("<Double-Button-1>", self._on_clock_double)

        self.rows_frame = tk.Frame(self.container, bg=self.bg)
        self.rows_frame.pack(fill="both", expand=True, padx=15, pady=(6, 8))
        self.rows_frame.columnconfigure(0, weight=1)

        # 底板拖动（Beta 0.5）：点底板空白处也能拖窗。
        # 无底模式下这些区域在 Windows 为键色像素、点击直接穿透到下层，
        # 自然只在有底视觉时生效，不会与文字拖拽冲突
        for plate in (self.shell, self.container, self.rows_frame):
            plate.bind("<Button-1>", self._start_drag, add="+")
            plate.bind("<B1-Motion>", self._on_drag, add="+")
            plate.bind("<ButtonRelease-1>", self._end_drag, add="+")

        # 右键菜单绑在根窗口上，子控件事件会冒泡到这里
        self.root.bind("<Button-3>", self._show_right_menu)

    def _sync_theme_globals(self):
        """把 config 中已切换的色板同步到本模块的全局常量。"""
        global BG_DARK, BG_PANEL, FG_MAIN, FG_SUB, ACCENT
        global OVERDUE, GLASS_EDGE, BTN_HOVER
        BG_DARK = config.BG_DARK
        BG_PANEL = config.BG_PANEL
        FG_MAIN = config.FG_MAIN
        FG_SUB = config.FG_SUB
        ACCENT = config.ACCENT
        OVERDUE = config.OVERDUE
        GLASS_EDGE = config.GLASS_EDGE
        BTN_HOVER = config.BTN_HOVER

    def refresh_theme(self):
        """按 cfg['theme'] 重新应用色板，并重绘主窗口与右键菜单。"""
        config.apply_theme(self.cfg.get("theme", "dark"))
        self._sync_theme_globals()
        self._apply_bg_and_alpha()
        self.rebuild_rows()
        self.refresh()
        self._refresh_tray_menu()

    def set_theme(self, name):
        """设置里切换深色/浅色，立即保存并生效。"""
        name = name if name in ("dark", "light") else "dark"
        self.cfg["theme"] = name
        save_config(self.cfg)
        self.refresh_theme()

    def _bind_drag(self, widget):
        widget.bind("<Button-1>", self._start_drag, add="+")
        widget.bind("<B1-Motion>", self._on_drag, add="+")
        widget.bind("<ButtonRelease-1>", self._end_drag, add="+")
        for child in widget.winfo_children():
            self._bind_drag(child)

    # ---------------- 右键菜单 ---------------- #
    def _show_right_menu(self, event):
        # 锁定后不响应，解锁统一走托盘
        if self._is_locked():
            return
        self._build_right_menu()
        try:
            self.right_menu.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                self.right_menu.grab_release()
            except tk.TclError:
                pass

    def _build_right_menu(self):
        if self.right_menu is not None:
            try:
                self.right_menu.destroy()
            except tk.TclError:
                pass
        fg = self.cfg.get("menu_text_color") or FG_MAIN
        m = tk.Menu(
            self.root, tearoff=0, bg=BG_PANEL, fg=fg,
            activebackground=BTN_HOVER, activeforeground=fg,
            bd=0, font=(UI_FONT, 10),
        )
        m.add_command(label=self.lang("add_countdown"), command=self._open_add_dialog)
        pos_menu = tk.Menu(
            m, tearoff=0, bg=BG_PANEL, fg=fg,
            activebackground=BTN_HOVER, activeforeground=fg,
            bd=0, font=(UI_FONT, 10),
        )
        for key, label in (
            ("top_left", "pos_top_left"),
            ("top_center", "pos_top_center"),
            ("top_right", "pos_top_right"),
            ("bottom_left", "pos_bottom_left"),
            ("bottom_right", "pos_bottom_right"),
        ):
            pos_menu.add_command(label=self.lang(label),
                                 command=lambda p=key: self._move_to_preset(p))
        m.add_cascade(label=self.lang("window_position"), menu=pos_menu)
        m.add_command(label=self.lang("settings"), command=self.open_settings)
        m.add_command(label=self.lang("guide"), command=self.open_guide)
        m.add_command(label=self.lang("toolbox"), command=self.open_toolbox)
        m.add_command(label=self.lang("about"), command=self.open_about)
        m.add_separator()
        m.add_command(label=self.lang("lock"), command=self._toggle_lock)
        m.add_command(label=self.lang("show_countdown") if self._hidden else self.lang("hide_countdown"),
                      command=self._toggle_visibility)
        m.add_separator()
        m.add_command(label=self.lang("quit"), command=self.quit_app)
        self.right_menu = m

    def _show_item_menu(self, event, item):
        """条目右键菜单：仅保留纯逻辑操作，避免 Toplevel 焦点死锁。"""
        if self._is_locked() or item.get("id") in self._task_locked_items:
            return "break"
        fg = self.cfg.get("menu_text_color") or FG_MAIN
        m = tk.Menu(
            self.root, tearoff=0, bg=BG_PANEL, fg=fg,
            activebackground=BTN_HOVER, activeforeground=fg,
            bd=0, font=(UI_FONT, 10),
        )

        if item.get("mode") == "days":
            m.add_command(label=self.lang("reset_base_today"),
                          command=lambda: self._reset_item_base(item))

        # 加一个提示项，告诉用户怎么编辑
        m.add_command(label="双击条目可编辑", state="disabled")

        m.add_separator()
        m.add_command(label=self.lang("delete"), command=lambda: self.delete_item(item))

        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            try:
                m.grab_release()
            except tk.TclError:
                pass
            m.destroy()
        return "break"

    def _reset_item_base(self, item):
        item["base"] = today().isoformat()
        save_config(self.cfg)
        self.rebuild_rows()  # 加上这行，保证重新按天数排序
        self.refresh()

    # ---------------- 拖动 ---------------- #
    def _start_drag(self, event):
        if self._is_locked():
            self._drag_anchor = None
            return
        self._drag_anchor = (event.x_root - self.root.winfo_x(),
                             event.y_root - self.root.winfo_y())

    def _snap_position(self, x, y, w, h):
        """拖动时吸附到工作区边缘，并保证窗口不会被拖出屏幕。"""
        try:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
        except tk.TclError:
            return int(x), int(y)
        area = work_area_for(x, y, w, h, (sw, sh))
        if not area:
            return int(x), int(y)
        left, top, right, bottom = area
        x, y = int(x), int(y)
        if abs(x - left) <= SNAP_DISTANCE:
            x = left
        if abs((x + w) - right) <= SNAP_DISTANCE:
            x = right - w
        if abs(y - top) <= SNAP_DISTANCE:
            y = top
        if abs((y + h) - bottom) <= SNAP_DISTANCE:
            y = bottom - h
        # 防丢：整窗始终留在工作区内
        x = max(left, min(x, right - w))
        y = max(top, min(y, bottom - h))
        return x, y

    def _on_drag(self, event):
        if self._drag_anchor is None or self._is_locked():
            return
        dx, dy = self._drag_anchor
        try:
            w = self.root.winfo_width()
            h = self.root.winfo_height()
        except tk.TclError:
            return
        x, y = self._snap_position(event.x_root - dx, event.y_root - dy, w, h)
        self.root.geometry(f"+{x}+{y}")

    def _end_drag(self, event):
        if self._drag_anchor is None:
            return
        self._drag_anchor = None
        if self._is_locked():
            return
        try:
            self.cfg["x"] = self.root.winfo_x()
            self.cfg["y"] = self.root.winfo_y()
            save_config(self.cfg)
        except tk.TclError:
            pass

    def _move_to_preset(self, preset):
        """把窗口快速移动到 左上 / 中上 / 右上 / 左下 / 右下，返回目标坐标。"""
        if self._is_locked():
            return None
        try:
            self.root.update_idletasks()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            x0 = self.root.winfo_x()
            y0 = self.root.winfo_y()
        except tk.TclError:
            return None
        area = work_area_for(x0, y0, w, h, (sw, sh))
        if not area:
            return None
        left, top, right, bottom = area
        margin = 24
        if preset.endswith("_left"):
            x = left + margin
        elif preset.endswith("_right"):
            x = right - w - margin
        else:
            x = left + (right - left - w) // 2
        if preset.startswith("bottom"):
            y = bottom - h - margin
        else:
            y = top + margin
        x = max(left, min(x, right - w))
        y = max(top, min(y, bottom - h))
        self.root.geometry(f"+{x}+{y}")
        self.cfg["x"], self.cfg["y"] = x, y
        save_config(self.cfg)
        return x, y

    # ---------------- 背景 & 透明度 ---------------- #
    def _apply_bg_and_alpha(self):
        # 窗口类型（Beta 0.5）：edge_plate 有边有底 / edge_only 有边无底 / none 无边无底
        style = self.cfg.get("win_style")
        if style not in ("edge_plate", "edge_only", "none"):
            style = "edge_plate"
        plate_color = self.cfg.get("plate_color") or BG_DARK
        edge_color = self.cfg.get("edge_color") or GLASS_EDGE
        # 逐像素透明（键色）仅 Windows 可用；其余平台无底样式回退为深色底板
        use_key = (sys.platform.startswith("win") and style in ("edge_only", "none"))
        self.bg = TRANSPARENT_KEY if use_key else plate_color
        self.root.configure(bg=self.bg)
        self._recolor(self.root)
        try:
            # 玻璃描边：无边无底时连同描边一起隐形；有边样式用自定义描边色
            if style == "none" and use_key:
                edge_bg = TRANSPARENT_KEY
            else:
                edge_bg = edge_color
            self.shell.configure(bg=edge_bg)
        except tk.TclError:
            pass
        try:
            alpha = float(self.cfg.get("alpha", ALPHA_DEFAULT))
        except (TypeError, ValueError):
            alpha = ALPHA_DEFAULT
        alpha = min(1.0, max(ALPHA_MIN, alpha))
        # Linux 极简模式：纯色底板不使用透明，半透明模式沿用上面的 alpha
        simple_solid = (
            not sys.platform.startswith("win")
            and sys.platform != "darwin"
            and bool(self.cfg.get("linux_simple_plate", False))
        )
        if simple_solid:
            alpha = 1.0
        elif self._is_locked():
            # 锁定后整体变淡；虚化程度可调（Beta 0.9）
            try:
                fade = float(self.cfg.get("lock_fade", LOCK_FADE_DEFAULT))
            except (TypeError, ValueError):
                fade = LOCK_FADE_DEFAULT
            fade = min(1.0, max(LOCK_FADE_MIN, fade))
            alpha = max(ALPHA_MIN, alpha * fade)
        try:
            self.root.attributes("-alpha", alpha)
        except tk.TclError:
            pass

        if sys.platform.startswith("win"):
            try:
                self.root.attributes("-transparentcolor", self.bg if use_key else "")
            except tk.TclError:
                self.bg = BG_DARK
                try:
                    self.root.configure(bg=self.bg)
                except tk.TclError:
                    pass
                self._recolor(self.root)

        # 顶部时间：颜色 / 字号 / 显示隐藏 / 锁标位置
        self._apply_clock_style()

    # ---------------- 顶部时间与锁标 ---------------- #
    def _lock_mark(self):
        mark = self.cfg.get("lock_mark")
        return mark if mark in LOCK_MARKS else "time_after"

    def _apply_clock_style(self):
        try:
            size = int(self.cfg.get("clock_size", CLOCK_SIZE_DEFAULT))
        except (TypeError, ValueError):
            size = CLOCK_SIZE_DEFAULT
        size = max(CLOCK_SIZE_MIN, min(CLOCK_SIZE_MAX, size))
        try:
            self.clock_label.configure(
                font=(UI_FONT, size), fg=self.cfg.get("time_color") or FG_SUB)
            self.clock_lock.configure(font=(UI_FONT, size), bg=self.bg,
                                      fg=FG_SUB)
        except tk.TclError:
            return
        try:
            if bool(self.cfg.get("show_clock", True)):
                if not self.clock_row.winfo_manager():
                    self.clock_row.pack(fill="x", padx=15, pady=(8, 0),
                                        before=self.rows_frame)
            elif self.clock_row.winfo_manager():
                self.clock_row.pack_forget()
        except tk.TclError:
            pass
        self._render_clock_lock()

    def _render_clock_lock(self):
        mark = self._lock_mark()
        try:
            self.clock_label.pack_forget()
            self.clock_lock.pack_forget()
        except tk.TclError:
            return
        show = self._is_locked() and mark.startswith("time_")
        if show and mark == "time_before":
            # 锁标在时间前：窗口向左扩，时间文字位置保持不动
            self.clock_lock.pack(side="left", padx=(0, 4))
            self.clock_label.pack(side="left")
        elif show:
            self.clock_label.pack(side="left")
            self.clock_lock.pack(side="left", padx=(4, 0))
        else:
            self.clock_label.pack(side="left")

    def _anchor_after_resize(self, old_w, old_h):
        """锁标出现在“前”侧时，向左/上补偿窗口增长，避免内容跳动。"""
        if self._hidden:
            return
        try:
            self.root.update_idletasks()
            new_w = self.root.winfo_width()
            new_h = self.root.winfo_height()
            x = self.root.winfo_x()
            y = self.root.winfo_y()
        except tk.TclError:
            return
        mark = self._lock_mark()
        dx = -(new_w - old_w) if mark == "time_before" else 0
        dy = -(new_h - old_h) if mark == "item_before" else 0
        if not dx and not dy:
            return
        x += dx
        y += dy
        try:
            self.root.geometry(f"+{x}+{y}")
            self.cfg["x"], self.cfg["y"] = x, y
            save_config(self.cfg)
        except tk.TclError:
            pass

    def _recolor(self, widget):
        if isinstance(widget, tk.Toplevel):
            return
        try:
            widget.configure(bg=self.bg)
        except tk.TclError:
            pass
        for child in widget.winfo_children():
            self._recolor(child)

    # ---------------- 列表 ---------------- #
    def _add_lock_row(self, row, base_fs, mark):
        """条目区的锁标：条目前 / 中 / 后，对应列表的上 / 中间 / 下。"""
        lock_fs = max(10, min(30, base_fs))
        if mark == "item_before":
            sticky = "w"
        elif mark == "item_after":
            sticky = "e"
        else:
            sticky = ""
        lbl = tk.Label(self.rows_frame, text="🔒", font=(UI_FONT, lock_fs),
                       fg=FG_SUB, bg=self.bg)
        lbl.grid(row=row, column=0, columnspan=2, sticky=sticky, pady=1)
        self._bind_drag(lbl)
        self.lock_row_label = lbl

    def rebuild_rows(self):
        for w in self.rows_frame.winfo_children():
            w.destroy()
        self.row_name_labels.clear()
        self.row_days_labels.clear()
        self.lock_row_label = None

        try:
            fs = int(self.cfg.get("font_size", FONT_SIZE_DEFAULT))
        except (TypeError, ValueError):
            fs = FONT_SIZE_DEFAULT
        fs = max(FONT_SIZE_MIN, min(FONT_SIZE_MAX, fs))
        # 按剩余天数升序，已过期的排到底部；任务隐藏的条目暂不渲染
        items = [it for it in sorted(self.cfg.get("items", []), key=_sink_key)
                 if it.get("id") not in self._task_hidden_items]

        # Beta 0.9：单一锁标的条目区位置
        mark = self._lock_mark() if self._is_locked() else ""
        item_mark = mark if mark.startswith("item_") else ""
        n = len(items)
        if item_mark == "item_before":
            lock_at = 0
        elif item_mark == "item_middle":
            lock_at = n // 2
        elif item_mark == "item_after":
            lock_at = n
        else:
            lock_at = -1

        row = 0
        for item in items:
            if row == lock_at:
                self._add_lock_row(row, fs, item_mark)
                row += 1

            name_color = item.get("name_color") or self.cfg.get("text_color") or FG_MAIN
            try:
                item_fs = int(item.get("font_size") or fs)
            except (TypeError, ValueError):
                item_fs = fs
            item_fs = max(FONT_SIZE_MIN, min(FONT_SIZE_MAX, item_fs))
            family = item.get("font_family") or UI_FONT
            bold = item.get("font_bold")
            name_font = ((family, item_fs, "bold") if bold == "on"
                         else (family, item_fs))
            days_font = ((family, item_fs, "normal") if bold == "off"
                         else (family, item_fs, "bold"))

            # 名称单元格：任务锁定的条目额外显示小锁标
            name_cell = tk.Frame(self.rows_frame, bg=self.bg)
            name_cell.grid(row=row, column=0, sticky="w", pady=1)
            iid = item.get("id")
            if iid and iid in self._task_locked_items:
                item_lock = tk.Label(
                    name_cell, text="🔒",
                    font=(UI_FONT, max(9, min(16, item_fs))),
                    fg=FG_SUB, bg=self.bg)
                item_lock.pack(side="left", padx=(0, 4))
                item_lock.bind("<Double-Button-1>",
                               lambda e, it=item: self._open_name_dialog(it))
            name_lbl = tk.Label(
                name_cell, text=str(item.get("name", "")),
                font=name_font, fg=name_color, bg=self.bg, anchor="w",
                cursor="hand2",
            )
            name_lbl.pack(side="left")

            days_lbl = tk.Label(
                self.rows_frame, text="",
                font=days_font, fg=ACCENT, bg=self.bg, anchor="e",
                cursor="hand2",
            )
            days_lbl.grid(row=row, column=1, sticky="e", padx=(24, 0), pady=1)

            self._bind_drag(name_cell)
            self._bind_drag(days_lbl)

            name_lbl.bind("<Double-Button-1>",
                          lambda e, it=item: self._open_name_dialog(it))
            days_lbl.bind("<Double-Button-1>",
                          lambda e, it=item: self._open_time_dialog(it))
            name_lbl.bind("<Button-3>",
                          lambda e, it=item: self._show_item_menu(e, it))
            days_lbl.bind("<Button-3>",
                          lambda e, it=item: self._show_item_menu(e, it))

            self.row_name_labels.append((name_lbl, item))
            self.row_days_labels.append((days_lbl, item))
            row += 1

        if lock_at == n and item_mark:
            self._add_lock_row(row, fs, item_mark)
            row += 1

        if not items:
            hint = tk.Label(
                self.rows_frame, text=self.lang("empty_hint"),
                font=(UI_FONT, max(9, fs // 2)), fg=FG_SUB, bg=self.bg, anchor="w",
            )
            hint.grid(row=row, column=0, columnspan=2, sticky="w")
            self._bind_drag(hint)

    def refresh(self):
        if self._hidden:
            return
        t = today()

        # 指定日期已过期：确认后删除
        try:
            auto_days = int(self.cfg.get("auto_delete_days", 0))
        except (TypeError, ValueError):
            auto_days = 0
        auto_days = max(0, auto_days)

        if auto_days > 0:
            # Beta 0.9：到期 N 天后自动删除（所有条目），不再弹窗询问
            gone = set()
            for it in self.cfg.get("items", []):
                if it.get("id") in self._task_locked_items:
                    continue
                try:
                    if item_remaining(it, t) <= -auto_days:
                        gone.add(id(it))
                except Exception:
                    pass
            if gone:
                self.cfg["items"] = [it for it in self.cfg.get("items", [])
                                     if id(it) not in gone]
                save_config(self.cfg)
                self.rebuild_rows()
                self.refresh()
                return
        else:
            expired = []
            for it in self.cfg.get("items", []):
                if it.get("mode") != "date" or id(it) in self._purge_declined:
                    continue
                if it.get("id") in self._task_locked_items:
                    continue
                try:
                    if item_remaining(it, t) < 0:
                        expired.append(it)
                except Exception:
                    pass
            if expired and not self._purge_prompting:
                self._purge_prompting = True
                try:
                    names = "、".join(f"「{it.get('name', '')}」" for it in expired)
                    ok = messagebox.askyesno(
                        self.lang("expired_title"),
                        self.lang("expired_purge_msg", names=names),
                        parent=self.root)
                finally:
                    self._purge_prompting = False
                if ok:
                    gone = {id(it) for it in expired}
                    self.cfg["items"] = [it for it in self.cfg.get("items", [])
                                         if id(it) not in gone]
                    save_config(self.cfg)
                    self.rebuild_rows()
                    self.refresh()
                    return
                self._purge_declined.update(id(it) for it in expired)

        overrides = self.cfg.get("timer_colors", {}) or {}
        for label, item in self.row_days_labels:
            try:
                r = item_remaining(item, t)
            except Exception:
                try:
                    label.configure(text=self.lang("data_error"), fg=OVERDUE)
                except tk.TclError:
                    pass
                continue
            if r > 0:
                text = f"{r}{self.lang('day_unit')}"
            elif r == 0:
                text = self.lang("today")
            else:
                text = self.lang("expired")
            color = item.get("timer_color") or default_color_for(r, overrides)
            try:
                label.configure(text=text, fg=color)
            except tk.TclError:
                pass
        for label, item in self.row_name_labels:
            c = item.get("name_color") or self.cfg.get("text_color") or FG_MAIN
            try:
                label.configure(fg=c)
            except tk.TclError:
                pass

    def _clock_text(self):
        now = datetime.now()
        wd_keys = ("weekday_mon", "weekday_tue", "weekday_wed",
                   "weekday_thu", "weekday_fri", "weekday_sat", "weekday_sun")
        wd = self.lang(wd_keys[now.weekday()])
        return self.lang("clock_format", date=now.strftime("%Y%m%d %H:%M:%S"),
                         weekday=wd)

    def _tick(self):
        try:
            self.clock_label.configure(text=self._clock_text())
            if not self._hidden:
                self.refresh()
        except tk.TclError:
            return
        self.root.after(1000, self._tick)

    # ---------------- 双击入口 ---------------- #
    def _on_clock_double(self, event):
        if self._is_locked():
            return
        self.open_settings()

    def _open_name_dialog(self, item):
        if self._is_locked() or item.get("id") in self._task_locked_items:
            return
        dlg = NameItemDialog(self.root, self, item)
        if dlg.result:
            item["name"] = dlg.result["name"]
            item["name_color"] = dlg.result["name_color"]
            item["font_family"] = dlg.result.get("font_family")
            item["font_size"] = dlg.result.get("font_size")
            item["font_bold"] = dlg.result.get("font_bold")
            save_config(self.cfg)
            self.rebuild_rows()
            self.refresh()

    def _open_time_dialog(self, item):
        if self._is_locked() or item.get("id") in self._task_locked_items:
            return
        dlg = TimeItemDialog(self.root, self, item)
        if dlg.result:
            if dlg.result.get("delete"):
                self.delete_item(item)
                return
            if dlg.result["mode"] == "days":
                item["mode"] = "days"
                item["days"] = dlg.result["days"]
                # 编辑已有天数条目时保留原基准日，仅在使用「重置基准日」时刷新
                if not item.get("base"):
                    item["base"] = today().isoformat()
                item.pop("date", None)
            else:
                item["mode"] = "date"
                item["date"] = dlg.result["date"]
                item.pop("days", None)
                item.pop("base", None)
            item["timer_color"] = dlg.result["timer_color"]
            save_config(self.cfg)
            self.rebuild_rows()
            self.refresh()

    def delete_item(self, item):
        if item.get("id") in self._task_locked_items:
            return
        items = self.cfg.get("items", [])
        if not any(it is item for it in items):
            return
        self.cfg["items"] = [it for it in items if it is not item]
        save_config(self.cfg)
        self.rebuild_rows()
        self.refresh()

    # ---------------- 位置 ---------------- #
    def _restore_position(self):
        try:
            self.root.update_idletasks()
            w = self.root.winfo_reqwidth()
            h = self.root.winfo_reqheight()
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
        except tk.TclError:
            return
        x, y = self.cfg.get("x"), self.cfg.get("y")
        if x is None or y is None:
            x, y = sw - w - 40, 60
        # 多显示器：按窗口所在显示器的工作区钳制，副屏负坐标也能正确还原
        x, y = clamp_to_work_area(x, y, w, h, (sw, sh))
        self.root.geometry(f"+{x}+{y}")

    def _apply_dwm_shadow(self):
        if not sys.platform.startswith("win"):
            return
        try:
            self.root.update_idletasks()
        except tk.TclError:
            return
        # 无边无底样式：关闭系统阴影与圆角，否则窗口矩形仍有一圈阴影轮廓，
        # 视觉上与"有边无底"没有区别
        enable = self.cfg.get("win_style") != "none"
        enable_dwm_shadow(self.root, enable)
        enable_rounded_corners(self.root, enable)

    # ---------------- 托盘 ---------------- #
    def _start_tray(self):
        if not HAS_TRAY:
            print("未安装 pystray / Pillow，无法启用系统托盘", file=sys.stderr)
            return
        img = self._load_tray_image()
        menu = pystray.Menu(
            # 锁定状态下，第一项固定显示“解锁窗口”
            pystray.MenuItem(
                lambda it: ("🔓 " + self.lang("unlock")) if self.cfg.get("locked")
                else self.lang("lock"),
                self._tray_toggle_lock,
                checked=lambda it: bool(self.cfg.get("locked", False)),
            ),
            pystray.MenuItem(self.lang("show_hide"), self._tray_toggle_show, default=True),
            pystray.MenuItem(self.lang("add_countdown"), self._tray_add),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(self.lang("topmost"), self._tray_toggle_topmost,
                             checked=lambda it: bool(self.cfg.get("topmost", True))),
            pystray.MenuItem(self.lang("settings"), self._tray_settings),
            pystray.MenuItem(self.lang("guide"), self._tray_guide),
            pystray.MenuItem(self.lang("toolbox"), self._tray_toolbox),
            pystray.MenuItem(self.lang("about"), self._tray_about),
            pystray.MenuItem(self.lang("export_log"), self._tray_export_log),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(self.lang("quit"), self._tray_quit),
        )
        # X11 后端的托盘标题按 latin-1 编码，中文会抛 UnicodeEncodeError，
        # 因此非 latin-1 可编码时退回英文名，保证托盘仍能启动
        title = self.lang("app_title")
        try:
            title.encode("latin-1")
        except UnicodeEncodeError:
            title = "Desktop Countdown"
        try:
            self.tray_icon = pystray.Icon("desktop_countdown", img, title, menu)
            threading.Thread(target=self.tray_icon.run, daemon=True).start()
        except Exception as exc:
            print("托盘启动失败:", exc, file=sys.stderr)
            # 托盘不可用时自动降级为快捷键操作
            self._bind_fallback_shortcuts()

    def _bind_fallback_shortcuts(self):
        """托盘不可用时的键盘降级：Ctrl+Shift+L 锁定/解锁，Ctrl+Shift+N 新增。"""
        self.root.bind("<Control-Shift-L>", lambda e: self._toggle_lock())
        self.root.bind("<Control-Shift-N>", lambda e: self._open_add_dialog())

    def _load_tray_image(self, size=64):
        # 图片统一放在 pic/ 下；兼容旧版直接放在程序目录的情况
        for here in (resource_dir(), app_dir()):
            for folder in (os.path.join(here, "pic"), here):
                for name in ("image.png", "icon.png", "tray.png"):
                    p = os.path.join(folder, name)
                    if os.path.exists(p):
                        try:
                            img = Image.open(p).convert("RGBA")
                            return img.resize((size, size), Image.LANCZOS)
                        except Exception:
                            pass
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.ellipse((4, 4, size - 4, size - 4), fill=(79, 195, 247, 255))
        d.ellipse((size // 2 - 6, size // 2 - 6, size // 2 + 6, size // 2 + 6),
                  fill=(255, 255, 255, 255))
        return img

    def _tray_toggle_show(self, icon=None, item=None):
        self._tray_queue.put(self._toggle_visibility)

    def _tray_add(self, icon=None, item=None):
        self._tray_queue.put(self._open_add_dialog)

    def _tray_toggle_lock(self, icon=None, item=None):
        self._tray_queue.put(self._toggle_lock)

    def _tray_toggle_topmost(self, icon=None, item=None):
        self._tray_queue.put(self._toggle_topmost)

    def _tray_settings(self, icon=None, item=None):
        self._tray_queue.put(self.open_settings)

    def _tray_guide(self, icon=None, item=None):
        self._tray_queue.put(self.open_guide)

    def _tray_toolbox(self, icon=None, item=None):
        self._tray_queue.put(self.open_toolbox)

    def _tray_about(self, icon=None, item=None):
        self._tray_queue.put(self.open_about)

    def _tray_export_log(self, icon=None, item=None):
        self._tray_queue.put(self.export_log)

    def _tray_quit(self, icon=None, item=None):
        self._tray_queue.put(self.quit_app)

    def _refresh_tray_menu(self):
        if self.tray_icon is not None:
            try:
                self.tray_icon.update_menu()
            except Exception:
                pass

    # ---------------- 状态动作 ---------------- #
    def _toggle_visibility(self):
        # 用户手动切换：清除自动隐藏标记，避免被自动逻辑立即拉回
        self._auto_hidden = False
        if self._hidden:
            self._show_window()
        else:
            self._hide_window()

    def _hide_window(self, auto=False):
        try:
            self.cfg["x"] = self.root.winfo_x()
            self.cfg["y"] = self.root.winfo_y()
        except tk.TclError:
            pass
        self._hidden = True
        self._auto_hidden = bool(auto)
        self.cfg["hidden"] = True
        save_config(self.cfg)
        try:
            self.root.withdraw()
        except tk.TclError:
            pass

    def _show_window(self):
        self._hidden = False
        self._auto_hidden = False
        self.cfg["hidden"] = False
        save_config(self.cfg)
        try:
            self.root.deiconify()
            self.root.update()
            # 钳制回可见工作区，防止窗口停在屏幕外或被任务栏/面板遮挡
            self._restore_position()
            self.root.update()
            self._apply_bg_and_alpha()
            self.root.lift()
            # X11 下 deiconify 后立即 geometry 可能被吞，稍后补发一次
            self.root.after(60, self._restore_position)
            try:
                self.root.attributes("-topmost", bool(self.cfg.get("topmost", True)))
            except tk.TclError:
                pass
            self.root.focus_force()
        except tk.TclError:
            pass

    # ---------------- 任务规则（Beta 0.9，多规则 + 条目级动作） ---------------- #
    def _rule_target_ids(self, rule):
        """规则选中的条目 ID；未选择时表示全部条目。"""
        items = self.cfg.get("items", [])
        selected = {i for i in (rule.get("items") or []) if isinstance(i, str)}
        if not selected:
            return {it.get("id") for it in items if it.get("id")}
        return {it.get("id") for it in items if it.get("id") in selected}

    def _task_check(self):
        """逐条轮询任务规则：程序运行时执行动作，退出后还原可逆状态。"""
        try:
            task = self.cfg.get("task") or {}
            rules = [r for r in task.get("rules", []) if isinstance(r, dict)]
            if task.get("enabled") and rules:
                # 每轮只枚举一次进程，供全部规则复用；全部规则未填程序时跳过扫描
                need_scan = any(r.get("apps") for r in rules)
                running_names = list_running_processes() if need_scan else set()
                for rule in rules:
                    state = self._task_runtime.setdefault(
                        id(rule), {"active": False})
                    apps = rule.get("apps", []) or []
                    targets = {str(a).lower() for a in apps if a}
                    running = bool(running_names & targets)
                    if running and not state.get("active"):
                        state["active"] = True
                        self._task_enter(rule, state)
                    elif (not running) and state.get("active"):
                        state["active"] = False
                        self._task_exit(rule, state)
            else:
                for rule in rules:
                    state = self._task_runtime.get(id(rule))
                    if state and state.get("active"):
                        state["active"] = False
                        self._task_exit(rule, state)
            # 清理已删除规则对应的运行时状态
            live = {id(r) for r in rules}
            for rid in list(self._task_runtime):
                if rid not in live:
                    self._task_runtime.pop(rid, None)
        except Exception as exc:
            print("任务检测异常:", exc, file=sys.stderr)
            LOG.error("任务检测异常: %s", exc)
        try:
            self.root.after(TASK_CHECK_MS, self._task_check)
        except tk.TclError:
            pass

    def _task_enter(self, rule, state):
        action = rule.get("action", "hide")
        if action in ("hide", "show", "lock", "unlock"):
            target = self._rule_target_ids(rule)
            if action == "hide":
                added = target - self._task_hidden_items
                self._task_hidden_items |= added
                state["hidden_added"] = added
                if added:
                    self.rebuild_rows()
                    self.refresh()
            elif action == "show":
                removed = target & self._task_hidden_items
                self._task_hidden_items -= removed
                state["hidden_removed"] = removed
                if removed:
                    self.rebuild_rows()
                    self.refresh()
            elif action == "lock":
                added = target - self._task_locked_items
                self._task_locked_items |= added
                state["locked_added"] = added
                if added:
                    self.rebuild_rows()
            elif action == "unlock":
                removed = target & self._task_locked_items
                self._task_locked_items -= removed
                state["locked_removed"] = removed
                if removed:
                    self.rebuild_rows()
            return

        if action == "move":
            try:
                state["pos"] = (self.root.winfo_x(), self.root.winfo_y())
            except tk.TclError:
                pass
            target = self._move_to_preset(rule.get("preset", "top_right"))
            if target:
                state["target"] = target
        elif action == "fade":
            try:
                value = float(rule.get("fade", self.cfg.get(
                    "lock_fade", LOCK_FADE_DEFAULT)))
            except (TypeError, ValueError):
                value = LOCK_FADE_DEFAULT
            value = min(1.0, max(LOCK_FADE_MIN, value))
            state["fade"] = self.cfg.get("lock_fade", LOCK_FADE_DEFAULT)
            self.cfg["lock_fade"] = round(value, 2)
            save_config(self.cfg)
            self._apply_bg_and_alpha()
        elif action == "quit":
            self.quit_app("任务规则触发退出")

    def _task_exit(self, rule, state):
        action = rule.get("action", "hide")
        if action == "hide":
            added = state.get("hidden_added") or set()
            if added:
                self._task_hidden_items -= added
                self.rebuild_rows()
                self.refresh()
        elif action == "show":
            removed = state.get("hidden_removed") or set()
            if removed:
                self._task_hidden_items |= removed
                self.rebuild_rows()
                self.refresh()
        elif action == "lock":
            added = state.get("locked_added") or set()
            if added:
                self._task_locked_items -= added
                self.rebuild_rows()
        elif action == "unlock":
            removed = state.get("locked_removed") or set()
            if removed:
                self._task_locked_items |= removed
                self.rebuild_rows()
        elif action == "move":
            prev = state.get("pos")
            target = state.get("target")
            if prev and target:
                try:
                    current = (self.root.winfo_x(), self.root.winfo_y())
                    if current == target:
                        self.root.geometry(f"+{prev[0]}+{prev[1]}")
                        self.cfg["x"], self.cfg["y"] = prev
                        save_config(self.cfg)
                except tk.TclError:
                    pass
        elif action == "fade":
            prev = state.get("fade")
            try:
                value = round(float(rule.get("fade", LOCK_FADE_DEFAULT)), 2)
            except (TypeError, ValueError):
                value = LOCK_FADE_DEFAULT
            try:
                current = round(float(self.cfg.get(
                    "lock_fade", LOCK_FADE_DEFAULT)), 2)
            except (TypeError, ValueError):
                current = LOCK_FADE_DEFAULT
            if prev is not None and abs(current - value) < 0.001:
                self.cfg["lock_fade"] = prev
                save_config(self.cfg)
                self._apply_bg_and_alpha()
        # 清空该规则本轮记录，避免下次误还原
        for key in ("hidden_added", "hidden_removed",
                    "locked_added", "locked_removed",
                    "pos", "target", "fade"):
            state.pop(key, None)

    def reset_task_state(self):
        """恢复所有规则产生的条目隐藏/锁定，供清空数据等场景调用。"""
        for rule in (self.cfg.get("task", {}) or {}).get("rules", []) or []:
            state = self._task_runtime.get(id(rule))
            if state and state.get("active"):
                state["active"] = False
                self._task_exit(rule, state)
        self._task_runtime = {}
        self._task_hidden_items = set()
        self._task_locked_items = set()
        self.rebuild_rows()
        self.refresh()

    def _toggle_lock(self):
        try:
            self.root.update_idletasks()
            old_w = self.root.winfo_width()
            old_h = self.root.winfo_height()
        except tk.TclError:
            old_w = old_h = 0
        self.cfg["locked"] = not bool(self.cfg.get("locked", False))
        save_config(self.cfg)
        self._apply_bg_and_alpha()
        self.rebuild_rows()
        self.refresh()
        self._refresh_tray_menu()
        # 锁定时整窗鼠标穿透，解锁恢复（仅 Windows 生效，Linux 优雅跳过）
        set_click_through(self.root, self.cfg["locked"])
        # 锁标位于“前”侧时向前扩窗，避免文字位置跳动
        self._anchor_after_resize(old_w, old_h)

    def apply_lock_mark(self):
        """设置里切换锁标位置后，重新布局并保持“前”侧锚定。"""
        try:
            self.root.update_idletasks()
            old_w = self.root.winfo_width()
            old_h = self.root.winfo_height()
        except tk.TclError:
            old_w = old_h = 0
        self._render_clock_lock()
        self.rebuild_rows()
        self._anchor_after_resize(old_w, old_h)

    def _toggle_topmost(self):
        self.cfg["topmost"] = not bool(self.cfg.get("topmost", True))
        try:
            self.root.attributes("-topmost", self.cfg["topmost"])
        except tk.TclError:
            pass
        save_config(self.cfg)
        self._refresh_tray_menu()

    # ---------------- 打开窗口 ---------------- #
    def open_settings(self):
        if self.settings_win is not None and self.settings_win.winfo_exists():
            self.settings_win.lift()
            self.settings_win.focus_force()
            return
        self.settings_win = SettingsWindow(self)

    def open_about(self):
        if self.about_win is not None and self.about_win.winfo_exists():
            self.about_win.lift()
            self.about_win.focus_force()
            return
        self.about_win = AboutWindow(self.root, self)

    def open_text_settings(self):
        if self.text_settings_win is not None and self.text_settings_win.winfo_exists():
            self.text_settings_win.lift()
            self.text_settings_win.focus_force()
            return
        self.text_settings_win = TextSettingsWindow(self.root, self)

    def open_guide(self):
        if self.guide_win is not None and self.guide_win.winfo_exists():
            self.guide_win.lift()
            self.guide_win.focus_force()
            return
        self.guide_win = GuideWindow(self.root, self)

    def open_toolbox(self):
        if self.toolbox_win is not None and self.toolbox_win.winfo_exists():
            self.toolbox_win.lift()
            self.toolbox_win.focus_force()
            return
        self.toolbox_win = ToolboxWindow(self.root, self)

    def export_log(self, parent=None):
        """把当前日志复制到用户指定位置（Beta 0.8）。"""
        parent = parent or self.root
        log_dir = get_log_dir(self.cfg)
        src = get_log_path()
        if not src or not os.path.exists(src):
            # 找不到本次日志时退而求其次：取日志目录中最新的 .log
            try:
                candidates = [os.path.join(log_dir, n)
                              for n in os.listdir(log_dir) if n.endswith(".log")]
                candidates.sort(key=os.path.getmtime, reverse=True)
                src = candidates[0] if candidates else ""
            except OSError:
                src = ""
        if not src:
            messagebox.showwarning(
                self.lang("prompt"),
                self.lang("export_log_failed", err=log_dir), parent=parent)
            return
        path = filedialog.asksaveasfilename(
            parent=parent,
            title=self.lang("export_log"),
            initialfile=os.path.basename(src),
            defaultextension=".log",
            filetypes=[("Log", "*.log"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            shutil.copy2(src, path)
        except OSError as exc:
            messagebox.showerror(
                self.lang("prompt"),
                self.lang("export_log_failed", err=exc), parent=parent)
            return
        messagebox.showinfo(
            self.lang("prompt"),
            self.lang("export_log_done", path=path), parent=parent)

    def _open_add_dialog(self):
        if self._is_locked():
            return
        dlg = AddItemDialog(self.root, self)
        if dlg.result:
            dlg.result.setdefault("id", uuid.uuid4().hex)
            self.cfg["items"].append(dlg.result)
            save_config(self.cfg)
            self.rebuild_rows()
            self.refresh()

    def apply_all(self):
        self._apply_bg_and_alpha()
        self.rebuild_rows()
        self.refresh()

    # ---------------- 退出 ---------------- #
    def quit_app(self, reason="手动关闭"):
        LOG.info("退出程序：%s", reason)
        try:
            self.cfg["x"] = self.root.winfo_x()
            self.cfg["y"] = self.root.winfo_y()
            save_config(self.cfg)
        except tk.TclError:
            pass
        if self.tray_icon is not None:
            try:
                self.tray_icon.stop()
            except Exception:
                pass
        shutdown_logging(reason)
        try:
            self.root.destroy()
        except tk.TclError:
            pass

    def run(self):
        self.root.mainloop()


# --------------------------------------------------------------------------- #
def main():
    # 高分屏：在创建任何窗口之前开启 DPI 感知
    enable_dpi_awareness()
    # 单实例检测：若已有实例在运行，弹窗提示后退出
    if not acquire_instance_lock():
        root = tk.Tk()
        root.withdraw()
        try:
            root.attributes("-topmost", True)
        except tk.TclError:
            pass
        try:
            _lm = LanguageManager.instance("zh")
            messagebox.showwarning(
                _lm.get("app_title"),
                _lm.get("already_running"),
                parent=root,
            )
        finally:
            root.destroy()
        sys.exit(0)
    try:
        # 旧版存档迁移：主目录的旧档复制到新存档位置（保留原文件）
        migrate_legacy_config()
        # 日志尽早初始化，之后发生的问题都能留痕
        _cfg = load_config()
        setup_logging(get_log_dir(_cfg), APP_VERSION)
        LOG.info("启动 %s | 平台=%s | 存档=%s | 日志=%s",
                 APP_VERSION, sys.platform, get_save_dir(), get_log_dir(_cfg))
        CountdownApp().run()
    finally:
        release_instance_lock()


if __name__ == "__main__":
    main()
