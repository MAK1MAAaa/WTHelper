"""Interaction tests for the custom button used by the desktop UI."""

import tkinter as tk
from types import SimpleNamespace
import unittest

from scripts.gui_theme import (
    PANEL,
    PANEL_ACTIVE_BORDER,
    PANEL_BORDER,
    PAPER,
    RoundedButton,
    RoundedPanel,
    StatusPill,
    ToggleSwitch,
    _button_surface,
    status_tone,
)


class RoundedButtonTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            self.root = tk.Tk()
            self.root.attributes("-alpha", 0.0)
        except tk.TclError as error:
            self.skipTest(f"无法创建隔离 Tk 窗口：{error}")
        self.addCleanup(self.root.destroy)
        self.calls: list[str] = []
        self.button = RoundedButton(self.root, text="测试", command=lambda: self.calls.append("执行"))
        self.button.pack()
        self.root.update()

    def test_release_outside_cancels_and_release_inside_invokes(self) -> None:
        self.button._press(SimpleNamespace())
        self.assertEqual(self.calls, [])
        self.button._release(SimpleNamespace(x=-1, y=-1))
        self.assertEqual(self.calls, [])
        self.button._press(SimpleNamespace())
        self.button._release(SimpleNamespace(x=5, y=5))
        self.assertEqual(self.calls, ["执行"])

    def test_disabled_button_does_not_invoke(self) -> None:
        self.button.configure(state="disabled")
        self.button.invoke()
        self.button._key(SimpleNamespace())
        self.assertEqual(self.calls, [])
        self.button.configure(state="normal")
        self.button._key(SimpleNamespace())
        self.assertEqual(self.calls, ["执行"])

    def test_button_corners_have_antialiased_pixels(self) -> None:
        image = self.button._surface_image
        self.assertIsNotNone(image)
        background = image.get(0, 0)
        fill = image.get(24, 12)
        pixels = {image.get(x, y) for x in range(20) for y in range(12)}
        self.assertIn(background, pixels)
        self.assertIn(fill, pixels)
        self.assertGreater(len(pixels), 3)

    def test_unchanged_state_reuses_image_and_cached_surface(self) -> None:
        image = self.button._surface_image
        self.button._draw()
        self.assertIs(self.button._surface_image, image)
        self.assertLessEqual(_button_surface.cache_info().maxsize, 128)
        self.button.configure(state="disabled")
        self.assertIsNot(self.button._surface_image, image)

    def test_corner_background_matches_parent(self) -> None:
        parent = tk.Frame(self.root, background="#f6e9f1")
        parent.pack()
        button = RoundedButton(parent, text="测试", command=lambda: None)
        button.pack()
        self.root.update()
        self.assertEqual(button._surface_image.get(0, 0), (246, 233, 241))

    def test_panel_corners_blend_directly_into_background(self) -> None:
        panel = RoundedPanel(self.root, height=100)
        panel.pack(fill="both", expand=True)
        self.root.geometry("300x200")
        self.root.update()
        corner = panel._corners[0]
        expected_background = tuple(channel // 257 for channel in self.root.winfo_rgb(PAPER))
        expected_fill = tuple(channel // 257 for channel in self.root.winfo_rgb(PANEL))
        self.assertEqual(corner.get(0, 0), expected_background)
        self.assertEqual(corner.get(19, 19), expected_fill)
        self.assertGreater(len({corner.get(x, y) for x in range(20) for y in range(20)}), 2)
        self.assertEqual(panel.coords(panel._corner_items[2]),
                         [float(panel.winfo_width() - 20), float(panel.winfo_height() - 20)])

    def test_panel_active_highlight_switches_border_color(self) -> None:
        panel = RoundedPanel(self.root, height=100)
        panel.pack(fill="both", expand=True)
        self.root.update()
        self.assertEqual(panel._border_color, PANEL_BORDER)
        panel.set_active(True)
        self.assertEqual(panel._border_color, PANEL_ACTIVE_BORDER)
        panel.set_active(False)
        self.assertEqual(panel._border_color, PANEL_BORDER)

    def test_button_variants_render_distinct_surfaces(self) -> None:
        ghost = RoundedButton(self.root, text="幽灵", variant="ghost", command=lambda: None)
        warning = RoundedButton(self.root, text="提权", variant="warning", command=lambda: None)
        ghost.pack()
        warning.pack()
        self.root.update()
        self.assertNotEqual(ghost._surface_image.get(16, 16), warning._surface_image.get(16, 16))

    def test_toggle_switch_syncs_boolean_var_both_ways(self) -> None:
        var = tk.BooleanVar(value=False)
        switch = ToggleSwitch(self.root, text="选项", variable=var)
        switch.pack()
        self.root.update()
        initial_track = switch._track_image
        switch._click(SimpleNamespace(x=5, y=5))
        self.assertTrue(var.get())
        self.assertIsNot(switch._track_image, initial_track)
        switch._key(SimpleNamespace())
        self.assertFalse(var.get())
        var.set(True)
        self.assertIsNot(switch._track_image, initial_track)

    def test_status_pill_maps_tones_and_reacts_to_string_var(self) -> None:
        self.assertEqual(status_tone("已连接"), "success")
        self.assertEqual(status_tone("桌宠状态：运行中"), "success")
        self.assertEqual(status_tone("桌宠状态：未运行"), "neutral")
        self.assertEqual(status_tone("启动中"), "active")
        self.assertEqual(status_tone("等待关闭设置"), "warning")
        self.assertEqual(status_tone("异常"), "error")

        var = tk.StringVar(value="未启动")
        pill = StatusPill(self.root, textvariable=var, background=PAPER)
        pill.pack()
        self.root.update()
        neutral_surface = pill._surface_image
        var.set("已连接")
        self.root.update()
        self.assertIsNot(pill._surface_image, neutral_surface)
