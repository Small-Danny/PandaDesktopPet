"""Performance regressions (派工 D): bubble text measuring and Food Café rendering.

* ``layout_lines`` must give exactly the lines of the original append-and-remeasure
  greedy algorithm (kept below as the reference) with far fewer measure calls.
* A 975-character notice must build with a few dozen Tk ``font.measure`` calls
  (5,937 before) and lay out exactly as without the lower-bound shortcuts.
* The decorated-frame cache honours its byte budget and closes evicted images.
* The Food Café uploads only the icons on screen and refresh() reconfigures the
  existing canvas items instead of rebuilding them.

Run:  python -m unittest tests.test_bubble_food_perf -v
"""
from __future__ import annotations

import math
import random
import sys
import tkinter as tk
import tkinter.font as tkfont
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image  # noqa: E402

import app.bubble as bubble_mod  # noqa: E402
from app.bubble import KawaiiSpeechBubble  # noqa: E402
from app.bubble_layout import _can_break, is_emoji, iter_clusters, layout_lines  # noqa: E402
from app.bubble_themes import THEMES  # noqa: E402
from app.food_panel import FoodCafePanel, filter_foods_by_tab  # noqa: E402
from app.platform.win32 import WorkArea  # noqa: E402

LONG_975 = ("今天也要記得起來動一動、喝杯水喔！粉熊陪你一起加油～ Apink forever 🐼💕 " * 40)[:975]


def reference_layout_lines(text, max_width, measure, emoji_width):
    """The pre-optimisation algorithm, verbatim, as the behavioural oracle."""
    def width(clusters):
        total, run = 0.0, []
        for cluster in clusters:
            if is_emoji(cluster):
                if emoji_width > max_width:
                    raise ValueError("emoji_width exceeds max_width; reduce icon size")
                if run:
                    total += measure("".join(run))
                    run.clear()
                total += emoji_width
            else:
                run.append(cluster)
        if run:
            total += measure("".join(run))
        return total

    lines = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        pending = []
        for cluster in iter_clusters(paragraph):
            pending.append(cluster)
            while width(pending) > max_width:
                if len(pending) == 1:
                    lines.append(tuple(pending))
                    pending.clear()
                    break
                split = next((i for i in range(len(pending) - 1, 0, -1)
                              if _can_break(pending[i - 1], pending[i])), len(pending) - 1)
                lines.append(tuple(pending[:split]))
                pending = pending[split:]
        if pending or not paragraph:
            lines.append(tuple(pending))
    return tuple(lines)


ALPHABET = (list("abcdefghij  ,.!AVWi") + list("今天記得喝水粉熊陪你") + list("오하영초롱") +
            ["🐼", "💕", "👍🏽", "é", "\n", "\r\n", "    ", "Ｗ", "1️⃣"])


def fake_measure(text: str) -> float:
    """Monotone, non-additive (kerning pairs, rounding) like a real font."""
    w = sum(16 if ord(c) > 0x2E80 else 3 if c in " .,i!" else 9 for c in text)
    w -= 2 * text.count("AV") + text.count("Wa")
    return float(math.ceil(w * 1.07))


