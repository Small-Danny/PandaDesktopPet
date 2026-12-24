"""B7: every visible string follows the chosen language (zh_TW / ko / en).

Checks the entry points the user saw in the wrong language: the manual sleep
line, storage error bubbles, hourly chime, standby screen texts, and that all
locale tables carry the same keys and placeholders, plus Batch B trilingual
action labels, localized default nicknames, and dynamic UI window refresh.
"""
from __future__ import annotations

import datetime as dt
import re
import string
import time
import tkinter as tk
import types
import unittest
import unittest.mock as mock

from app.birthday_dialog import BirthdayDialog, DEFAULT_NICKNAME, clean_nickname
from app.collection_panel import action_candidates
from app.engine.calendar import SEDENTARY_LINES, CalendarScheduler
from app.engine.contracts import Clock
from app.i18n import (
    LOCALES,
    MEMBER_SHORT_NAME_MAP,
    THEME_NAME_MAP,
    format_long_date,
    get_action_label,
    get_default_nickname,
    get_member_short_name,
    is_default_nickname,
    t,
)
from app.main import PandaPet
from app.notif_guide import CLOSE as GUIDE_CLOSE, TITLE as GUIDE_TITLE, NotifGuideWindow
from app.paths import resource_dir
from app.sprites import SpriteLibrary
from app.standby import PandaStandbyOverlay
from app.status_card import PandaStatusCard
from app.tools.debug_panel import DebugBindings, DeveloperDebugPanel, TEXT as DEBUG_TEXT
from app.tray import PandaSystemTray

LANGS = ("zh_TW", "ko", "en")
HAN = re.compile(r"[一-鿿]")          # Chinese characters
HANGUL = re.compile(r"[가-힯]")


def _placeholders(pattern: str) -> set[str]:
    return {field for _, field, _, _ in string.Formatter().parse(pattern) if field}


class _Clock(Clock):
    def __init__(self, now: dt.datetime) -> None:
        self._now = now

    def now(self) -> dt.datetime:
        return self._now

    def monotonic(self) -> float:
        return 0.0


class LocaleTableTest(unittest.TestCase):
    def test_every_key_in_every_language_with_same_placeholders(self) -> None:
        keys = set().union(*(set(table) for table in LOCALES.values()))
        for lang in LANGS:
            self.assertEqual(keys - set(LOCALES[lang]), set(), f"{lang} lacks keys")
        for key in sorted(keys):
            with self.subTest(key=key):
                expected = _placeholders(LOCALES["zh_TW"][key])
                for lang in LANGS:
                    self.assertTrue(LOCALES[lang][key].strip(), f"{lang}.{key} is empty")
                    self.assertEqual(_placeholders(LOCALES[lang][key]), expected, f"{lang}.{key}")

    def test_ko_and_en_texts_are_not_chinese(self) -> None:
        # Korean text may legitimately contain no Hangul (emoji, names), but never Chinese.
        for lang in ("en", "ko"):
            for key, text in LOCALES[lang].items():
                if key == "lang_switch":  # "🌐 Language / 語言 / 언어" lists every language on purpose
                    continue
                self.assertFalse(HAN.search(text), f"{lang}.{key}: {text}")

    def test_member_short_names_and_dates(self) -> None:
        for key in MEMBER_SHORT_NAME_MAP:
            self.assertTrue(HAN.search(get_member_short_name(key, "zh_TW")))
            self.assertTrue(HANGUL.search(get_member_short_name(key, "ko")))
            self.assertRegex(get_member_short_name(key, "en"), r"^[A-Z][a-z]+$")
        self.assertEqual(format_long_date(2026, 12, 30, 2, "zh_TW"), "2026 年 12 月 30 日 週三")
        self.assertEqual(format_long_date(2026, 12, 30, 2, "ko"), "2026년 12월 30일 수요일")
        self.assertEqual(format_long_date(2026, 12, 30, 2, "en"), "Wednesday, December 30, 2026")


