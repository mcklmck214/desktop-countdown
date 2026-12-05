#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
无名小工具 · 圆角控件库（Beta 0.9）
纯 tkinter Canvas 实现的圆角按钮、滑动条、滑动开关与分段滑动选择，
不依赖任何第三方库，兼容 Python 3.8+。
"""

import tkinter as tk
import tkinter.font as tkfont

import config


# --------------------------------------------------------------------------- #
# 基础绘制
# --------------------------------------------------------------------------- #
def _bg_of(parent):
    try:
        return parent.cget("bg")
    except (tk.TclError, AttributeError):
        return config.BG_PANEL


def _make_font(parent, size=10, weight="normal"):
    try:
        return tkfont.Font(root=parent, family=config.UI_FONT,
                           size=size, weight=weight)
    except tk.TclError:
        return tkfont.Font(family=config.UI_FONT, size=size, weight=weight)


def _round_rect(canvas, x1, y1, x2, y2, r, **kw):
    """圆角矩形（平滑多边形近似），返回画布对象 ID。"""
    r = max(0, min(r, (x2 - x1) / 2.0, (y2 - y1) / 2.0))
    points = (
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    )
    return canvas.create_polygon(points, smooth=True, **kw)


def _contrast_text(hex_color):
    """根据底色亮度自动选择黑/白文字。"""
    try:
        c = str(hex_color).lstrip("#")
        if len(c) == 3:
            c = "".join(ch * 2 for ch in c)
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    except (ValueError, IndexError):
        return "#ffffff"
    return "#101820" if (r * 299 + g * 587 + b * 114) / 1000 > 165 else "#ffffff"


def _clamp(value, low, high):
    return max(low, min(high, value))


# --------------------------------------------------------------------------- #
# 圆角按钮
# --------------------------------------------------------------------------- #
class RoundedButton(tk.Canvas):
    """圆角按钮；支持 text / state / command 的 configure，兼容原 tk.Button 用法。"""

    def __init__(self, parent, text="", command=None, primary=False,
                 fill_color=None, hover_color=None, text_color=None,
                 height=None, padx=14, radius=None, font_size=10, **kw):
        self._bg = kw.pop("bg", _bg_of(parent))
        self._text = str(text)
        self._command = command
        self._primary = bool(primary)
        self._state = kw.pop("state", "normal")
        self._fill_color = fill_color
        self._hover_color = hover_color
        self._text_color = text_color
        self._padx = padx
        self._font = _make_font(parent, font_size)
        text_h = self._font.metrics("linespace")
        h = int(height or max(28, text_h + 10))
        width_kw = kw.pop("width", None)
        self._auto_width = width_kw is None
        w = int(width_kw or self._font.measure(self._text) + padx * 2)
        super().__init__(parent, width=w, height=h, bg=self._bg,
                         highlightthickness=0, bd=0, **kw)
        self._radius = radius or max(6, min(12, h // 3))
        self._hover = False
        self._pressed = False
        self.configure(cursor="hand2" if self._state == "normal" else "arrow")
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._redraw()

    # -- 兼容 tk.Button 的常用接口 ------------------------------------------ #
    def configure(self, **kw):
        redraw = False
        if "text" in kw:
            self._text = str(kw.pop("text"))
            if getattr(self, "_auto_width", False):
                super().configure(
                    width=int(self._font.measure(self._text) + self._padx * 2))
            redraw = True
        if "state" in kw:
            self._state = kw.pop("state")
            super().configure(cursor="hand2" if self._state == "normal" else "arrow")
            redraw = True
        if "command" in kw:
            self._command = kw.pop("command")
        if "primary" in kw:
            self._primary = bool(kw.pop("primary"))
            redraw = True
        if kw:
            super().configure(**kw)
            redraw = True
        if redraw:
            self._redraw()

    config = configure

    def cget(self, key):
        if key == "text":
            return self._text
        if key == "state":
            return self._state
        return super().cget(key)

    def invoke(self):
        if self._state == "normal" and callable(self._command):
            self._command()

    # -- 绘制与交互 ---------------------------------------------------------- #
    def _colors(self):
        if self._state != "normal":
            return config.BTN_BG, config.FG_SUB
        if self._fill_color:
            fill = self._hover_color if (self._hover and self._hover_color) \
                else self._fill_color
            fg = self._text_color or _contrast_text(fill)
            return fill, fg
        if self._primary:
            return (config.BTN_PRIMARY_HOVER if self._hover
                    else config.BTN_PRIMARY), "#ffffff"
        return (config.BTN_HOVER if self._hover else config.BTN_BG), config.FG_MAIN

    def _redraw(self):
        try:
            self.delete("all")
            w = self.winfo_width()
            h = self.winfo_height()
            if w <= 1:
                w = self.winfo_reqwidth()
            if h <= 1:
                h = self.winfo_reqheight()
            fill, fg = self._colors()
            _round_rect(self, 0.5, 0.5, w - 0.5, h - 0.5, self._radius,
                        fill=fill, outline="")
            self.create_text(w / 2.0, h / 2.0, text=self._text, fill=fg,
                             font=self._font, anchor="center")
        except tk.TclError:
            pass

    def _on_enter(self, _event=None):
        self._hover = True
        if self._state == "normal":
            self.configure(cursor="hand2")
        self._redraw()

    def _on_leave(self, _event=None):
        self._hover = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event=None):
        if self._state != "normal":
            return "break"
        self._pressed = True

    def _on_release(self, _event=None):
        if self._state == "normal" and self._pressed:
            self._pressed = False
            self.invoke()
            return "break"
        self._pressed = False


# --------------------------------------------------------------------------- #
# 圆角滑动条
# --------------------------------------------------------------------------- #
class RoundedScale(tk.Canvas):
    """横向圆角滑块；兼容 tk.Scale 的 variable / command / get / set / state。"""

    def __init__(self, parent, from_=0.0, to=1.0, resolution=0.01,
                 variable=None, command=None, length=180, showvalue=True,
                 height=None, **kw):
        self._bg = kw.pop("bg", _bg_of(parent))
        self._from = float(from_)
        self._to = float(to)
        self._resolution = abs(float(resolution)) or 0.01
        self._var = variable if variable is not None else tk.DoubleVar(
            value=self._from)
        self._command = command
        self._showvalue = bool(showvalue)
        self._state = kw.pop("state", "normal")
        self._dragging = False
        self._font = _make_font(parent, 8)
        text_h = self._font.metrics("linespace")
        h = int(height or max(26, text_h + 10))
        super().__init__(parent, width=int(length), height=h, bg=self._bg,
                         highlightthickness=0, bd=0, **kw)
        self._trace = None
        try:
            self._trace = self._var.trace_add("write", self._on_var)
        except (AttributeError, tk.TclError):
            try:
                self._trace = self._var.trace("w", self._on_var)
            except tk.TclError:
                self._trace = None
        self.configure(cursor="hand2" if self._state == "normal" else "arrow")
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Button-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._redraw()

    # -- 兼容 tk.Scale 的常用接口 ------------------------------------------ #
    def configure(self, **kw):
        redraw = False
        if "state" in kw:
            self._state = kw.pop("state")
            super().configure(cursor="hand2" if self._state == "normal" else "arrow")
            redraw = True
        if "showvalue" in kw:
            self._showvalue = bool(kw.pop("showvalue"))
            redraw = True
        if kw:
            super().configure(**kw)
            redraw = True
        if redraw:
            self._redraw()

    config = configure

    def get(self):
        try:
            value = float(self._var.get())
        except (TypeError, ValueError, tk.TclError):
            value = self._from
        return _clamp(value, self._from, self._to)

    def set(self, value):
        try:
            self._var.set(_clamp(float(value), self._from, self._to))
        except (TypeError, ValueError, tk.TclError):
            pass

    # -- 绘制与交互 ---------------------------------------------------------- #
    def _track(self):
        w = self.winfo_width()
        if w <= 1:
            w = self.winfo_reqwidth()
        x1 = 10.0
        x2 = w - 10.0
        if self._showvalue:
            x2 = w - max(36.0, self._font.measure("0.00") + 12.0)
        if x2 <= x1 + 8:
            x2 = x1 + 8
        return x1, x2

    def _on_var(self, *_args):
        self._redraw()

    def _redraw(self):
        try:
            self.delete("all")
            w = self.winfo_width()
            h = self.winfo_height()
            if w <= 1:
                w = self.winfo_reqwidth()
            if h <= 1:
                h = self.winfo_reqheight()
            x1, x2 = self._track()
            cy = h / 2.0
            track_h = max(6.0, min(10.0, h / 3.0))
            radius = track_h / 2.0
            disabled = self._state != "normal"
            _round_rect(self, x1, cy - radius, x2, cy + radius, radius,
                        fill=config.ENTRY_BG, outline="")
            value = self.get()
            span = self._to - self._from
            ratio = 0.0 if span <= 0 else (value - self._from) / span
            pos = x1 + _clamp(ratio, 0.0, 1.0) * (x2 - x1)
            accent = config.FG_SUB if disabled else config.ACCENT
            if pos > x1 + 0.5:
                _round_rect(self, x1, cy - radius, max(x1 + track_h, pos),
                            cy + radius, radius, fill=accent, outline="")
            knob_r = max(7.0, min(10.0, h / 2.6))
            self.create_oval(pos - knob_r, cy - knob_r, pos + knob_r, cy + knob_r,
                             fill="#ffffff" if not disabled else config.BTN_BG,
                             outline=accent, width=2)
            if self._showvalue:
                text = ("%.2f" % value).rstrip("0").rstrip(".")
                self.create_text(w - 2, cy, text=text, anchor="e",
                                 fill=config.FG_SUB, font=self._font)
        except tk.TclError:
            pass

    def _set_from_x(self, x):
        x1, x2 = self._track()
        if x2 <= x1:
            return
        ratio = _clamp((float(x) - x1) / (x2 - x1), 0.0, 1.0)
        raw = self._from + ratio * (self._to - self._from)
        steps = round((raw - self._from) / self._resolution)
        value = self._from + steps * self._resolution
        value = _clamp(round(value, 4), self._from, self._to)
        if abs(value - self.get()) < 1e-9:
            return
        try:
            self._var.set(value)
        except tk.TclError:
            return
        if callable(self._command):
            self._command(("%.2f" % value).rstrip("0").rstrip("."))

    def _on_press(self, event):
        if self._state != "normal":
            return "break"
        self._dragging = True
        self._set_from_x(event.x)
        return "break"

    def _on_drag(self, event):
        if self._state == "normal" and self._dragging:
            self._set_from_x(event.x)
        return "break"

    def _on_release(self, _event=None):
        self._dragging = False

    def destroy(self):
        if self._trace is not None:
            try:
                self._var.trace_remove("write", self._trace)
            except (tk.TclError, AttributeError):
                try:
                    self._var.trace_vdelete("w", self._trace)
                except (tk.TclError, AttributeError):
                    pass
            self._trace = None
        super().destroy()


# --------------------------------------------------------------------------- #
# 滑动开关（开 / 关）
# --------------------------------------------------------------------------- #
class SlideSwitch(tk.Canvas):
    """滑动开关；值为 "on" / "off"，可绑定 StringVar。"""

    def __init__(self, parent, variable=None, command=None, width=None,
                 height=None, **kw):
        self._bg = kw.pop("bg", _bg_of(parent))
        self._var = variable if variable is not None else tk.StringVar(value="off")
        self._command = command
        self._state = kw.pop("state", "normal")
        font = _make_font(parent, 9)
        h = int(height or max(22, font.metrics("linespace") + 6))
        w = int(width or h * 2.0)
        super().__init__(parent, width=w, height=h, bg=self._bg,
                         highlightthickness=0, bd=0, **kw)
        self._pos = 1.0 if self._is_on() else 0.0
        self._anim_id = None
        self._trace = None
        try:
            self._trace = self._var.trace_add("write", self._on_var)
        except (AttributeError, tk.TclError):
            try:
                self._trace = self._var.trace("w", self._on_var)
            except tk.TclError:
                self._trace = None
        self.configure(cursor="hand2" if self._state == "normal" else "arrow")
        self.bind("<Configure>", lambda e: self._redraw())
        self.bind("<Button-1>", self._toggle)
        self._redraw()

    # -- 常用接口 ------------------------------------------------------------ #
    def _is_on(self):
        try:
            value = self._var.get()
        except tk.TclError:
            return False
        return value in (True, 1, "1", "on", "On", "ON", "true")

    def get(self):
        return "on" if self._is_on() else "off"

    def set(self, value):
        on = value in (True, 1, "1", "on", "On", "ON", "true")
        try:
            self._var.set("on" if on else "off")
        except tk.TclError:
            pass

    def configure(self, **kw):
        redraw = False
        if "state" in kw:
            self._state = kw.pop("state")
            super().configure(cursor="hand2" if self._state == "normal" else "arrow")
            redraw = True
        if "command" in kw:
            self._command = kw.pop("command")
        if kw:
            super().configure(**kw)
            redraw = True
        if redraw:
            self._redraw()

    config = configure

    # -- 绘制与交互 ---------------------------------------------------------- #
    def _on_var(self, *_args):
        target = 1.0 if self._is_on() else 0.0
        if abs(target - self._pos) > 0.001:
            self._animate_to(target)
        else:
            self._redraw()

    def _toggle(self, _event=None):
        if self._state != "normal":
            return "break"
        on = not self._is_on()
        try:
            self._var.set("on" if on else "off")
        except tk.TclError:
            return "break"
        if callable(self._command):
            self._command("on" if on else "off")
        return "break"

    def _animate_to(self, target):
        if self._anim_id is not None:
            try:
                self.after_cancel(self._anim_id)
            except tk.TclError:
                pass
            self._anim_id = None
        start = self._pos
        steps = 6

        def step(i):
            self._anim_id = None
            if not self.winfo_exists():
                return
            try:
                self._pos = start + (target - start) * (float(i) / steps)
                self._redraw()
                if i < steps:
                    self._anim_id = self.after(14, step, i + 1)
            except tk.TclError:
                self._anim_id = None

        step(0)

    def _redraw(self):
        try:
            self.delete("all")
            w = self.winfo_width()
            h = self.winfo_height()
            if w <= 1:
                w = self.winfo_reqwidth()
            if h <= 1:
                h = self.winfo_reqheight()
            disabled = self._state != "normal"
            on = self._is_on()
            track = (config.BTN_BG if disabled
                     else (config.BTN_PRIMARY if on else config.BTN_BG))
            outline = "" if on and not disabled else config.GLASS_EDGE
            _round_rect(self, 1, 1, w - 1, h - 1, (h - 2) / 2.0,
                        fill=track, outline=outline, width=1)
            margin = 3.0
            knob_d = h - margin * 2
            cx = margin + knob_d / 2.0 + self._pos * (w - margin * 2 - knob_d)
            cy = h / 2.0
            self.create_oval(cx - knob_d / 2.0, cy - knob_d / 2.0,
                             cx + knob_d / 2.0, cy + knob_d / 2.0,
                             fill="#ffffff" if not disabled else config.FG_SUB,
                             outline="")
        except tk.TclError:
            pass

    def destroy(self):
        if self._anim_id is not None:
            try:
                self.after_cancel(self._anim_id)
            except tk.TclError:
                pass
            self._anim_id = None
        if self._trace is not None:
            try:
                self._var.trace_remove("write", self._trace)
            except (tk.TclError, AttributeError):
                try:
                    self._var.trace_vdelete("w", self._trace)
                except (tk.TclError, AttributeError):
                    pass
            self._trace = None
        super().destroy()


# --------------------------------------------------------------------------- #
# 分段滑动选择（选项选中块滑动切换）
# --------------------------------------------------------------------------- #
class SegmentedControl(tk.Canvas):
    """一组互斥选项，选中块会滑动到目标选项；可多列排布。"""

    def __init__(self, parent, options, variable=None, command=None,
                 columns=None, cell_height=None, padx=12, font_size=10,
                 height=None, **kw):
        self._bg = kw.pop("bg", _bg_of(parent))
        self._items = [(str(label), value) for label, value in options]
        self._var = variable if variable is not None else tk.StringVar()
        self._command = command
        self._state = kw.pop("state", "normal")
        self._font = _make_font(parent, font_size)
        text_h = self._font.metrics("linespace")
        self._columns = max(1, int(columns or len(self._items) or 1))
        self._rows = max(1, (len(self._items) + self._columns - 1)
                         // self._columns)
        self._cell_h = int(cell_height or max(26, text_h + 10))
        self._padx = padx
        max_text = max([self._font.measure(label) for label, _v in self._items]
                       or [20])
        self._cell_w = max(46, max_text + padx * 2)
        w = int(self._columns * self._cell_w + 4)
        h = int(height or self._rows * self._cell_h + 4)
        super().__init__(parent, width=int(w), height=h, bg=self._bg,
                         highlightthickness=0, bd=0, **kw)
        self._selected = self._index_of(self._var.get())
        if self._selected < 0:
            self._selected = 0
            if self._items:
                try:
                    self._var.set(self._items[0][1])
                except tk.TclError:
                    pass
        self._pill_box = None
        self._anim_id = None
        self._trace = None
        try:
            self._trace = self._var.trace_add("write", self._on_var)
        except (AttributeError, tk.TclError):
            try:
                self._trace = self._var.trace("w", self._on_var)
            except tk.TclError:
                self._trace = None
        self.configure(cursor="hand2" if self._state == "normal" else "arrow")
        self.bind("<Configure>", lambda e: self._on_configure())
        self.bind("<Button-1>", self._on_click)
        self._redraw()

    # -- 常用接口 ------------------------------------------------------------ #
    def _index_of(self, value):
        for i, (_label, val) in enumerate(self._items):
            if val == value:
                return i
        return -1

    def get(self):
        try:
            return self._var.get()
        except tk.TclError:
            return self._items[0][1] if self._items else None

    def set(self, value):
        try:
            self._var.set(value)
        except tk.TclError:
            pass

    def configure(self, **kw):
        redraw = False
        if "state" in kw:
            self._state = kw.pop("state")
            super().configure(cursor="hand2" if self._state == "normal" else "arrow")
            redraw = True
        if "command" in kw:
            self._command = kw.pop("command")
        if kw:
            super().configure(**kw)
            redraw = True
        if redraw:
            self._redraw()

    config = configure

    # -- 布局 ---------------------------------------------------------------- #
    def _size(self):
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1:
            w = self.winfo_reqwidth()
        if h <= 1:
            h = self.winfo_reqheight()
        return float(w), float(h)

    def _cell_box(self, index):
        w, h = self._size()
        cw = (w - 4.0) / self._columns
        ch = (h - 4.0) / self._rows
        col = index % self._columns
        row = index // self._columns
        return (2.0 + col * cw, 2.0 + row * ch,
                2.0 + (col + 1) * cw, 2.0 + (row + 1) * ch)

    # -- 绘制与交互 ---------------------------------------------------------- #
    def _on_configure(self):
        if self._anim_id is None:
            self._pill_box = None
        self._redraw()

    def _redraw(self):
        try:
            self.delete("all")
            w, h = self._size()
            disabled = self._state != "normal"
            _round_rect(self, 1, 1, w - 1, h - 1, 10,
                        fill=config.ENTRY_BG, outline="")
            if self._pill_box is None:
                self._pill_box = self._cell_box(self._selected)
            pill = (self._pill_box[0] + 2, self._pill_box[1] + 2,
                    self._pill_box[2] - 2, self._pill_box[3] - 2)
            _round_rect(self, pill[0], pill[1], pill[2], pill[3], 8,
                        fill=config.BTN_BG if disabled else config.BTN_PRIMARY,
                        outline="")
            for i, (label, _value) in enumerate(self._items):
                box = self._cell_box(i)
                selected = (i == self._selected)
                fg = "#ffffff" if (selected and not disabled) else (
                    config.FG_SUB if disabled else config.FG_MAIN)
                self.create_text((box[0] + box[2]) / 2.0,
                                 (box[1] + box[3]) / 2.0,
                                 text=label, fill=fg, font=self._font,
                                 anchor="center")
        except tk.TclError:
            pass

    def _on_var(self, *_args):
        index = self._index_of(self.get())
        if index < 0 or index == self._selected:
            return
        old = self._selected
        self._selected = index
        self._animate_to(old, index)

    def _animate_to(self, old, new):
        if self._anim_id is not None:
            try:
                self.after_cancel(self._anim_id)
            except tk.TclError:
                pass
            self._anim_id = None
        start = self._cell_box(old)
        target = self._cell_box(new)
        steps = 6

        def step(i):
            self._anim_id = None
            if not self.winfo_exists():
                return
            try:
                t = float(i) / steps
                self._pill_box = tuple(
                    start[k] + (target[k] - start[k]) * t for k in range(4))
                self._redraw()
                if i < steps:
                    self._anim_id = self.after(14, step, i + 1)
                else:
                    self._pill_box = target
            except tk.TclError:
                self._anim_id = None

        step(0)

    def _on_click(self, event):
        if self._state != "normal":
            return "break"
        w, h = self._size()
        cw = (w - 4.0) / self._columns
        ch = (h - 4.0) / self._rows
        if cw <= 0 or ch <= 0:
            return "break"
        col = int((event.x - 2) // cw)
        row = int((event.y - 2) // ch)
        if col < 0 or col >= self._columns or row < 0 or row >= self._rows:
            return "break"
        index = row * self._columns + col
        if 0 <= index < len(self._items):
            value = self._items[index][1]
            try:
                self._var.set(value)
            except tk.TclError:
                return "break"
            if callable(self._command):
                self._command(value)
        return "break"

    def destroy(self):
        if self._anim_id is not None:
            try:
                self.after_cancel(self._anim_id)
            except tk.TclError:
                pass
            self._anim_id = None
        if self._trace is not None:
            try:
                self._var.trace_remove("write", self._trace)
            except (tk.TclError, AttributeError):
                try:
                    self._var.trace_vdelete("w", self._trace)
                except (tk.TclError, AttributeError):
                    pass
            self._trace = None
        super().destroy()
