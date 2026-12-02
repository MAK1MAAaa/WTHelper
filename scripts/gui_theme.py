"""Custom antialiased Tk widgets and dark-obsidian theme tokens for WTHelper."""

from __future__ import annotations

import base64
from collections.abc import Callable
from functools import lru_cache
import math
import struct
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Any
import zlib


# Core "Terminal Obsidian & Resonance Gold" palette
PAPER = "#0f1419"
PANEL = "#161d25"
PANEL_BORDER = "#24303c"
PANEL_ACTIVE_BORDER = "#69552d"
FIELD = "#0f151c"
FIELD_BORDER = "#2a3745"
SIDEBAR = "#131a21"
SIDEBAR_HOVER = "#1e2934"
INK = "#edeae2"
MUTED = "#8a99a8"
LINE = "#222d39"

GOLD = "#d9b468"
GOLD_HOVER = "#e6c57f"
GOLD_INK = "#11161b"

GREEN = "#43c5b2"
GREEN_HOVER = "#35ab9a"
GREEN_PALE = "#142e2d"

STATUS_TONES: dict[str, dict[str, str]] = {
    "neutral": {"bg": "#1e2732", "border": "#2d3a48", "dot": "#7f90a1", "text": "#bac6d1"},
    "success": {"bg": "#132d2b", "border": "#1f4d48", "dot": "#43c5b2", "text": "#7fe3d3"},
    "active": {"bg": "#2e2616", "border": "#524223", "dot": "#e3be72", "text": "#f3d796"},
    "warning": {"bg": "#332215", "border": "#593b23", "dot": "#f0a35c", "text": "#f7c089"},
    "error": {"bg": "#351a1e", "border": "#5e2a31", "dot": "#ef6f73", "text": "#f8a3a6"},
}


def status_tone(text: str) -> str:
    """Map runtime status text to a semantic visual tone."""
    if any(token in text for token in ("异常", "失败", "无法检测")):
        return "error"
    if any(token in text for token in ("等待退出桌宠", "等待关闭设置", "连接重试中", "等待登录")):
        return "warning"
    if any(token in text for token in ("启动中", "倒计时", "正在发送", "停止中", "时钟同步中", "检测中")):
        return "active"
    if any(token in text for token in ("已连接", "运行中", "发送完成", "已完成")) and "未运行" not in text:
        return "success"
    return "neutral"


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return (struct.pack("!I", len(data)) + kind + data
            + struct.pack("!I", zlib.crc32(kind + data) & 0xFFFFFFFF))


@lru_cache(maxsize=128)
def _button_surface(width: int, height: int, radius: float, stroke: float,
                    background: tuple[int, int, int], outline: tuple[int, int, int],
                    fill: tuple[int, int, int]) -> bytes:
    """Rasterize a rounded rectangle with antialiased edges using only stdlib."""
    width, height = max(2, width), max(2, height)
    radius = min(radius, (width - 1) / 2, (height - 1) / 2)
    half_width, half_height = (width - 1) / 2, (height - 1) / 2
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            dx = abs(x - half_width) - (half_width - radius)
            dy = abs(y - half_height) - (half_height - radius)
            distance = (math.hypot(max(dx, 0), max(dy, 0))
                        + min(max(dx, dy), 0) - radius)
            outer = max(0.0, min(1.0, 0.5 - distance))
            inner = max(0.0, min(1.0, 0.5 - distance - stroke))
            rows.extend(round(bg * (1 - outer) + edge * (outer - inner) + core * inner)
                        for bg, edge, core in zip(background, outline, fill))
    header = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", header)
            + _png_chunk(b"IDAT", zlib.compress(rows, 6)) + _png_chunk(b"IEND", b""))