class CalendarLanguageTest(unittest.TestCase):
    def test_hourly_chime_follows_language(self) -> None:
        expected = {"zh_TW": "下午 2 點", "ko": "오후 2시", "en": "2 PM"}
        for lang, fragment in expected.items():
            with self.subTest(lang=lang):
                sched = CalendarScheduler(clock=_Clock(dt.datetime(2026, 6, 1, 14, 0)),
                                          sedentary_interval_min=0, user_birthday=None)
                events = sched.poll_all_due_events("chorong", lang=lang)
                chimes = [e for e in events if e.kind == "calendar.chime.14"]
                self.assertEqual(len(chimes), 1)
                self.assertIn(fragment, chimes[0].payload["text"])

    def test_sedentary_lines_exist_per_language(self) -> None:
        self.assertEqual({len(v) for v in SEDENTARY_LINES.values()}, {4})
        for line in SEDENTARY_LINES["en"] + SEDENTARY_LINES["ko"]:
            self.assertFalse(HAN.search(line), line)


class PetEntryPointTest(unittest.TestCase):
    """Methods run on a stand-in ``self`` so no pet window is created."""

    def test_storage_errors_are_translated_when_shown(self) -> None:
        for lang, header in (("ko", "⚠ 설정 파일"), ("en", "⚠ Settings file")):
            with self.subTest(lang=lang):
                shown = []
                fake = types.SimpleNamespace(
                    lang=lang,
                    _persist_errors=[("persist_save_failed", "disk full")],
                    _toast=lambda msg, **kw: shown.append((msg, kw)),
                )
                PandaPet._report_persist_errors(fake)
                self.assertEqual(len(shown), 1)
                msg, kw = shown[0]
                self.assertEqual(msg, t("persist_save_failed", lang, error="disk full"))
                self.assertEqual(kw["header"], header)
                self.assertFalse(HAN.search(msg + kw["header"]))
                self.assertEqual(fake._persist_errors, [])

    def test_manual_sleep_line_uses_language(self) -> None:
        for lang in ("ko", "en"):
            with self.subTest(lang=lang):
                shown = []
                fake = types.SimpleNamespace(
                    lang=lang, char_key="bomi",
                    record_activity=lambda: None,
                    coord=types.SimpleNamespace(snapshot=lambda: types.SimpleNamespace(active=None)),
                    _set_ambient=lambda state: None,
                    _toast=lambda msg, **kw: shown.append(msg),
                )
                PandaPet.set_state(fake, "sleep", manual=True)
                self.assertEqual(len(shown), 1)
                self.assertFalse(HAN.search(shown[0]), shown[0])

    def test_short_names_follow_language(self) -> None:
        for lang in LANGS:
            fake = types.SimpleNamespace(lang=lang)
            names = PandaPet._member_short_names(fake)
            self.assertEqual(names, {k: get_member_short_name(k, lang) for k in MEMBER_SHORT_NAME_MAP})


class StandbyLanguageTest(unittest.TestCase):
    def test_standby_texts_follow_language(self) -> None:
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        sprites = SpriteLibrary(resource_dir()).load_member("bomi", root)
        names = {"ko": "보미", "en": "Bomi"}
        with mock.patch("ctypes.windll.user32.LockWorkStation", create=True) as lock:
            for lang in ("ko", "en"):
                with self.subTest(lang=lang):
                    ov = PandaStandbyOverlay(
                        parent=root, char_key="bomi", char_name=names[lang],
                        frames=sprites.frames, flipped_walk_frames=sprites.flipped("walk"),
                        passion_points=3480, companion_minutes=60, on_close=None,
                        lock_on_exit=True, show_panda_tags=True, scene="campfire", lang=lang,
                    )
                    # Human input must not dismiss the overlay while text is inspected.
                    ov.win.unbind("<Motion>")
                    ov.win.unbind("<ButtonPress>")
                    ov.win.unbind("<Key>")
                    end = time.time() + 0.6
                    while time.time() < end:
                        root.update()
                        time.sleep(0.01)
                    texts = [ov.canvas.itemcget(i, "text") for i in ov.canvas.find_all()
                             if ov.canvas.type(i) == "text"]
                    joined = "\n".join(texts)
                    self.assertFalse(HAN.search(joined), joined)
                    self.assertIn(t("standby_exit_hint", lang), joined)
                    self.assertIn(t("scene_campfire", lang), joined)
                    self.assertIn(names[lang], joined)
                    ov.lock_on_exit = False  # never lock the real workstation from a test
                    ov.handle_exit(None)
        lock.assert_not_called()


