"""Presentation layer for the desktop helper; behavior lives in gui.py."""

from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Any
import tkinter as tk
from tkinter import ttk

if __package__:
    from .gui_theme import (
        BrandEmblem,
        FIELD,
        FIELD_BORDER,
        GOLD,
        GREEN,
        INK,
        LINE,
        MUTED,
        PANEL,
        PAPER,
        RoundedButton,
        RoundedPanel,
        StatusPill,
        ToggleSwitch,
    )
else:
    from gui_theme import (
        BrandEmblem,
        FIELD,
        FIELD_BORDER,
        GOLD,
        GREEN,
        INK,
        LINE,
        MUTED,
        PANEL,
        PAPER,
        RoundedButton,
        RoundedPanel,
        StatusPill,
        ToggleSwitch,
    )

if TYPE_CHECKING:
    from gui import HelperWindow


def bind_responsive_wrap(frame: ttk.Frame, *labels: ttk.Label) -> None:
    def update_wrap(event: tk.Event[Any]) -> None:
        for label in labels:
            label.configure(wraplength=max(80, event.width - 32))

    frame.bind("<Configure>", update_wrap, add="+")


def configure_styles(root: tk.Tk) -> None:
    root.configure(background=PAPER)
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", INK)
    root.option_add("*TCombobox*Listbox.selectBackground", "#2a3846")
    root.option_add("*TCombobox*Listbox.selectForeground", GOLD)
    root.option_add("*TCombobox*Listbox.font", ("Microsoft YaHei UI", 10))
    root.option_add("*TEntry.insertColor", GOLD)

    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    style.configure("TFrame", background=PAPER)
    style.configure("TLabel", background=PAPER, foreground=INK, font=("Microsoft YaHei UI", 10))
    style.configure("TButton", font=("Microsoft YaHei UI", 10))
    style.configure("Heading.TLabel", background=PAPER, foreground=INK,
                    font=("Bahnschrift", 17, "bold"))
    style.configure("Subheading.TLabel", background=PAPER, foreground=MUTED,
                    font=("Bahnschrift", 8))

    style.configure("Card.TFrame", background=PANEL)
    style.configure("Card.TLabel", background=PANEL, foreground=INK, font=("Microsoft YaHei UI", 10))
    style.configure("Muted.Card.TLabel", background=PANEL, foreground=MUTED, font=("Microsoft YaHei UI", 9))
    style.configure("Detail.Card.TLabel", background=PANEL, foreground="#b9c6d2", font=("Microsoft YaHei UI", 9))
    style.configure("CardTitle.Card.TLabel", background=PANEL, foreground=INK,
                    font=("Microsoft YaHei UI", 13, "bold"))
    style.configure("FieldLabel.Card.TLabel", background=PANEL, foreground=MUTED,
                    font=("Microsoft YaHei UI", 9))

    style.configure(
        "Input.TEntry",
        fieldbackground=FIELD,
        foreground=INK,
        insertcolor=GOLD,
        bordercolor=FIELD_BORDER,
        lightcolor=FIELD_BORDER,
        darkcolor=FIELD_BORDER,
        borderwidth=1,
        padding=(8, 6),
        font=("Consolas", 10),
    )
    style.map(
        "Input.TEntry",
        bordercolor=[("focus", GOLD), ("hover", "#3b4c5e")],
        lightcolor=[("focus", GOLD)],
        darkcolor=[("focus", GOLD)],
    )
    style.configure(
        "Input.TCombobox",
        fieldbackground=FIELD,
        background="#1b242e",
        foreground=INK,
        arrowcolor=GOLD,
        bordercolor=FIELD_BORDER,
        lightcolor=FIELD_BORDER,
        darkcolor=FIELD_BORDER,
        selectbackground=FIELD,
        selectforeground=INK,
        padding=(8, 6),
        font=("Microsoft YaHei UI", 10),
    )
    style.map(
        "Input.TCombobox",
        fieldbackground=[("readonly", FIELD)],
        foreground=[("readonly", INK)],
        selectbackground=[("readonly", FIELD)],
        selectforeground=[("readonly", INK)],
        bordercolor=[("focus", GOLD), ("hover", "#3b4c5e")],
        lightcolor=[("focus", GOLD)],
        darkcolor=[("focus", GOLD)],
        arrowcolor=[("hover", "#f2d692")],
    )
    style.configure("Hidden.TNotebook", background=PAPER, borderwidth=0, tabmargins=0,
                    bordercolor=PAPER, lightcolor=PAPER, darkcolor=PAPER)
    style.layout("Hidden.TNotebook.Tab", [])


