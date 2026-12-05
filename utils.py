#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
无名小工具 · 通用工具函数（Beta 0.4）
路径定位、日期解析、剩余天数计算、开机自启动。
"""

import atexit
import logging
import os
import re
import subprocess
import sys
from datetime import date, datetime, timedelta


def home_dir():
    return os.path.expanduser("~")


def app_dir():
    """程序所在目录：打包后为 exe 所在目录，源码运行时为脚本所在目录。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def resource_dir():
    """资源目录：打包后为 _MEIPASS，源码运行时为脚本所在目录。"""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", app_dir())
    return app_dir()


def _launch_command():
    """开机自启动命令：打包后直接指向 exe；源码运行时优先用 pythonw 避免弹黑窗。"""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = sys.executable
    if sys.platform.startswith("win"):
        quiet = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(quiet):
            exe = quiet
    # sys.argv[0] 是入口脚本，避免注册成 utils.py
    return f'"{exe}" "{os.path.abspath(sys.argv[0])}"'


def today():
    return datetime.now().date()


def list_running_processes():
    """返回当前运行的进程名集合（小写，纯标准库实现，跨平台）。"""
    names = set()
    try:
        if sys.platform.startswith("win"):
            # Windows: tasklist /nh /fo csv，输出为 gbk 编码
            out = subprocess.run(
                ["tasklist", "/nh", "/fo", "csv"],
                capture_output=True, creationflags=0x08000000,
            ).stdout
            text = out.decode("gbk", errors="ignore")
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith('"') is False:
                    continue
                # CSV 第一列是进程名，带引号
                parts = line.split('","')
                if parts:
                    name = parts[0].lstrip('"').rstrip('"')
                    if name:
                        names.add(name.lower())
        else:
            # Linux / macOS: 遍历 /proc 或 ps
            if os.path.isdir("/proc"):
                for entry in os.listdir("/proc"):
                    if not entry.isdigit():
                        continue
                    try:
                        with open(os.path.join("/proc", entry, "comm"), "r") as f:
                            comm = f.read().strip()
                        if comm:
                            names.add(comm.lower())
                    except OSError:
                        continue
            else:
                out = subprocess.run(
                    ["ps", "-eo", "comm="], capture_output=True, text=True,
                ).stdout
                for line in out.splitlines():
                    comm = line.strip()
                    if comm:
                        names.add(comm.lower())
    except Exception:
        pass
    return names


def any_process_running(app_names):
    """app_names 为进程名列表（大小写不敏感），任一在运行返回 True。"""
    if not app_names:
        return False
    running = list_running_processes()
    targets = {n.lower() for n in app_names if n}
    return bool(running & targets)


# --------------------------------------------------------------------------- #
# Windows 系统集成：DPI 感知、窗口阴影、多显示器
# --------------------------------------------------------------------------- #
def enable_dpi_awareness():
    """开启高分屏 DPI 感知，避免 4K / 150% 缩放下界面被系统拉伸变糊。

    优先逐显示器 V2（跨不同 DPI 的屏幕也不会被位图拉伸），
    其次系统级 DPI 感知，最后退回旧 API。必须在创建任何 Tk 窗口之前调用。
    """
    if not sys.platform.startswith("win"):
        return False
    import ctypes
    user32 = ctypes.windll.user32
    try:
        # Win10 1703+：PER_MONITOR_AWARE_V2
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return True
    except Exception:
        pass
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(1) == 0:
            return True
    except Exception:
        pass
    try:
        if user32.SetProcessDPIAware():
            return True
    except Exception:
        pass
    try:
        # 以上都失败通常说明已被 manifest 设为感知，检查实际状态
        value = ctypes.c_int()
        ctypes.windll.shcore.GetProcessDpiAwareness(None, ctypes.byref(value))
        return value.value != 0
    except Exception:
        return False


def _window_hwnd(window):
    """取 Tk 窗口对应的真实 HWND（Tk 会多包一层 wrapper，优先取父窗口）。"""
    try:
        import ctypes
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        return hwnd or window.winfo_id()
    except Exception:
        return None