def _rgb(widget: tk.Misc, color: str) -> tuple[int, int, int]:
    return tuple(channel // 257 for channel in widget.winfo_rgb(color))


def _parent_background(parent: tk.Misc, navigation: bool) -> str:
    if navigation:
        return SIDEBAR
    try:
        if isinstance(parent, ttk.Widget):
            style_name = parent.cget("style") or parent.winfo_class()
            return ttk.Style(parent).lookup(style_name, "background") or PANEL
        return str(parent.cget("background"))
    except (tk.TclError, AttributeError):
        return PANEL


def rounded_polygon(canvas: tk.Canvas, shape_width: int, shape_height: int, radius: int, **options: Any) -> int:
    right, bottom = max(2, shape_width - 1), max(2, shape_height - 1)
    r = min(radius, (right - 1) / 2, (bottom - 1) / 2)
    points: list[float] = []
    for cx, cy, start in ((right - r, 1 + r, -90), (right - r, bottom - r, 0),
                          (1 + r, bottom - r, 90), (1 + r, 1 + r, 180)):
        for step in range(9):
            angle = math.radians(start + step * 90 / 8)
            points.extend((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return canvas.create_polygon(*points, **options)


class RoundedPanel(tk.Canvas):
    """An elevated rounded card surface with hairline border and active highlight."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        height: int,
        padding: int = 18,
        accent: str | None = None,
    ) -> None:
        super().__init__(parent, height=height, background=PAPER, borderwidth=0,
                         highlightthickness=0, relief="flat")
        self._active = False
        self._accent = accent
        self._border_color = PANEL_BORDER
        self.content = ttk.Frame(self, style="Card.TFrame", padding=padding)
        self._corner_cache: dict[str, list[tk.PhotoImage]] = {}
        self._corners = self._build_corners(PANEL_BORDER)
        self._horizontal = self.create_rectangle(0, 0, 0, 0, fill=PANEL, outline="")
        self._vertical = self.create_rectangle(0, 0, 0, 0, fill=PANEL, outline="")
        self._edges = [self.create_rectangle(0, 0, 0, 0, fill=PANEL_BORDER, outline="") for _ in range(4)]
        self._corner_items = [self.create_image(0, 0, image=image, anchor="nw") for image in self._corners]
        self._accent_bar = self.create_rectangle(0, 0, 0, 0, fill=accent or PANEL, outline="")
        self._window = self.create_window(10, 10, window=self.content, anchor="nw")
        self.bind("<Configure>", self._resize, add="+")

    def _build_corners(self, border: str) -> list[tk.PhotoImage]:
        cached = self._corner_cache.get(border)
        if cached is not None:
            return cached
        png = _button_surface(40, 40, 20.0, 1.0, _rgb(self, PAPER), _rgb(self, border), _rgb(self, PANEL))
        source = tk.PhotoImage(master=self, data=base64.b64encode(png))
        corners: list[tk.PhotoImage] = []
        for left, top in ((0, 0), (20, 0), (20, 20), (0, 20)):
            corner = tk.PhotoImage(master=self, width=20, height=20)
            self.tk.call(str(corner), "copy", str(source), "-from", left, top, left + 20, top + 20)
            corners.append(corner)
        self._corner_cache[border] = corners
        return corners

    def set_active(self, active: bool) -> None:
        if self._active == active:
            return
        self._active = active
        border = PANEL_ACTIVE_BORDER if active else PANEL_BORDER
        if border == self._border_color:
            return
        self._border_color = border
        self._corners = self._build_corners(border)
        for item, image in zip(self._corner_items, self._corners):
            self.itemconfigure(item, image=image)
        for edge in self._edges:
            self.itemconfigure(edge, fill=border)

    def _resize(self, event: tk.Event[Any]) -> None:
        width, height = max(2, event.width), max(2, event.height)
        self.coords(self._horizontal, 20, 1, max(20, width - 20), max(1, height - 1))
        self.coords(self._vertical, 1, 20, max(1, width - 1), max(20, height - 20))
        self.coords(self._edges[0], 20, 0, max(20, width - 20), 1)
        self.coords(self._edges[1], max(1, width - 1), 20, width, max(20, height - 20))
        self.coords(self._edges[2], 20, max(1, height - 1), max(20, width - 20), height)
        self.coords(self._edges[3], 0, 20, 1, max(20, height - 20))
        for item, (x, y) in zip(self._corner_items, ((0, 0), (width - 20, 0),
                                                    (width - 20, height - 20), (0, height - 20))):
            self.coords(item, x, y)
        if self._accent:
            self.coords(self._accent_bar, 24, 1, max(24, width - 24), 3)
        else:
            self.coords(self._accent_bar, 0, 0, 0, 0)
        self.itemconfigure(self._window, width=max(1, width - 20), height=max(1, height - 20))


class RoundedButton(tk.Canvas):
    """A focusable rounded button with Tk-like invoke and state semantics."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        text: str,
        command: Callable[[], Any],
        width: int = 132,
        height: int = 40,
        primary: bool = False,
        state: str = "normal",
        navigation: bool = False,
        selected: bool = False,
        variant: str | None = None,
    ) -> None:
        super().__init__(parent, width=width, height=height, background=_parent_background(parent, navigation),
                         borderwidth=0, highlightthickness=0, takefocus=True,
                         cursor="hand2" if state != "disabled" else "arrow")
        self._text = text
        self._command = command
        self._state = state
        self._primary = primary
        self._navigation = navigation
        self._selected = selected
        self._variant = variant or ("primary" if primary else "secondary")
        self._hover = False
        self._focused = False
        self._pressed = False
        self._surface_key: tuple[Any, ...] | None = None
        self._surface_image: tk.PhotoImage | None = None
        self.bind("<Configure>", lambda _event: self._draw(), add="+")
        self.bind("<Enter>", self._enter, add="+")
        self.bind("<Leave>", self._leave, add="+")
        self.bind("<ButtonPress-1>", self._press, add="+")
        self.bind("<ButtonRelease-1>", self._release, add="+")
        self.bind("<Return>", self._key, add="+")
        self.bind("<space>", self._key, add="+")
        self.bind("<FocusIn>", self._focus_in, add="+")
        self.bind("<FocusOut>", self._focus_out, add="+")
        self._draw()

    def _colors(self) -> tuple[str, str, str, bool]:
        if self._navigation:
            fill = SIDEBAR_HOVER if self._selected or self._hover else SIDEBAR
            text = "#ffffff" if self._selected else "#d8e4dc"
            return fill, text, fill, self._selected
        if self._state == "disabled":
            return "#141b22", "#566573", "#1e2731", False
        if self._variant == "primary" or self._primary:
            fill = GOLD_HOVER if self._hover else GOLD
            return fill, GOLD_INK, "#f2d692" if self._hover else GOLD, True
        if self._variant == "ghost":
            fill = "#202b37" if self._hover else "#161f29"
            outline = "#364759" if self._hover else "#283645"
            return fill, INK, outline, False
        if self._variant == "warning":
            fill = "#3c301c" if self._hover else "#2d2415"
            outline = "#9b7a3d" if self._hover else "#745c2f"
            return fill, "#f2d594", outline, True
        fill = "#253140" if self._hover else "#1c2530"
        outline = "#3d4f63" if self._hover else "#303f50"
        return fill, INK, outline, False

    def _draw(self) -> None:
        self.delete("all")
        width = self.winfo_width() if self.winfo_width() > 1 else int(self.cget("width"))
        height = self.winfo_height() if self.winfo_height() > 1 else int(self.cget("height"))
        fill, text, outline, bold = self._colors()
        if self._focused and self._state != "disabled":
            outline = GOLD_HOVER
        radius = min(20.0, height / 2)
        key = (width, height, radius, 2.0 if self._focused else 1.0,
               _rgb(self, str(self.cget("background"))), _rgb(self, outline), _rgb(self, fill))
        if key != self._surface_key or self._surface_image is None:
            png = _button_surface(*key)
            self._surface_image = tk.PhotoImage(master=self, data=base64.b64encode(png))
            self._surface_key = key
        self.create_image(0, 0, image=self._surface_image, anchor="nw")
        self.create_text(16 if self._navigation else width // 2, height // 2, text=self._text, fill=text,
                         anchor="w" if self._navigation else "center",
                         font=("Microsoft YaHei UI", 10, "bold" if bold else "normal"))

    def set_selected(self, selected: bool) -> None:
        if self._selected != selected:
            self._selected = selected
            self._draw()

    def _enter(self, _event: tk.Event[Any]) -> None:
        self._hover = True
        self._draw()

    def _leave(self, _event: tk.Event[Any]) -> None:
        self._hover = False
        self._draw()

    def _focus_in(self, _event: tk.Event[Any]) -> None:
        self._focused = True
        self._draw()

    def _focus_out(self, _event: tk.Event[Any]) -> None:
        self._focused = False
        self._draw()

    def _press(self, _event: tk.Event[Any]) -> None:
        if self._state != "disabled":
            self._pressed = True
            self.focus_set()

    def _release(self, event: tk.Event[Any]) -> None:
        pressed, self._pressed = self._pressed, False
        if pressed and 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self.invoke()

    def _key(self, _event: tk.Event[Any]) -> str:
        self.invoke()
        return "break"

    def invoke(self) -> Any:
        return self._command() if self._state != "disabled" else None

    def configure(self, cnf: Any = None, **kwargs: Any) -> Any:
        if "state" in kwargs:
            state = kwargs.pop("state")
            if state not in ("normal", "disabled"):
                raise ValueError("不支持的按钮状态。")
            if self._state != state:
                self._state = state
                if state == "disabled":
                    self._pressed = False
                super().configure(cursor="arrow" if state == "disabled" else "hand2")
                self._draw()
        if cnf is not None or kwargs:
            return super().configure(cnf, **kwargs)
        return None

    config = configure

    def cget(self, key: str) -> Any:
        if key == "state":
            return self._state
        return super().cget(key)


class StatusPill(tk.Canvas):
    """Compact antialiased semantic status pill bound to a Tk StringVar."""

    def __init__(
        self,
        parent: tk.Misc,
        *,
        textvariable: tk.StringVar,
        background: str | None = None,
        height: int = 26,
    ) -> None:
        bg = background or _parent_background(parent, False)
        super().__init__(parent, width=84, height=height, background=bg,
                         borderwidth=0, highlightthickness=0, relief="flat")
        self._var = textvariable
        self._height = height
        self._font = tkfont.Font(root=self, family="Microsoft YaHei UI", size=9, weight="bold")
        self._surface_key: tuple[Any, ...] | None = None
        self._surface_image: tk.PhotoImage | None = None
        self._dot_key: tuple[Any, ...] | None = None
        self._dot_image: tk.PhotoImage | None = None
        self._trace_id = self._var.trace_add("write", lambda *_: self._draw())
        self.bind("<Destroy>", self._cleanup, add="+")
        self._draw()

    def _cleanup(self, event: tk.Event[Any]) -> None:
        if event.widget is self and self._trace_id:
            try:
                self._var.trace_remove("write", self._trace_id)
            except tk.TclError:
                pass
            self._trace_id = ""

    def _draw(self) -> None:
        text = self._var.get()
        tone = status_tone(text)
        palette = STATUS_TONES[tone]
        text_width = self._font.measure(text)
        width = max(56, 11 + 6 + 6 + text_width + 11)
        if int(float(self.cget("width"))) != width:
            self.configure(width=width)
        self.delete("all")
        height = self._height
        bg_rgb = _rgb(self, str(self.cget("background")))
        pill_rgb = _rgb(self, palette["bg"])
        key = (width, height, height / 2, 1.0, bg_rgb, _rgb(self, palette["border"]), pill_rgb)
        if key != self._surface_key or self._surface_image is None:
            self._surface_image = tk.PhotoImage(master=self, data=base64.b64encode(_button_surface(*key)))
            self._surface_key = key
        dot_key = (6, 6, 3.0, 0.0, pill_rgb, _rgb(self, palette["dot"]), _rgb(self, palette["dot"]))
        if dot_key != self._dot_key or self._dot_image is None:
            self._dot_image = tk.PhotoImage(master=self, data=base64.b64encode(_button_surface(*dot_key)))
            self._dot_key = dot_key
        self.create_image(0, 0, image=self._surface_image, anchor="nw")
        self.create_image(10, (height - 6) // 2, image=self._dot_image, anchor="nw")
        self.create_text(22, height // 2, text=text, fill=palette["text"], anchor="w", font=self._font)


class ToggleSwitch(tk.Canvas):
    """Accessible pill toggle switch with integrated label bound to a BooleanVar."""

    TRACK_W = 36
    TRACK_H = 20
    THUMB_D = 14

    def __init__(
        self,
        parent: tk.Misc,
        *,
        text: str,
        variable: tk.BooleanVar,
        background: str = PANEL,
        height: int = 26,
    ) -> None:
        self._text = text
        self._var = variable
        self._height = height
        self._hover = False
        self._focused = False
        self._font = tkfont.Font(root=parent, family="Microsoft YaHei UI", size=9)
        width = self.TRACK_W + 10 + self._font.measure(text) + 4
        super().__init__(parent, width=width, height=height, background=background,
                         borderwidth=0, highlightthickness=0, takefocus=True, cursor="hand2")
        self._track_key: tuple[Any, ...] | None = None
        self._track_image: tk.PhotoImage | None = None
        self._thumb_key: tuple[Any, ...] | None = None
        self._thumb_image: tk.PhotoImage | None = None
        self._trace_id = self._var.trace_add("write", lambda *_: self._draw())
        self.bind("<Destroy>", self._cleanup, add="+")
        self.bind("<Enter>", self._enter, add="+")
        self.bind("<Leave>", self._leave, add="+")
        self.bind("<ButtonRelease-1>", self._click, add="+")
        self.bind("<space>", self._key, add="+")
        self.bind("<Return>", self._key, add="+")
        self.bind("<FocusIn>", self._focus_in, add="+")
        self.bind("<FocusOut>", self._focus_out, add="+")
        self._draw()

    def _cleanup(self, event: tk.Event[Any]) -> None:
        if event.widget is self and self._trace_id:
            try:
                self._var.trace_remove("write", self._trace_id)
            except tk.TclError:
                pass
            self._trace_id = ""

    def _draw(self) -> None:
        self.delete("all")
        checked = bool(self._var.get())
        bg_color = str(self.cget("background"))
        if checked:
            track_fill = GOLD_HOVER if self._hover else GOLD
            track_outline = "#f5dc9f" if self._focused else track_fill
            thumb_fill = GOLD_INK
        else:
            track_fill = "#283545" if self._hover else "#202b37"
            track_outline = GOLD_HOVER if self._focused else ("#3d4f63" if self._hover else "#2f3e4f")
            thumb_fill = "#b8c4cf" if self._hover else "#8a99a8"
        track_key = (self.TRACK_W, self.TRACK_H, self.TRACK_H / 2, 1.5 if self._focused else 1.0,
                     _rgb(self, bg_color), _rgb(self, track_outline), _rgb(self, track_fill))
        if track_key != self._track_key or self._track_image is None:
            self._track_image = tk.PhotoImage(master=self, data=base64.b64encode(_button_surface(*track_key)))
            self._track_key = track_key
        thumb_key = (self.THUMB_D, self.THUMB_D, self.THUMB_D / 2, 0.0,
                     _rgb(self, track_fill), _rgb(self, thumb_fill), _rgb(self, thumb_fill))
        if thumb_key != self._thumb_key or self._thumb_image is None:
            self._thumb_image = tk.PhotoImage(master=self, data=base64.b64encode(_button_surface(*thumb_key)))
            self._thumb_key = thumb_key
        track_y = (self._height - self.TRACK_H) // 2
        thumb_x = self.TRACK_W - self.THUMB_D - 3 if checked else 3
        thumb_y = track_y + (self.TRACK_H - self.THUMB_D) // 2
        self.create_image(0, track_y, image=self._track_image, anchor="nw")
        self.create_image(thumb_x, thumb_y, image=self._thumb_image, anchor="nw")
        self.create_text(self.TRACK_W + 10, self._height // 2, text=self._text,
                         fill=INK if (checked or self._hover) else "#cfd7df",
                         anchor="w", font=self._font)

    def toggle(self) -> None:
        self._var.set(not bool(self._var.get()))

    def _enter(self, _event: tk.Event[Any]) -> None:
        self._hover = True
        self._draw()

    def _leave(self, _event: tk.Event[Any]) -> None:
        self._hover = False
        self._draw()

    def _focus_in(self, _event: tk.Event[Any]) -> None:
        self._focused = True
        self._draw()

    def _focus_out(self, _event: tk.Event[Any]) -> None:
        self._focused = False
        self._draw()

    def _click(self, event: tk.Event[Any]) -> None:
        self.focus_set()
        if 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height():
            self.toggle()

    def _key(self, _event: tk.Event[Any]) -> str:
        self.toggle()
        return "break"


class BrandEmblem(tk.Canvas):
    """Geometric Resonance Crest icon rendered cleanly on the window background."""

    def __init__(self, parent: tk.Misc, *, size: int = 32, background: str = PAPER) -> None:
        super().__init__(parent, width=size, height=size, background=background,
                         borderwidth=0, highlightthickness=0, relief="flat")
        mid = size / 2
        outer = size * 0.44
        inner = size * 0.27
        self.create_polygon(
            mid, mid - outer, mid + outer, mid, mid, mid + outer, mid - outer, mid,
            fill="#19222c", outline=GOLD, width=1.6,
        )
        self.create_polygon(
            mid, mid - inner, mid + inner, mid, mid, mid + inner, mid - inner, mid,
            fill="#122727", outline=GREEN, width=1.2,
        )
        r = max(2.2, size * 0.08)
        self.create_oval(mid - r, mid - r, mid + r, mid + r, fill=GOLD, outline="")