class BatchBTrilingualSwitchTest(unittest.TestCase):
    def test_korean_and_english_polish_fixes(self) -> None:
        for key in (
            "notify_relay_status",
            "hourly_chime_status",
            "cameo_auto_status",
            "notify_privacy_status",
        ):
            for status_key in ("status_on", "status_off"):
                rendered = t(key, "ko", status=t(status_key, "ko"))
                self.assertNotIn("켜짐되었습니다", rendered)
                self.assertNotIn("꺼짐되었습니다", rendered)
                self.assertIn(t(status_key, "ko"), rendered)

        self.assertEqual(t("collection_return", "ko"), "오랜만이에요! 보고 싶었어요~")
        self.assertEqual(t("collection_playing", "ko", name="산책하기"), "재생 중: 산책하기")
        self.assertNotIn("은지: 교복 학생 은지", t("special_move_eunji_fortune_student", "ko"))
        self.assertNotIn("！", t("cheer", "ko"))
        self.assertNotIn("【", t("theme_switched", "ko", theme="A"))
        self.assertNotIn("【", t("theme_switched", "en", theme="A"))
        self.assertNotIn("（", t("windows_notif_more_queued", "ko", n=2))
        self.assertNotIn("・", t("dome_eunji_dream_title", "ko"))
        self.assertEqual(t("status_songs", "en"), "🎵 Song Timeline")
        self.assertEqual(t("scene_campfire", "en"), "Campfire Night")
        self.assertNotIn("(Classic)", THEME_NAME_MAP["classic"]["en"])

    def test_all_runtime_ok_collection_actions_have_trilingual_labels(self) -> None:
        lib = SpriteLibrary(resource_dir(), display_px=120)
        members = ("chorong", "bomi", "eunji", "namjoo", "hayoung")
        checked = 0
        for member in members:
            cands = action_candidates(lib, member)
            self.assertTrue(cands, f"no action candidates for {member}")
            if member == "chorong":
                self.assertIn("cameo_greet_wave", cands)
            if member == "hayoung":
                self.assertIn("xmas_special_v6/hayoung_xmas_mini_snowman", cands)
            for action in cands:
                zh = get_action_label(action, "zh_TW", member)
                ko = get_action_label(action, "ko", member)
                en = get_action_label(action, "en", member)
                self.assertTrue(zh.strip() and ko.strip() and en.strip())
                self.assertFalse(
                    zh == ko == en,
                    f"untranslated action label for {member}.{action}: {zh!r}",
                )
                checked += 1
        self.assertGreaterEqual(checked, 150)

    def test_default_nickname_localization_and_calendar(self) -> None:
        self.assertEqual(get_default_nickname("zh_TW"), "粉熊")
        self.assertEqual(get_default_nickname("ko"), "판다")
        self.assertEqual(get_default_nickname("en"), "PANDA")
        self.assertTrue(is_default_nickname(""))
        self.assertTrue(is_default_nickname("粉熊"))
        self.assertTrue(is_default_nickname("판다"))
        self.assertTrue(is_default_nickname("PANDA"))
        self.assertFalse(is_default_nickname("Alice"))
        self.assertEqual(clean_nickname("", "ko"), "판다")
        self.assertEqual(clean_nickname("  ", "en"), "PANDA")

        for lang, expected in (("zh_TW", "粉熊"), ("ko", "판다"), ("en", "PANDA")):
            sched = CalendarScheduler(
                clock=_Clock(dt.datetime(2026, 4, 19, 12, 0)),
                user_birthday=(4, 19),
                user_nickname=DEFAULT_NICKNAME,
            )
            req = sched.check_user_birthday("chorong", lang=lang)
            self.assertIsNotNone(req)
            self.assertIn(expected, req.payload["title"])
            self.assertIn(expected, req.payload["text"])
            if lang != "zh_TW":
                self.assertNotIn("粉熊", req.payload["title"])
                self.assertNotIn("粉熊", req.payload["text"])

        sched_custom = CalendarScheduler(
            clock=_Clock(dt.datetime(2026, 4, 19, 12, 0)),
            user_birthday=(4, 19),
            user_nickname="Mina",
        )
        req_en = sched_custom.check_user_birthday("eunji", lang="en")
        self.assertIsNotNone(req_en)
        self.assertIn("Mina", req_en.payload["title"])
        self.assertIn("Mina", req_en.payload["text"])

    def test_tray_set_language_updates_title_and_menu(self) -> None:
        tray = PandaSystemTray.__new__(PandaSystemTray)
        tray.lang = "zh_TW"
        tray.is_visible = True
        tray.on_wake_pet = lambda: None
        tray.on_hide_pet = lambda: None
        tray.on_status_card = lambda: None
        tray.on_collection = lambda: None
        tray.on_exit = lambda: None
        updated: list[bool] = []
        tray.icon = types.SimpleNamespace(
            title=t("tray_tip", "zh_TW"),
            menu=None,
            update_menu=lambda: updated.append(True),
        )

        tray.set_language("ko")
        self.assertEqual(tray.icon.title, t("tray_tip", "ko"))
        self.assertIsNotNone(tray.icon.menu)
        self.assertEqual(len(updated), 1)

        tray.set_language("en")
        self.assertEqual(tray.icon.title, t("tray_tip", "en"))
        self.assertEqual(len(updated), 2)

    def test_ui_windows_dynamic_language_switch(self) -> None:
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk unavailable: {exc}")
        root.withdraw()
        try:
            guide = NotifGuideWindow(root, lang="zh_TW")
            try:
                self.assertEqual(guide.window.title(), GUIDE_TITLE["zh_TW"])
                guide.set_language("ko")
                self.assertEqual(guide.window.title(), GUIDE_TITLE["ko"])
                self.assertEqual(guide._close_btn.cget("text"), GUIDE_CLOSE["ko"])
                guide.set_language("en")
                self.assertEqual(guide.window.title(), GUIDE_TITLE["en"])
                self.assertEqual(guide._close_btn.cget("text"), GUIDE_CLOSE["en"])
            finally:
                guide.close()

            bindings = DebugBindings(
                snapshot=lambda: {"member": "chorong"},
                members=("chorong", "bomi"),
                switch_member=lambda _m: None,
                actions=lambda: ("idle", "walk"),
                play=lambda _a: None,
                pause=lambda _p: None,
                step=lambda _d: None,
                shift_hours=lambda _h: None,
                reset_time=lambda: None,
                release=lambda: None,
                lang="zh_TW",
            )
            panel = DeveloperDebugPanel(root, bindings)
            try:
                self.assertEqual(panel.window.title(), DEBUG_TEXT["zh_TW"]["title"])
                panel.set_language("ko")
                self.assertEqual(panel.window.title(), DEBUG_TEXT["ko"]["title"])
                self.assertEqual(panel.status.get(), DEBUG_TEXT["ko"]["ready"])
                panel.set_language("en")
                self.assertEqual(panel.window.title(), DEBUG_TEXT["en"]["title"])
                self.assertEqual(panel.status.get(), DEBUG_TEXT["en"]["ready"])
            finally:
                panel.close()

            card = PandaStatusCard(root, char_key="chorong", char_name="初瓏 (Chorong)", lang="zh_TW")
            try:
                self.assertEqual(card.window.title(), f"{t('status_card', 'zh_TW')} - 初瓏 (Chorong)")
                card.refresh(
                    char_key="chorong",
                    char_name="Chorong",
                    badge_desc="Leader",
                    passion_points=10,
                    companion_start_time=0.0,
                    feed_count=1,
                    lang="en",
                    satiety=5.0,
                )
                self.assertEqual(card.window.title(), f"{t('status_card', 'en')} - Chorong")
            finally:
                card.close()

            dlg = BirthdayDialog(
                root,
                current=(4, 19),
                nickname=DEFAULT_NICKNAME,
                on_save=lambda _m, _d, _n: None,
                lang="en",
            )
            try:
                self.assertEqual(dlg.nickname.get(), "PANDA")
                dlg.refresh_theme("chorong", lang="ko")
                self.assertEqual(dlg.nickname.get(), "판다")
                self.assertEqual(dlg.win.title(), "내 생일 설정")
            finally:
                dlg.close()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


if __name__ == "__main__":
    unittest.main()