def enable_dwm_shadow(window, enable=True):
    """给无边框窗口补回系统级阴影。

    做法与 Electron 的 frameless 窗口一致：把 DWM 边框向客户区延伸 1px，
    让系统重新绘制窗口阴影；对 -transparentcolor 的层叠窗口同样有效。
    enable=False 时把边框延伸量归零（无边无底样式用，去掉阴影轮廓）。
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes

        class MARGINS(ctypes.Structure):
            _fields_ = [
                ("cxLeftWidth", ctypes.c_int),
                ("cxRightWidth", ctypes.c_int),
                ("cyTopHeight", ctypes.c_int),
                ("cyBottomHeight", ctypes.c_int),
            ]

        hwnd = _window_hwnd(window)
        if not hwnd:
            return False
        m = 1 if enable else 0
        margins = MARGINS(m, m, m, m)
        ctypes.windll.dwmapi.DwmExtendFrameIntoClientArea(
            hwnd, ctypes.byref(margins))
        return True
    except Exception as exc:
        print("启用系统阴影失败:", exc, file=sys.stderr)
        return False


def enable_rounded_corners(window, enable=True):
    """Windows 11：让无边框窗口使用系统圆角（旧系统静默失败）。"""
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        hwnd = _window_hwnd(window)
        if not hwnd:
            return False
        pref = ctypes.c_int(2 if enable else 1)  # DWMWCP_ROUND / DONOTROUND
        ok = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 33, ctypes.byref(pref), ctypes.sizeof(pref))
        return ok == 0
    except Exception:
        return False


def set_click_through(window, enable):
    """锁定时让整个窗口鼠标穿透（点击落到下层界面）；非 Windows 优雅跳过。

    通过 WS_EX_TRANSPARENT | WS_EX_LAYERED 扩展样式实现；
    关闭时只清除 TRANSPARENT 位（LAYERED 交给 Tk 的 -transparentcolor 管理）。
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        import ctypes
        GWL_EXSTYLE = -20
        WS_EX_LAYERED = 0x00080000
        WS_EX_TRANSPARENT = 0x00000020
        hwnd = _window_hwnd(window)
        if not hwnd:
            return False
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        if enable:
            style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
        else:
            style &= ~WS_EX_TRANSPARENT
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
        return True
    except Exception as exc:
        print("设置鼠标穿透失败:", exc, file=sys.stderr)
        return False


def monitor_work_area(x, y):
    """返回距离 (x, y) 最近的显示器工作区 (left, top, right, bottom)。

    非 Windows 或调用失败返回 None。
    """
    if not sys.platform.startswith("win"):
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
            ]

        MONITOR_DEFAULTTONEAREST = 2
        point = wintypes.POINT(int(x), int(y))
        hmon = ctypes.windll.user32.MonitorFromPoint(point, MONITOR_DEFAULTTONEAREST)
        if not hmon:
            return None
        info = MONITORINFO()
        info.cbSize = ctypes.sizeof(MONITORINFO)
        if not ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            return None
        r = info.rcWork
        return (r.left, r.top, r.right, r.bottom)
    except Exception:
        return None


_x11_workarea_cache = None


def _x11_workarea():
    """读取 X11 的 _NET_WORKAREA（已扣除面板/任务栏），返回 (left, top, right, bottom)。

    非 X11 环境、无 xprop 或读取失败返回 None。结果缓存进程内。
    """
    global _x11_workarea_cache
    if _x11_workarea_cache is not None:
        return _x11_workarea_cache
    if sys.platform.startswith("win"):
        return None
    try:
        import subprocess
        out = subprocess.run(
            ["xprop", "-root", "_NET_WORKAREA"],
            capture_output=True, text=True, timeout=3,
        ).stdout
        m = re.search(r"_NET_WORKAREA\(CARDINAL\) =\s*(-?\d+),\s*(-?\d+),\s*(\d+),\s*(\d+)", out)
        if not m:
            return None
        left, top, w, h = (int(m.group(i)) for i in range(1, 5))
        _x11_workarea_cache = (left, top, left + w, top + h)
        return _x11_workarea_cache
    except Exception:
        return None