class LayoutLinesEquivalenceTest(unittest.TestCase):
    def test_matches_reference_on_random_text_with_fake_font(self) -> None:
        rng = random.Random(20261211)
        for case in range(400):
            text = "".join(rng.choice(ALPHABET) for _ in range(rng.randint(0, 160)))
            width = rng.choice((18, 40, 75, 120, 233, 300, 480))
            with self.subTest(case=case, width=width, text=text):
                self.assertEqual(layout_lines(text, width, fake_measure, 14),
                                 reference_layout_lines(text, width, fake_measure, 14))

    def test_matches_reference_with_real_tk_font_and_uses_far_fewer_measures(self) -> None:
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        font = tkfont.Font(root=root, family="Microsoft JhengHei", size=10)
        calls = {"new": 0, "ref": 0}

        def counted(kind):
            def measure(text):
                calls[kind] += 1
                return font.measure(text)
            return measure

        rng = random.Random(7)
        texts = [LONG_975, LONG_975.replace(" ", ""), "x" * 300]
        texts += ["".join(rng.choice(ALPHABET) for _ in range(rng.randint(20, 400))) for _ in range(25)]
        for width in (120, 266, 318, 402):
            for text in texts:
                with self.subTest(width=width, text=text[:30]):
                    self.assertEqual(layout_lines(text, width, counted("new"), 18),
                                     reference_layout_lines(text, width, counted("ref"), 18))
        self.assertLess(calls["new"] * 5, calls["ref"], calls)

    def test_oversized_emoji_still_raises(self) -> None:
        with self.assertRaises(ValueError):
            layout_lines("ab🐼", 10, fake_measure, 30)


class LongBubbleMeasureTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.desktop = mock.Mock()
        self.desktop.work_area_for_point.return_value = WorkArea(0, 0, 1920, 1040)

    def _build(self, theme: str, style: str, message: str):
        return KawaiiSpeechBubble(self.root, 600, 700, 192, "✦ 吳夏榮", message,
                                  sub_badge="專屬互動｜久坐提醒", badge_text="— 粉熊",
                                  desktop=self.desktop, theme=THEMES[theme], duration_ms=60_000,
                                  notify_style=style)

    @staticmethod
    def _snapshot(b):
        mc, c = b.message_canvas, b.canvas
        inner = [(mc.type(i), [round(v, 1) for v in mc.coords(i)],
                  mc.itemcget(i, "text") if mc.type(i) == "text" else "") for i in mc.find_all()]
        outer = [(c.type(i), [round(v, 1) for v in c.coords(i)],
                  c.itemcget(i, "text") if c.type(i) == "text" else "") for i in c.find_all()]
        return b.width, b.height, b.scrollable, mc.cget("scrollregion"), inner, outer

    def test_975_char_notice_needs_few_measures_and_lays_out_as_without_shortcuts(self) -> None:
        original = tkfont.Font.measure
        calls = [0]

        def counting(font, *args, **kwargs):
            calls[0] += 1
            return original(font, *args, **kwargs)

        messages = {"long": LONG_975, "medium": LONG_975[:140], "short": "記得喝水喔！🐼",
                    "two": "Teams 新訊息\n" + LONG_975[:60]}
        for theme in ("classic", "chorong_pink"):
            for style in ("standard", "banner", "sticky"):
                for kind, message in messages.items():
                    with self.subTest(theme=theme, style=style, kind=kind):
                        with mock.patch.object(tkfont.Font, "measure", counting):
                            calls[0] = 0
                            fast = self._build(theme, style, message)
                            used = calls[0]
                        try:
                            got = self._snapshot(fast)
                        finally:
                            fast.dismiss()
                        if kind == "long":
                            self.assertTrue(got[2])            # still a scrolling card
                            self.assertLess(used, 400, used)   # 2,898..5,937 before
                        # Disabling the lower-bound shortcuts = the original control flow.
                        with mock.patch.object(KawaiiSpeechBubble, "_message_bounds",
                                               lambda self, message, width: (0, 0)):
                            slow = self._build(theme, style, message)
                        try:
                            self.assertEqual(got, self._snapshot(slow))
                        finally:
                            slow.dismiss()


class FrameCacheBudgetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.saved = list(bubble_mod._FRAME_CACHE.items())
        bubble_mod._FRAME_CACHE.clear()
        self.addCleanup(self._restore)

    def _restore(self) -> None:
        bubble_mod._FRAME_CACHE.clear()
        bubble_mod._FRAME_CACHE.update(self.saved)

    def test_byte_budget_evicts_oldest_and_closes_images(self) -> None:
        images = [Image.new("RGBA", (100, 100)) for _ in range(5)]     # 40,000 bytes each
        with mock.patch.object(bubble_mod, "_FRAME_CACHE_MAX_BYTES", 100_000):
            for index, image in enumerate(images):
                bubble_mod._FRAME_CACHE[index] = image
                bubble_mod._trim_frame_cache()
        self.assertEqual(list(bubble_mod._FRAME_CACHE), [3, 4])
        for evicted in images[:3]:
            with self.assertRaises(ValueError):       # closed: pixel data released
                evicted.load()
        bubble_mod.clear_frame_cache()
        self.assertEqual(len(bubble_mod._FRAME_CACHE), 0)


class FoodPanelReuseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def _panel(self, **kwargs) -> FoodCafePanel:
        panel = FoodCafePanel(self.root, work_area=(0, 0, 1920, 1040), **kwargs)
        self.addCleanup(panel.close)
        return panel

    @staticmethod
    def _tile_texts(panel: FoodCafePanel, food_id: str) -> list[str]:
        cv = panel.canvas
        return [cv.itemcget(i, "text") for i in cv.find_withtag(f"food_{food_id}")
                if cv.type(i) == "text" and cv.itemcget(i, "state") != "hidden"]

    def test_open_uploads_only_visible_icons_and_tabs_upload_lazily(self) -> None:
        panel = self._panel()
        meal = [f["id"] for f in filter_foods_by_tab("meal")][:panel.COLS * panel.VISIBLE_ROWS]
        self.assertEqual(set(panel._icon_cache), set(meal) - panel._icon_failed)
        panel.select_tab("drink")
        drink = {f["id"] for f in filter_foods_by_tab("drink")}
        self.assertTrue(drink - panel._icon_failed <= set(panel._icon_cache))
        for fid in drink - panel._icon_failed:
            images = [i for i in panel.canvas.find_withtag(f"food_{fid}") if panel.canvas.type(i) == "image"]
            self.assertEqual(len(images), 1, fid)

    def test_refresh_reuses_canvas_items_and_updates_stamps_and_satiety(self) -> None:
        satiety = [40.0]
        panel = self._panel(satiety_getter=lambda: satiety[0], lang="zh_TW")
        cv = panel.canvas
        before = cv.find_all()
        fid = filter_foods_by_tab("meal")[0]["id"]
        self.assertNotIn("💖 本命", self._tile_texts(panel, fid))
        self.assertEqual(cv.find_withtag("satiety_full_hint"), ())

        satiety[0] = 100.0
        panel.refresh(outcomes={fid: "favourite"})
        after = cv.find_all()
        self.assertTrue(set(before) <= set(after))          # nothing deleted / rebuilt ...
        self.assertEqual(len(after) - len(before), 2)       # ... only the stamp pill + text are new
        self.assertIn("💖 本命", self._tile_texts(panel, fid))
        self.assertTrue(cv.find_withtag("satiety_full_hint"))
        self.assertIn("100%", cv.itemcget("satiety_label", "text"))
        self.assertIn("1/", cv.itemcget("pokedex_text", "text"))

        panel.refresh(outcomes={fid: "disliked"})
        self.assertIn("⚡ 避雷", self._tile_texts(panel, fid))
        panel.refresh(outcomes={})
        self.assertNotIn("⚡ 避雷", self._tile_texts(panel, fid))
        self.assertEqual(cv.find_all(), after)              # stamps are reused, hidden, not deleted
        hidden_tagged = [i for i in cv.find_all()
                         if cv.itemcget(i, "state") == "hidden" and cv.gettags(i)]
        self.assertEqual(hidden_tagged, [])                  # hidden items are never hit-tested

        panel.refresh(lang="en")                             # language changes rebuild the chrome
        self.assertIn("Satiety", cv.itemcget("satiety_label", "text"))

    def test_close_releases_icons(self) -> None:
        panel = self._panel()
        self.assertTrue(panel._icon_cache)
        panel.close()
        self.assertEqual(panel._icon_cache, {})


if __name__ == "__main__":
    unittest.main()
