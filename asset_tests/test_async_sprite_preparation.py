"""The launcher uses the same async sprite path as this isolated Tk test."""
from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.action_cache import MAX_ACTION_ENTRIES, ActionFrameCache
from app.main import PandaPet, process_private_bytes
from app.sprites import MEMBER_CACHE_LIMIT, SpritePreparationWorker
from app.standby import PREPARED_IMAGES
from app.storage.settings import DEFAULT_RUNTIME, DEFAULT_SETTINGS, PersistenceService


from tests.plain_day import plain_day  # noqa: E402

_PLAIN_DAY = plain_day()


def setUpModule() -> None:
    _PLAIN_DAY.start()


def tearDownModule() -> None:
    _PLAIN_DAY.stop()


class AsyncSpritePreparationTest(unittest.TestCase):
    def test_negative_cache_has_a_count_limit(self):
        cache = ActionFrameCache(1024)
        for i in range(MAX_ACTION_ENTRIES + 30):
            cache.put(i, None)
        self.assertEqual(len(cache), MAX_ACTION_ENTRIES)
        self.assertIsNone(cache.peek(MAX_ACTION_ENTRIES + 29))

    def test_worker_keeps_only_one_result_and_drops_old_generation(self):
        from threading import Event

        entered, release, second = Event(), Event(), Event()
        worker = SpritePreparationWorker()

        def work(value, yield_fn):
            if value == "old":
                entered.set()
                release.wait(5)
            else:
                second.set()
            yield_fn()
            return value

        try:
            self.assertTrue(worker.submit(("old",), work, ("old",)))
            self.assertTrue(entered.wait(3))
            worker.discard(lambda key: key == ("old",))
            self.assertTrue(worker.submit(("new",), work, ("new",)))
            release.set()
            self.assertTrue(second.wait(3))
            deadline = time.monotonic() + 3
            result = worker.take()
            while result is None and time.monotonic() < deadline:
                time.sleep(0.005)
                result = worker.take()
            self.assertEqual(result, (("new",), "new"))
        finally:
            release.set()
            worker.request_shutdown()
            worker.join()

    def test_cold_desktop_and_standby_keep_tk_responsive(self):
        PREPARED_IMAGES.clear()
        with tempfile.TemporaryDirectory() as td, \
                patch("app.main.PandaSystemTray", return_value=MagicMock()), \
                patch("app.main.GlobalHotkeyManager", return_value=MagicMock()), \
                patch("app.main.is_workstation_locked", return_value=False), \
                patch("app.main.get_system_idle_seconds", return_value=0.0), \
                patch("app.main.PandaPet._schedule_standby_warmup"), \
                patch("app.main.PandaPet._start_desktop_warmup"), \
                patch("app.main.PandaPet._start_standby_warmup"), \
                patch("app.main.PandaPet._toast"):
            data = Path(td)
            PersistenceService(data).save(dict(DEFAULT_SETTINGS, mode="manual", manual_character="chorong"),
                                          dict(DEFAULT_RUNTIME))
            pet = PandaPet(data_dir=data, async_sprites=True, use_layered=True)
            self._beat_id = None
            try:
                self._exercise_pet(pet)
            finally:
                if self._beat_id is not None:
                    pet.root.after_cancel(self._beat_id)
                pet.close()
            self.assertFalse(pet._sprite_worker._thread.is_alive())

    def _exercise_pet(self, pet):
        heartbeat = [time.perf_counter()]

        def beat():
            heartbeat.append(time.perf_counter())
            self._beat_id = pet.root.after(15, beat)

        self._beat_id = pet.root.after(15, beat)

        def wait_for(predicate, label):
            deadline = time.monotonic() + 35
            while not predicate() and time.monotonic() < deadline:
                pet.root.update()
                time.sleep(0.008)
            self.assertTrue(predicate(), label)

        def measure(start):
            t0 = time.perf_counter()
            start()
            return 1000 * (time.perf_counter() - t0)

        wait_for(lambda: pet._display_sprites.source != "placeholder", "initial base images")
        switch = measure(lambda: pet.switch_character("bomi"))
        switch = max(switch, measure(lambda: pet.switch_character("eunji")))
        wait_for(lambda: pet._display_sprites.member == "eunji", "latest member")
        self.assertNotIn("bomi", pet.sprites._members)

        def trigger():
            self.assertTrue(pet.trigger_special_action("feed_matcha_cake"))
            self.assertNotEqual(pet.coord.action, "feed_matcha_cake")

        action = measure(trigger)
        wait_for(lambda: pet.coord.action == "feed_matcha_cake", "prepared action starts its timer")
        pet.coord.cancel(pet.coord.snapshot().active.event_id)
        cameo = measure(lambda: self.assertTrue(pet.start_cameo(manual=True, guest="bomi")))
        self.assertIsNone(pet.cameo_window)
        wait_for(lambda: pet.cameo_window is not None, "prepared cameo")
        pet._stop_cameo()

        snapshots = []
        opens = []
        for i in range(3):
            opens.append(measure(lambda: pet.open_standby_screen("starfield")))
            overlay = pet.standby_overlay
            self.assertTrue(all(not panda["walk"] for panda in overlay.pandas))
            if i != 1:
                wait_for(lambda: not overlay._base_queue, "standby parade bases")
            overlay.dismiss()
            self.assertFalse(any(key[0] == "standby" for key in pet._sprite_callbacks))
            wait_for(lambda: not pet._standby_resume_pending, "return to desktop")
            pet._reclaim_memory()
            snapshots.append((round(process_private_bytes() / (1024 * 1024), 1),
                              len(pet.root.tk.splitlist(pet.root.tk.call("image", "names"))),
                              len(pet.sprites._members)))
        gaps = [1000 * (b - a) for a, b in zip(heartbeat, heartbeat[1:])]
        print(f"\nTk sync calls ms switching/action/cameo/standby: "
              f"{switch:.1f}/{action:.1f}/{cameo:.1f}/{[round(x, 1) for x in opens]}", flush=True)
        print(f"Tk 15ms heartbeat max {max(gaps):.1f} ms, post-close private MiB/photos/member slots "
              f"{snapshots}", flush=True)
        self.assertLess(max(switch, action, cameo, *opens[1:]), 650)
        self.assertLess(opens[0], 1500)
        self.assertLess(max(gaps), 1600)
        self.assertLessEqual(max(row[2] for row in snapshots), MEMBER_CACHE_LIMIT)
        self.assertLessEqual(snapshots[-1][1], snapshots[0][1] + 4)

    def test_festival_preview_waits_for_whole_roster_before_showing_bubble(self):
        PREPARED_IMAGES.clear()
        toasts: list[tuple[str, str | None]] = []
        with tempfile.TemporaryDirectory() as td, \
                patch("app.main.PandaSystemTray", return_value=MagicMock()), \
                patch("app.main.GlobalHotkeyManager", return_value=MagicMock()), \
                patch("app.main.is_workstation_locked", return_value=False), \
                patch("app.main.get_system_idle_seconds", return_value=0.0), \
                patch("app.main.PandaPet._schedule_standby_warmup"), \
                patch("app.main.PandaPet._start_desktop_warmup"), \
                patch("app.main.PandaPet._start_standby_warmup"):
            data = Path(td)
            PersistenceService(data).save(
                dict(DEFAULT_SETTINGS, mode="manual", manual_character="hayoung"),
                dict(DEFAULT_RUNTIME),
            )
            pet = PandaPet(data_dir=data, async_sprites=True, use_layered=True)
            try:
                deadline = time.monotonic() + 20
                while pet._display_sprites.source == "placeholder" and time.monotonic() < deadline:
                    pet.root.update()
                    time.sleep(0.008)
                self.assertNotEqual(pet._display_sprites.source, "placeholder")

                def record_toast(msg, *args, **kwargs):
                    # When the bubble fires, the host must ALREADY have switched to the celebration action!
                    self.assertEqual(pet.group_celebration.members_shown, 4)
                    self.assertFalse(pet.group_celebration.loading)
                    toasts.append((pet.coord.action, pet._shown_action))

                with patch.object(pet, "_toast", side_effect=record_toast):
                    t0 = time.perf_counter()
                    pet.preview_new_year_event()
                    # Immediately after cold trigger: bubble must NOT have jumped ahead of idle pose
                    self.assertEqual(toasts, [])
                    deadline = time.monotonic() + 15
                    while not toasts and time.monotonic() < deadline:
                        pet.root.update()
                        time.sleep(0.008)
                    elapsed_ms = (time.perf_counter() - t0) * 1000.0
                self.assertEqual(len(toasts), 1)
                self.assertEqual(toasts[0][0], "festival_new_year")
                self.assertEqual(toasts[0][0], toasts[0][1])
                self.assertGreater(pet.memory_snapshot()["group_live_bytes"], 0)
                self.assertFalse(pet._celebration_photos)
                print(f"\nCold preview_new_year_event -> synced pose+bubble: {elapsed_ms:.1f} ms ({toasts[0][0]})",
                      flush=True)
                self.assertLess(elapsed_ms, 2000.0)
            finally:
                pet.close()