def work_area_for(x, y, w, h, fallback=None):
    """返回距窗口中心最近显示器的工作区 (left, top, right, bottom)。

    非 Windows / 无 X11 信息时退回 fallback 指定的主屏尺寸。
    """
    area = monitor_work_area(x + w // 2, y + h // 2) or monitor_work_area(x, y)
    if area is None:
        area = _x11_workarea()
    if area is None and fallback:
        sw, sh = fallback
        area = (0, 0, sw, sh)
    return area


def clamp_to_work_area(x, y, w, h, fallback=None):
    """把窗口位置钳制到所在显示器的工作区内，支持副屏负坐标。

    Linux 优先使用 _NET_WORKAREA（扣除面板），fallback 为主屏尺寸 (sw, sh)，
    仅在拿不到显示器信息时使用。
    """
    area = work_area_for(x, y, w, h, fallback)
    if area is None:
        return (max(0, int(x)), max(0, int(y)))
    left, top, right, bottom = area
    max_x = max(left, right - w)
    max_y = max(top, bottom - h)
    return (max(left, min(int(x), max_x)), max(top, min(int(y), max_y)))


def parse_date_str(text):
    s = text.strip()
    if not s:
        raise ValueError("date_empty")
    m = re.match(r"^(\d{4})\s*\D+\s*(\d{1,2})\s*\D+\s*(\d{1,2})\s*\D*$", s)
    if m is None:
        m = re.match(r"^(\d{4})(\d{2})(\d{2})$", s)
    if m is None:
        raise ValueError("date_format")
    try:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    except ValueError:
        raise ValueError("date_invalid")


def item_remaining(item, t=None):
    t = t or today()
    if item.get("mode") == "date":
        d = date.fromisoformat(item["date"])
    else:
        base = date.fromisoformat(item.get("base") or t.isoformat())
        d = base + timedelta(days=int(item.get("days", 0)))
    return (d - t).days


def set_auto_start(enable):
    if sys.platform.startswith("win"):
        try:
            import winreg
            key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
            except FileNotFoundError:
                key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path)
            name = "DesktopCountdown"
            if enable:
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, _launch_command())
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception as exc:
            print("设置开机自启动失败:", exc, file=sys.stderr)
    elif sys.platform == "darwin":
        pass
    else:
        autostart = os.path.join(home_dir(), ".config", "autostart")
        try:
            os.makedirs(autostart, exist_ok=True)
        except OSError:
            return
        desktop = os.path.join(autostart, "desktop_countdown.desktop")
        if enable:
            try:
                with open(desktop, "w", encoding="utf-8") as f:
                    f.write(
                        "[Desktop Entry]\n"
                        "Type=Application\n"
                        "Name=无名小工具\n"
                        f"Exec={_launch_command()}\n"
                        "X-GNOME-Autostart-enabled=true\n"
                    )
            except OSError:
                pass
        else:
            try:
                os.remove(desktop)
            except OSError:
                pass


# --------------------------------------------------------------------------- #
# 日志（Beta 0.9：每次运行单独文件，含启动与退出信息）
# --------------------------------------------------------------------------- #
LOG = logging.getLogger("wmxgj")
LOG_PATH = ""

_LEVEL_CN = {
    logging.DEBUG: "调试",
    logging.INFO: "信息",
    logging.WARNING: "警告",
    logging.ERROR: "错误",
    logging.CRITICAL: "严重",
}
_EXIT_MARK = "退出原因："
_LOG_CLOSED = False
_UNCAUGHT = False
_ATEXIT_REGISTERED = False


class _DialogLogFormatter(logging.Formatter):
    """把级别输出成 [WARNING] 警告 的中英组合。"""

    def format(self, record):
        record.level_cn = _LEVEL_CN.get(record.levelno, record.levelname)
        return super().format(record)


def _append_footer(path, ended, reason):
    """在日志末尾追加退出日期、时间与原因。"""
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("退出日期：%s\n" % ended.strftime("%Y-%m-%d"))
            f.write("退出时间：%s\n" % ended.strftime("%H:%M:%S"))
            f.write("退出原因：%s\n" % reason)
            f.write("=" * 60 + "\n")
        return True
    except OSError:
        return False


