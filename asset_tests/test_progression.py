"""Discovery, persistence and render boundaries, without starting Tk or a pet."""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from app.engine import progression as p
from app.personalities import (
    MEMBER_INFO,
    WARM_QUOTES,
    choose_chat_quote,
    choose_warm_quote,
    get_member_badge,
    member_quote_catalog,
)
from app.storage.settings import PersistenceService


TODAY = date(2026, 12, 19)


class ProgressionTest(unittest.TestCase):
    def test_add_reorder_translate_retire_reinstate(self):
        a = {"zh": "  陪你   一起 ", "en": "Same"}
        b = {"zh": "在這裡", "en": "Same", "quote_id": "second"}
        first, second = p.quote_catalog([a, b], "en")
        self.assertNotEqual(first, second)
        self.assertEqual(second, "second")
        new = [{"zh": "後來新增"}, dict(b, zh="改字"), dict(a, zh="陪你 一起", ko="함께")]
        catalog = p.quote_catalog(new, "ko")
        self.assertEqual(len(catalog), 3)
        self.assertEqual(catalog[first], "함께")
        self.assertEqual(catalog[second], "改字")
        history = [first, second]
        self.assertEqual(p.collected(p.quote_catalog(new[:2], "en"), history), [second])
        self.assertEqual(p.collected(catalog, history), [second, first])
        self.assertEqual(history, [first, second])
        with patch("app.personalities.WARM_QUOTES", {"bomi": [a, b]}), patch(
                "app.personalities.random.choice", side_effect=lambda keys: keys[-1]):
            self.assertEqual(choose_warm_quote("bomi", "en"), ("Same", second))

    def test_quote_picks_skip_recent_lines_and_favour_uncollected(self):
        rows = [{"zh": str(i), "quote_id": f"q{i}"} for i in range(4)]
        first = patch("app.personalities.random.choice", side_effect=lambda keys: keys[0])
        with patch("app.personalities.WARM_QUOTES", {"bomi": rows}), first:
            with patch("app.personalities.random.random", return_value=0.0):
                self.assertEqual(choose_warm_quote("bomi", "en", seen=["q0", "q1"])[1], "q2")
                self.assertEqual(choose_warm_quote("bomi", "en", seen=["q0"], recent=["q1"])[1], "q2")
                everything = [r["quote_id"] for r in rows]
                self.assertEqual(choose_warm_quote("bomi", "en", seen=everything)[1], "q0")
                self.assertEqual(choose_warm_quote("bomi", "en", recent=everything)[1], "q0")
            with patch("app.personalities.random.random", return_value=0.99):
                self.assertEqual(choose_warm_quote("bomi", "en", seen=["q0"])[1], "q0")   # favourites return
                hobby = [f"hobby.bomi.{i:02d}" for i in range(1, 6)]
                self.assertEqual(choose_chat_quote("bomi", "en", recent=hobby)[2], "q0")

    def test_pet_never_repeats_a_line_right_away(self):
        from app.main import RECENT_QUOTES, PandaPet
        pet = PandaPet.__new__(PandaPet)
        pet.char_key, pet.lang = "hayoung", "zh_TW"
        pet.runtime = {}
        p.normalize(pet.runtime, today=TODAY)
        said = [pet._next_quote(choose_chat_quote)[2] for _ in range(200)]
        for i, key in enumerate(said):
            self.assertNotIn(key, said[max(0, i - RECENT_QUOTES):i])

    def test_invalid_rows_and_duplicate_ids(self):
        rows = [None, {}, {"zh": 12}, {"zh": "x", "quote_category": "OTHER"},
                {"zh": "y", "quote_id": "k"}, {"zh": "z", "quote_id": "k"}]
        self.assertEqual(p.quote_catalog(rows, "en"), {"k": "y"})
        runtime = {"progression": {"members": {
            "bomi": {"quotes": ["q", None, True, "q"], "actions": ["old", {}, ""],
                     "days": -1, "affinity": 23, "last_day": "broken"},
            "chorong": False, "eunji": {"actions": ["a"], "days": True}}}, "feed_count": 50}
        p.normalize(runtime)
        state = runtime["progression"]
        self.assertEqual(state["version"], p.VERSION)
        self.assertEqual(state["members"]["bomi"], dict(
            quotes=["q"], actions=["old"], affinity=23, days=0, last_day=0, fed_day=0))
        self.assertEqual(state["members"]["eunji"]["affinity"], 1)
        self.assertNotIn("chorong", state["members"])
        self.assertEqual(runtime["feed_count"], 50)
        p.normalize(runtime)
        self.assertEqual(state, runtime["progression"])

    def test_first_accepted_feed_is_daily_per_member_and_survives_reload(self):
        with TemporaryDirectory() as tmp:
            store = PersistenceService(Path(tmp))
            data = {"progression": {"version": 1, "members": {}}}
            p.normalize(data)
            state = p.advance(data["progression"], "bomi", TODAY, fed=False)
            self.assertEqual(state["members"]["bomi"]["affinity"], 1)
            fed = p.advance(state, "bomi", TODAY, fed=True)
            self.assertEqual(state["members"]["bomi"]["fed_day"], 0)
            self.assertEqual(fed["members"]["bomi"]["affinity"], 2)
            both = p.advance(fed, "eunji", TODAY, fed=True, action="wave", quote_id="hi")
            self.assertEqual(both["members"]["eunji"]["affinity"], 4)
            store.save_runtime({"progression": both})
            runtime = PersistenceService(Path(tmp)).load()[1]
            p.normalize(runtime, today=TODAY)
            saved = runtime["progression"]
            self.assertEqual(saved["version"], 1)
            self.assertEqual(saved["members"]["bomi"]["fed_day"], TODAY.toordinal())
            self.assertIs(p.advance(saved, "bomi", TODAY, fed=True), saved)
            self.assertIs(p.advance(saved, "bomi", TODAY - timedelta(days=1), fed=True), saved)
            tomorrow = p.advance(saved, "bomi", TODAY + timedelta(days=1), fed=True)
            self.assertEqual(tomorrow["members"]["bomi"]["affinity"], 4)

    def test_milestone_returns_largest_crossed_threshold(self):
        for n in (1, 10, 30, 50, 100, 150, 200, 1050):
            self.assertEqual(p.milestone(n - 1, n), n)
            self.assertIsNone(p.milestone(n, n))
            self.assertIsNone(p.milestone(n, n - 1))
        for low, high in ((1, 9), (10, 29), (30, 49), (50, 99), (100, 149)):
            self.assertIsNone(p.milestone(low, high))
        self.assertEqual(p.milestone(0, 47), 30)
        self.assertEqual(p.milestone(1, 219), 200)

    def test_newer_version_remains_opaque(self):
        future = {"version": p.VERSION + 1, "next": ["untouched"]}
        runtime = {"progression": future}
        p.normalize(runtime)
        self.assertIs(runtime["progression"], future)
        self.assertIs(p.advance(future, "eunji", TODAY, action="a"), future)
        self.assertFalse(p.returning(future, TODAY))

    def test_future_date_is_repaired_on_load_without_bonus_or_loss(self):
        runtime = {"progression": {"version": 1, "members": {
            "bomi": {"last_day": date(2036, 1, 1).toordinal(), "affinity": 47,
                     "days": 9, "quotes": ["kept"], "actions": ["wave"]}}}}
        p.normalize(runtime, today=TODAY)
        state = runtime["progression"]
        self.assertIs(p.advance(state, "bomi", TODAY, action="wave", quote_id="kept"), state)
        row = state["members"]["bomi"]
        self.assertEqual((row["last_day"], row["days"], row["affinity"]), (TODAY.toordinal(), 9, 47))
        next_day = p.advance(state, "bomi", TODAY + timedelta(days=1))["members"]["bomi"]
        self.assertEqual((next_day["days"], next_day["affinity"]), (10, 48))

    def test_daily_and_discovery_points_never_decay_or_double_count(self):
        runtime = {"cheer_passion": 80}
        p.normalize(runtime)
        before = runtime["progression"]
        state = p.advance(before, "eunji", TODAY, action="a", quote_id="q")
        self.assertFalse(before["members"])
        self.assertEqual(state["members"]["eunji"]["affinity"], 3)
        self.assertIs(p.advance(state, "eunji", TODAY, action="a", quote_id="q"), state)
        self.assertIs(p.advance(state, "eunji", TODAY - timedelta(days=1)), state)
        self.assertFalse(p.returning(state, TODAY + timedelta(days=13)))
        self.assertTrue(p.returning(state, TODAY + timedelta(days=14)))
        later = TODAY + timedelta(days=365)
        state = p.advance(state, "bomi", later, action="a")
        self.assertFalse(p.returning(state, later))
        state = p.advance(state, "eunji", later, action="next")
        self.assertEqual(state["members"]["bomi"]["affinity"], 2)
        row = state["members"]["eunji"]
        self.assertEqual((row["affinity"], row["days"]), (5, 2))
        self.assertEqual(p.collected(["next", "new"], row["actions"]), ["next"])
        self.assertEqual(p.collected(["a", "next"], row["actions"]), ["next", "a"])

    def test_registry_updates_static_sources_and_fallbacks(self):
        from app.collection_panel import action_candidates
        from app.action_frames import available_actions
        assets = {}
        registry = SimpleNamespace(data={"assets": assets})
        library = SimpleNamespace(registry=registry)
        registry.resolve = lambda m, a: SimpleNamespace(
            action="idle" if a == "invalid" else a, frames=("1", "2"), tags=(), canvas=(256, 256))

        def current():
            return available_actions(library, "bomi", action_candidates(library, "bomi"))

        good = dict(member="bomi", action="one", runtime_ok=True)
        assets.update(one=good, hidden=dict(good, action="hidden", runtime_ok=False),
                      other=dict(good, member="eunji", action="other"),
                      still=dict(good, action="still", tags=["static"]),
                      invalid=dict(good, action="invalid"))
        self.assertEqual(current(), ("one",))
        assets["two"] = dict(good, action="two")
        self.assertEqual(current(), ("one", "two"))
        assets["one"]["runtime_ok"] = False
        self.assertEqual(current(), ("two",))

    def test_hobby_quotes_have_stable_ids_trilingual_catalog_and_cross_version_compat(self):
        total = 0
        for member in ("chorong", "bomi", "eunji", "namjoo", "hayoung"):
            warm_ids = set(p.quote_catalog(WARM_QUOTES.get(member), "zh_TW"))
            full_zh = member_quote_catalog(member, "zh_TW")
            full_ko = member_quote_catalog(member, "ko")
            full_en = member_quote_catalog(member, "en")
            self.assertEqual(set(full_zh), set(full_ko))
            self.assertEqual(set(full_zh), set(full_en))
            total += len(full_zh)
            hobby_ids = [f"hobby.{member}.{i:02d}" for i in range(1, 6)]
            self.assertFalse(warm_ids.intersection(hobby_ids))
            self.assertEqual(len(full_zh), len(warm_ids) + 5)
            for idx, qid in enumerate(hobby_ids):
                self.assertEqual(full_zh[qid], MEMBER_INFO[member]["hobby_quotes"]["zh_TW"][idx])
                self.assertEqual(full_ko[qid], MEMBER_INFO[member]["hobby_quotes"]["ko"][idx])
                self.assertEqual(full_en[qid], MEMBER_INFO[member]["hobby_quotes"]["en"][idx])
            for lang in ("zh_TW", "ko", "en"):
                with patch("app.personalities.random.random", return_value=0.95), \
                        patch("app.personalities.random.choice", side_effect=lambda keys: keys[0]):
                    badge, text, qid = choose_chat_quote(member, lang)
                self.assertEqual(badge, get_member_badge(member, lang))
                self.assertEqual(qid, f"hobby.{member}.01")
                self.assertEqual(text, MEMBER_INFO[member]["hobby_quotes"][lang][0])
        self.assertEqual(total, 449)

        runtime = {}
        p.normalize(runtime, today=TODAY)
        state = p.advance(runtime["progression"], "eunji", TODAY, quote_id="hobby.eunji.01")
        runtime["progression"] = state
        p.normalize(runtime, today=TODAY)
        saved_quotes = runtime["progression"]["members"]["eunji"]["quotes"]
        self.assertEqual(saved_quotes, ["hobby.eunji.01"])
        # Old warm-only catalog hides unknown hobby IDs without deleting saved history or affinity.
        old_catalog = p.quote_catalog(WARM_QUOTES["eunji"], "en")
        self.assertEqual(p.collected(old_catalog, saved_quotes), [])
        self.assertEqual(saved_quotes, ["hobby.eunji.01"])
        self.assertEqual(runtime["progression"]["members"]["eunji"]["affinity"], 2)
        self.assertEqual(p.collected(member_quote_catalog("eunji", "en"), saved_quotes), ["hobby.eunji.01"])


