#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
无名小工具 · 配置存储（Beta 0.4）
存档路径解析（含便携模式）、配置读写。
"""

import json
import os
import shutil
import sys
import uuid

from utils import app_dir, home_dir, today
from config import (
    FONT_SIZE_MIN, FONT_SIZE_MAX, CLOCK_SIZE_MIN, CLOCK_SIZE_MAX, LOCK_MARKS,
    TASK_ACTIONS, WINDOW_PRESETS, FONT_SIZE_DEFAULT, CLOCK_SIZE_DEFAULT,
    ALPHA_DEFAULT, LOCK_FADE_DEFAULT, LOCK_FADE_MIN, AUTO_DELETE_DEFAULT,
    AUTO_DELETE_MAX,
)

PORTABLE_FLAG = "portable.txt"
CONFIG_NAME = ".desktop_countdown.json"


def appdata_dir():
    """应用数据目录：Windows 为 %APPDATA%\\wmxgj，Linux 为 ~/.local/share/wmxgj。"""
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or home_dir()
    elif sys.platform == "darwin":
        base = os.path.join(home_dir(), "Library", "Application Support")
    else:
        base = (os.environ.get("XDG_DATA_HOME")
                or os.path.join(home_dir(), ".local", "share"))
    return os.path.join(base, "wmxgj")


def _bootstrap_path():
    return os.path.join(home_dir(), ".desktop_countdown_dir.json")


def _flag_path():
    return os.path.join(app_dir(), PORTABLE_FLAG)


def is_portable():
    """程序目录下存在 portable.txt 即视为便携模式。"""
    return os.path.exists(_flag_path())


def _bootstrap_dir():
    """读取上次自定义的存档目录，无效则返回 None。"""
    bp = _bootstrap_path()
    if not os.path.exists(bp):
        return None
    try:
        with open(bp, "r", encoding="utf-8") as f:
            d = json.load(f).get("save_dir")
    except Exception:
        return None
    if d and os.path.isdir(d):
        return d
    return None


def get_save_dir():
    if is_portable():
        return app_dir()
    return _bootstrap_dir() or appdata_dir()


def get_config_path():
    return os.path.join(get_save_dir(), CONFIG_NAME)


def set_save_dir(new_dir):
    old_path = get_config_path()
    new_path = os.path.join(new_dir, CONFIG_NAME)
    if os.path.abspath(old_path) != os.path.abspath(new_path):
        try:
            if os.path.exists(old_path) and not os.path.exists(new_path):
                shutil.copy2(old_path, new_path)
        except OSError:
            pass
    try:
        with open(_bootstrap_path(), "w", encoding="utf-8") as f:
            json.dump({"save_dir": new_dir}, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def set_portable(enable):
    """开启/关闭便携模式，并把现有存档迁移到新的存档目录。"""
    old_dir = get_save_dir()
    flag = _flag_path()
    if enable:
        with open(flag, "w", encoding="utf-8") as f:
            f.write("portable\n")
        new_dir = app_dir()
    else:
        try:
            os.remove(flag)
        except FileNotFoundError:
            pass
        new_dir = _bootstrap_dir() or home_dir()

    if os.path.abspath(old_dir) != os.path.abspath(new_dir):
        src = os.path.join(old_dir, CONFIG_NAME)
        dst = os.path.join(new_dir, CONFIG_NAME)
        try:
            if os.path.exists(src) and not os.path.exists(dst):
                shutil.copy2(src, dst)
        except OSError:
            pass
    return new_dir


def migrate_legacy_config():
    """旧版本（Beta 0.4 及以前）把存档放在用户主目录；
    首次运行新版时把它复制到当前存档位置（保留原文件作备份）。"""
    new_path = get_config_path()
    if os.path.exists(new_path):
        return
    old_path = os.path.join(home_dir(), CONFIG_NAME)
    if os.path.abspath(old_path) == os.path.abspath(new_path):
        return
    try:
        if os.path.exists(old_path):
            os.makedirs(os.path.dirname(new_path), exist_ok=True)
            shutil.copy2(old_path, new_path)
            print("已迁移旧存档:", old_path, "->", new_path)
    except OSError as exc:
        print("迁移旧存档失败:", exc, file=sys.stderr)


def get_log_dir(cfg=None):
    """日志目录：配置了 log_dir 用之，否则为存档目录下的 logs。"""
    if cfg and cfg.get("log_dir"):
        return cfg["log_dir"]
    return os.path.join(get_save_dir(), "logs")


def default_config():
    t = today().isoformat()
    return {
        "alpha": ALPHA_DEFAULT,
        "font_size": FONT_SIZE_DEFAULT,
        "bg_mode": "panel",
        "win_style": "edge_plate",
        "linux_simple_plate": False,
        "edge_color": None,
        "plate_color": None,
        "style_version": 2,
        "locked": False,
        "topmost": True,
        "auto_start": False,
        "hidden": False,
        "x": None,
        "y": None,
        "text_color": None,
        "time_color": None,
        "menu_text_color": None,
        "log_dir": None,
        "timer_colors": {},
        "items": [],
        # Beta 0.9：任务设置（多规则，每条规则可指定作用条目）
        "task": {
            "enabled": False,
            "rules": [],
        },
        "language": "zh",
        # Beta 0.9：主题（dark / light）
        "theme": "dark",
        # Beta 0.9：顶部时间、锁标位置、锁定虚化、到期自动删除
        "show_clock": True,
        "clock_size": CLOCK_SIZE_DEFAULT,
        "lock_mark": "time_after",
        "lock_fade": LOCK_FADE_DEFAULT,
        "auto_delete_days": AUTO_DELETE_DEFAULT,
    }


def _normalize_task_rule(raw):
    """校验并补全一条任务规则；空 items 表示作用于全部条目。"""
    rule = {
        "apps": [],
        "action": "hide",
        "items": [],
        "preset": "top_right",
        "fade": LOCK_FADE_DEFAULT,
    }
    if not isinstance(raw, dict):
        return rule
    apps = raw.get("apps")
    if isinstance(apps, list):
        rule["apps"] = [str(a).strip() for a in apps
                        if isinstance(a, str) and a.strip()]
    if raw.get("action") in TASK_ACTIONS:
        rule["action"] = raw["action"]
    items = raw.get("items")
    if isinstance(items, list):
        rule["items"] = [str(i) for i in items if isinstance(i, str) and i]
    if raw.get("preset") in WINDOW_PRESETS:
        rule["preset"] = raw["preset"]
    try:
        fade = float(raw.get("fade", LOCK_FADE_DEFAULT))
    except (TypeError, ValueError):
        fade = LOCK_FADE_DEFAULT
    rule["fade"] = min(1.0, max(LOCK_FADE_MIN, fade))
    return rule


def load_config():
    cfg = default_config()
    path = get_config_path()
    if not os.path.exists(path):
        return cfg
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return cfg
    if not isinstance(data, dict):
        return cfg
    for k in ("alpha", "font_size", "bg_mode", "style_version", "locked", "topmost",
              "auto_start", "hidden", "x", "y", "text_color", "time_color",
              "menu_text_color", "log_dir", "win_style", "edge_color",
              "plate_color", "timer_colors", "language", "linux_simple_plate",
              "show_clock", "clock_size", "lock_mark", "lock_fade",
              "auto_delete_days", "task", "theme"):
        if k in data:
            cfg[k] = data[k]
    # 旧版存档只有 transparent_bg，未迁移时统一按新版默认（深色底板）显示
    if cfg.get("bg_mode") not in ("panel", "transparent"):
        cfg["bg_mode"] = "panel"
    # 窗口类型（Beta 0.5）：旧档无此键时由 bg_mode 自动映射
    # panel（有边有底）→ edge_plate；transparent（无边无底）→ none
    if "win_style" not in data:
        cfg["win_style"] = ("none" if cfg.get("bg_mode") == "transparent"
                            else "edge_plate")
    if cfg.get("win_style") not in ("edge_plate", "edge_only", "none"):
        cfg["win_style"] = "edge_plate"
    # 仍然是旧默认透明度 0.90 的，跟新默认一起变薄（用户手动调过的不动）
    if "style_version" not in data:
        try:
            if float(cfg.get("alpha", ALPHA_DEFAULT)) == 0.9:
                cfg["alpha"] = ALPHA_DEFAULT
        except (TypeError, ValueError):
            cfg["alpha"] = ALPHA_DEFAULT
    if isinstance(data.get("items"), list):
        cfg["items"] = [
            it for it in data["items"]
            if isinstance(it, dict) and it.get("name") and it.get("mode") in ("days", "date")
        ]
        # Beta 0.9：单条目字体字段校验（None 表示跟随全局）
        for it in cfg["items"]:
            fam = it.get("font_family")
            it["font_family"] = fam.strip() if isinstance(fam, str) and fam.strip() else None
            try:
                size = int(it.get("font_size"))
                if not (FONT_SIZE_MIN <= size <= FONT_SIZE_MAX):
                    size = None
            except (TypeError, ValueError):
                size = None
            it["font_size"] = size
            if it.get("font_bold") not in ("on", "off"):
                it["font_bold"] = None
            # Beta 0.9：稳定 ID，供任务规则指定作用条目
            if not isinstance(it.get("id"), str) or not it["id"]:
                it["id"] = uuid.uuid4().hex
    # Beta 0.9：任务设置（多规则）；旧版单任务 / auto_hide 自动迁移为一条规则
    task = data.get("task")
    # 必须先取出原始 rules：task_cfg 可能与 task 是同一对象，setdefault 会污染判断
    raw_rules = task.get("rules") if isinstance(task, dict) else None
    if not isinstance(cfg.get("task"), dict):
        cfg["task"] = {"enabled": False, "rules": []}
    task_cfg = cfg["task"]
    task_cfg.setdefault("enabled", False)
    if isinstance(task, dict) and isinstance(task.get("enabled"), bool):
        task_cfg["enabled"] = task["enabled"]

    if isinstance(raw_rules, list):
        task_cfg["rules"] = [_normalize_task_rule(r)
                             for r in raw_rules if isinstance(r, dict)]
    elif isinstance(task, dict) and (task.get("apps") or task.get("action")):
        # Beta 0.9 早期单任务结构
        task_cfg["rules"] = [_normalize_task_rule(task)]
    else:
        ah = data.get("auto_hide")
        if isinstance(ah, dict):
            if isinstance(ah.get("enabled"), bool):
                task_cfg["enabled"] = ah["enabled"]
            if isinstance(ah.get("apps"), list):
                task_cfg["rules"] = [_normalize_task_rule(
                    {"apps": ah["apps"], "action": "hide"})]
    if not isinstance(task_cfg.get("rules"), list):
        task_cfg["rules"] = []
    # 去掉旧版单任务字段，统一使用 rules
    for legacy_key in ("apps", "action", "preset", "fade"):
        task_cfg.pop(legacy_key, None)
    # Beta 0.7：多语言，无效值回退 zh
    if cfg.get("language") not in ("zh", "en", "ja"):
        cfg["language"] = "zh"
    # Beta 0.9：主题，无效值回退深色
    if cfg.get("theme") not in ("dark", "light"):
        cfg["theme"] = "dark"
    # Beta 0.9：顶部时间 / 锁标 / 虚化 / 自动删除
    if not isinstance(cfg.get("show_clock"), bool):
        cfg["show_clock"] = True
    try:
        clock_size = int(cfg.get("clock_size", CLOCK_SIZE_DEFAULT))
    except (TypeError, ValueError):
        clock_size = CLOCK_SIZE_DEFAULT
    cfg["clock_size"] = max(CLOCK_SIZE_MIN, min(CLOCK_SIZE_MAX, clock_size))
    if cfg.get("lock_mark") not in LOCK_MARKS:
        cfg["lock_mark"] = "time_after"
    try:
        lock_fade = float(cfg.get("lock_fade", LOCK_FADE_DEFAULT))
    except (TypeError, ValueError):
        lock_fade = LOCK_FADE_DEFAULT
    cfg["lock_fade"] = min(1.0, max(LOCK_FADE_MIN, lock_fade))
    try:
        auto_days = int(cfg.get("auto_delete_days", AUTO_DELETE_DEFAULT))
    except (TypeError, ValueError):
        auto_days = AUTO_DELETE_DEFAULT
    cfg["auto_delete_days"] = max(0, min(AUTO_DELETE_MAX, auto_days))
    return cfg


def save_config(cfg):
    path = get_config_path()
    tmp = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError as exc:
        print("保存配置失败:", exc, file=sys.stderr)
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass


# --------------------------------------------------------------------------- #
# 单实例锁（跨平台文件锁：Windows 用 msvcrt，Unix 用 fcntl）
# --------------------------------------------------------------------------- #
LOCK_NAME = ".instance.lock"
_instance_lock_file = None


def _lock_path():
    d = get_save_dir()
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        pass
    return os.path.join(d, LOCK_NAME)


def _try_lock(file_obj):
    if sys.platform.startswith("win"):
        import msvcrt
        file_obj.seek(0)
        msvcrt.locking(file_obj.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(file_obj.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(file_obj):
    try:
        if sys.platform.startswith("win"):
            import msvcrt
            file_obj.seek(0)
            msvcrt.locking(file_obj.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(file_obj.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


def acquire_instance_lock():
    """尝试对存档目录下的锁文件加锁，判断是否已有实例在运行。

    返回 True 表示当前是首个实例（已持有锁）；
    返回 False 表示锁已被其他实例占用。
    若锁文件无法创建（例如只读目录），为避免阻塞启动仍返回 True。
    """
    global _instance_lock_file
    if _instance_lock_file is not None:
        return True
    try:
        f = open(_lock_path(), "a+", encoding="utf-8")
    except OSError:
        return True
    try:
        f.seek(0)
        if os.fstat(f.fileno()).st_size == 0:
            f.write("0")
            f.flush()
        _try_lock(f)
    except OSError:
        f.close()
        return False
    _instance_lock_file = f
    return True


def release_instance_lock():
    """释放单实例锁（关闭锁文件即解锁）。"""
    global _instance_lock_file
    if _instance_lock_file is None:
        return
    _unlock(_instance_lock_file)
    try:
        _instance_lock_file.close()
    except OSError:
        pass
    _instance_lock_file = None
