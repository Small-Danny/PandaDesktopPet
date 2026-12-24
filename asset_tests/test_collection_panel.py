"""Tk checks for the collection window without loading any sprite assets."""
import ctypes
from ctypes import wintypes
import sys
from time import monotonic
from types import SimpleNamespace
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from app.collection_panel import CollectionPanel, action_label
from app.engine.progression import VERSION
from app.i18n import get_action_label, t
from app.status_card import MEMBER_THEMES
from app.platform.win32 import WorkArea


class MemberMoveMenuTest(unittest.TestCase):
    def test_album_topics_and_fan_song_dates(self):
        from app.song_timeline import DATES, ITEMS, TOPICS, matching

        expected = {
            "Eunji": ["Dream", "The Space", "혜화 (Hyehwa)", "Be with Me", "Simple",
                      "그 중에 그대를 만나 (Meet him among them)", "log", "Couple",
                      "나오늘생일이다? (Today is my birthday)", "앵무새 (Parrot)", "Summer, I"],
            "Hayoung": ["OH!"], "CHOBOM": ["Copycat", "난 너로 채워진다 (You are the inspiration)"],
            "Namjoo": ["Bird", "BAD"], "Chorong": ["모르시나요 (Fallin')"], "Bomi": [],
        }
        for topic, albums in expected.items():
            ids = matching(topic=topic)
            self.assertEqual([ITEMS[i].title for i in ids if ITEMS[i].credit == topic], albums)
            for label in TOPICS[topic].values():
                self.assertEqual(matching(query=label), ids)
        self.assertEqual(len(matching(query="恩地個人專輯")), 6)
        for q in ("Fallin'", "Fallin", "모르시나요", "박초롱", "朴初瓏", "Park Cho-rong"):
            self.assertIn(DATES.index("2024-07-02"), matching(query=q))
        for q in ("初普", "초봄", "윤보미", "CHOBOM"):
            self.assertEqual(len(matching(query=q, topic="CHOBOM")), 2)
        for name in ("朴初瓏", "尹普美", "金南珠", "吳夏榮"):
            self.assertIn(DATES.index("2026-12-01"), matching(query=name))
        self.assertIn(DATES.index("2026-08-11"), matching(query="鄭恩地"))
        self.assertNotIn(DATES.index("2026-12-01"), matching(query="鄭恩地"))
        self.assertIn(DATES.index("2014-01-13"), matching(query="千日"))
        dates = [f"{year}-04-19" for year in range(2012, 2027)]
        for q in ("粉絲頌", "飯頌", "팬송", "fan song"):
            self.assertEqual([DATES[i] for i in matching(query=q, topic="419")], dates)
        for year in (2013, 2014, 2020, 2023):
            self.assertIsNone(ITEMS[matching(str(year), topic="419")[0]])
        self.assertEqual(matching("2014", "Good Morning Baby", "419"), [DATES.index("2014-04-19")])
        self.assertEqual(matching("2026", "聖誕"), [DATES.index("2026-12-01")])
        winter = ITEMS[DATES.index("2026-12-01")]
        for song in winter.tracks[:2]:
            self.assertIn("Chorong, Bomi, Namjoo, Hayoung", song)
            self.assertNotIn("Eunji", song)
        for song in winter.tracks[2:]:
            self.assertNotIn("Apink", song)
        self.assertEqual(len(ITEMS[matching("2026", "Summer I", "Eunji")[0]].tracks), 7)

    def test_member_topics_include_duets_soundtracks_and_units(self):
        from app.song_timeline import DATES, ITEMS, RELEASES, TOPICS, matching

        members = {"Chorong", "Bomi", "Eunji", "Namjoo", "Hayoung"}
        listed = {m: [ITEMS[i] for i in matching(topic=m)] for m in members}
        self.assertEqual({m: len(v) for m, v in listed.items()},
                         {"Eunji": 41, "Bomi": 17, "Chorong": 4, "Namjoo": 18, "Hayoung": 6})
        for r in RELEASES:
            self.assertLessEqual(set(r.members), members)
            self.assertFalse(r.members and r.is_apink_album)
            for m in r.members:
                self.assertIn(r, listed[m])
            # Apple Music merges namesakes, so it never identifies a member alone.
            if r.members:
                self.assertTrue([u for u in r.sources if not u.startswith("https://music.apple.com/")], r.title)
        # Sung by the daegeum player Jung Eun-ji, not Apink's Eunji.
        self.assertFalse(matching(query="달빛연인") or matching(query="Coz Project"))
        self.assertEqual([DATES[i] for i in matching(query="달다 지금", topic="Namjoo")], ["2015-10-28"])
        # Reported missing: both Seo In-guk duets belong on Eunji's list.
        for query, day in (("All For You", "2012-08-28"), ("Couple", "2025-03-16")):
            self.assertIn(DATES.index(day), matching(query=query, topic="Eunji"))
        for unit, pair in (("CHOBOM", ("Chorong", "Bomi")), ("BnN", ("Bomi", "Namjoo"))):
            for i in matching(topic=unit):
                for m in pair:
                    self.assertIn(ITEMS[i], listed[m])
        # The two songs called Couple stay with their own singers.
        self.assertEqual([DATES[i] for i in matching("2021", "커플", "Hayoung")], ["2021-07-20"])
        self.assertNotIn(DATES.index("2021-07-20"), matching(topic="Eunji"))
        self.assertTrue(members < set(TOPICS))

    def test_release_index_dates_editions_and_track_search(self):
        from datetime import date
        from app.song_timeline import DATES, ITEMS, RELEASES, SONGS, matching
        self.assertEqual(DATES, sorted(DATES))
        self.assertEqual([item for item in ITEMS if item], list(RELEASES))
        self.assertEqual(len({(r.date, r.title) for r in RELEASES}), len(RELEASES))
        keys = [(item.story_key or day) if item else day for day, item in zip(DATES, ITEMS, strict=True)]
        self.assertEqual(len(set(keys)), len(SONGS))
        self.assertEqual({d[:4] for d in DATES}, {str(y) for y in range(2011, 2027)})
        for year in range(2011, 2027):
            self.assertIn(f"{year}-04-19", DATES)
        self.assertEqual(len(matching("2026", "The Origin")), 8)
        self.assertEqual({int(url.rsplit("/", 1)[1]) for r in RELEASES for url in r.sources
                          if url.startswith("https://apink-japan.com/musics/")},
                         {*range(11965, 12009), 12031, 12962, 13372, 14283, 14863, 15047,
                          15291, 18543, 18727, 20264, 20642, 21089})
        for entry in RELEASES:
            date.fromisoformat(entry.date)
            self.assertTrue(entry.tracks and entry.sources)
            self.assertTrue(all(t and t == t.strip() for t in entry.tracks))
            for track in entry.tracks:
                self.assertIn(entry, [ITEMS[i] for i in matching(entry.date[:4], track)])
        for year, title, story, *urls in SONGS:
            self.assertEqual(set(story), {"zh_TW", "ko", "en"})
            self.assertTrue(all(story.values()) and urls)
        self.assertEqual(ITEMS[DATES.index("2012-05-09")].title, "Une Année")
        self.assertEqual(len(ITEMS[DATES.index("2017-12-27")].tracks), 12)
        self.assertEqual(ITEMS[DATES.index("2026-01-05")].tracks[-1], "손을 잡아줘")
        for key, expected in [("dumhdurum", "2020-04-13"), ("덤더럼", "2020-04-13"),
                              ("une annee", "2012-05-09"), ("dnd", "2023-04-05"),
                              ("Christmas Candlelight", "2026-12-01"), ("高雄", "2026-04-11")]:
            self.assertIn(expected, [DATES[i] for i in matching(query=key)])
        self.assertFalse(matching("2025", "Fizzy Soda"))

    def test_same_day_works_keep_separate_tracks_stories_and_sources(self):
        from app.song_timeline import DATES, ITEMS, SONGS, matching

        carol, uniform = matching("2013", "2013-12-03")
        self.assertEqual(matching("2013", "Christmas Song"), [carol])
        self.assertEqual(matching("2013", "미니"), [uniform])
        self.assertEqual(ITEMS[uniform].tracks, ("미니 (Mini)",))
        self.assertIn("B.A.P", SONGS[uniform][2]["en"])
        self.assertIn("4Minute", SONGS[carol][2]["en"])
        self.assertFalse(set(SONGS[carol][3:]) & set(SONGS[uniform][3:]))
        self.assertEqual([DATES[i] for i in matching(query="A Year Ago")], ["2013-01-03"])
        self.assertIn("2012-03-14", [DATES[i] for i in matching(query="Love Day")])
        self.assertIn("2021-03-05", [DATES[i] for i in matching(query="Love Day")])

    def test_menu_and_collection_share_localized_names_only_for_available_moves(self):
        from app.pink_context_menu import build_pet_context_menu_items

        moves = {
            "namjoo": ("special_violet_bubbles", "special_chef_flip"),
            "hayoung": ("special_keeper_save", "special_pixel_win", "special_scarf_cheer"),
        }
        pet = SimpleNamespace(trigger_special_action=Mock())

        def rows():
            menu = next(row for row in build_pet_context_menu_items(pet) if row.tag_id == "row_special")
            return [row for group in menu.submenu for row in (group.submenu or [])]

        for pet.lang in ("zh_TW", "ko", "en"):
            pet.available_special_actions = lambda member: ()
            absent = {row.label for row in rows()}
            pet.available_special_actions = lambda member: moves.get(member, ())
            present = rows()
            for member, actions in moves.items():
                for action in actions:
                    label = get_action_label(action, pet.lang, member)
                    # Same words in both; the list only drops the member prefix.
                    self.assertTrue(label.endswith(action_label(action, member, pet.lang)))
                    self.assertNotIn(label, absent)
                    matches = [row for row in present if row.label == label]
                    self.assertEqual(len(matches), 1)
                    matches[0].command()
                    pet.trigger_special_action.assert_called_once_with(action, member)
                    pet.trigger_special_action.reset_mock()

    def test_collection_quotes_include_hobby_totals_and_trilingual_unlock(self):
        from app.personalities import MEMBER_INFO

        expected_totals = {"chorong": 88, "bomi": 87, "eunji": 99, "namjoo": 89, "hayoung": 86}
        pet = SimpleNamespace(
            char_key="eunji",
            lang="zh_TW",
            sprites=None,
            runtime={"progression": {"version": VERSION, "members": {
                "eunji": {"affinity": 2, "days": 1, "quotes": ["hobby.eunji.01"], "actions": []},
            }}},
        )
        panel = CollectionPanel.__new__(CollectionPanel)
        panel.pet, panel.member, panel.tab = pet, "eunji", "quotes"
        panel.window, panel.summary, panel.hint, panel.play, panel.body = (Mock() for _ in range(5))
        panel.body.yview.return_value = (0, 1)
        panel._scan_id = None
        panel._cancel_scan = Mock()
        panel._apply_theme, panel._tab_bg = Mock(), ("", "")
        panel.actions = []
        panel.buttons = {"quotes": Mock(), "actions": Mock(), "songs": Mock()}

        for member, total in expected_totals.items():
            pet.char_key = member
            panel.member = member
            panel.refresh()
            done = 1 if member == "eunji" else 0
            self.assertIn(f"{done}/{total}", panel.buttons["quotes"].configure.call_args.kwargs["text"])

        pet.char_key = panel.member = "eunji"
        for lang in ("zh_TW", "ko", "en"):
            pet.lang = lang
            panel.body.insert.reset_mock()
            panel.refresh()
            body = "".join(call.args[1] for call in panel.body.insert.call_args_list)
            self.assertIn(MEMBER_INFO["eunji"]["hobby_quotes"][lang][0], body)
            self.assertIn(f"1/{expected_totals['eunji']}", panel.buttons["quotes"].configure.call_args.kwargs["text"])