class PersistenceBoundaryTest(unittest.TestCase):
    def setUp(self):
        from app.main import PandaPet
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        pet = self.pet = PandaPet.__new__(PandaPet)
        pet.store = PersistenceService(Path(tmp.name))
        settings, pet.runtime = pet.store.load()
        pet.store.save(settings, pet.runtime)
        p.normalize(pet.runtime)
        pet._pending_progress = None
        pet._persist_ok = True
        pet._persist_errors = []
        pet._schedule_once_after = Mock()
        pet.window = None
        pet.collection_panel = Mock()
        pet.char_key = "eunji"

    def test_milestone_is_combined_per_member_and_only_after_commit(self):
        from app.engine.contracts import Priority
        from app.i18n import t
        pet = self.pet
        pet.lang, pet.collection_panel = "en", None
        pet._toast, pet.open_collection_panel = Mock(), Mock()
        pet._collect("eunji", TODAY, fed=True)
        pet._flush_collection()
        pet._toast.assert_not_called()
        pet._collect("eunji", TODAY, quote_id="q")
        pet._collect("eunji", TODAY, action="wave")
        with patch.object(pet.store, "save_runtime", side_effect=OSError("full")), self.assertLogs(level="ERROR"):
            pet._flush_collection()
        pet._toast.assert_not_called()
        pet._flush_collection()
        first = pet._toast.call_args
        self.assertEqual(first.args[0], t("collection_milestone", "en", kind=t("collection_quotes", "en"), count=1))
        self.assertEqual(first.kwargs["priority"], Priority.SYSTEM)
        first.kwargs["on_click"]()
        pet.open_collection_panel.assert_called_once_with("quotes", "eunji")
        for i in range(8):
            pet._collect("eunji", TODAY, action=str(i))
        pet._collect("eunji", TODAY, quote_id="q2")
        pet._collect("bomi", TODAY, action="jump")
        pet._flush_collection()
        self.assertEqual(pet._toast.call_count, 3)
        second, third = pet._toast.call_args_list[1:]
        self.assertEqual(second.args[0], t("collection_milestone", "en", kind=t("collection_actions", "en"), count=10))
        self.assertEqual(third.kwargs["speaker"], "bomi")
        second.kwargs["on_click"]()
        pet.open_collection_panel.assert_called_with("actions", "eunji")
        third.kwargs["on_click"]()      # her own collection, though Eunji is the pet
        pet.open_collection_panel.assert_called_with("actions", "bomi")
        pet.collection_panel = Mock()
        pet._collect("chorong", TODAY, quote_id="q")
        pet._flush_collection()
        pet.collection_panel.refresh.assert_called_once()
        self.assertEqual(pet._toast.call_count, 3)

    def test_daily_feed_badge_matches_saved_points(self):
        from app.status_card import get_affinity_tier
        pet = self.pet
        pet.settings, pet.lang, pet.feed_count = {}, "zh_TW", 0
        pet._toast, pet._current_satiety = Mock(), Mock(return_value=20)
        pet.record_activity = pet._play_reaction = Mock()
        pet._refresh_food_panel = pet._refresh_status_card = Mock()
        pet.runtime["progression"]["members"]["eunji"] = dict(
            days=1, affinity=9, last_day=TODAY.toordinal(), fed_day=0, actions=[], quotes=[])
        with patch("app.main.datetime.date", wraps=date) as day:
            day.today.return_value = TODAY
            pet.feed("mint_choco")
            self.assertNotIn("+1", pet._toast.call_args.kwargs["badge_text"])
            self.assertEqual(pet._member_progress()["affinity"], 9)
            with patch.object(pet, "save_settings", return_value=False):
                pet.feed("beer")
            self.assertNotIn("+1", pet._toast.call_args.kwargs["badge_text"])
            pet.feed("beer")
            tier = get_affinity_tier(10, pet.lang)[1]
            self.assertEqual(pet._toast.call_args.kwargs["badge_text"], f"+1♥ ({tier})")
            pet.feed("beer")
            self.assertEqual(pet._toast.call_args.kwargs["badge_text"], f"({tier})")
            persisted = pet.store.load()[1]
            self.assertEqual(persisted["progression"]["members"]["eunji"]["affinity"], 10)
            self.assertGreater(persisted["cheer_passion"], 10)
            day.today.return_value = TODAY + timedelta(days=1)
            with patch.object(pet.store, "save_runtime", side_effect=OSError("full")), self.assertLogs(level="ERROR"):
                pet.feed("beer")
            self.assertNotIn("+1", pet._toast.call_args.kwargs["badge_text"])
            self.assertEqual(pet._member_progress()["affinity"], 10)
            pet.feed("beer")
            self.assertTrue(pet._toast.call_args.kwargs["badge_text"].startswith("+1♥ "))
            self.assertEqual(pet._member_progress()["affinity"], 12)

    def test_failure_then_retry_and_consumer_reload(self):
        pet = self.pet
        pet._collect("eunji", TODAY, action="wave")
        pet._collect("eunji", TODAY, quote_id="q")
        pet._schedule_once_after.assert_called_once()
        with patch.object(pet.store, "save_runtime", side_effect=OSError("full")), self.assertLogs(level="ERROR"):
            pet._flush_collection()
        self.assertFalse(pet.runtime["progression"]["members"])
        pet.collection_panel.refresh.assert_not_called()
        self.assertFalse(pet.store.load()[1]["progression"])
        pet._flush_collection()
        pet.collection_panel.refresh.assert_called_once()
        settings, runtime = PersistenceService(pet.store.base_dir).load()
        self.assertNotIn("progression", settings)
        p.normalize(runtime)
        state = runtime["progression"]
        self.assertEqual(state, pet.runtime["progression"])
        self.assertEqual(state["members"]["eunji"]["affinity"], 3)
        self.assertIs(p.advance(state, "eunji", TODAY, action="wave", quote_id="q"), state)

    def test_unknown_progression_survives_legacy_defaults_save(self):
        from app.storage import settings
        store = self.pet.store
        self.pet._collect("eunji", TODAY, action="wave", quote_id="q")
        self.pet._flush_collection()
        expected = self.pet.runtime["progression"]
        legacy = dict(settings.DEFAULT_RUNTIME)
        legacy.pop("progression")
        with patch.object(settings, "DEFAULT_RUNTIME", legacy), patch.object(settings, "RUNTIME_KEYS", frozenset(legacy)):
            prefs, data = store.load()
            data["feed_count"] += 1
            store.save(prefs, data)
        _, reloaded = store.load()
        p.normalize(reloaded, today=TODAY)
        self.assertEqual(reloaded["progression"], expected)
        self.assertEqual(reloaded["feed_count"], 1)

    def test_hidden_placeholder_and_stale_member_do_not_count(self):
        pet = self.pet
        pet._last_discovery_frame = pet.standby_overlay = None
        pet._resolved_action = "idle"
        pet._pet_is_visible = Mock(return_value=False)
        pet._collect_visible_frame()
        pet._pet_is_visible.return_value = True
        pet._render_member = Mock(return_value=SimpleNamespace(member="eunji", source="placeholder"))
        pet._collect_visible_frame()
        pet._render_member.return_value = SimpleNamespace(member="bomi", source="registry")
        pet._collect_visible_frame()
        self.assertIsNone(pet._pending_progress)
        pet._resolved_action = "wave"
        pet._collect_visible_frame()
        pet._collect_visible_frame()
        pet._flush_collection()
        self.assertEqual(pet.runtime["progression"]["members"]["eunji"]["actions"], ["wave"])

    def test_queued_quote_keeps_original_member_until_display_and_reload(self):
        from app.engine.speech_queue import SpeechQueue
        pet = self.pet
        pet.speech = SpeechQueue()
        pet.speech.hold(True)
        pet._batch_depth = 1
        pet._toast("line", quote_id="eunji-line", on_click=pet.open_collection_panel)
        args, kwargs = pet._batch_last_toast
        pet._batch_depth = 0
        self.assertFalse(pet._toast(*args, **kwargs))
        self.assertEqual(len(pet.speech.pending()), 1)
        self.assertIsNone(pet._pending_progress)
        pet.char_key = "bomi"
        pet.speech.hold(False)
        pet.active_bubble = None
        pet.lang, pet.settings = "en", {}
        pet.x = pet.y = 0
        pet.width = pet.height = 128
        pet.coord, pet.ensure_topmost = Mock(), Mock()
        pet._pet_is_visible = Mock(return_value=True)
        with patch("app.main.KawaiiSpeechBubble") as bubble, patch("app.main.resource_exists", return_value=False), \
                patch("app.main.PandaPet._apply_cursor_to_panel"):
            pet._pump_speech()
        bubble.assert_called_once()
        self.assertEqual(bubble.call_args.kwargs["on_click"], pet.open_collection_panel)
        pet._flush_collection()
        _, runtime = PersistenceService(pet.store.base_dir).load()
        p.normalize(runtime)
        members = runtime["progression"]["members"]
        self.assertEqual(set(members), {"eunji"})
        self.assertEqual(members["eunji"]["quotes"], ["eunji-line"])
        self.assertEqual(pet.speech.current.speaker, "eunji")

    def test_dropped_speech_never_collects(self):
        from app.engine.speech_queue import SpeechQueue
        from app.engine.contracts import Priority
        pet = self.pet
        pet.speech = SpeechQueue()
        pet.speech.hold(True)
        self.assertFalse(pet._toast("line", quote_id="q", priority=Priority.SPONTANEOUS))
        self.assertFalse(pet.speech.pending())
        self.assertIsNone(pet._pending_progress)

    def test_consumer_projects_only_current_rows_after_reload(self):
        from app.collection_panel import CollectionPanel
        from app.i18n import t
        pet = self.pet
        pet._collect("eunji", TODAY, quote_id="old", action="wave")
        pet._collect("eunji", TODAY, quote_id="visible", action="retired")
        pet._flush_collection()
        _, pet.runtime = pet.store.load()
        p.normalize(pet.runtime)
        pet.lang = "en"
        panel = CollectionPanel.__new__(CollectionPanel)
        panel.pet, panel.member, panel.tab = pet, "eunji", "quotes"
        panel.window, panel.summary, panel.hint, panel.play, panel.body = (Mock() for _ in range(5))
        panel.body.yview.return_value = (0, 1)
        panel._scan_id = None
        panel._apply_theme, panel._tab_bg = Mock(), ("", "")
        panel.actions = ["wave", "new_action"]
        panel.buttons = {"quotes": Mock(), "actions": Mock(), "songs": Mock()}
        rows = [{"zh": "新增", "quote_id": "new"}, {"zh": "已收集", "en": "Found", "quote_id": "visible"}]
        with patch("app.personalities.WARM_QUOTES", {"eunji": rows}), \
                patch("app.personalities.hobby_quote_rows", return_value=[]):
            panel.refresh()
            for tab in ("quotes", "actions"):
                self.assertIn("1/2", panel.buttons[tab].configure.call_args.kwargs["text"])
            body = "".join(call.args[1] for call in panel.body.insert.call_args_list)
            self.assertIn("Found", body)
            self.assertIn(t("collection_locked", "en"), body)
            self.assertNotIn("新增", body)
            panel.body.insert.reset_mock()
            pet.lang = "zh_TW"
            rows.append({"zh": "重新上架", "quote_id": "old"})
            panel.refresh()
            self.assertIn("2/3", panel.buttons["quotes"].configure.call_args.kwargs["text"])
            body = "".join(call.args[1] for call in panel.body.insert.call_args_list)
            self.assertIn("重新上架", body)
            self.assertIn("已收集", body)
            self.assertEqual(pet.runtime["progression"]["members"]["eunji"]["affinity"], 5)
