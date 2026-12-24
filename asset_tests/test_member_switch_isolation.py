"""Switching members: nothing of the previous one leaks, and a failed load changes nothing."""
from __future__ import annotations

import itertools
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import app.main as main
from app.engine.contracts import ActorState, EventRequest, Priority
from app.main import MEMBER_KEYS, PandaPet
from app.storage.settings import DEFAULT_RUNTIME, DEFAULT_SETTINGS, PersistenceService


class MemberSwitchTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for target, value in (("PandaSystemTray", MagicMock()), ("GlobalHotkeyManager", MagicMock()),
                              ("is_workstation_locked", False), ("get_system_idle_seconds", 0.0)):
            self._patch(f"app.main.{target}", return_value=value)
        for name in ("_schedule_standby_warmup", "_start_desktop_warmup", "_start_standby_warmup",
                     "_maybe_festival_welcome"):
            self._patch(f"app.main.PandaPet.{name}")
        data = Path(folder.name)
        PersistenceService(data).save(
            dict(DEFAULT_SETTINGS, mode="manual", manual_character="chorong", onboarding_prompted=True),
            dict(DEFAULT_RUNTIME))
        self.pet = PandaPet(data_dir=data, async_sprites=True, use_layered=True)
        self.addCleanup(self._close)
        self.wait(lambda: self.pet._display_sprites.source != "placeholder")

    def _patch(self, target, **kw):
        patcher = patch(target, **kw)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _close(self):
        if not getattr(self.pet, "_closing", False):
            self.pet.close()

    def wait(self, predicate, seconds=15):
        deadline = time.monotonic() + seconds
        while not predicate() and time.monotonic() < deadline:
            self.pet.root.update()
            time.sleep(0.004)
        self.assertTrue(predicate())

    def go(self, member):
        self.pet.switch_character(member)
        self.wait(lambda: self.pet.char_key == member and self.pet._pending_switch is None)

    def spin(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.pet.root.update()
            time.sleep(0.004)

    def test_all_twenty_directed_switches_leak_nothing(self):
        pet = self.pet
        collected = []
        pet._collect = lambda member, _day, **found: collected.append(
            (member, found.get("action"), pet._display_sprites.member))
        for old, new in itertools.permutations(MEMBER_KEYS, 2):
            with self.subTest(old=old, new=new):
                self.go(old)
                action = pet.available_special_actions()[0]
                self.assertTrue(pet.trigger_special_action(action))
                self.wait(lambda: pet.coord.action == action)
                resumed = []
                pet._pending_action_waiters[("x", old)] = (pet._sprite_generation, lambda: resumed.append(old))
                reminder = pet.coord.submit(EventRequest("reminder.test", Priority.SYSTEM,
                                                         state=ActorState.CHEER, duration_s=0.01))
                collected.clear()
                pet._last_discovery_frame = None
                self.go(new)
                active = pet.coord.snapshot().active
                self.assertTrue(active is None or active.event_id == reminder.event_id, active)
                self.spin(0.08)
                self.assertNotEqual(pet.coord.action, action)
                self.assertEqual(pet._display_sprites.member, new)
                self.assertFalse(pet._pending_action_waiters)
                self.assertEqual(resumed, [])
                for member, found, drawn in collected:
                    self.assertEqual(member, drawn)
                    if member == new:
                        self.assertNotEqual(found, action)

    def test_failed_load_keeps_everything_and_recovers(self):
        pet = self.pet
        day = pet._last_auto_date
        before = (pet.char_key, pet.mode, dict(pet.settings))
        pet._last_auto_date = None
        with patch("app.main.prepare_member", side_effect=OSError("broken")), self.assertLogs(level="ERROR"):
            pet.switch_character("bomi", mode="auto")
            self.assertEqual(pet.char_key, "chorong")       # not committed while loading
            self.wait(lambda: pet._pending_switch is None)
        self.assertEqual((pet.char_key, pet.mode, dict(pet.settings)), before)
        self.assertIsNone(pet._last_auto_date)
        self.assertEqual(pet.coord.snapshot().member, "chorong")
        self.assertEqual(pet._display_sprites.member, "chorong")
        self.assertGreater(pet._auto_retry_at, time.monotonic())
        self.go("bomi")
        self.assertEqual(pet.settings["manual_character"], "bomi")
        pet._last_auto_date = day

    def test_latest_request_wins_and_the_current_member_cancels(self):
        pet = self.pet
        pet.switch_character("bomi")
        pet.switch_character("eunji")
        self.wait(lambda: pet.char_key == "eunji")
        self.spin(0.1)
        self.assertEqual(pet.char_key, "eunji")
        pet.switch_character("namjoo")
        pet.switch_character("eunji")
        self.spin(0.6)
        self.assertEqual(pet.char_key, "eunji")
        self.assertIsNone(pet._pending_switch)

    def test_trick_of_another_member_starts_after_she_arrives(self):
        pet = self.pet
        action = main.available_actions(pet.sprites, "bomi", main.SIGNATURE_POOL["bomi"])[0]
        self.assertTrue(pet.trigger_special_action(action, member="bomi"))
        self.assertEqual(pet.char_key, "chorong")
        self.wait(lambda: pet.coord.action == action)
        self.assertEqual(pet.char_key, "bomi")

    def test_waiting_anniversary_scene_survives_the_switch(self):
        pet = self.pet
        with patch.object(pet, "_open_anniversary_scene",
                          side_effect=lambda: setattr(pet, "anniversary_scene", MagicMock())):
            hold = pet.coord.submit(EventRequest("notify.relay", Priority.SYSTEM, duration_s=None))
            pet.coord.on_frame_boundary()
            pet.coord.submit(EventRequest(main.ANNIVERSARY_419_KIND, Priority.SYSTEM, duration_s=60,
                                          source="calendar", payload={"text": "419"}))
            pet.coord.begin_user_interaction()
            pet.coord.cancel(hold.event_id)
            pet.coord._user_kind = None           # free stage, the anniversary still queued
            self.assertIsNone(pet.coord.snapshot().active)
            pet._commit_switch("bomi", "manual")      # what runs once her images are ready
            self.assertEqual(pet.coord.snapshot().active.request.kind, main.ANNIVERSARY_419_KIND)
            self.assertIsNotNone(pet.anniversary_scene)
        pet.anniversary_scene = None

    def test_midnight_waits_for_the_menu_even_when_images_arrive_first(self):
        pet = self.pet
        pet.mode, pet._last_auto_date = "auto", None
        with patch.object(pet, "get_auto_character", return_value="hayoung"):
            pet._menu_active = True
            self.assertFalse(pet._check_auto_schedule_rollover())
            self.assertIsNone(pet._pending_switch)
            pet._menu_active = False
            pet._check_auto_schedule_rollover()
            pet._menu_active = True           # opened while she is being prepared
            self.spin(1.0)
            self.assertEqual(pet.char_key, "chorong")
            self.assertIsNone(pet._last_auto_date)
            pet._menu_active = False
            self.wait(lambda: pet.char_key == "hayoung")
        self.assertIsNotNone(pet._last_auto_date)

    def test_resize_during_a_switch_does_not_lose_it(self):
        pet = self.pet
        size = next(k for k in main.PET_SIZE_MAP if k != pet.settings.get("pet_size", "medium"))
        pet.switch_character("bomi")
        pet.set_pet_size(size)
        self.wait(lambda: pet.char_key == "bomi" and pet._display_sprites.member == "bomi")
        self.assertEqual(pet._display_sprites._pil["idle"][0].height, pet.sprites.display_px)

    def test_tk_is_not_destroyed_under_a_live_worker(self):
        pet = self.pet
        real = pet._desktop_warmup.join
        with patch.object(pet._desktop_warmup, "join", return_value=False), \
                patch.object(pet.root, "destroy") as destroy, patch.object(pet.root, "quit") as leave, \
                self.assertLogs(level="ERROR"):
            pet.close()
            destroy.assert_not_called()
            leave.assert_called_once_with()
        self.assertTrue(real())
        pet.root.destroy()

    def test_closing_does_not_hang_on_a_stuck_sprite_worker(self):
        pet = self.pet
        self.wait(lambda: not pet._sprite_callbacks)
        started, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)

        def stuck(yield_fn):
            started.set()
            release.wait(30)

        self.assertTrue(pet._sprite_worker.submit("stuck", stuck, (), urgent=True))
        self.assertTrue(started.wait(5))
        with patch.object(pet._sprite_worker.join.__func__, "__defaults__", (0.05,)), \
                patch.object(pet.root, "destroy") as destroy, patch.object(pet.root, "quit") as leave, \
                self.assertLogs(level="ERROR"):
            pet.close()                       # returns although the thread is still busy
            destroy.assert_not_called()
            leave.assert_called_once_with()
        release.set()
        self.assertTrue(pet._sprite_worker.join(5))
        pet.root.destroy()


if __name__ == "__main__":
    unittest.main()
