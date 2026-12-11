"""tests/test_settings_panel.py — Unit tests for the Default + Custom SettingsPanel UI.

Run:  python -m unittest tests.test_settings_panel -v
"""
from __future__ import annotations

import sys
import tkinter as tk
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import SETTINGS_DEFAULTS, clean_reminder_text  # noqa: E402
from app.settings_panel import SettingsPanel, THEME_KEYS_ORDER  # noqa: E402


class SettingsPanelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def test_appearance_tab_default_and_custom_selections_via_ssot_refresh(self) -> None:
        changes: list[tuple[str, object]] = []
        resets: list[str] = []
        store = dict(SETTINGS_DEFAULTS["appearance"], **SETTINGS_DEFAULTS["reminders"])
        panel_ref: list[SettingsPanel] = []

        def on_change(k: str, v: object) -> bool:
            changes.append((k, v))
            store[k] = v
            panel_ref[0].refresh(state=store)
            return True

        def on_reset(sec: str) -> bool:
            resets.append(sec)
            store.update(SETTINGS_DEFAULTS[sec])
            panel_ref[0].refresh(state=store)
            return True

        panel = SettingsPanel(
            self.root,
            lang="zh_TW",
            char_key="chorong",
            state=store,
            on_change=on_change,
            on_reset=on_reset,
        )
        panel_ref.append(panel)
        self.addCleanup(panel.close)

        self.assertTrue(panel.is_section_default("appearance"))
        self.assertEqual(len(THEME_KEYS_ORDER), 9)

        texts = [
            panel.canvas.itemcget(i, "text")
            for i in panel.canvas.find_all()
            if panel.canvas.type(i) == "text"
        ]
        joined = "\n".join(texts)
        self.assertIn("草莓馬卡龍甜點風", joined)
        self.assertIn("丁香紫霧優雅風", joined)

        self.assertTrue(panel.apply_change("bubble_theme", "ruby_velvet"))
        self.assertFalse(panel.is_section_default("appearance"))
        self.assertEqual(panel.state["bubble_theme"], "ruby_velvet")

        self.assertTrue(panel.apply_change("pet_size", "large"))
        self.assertTrue(panel.apply_change("text_size", "small"))
        self.assertEqual(
            changes,
            [("bubble_theme", "ruby_velvet"), ("pet_size", "large"), ("text_size", "small")],
        )

        self.assertTrue(panel.reset_section("appearance"))
        self.assertEqual(resets, ["appearance"])
        self.assertTrue(panel.is_section_default("appearance"))
        self.assertEqual(panel.state["bubble_theme"], "auto")

    def test_reminders_tab_preserves_controller_normalized_ssot_and_previews(self) -> None:
        changes: list[tuple[str, object]] = []
        previews: list[str] = []
        store = dict(SETTINGS_DEFAULTS["appearance"], **SETTINGS_DEFAULTS["reminders"])
        panel_ref: list[SettingsPanel] = []

        def on_change(k: str, v: object) -> bool:
            if k == "sedentary_message":
                cleaned = clean_reminder_text(v)
                if cleaned is None:
                    return False
                store[k] = cleaned
            else:
                store[k] = v
            changes.append((k, store[k]))
            panel_ref[0].refresh(state=store)
            return True

        panel = SettingsPanel(
            self.root,
            lang="zh_TW",
            char_key="eunji",
            initial_tab="reminders",
            state=store,
            on_change=on_change,
            on_preview=lambda kind: (previews.append(kind) or True),
        )
        panel_ref.append(panel)
        self.addCleanup(panel.close)

        self.assertEqual(panel.active_tab, "reminders")
        self.assertTrue(panel.is_section_default("reminders"))
        self.assertIsNotNone(panel.interval_entry)
        self.assertIsNotNone(panel.msg_entry)

        # Enter custom interval 75 minutes
        panel.interval_entry.delete(0, "end")
        panel.interval_entry.insert(0, "75")
        self.assertTrue(panel._submit_custom_interval())
        self.assertEqual(panel.state["sedentary_interval_min"], 75)
        self.assertFalse(panel.is_section_default("reminders"))

        # Enter padded custom reminder note -> controller strips it, panel keeps stripped SSOT!
        panel.msg_entry.delete(0, "end")
        panel.msg_entry.insert(0, "  記得喝水休息一下喔！\n ")
        self.assertTrue(panel._submit_custom_message())
        self.assertEqual(panel.state["sedentary_message"], "記得喝水休息一下喔！")
        self.assertEqual(panel.msg_entry.get(), "記得喝水休息一下喔！")

        # Toggle hourly chime
        self.assertTrue(panel.apply_change("hourly_chime", False))
        self.assertFalse(panel.state["hourly_chime"])

        for style in ("sticky", "standard", "banner"):
            box = panel.canvas.bbox(f"notify_style_option_{style}")
            xy = {"x": (box[0] + box[2]) // 2, "y": (box[1] + box[3]) // 2}
            panel.window.update()
            panel.canvas.event_generate("<ButtonPress-1>", **xy)
            panel.canvas.event_generate("<ButtonRelease-1>", **xy)
            self.assertEqual(changes[-1], ("notify_bubble_style", style))
            self.assertEqual(panel.state["notify_bubble_style"], style)
        panel.refresh(state=dict(store, notify_bubble_style=[]))
        self.assertEqual(panel.state["notify_bubble_style"], "banner")

        # Preview reminder
        self.assertTrue(panel.trigger_preview("sedentary"))
        self.assertEqual(previews, ["sedentary"])

    def test_rejected_changes_and_negative_work_area_clamping(self) -> None:
        panel = SettingsPanel(
            self.root,
            initial_tab="reminders",
            on_change=lambda k, v: False,
            work_area=(-1920, 0, 0, 1080),
        )
        self.addCleanup(panel.close)

        # Placed inside the negative secondary monitor work area
        x, y = panel.last_clamped_pos
        self.assertGreaterEqual(x, -1920)
        self.assertLessEqual(x + panel.w, 0)

        panel.interval_entry.delete(0, "end")
        panel.interval_entry.insert(0, "999")
        self.assertFalse(panel._submit_custom_interval())
        self.assertEqual(panel.state["sedentary_interval_min"], 60)
        self.assertTrue(panel.canvas.find_withtag("interval_error_text"))

        panel.interval_entry.delete(0, "end")
        panel.interval_entry.insert(0, "not_an_int")
        self.assertFalse(panel._submit_custom_interval())
        self.assertEqual(panel.state["sedentary_interval_min"], 60)
        self.assertTrue(panel.canvas.find_withtag("interval_error_text"))

    def test_no_mo_ren_and_clear_bubble_only_scope_and_compact_work_area_fit(self) -> None:
        from app.settings_panel import PANEL_I18N
        for key, table in PANEL_I18N.items():
            self.assertNotIn("默認", table.get("zh_TW", ""), f"{key} still contains 默認")
        self.assertIn("說話氣泡", PANEL_I18N["sec_bubble_theme"]["zh_TW"])
        self.assertIn("說話氣泡", PANEL_I18N["sec_text_size"]["zh_TW"])

        for lang in ("zh_TW", "ko", "en"):
            panel = SettingsPanel(
                self.root,
                lang=lang,
                initial_tab="reminders",
                work_area=(0, 0, 1920, 1080),
            )
            self.addCleanup(panel.close)
            panel.canvas.update_idletasks()
            desc_box = panel.canvas.bbox("pet_first_desc")
            priv_box = panel.canvas.bbox("btn_toggle_privacy")
            self.assertIsNotNone(desc_box)
            self.assertIsNotNone(priv_box)
            self.assertLess(desc_box[3], priv_box[1], f"pet_first_desc overlaps privacy in {lang}")
            b60 = [panel.canvas.bbox(i) for i in panel.canvas.find_withtag("interval_60")]
            self.assertEqual(len(b60), 2)
            rect_box, txt_box = b60[0], b60[1]
            self.assertGreaterEqual(txt_box[0], rect_box[0])
            self.assertLessEqual(txt_box[2], rect_box[2])

    def test_all_nine_theme_cards_fit_without_clipping_or_wrapping_and_fast_refresh(self) -> None:
        for lang in ("zh_TW", "ko", "en"):
            for sel in ("auto", "classic", "chorong_pink"):
                panel = SettingsPanel(
                    self.root,
                    lang=lang,
                    initial_tab="appearance",
                    state={"bubble_theme": sel},
                    work_area=(0, 0, 1920, 1080),
                )
                self.addCleanup(panel.close)
                panel.canvas.update_idletasks()
                classic_txt = panel.canvas.itemcget("theme_txt_classic", "text")
                self.assertNotIn("(Classic)", classic_txt)
                for tkey in THEME_KEYS_ORDER:
                    bg_box = panel.canvas.bbox(f"theme_bg_{tkey}")
                    txt_box = panel.canvas.bbox(f"theme_txt_{tkey}")
                    self.assertIsNotNone(bg_box)
                    self.assertIsNotNone(txt_box)
                    self.assertGreaterEqual(txt_box[0], bg_box[0])
                    self.assertLessEqual(txt_box[2], bg_box[2] - round(4 * panel.ui_scale))
                    self.assertGreaterEqual(txt_box[1], bg_box[1])
                    self.assertLessEqual(txt_box[3], bg_box[3])
                    if tkey == "classic":
                        self.assertLessEqual((txt_box[3] - txt_box[1]) / panel.ui_scale, 22.0)

                # Same-tab state refresh updates in-place without rebuilding canvas items
                before_ids = panel.canvas.find_all()
                panel.refresh(state={"bubble_theme": "ruby_velvet", "pet_size": "large"})
                after_ids = panel.canvas.find_all()
                self.assertEqual(before_ids, after_ids)
                self.assertIn("✓", panel.canvas.itemcget("theme_txt_ruby_velvet", "text"))
                panel.close()

    def test_persistent_named_fonts_single_click_dispatcher_and_1366x728_high_dpi_fit(self) -> None:
        prev_scaling = self.root.tk.call("tk", "scaling")
        self.addCleanup(self.root.tk.call, "tk", "scaling", prev_scaling)
        for dpi in (96, 144, 192):
            self.root.tk.call("tk", "scaling", dpi / 72)
            for lang in ("zh_TW", "ko", "en"):
                for tab in ("appearance", "reminders"):
                    panel = SettingsPanel(
                        self.root,
                        lang=lang,
                        initial_tab=tab,
                        work_area=(0, 0, 1366, 728),
                    )
                    self.addCleanup(panel.close)
                    panel.canvas.update_idletasks()
                    self.assertGreater(len(panel._fonts), 0)
                    # Verify no tag_bind callbacks are attached on any tag
                    self.assertEqual(panel.canvas.tag_bind("btn_close"), ())
                    if tab == "reminders":
                        d_box = panel.canvas.bbox("pet_first_desc")
                        p_box = panel.canvas.bbox("btn_toggle_privacy")
                        self.assertLess(d_box[3], p_box[1], (dpi, lang, d_box, p_box))
                        label_box = panel.canvas.bbox("notify_style_label")
                        self.assertLess(p_box[3], label_box[1], (dpi, lang, p_box, label_box))
                        previous_right = 0
                        for style in ("banner", "sticky", "standard"):
                            tag = f"notify_style_option_{style}"
                            background, text = panel.canvas.find_withtag(tag)
                            left, top, right, bottom = panel.canvas.bbox(background)
                            tx0, ty0, tx1, ty1 = panel.canvas.bbox(text)
                            self.assertLess(previous_right, left, (dpi, lang, style))
                            self.assertLess(label_box[3], top, (dpi, lang, style))
                            self.assertTrue(left < tx0 < tx1 < right and top < ty0 < ty1 < bottom,
                                            (dpi, lang, style, panel.canvas.bbox(text)))
                            self.assertLess(bottom, panel.h, (dpi, lang, style))
                            previous_right = right
                    for item in panel.canvas.find_all():
                        if panel.canvas.type(item) == "text":
                            x1, y1, x2, y2 = panel.canvas.bbox(item)
                            self.assertGreaterEqual(x1, 0, (dpi, lang, tab))
                            self.assertLessEqual(x2, panel.w, (dpi, lang, tab))
                            self.assertGreaterEqual(y1, 0, (dpi, lang, tab))
                            self.assertLessEqual(y2, panel.h, (dpi, lang, tab))
                    panel.close()


    def test_reminder_entries_scale_once_and_stay_inside_their_cards_at_high_dpi(self) -> None:
        """Regression: Canvas.scale() already scales window items, so the custom-minute
        and custom-message entries must be design_size * ui_scale (not ui_scale²) and
        must not cover the -5/+5/apply buttons, the card frame or the hint text."""
        prev_scaling = self.root.tk.call("tk", "scaling")
        self.addCleanup(self.root.tk.call, "tk", "scaling", prev_scaling)

        def entry_rect(c: tk.Canvas, widget: tk.Widget) -> tuple[float, float, float, float]:
            item = next(i for i in c.find_all()
                        if c.type(i) == "window" and c.itemcget(i, "window") == str(widget))
            cx, cy = c.coords(item)
            w, h = float(c.itemcget(item, "width")), float(c.itemcget(item, "height"))
            return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2

        def overlaps(a, b) -> bool:
            return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]

        for dpi in (96, 120, 144, 192):
            self.root.tk.call("tk", "scaling", dpi / 72)
            for lang in ("zh_TW", "ko", "en"):
                for char_key in ("chorong", "hayoung"):
                    with self.subTest(dpi=dpi, lang=lang, char_key=char_key):
                        panel = SettingsPanel(
                            self.root, lang=lang, char_key=char_key, initial_tab="reminders",
                            state=dict(SETTINGS_DEFAULTS["appearance"], **SETTINGS_DEFAULTS["reminders"]),
                            work_area=(0, 0, 4000, 3000),  # no fit-shrink: ui_scale == dpi/96
                        )
                        self.addCleanup(panel.close)
                        c = panel.canvas
                        c.update_idletasks()
                        s = panel.ui_scale
                        self.assertAlmostEqual(s, dpi / 96, places=2)

                        iv = entry_rect(c, panel.interval_entry)
                        msg = entry_rect(c, panel.msg_entry)
                        self.assertAlmostEqual(iv[2] - iv[0], 64 * s, delta=1.5)
                        self.assertAlmostEqual(iv[3] - iv[1], 26 * s, delta=1.5)
                        self.assertAlmostEqual(msg[2] - msg[0], 396 * s, delta=1.5)
                        self.assertAlmostEqual(msg[3] - msg[1], 26 * s, delta=1.5)

                        for tag in ("btn_min_dec", "btn_min_inc", "btn_apply_interval"):
                            self.assertFalse(overlaps(iv, c.bbox(tag)), (tag, iv, c.bbox(tag)))
                        for tag in ("btn_apply_msg", "btn_msg_default"):
                            self.assertFalse(overlaps(msg, c.bbox(tag)), (tag, msg, c.bbox(tag)))
                        # Inside the message card (18..w-18, 396..492 design px) and above the hint.
                        self.assertGreaterEqual(msg[0], 18 * s)
                        self.assertLessEqual(msg[2], (panel._design_w - 18) * s)
                        self.assertGreaterEqual(msg[1], 396 * s)
                        self.assertLessEqual(msg[3], 492 * s)
                        hint = next(i for i in c.find_all() if c.type(i) == "text"
                                    and abs(c.coords(i)[1] - 480 * s) < 1 and c.coords(i)[0] < 40 * s)
                        self.assertLessEqual(msg[3], c.bbox(hint)[1] + 1, (msg, c.bbox(hint)))
                        # The interval entry stays within the sedentary card row.
                        self.assertLessEqual(iv[3], 275 * s)
                        panel.close()

    def test_notification_guide_opens_once_in_each_language_and_closes_with_the_panel(self) -> None:
        from app.notif_guide import GUIDE
        apps = ("LINE", "Telegram", "Teams", "Outlook", "Gmail")
        self.assertEqual({len(v) for v in GUIDE.values()}, {len(GUIDE["zh_TW"])})
        for lang in ("zh_TW", "ko", "en"):
            with self.subTest(lang=lang):
                panel = SettingsPanel(self.root, lang=lang, char_key="eunji",
                                      state=dict(SETTINGS_DEFAULTS["appearance"], **SETTINGS_DEFAULTS["reminders"]),
                                      initial_tab="reminders")
                self.addCleanup(panel.close)
                self.assertTrue(panel.canvas.find_withtag("btn_notif_guide"))
                self.assertTrue(panel.open_notif_guide())
                guide = panel.notif_guide
                self.assertTrue(panel.open_notif_guide())            # a second click lifts the same window
                self.assertIs(panel.notif_guide, guide)
                text = guide.text.get("1.0", "end")
                for app in apps:
                    self.assertIn(app, text)
                self.assertEqual(guide.text.cget("state"), "disabled")
                panel.close()
                self.assertTrue(guide.closed)


if __name__ == "__main__":
    unittest.main()