def _add_card_header(
    parent: ttk.Frame,
    *,
    title: str,
    status_var: tk.StringVar,
    accent: str,
) -> None:
    header = ttk.Frame(parent, style="Card.TFrame")
    header.grid(row=0, column=0, columnspan=2, sticky="ew")
    header.columnconfigure(1, weight=1)
    bar = tk.Frame(header, width=3, height=18, background=accent, borderwidth=0, highlightthickness=0)
    bar.grid(row=0, column=0, sticky="w", padx=(0, 9))
    bar.grid_propagate(False)
    ttk.Label(header, text=title, style="CardTitle.Card.TLabel").grid(row=0, column=1, sticky="w")
    StatusPill(header, textvariable=status_var, background=PANEL).grid(row=0, column=2, sticky="e")
    divider = tk.Frame(parent, height=1, background=LINE, borderwidth=0, highlightthickness=0)
    divider.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 12))


def build_layout(
    app: HelperWindow,
    modes: Sequence[str],
) -> None:
    root = app.root
    root.columnconfigure(0, weight=1)
    root.rowconfigure(0, weight=1)

    main = ttk.Frame(root, padding=(18, 12, 18, 14))
    main.grid(row=0, column=0, sticky="nsew")
    main.columnconfigure(0, weight=1)
    main.rowconfigure(1, weight=1)

    heading = ttk.Frame(main)
    heading.grid(row=0, column=0, sticky="ew", pady=(0, 10))
    heading.columnconfigure(1, weight=1)

    BrandEmblem(heading, size=32, background=PAPER).grid(row=0, column=0, sticky="w", padx=(0, 10))
    brand = ttk.Frame(heading)
    brand.grid(row=0, column=1, sticky="w")
    ttk.Label(brand, text="WTHelper", style="Heading.TLabel").grid(row=0, column=0, sticky="w")
    ttk.Label(brand, text="WUWA TAPPO · v1.0.6", style="Subheading.TLabel").grid(row=1, column=0, sticky="w")

    toolbar = ttk.Frame(heading)
    toolbar.grid(row=0, column=2, sticky="e")
    StatusPill(toolbar, textvariable=app.desktop_status, background=PAPER).grid(row=0, column=0, sticky="e")
    RoundedButton(
        toolbar,
        text="选择桌宠",
        variant="ghost",
        command=app.choose_desktop,
        width=84,
        height=30,
    ).grid(row=0, column=1, padx=(8, 0))
    if not app.admin:
        RoundedButton(
            toolbar,
            text="以管理员身份运行",
            variant="warning",
            command=app.elevate,
            width=128,
            height=30,
        ).grid(row=0, column=2, padx=(8, 0))

    app.notebook = ttk.Notebook(main, style="Hidden.TNotebook")
    app.notebook.grid(row=1, column=0, sticky="nsew")
    control = ttk.Frame(app.notebook)
    control.columnconfigure((0, 1), weight=1, uniform="control-cards")
    control.rowconfigure(0, weight=1)
    app.notebook.add(control, text="运行控制")

    chest_panel = RoundedPanel(control, height=348, padding=12, accent=GOLD)
    chest_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 7))
    app.chest_panel = chest_panel
    chest = chest_panel.content
    chest.columnconfigure(0, weight=1)
    chest.rowconfigure(5, weight=1)
    _add_card_header(chest, title="自动领取", status_var=app.chest_status, accent=GOLD)
    ToggleSwitch(
        chest, text="允许设备自动睡眠", variable=app.allow_sleep, background=PANEL,
    ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 6))
    ToggleSwitch(
        chest, text="预览模式 · 只检查，不领取", variable=app.chest_preview, background=PANEL,
    ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 6))
    chest_hint = ttk.Label(
        chest,
        text="默认保持设备清醒，屏幕可正常关闭；支持 1.0.6 时钟同步与状态检测。",
        style="Muted.Card.TLabel",
        wraplength=310,
    )
    chest_hint.grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 8))
    chest_buttons = ttk.Frame(chest, style="Card.TFrame")
    chest_buttons.grid(row=6, column=0, columnspan=2, sticky="sw")
    app.chest_start = RoundedButton(chest_buttons, text="开始领取", primary=True, command=app.start_chest, width=116, height=36)
    app.chest_start.grid(row=0, column=0, padx=(0, 8))
    app.chest_stop = RoundedButton(chest_buttons, text="停止", command=lambda: app.stop_job("chest"), width=76, height=36, state="disabled")
    app.chest_stop.grid(row=0, column=1)
    chest_detail = ttk.Label(chest, textvariable=app.chest_detail, style="Detail.Card.TLabel", wraplength=310)
    chest_detail.grid(row=7, column=0, columnspan=2, sticky="w", pady=(8, 0))
    bind_responsive_wrap(chest, chest_hint, chest_detail)

    tap_panel = RoundedPanel(control, height=348, padding=12, accent=GREEN)
    tap_panel.grid(row=0, column=1, sticky="nsew", padx=(7, 0))
    app.tap_panel = tap_panel
    tap = tap_panel.content
    tap.columnconfigure(1, weight=1)
    tap.rowconfigure(6, weight=1)
    _add_card_header(tap, title="敲击计数", status_var=app.tap_status, accent=GREEN)
    ttk.Label(tap, text="输入模式", style="FieldLabel.Card.TLabel").grid(row=2, column=0, sticky="w", pady=(0, 8), padx=(0, 10))
    app.mode_box = ttk.Combobox(tap, textvariable=app.mode, values=tuple(modes), state="readonly", style="Input.TCombobox", width=15)
    app.mode_box.grid(row=2, column=1, sticky="ew", pady=(0, 8))
    fields = ttk.Frame(tap, style="Card.TFrame")
    fields.grid(row=3, column=0, columnspan=2, sticky="ew")
    for column, (title, variable) in enumerate((("轮数", app.count), ("轮 / 秒", app.rate), ("延迟 / 秒", app.delay))):
        fields.columnconfigure(column, weight=1, uniform="tap-fields")
        padx = (0, 8) if column < 2 else (0, 0)
        ttk.Label(fields, text=title, style="FieldLabel.Card.TLabel").grid(row=0, column=column, sticky="w", padx=padx)
        ttk.Entry(fields, textvariable=variable, style="Input.TEntry", width=7).grid(row=1, column=column, sticky="ew", padx=padx, pady=(3, 0))
    tap_hint = ttk.Label(tap, textvariable=app.tap_hint, style="Muted.Card.TLabel", wraplength=310)
    tap_hint.grid(row=4, column=0, columnspan=2, sticky="w", pady=(8, 4))
    ToggleSwitch(
        tap, text="预览模式 · 不发送输入", variable=app.tap_preview, background=PANEL,
    ).grid(row=5, column=0, columnspan=2, sticky="w", pady=(2, 4))
    tap_buttons = ttk.Frame(tap, style="Card.TFrame")
    tap_buttons.grid(row=7, column=0, columnspan=2, sticky="sw")
    app.tap_start = RoundedButton(tap_buttons, text="开始刷数", primary=True, command=app.start_tap, width=116, height=36)
    app.tap_start.grid(row=0, column=0, padx=(0, 8))
    app.tap_stop = RoundedButton(tap_buttons, text="停止", command=lambda: app.stop_job("tap"), width=76, height=36, state="disabled")
    app.tap_stop.grid(row=0, column=1)
    tap_detail = ttk.Label(tap, textvariable=app.tap_detail, style="Detail.Card.TLabel", wraplength=310)
    tap_detail.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 0))
    bind_responsive_wrap(tap, tap_hint, tap_detail)