def _finalize_previous_log(log_dir, current_path):
    """上次运行若没有正常写入退出信息（被杀 / 关机 / 崩溃），
    在下次启动时按文件最后修改时间补记，保证每份日志都有结尾。"""
    try:
        names = [n for n in os.listdir(log_dir)
                 if n.startswith("dialog_") and n.endswith("_wmxgj.log")]
    except OSError:
        return
    candidates = []
    for name in names:
        path = os.path.join(log_dir, name)
        if os.path.abspath(path) == os.path.abspath(current_path):
            continue
        try:
            candidates.append((os.path.getmtime(path), path))
        except OSError:
            pass
    if not candidates:
        return
    _, prev = max(candidates)
    try:
        with open(prev, "r", encoding="utf-8", errors="ignore") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - 4096))
            tail = f.read()
    except OSError:
        return
    if _EXIT_MARK in tail:
        return
    try:
        ended = datetime.fromtimestamp(os.path.getmtime(prev))
    except (OSError, ValueError):
        ended = datetime.now()
    _append_footer(prev, ended,
                   "未正常退出（可能被强制结束、电脑关机或异常崩溃）")


def _log_callback_exception(self, exc, val, tb):
    """Tkinter 回调内未捕获异常 → 记入日志。"""
    LOG.error("界面回调异常: %s", val, exc_info=(exc, val, tb))


def _log_excepthook(t, v, tb):
    """主线程未捕获异常 → 记入日志，进程结束原因标记为异常。"""
    global _UNCAUGHT
    _UNCAUGHT = True
    LOG.error("未捕获异常: %s", v, exc_info=(t, v, tb))


def _atexit_shutdown():
    """解释器正常收尾但没走 quit_app 时的兜底（如被系统结束）。"""
    if _UNCAUGHT:
        shutdown_logging("程序异常退出（未捕获异常）")
    else:
        shutdown_logging("程序结束（未记录到退出命令，可能被强制结束或电脑关机）")


def get_log_path():
    """返回本次运行的日志文件路径（未初始化时为空字符串）。"""
    return LOG_PATH


def shutdown_logging(reason="程序退出"):
    """写入退出信息并关闭日志文件；重复调用只生效一次。"""
    global _LOG_CLOSED
    if _LOG_CLOSED:
        return
    _LOG_CLOSED = True
    if not LOG_PATH:
        return
    for handler in list(LOG.handlers):
        try:
            handler.flush()
        except Exception:
            pass
    _append_footer(LOG_PATH, datetime.now(), reason)
    for handler in list(LOG.handlers):
        try:
            handler.close()
        except Exception:
            pass
        LOG.removeHandler(handler)


def setup_logging(log_dir, version=""):
    """初始化日志：log_dir/dialog_日期_时间_wmxgj.log，单次运行单文件。"""
    global LOG_PATH, _LOG_CLOSED, _ATEXIT_REGISTERED
    _LOG_CLOSED = False
    started = datetime.now()
    file_name = "dialog_%s_%s_wmxgj.log" % (
        started.strftime("%Y-%m-%d"), started.strftime("%H-%M-%S"))
    try:
        os.makedirs(log_dir, exist_ok=True)
        LOG_PATH = os.path.join(log_dir, file_name)
        _finalize_previous_log(log_dir, LOG_PATH)
        for handler in list(LOG.handlers):
            try:
                handler.close()
            except Exception:
                pass
            LOG.removeHandler(handler)
        with open(LOG_PATH, "w", encoding="utf-8") as f:
            f.write("=" * 60 + "\n")
            f.write("无名小工具 运行日志\n")
            f.write("启动日期：%s\n" % started.strftime("%Y-%m-%d"))
            f.write("启动时间：%s\n" % started.strftime("%H:%M:%S"))
            if version:
                f.write("程序版本：%s\n" % version)
            f.write("=" * 60 + "\n")
        handler = logging.FileHandler(LOG_PATH, mode="a", encoding="utf-8")
        handler.setFormatter(_DialogLogFormatter(
            "%(asctime)s [%(levelname)s] %(level_cn)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S"))
        LOG.setLevel(logging.INFO)
        LOG.propagate = False
        LOG.addHandler(handler)
    except OSError as exc:
        print("初始化日志失败:", exc, file=sys.stderr)
        LOG_PATH = ""
        return
    sys.excepthook = _log_excepthook
    try:
        import tkinter as _tk
        _tk.Tk.report_callback_exception = _log_callback_exception
    except Exception:
        pass
    if not _ATEXIT_REGISTERED:
        atexit.register(_atexit_shutdown)
        _ATEXIT_REGISTERED = True
    LOG.info("日志初始化完成：%s", LOG_PATH)