class CollectionPanelTest(unittest.TestCase):
    def setUp(self):
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        self.pet = SimpleNamespace(
            root=root, char_key="eunji", lang="en", sprites=None, width=128,
            x=100, y=100, _pet_work_area=lambda: None,
            runtime={"progression": {"version": VERSION, "members": {}}},
            chat_with_pet=Mock(), trigger_special_action=Mock(),
        )

    def wait_for(self, ready):
        deadline = monotonic() + 3
        while not ready():
            self.assertLess(monotonic(), deadline, "Tk callback timed out")
            self.pet.root.after(10, self.pet.root.quit)
            self.pet.root.mainloop()

    def _panel_owner(self):
        from app.main import PandaPet
        pet = PandaPet.__new__(PandaPet)
        pet.__dict__.update(self.pet.__dict__)
        pet.window, pet.settings = pet.root, {"mouse_cursor": "paw_smooth"}
        pet.collection_panel = pet.status_card = None
        pet.feed_count = pet.companion_start_time = 0
        pet.satiety = 75
        pet.get_active_name = lambda: pet.char_key
        pet.record_activity = pet._lift_bubble = Mock()
        return pet

    def test_refresh_failure_retires_live_collection_before_reopening(self):
        from app.cursor_manager import _HWND_HOOKS
        pet = self._panel_owner()
        before = set(_HWND_HOOKS)
        pet.open_collection_panel("actions")
        old = pet.collection_panel
        self.addCleanup(old.close)
        self.wait_for(lambda: old.window.winfo_viewable())
        self.assertTrue(set(_HWND_HOOKS) - before)
        pet.char_key = "hayoung"
        with patch.object(old, "refresh", side_effect=tk.TclError("live refresh")), self.assertLogs(level="ERROR"):
            pet._refresh_collection_panel()
        self.assertIsNone(pet.collection_panel)
        self.assertFalse(old.window.winfo_exists())
        self.assertFalse(set(_HWND_HOOKS) - before)
        pet.open_collection_panel()
        second = pet.collection_panel
        self.addCleanup(second.close)
        with patch.object(second, "refresh", side_effect=tk.TclError("reopen")), self.assertLogs(level="ERROR"):
            pet.open_collection_panel()
        current = pet.collection_panel
        self.addCleanup(current.close)
        self.assertIsNot(current, second)
        self.assertFalse(second.window.winfo_exists())
        self.assertEqual(current.member, "hayoung")
        self.assertEqual(pet.root.winfo_children(), [current.window])
        old._on_destroy()
        self.assertIs(pet.collection_panel, current)
        current.close()
        self.assertFalse(set(_HWND_HOOKS) - before)

    def test_failed_close_keeps_owner_until_window_is_gone(self):
        pet = self._panel_owner()
        pet.open_collection_panel()
        panel = pet.collection_panel
        self.addCleanup(panel.close)
        with patch.object(panel, "refresh", side_effect=tk.TclError("busy")), \
                patch.object(panel, "close", side_effect=tk.TclError("still alive")), self.assertLogs(level="ERROR"):
            pet.open_collection_panel("actions")
        self.assertIs(pet.collection_panel, panel)
        self.assertEqual(pet.root.winfo_children(), [panel.window])
        panel.window.destroy()
        pet.open_collection_panel()
        self.addCleanup(pet.collection_panel.close)
        self.assertIsNot(pet.collection_panel, panel)

    def test_status_refresh_failure_cancels_avatar_and_stale_close_is_harmless(self):
        from app.cursor_manager import _HWND_HOOKS
        pet = self._panel_owner()
        before = set(_HWND_HOOKS)
        pet.show_status_card()
        old = pet.status_card
        self.addCleanup(old.close)
        self.wait_for(lambda: old.window.winfo_viewable())
        old_timer = old._avatar_timer
        self.assertIsNotNone(old_timer)
        old_close = old.on_close
        pet.char_key = "hayoung"
        with patch.object(old, "refresh", side_effect=tk.TclError("live refresh")), self.assertLogs(level="ERROR"):
            pet.show_status_card()
        new = pet.status_card
        self.addCleanup(new.close)
        self.assertFalse(old.window.winfo_exists())
        self.assertNotIn(old_timer, pet.root.tk.call("after", "info"))
        self.assertEqual(new.char_key, "hayoung")
        self.assertEqual(pet.root.winfo_children(), [new.window])
        old_close()
        old.close()
        self.assertIs(pet.status_card, new)
        new.close()
        self.assertIsNone(pet.status_card)
        self.assertFalse(set(_HWND_HOOKS) - before)

    def test_status_card_navigation_reuses_or_reopens_live_panel(self):
        from app.main import PandaPet
        from app.personalities import member_quote_catalog
        pet = PandaPet.__new__(PandaPet)
        pet.__dict__.update(self.pet.__dict__)
        pet.window, pet.settings = pet.root, {}
        pet.collection_panel = pet.status_card = None
        pet.feed_count = pet.companion_start_time = 0
        pet.satiety = 75
        pet.get_active_name = Mock(return_value="Eunji")
        pet.record_activity = pet._lift_bubble = Mock()
        pet.runtime["progression"]["members"]["eunji"] = dict(
            quotes=["hobby.eunji.01", "retired"], actions=["wave"], affinity=42, days=1)
        with patch.object(PandaPet, "_apply_cursor_to_panel"), \
                patch("app.collection_panel.action_candidates", return_value=[]) as scan:
            pet.show_status_card()
            self.wait_for(lambda: pet.status_card.canvas.winfo_viewable())
            scan.assert_not_called()
            card = pet.status_card
            self.assertEqual(card.collected, dict(quotes=1, quotes_total=len(member_quote_catalog("eunji", "en")),
                                                  actions=1))
            self.assertEqual(card.affinity_points, 42)
            pet._member_progress()["affinity"] = 43
            pet._refresh_status_card()
            self.assertEqual(card.affinity_points, 43)
            x, y = map(round, card.canvas.coords("collection_songs_label"))
            card.canvas.event_generate("<ButtonPress-1>", x=x, y=y)
            self.assertIsNone(pet.status_card)
            panel = pet.collection_panel
            self.addCleanup(panel.close)
            self.assertEqual(panel.tab, "songs")
            self.assertEqual(panel.clear_songs["activebackground"], MEMBER_THEMES["eunji"]["border"])
            self.assertEqual(panel.buttons["quotes"]["activebackground"], MEMBER_THEMES["eunji"]["border"])
            self.assertNotEqual(panel.play["activebackground"], panel.play["bg"])
            body = panel.body
            self.wait_for(lambda: body.winfo_viewable() and body.winfo_height() > 1)
            start = body.tag_ranges("jump")[0]
            body.see(start)
            self.wait_for(lambda: body.bbox(start) is not None)
            x, y, _, _ = body.bbox(start)
            cursor = body["cursor"]
            body.event_generate("<Motion>", x=x + 1, y=y + 1)
            self.assertIn("jump_hover", body.tag_names(start))
            self.assertEqual(cursor, body["cursor"])
            body.event_generate("<Leave>")
            self.assertFalse(body.tag_ranges("jump_hover"))
            pet.open_collection_panel("actions")
            self.assertIs(pet.collection_panel, panel)
            self.assertEqual(panel.tab, "actions")
            pet.open_collection_panel()
            self.assertEqual(panel.tab, "actions")
            panel.close()
            pet.collection_panel = panel
            pet.open_collection_panel("quotes")
            self.assertIsNot(pet.collection_panel, panel)
            self.assertEqual(pet.collection_panel.tab, "quotes")
            pet.collection_panel.close()

    def test_outer_window_fits_bottom_edge_on_both_sides_of_origin(self):
        get_rect = ctypes.WinDLL("user32").GetWindowRect
        get_rect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        get_rect.restype = wintypes.BOOL
        for area in (WorkArea(0, 0, 1280, 720), WorkArea(-1920, -200, 0, 880)):
            with self.subTest(area=area):
                self.pet._pet_work_area = lambda: area
                self.pet.x, self.pet.y = area.right - 128, area.bottom - 128
                panel = CollectionPanel(self.pet)
                try:
                    self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.winfo_height() > 1)
                    rect = wintypes.RECT()
                    self.assertTrue(get_rect(int(panel.window.wm_frame(), 0), ctypes.byref(rect)))
                    self.assertGreaterEqual(rect.left, area.left)
                    self.assertGreaterEqual(rect.top, area.top)
                    self.assertLessEqual(rect.right, area.right)
                    self.assertLessEqual(rect.bottom, area.bottom)
                finally:
                    panel.close()

    def test_song_stories_wrap_and_follow_language_without_unlocks(self):
        from app.song_timeline import DATES, ITEMS, SONGS, credit_labels, track_title
        pet = self.pet
        panel = pet.collection_panel = CollectionPanel(pet)
        self.addCleanup(panel.close)
        self.wait_for(lambda: panel._scan_id is None and panel.body.winfo_viewable())
        self.assertEqual([s[0] for s in SONGS], sorted(s[0] for s in SONGS))
        panel.buttons["songs"].invoke()
        for index, (year, title, story, *sources) in enumerate(SONGS):
            self.assertTrue(sources and all(s.startswith("https://") for s in sources))
            for lang in ("zh_TW", "ko", "en"):
                pet.lang = lang
                panel.refresh()
                self.assertEqual(panel.song_index, index)
                row = next(n for n, i in panel._song_lines.items() if i == index)
                self.assertEqual(panel.body.get(f"{row}.0", f"{row}.end"), f"▾ {DATES[index]}   {title}")
                body = panel.body.get("1.0", "end")
                self.assertIn(story[lang], body)
                if ITEMS[index]:
                    item = ITEMS[index]
                    for n, track in enumerate(item.tracks, 1):
                        self.assertIn(f"{n:02d}   {track_title(track, lang)}\n", body)
                    for label in credit_labels(item.member_credits, lang):
                        self.assertGreaterEqual(body.replace("\u00a0", " ").count(label), 2)
                else:
                    self.assertFalse(panel.body.tag_ranges("credit"))
                self.assertEqual(panel.play["text"], t("collection_song_next", lang))
            panel.play.invoke()
        self.assertEqual(panel.song_index, 0)
        self.assertEqual(pet.runtime["progression"]["members"], {})
        pet.chat_with_pet.assert_not_called()
        pet.trigger_special_action.assert_not_called()
        panel.buttons["quotes"].invoke()
        self.assertNotIn(SONGS[0][1], panel.body.get("1.0", "end"))
        panel.play.invoke()
        pet.chat_with_pet.assert_called_once_with()

    def test_album_and_anniversary_selection_survive_language_change(self):
        from app.song_timeline import DATES, TOPICS

        panel = CollectionPanel(self.pet)
        self.addCleanup(panel.close)
        panel.select("songs")
        self.wait_for(lambda: panel.search.winfo_viewable() and panel.search.winfo_width() > 1)
        for topic, n in [("419", 15), ("Eunji", 41), ("Hayoung", 6), ("CHOBOM", 2), ("Chorong", 4),
                         ("BnN", 5), ("apink_albums", 46), ("Bomi", 17), ("Namjoo", 18)]:
            panel.topic.current(tuple(TOPICS).index(topic))
            panel.topic.event_generate("<<ComboboxSelected>>")
            self.assertEqual(len(panel.song_matches), n)
            for lang in ("zh_TW", "ko", "en"):
                self.pet.lang = lang
                panel.refresh()
                self.assertEqual(panel.topic.get(), TOPICS[topic][lang])
                self.assertEqual(len(panel.song_matches), n)
        panel.year.set("2024")
        panel.query.set("bad")
        self.assertEqual([DATES[i] for i in panel.song_matches], ["2024-03-18"])
        panel.clear_songs.invoke()
        self.assertEqual(len(panel.song_matches), len(DATES))

    def test_clear_button_and_search_fit_at_both_ui_scales(self):
        for scale in (1.0, 2.0):
            with patch("app.collection_panel.ui_scale", return_value=scale):
                panel = CollectionPanel(self.pet)
            try:
                panel.select("songs")
                self.wait_for(lambda: panel.clear_songs.winfo_viewable() and panel.search.winfo_width() > 1)
                panel.window.update_idletasks()
                clear, search = panel.clear_songs, panel.search
                self.assertEqual(int(panel.filters.pack_info()["pady"]), round(3 * scale))
                self.assertGreaterEqual(clear.winfo_width(), clear.winfo_reqwidth())
                self.assertLessEqual(clear.winfo_x() + clear.winfo_width(), panel.filters.winfo_width())
                self.assertLessEqual(search.winfo_x() + search.winfo_width(), clear.winfo_x())
                self.assertGreaterEqual(search.winfo_width(), int(55 * scale))
                print(f"UI scale {scale} filters/search/clear px",
                      panel.filters.winfo_width(), search.winfo_width(), clear.winfo_width())
                panel.query.set("Fallin")
                self.assertIn("모르시나요", panel.body.get("1.0", "end"))
                clear.invoke()
                self.assertEqual(panel.query.get(), "")
            finally:
                panel.close()

    def test_external_refresh_keeps_song_scroll_and_next_shows_the_open_story(self):
        panel = CollectionPanel(self.pet)
        self.addCleanup(panel.close)
        panel.select("songs")
        self.wait_for(lambda: panel._scan_id is None and panel.body.winfo_height() > 1)

        def scroll():
            panel.window.update_idletasks()
            panel.body.yview_moveto(.55)
            panel.window.update_idletasks()
            self.assertGreater(panel.body.yview()[0], .4)
            return panel.body.yview()[0]

        previous = scroll()
        self.pet.runtime["progression"]["members"]["eunji"] = {"affinity": 12}
        panel.refresh()
        panel.window.update_idletasks()
        self.assertAlmostEqual(panel.body.yview()[0], previous, delta=.001)
        self.assertIn("12", panel.summary["text"])
        panel.play.invoke()
        self.assertEqual((panel.song_index, panel.song_open), (1, True))
        self._assert_at_top(panel, 1)            # the next story is at the top of the view
        scroll()
        panel.query.set("a")
        self.assertEqual(panel.body.yview()[0], 0)
        panel.clear_songs.invoke()
        scroll()
        panel.play.invoke()
        opened = panel.song_index
        panel.select("quotes")
        panel.select("songs")
        self.assertEqual(panel.song_index, opened)
        self._assert_at_top(panel, opened)

    def _assert_at_top(self, panel, index):
        self.assertAlmostEqual(self._song_y(panel, index), int(str(panel.body["pady"])), delta=1)   # whole row visible

    def _song_y(self, panel, index):
        row = next(n for n, i in panel._song_lines.items() if i == index)
        panel.window.update_idletasks()
        info = panel.body.dlineinfo(f"{row}.0")
        self.assertIsNotNone(info, "row is not on screen")
        return info[1]

    def test_colours_follow_the_member_on_show_and_stay_readable(self):
        def luminance(color):
            parts = [c / 65535 for c in self.pet.root.winfo_rgb(color)]
            r, g, b = (c / 12.92 if c <= .03928 else ((c + .055) / 1.055) ** 2.4 for c in parts)
            return .2126 * r + .7152 * g + .0722 * b

        def contrast(a, b):
            hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
            return (hi + .05) / (lo + .05)

        panel = CollectionPanel(self.pet, tab="songs")
        self.addCleanup(panel.close)
        seen = set()
        for member, theme in MEMBER_THEMES.items():
            with self.subTest(member):
                self.pet.char_key = member                       # as when the pet changes
                panel.refresh()
                self.assertEqual(panel.window["bg"], theme["soft_bg"])
                self.assertEqual(panel.play["bg"], theme["primary"])
                self.assertEqual(panel.buttons["songs"]["bg"], theme["border"])
                self.assertEqual(panel.body.tag_cget("song", "foreground"), theme["accent"])
                seen.add(panel.window["bg"])
                body = panel.body
                pairs = [(w["fg"], w["bg"]) for w in (panel.summary, panel.hint, panel.status, panel.play,
                                                      panel.youtube, panel.copy_song, *panel.buttons.values())]
                pairs += [(w["activeforeground"], w["activebackground"]) for w in (panel.play, panel.youtube,
                                                                                    *panel.buttons.values())]
                pairs += [(body.tag_cget(tag, "foreground"), body.tag_cget(tag, "background"))
                          for tag in ("section", "credit", "selected_track")]
                pairs += [(body.tag_cget(tag, "foreground"), body.tag_cget("detail", "background"))
                          for tag in ("locked", "number")]
                for fg, bg in pairs:
                    self.assertGreaterEqual(contrast(fg, bg), 4.5, (fg, bg))
        self.assertEqual(len(seen), 5)
        self.pet.char_key = "hayoung"
        panel.view("bomi")                                       # another member's collection
        panel.refresh()
        self.assertEqual(panel.window["bg"], MEMBER_THEMES["bomi"]["soft_bg"])

    def test_action_names_line_up_for_every_member_and_language(self):
        """All real actions: one icon column, names at one x, no member prefix, no two alike."""
        from app.action_frames import available_actions
        from app.collection_panel import action_candidates
        from app.i18n import get_member_short_name
        from app.main import RES_ROOT
        from app.sprites import SpriteLibrary
        library = SpriteLibrary(RES_ROOT)
        with patch("app.collection_panel.ui_scale", return_value=1.0):
            panel = CollectionPanel(self.pet, tab="actions")
        self.addCleanup(panel.close)
        self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.winfo_height() > 1)
        panel._scan, own_icons = Mock(), 0
        for member in MEMBER_THEMES:
            actions = [a for a in action_candidates(library, member) if available_actions(library, member, (a,))]
            self.assertGreater(len(actions), 100)
            self.pet.char_key = member
            self.pet.runtime["progression"]["members"][member] = {"affinity": 1, "days": 1, "quotes": [],
                                                                  "actions": actions}
            for lang in ("zh_TW", "ko", "en"):
                with self.subTest(member=member, lang=lang):
                    self.pet.lang = lang
                    panel.refresh()
                    panel._cancel_scan()
                    panel.actions = actions
                    panel.refresh()
                    body, names, starts = panel.body, [], set()
                    self.assertEqual(len(panel._action_lines), len(actions))
                    for line in panel._action_lines:
                        icon, name = body.get(f"{line}.0", f"{line}.end").split("\t")
                        self.assertFalse(any(c.isalnum() for c in icon))
                        self.assertTrue(name[0].isalnum(), name)
                        self.assertFalse(name.startswith(get_member_short_name(member, lang) + ":"), name)
                        self.assertNotIn("：", name)
                        names.append(name)
                        own_icons += icon != "▶"
                        body.see(f"{line}.0")
                        at = body.search("\t", f"{line}.0", f"{line}.end")
                        starts.add(body.bbox(f"{at}+1c")[0])
                    self.assertEqual(len(starts), 1, starts)
                    self.assertEqual(sorted(n for n in set(names) if names.count(n) > 1), [])
        self.assertEqual(own_icons, 11 * 3)

    def test_story_unfolds_in_place_and_folds_again(self):
        from app.song_timeline import SONGS
        for scale in (1.0, 2.0):
            with self.subTest(scale=scale), patch("app.collection_panel.ui_scale", return_value=scale):
                panel = CollectionPanel(self.pet, tab="songs")
                try:
                    body = panel.body
                    self.wait_for(lambda: panel._scan_id is None and body.winfo_viewable() and body.winfo_height() > 1)

                    def click(index):
                        row = next(n for n, i in panel._song_lines.items() if i == index)
                        x, y, w, h = body.bbox(f"{row}.6")
                        # Far enough apart in time that Tk does not see a double click.
                        self.clock = getattr(self, "clock", 0) + 2000
                        body.event_generate("<Motion>", x=x + 1, y=y + h // 2, time=self.clock)
                        body.event_generate("<Button-1>", x=x + 1, y=y + h // 2, time=self.clock)
                        body.event_generate("<ButtonRelease-1>", x=x + 1, y=y + h // 2, time=self.clock)

                    def visible_rows():
                        panel.window.update_idletasks()
                        return [i for n, i in panel._song_lines.items() if body.dlineinfo(f"{n}.0")]

                    # Middle of the list: the open story above folds, the clicked row does not move.
                    row = next(n for n, i in panel._song_lines.items() if i == 80)
                    body.yview(f"{row}.0")
                    body.yview_scroll(-round(40 * scale), "pixels")
                    before = self._song_y(panel, 80)
                    click(80)
                    self.assertEqual((panel.song_index, panel.song_open), (80, True))
                    self.assertLessEqual(self._song_y(panel, 80), before)
                    self.assertIn(SONGS[80][2][self.pet.lang], body.get("1.0", "end"))
                    self.assertNotIn(SONGS[0][2][self.pet.lang], body.get("1.0", "end"))
                    at = self._song_y(panel, 80)
                    click(80)
                    self.assertFalse(panel.song_open)
                    self.assertAlmostEqual(self._song_y(panel, 80), at, delta=1)
                    self.assertNotIn(SONGS[80][2][self.pet.lang], body.get("1.0", "end"))
                    self.assertFalse(panel.youtube.winfo_manager())   # no story open, no link
                    self.assertFalse(body.tag_ranges("detail"))

                    # Bottom row of the view: the story is brought into view, its row stays visible.
                    low = visible_rows()[-2]
                    click(low)
                    self.assertGreaterEqual(self._song_y(panel, low), int(str(body["pady"])))
                    row = next(n for n, i in panel._song_lines.items() if i == low)
                    self.assertIsNotNone(body.dlineinfo(f"{row + 1}.0"))
                    # The last entry of the whole list can be opened and folded too.
                    body.yview_moveto(1)
                    last = panel.song_matches[-1]
                    self._song_y(panel, last)
                    click(last)
                    self.assertTrue(panel.song_open)
                    self._song_y(panel, last)
                    click(last)
                    self.assertFalse(panel.song_open)
                    panel.play.invoke()                              # next opens again, from the start
                    self.assertEqual((panel.song_index, panel.song_open), (0, True))
                finally:
                    panel.close()

    def test_filter_jump_and_clear(self):
        from app.song_timeline import DATES
        panel = CollectionPanel(self.pet)
        self.addCleanup(panel.close)
        panel.select("songs")
        panel.year.set("2026")
        panel.query.set("Fizzy Soda")
        self.assertEqual([DATES[i] for i in panel.song_matches], ["2026-01-05"])
        self.assertIn("Birthday Cake", panel.body.get("1.0", "end"))
        panel.play.invoke()
        self.assertEqual(DATES[panel.song_index], "2026-01-05")
        panel.query.set("no such album")
        self.assertEqual(panel.play["state"], "disabled")
        panel._clear_songs()
        self.assertEqual(len(panel.song_matches), len(DATES))
        panel.year.set("2026")
        panel.year.event_generate("<<ComboboxSelected>>")
        self.wait_for(lambda: panel.search.winfo_viewable() and panel.body.winfo_height() > 1)
        line, target = list(panel._song_lines.items())[-1]
        panel.body.see(f"{line}.0")
        self.wait_for(lambda: panel.body.bbox(f"{line}.0"))
        before = self._song_y(panel, target)
        x, y, _, _ = panel.body.bbox(f"{line}.0")
        panel.body.event_generate("<Motion>", x=x+1, y=y+1)
        panel.body.event_generate("<Button-1>", x=x+1, y=y+1)
        self.assertEqual(panel.song_index, target)
        self.assertLessEqual(self._song_y(panel, target), before)
        panel.select("actions")
        self.assertFalse(panel.filters.winfo_manager())
        self.assertFalse(self.pet.runtime["progression"]["members"])

    def test_rescan_on_switch_and_cancel_on_close(self):
        pet = self.pet
        with patch("app.collection_panel.action_candidates", side_effect=lambda _, m: [m + "_show"]), \
                patch("app.collection_panel.available_actions", side_effect=lambda _, m, names: names):
            panel = pet.collection_panel = CollectionPanel(pet)
            panel.play.invoke()
            pet.chat_with_pet.assert_called_once_with()
            panel.buttons["actions"].invoke()
            self.assertEqual(panel.play["state"], "disabled")
            first = panel._scan_id
            pet.char_key, pet.lang = "bomi", "ko"
            panel.refresh()
            self.assertNotIn(first, pet.root.tk.call("after", "info"))
            self.wait_for(lambda: panel._scan_id is None)
            self.assertEqual(panel.window.title(), t("collection", "ko"))
            self.assertEqual(panel.actions, ["bomi_show"])
            panel.play.invoke()
            pet.trigger_special_action.assert_called_once_with("bomi_show", kind="collection.play")
            pet.char_key = "eunji"
            panel.refresh()
            last = panel._scan_id
            self.assertIsNotNone(last)
            panel.close()
            self.assertIsNone(pet.collection_panel)
            self.assertNotIn(last, pet.root.tk.call("after", "info"))

    def test_summary_uses_safe_bmp_heart_across_languages(self):
        for lang in ("zh_TW", "ko", "en"):
            text = t("collection_summary", lang, name="初瓏", points=42, days=1)
            self.assertIn("♥", text)
            self.assertNotIn("♡", text)
            self.assertTrue(all(ord(ch) <= 0xFFFF for ch in text))

    def test_hints_fit_one_line_in_all_locales_and_both_scales(self):
        from tkinter.font import Font
        for scale in (1.0, 2.0):
            with patch("app.collection_panel.ui_scale", return_value=scale):
                panel = CollectionPanel(self.pet)
            try:
                self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.winfo_width() > 1)
                font = Font(root=panel.window, font=panel.hint["font"])
                for lang in ("zh_TW", "ko", "en"):
                    self.pet.lang = lang
                    for tab in ("quotes", "actions", "songs"):
                        panel.select(tab)
                        panel.window.update_idletasks()
                        hint = panel.hint["text"]
                        self.assertNotIn("\n", hint)
                        self.assertLessEqual(font.measure(hint), int(panel.hint.cget("wraplength")), (scale, hint))
                        self.assertGreaterEqual(panel.hint.winfo_width(), panel.hint.winfo_reqwidth())
                        self.assertGreaterEqual(panel.play.winfo_width(), panel.play.winfo_reqwidth())
            finally:
                panel.close()

    def _click_text(self, body, index):
        body.see(index)
        self.wait_for(lambda: body.bbox(index) is not None)
        x, y, _, _ = body.bbox(index)
        for event in ("<Motion>", "<Button-1>", "<ButtonRelease-1>"):
            body.event_generate(event, x=x + 1, y=y + 1)

    def test_action_rows_random_discovery_and_saved_unlock_are_distinct(self):
        pet = self.pet
        pet.lang = "zh_TW"
        pet._resolved_action = None
        pet._pet_is_visible = Mock(return_value=True)
        pet.set_state, pet.trigger_cheer = Mock(), Mock(return_value=True)
        row = {"actions": ["idle", "cheer", "wave", "dance"]}
        pet.runtime["progression"]["members"][pet.char_key] = row
        with patch("app.collection_panel.action_candidates", return_value=[*row["actions"], "spin"]), \
                patch("app.collection_panel.available_actions", side_effect=lambda _, m, names: names):
            panel = CollectionPanel(pet, tab="actions")
            self.addCleanup(panel.close)
            self.wait_for(lambda: panel._scan_id is None and panel.body.winfo_viewable())
        body = panel.body
        cursor = body["cursor"]
        self.assertIn("已解鎖動作", body.get("1.0", "end"))
        self.assertEqual(body.get("1.0", "end").count("▶"), 4)
        self.assertNotIn("Spin", body.get("1.0", "end"))
        self._click_text(body, body.search("尚未解鎖", "1.0"))
        pet.trigger_special_action.assert_not_called()
        self._click_text(body, "2.0")  # play icon, newest first
        pet.trigger_special_action.assert_called_once_with("dance", kind="collection.play")
        self.assertIn("已選動作：Dance", panel.status["text"])
        pet._resolved_action = "dance"
        self.wait_for(lambda: "正在表演：Dance" in panel.status["text"])
        pet._resolved_action = "idle"
        self.wait_for(lambda: "剛剛表演：Dance" in panel.status["text"])
        pet.trigger_special_action.return_value = False
        self._click_text(body, body.search("Wave", "1.0"))
        self.assertIn("暫時無法表演：Wave", panel.status["text"])
        self._click_text(body, "4.0")
        pet.trigger_cheer.assert_called_once_with(kind="collection.play")
        self._click_text(body, "5.0")
        pet.set_state.assert_called_once_with("idle")
        self.assertEqual(cursor, body["cursor"])
        pet.trigger_special_action.return_value = True
        self.assertEqual(panel.play["text"], t("collection_explore", pet.lang))
        panel.play.invoke()
        pet.trigger_special_action.assert_called_with("spin", kind="collection.play")
        self.assertIn("Spin", panel.status["text"])
        self.assertNotIn("spin", row["actions"])
        row["actions"].append("spin")
        panel.refresh()
        self.assertEqual(panel.status["text"], "新解鎖：Spin")
        self.assertIsNone(panel._status_id)
        self.assertEqual(panel.play["text"], t("collection_play", pet.lang))
        self.assertEqual(set(panel.playable), {"wave", "dance", "spin"})
        pet.lang = "ko"
        panel.refresh()
        self.assertEqual(panel.status["text"], t("collection_discovered", "ko", name="Spin"))
        with patch("app.collection_panel.random.choice", return_value="wave"):
            panel.play.invoke()
        self.assertIn("Wave", panel.status["text"])
        timer = panel._status_id
        panel.select("quotes")
        self.assertFalse(panel.status.winfo_manager())
        self.assertNotIn(timer, pet.root.tk.call("after", "info"))
        panel.select("actions")
        self.assertNotIn("Wave", panel.status["text"])
        panel.play.invoke()
        timer = panel._status_id
        panel.close()
        panel.close()
        self.assertNotIn(timer, pet.root.tk.call("after", "info"))

    def test_status_follows_long_and_slow_actions(self):
        pet = self.pet
        pet.lang = "zh_TW"
        pet._resolved_action = "idle"
        pet._pet_is_visible = Mock(return_value=True)
        pet.set_state = Mock()
        pet.runtime["progression"]["members"][pet.char_key] = {"actions": ["sleep"]}
        now = [0.0]
        with patch("app.collection_panel.action_candidates", return_value=["sleep"]), \
                patch("app.collection_panel.available_actions", side_effect=lambda _, m, names: names), \
                patch("app.collection_panel.perf_counter", side_effect=lambda: now[0]):
            panel = CollectionPanel(pet, tab="actions")
            self.addCleanup(panel.close)
            panel._cancel_scan()
            panel._scan()

            def check(seconds):
                now[0] = seconds
                panel._cancel_status_check()
                panel._check_playback()
                return panel.status["text"]

            panel._play_action("sleep")
            self.assertIn("已選動作", check(8))      # still loading after five seconds
            pet._resolved_action = "sleep"
            self.assertIn("正在表演", check(9))
            self.assertIn("正在表演", check(60))     # still asleep, so not "just played"
            self.assertIsNotNone(panel._status_id)
            pet._resolved_action = "idle"
            self.assertIn("剛剛表演", check(61))
            self.assertIsNone(panel._status_id)
            panel._play_action("sleep")
            self.assertIn("已選動作", check(77))     # never appeared: stop polling
            self.assertIsNone(panel._status_id)

    def test_timeline_date_title_and_member_labels(self):
        self.pet.lang = "zh_TW"
        panel = CollectionPanel(self.pet, tab="songs")
        self.addCleanup(panel.close)
        self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.winfo_width() > 1)
        panel.query.set("奇蹟般的故事")
        body = panel.body
        self.assertIn("기적 같은 이야기 (Miracle)（奇蹟般的故事）", body.get("1.0", "end"))
        self.assertEqual(len(body.tag_ranges("credit")), 8)  # two badges each for album and vocal track
        date = "1.2"          # after the fold marker
        self.assertIn("date", body.tag_names(date))
        self.assertEqual(str(body.tag_cget("date", "underline")), "0")
        self.assertIn("song", body.tag_names(f"{date}+15c"))
        panel.clear_songs.invoke()
        line, target = list(panel._song_lines.items())[1]
        self.assertIn("title", body.tag_names(f"{line}.15"))
        self._click_text(body, f"{line}.15")
        self.assertEqual(panel.song_index, target)

    def test_official_links_only_open_on_click_and_copy_the_selected_original_track(self):
        from app.official_mv_links import OFFICIAL_CHANNEL_URL
        self.pet.lang = "zh_TW"
        with patch("app.official_mv_links.webbrowser.open_new_tab", return_value=True) as browser:
            panel = CollectionPanel(self.pet, tab="songs")
            self.addCleanup(panel.close)
            self.wait_for(lambda: panel.body.winfo_viewable() and panel._scan_id is None)
            panel.query.set("2014-03-31")
            browser.assert_not_called()
            self.assertIn("Mr. Chu", panel.body.get("2.0", "2.end"))
            self.assertIn("外開瀏覽器", panel.youtube["text"])
            self.assertFalse(panel.copy_song.winfo_manager())
            panel.youtube.invoke()
            browser.assert_called_once_with("https://www.youtube.com/watch?v=fS9xABgSk_g")
            panel.query.set("2026-01-05")
            panel.youtube.invoke()
            browser.assert_called_with("https://www.youtube.com/watch?v=y2os26sMjOg")
            panel.query.set("2018-04-19")
            self.assertTrue(panel.copy_song.winfo_manager())
            panel.youtube.invoke()
            browser.assert_called_with(OFFICIAL_CHANNEL_URL)
            with patch.object(panel.window, "clipboard_clear") as clear, \
                    patch.object(panel.window, "clipboard_append") as append:
                panel.copy_song.invoke()
                clear.assert_called_once()
                append.assert_called_once_with("기적 같은 이야기 (Miracle)")
                self.assertIn("已複製歌名", panel.status["text"])
                self._click_text(panel.body, panel.body.search("(Inst.)", "1.0"))
                # The hint promises that a click on the track copies it, without the button.
                append.assert_called_with("기적 같은 이야기 (Miracle) (Inst.)")
                self.assertEqual(append.call_count, 2)
                self.assertIn("(Inst.)", panel.status["text"])
                panel.copy_song.invoke()
                self.assertEqual(append.call_count, 3)
                clear.side_effect = tk.TclError("clipboard unavailable")
                panel.copy_song.invoke()
                self.assertIn("無法複製", panel.status["text"])
            panel.query.set("2011-04-21")  # milestone, no song to copy
            self.assertFalse(panel.copy_song.winfo_manager())
            self.assertFalse(panel.status.winfo_manager())
            browser.return_value = False
            panel.youtube.invoke()
            self.assertIn("無法開啟", panel.status["text"])
            browser.reset_mock()
            panel.query.set("no such release")
            self.assertFalse(panel.youtube.winfo_manager())
            self.assertFalse(panel.copy_song.winfo_manager())
            panel.youtube.invoke()
            panel.select("quotes")
            panel.youtube.invoke()
            browser.assert_not_called()

    def test_song_footer_fits_all_languages_and_both_dpis(self):
        for scale in (1.0, 2.0):
            with patch("app.collection_panel.ui_scale", return_value=scale):
                panel = CollectionPanel(self.pet, tab="songs")
            try:
                self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.winfo_width() > 1)
                for lang in ("zh_TW", "ko", "en"):
                    self.pet.lang = lang
                    for day in ("2014-03-31", "2018-04-19"):
                        panel.query.set(day)
                        panel.window.update_idletasks()
                        self.assertGreaterEqual(panel.footer.winfo_width(), panel.footer.winfo_reqwidth(),
                                                (scale, lang, day))
                        self.assertTrue(panel.youtube.winfo_viewable())
                        self.assertEqual(panel.copy_song.winfo_viewable(), day == "2018-04-19")
                        for button in panel.footer.pack_slaves():
                            self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth())
                            self.assertNotEqual(button["activebackground"], button["bg"])
                            self.assertNotEqual(button["cursor"], "hand2")
            finally:
                panel.close()

    def test_quote_number_stays_on_same_line_as_long_cjk_quote(self):
        from app.personalities import member_quote_catalog

        self.pet.char_key = "chorong"
        self.pet.lang = "zh_TW"
        self.pet.x, self.pet.y = -31000, -31000
        self.pet._pet_work_area = lambda: WorkArea(-32000, -32000, -30000, -30000)
        catalog = member_quote_catalog("chorong", "zh_TW")
        long_key = next(k for k, v in catalog.items() if len(v) >= 28)
        self.pet.runtime["progression"]["members"]["chorong"] = {
            "affinity": 42, "days": 1, "quotes": [long_key], "actions": [],
        }
        panel = CollectionPanel(self.pet)
        self.addCleanup(panel.close)
        self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.dlineinfo("1.0") is not None)
        self.assertIn("♥", panel.summary["text"])
        body = panel.body.get("1.0", "end")
        self.assertIn("已收藏", body)
        self.assertIn("尚未解鎖", body)
        self.assertNotIn("♡", body)
        self.assertNotIn("♥", body)
        self.assertIn("01\u00a0\u00a0" + catalog[long_key], body)
        number_line = panel.body.dlineinfo("2.0")
        text_line = panel.body.dlineinfo("2.4")
        self.assertIsNotNone(number_line)
        self.assertIsNotNone(text_line)
        self.assertEqual(number_line[1], text_line[1])

    def test_clicking_quote_still_closes_cleanly_and_releases_cursor_hooks(self):
        from app.cursor_manager import _HWND_HOOKS, apply_cursor_to_widgets
        from app.personalities import member_quote_catalog

        self.pet.char_key = "chorong"
        self.pet.lang = "zh_TW"
        self.pet.x, self.pet.y = -31000, -31000
        self.pet._pet_work_area = lambda: WorkArea(-32000, -32000, -30000, -30000)
        catalog = member_quote_catalog("chorong", "zh_TW")
        quote_keys = list(catalog)[:3]
        self.pet.runtime["progression"]["members"]["chorong"] = {
            "affinity": 42, "days": 1, "quotes": quote_keys, "actions": [],
        }

        # 1. Click quote with cursor hooks installed -> WM_CLOSE closes cleanly & releases hooks
        before_hooks = set(_HWND_HOOKS)
        panel = self.pet.collection_panel = CollectionPanel(self.pet)
        apply_cursor_to_widgets([panel.window], "paw_smooth")
        self.wait_for(lambda: panel.body.winfo_viewable() and panel.body.bbox("2.5") is not None)
        x, y, _, _ = panel.body.bbox("2.5")
        panel.body.event_generate("<Button-1>", x=x + 1, y=y + 1)
        panel.body.event_generate("<ButtonRelease-1>", x=x + 1, y=y + 1)
        panel.window.update_idletasks()
        frame = panel.window.wm_frame()
        hwnd = int(frame, 16) if frame.startswith("0x") else int(frame)
        ctypes.windll.user32.SendMessageW(ctypes.c_void_p(hwnd), 0x0010, 0, 0)
        self.wait_for(lambda: not panel.window.winfo_exists())
        self.assertIsNone(self.pet.collection_panel)
        self.assertEqual(set(_HWND_HOOKS) - before_hooks, set())
        # Idempotent second close and stale refresh must not raise
        panel.close()
        panel.refresh()

        # 2. Click quote -> Escape closes cleanly even if query.trace_remove fails
        panel2 = self.pet.collection_panel = CollectionPanel(self.pet)
        self.wait_for(lambda: panel2.body.winfo_viewable() and panel2.body.bbox("2.5") is not None)
        x, y, _, _ = panel2.body.bbox("2.5")
        panel2.body.event_generate("<Button-1>", x=x + 1, y=y + 1)
        panel2.body.event_generate("<ButtonRelease-1>", x=x + 1, y=y + 1)
        panel2.query.trace_remove = Mock(side_effect=tk.TclError("already removed"))
        panel2.body.event_generate("<KeyPress-Escape>")
        self.wait_for(lambda: not panel2.window.winfo_exists())
        self.assertIsNone(self.pet.collection_panel)

    def test_window_icon_is_set_once_per_root(self):
        from app.collection_panel import _apply_window_icon

        for frozen, exists, expected in ((False, True, "PandaDesktopPet.ico"),
                                         (True, False, r"C:\app\PandaDesktopPet.exe")):
            with self.subTest(frozen=frozen), patch("pathlib.Path.is_file", return_value=exists), \
                    patch("app.collection_panel.sys.frozen", frozen, create=True), \
                    patch("app.collection_panel.sys.executable", r"C:\app\PandaDesktopPet.exe"):
                win = Mock()
                root = win._root.return_value
                for _ in range(3):
                    _apply_window_icon(win)
                root.iconbitmap.assert_called_once()
                self.assertTrue(root.iconbitmap.call_args.kwargs["default"].endswith(expected))
                win.iconbitmap.assert_not_called()

    @unittest.skipUnless(sys.platform == "win32", "Windows handles")
    def test_reopening_does_not_leak_gdi_or_user_handles(self):
        import ctypes
        import gc

        kernel, user = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        user.GetGuiResources.argtypes = [ctypes.c_void_p, ctypes.c_uint]

        def handles():
            gc.collect()
            self.pet.root.update()
            return [user.GetGuiResources(kernel.GetCurrentProcess(), kind) for kind in (0, 1)]

        def cycle(count):
            for _ in range(count):
                panel = self.pet.collection_panel = CollectionPanel(self.pet)
                self.pet.root.update()
                panel.close()

        cycle(3)
        before = handles()
        cycle(12)
        after = handles()
        self.assertLessEqual(after[0], before[0] + 2, (before, after))
        self.assertLessEqual(after[1], before[1] + 2, (before, after))

    def test_view_shows_another_member_until_the_pet_changes(self):
        pet = self.pet
        pet.char_key = "chorong"
        panel = pet.collection_panel = CollectionPanel(pet, tab="actions", member="bomi")
        self.addCleanup(panel.close)
        self.assertEqual(panel.member, "bomi")
        panel.refresh()
        self.assertEqual(panel.member, "bomi")

        # Playing one of her actions brings her on stage first; nothing runs for Chorong.
        pet._with_member, run = Mock(), Mock()
        panel._on_stage(run)
        run.assert_not_called()
        member, arrived = pet._with_member.call_args.args
        self.assertEqual(member, "bomi")
        pet.char_key = "bomi"
        panel.refresh()
        arrived()
        run.assert_called_once_with()
        pet.char_key = "eunji"
        panel.refresh()
        self.assertEqual(panel.member, "eunji")

    def test_open_collection_panel_syncs_member_after_character_switch(self):
        from app.main import PandaPet

        pet = self.pet
        pet.char_key = "chorong"
        pet.lang = "zh_TW"
        pet.x, pet.y = -31000, -31000
        pet._pet_work_area = lambda: WorkArea(-32000, -32000, -30000, -30000)
        pet.collection_panel = None
        pet.record_activity = Mock()
        pet._lift_bubble = Mock()
        pet.settings = {"mouse_cursor": "system"}
        pet.runtime["progression"]["members"] = {
            "chorong": {"affinity": 10, "days": 1, "quotes": [], "actions": []},
            "hayoung": {"affinity": 5, "days": 2, "quotes": [], "actions": []},
        }

        PandaPet.open_collection_panel(pet)
        panel = pet.collection_panel
        self.addCleanup(panel.close)
        self.assertEqual(panel.member, "chorong")
        self.assertIn("初瓏", panel.summary["text"])

        # Switch character to hayoung and reopen collection (both tab=None and tab="quotes")
        pet.char_key = "hayoung"
        PandaPet.open_collection_panel(pet)
        self.assertEqual(panel.member, "hayoung")
        self.assertIn("夏榮", panel.summary["text"])

        PandaPet.open_collection_panel(pet, "actions")
        self.assertEqual(panel.member, "hayoung")
        self.assertEqual(panel.tab, "actions")
