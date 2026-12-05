#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
无名小工具 · 共享常量与界面基础件
配色、版本、链接、字体探测、按钮与窗口居中工具。
"""

import configparser
import os
import sys
import tkinter as tk

from utils import app_dir


# --------------------------------------------------------------------------- #
# 可修改数值文件 settings.ini（Beta 0.9）
# 首次运行自动在程序目录生成；修改后重启程序生效。
# --------------------------------------------------------------------------- #
SETTINGS_NAME = "settings.ini"
SETTINGS_PATH = os.path.join(app_dir(), SETTINGS_NAME)

# (节名, 标题, ((键, 默认值, 说明), ...))
_SETTINGS_LAYOUT = (
    ("general", "通用", (
        ("max_days", "1000", "单个条目允许的最大天数"),
        ("snap_distance", "12", "窗口拖动时贴边吸附的距离（像素）"),
        ("task_check_first_seconds", "2", "启动后首次检查任务规则的等待秒数"),
        ("task_check_interval_seconds", "10", "任务规则的检查间隔秒数"),
    )),
    ("font", "字体", (
        ("font_size_min", "6", "条目字号最小值"),
        ("font_size_max", "200", "条目字号最大值"),
        ("default_font_size", "25", "新用户默认条目字号"),
        ("clock_size_min", "6", "顶部时间字号最小值"),
        ("clock_size_max", "72", "顶部时间字号最大值"),
        ("default_clock_size", "9", "新用户默认顶部时间字号"),
    )),
    ("appearance", "外观", (
        ("alpha_min", "0.15", "窗口透明度下限（0.05 ~ 1.0）"),
        ("default_alpha", "0.72", "新用户默认窗口透明度"),
        ("lock_fade_min", "0.1", "锁定时虚化程度下限（0.05 ~ 1.0）"),
        ("default_lock_fade", "0.6", "新用户默认锁定虚化程度"),
    )),
    ("task", "任务", (
        ("default_auto_delete_days", "0", "新用户默认到期后自动删除天数（0 = 关闭）"),
        ("auto_delete_max_days", "3650", "自动删除天数上限"),
    )),
)


def _write_default_settings(path):
    lines = [
        "# 无名小工具 · 可修改数值",
        "# 修改后重启程序生效；删除本文件会重新生成默认值。",
        "# 数值请填写纯数字，超出范围会自动修正。",
    ]
    for section, _title, items in _SETTINGS_LAYOUT:
        lines.append("")
        lines.append("[%s]" % section)
        for key, default, desc in items:
            lines.append("# %s" % desc)
            lines.append("%s = %s" % (key, default))
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except OSError:
        pass


def _read_settings_file(path):
    if not os.path.exists(path):
        _write_default_settings(path)
    parser = configparser.ConfigParser(interpolation=None)
    try:
        # utf-8-sig：兼容记事本保存的带 BOM 文件
        parser.read(path, encoding="utf-8-sig")
    except (configparser.Error, OSError):
        return {}
    values = {}
    for section, _title, items in _SETTINGS_LAYOUT:
        for key, default, _desc in items:
            try:
                values[key] = parser.get(section, key, fallback=default).strip()
            except (configparser.Error, ValueError):
                values[key] = default
    return values


def _int_setting(raw, key, default, low, high):
    try:
        value = int(float(raw.get(key, default)))
    except (TypeError, ValueError):
        value = default
    return max(low, min(high, value))


def _float_setting(raw, key, default, low, high):
    try:
        value = float(raw.get(key, default))
    except (TypeError, ValueError):
        value = default
    return max(low, min(high, value))


def _load_settings():
    raw = _read_settings_file(SETTINGS_PATH)
    font_min = _int_setting(raw, "font_size_min", 6, 1, 500)
    font_max = _int_setting(raw, "font_size_max", 200, 1, 500)
    if font_max < font_min:
        font_min, font_max = font_max, font_min
    clock_min = _int_setting(raw, "clock_size_min", 6, 1, 500)
    clock_max = _int_setting(raw, "clock_size_max", 72, 1, 500)
    if clock_max < clock_min:
        clock_min, clock_max = clock_max, clock_min
    alpha_min = _float_setting(raw, "alpha_min", 0.15, 0.05, 1.0)
    lock_min = _float_setting(raw, "lock_fade_min", 0.1, 0.05, 1.0)
    auto_max = _int_setting(raw, "auto_delete_max_days", 3650, 0, 100000)
    first_sec = _float_setting(raw, "task_check_first_seconds", 2, 0.5, 3600)
    interval_sec = _float_setting(raw, "task_check_interval_seconds", 10, 0.5, 3600)
    return {
        "max_days": _int_setting(raw, "max_days", 1000, 1, 100000),
        "snap_distance": _int_setting(raw, "snap_distance", 12, 0, 200),
        "font_size_min": font_min,
        "font_size_max": font_max,
        "default_font_size": _int_setting(
            raw, "default_font_size", 25, font_min, font_max),
        "clock_size_min": clock_min,
        "clock_size_max": clock_max,
        "default_clock_size": _int_setting(
            raw, "default_clock_size", 9, clock_min, clock_max),
        "alpha_min": alpha_min,
        "default_alpha": _float_setting(
            raw, "default_alpha", 0.72, alpha_min, 1.0),
        "lock_fade_min": lock_min,
        "default_lock_fade": _float_setting(
            raw, "default_lock_fade", 0.6, lock_min, 1.0),
        "auto_delete_default": _int_setting(
            raw, "default_auto_delete_days", 0, 0, auto_max),
        "auto_delete_max": max(1, auto_max),
        "task_check_first_ms": int(first_sec * 1000),
        "task_check_ms": int(interval_sec * 1000),
    }


SETTINGS = _load_settings()


# --------------------------------------------------------------------------- #
# 版本与基础常量
# --------------------------------------------------------------------------- #
APP_VERSION = "Beta 0.9"
APP_NAME = "无名小工具"
AUTHOR_NAME = "四天不晚"
MAX_DAYS = SETTINGS["max_days"]

# Beta 0.9：条目字号范围扩大；顶部时间单独控制字号
FONT_SIZE_MIN = SETTINGS["font_size_min"]
FONT_SIZE_MAX = SETTINGS["font_size_max"]
FONT_SIZE_DEFAULT = SETTINGS["default_font_size"]
CLOCK_SIZE_MIN = SETTINGS["clock_size_min"]
CLOCK_SIZE_MAX = SETTINGS["clock_size_max"]
CLOCK_SIZE_DEFAULT = SETTINGS["default_clock_size"]

# 拖动时距屏幕边缘小于该值即吸附
SNAP_DISTANCE = SETTINGS["snap_distance"]

# 透明度、锁定虚化与自动删除的默认值 / 下限（可在 settings.ini 修改）
ALPHA_MIN = SETTINGS["alpha_min"]
ALPHA_DEFAULT = SETTINGS["default_alpha"]
LOCK_FADE_MIN = SETTINGS["lock_fade_min"]
LOCK_FADE_DEFAULT = SETTINGS["default_lock_fade"]
AUTO_DELETE_DEFAULT = SETTINGS["auto_delete_default"]
AUTO_DELETE_MAX = SETTINGS["auto_delete_max"]

# 任务规则轮询：首次等待 / 检查间隔（毫秒）
TASK_CHECK_FIRST_MS = SETTINGS["task_check_first_ms"]
TASK_CHECK_MS = SETTINGS["task_check_ms"]

# 锁标可放置的位置（单选）
LOCK_MARKS = (
    "time_before", "time_after",
    "item_before", "item_middle", "item_after",
)

# Beta 0.9：任务设置可执行的动作，以及快捷窗口位置
TASK_ACTIONS = ("hide", "show", "lock", "unlock", "move", "fade", "quit")
WINDOW_PRESETS = (
    "top_left", "top_center", "top_right", "bottom_left", "bottom_right",
)

BG_DARK = "#12161c"
BG_PANEL = "#1b2027"
FG_MAIN = "#e8eef5"
FG_SUB = "#8b9bab"
ACCENT = "#4fc3f7"
OVERDUE = "#ef5350"
ENTRY_BG = "#0e1218"
LINK_COLOR = "#5ec2ff"
TRANSPARENT_KEY = "#010203"
GLASS_EDGE = "#39434f"
BTN_BG = "#2a323c"
BTN_HOVER = "#3a4550"
BTN_PRIMARY = "#2f6fb5"
BTN_PRIMARY_HOVER = "#3b82d1"

DEFAULT_COLORS = {
    "today": "#ffffff",
    "3": "#ef5350",
    "7": "#f06292",
    "30": "#ffca28",
    "365": "#42a5f5",
    "1000": "#ffffff",
}
RANGE_KEYS = ["today", "3", "7", "30", "365", "1000"]


# --------------------------------------------------------------------------- #
# 主题（Beta 0.9）：深色 / 浅色两套色板
# --------------------------------------------------------------------------- #
THEME_NAMES = ("dark", "light")

THEMES = {
    "dark": {
        "BG_DARK": BG_DARK,
        "BG_PANEL": BG_PANEL,
        "FG_MAIN": FG_MAIN,
        "FG_SUB": FG_SUB,
        "ACCENT": ACCENT,
        "OVERDUE": OVERDUE,
        "ENTRY_BG": ENTRY_BG,
        "GLASS_EDGE": GLASS_EDGE,
        "BTN_BG": BTN_BG,
        "BTN_HOVER": BTN_HOVER,
        "BTN_PRIMARY": BTN_PRIMARY,
        "BTN_PRIMARY_HOVER": BTN_PRIMARY_HOVER,
        "LINK_COLOR": LINK_COLOR,
        "DEFAULT_COLORS": dict(DEFAULT_COLORS),
    },
    "light": {
        "BG_DARK": "#e9eef5",
        "BG_PANEL": "#ffffff",
        "FG_MAIN": "#1f2937",
        "FG_SUB": "#64748b",
        "ACCENT": "#2d8fd5",
        "OVERDUE": "#d93025",
        "ENTRY_BG": "#eef3f8",
        "GLASS_EDGE": "#b9c6d4",
        "BTN_BG": "#e2e9f1",
        "BTN_HOVER": "#d2dde9",
        "BTN_PRIMARY": "#2f6fb5",
        "BTN_PRIMARY_HOVER": "#3b82d1",
        "LINK_COLOR": "#1a66b3",
        "DEFAULT_COLORS": {
            "today": "#1f2937",
            "3": "#d32f2f",
            "7": "#c2185b",
            "30": "#b26a00",
            "365": "#1565c0",
            "1000": "#1f2937",
        },
    },
}


def apply_theme(name):
    """切换全局色板，并同步已导入常量的模块（弹窗等）。"""
    global BG_DARK, BG_PANEL, FG_MAIN, FG_SUB, ACCENT, OVERDUE
    global ENTRY_BG, GLASS_EDGE, BTN_BG, BTN_HOVER
    global BTN_PRIMARY, BTN_PRIMARY_HOVER, LINK_COLOR

    key = name if name in THEMES else "dark"
    palette = THEMES[key]
    BG_DARK = palette["BG_DARK"]
    BG_PANEL = palette["BG_PANEL"]
    FG_MAIN = palette["FG_MAIN"]
    FG_SUB = palette["FG_SUB"]
    ACCENT = palette["ACCENT"]
    OVERDUE = palette["OVERDUE"]
    ENTRY_BG = palette["ENTRY_BG"]
    GLASS_EDGE = palette["GLASS_EDGE"]
    BTN_BG = palette["BTN_BG"]
    BTN_HOVER = palette["BTN_HOVER"]
    BTN_PRIMARY = palette["BTN_PRIMARY"]
    BTN_PRIMARY_HOVER = palette["BTN_PRIMARY_HOVER"]
    LINK_COLOR = palette["LINK_COLOR"]
    # 就地更新，保证其他模块持有的 dict 引用同步生效
    DEFAULT_COLORS.clear()
    DEFAULT_COLORS.update(palette["DEFAULT_COLORS"])

    try:
        import dialogs
        dialogs.sync_theme()
    except Exception:
        pass
    return key

BILI_URL = "https://space.bilibili.com/2061499488"
AFDIAN_URL = "https://ifdian.net/a/wmxgj"
QQ_FEEDBACK = ("823223052", "https://qm.qq.com/q/livvSfQFfG", "无名小工具反馈群")
QQ_CHAT = ("684287871", "https://qm.qq.com/q/1Q95hMYAxG", "无名小工具交流群")
GITHUB_URL = "https://github.com/mcklmck214/desktop-countdown"

WEEKDAY_CN = ("一", "二", "三", "四", "五", "六", "日")


# --------------------------------------------------------------------------- #
# 字体（运行时探测，高分屏 / 跨平台）
# --------------------------------------------------------------------------- #
if sys.platform.startswith("win"):
    UI_FONT = "Microsoft YaHei UI"
elif sys.platform == "darwin":
    UI_FONT = "PingFang SC"
else:
    UI_FONT = "Noto Sans CJK SC"

UI_FONT_FALLBACK = UI_FONT


def get_safe_font(root=None):
    """探测可用字体：微软雅黑 → 苹方 → Noto Sans CJK SC → 系统默认。

    PyInstaller 打包后 tkinter.font.families() 可能失败或返回空列表，
    因此全程 try/except，最差也返回平台默认字体，绝不返回空字符串。
    """
    try:
        import tkinter.font as tkfont
        families = set(tkfont.families(root))
    except Exception:
        families = set()
    for name in ("Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC",
                 "Noto Sans CJK SC", "Noto Sans SC", "WenQuanYi Micro Hei"):
        if name in families:
            return name
    try:
        import tkinter.font as tkfont
        family = tkfont.nametofont("TkDefaultFont", root=root).actual("family")
        if family:
            return family
    except Exception:
        pass
    return UI_FONT_FALLBACK


def set_ui_font(root=None):
    """探测并更新全局字体，返回字体名；dialogs 模块由主程序同步。"""
    global UI_FONT
    UI_FONT = get_safe_font(root)
    return UI_FONT


# --------------------------------------------------------------------------- #
# 界面辅助
# --------------------------------------------------------------------------- #
def range_key_for(r):
    if r <= 0:
        return "today"
    if r <= 3:
        return "3"
    if r <= 7:
        return "7"
    if r <= 30:
        return "30"
    if r <= 365:
        return "365"
    return "1000"


def default_color_for(r, overrides):
    if r < 0:
        return OVERDUE
    key = range_key_for(r)
    return overrides.get(key) or DEFAULT_COLORS.get(key) or FG_MAIN


def make_button(parent, text, command, primary=False, **kw):
    """统一按钮入口：Beta 0.9 起使用圆角 Canvas 按钮。"""
    from ui_kit import RoundedButton
    return RoundedButton(parent, text=text, command=command,
                         primary=primary, **kw)


def center_window(win, parent=None):
    win.update_idletasks()
    w, h = win.winfo_reqwidth(), win.winfo_reqheight()
    sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
    if parent is not None:
        try:
            px, py = parent.winfo_rootx(), parent.winfo_rooty()
            pw = parent.winfo_width()
            x = px - w - 20
            if x < 10:
                x = px + pw + 20
            y = py
        except tk.TclError:
            x = (sw - w) // 2
            y = (sh - h) // 2
    else:
        x = (sw - w) // 2
        y = (sh - h) // 2
    x = max(10, min(x, sw - w - 10))
    y = max(10, min(y, sh - h - 10))
    win.geometry(f"+{x}+{y}")
