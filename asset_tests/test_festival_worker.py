"""Headless checks for the launcher's asynchronous party and idle cache policy."""
import datetime
import threading
import time
import unittest
import weakref
from collections import OrderedDict
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PIL import Image

from app import fortune_room, sprite_polish, standby
from app.action_cache import ActionEntry, ActionFrameCache, MISSING
from app.action_frames import ActionFrames
from app.desktop_warmup import DesktopWarmupManager, FESTIVAL_ACTIONS
from app.main import GlobalMode, MEMBER_KEYS, NEW_YEAR, PandaPet, RES_ROOT
from app.sprites import SpriteLibrary, SpritePreparationWorker


class FestivalWorkerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry = SpriteLibrary(RES_ROOT).registry

    def setUp(self):
        pet = self.pet = object.__new__(PandaPet)
        pet.sprites = SpriteLibrary(RES_ROOT, 192, registry=self.registry, binary_alpha=False, edge_refine=True)
        pet.char_key = "hayoung"
        pet.root = pet.window = Mock()
        pet.desktop = Mock()
        pet.desktop.work_area_for_point.return_value = SimpleNamespace(left=0, right=1920)
        pet.x, pet.y, pet.width, pet.height = 800, 200, 192, 192
        pet._sprite_worker = SpritePreparationWorker()
        self.addCleanup(pet._sprite_worker.join)
        self.addCleanup(pet._sprite_worker.request_shutdown)
        pet._sprite_callbacks, pet._pending_action_waiters = {}, {}
        pet._loop_after, pet._after_widgets = {}, {}
        pet._sprite_generation = 0
        pet._action_lru = ActionFrameCache(32 << 20)
        pet._celebration_photos = OrderedDict()
        pet._ulw_composed_cache = OrderedDict()
        pet.anniversary_scene = pet.standby_overlay = pet.group_celebration = None
        pet.cameo_window = pet.new_year_clock = pet.dome_preview = None
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.dragging = pet._menu_active = False
        pet.coord = Mock(mode=GlobalMode.NORMAL)
        pet.coord.snapshot.return_value.active = None
        pet._schedule_festival_welcome = pet._schedule_memory_reclaim = Mock()
        pet._refresh_visual_appearance = pet._lift_bubble = pet._dismiss_toast = Mock()
        pet._visual_facing = Mock(return_value=1)
        pet._visual_action = Mock(return_value=None)
        pet.trigger_special_action = Mock(return_value=True)
        pet.lang = "en"
        pet._toast = Mock()

    def drain(self):
        deadline = time.monotonic() + 5
        while self.pet._sprite_callbacks and time.monotonic() < deadline:
            self.pet._pump_sprite_results()
            time.sleep(.001)
        self.assertFalse(self.pet._sprite_callbacks)

    def test_welcome_loaded_after_the_festival_ended_is_dropped(self):
        """Pictures load in the background; midnight or the switch may end the festival meanwhile."""
        pet = self.pet
        pet.save_settings = Mock()
        pet._pet_is_visible = Mock(return_value=True)
        pet._auto_show_busy = Mock(return_value=False)
        pet.calendar = Mock()
        frame = ActionFrames("festival_christmas", (Image.new("RGBA", (16, 16)),), 100, False)
        eve, day, after = (datetime.datetime(2026, 12, d, 0, 0, 1) for d in (24, 25, 26))
        for name, begin, end, enabled, shown in (("midnight", day, after, True, False),
                                                 ("switched off", day, day, False, False),
                                                 ("still Christmas", eve, day, True, True)):
            with self.subTest(name):
                pet.settings, pet.runtime = {"festival_auto_enabled": True}, {"festival_welcome_seen": {}}
                pet._festival_fail_counts, pet.group_celebration = {}, None
                pet._schedule_festival_welcome = Mock()
                pet.calendar.clock.now.return_value = begin
                entered, release = threading.Event(), threading.Event()
                self.addCleanup(release.set)

                def slow_load(*_args, **_kwargs):
                    entered.set()
                    release.wait(5)
                    return frame

                with patch("app.group_celebration.load_exact_action", side_effect=slow_load), \
                        patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0, windows=())) as party:
                    self.assertTrue(pet._maybe_festival_welcome())
                    self.assertTrue(entered.wait(2))
                    pet.calendar.clock.now.return_value = end
                    pet.settings["festival_auto_enabled"] = enabled
                    release.set()
                    self.drain()
                    self.assertEqual(party.called, shown)
                    self.assertEqual(pet.runtime["festival_welcome_seen"], {"christmas:2026": True} if shown else {})
                    self.assertEqual(pet._festival_fail_counts, {})
                    if not shown:
                        pet._schedule_festival_welcome.assert_called_once()
                        self.assertFalse(pet._maybe_festival_welcome())   # the retry finds nothing to do

    def test_all_five_hosts_and_festivals_cold_hot_evicted(self):
        pet = self.pet
        main_thread = threading.get_ident()
        threads, rosters, shown = [], [], []
        cache = standby._PreparedImageCache(4096)
        image = Image.new("RGBA", (12, 12), "red")

        def load(lib, member, action, **kwargs):
            threads.append(threading.get_ident())
            key = (member, action)
            hit = cache.get(key)
            if not hit:
                cache.put(key, {"frames": [image]})
            return ActionFrames(action, (hit[0]["frames"][0] if hit else image,), 100, False)

        def display(*args, prepared, **kwargs):
            self.assertEqual(threading.get_ident(), main_thread)
            self.assertEqual(len(prepared.guests), 4)
            self.assertNotIn(None, prepared.slots)
            self.assertIsNot(pet._actions().peek(pet._async_action_key(pet.char_key, prepared.host.action)), MISSING)
            rosters.append({pet.char_key, *(m for m, _, _ in prepared.guests)})
            return Mock(guest_scale=prepared.scale, members_shown=4)

        with patch("app.group_celebration.load_exact_action", side_effect=load), \
                patch("app.main.GroupCelebration", side_effect=display):
            for host in MEMBER_KEYS:
                pet.char_key = host
                for action in FESTIVAL_ACTIONS:
                    cache.clear()
                    for phase in ("cold", "hot", "evicted"):
                        with self.subTest(host=host, action=action, phase=phase):
                            if phase == "evicted":
                                cache.limit_bytes = 64
                                cache.put(("other",), {"frames": [image]})
                                cache.limit_bytes = 4096
                                pet._actions().clear()
                            before, hits = len(shown), cache.hits
                            pet.celebrate_together(host_action=action, guest_action=action, is_preview=True,
                                                   on_ready=lambda: shown.append(pet.group_celebration.members_shown))
                            self.assertEqual(len(pet._sprite_callbacks), 1)
                            self.assertEqual(len(shown), before)
                            self.drain()
                            self.assertEqual(shown[before:], [4])
                            self.assertEqual(rosters[-1], set(MEMBER_KEYS))
                            self.assertEqual(cache.hits - hits, 5 if phase == "hot" else 0)
        self.assertEqual(len(threads), 375)
        self.assertNotIn(main_thread, threads)

    def test_full_queue_cancel_switch_and_latest_request_wins(self):
        pet = self.pet
        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)

        def block(yield_fn):
            entered.set()
            release.wait(5)
            yield_fn()

        pet._queue_sprite_job(("desktop", 0, "block"), Mock(), block)
        self.assertTrue(entered.wait(2))
        for i in range(SpritePreparationWorker.MAX_REQUESTS):
            pet._queue_sprite_job(("desktop", 0, ("old", i)), Mock(), lambda yield_fn: None)
        old, latest = Mock(), Mock()
        pet.celebrate_together(is_preview=True, on_ready=old)
        self.assertEqual(len(pet._sprite_callbacks), 9)  # active plus eight queued
        stale = pet._sprite_callbacks[pet._pending_party]
        self.assertTrue(pet.cancel_festival_preview())
        pet.celebrate_together(is_preview=True, on_ready=old)
        pet.load_character_frames("bomi")
        self.assertFalse(pet.is_festival_preview_active())
        pet._discard_sprite_jobs(lambda key: True)
        pet.celebrate_together(is_preview=True, on_ready=old)
        pet.celebrate_together(is_preview=True, on_ready=latest)
        stale(object())
        frame = ActionFrames("special_birthday", (Image.new("RGBA", (16, 16)),), 100, False)
        with patch("app.group_celebration.load_exact_action", return_value=frame), \
                patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0)):
            release.set()
            self.drain()
        old.assert_not_called()
        latest.assert_called_once()

    def test_narrow_screen_scales_whole_roster_off_thread(self):
        pet = self.pet
        pet.x = 300
        pet.desktop.work_area_for_point.return_value = SimpleNamespace(left=0, right=800)
        action = "festival_lantern"
        frame = ActionFrames(action, (Image.new("RGBA", (192, 192)),), 100, False)
        threads = []

        def scale(im, ratio, library):
            threads.append(threading.get_ident())
            return im.resize((round(192 * ratio),) * 2)

        with patch("app.group_celebration.load_exact_action", return_value=frame), \
                patch("app.group_celebration.scale_sprite_frame", side_effect=scale), \
                patch("app.main.GroupCelebration") as display:
            pet.celebrate_together(host_action=action, guest_action=action)
            self.drain()
        batch = display.call_args.kwargs["prepared"]
        self.assertLess(batch.scale, 1)
        self.assertNotIn(None, batch.slots)
        self.assertEqual(len(threads), 5)
        self.assertNotIn(threading.get_ident(), threads)
        self.assertEqual(pet._host_party_scale, batch.scale)
        key = pet._async_action_key(pet.char_key, action, scale=batch.scale)
        host = pet._actions().peek(key)
        for _, guest, _ in batch.guests:
            self.assertEqual(guest.frames[0].size, host.pil[0].size)

    def test_welcome_and_countdown_defer_until_ready(self):
        pet = self.pet
        pet.settings, pet.runtime = {}, {}
        pet.calendar = Mock()
        pet.calendar.clock.now.return_value = datetime.datetime(2027, 1, 1)
        pet.celebrate_together = Mock()
        pet._mark_festival_welcome_seen = Mock()
        pet._auto_show_busy = Mock(return_value=False)
        pet._action_frames = Mock(side_effect=AssertionError("cold lookup"))
        for member in MEMBER_KEYS:
            self.assertEqual(pet._new_year_look(member), NEW_YEAR.action)
        for start in (pet._maybe_festival_welcome, lambda: pet._celebrate_new_year(mark_welcome=True)):
            start()
            pet._toast.assert_not_called()
            pet._mark_festival_welcome_seen.assert_not_called()
            pet.celebrate_together.call_args.kwargs["on_ready"]()
            pet._toast.assert_called_once()
            pet._mark_festival_welcome_seen.assert_called_once()
            pet._toast.reset_mock()
            pet._mark_festival_welcome_seen.reset_mock()

    def test_menu_refills_five_rosters_past_idle_stop(self):
        manager = DesktopWarmupManager()
        plan = dict(resource_root=RES_ROOT, sprite_px=192, gen=1, busy_check=None,
                    today=datetime.date(2026, 6, 1), active_scene="festival_menu", registry=self.registry)
        with patch.object(manager, "_yield_step", return_value=False), \
                patch("app.desktop_warmup.warm_budget_exhausted", return_value=True), \
                patch("app.desktop_warmup.load_exact_action") as load:
            manager._execute_plan(plan)
        self.assertEqual({tuple(c.args[1:]) for c in load.call_args_list},
                         {(m, a) for m in MEMBER_KEYS for a in FESTIVAL_ACTIONS})

    def test_guarded_two_stage_reclaim_preserves_screen_and_prepared(self):
        pet = self.pet
        pet._shown_action = "festival_lantern"
        pet.last_user_activity = 100
        im = Image.new("RGBA", (40, 40))
        old = im.copy()
        for name, frame in [(pet._shown_action, im), ("old", old)]:
            pet._actions().put(pet._async_action_key(pet.char_key, name), ActionEntry([frame], 100, (0, 0)))
            pet._ulw_composed_cache[(id(frame), 0, 0, 40, 40)] = (SimpleNamespace(nbytes=6400), weakref.ref(frame))
        pet.sprites.cache.load_frames(self.registry.resolve("hayoung", "idle"))
        pet._celebration_photos[0] = ([SimpleNamespace(_pil_image=old)], 100, (0, 0))
        prepared = standby._PreparedImageCache(65536)
        prepared.put(("action",), {"frames": [im]})
        with patch.object(standby, "PREPARED_IMAGES", prepared), \
                patch.object(sprite_polish, "_ULW_SOURCE_CACHE", OrderedDict(test=im)), \
                patch.object(fortune_room, "_THEATER_PIL", {("root", 40, 40): [im]}), \
                patch.object(standby, "_FITTED_WALLPAPERS", OrderedDict(test=im)), \
                patch("app.main.gc.collect") as collect:
            before = pet.memory_snapshot()
            for name in ("asset_images", "sprites", "sprite_polish", "bubble", "fortune_room", "group_celebration",
                         "standby_wallpaper", "resource_store", "prepared", "ulw_composed"):
                self.assertIn(name + "_bytes", before)
                self.assertIn(name + "_mb", before)
            self.assertEqual(before["display_px"], 192)
            for guard in ("fortune_dialog", "group_celebration", "standby_overlay", "_pending_party"):
                setattr(pet, guard, object())
                pet._idle_trim(121, source_s=10, action_s=20)
                setattr(pet, guard, None)
            pet._idle_trim(109, source_s=10, action_s=20)
            collect.assert_not_called()
            pet._idle_trim(110, source_s=10, action_s=20)
            first = pet.memory_snapshot()
            for name in ("asset_images", "sprite_polish", "fortune_room", "group_celebration"):
                self.assertGreater(before[name + "_bytes"], 0)
                self.assertEqual(first[name + "_bytes"], 0)
            self.assertEqual(first["actions"]["bytes"], 12800)
            self.assertEqual(first["ulw_composed_bytes"], 12800)
            pet._idle_trim(120, source_s=10, action_s=20)
            pet._idle_trim(121, source_s=10, action_s=20)
            second = pet.memory_snapshot()
            self.assertEqual(collect.call_count, 2)
            self.assertEqual(second["actions"]["bytes"], 6400)
            self.assertEqual(second["ulw_composed_bytes"], 6400)
            self.assertEqual(pet._actions().keys(), [pet._async_action_key(pet.char_key, pet._shown_action)])
            self.assertEqual(before["prepared_bytes"], second["prepared_bytes"])
            self.assertIsNotNone(prepared.get(("action",)))
            pet.record_activity()
            self.assertEqual(pet._trim_stage, 0)

    def test_auto_festival_welcome_retries_on_interrupt_and_caps_failures(self):
        pet = self.pet
        # Do NOT mock _schedule_festival_welcome — use real scheduling onto window.after!
        pet._schedule_festival_welcome = PandaPet._schedule_festival_welcome.__get__(pet, PandaPet)
        pet._mark_festival_welcome_seen = PandaPet._mark_festival_welcome_seen.__get__(pet, PandaPet)
        pet._apply_prepared_character = Mock()
        pet.save_settings = Mock()
        pet.root = Mock()
        pet.window = Mock()
        pet.window.winfo_exists.return_value = True
        live_timers: dict[str, tuple[int, object]] = {}
        seq = [0]

        def fake_after(delay, fn):
            seq[0] += 1
            token = f"after-{seq[0]}"
            live_timers[token] = (delay, fn)
            return token

        def fake_cancel(token):
            live_timers.pop(token, None)

        def welcome_retries():
            return [(d, fn) for d, fn in live_timers.values() if fn == pet._maybe_festival_welcome]

        pet.window.after.side_effect = fake_after
        pet.window.after_cancel.side_effect = fake_cancel
        pet._auto_show_busy = Mock(return_value=False)
        pet.settings, pet.runtime = {"festival_auto_enabled": True}, {}
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.calendar = Mock()

        frame = ActionFrames("festival_lantern", (Image.new("RGBA", (16, 16)),), 100, False)
        for day, interrupt in (
            (datetime.datetime(2027, 1, 1), "drag"),
            (datetime.datetime(2026, 3, 3), "switch"),        # 2026 Lantern Festival (1/15 lunar)
            (datetime.datetime(2026, 12, 25), "close_no_restore"),
        ):
            with self.subTest(day=day.date().isoformat(), interrupt=interrupt):
                pet.runtime["festival_welcome_seen"] = {}
                pet._festival_fail_counts = {}
                pet._new_year_celebrated = False
                pet._new_year_celebrated_year = None
                pet.dragging = False
                pet.group_celebration = None
                pet.char_key = "hayoung"
                pet._loop_after.clear()
                live_timers.clear()
                pet.calendar.clock.now.return_value = day

                entered, release = threading.Event(), threading.Event()
                self.addCleanup(release.set)

                def slow_load(*args, **kwargs):
                    entered.set()
                    release.wait(5)
                    return frame

                with patch("app.group_celebration.load_exact_action", side_effect=slow_load), \
                        patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0, windows=())):
                    self.assertTrue(pet._maybe_festival_welcome())
                    self.assertTrue(entered.wait(2))
                    self.assertFalse(pet._new_year_celebrated)
                    if interrupt == "drag":
                        pet.dragging = True
                        release.set()
                        self.drain()
                    elif interrupt == "switch":
                        pet.load_character_frames("bomi")
                        release.set()
                        self.drain()
                    else:
                        pet._close_group_celebration(restore_pet=False)
                        release.set()
                        self.drain()
                # Interrupted auto welcome must reschedule and not be marked seen yet.
                retries = welcome_retries()
                self.assertEqual(len(retries), 1)
                self.assertIn(retries[0][0], (350, 1500))
                self.assertFalse(pet.runtime["festival_welcome_seen"])
                self.assertFalse(pet._new_year_celebrated)

                # Replay once unblocked: succeeds and marks seen (+ _new_year_celebrated on Jan 1).
                pet.dragging = False
                live_timers.clear()
                with patch("app.group_celebration.load_exact_action", return_value=frame), \
                        patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0, windows=())):
                    retries[0][1]()
                    self.drain()
                self.assertTrue(any(pet.runtime["festival_welcome_seen"].values()))
                if day.month == 1 and day.day == 1:
                    self.assertTrue(pet._new_year_celebrated)
                    self.assertEqual(pet._new_year_celebrated_year, 2027)

        # Continuous load failures must stop after 3 attempts (no infinite loop).
        pet.runtime["festival_welcome_seen"] = {}
        pet._festival_fail_counts = {}
        pet.group_celebration = None
        pet._loop_after.clear()
        live_timers.clear()
        pet.calendar.clock.now.return_value = datetime.datetime(2026, 12, 25)
        with patch("app.main.prepare_party", return_value=None):
            pet._maybe_festival_welcome()
            self.drain()
            r1 = welcome_retries()
            self.assertEqual(len(r1), 1)
            live_timers.clear()
            r1[0][1]()
            self.drain()
            r2 = welcome_retries()
            self.assertEqual(len(r2), 1)
            live_timers.clear()
            r2[0][1]()
            self.drain()
            # 3rd failure hits cap -> no 3rd retry scheduled.
            self.assertEqual(welcome_retries(), [])

    def test_auto_new_year_interrupted_retries_and_marks_celebrated_only_on_ready(self):
        pet = self.pet
        pet.root = Mock()
        pet.window = Mock()
        pet.window.winfo_exists.return_value = True
        scheduled = []

        def fake_after(delay, fn):
            token = f"ny-{len(scheduled)}"
            scheduled.append((delay, fn, token))
            return token

        pet.window.after.side_effect = fake_after
        pet.runtime = {}
        pet.calendar = Mock()
        pet.calendar.clock.now.return_value = datetime.datetime(2027, 1, 1, 0, 1, 0)
        pet._ny_countdown_year = None
        pet._ny_announced_minutes = set()
        pet._ny_announced_secs = set()
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.new_year_clock = None
        pet.save_settings = Mock()

        entered, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)
        frame = ActionFrames("festival_new_year", (Image.new("RGBA", (16, 16)),), 100, False)

        def slow_load(*args, **kwargs):
            entered.set()
            release.wait(5)
            return frame

        with patch("app.group_celebration.load_exact_action", side_effect=slow_load), \
                patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0)):
            pet._check_new_year_countdown()
            self.assertTrue(entered.wait(2))
            self.assertFalse(pet._new_year_celebrated)
            pet._close_group_celebration(restore_pet=False)
            release.set()
            self.drain()

        self.assertFalse(pet._new_year_celebrated)
        self.assertEqual(len(scheduled), 1)
        self.assertEqual(scheduled[0][0], 1500)

        with patch("app.group_celebration.load_exact_action", return_value=frame), \
                patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0)):
            scheduled[0][1]()
            self.drain()
        self.assertTrue(pet._new_year_celebrated)
        self.assertEqual(pet._new_year_celebrated_year, 2027)

        # User preview cancelled must NEVER auto-replay.
        scheduled.clear()
        pet._toast.reset_mock()
        with patch("app.main.prepare_party", return_value=None):
            pet.celebrate_together(is_preview=True)
            self.drain()
        self.assertEqual(scheduled, [])
        pet._toast.assert_called_once()  # non-silent user feedback on load failure

    def test_prepare_party_isolates_single_guest_exception(self):
        from app.group_celebration import prepare_party

        frame = ActionFrames("festival_lantern", (Image.new("RGBA", (16, 16)),), 100, False)

        def flaky_load(lib, member, action, **kwargs):
            if member == "bomi":
                raise RuntimeError("corrupt frame")
            return frame

        with patch("app.group_celebration.load_exact_action", side_effect=flaky_load), \
                patch("app.standby._prepare_member_pil", side_effect=RuntimeError("no cheer")):
            batch = prepare_party(
                self.pet.sprites, "hayoung", "festival_lantern", "special_cheer_lightstick",
                (("chorong", "festival_lantern"), ("bomi", "festival_lantern"),
                 ("eunji", "festival_lantern"), ("namjoo", "festival_lantern")),
                (800, 192), (0, 1920), yield_fn=lambda: None,
            )
        self.assertIsNotNone(batch)
        self.assertEqual([m for m, _, _ in batch.guests], ["chorong", "eunji", "namjoo"])

    def test_menu_warmup_resumes_general_plan_and_throttles(self):
        manager = DesktopWarmupManager()
        plan = dict(resource_root=RES_ROOT, sprite_px=192, gen=1, busy_check=None,
                    today=datetime.date(2026, 6, 1), active_scene="festival_menu", registry=self.registry)
        with patch.object(manager, "_yield_step", return_value=False), \
                patch("app.desktop_warmup.warm_budget_exhausted", return_value=False), \
                patch("app.desktop_warmup.load_exact_action") as load, \
                patch("app.desktop_warmup._prepare_member_pil") as prep_base, \
                patch("app.pink_context_menu.warm_context_menu_assets"):
            manager._execute_plan(plan)
        self.assertTrue({(m, a) for m in MEMBER_KEYS for a in FESTIVAL_ACTIONS}.issubset(
            {tuple(c.args[1:]) for c in load.call_args_list}))
        self.assertEqual(prep_base.call_count, 5)

        pet = self.pet
        pet._desktop_warmup = Mock()
        pet._pending_party = None
        pet.calendar = Mock()
        pet.calendar.clock.now.return_value = datetime.datetime(2026, 6, 1)
        pet._warm_festival_menu()
        pet._warm_festival_menu()
        self.assertEqual(pet._desktop_warmup.schedule.call_count, 1)

    def test_standby_musical_synchronized_ensemble_and_high_dpi_budget(self):
        import random
        from app.standby import PandaStandbyOverlay, PAUSE_HOLD_END, standby_action_budget

        # High-DPI budget scales cleanly with (px/192)^2 up to 256 MiB cap, never truncating musical 5x4.
        self.assertEqual(standby_action_budget(192), 64 << 20)
        self.assertEqual(standby_action_budget(240), 100 << 20)
        self.assertEqual(standby_action_budget(288), 144 << 20)
        self.assertEqual(standby_action_budget(384), 256 << 20)
        self.assertEqual(standby_action_budget(480), 256 << 20)

        overlay = object.__new__(PandaStandbyOverlay)
        overlay.scene = "bg_standby_musical_theater"
        overlay.today = datetime.date(2026, 6, 1)
        overlay.rng = random.Random(42)
        overlay.max_performers = 2
        overlay._action_queue = []
        musical_names = ("musical_step", "musical_swish", "musical_bow", "musical_pose")
        overlay.pandas = []
        for m in MEMBER_KEYS:
            acts = {}
            for a in musical_names:
                hold = a in PAUSE_HOLD_END or a == "musical_pose"
                n = 1 if a == "musical_pose" else 4
                acts[a] = {
                    "frames": [f"{m}:{a}:{i}" for i in range(n)],
                    "frame_ms": 300.0,
                    "tags": ("standby",),
                    "loop": not hold,
                    "hold": hold,
                    "offset": (0, 0),
                }
            overlay.pandas.append({"key": m, "actions": acts, "cheer": [f"{m}:cheer"]})

        chosen_actions = set()
        for _ in range(50):
            overlay._start_pause()
            picks = set(overlay.pause_plan.values())
            self.assertEqual(len(picks), 1, f"All 5 must perform the same musical move: {overlay.pause_plan}")
            chosen = next(iter(picks))
            self.assertIn(chosen, ("musical_step", "musical_swish", "musical_bow"))
            chosen_actions.add(chosen)
            # Frame 0 synchronized start across all 5 members.
            overlay.p_pause_tick = 0
            f0 = [overlay._pause_frame(p, idx)[0].split(":")[-1] for idx, p in enumerate(overlay.pandas)]
            self.assertEqual(f0, ["0", "0", "0", "0", "0"])
            overlay.p_pause_tick = 5
            f5 = [overlay._pause_frame(p, idx)[0].split(":")[-1] for idx, p in enumerate(overlay.pandas)]
            self.assertEqual(len(set(f5)), 1)
        self.assertTrue({"musical_step", "musical_swish"}.issubset(chosen_actions))

    def test_concert_ensemble_and_scenic_prefer_animated(self):
        import random
        from app.daily_actions import SCENE_ACTIONS
        from app.standby import PandaStandbyOverlay

        # 1. concert_stage_audience: all 5 wave special_cheer_lightstick together (no 2-performer cap, no static mix).
        for m in MEMBER_KEYS:
            self.assertEqual(SCENE_ACTIONS["concert_stage_audience"][m], ("special_cheer_lightstick",))
        overlay = object.__new__(PandaStandbyOverlay)
        overlay.scene = "concert_stage_audience"
        overlay.today = datetime.date(2026, 6, 1)
        overlay.rng = random.Random(7)
        overlay.max_performers = 2
        overlay._action_queue = []
        overlay.pandas = [{
            "key": m,
            "actions": {
                "special_cheer_lightstick": {
                    "frames": [f"{m}:ls:{i}" for i in range(4)],
                    "frame_ms": 180.0,
                    "tags": ("standby",),
                    "loop": True,
                    "hold": False,
                    "offset": (0, 0),
                },
            },
            "cheer": [f"{m}:cheer"],
        } for m in MEMBER_KEYS]
        overlay._start_pause()
        self.assertEqual(overlay.pause_plan, {m: "special_cheer_lightstick" for m in MEMBER_KEYS})

        # 2. autumn_cafe / moonlight_terrace / spring_picnic / summer_beach: prefer multi-frame over 1-frame static.
        for scene, anim in (
            ("bg_standby_autumn_cafe", "scene_cafe"),
            ("bg_standby_moonlight_terrace", "scene_moonlight"),
            ("bg_standby_spring_picnic", "scene_picnic"),
            ("bg_standby_summer_beach", "scene_beach"),
        ):
            overlay.scene = scene
            overlay.pandas = [{
                "key": m,
                "actions": {
                    anim: {"frames": [0, 1, 2, 3], "frame_ms": 240.0, "tags": ("standby",), "loop": True, "hold": False},
                    "static_pose": {"frames": [0], "frame_ms": 1000.0, "tags": ("standby",), "loop": False, "hold": True},
                },
                "cheer": [0],
            } for m in MEMBER_KEYS]
            leaned = overlay._lean_on_scene({m: [anim, "static_pose"] for m in MEMBER_KEYS})
            for m in MEMBER_KEYS:
                self.assertEqual(leaned[m], [anim], (scene, m))
            # Fallback to static only when no multi-frame action is available.
            only_static = overlay._lean_on_scene({m: ["static_pose"] for m in MEMBER_KEYS})
            for m in MEMBER_KEYS:
                self.assertEqual(only_static[m], ["static_pose"], (scene, m))

    def test_new_year_failure_cap_holds_across_20_ticks(self):
        pet = self.pet
        pet.root = Mock()
        pet.window = Mock()
        pet.window.winfo_exists.return_value = True
        pet.window.winfo_viewable.return_value = True
        live_timers = {}
        seq = [0]

        def fake_after(delay, fn):
            seq[0] += 1
            tok = f"t-{seq[0]}"
            live_timers[tok] = (delay, fn)
            return tok

        pet.window.after.side_effect = fake_after
        pet.window.after_cancel.side_effect = lambda tok: live_timers.pop(tok, None)
        pet.runtime = {}
        pet.settings = {"festival_auto_enabled": True}
        pet.calendar = Mock()
        pet.calendar.clock.now.return_value = datetime.datetime(2027, 1, 1, 0, 1, 0)
        pet._ny_countdown_year = None
        pet._ny_announced_minutes = set()
        pet._ny_announced_secs = set()
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.new_year_clock = None
        pet._festival_fail_counts = {}

        dispatches = 0
        orig_prepare = None

        def fail_prepare(*args, **kwargs):
            nonlocal dispatches
            dispatches += 1
            return None

        with patch("app.main.prepare_party", side_effect=fail_prepare):
            for _ in range(20):
                # Fire any due retry timer, then simulate 1s tick.
                for tok, (_delay, fn) in list(live_timers.items()):
                    live_timers.pop(tok, None)
                    pet._loop_after.pop("new_year_retry", None)
                    fn()
                    self.drain()
                pet._check_new_year_countdown()
                self.drain()
        self.assertEqual(dispatches, 3)
        self.assertFalse(pet._new_year_celebrated)
        # Shared failure key also blocks _maybe_festival_welcome from bypassing the 3-failure cap.
        self.assertFalse(pet._maybe_festival_welcome())

    def test_user_preview_not_closed_by_new_year_tick_or_retry(self):
        pet = self.pet
        pet.root = Mock()
        pet.window = Mock()
        pet.window.winfo_exists.return_value = True
        pet.window.winfo_viewable.return_value = True
        live_timers = {}
        pet.window.after.side_effect = lambda d, fn: live_timers.setdefault(f"t-{len(live_timers)}", (d, fn)) or f"t-{len(live_timers)-1}"
        pet.runtime = {}
        pet.calendar = Mock()
        pet.calendar.clock.now.return_value = datetime.datetime(2027, 1, 1, 0, 1, 0)
        pet._ny_countdown_year = None
        pet._ny_announced_minutes = set()
        pet._ny_announced_secs = set()
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.new_year_clock = None

        active_preview = Mock()
        pet.group_celebration = active_preview
        pet._close_group_celebration = Mock()
        pet._check_new_year_countdown()
        pet._celebrate_new_year(mark_welcome=True, is_preview=False, target_year=2027)
        pet._close_group_celebration.assert_not_called()
        self.assertIs(pet.group_celebration, active_preview)
        self.assertTrue(any(d == 1500 for d, _ in live_timers.values()))

    def test_tray_hidden_defers_auto_festival_and_show_from_tray_reschedules(self):
        pet = self.pet
        pet.window.winfo_exists.return_value = True
        pet.window.winfo_viewable.return_value = False
        pet.settings, pet.runtime = {"festival_auto_enabled": True}, {}
        pet.calendar = Mock()
        pet._ny_countdown_year = None
        pet._ny_announced_minutes = set()
        pet._ny_announced_secs = set()
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.new_year_clock = None
        pet.celebrate_together = Mock()

        # Hidden in tray on Christmas -> no party, no seen mark.
        pet.calendar.clock.now.return_value = datetime.datetime(2026, 12, 25, 12, 0, 0)
        self.assertFalse(pet._maybe_festival_welcome())
        pet.celebrate_together.assert_not_called()
        self.assertFalse(pet.runtime.get("festival_welcome_seen"))

        # Hidden in tray on Jan 1 -> no New Year party, no celebrated flag.
        pet.calendar.clock.now.return_value = datetime.datetime(2027, 1, 1, 0, 1, 0)
        pet._check_new_year_countdown()
        pet._celebrate_new_year(mark_welcome=True, is_preview=False, target_year=2027)
        pet.celebrate_together.assert_not_called()
        self.assertFalse(pet._new_year_celebrated)

        # show_from_tray restores pet and reschedules festival welcome at 1500ms.
        pet._tray_restore_failures = 0
        pet._standby_resume_pending = False
        pet._restore_pet_window = Mock(return_value=True)
        pet.trigger_cheer = Mock()
        pet._schedule_festival_welcome = Mock()
        with patch("app.main.is_workstation_locked", return_value=False):
            pet.show_from_tray()
        pet._schedule_festival_welcome.assert_called_once_with(delay_ms=1500)

    def test_show_party_failure_invokes_abort_and_preview_toast(self):
        pet = self.pet
        pet.window.winfo_viewable.return_value = True
        frame = ActionFrames("festival_lantern", (Image.new("RGBA", (16, 16)),), 100, False)

        # Case 1: trigger_special_action rejected -> calls on_abort("failed").
        abort = Mock()
        pet.trigger_special_action = Mock(return_value=False)
        pet._set_host_party_scale = Mock()
        with patch("app.group_celebration.load_exact_action", return_value=frame):
            pet.celebrate_together(host_action="festival_lantern", guest_action="festival_lantern", on_abort=abort)
            self.drain()
        abort.assert_called_once_with("failed")

        # Case 2: GroupCelebration constructor raises -> calls on_abort("failed") for auto, toast for preview.
        abort2 = Mock()
        pet.trigger_special_action = Mock(return_value=True)
        with patch("app.group_celebration.load_exact_action", return_value=frame), \
                patch("app.main.GroupCelebration", side_effect=RuntimeError("boom")):
            pet.celebrate_together(host_action="festival_lantern", guest_action="festival_lantern", on_abort=abort2)
            self.drain()
            abort2.assert_called_once_with("failed")

            pet._toast.reset_mock()
            pet.celebrate_together(host_action="festival_lantern", guest_action="festival_lantern", is_preview=True)
            self.drain()
            pet._toast.assert_called_once()

    def test_standby_wanted_actions_prefilters_irrelevant_scenes_and_seasons(self):
        june = datetime.date(2026, 6, 1)
        for member in MEMBER_KEYS:
            star = standby._wanted_actions_for(self.pet.sprites, member, "starfield", june)
            for forbidden in ("festival_christmas", "christmas_gift", "winter_cocoa",
                              "musical_step", "musical_swish", "musical_bow", "musical_pose",
                              "dome_concert_opening", "dome_baseball_cheer"):
                self.assertNotIn(forbidden, star, (member, forbidden))
            self.assertIn("scene_starfield", star)

            musical = standby._wanted_actions_for(self.pet.sprites, member, "bg_standby_musical_theater", june)
            self.assertEqual(musical, ["musical_step", "musical_swish", "musical_bow", "musical_pose"])

            concert = standby._wanted_actions_for(self.pet.sprites, member, "concert_stage_audience", june)
            self.assertEqual(concert, ["special_cheer_lightstick"])

            # On a festival day (e.g. 2026 Lantern Festival), concert_stage_audience includes today's festival costume.
            lantern_day = datetime.date(2026, 3, 3)
            concert_fest = standby._wanted_actions_for(self.pet.sprites, member, "concert_stage_audience", lantern_day)
            self.assertEqual(concert_fest, ["special_cheer_lightstick", "festival_lantern"])

    def test_new_year_retry_pops_timer_when_hidden_so_show_replays_even_with_festival_auto_off(self):
        pet = self.pet
        pet.root = Mock()
        pet.window = Mock()
        pet.window.winfo_exists.return_value = True
        pet.window.winfo_viewable.return_value = True
        live_timers = {}
        seq = [0]

        def fake_after(delay, fn):
            seq[0] += 1
            tok = f"ny-{seq[0]}"
            live_timers[tok] = (delay, fn)
            return tok

        pet.window.after.side_effect = fake_after
        pet.window.after_cancel.side_effect = lambda tok: live_timers.pop(tok, None)
        pet.settings = {"festival_auto_enabled": False}
        pet.runtime = {}
        pet.calendar = Mock()
        pet.calendar.clock.now.return_value = datetime.datetime(2027, 1, 1, 0, 1, 0)
        pet._ny_countdown_year = None
        pet._ny_announced_minutes = set()
        pet._ny_announced_secs = set()
        pet._new_year_celebrated = False
        pet._new_year_celebrated_year = None
        pet.new_year_clock = None
        pet.save_settings = Mock()

        # Schedule a 1500ms retry while busy, then hide pet to tray before it fires.
        pet.dragging = True
        pet._celebrate_new_year(mark_welcome=True, is_preview=False, target_year=2027)
        self.assertIn("new_year_retry", pet._loop_after)
        pet.dragging = False
        pet.window.winfo_viewable.return_value = False
        tok = pet._loop_after["new_year_retry"]
        _, retry_fn = live_timers.pop(tok)
        retry_fn()
        # Callback must pop new_year_retry even though it returned early while hidden!
        self.assertNotIn("new_year_retry", pet._loop_after)
        self.assertFalse(pet._new_year_celebrated)

        # Restore from tray -> festival_auto_enabled=False ignores _maybe_festival_welcome,
        # but the next _check_new_year_countdown tick is no longer blocked and plays New Year!
        pet.window.winfo_viewable.return_value = True
        frame = ActionFrames("festival_new_year", (Image.new("RGBA", (16, 16)),), 100, False)
        with patch("app.group_celebration.load_exact_action", return_value=frame), \
                patch("app.main.GroupCelebration", return_value=Mock(guest_scale=1.0, windows=())):
            pet._check_new_year_countdown()
            self.drain()
        self.assertTrue(pet._new_year_celebrated)
        self.assertEqual(pet._new_year_celebrated_year, 2027)

    def test_standby_update_clock_reloads_scene_actions_on_midnight_rollover(self):
        from app.standby import PandaStandbyOverlay

        overlay = object.__new__(PandaStandbyOverlay)
        overlay.running = True
        overlay._today_fixed = False
        overlay.today = datetime.date(2026, 11, 30)
        overlay.lang = "zh_TW"
        overlay.canvas = Mock()
        overlay.clock_item = 1
        overlay.date_item = 2
        overlay._later = Mock()
        overlay._load_scene_actions = Mock()

        class FakeDatetime(datetime.datetime):
            @classmethod
            def now(cls, tz=None):
                return cls(2026, 12, 1, 0, 0, 1)

        with patch.object(standby.datetime, "datetime", FakeDatetime):
            overlay.update_clock()
        self.assertEqual(overlay.today, datetime.date(2026, 12, 1))
        overlay._load_scene_actions.assert_called_once_with()

    def test_standby_midnight_dec31_to_jan1_prunes_christmas_and_loads_all_five_new_year(self):
        from app.standby import PandaStandbyOverlay, standby_action_budget

        for px in (192, 384):
            with self.subTest(display_px=px):
                lib = SpriteLibrary(RES_ROOT, px, registry=self.registry, binary_alpha=False, edge_refine=False)
                budget = standby_action_budget(px)
                per_xmas = int(budget * 0.06)  # 5 members x 3 xmas = 90% of budget (would block Jan 1 without pruning!)
                per_ny = int(budget * 0.08)    # 5 members x 1 new_year = 40% of budget (fits easily once xmas pruned)
                overlay = object.__new__(PandaStandbyOverlay)
                overlay.running = True
                overlay._today_fixed = False
                overlay.today = datetime.date(2026, 12, 31)
                overlay.scene = "starfield"
                overlay.lang = "zh_TW"
                overlay._library = lib
                overlay.win = Mock()
                overlay.canvas = Mock()
                overlay.clock_item = 1
                overlay.date_item = 2
                overlay._later = Mock()
                overlay._gen = 1
                overlay.pause_plan = {}
                overlay.p_cheer_ticks = 0
                overlay._unloadable = {m: set() for m in MEMBER_KEYS}
                overlay._action_queue = list(MEMBER_KEYS)
                overlay.pandas = []
                total_charged = 0
                for m in MEMBER_KEYS:
                    acts = {"scene_starfield": {"frames": [], "_retained_bytes": per_xmas // 2}}
                    total_charged += per_xmas // 2
                    for xact in ("festival_christmas", "christmas_gift", "winter_cocoa"):
                        acts[xact] = {"frames": [], "_retained_bytes": per_xmas}
                        total_charged += per_xmas
                    overlay.pandas.append({"key": m, "actions": acts})
                overlay._retained_scene_bytes = total_charged

                # Keep chorong's christmas_gift actively playing on tick > 0 -> must NOT be evicted mid-play.
                overlay.pause_plan = {"chorong": "christmas_gift"}
                overlay.p_cheer_ticks = 5

                reloaded = []
                overlay._load_scene_actions = lambda: reloaded.append(overlay.today)

                class Jan1Datetime(datetime.datetime):
                    @classmethod
                    def now(cls, tz=None):
                        return cls(2027, 1, 1, 0, 0, 1)

                with patch.object(standby.datetime, "datetime", Jan1Datetime):
                    overlay.update_clock()

                self.assertEqual(overlay.today, datetime.date(2027, 1, 1))
                self.assertEqual(reloaded, [datetime.date(2027, 1, 1)])
                # Active pause_plan action survived; all other stale Christmas actions pruned and refunded!
                self.assertIn("christmas_gift", overlay.pandas[0]["actions"])
                for p in overlay.pandas:
                    self.assertIn("scene_starfield", p["actions"])
                    self.assertNotIn("festival_christmas", p["actions"])
                    self.assertNotIn("winter_cocoa", p["actions"])
                    if p["key"] != "chorong":
                        self.assertNotIn("christmas_gift", p["actions"])
                self.assertLess(overlay._retained_scene_bytes, total_charged)

                # Now simulate loading festival_new_year for all 5 members under standby_action_budget(px).
                # Use fake prepared images whose w*h*8*4 == per_ny.
                side = max(1, int((per_ny // 32) ** 0.5))
                fake_frames = [SimpleNamespace(width=side, height=side) for _ in range(4)]

                def immediate_submit(key, ready, fn, *args, **kwargs):
                    member, name = args[1], args[2]
                    spec = self.registry.resolve(member, name)
                    ready((spec, (fake_frames, (0, 0))))
                    return True

                overlay._submit_sprite = immediate_submit
                overlay._action_entry = lambda l, s, prep: {"frames": prep[0], "tags": tuple(s.tags)}
                for p in overlay.pandas:
                    wanted = overlay._wanted_actions(lib, p["key"])
                    self.assertIn("festival_new_year", wanted)
                    overlay._schedule_prepared_standby_action(lib, p, "festival_new_year")
                for p in overlay.pandas:
                    self.assertIn("festival_new_year", p["actions"], (px, p["key"]))
