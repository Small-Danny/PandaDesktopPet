"""The pet must start on every special day, and dress up when a festival begins while it is running.

v1.0.3 crashed in __init__ on 2026-12-24: the festival check queued a sprite job too early.
"""
from __future__ import annotations

import datetime as dt
import logging
import tempfile
import time
import types
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.daily_actions import festival_on
from app.main import PandaPet
from app.storage.settings import DEFAULT_RUNTIME, DEFAULT_SETTINGS, PersistenceService

FESTIVALS = {"new_year": dt.date(2027, 1, 1), "lunar_ny": dt.date(2027, 2, 6), "lantern": dt.date(2027, 2, 20),
             "mid_autumn": dt.date(2027, 9, 15), "christmas": dt.date(2027, 12, 24)}


class FakeDay:
    """Every clock the pet reads says ``now``; durations stay real."""

    def __init__(self, now: dt.datetime) -> None:
        self.now = now
        fake = self

        class Date(dt.date):
            @classmethod
            def today(cls):
                return fake.now.date()

        class DateTime(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return fake.now

        self.module = types.SimpleNamespace(date=Date, datetime=DateTime, timedelta=dt.timedelta, time=dt.time)


class Errors(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.ERROR)
        self.found: list[str] = []

    def emit(self, record) -> None:
        self.found.append(self.format(record))


def start(stack: ExitStack, now: dt.datetime, member: str = "chorong", welcome: bool = False):
    """A pet as the EXE runs it, on ``now``. Returns (pet, day, errors); closing the stack closes it."""
    day, errors = FakeDay(now), Errors()
    data = Path(stack.enter_context(tempfile.TemporaryDirectory(ignore_cleanup_errors=True)))
    for name in ("PandaSystemTray", "GlobalHotkeyManager", "WindowsNotificationMonitor"):
        monitor = MagicMock()
        monitor.poll.return_value = []
        stack.enter_context(patch(f"app.main.{name}", return_value=monitor))
    stack.enter_context(patch("app.main.is_workstation_locked", return_value=False))
    stack.enter_context(patch("app.main.get_system_idle_seconds", return_value=0.0))
    stack.enter_context(patch("app.main.PandaPet._start_desktop_warmup"))
    stack.enter_context(patch("app.main.PandaPet._start_standby_warmup"))
    if not welcome:
        stack.enter_context(patch("app.main.PandaPet._maybe_festival_welcome"))
    stack.enter_context(patch("app.main.datetime", day.module))
    stack.enter_context(patch("app.engine.contracts.SystemClock.now", lambda _self: day.now))
    logging.getLogger().addHandler(errors)
    stack.callback(logging.getLogger().removeHandler, errors)
    PersistenceService(data).save(
        dict(DEFAULT_SETTINGS, mode="manual", manual_character=member, onboarding_prompted=True), dict(DEFAULT_RUNTIME))
    queue = PandaPet._queue_sprite_job

    def checked_queue(self, *args, **kwargs):
        # current_pil_frame() swallows errors, so a job queued too early must be recorded here.
        errors.found.extend(f"sprite job queued before {name} exists"
                            for name in ("_loop_after", "_after_widgets") if not hasattr(self, name))
        return queue(self, *args, **kwargs)

    stack.enter_context(patch("app.main.PandaPet._queue_sprite_job", checked_queue))
    pet = PandaPet(data_dir=data, async_sprites=True, use_layered=True)
    stack.callback(pet.close)
    pet.root.report_callback_exception = lambda kind, value, _tb: errors.found.append(f"{kind.__name__}: {value}")
    return pet, day, errors


def pump(pet, seconds: float, until=lambda: False) -> bool:
    end = time.monotonic() + seconds
    while time.monotonic() < end and not until():
        pet.root.update()
        time.sleep(0.004)
    return until()


class FestivalStartupTest(unittest.TestCase):
    def ready(self, pet, action) -> None:
        self.assertTrue(pump(pet, 15, lambda: pet._display_sprites.source != "placeholder"
                             and pet._visual_action() == action), (pet._display_sprites.source, pet._visual_action()))
        self.assertIsNotNone(pet.current_frame())

    def test_starts_in_costume_on_every_festival(self) -> None:
        for key, date in FESTIVALS.items():
            with self.subTest(festival=key), ExitStack() as stack:
                self.assertEqual(festival_on(date).key, key)
                pet, _day, errors = start(stack, dt.datetime.combine(date, dt.time(10, 20)))
                self.ready(pet, festival_on(date).action)
                self.assertEqual(errors.found, [])

    def test_starts_on_the_group_anniversary(self) -> None:
        with ExitStack() as stack:
            pet, _day, errors = start(stack, dt.datetime(2027, 4, 19, 10, 20))
            self.assertTrue(pump(pet, 15, lambda: pet.anniversary_scene is not None))
            self.assertNotEqual(pet._display_sprites.source, "placeholder")
            self.assertEqual(errors.found, [])

    def test_already_running_changes_at_midnight_and_back(self) -> None:
        with ExitStack() as stack:
            pet, day, errors = start(stack, dt.datetime(2026, 12, 30, 23, 59, 50))
            self.ready(pet, None)
            for key, date in FESTIVALS.items():
                with self.subTest(festival=key):
                    action = festival_on(date).action
                    day.now = dt.datetime.combine(date, dt.time(0, 0, 5))
                    pet.poll_calendar()
                    self.assertTrue(pump(pet, 15, lambda: pet._active_festival_costume() == action))
                    after = date
                    while festival_on(after) is not None:
                        after += dt.timedelta(days=1)
                    day.now = dt.datetime.combine(after, dt.time(0, 0, 5))
                    pet.poll_calendar()
                    self.assertTrue(pump(pet, 15, lambda: pet._active_festival_costume() is None
                                         and not str(pet._visual_action() or "").startswith("festival_")))
            self.assertEqual(errors.found, [])


if __name__ == "__main__":
    unittest.main()
