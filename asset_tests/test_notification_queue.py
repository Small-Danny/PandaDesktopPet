"""Windows notification relay: every toast of a poll is kept, one bubble shows them.

Run:  python -m unittest tests.test_notification_queue -v
"""
from __future__ import annotations

import gc
import contextlib
import datetime
import os
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Never touch the real work/settings.json from tests.
os.environ.setdefault("PANDA_DATA_DIR", tempfile.mkdtemp(prefix="panda_test_"))

from app.i18n import t  # noqa: E402
from app.notifications import (  # noqa: E402
    PREVIEW_LINES, RECENT_LIMIT, WindowsNotificationMonitor, drawer_entry, relay_bubble,
)

# Made-up test data only (no real notification text).
ITEMS = [
    {"id": "11", "app": "LINE", "title": "TEST-TITLE-A", "body": "line 1\nline 2"},
    {"id": "12", "app": "Teams", "title": "TEST-TITLE-B", "body": "SECRET-BODY-B"},
    {"id": "13", "app": "Outlook", "title": "TEST-TITLE-C", "body": ""},
]


def _payload(*texts: str) -> bytes:
    inner = "".join(f"<text>{x}</text>" for x in texts)
    return f"<toast><visual><binding template='ToastGeneric'>{inner}</binding></visual></toast>".encode()


class RelayBubbleTest(unittest.TestCase):
    def test_first_item_then_how_many_more(self) -> None:
        header, text = relay_bubble(ITEMS, "zh_TW", False, t)
        self.assertEqual(header, t("windows_notif_header", "zh_TW", app="LINE"))
        self.assertTrue(text.startswith("TEST-TITLE-A\nline 1\nline 2\n"))
        self.assertIn("2", text.splitlines()[-1])
        self.assertNotIn("TEST-TITLE-B", text)

    def test_single_item_has_no_more_line(self) -> None:
        self.assertEqual(relay_bubble(ITEMS[:1], "en", False, t)[1], "TEST-TITLE-A\nline 1\nline 2")

    def test_privacy_names_the_app_only(self) -> None:
        for lang in ("zh_TW", "ko", "en"):
            with self.subTest(lang=lang):
                header, text = relay_bubble(ITEMS, lang, True, t)
                self.assertIn("LINE", text)
                for secret in ("TEST-TITLE", "line 1", "SECRET-BODY"):
                    self.assertNotIn(secret, header + text)

    def test_long_body_is_cut_and_untitled_gets_a_title(self) -> None:
        body = "\n".join(f"row {i}" for i in range(9))
        text = relay_bubble([{"id": "1", "app": "X", "title": "", "body": body}], "en", False, t)[1]
        lines = text.splitlines()
        self.assertEqual(len(lines), 1 + PREVIEW_LINES + 1)
        self.assertEqual(lines[-1], "...")
        self.assertTrue(lines[0])                              # translated "new notification"

    def test_texts_exist_in_all_languages(self) -> None:
        for lang in ("zh_TW", "ko", "en"):
            text = relay_bubble([{"id": "1", "app": "X", "title": "", "body": ""}] * 2, lang, False, t)[1]
            with self.subTest(lang=lang):
                self.assertNotIn("windows_notif", text)        # never a raw key

    def test_drawer_entry(self) -> None:
        row = drawer_entry(ITEMS[0], datetime.datetime(2026, 11, 8, 9, 5, 7))
        self.assertEqual(row, {"id": "11", "time": "09:05:07", "app": "LINE",
                               "title": "TEST-TITLE-A", "body": "line 1\nline 2"})


class MonitorTest(unittest.TestCase):
    """A fake wpndatabase.db with the columns the monitor reads."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = Path(tmp.name) / "wpndatabase.db"
        with self._db() as con:
            con.execute("CREATE TABLE NotificationHandler (RecordId INTEGER, PrimaryId TEXT)")
            con.execute("CREATE TABLE Notification (Id INTEGER, Type TEXT, HandlerId INTEGER, Payload BLOB)")
            con.execute("INSERT INTO NotificationHandler VALUES (1, 'Microsoft.Teams_8wekyb3d8bbwe!App')")
            for nid in (1, 2):
                con.execute("INSERT INTO Notification VALUES (?, 'toast', 1, ?)", (nid, _payload(f"OLD-{nid}")))

    @contextlib.contextmanager
    def _db(self):
        con = sqlite3.connect(self.db)
        try:
            with con:                                  # commit
                yield con
        finally:
            con.close()                                # Windows keeps the file locked otherwise

    def _monitor(self) -> WindowsNotificationMonitor:
        mon = WindowsNotificationMonitor(str(self.db))
        mon._init_last_id()
        return mon

    def _add(self, *ids: int) -> None:
        with self._db() as con:
            for nid in ids:
                con.execute("INSERT INTO Notification VALUES (?, 'toast', 1, ?)",
                            (nid, _payload(f"TITLE-{nid}", f"BODY-{nid}")))

    def test_old_toasts_are_not_replayed_at_start(self) -> None:
        self.assertEqual(self._monitor().check_new_notifications(), [])

    def test_a_burst_is_read_in_order_and_nothing_is_dropped(self) -> None:
        mon = self._monitor()
        self._add(*range(3, 10))                                   # 7 new toasts
        first, second, third = (mon.check_new_notifications() for _ in range(3))
        self.assertEqual([n["id"] for n in first + second], [str(i) for i in range(3, 10)])
        self.assertEqual((len(first), third), (5, []))
        self.assertEqual((first[0]["app"], first[0]["title"], first[0]["body"]), ("Teams", "TITLE-3", "BODY-3"))

    def test_untitled_toast_has_an_empty_title(self) -> None:
        mon = self._monitor()
        with self._db() as con:
            con.execute("INSERT INTO Notification VALUES (3, 'toast', 1, ?)", (b"<toast/>",))
        self.assertEqual(mon.check_new_notifications()[0]["title"], "")

    def test_the_database_is_only_read(self) -> None:
        before = self.db.read_bytes()
        mon = self._monitor()
        self._add(3)
        snapshot = self.db.read_bytes()
        mon.check_new_notifications()
        self.assertEqual(self.db.read_bytes(), snapshot)
        self.assertNotEqual(before, snapshot)

    def test_tk_heartbeat_during_unlocked_and_exclusive_notification_polls(self) -> None:
        import tkinter as tk

        from app.main import PandaPet

        # Runs after root.destroy: free the dead interpreter on this thread, not on a later
        # pet's tray thread (Tcl_AsyncDelete aborts the process).
        self.addCleanup(gc.collect)
        root = tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        mon = WindowsNotificationMonitor(str(self.db))
        self.addCleanup(mon.close)
        initialized = threading.Event()
        worker_threads = []
        init_watermark = mon._init_last_id
        read_notifications = mon.check_new_notifications

        def initialize():
            init_watermark()
            initialized.set()

        def read():
            worker_threads.append(threading.get_ident())
            return read_notifications()

        main_thread = threading.get_ident()
        deliveries = []
        probe = SimpleNamespace(
            settings={"notify_relay": True}, notif_monitor=mon, window=root, _loop_after={},
            relay_notifications=lambda items: deliveries.append((threading.get_ident(), items)),
        )
        probe.tick_3s = partial(PandaPet.tick_3s, probe)

        def heartbeat_while_polling() -> float:
            timestamps = [time.perf_counter()]
            timer = None
            dispatched = False

            def dispatch_poll():
                nonlocal dispatched
                probe.tick_3s()
                dispatched = True

            def heartbeat():
                nonlocal timer
                timestamps.append(time.perf_counter())
                if dispatched and not mon._awaiting_result and len(timestamps) >= 8:
                    root.quit()
                else:
                    timer = root.after(15, heartbeat)

            timer = root.after(15, heartbeat)
            first_poll = root.after(35, dispatch_poll)
            watchdog = root.after(2500, root.quit)
            try:
                root.mainloop()
            finally:
                root.after_cancel(timer)
                root.after_cancel(first_poll)
                root.after_cancel(watchdog)
                next_poll = probe._loop_after.pop("tick_3s", None)
                if next_poll is not None:
                    root.after_cancel(next_poll)
            self.assertTrue(dispatched and not mon._awaiting_result, "notification poll did not finish")
            return 1000 * max(b - a for a, b in zip(timestamps, timestamps[1:]))

        with mock.patch.object(mon, "_init_last_id", side_effect=initialize), \
                mock.patch.object(mon, "check_new_notifications", side_effect=read):
            mon.start()
            self.assertTrue(initialized.wait(2))
            self.assertEqual(mon.last_seen_id, 2)
            self._add(*range(3, 10))
            unlocked_ms = heartbeat_while_polling()
            self.assertEqual(len(deliveries), 1)
            self.assertEqual([n["id"] for n in deliveries[0][1]], ["3", "4", "5", "6", "7"])
            self.assertEqual(deliveries[0][1][0]["body"], "BODY-3")

            with self._db() as writer:
                writer.execute("BEGIN EXCLUSIVE")
                with contextlib.closing(sqlite3.connect(self.db, timeout=0)) as other:
                    with self.assertRaisesRegex(sqlite3.OperationalError, "locked"):
                        other.execute("SELECT Id FROM Notification").fetchall()
                locked_ms = heartbeat_while_polling()
                self.assertEqual(len(deliveries), 1)
                self.assertEqual(mon.last_seen_id, 7)

            recovered_ms = heartbeat_while_polling()
            self.assertEqual(len(deliveries), 2)
            self.assertEqual([n["id"] for n in deliveries[1][1]], ["8", "9"])
            self.assertEqual(mon.last_seen_id, 9)
            self.assertEqual([thread for thread, _ in deliveries], [main_thread, main_thread])
            self.assertEqual(worker_threads, [mon._worker.ident] * 3)
            self.assertNotEqual(worker_threads[0], main_thread)
            self.assertTrue(mon._worker.daemon)
            gaps = unlocked_ms, locked_ms, recovered_ms
            print(f"\nTk after(15) max gap (unlocked / exclusive / recovered): "
                  f"{unlocked_ms:.1f} / {locked_ms:.1f} / {recovered_ms:.1f} ms", flush=True)
            self.assertLess(max(gaps), 250, f"Tk heartbeat gaps (ms): {gaps}")
            mon.close()
            self.assertFalse(mon._worker.is_alive())

    def test_close_joins_worker_during_exclusive_query(self) -> None:
        mon = WindowsNotificationMonitor(str(self.db))
        self.addCleanup(mon.close)
        initialized = threading.Event()
        entered_read = threading.Event()
        init_watermark = mon._init_last_id
        read_notifications = mon.check_new_notifications

        def initialize():
            init_watermark()
            initialized.set()

        def read():
            entered_read.set()
            return read_notifications()

        with mock.patch.object(mon, "_init_last_id", side_effect=initialize), \
                mock.patch.object(mon, "check_new_notifications", side_effect=read):
            mon.start()
            self.assertTrue(initialized.wait(2))
            with self._db() as writer:
                writer.execute("BEGIN EXCLUSIVE")
                self.assertIsNone(mon.poll())
                self.assertTrue(entered_read.wait(2))
                started = time.perf_counter()
                mon.close()
                elapsed_ms = 1000 * (time.perf_counter() - started)
                print(f"\nWorker close while SQLite is exclusively locked: {elapsed_ms:.1f} ms", flush=True)
                self.assertLess(elapsed_ms, 800)
                self.assertFalse(mon._worker.is_alive())
                self.assertEqual(mon.poll(), [])

    def test_worker_bounds_unconsumed_batches_and_closes_each_connection(self) -> None:
        mon = WindowsNotificationMonitor(str(self.db))
        self.addCleanup(mon.close)
        initialized = threading.Event()
        batch_ready = threading.Event()
        connect = sqlite3.connect
        publish = mon._results.put_nowait
        opens = closes = 0

        class Reader(sqlite3.Connection):
            def close(self):
                nonlocal closes
                super().close()
                closes += 1
                initialized.set()

        def open_database(*args, **kwargs):
            nonlocal opens
            if not kwargs.get("uri"):
                return connect(*args, **kwargs)
            con = connect(*args, **kwargs, factory=Reader)
            opens += 1
            return con

        def put_batch(items):
            publish(items)
            batch_ready.set()

        expected = list(range(3, 123))
        delivered = []
        with mock.patch.object(sqlite3, "connect", new=open_database), \
                mock.patch.object(mon._results, "put_nowait", new=put_batch):
            try:
                mon.start()
                self.assertTrue(initialized.wait(2))
                self._add(*expected)
                for batch in range(24):
                    batch_ready.clear()
                    self.assertIsNone(mon.poll())
                    self.assertTrue(batch_ready.wait(2))
                    self.assertEqual(mon._results.qsize(), 1)
                    self.assertEqual((opens, closes), (batch + 2, batch + 2))
                    if batch == 0:
                        batch_ready.clear()
                        self.assertFalse(batch_ready.wait(0.08), "worker published without a new request")
                    items = mon.poll()
                    self.assertEqual(len(items), 5)
                    delivered.extend(int(n["id"]) for n in items)
                    self.assertTrue(mon._results.empty())
                self.assertEqual(delivered, expected)
            finally:
                mon.close()


class PetRelayTest(unittest.TestCase):
    def setUp(self) -> None:
        from app.main import PandaPet
        from app.storage.settings import DEFAULT_RUNTIME, DEFAULT_SETTINGS, PersistenceService
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.store = PersistenceService(self.dir)
        self.store.save(dict(DEFAULT_SETTINGS, mode="manual", manual_character="chorong"), dict(DEFAULT_RUNTIME))
        self.pet = PandaPet(data_dir=self.dir)
        self.addCleanup(self.pet.close)
        self.shown: list = []
        patcher = mock.patch.object(self.pet, "_render_bubble", side_effect=self.shown.append)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_one_bubble_per_poll_and_every_item_in_the_drawer(self) -> None:
        with mock.patch.object(self.pet, "trigger_cheer") as cheer:
            self.pet.relay_notifications(ITEMS)
        self.assertEqual([r.kind for r in self.shown], ["notify.relay"])
        self.assertIn("TEST-TITLE-A", self.shown[0].text)
        self.assertEqual([r["id"] for r in self.pet.recent_notifications], ["11", "12", "13"])
        self.assertEqual(cheer.call_count, 1)                      # one reaction, not one per toast
        self.assertEqual(cheer.call_args.kwargs["kind"], "notify.relay")

    def test_drawer_keeps_the_latest_twenty_in_ram(self) -> None:
        for i in range(RECENT_LIMIT + 5):
            self.pet.relay_notifications([{"id": str(i), "app": "A", "title": f"T{i}", "body": ""}])
        ids = [r["id"] for r in self.pet.recent_notifications]
        self.assertEqual(ids, [str(i) for i in range(5, RECENT_LIMIT + 5)])
        self.assertNotIn("recent_notifications", self.store.load()[0])        # never saved
        self.pet.clear_recent_notifications()
        self.assertEqual(len(self.pet.recent_notifications), 0)

    def test_privacy_mode_hides_title_and_body_and_is_saved(self) -> None:
        self.pet.toggle_notify_privacy()
        self.assertIs(self.store.load()[0]["notify_privacy_mode"], True)
        self.shown.clear()
        self.pet.speech.clear()                       # the "privacy on" toast is gone
        self.pet.relay_notifications(ITEMS[1:2])
        bubble = self.shown[-1]
        self.assertNotIn("TEST-TITLE-B", bubble.text + bubble.header)
        self.assertNotIn("SECRET-BODY-B", bubble.text + bubble.header)
        self.assertIn("Teams", bubble.text)
        self.assertEqual(self.pet.recent_notifications[-1]["title"], "TEST-TITLE-B")   # RAM drawer keeps it
        self.pet.toggle_notify_privacy()
        self.assertIs(self.store.load()[0]["notify_privacy_mode"], False)

    def test_relay_uses_reloaded_style_and_quotes_use_standard(self) -> None:
        from app.main import PandaPet

        pet = self.pet
        self.assertEqual(pet.settings_state()["notify_bubble_style"], "banner")
        for style, privacy in (("banner", False), ("sticky", True), ("standard", False)):
            with self.subTest(style=style), mock.patch.object(pet, "trigger_cheer"):
                self.assertTrue(pet.apply_setting("notify_bubble_style", style))
                pet.settings, _ = pet.load_settings()
                self.assertEqual(pet.settings_state()["notify_bubble_style"], style)
                pet.settings["notify_privacy_mode"] = privacy
                pet.speech.clear()
                pet.relay_notifications(ITEMS[:1])
                request = self.shown[-1]
                self.assertEqual(request.kind, "notify.relay")
                PandaPet._render_bubble(pet, request)
                bubble = pet.active_bubble
                self.assertEqual(bubble.notify_style, style)
                self.assertEqual(bubble.notify_tag, t("notify_sticky_tag", pet.lang))
                if privacy:
                    self.assertNotIn("\n", bubble.message)
                    self.assertNotIn(ITEMS[0]["title"], bubble.message)
                    self.assertNotIn(ITEMS[0]["body"], bubble.message)
                pet.speech.clear()
                pet._toast("Quote", kind="quote")
                PandaPet._render_bubble(pet, self.shown[-1])
                self.assertEqual(pet.active_bubble.notify_style, "standard")

    def test_relay_off_does_not_poll(self) -> None:
        self.pet.settings["notify_relay"] = False
        with mock.patch.object(self.pet.notif_monitor, "poll") as check, \
                mock.patch.object(self.pet.window, "after", return_value=self.pet._loop_after["tick_3s"]):
            self.pet.tick_3s()
        check.assert_not_called()

    def test_relay_on_shows_what_the_poll_returned(self) -> None:
        with mock.patch.object(self.pet.notif_monitor, "poll", side_effect=[None, ITEMS[:2]]) as poll, \
                mock.patch.object(self.pet.window, "after") as after:
            # Keep the genuine timer id for close. This test drives the ticks directly.
            after.return_value = self.pet._loop_after["tick_3s"]
            self.pet.tick_3s()
            after.assert_called_with(50, self.pet.tick_3s)
            self.assertFalse(self.shown)
            self.pet.settings["notify_relay"] = False
            self.pet.tick_3s()
            self.assertEqual(poll.call_count, 1)
            self.assertFalse(self.shown)
            self.pet.settings["notify_relay"] = True
            self.pet.tick_3s()
        self.assertEqual(len(self.pet.recent_notifications), 2)
        self.assertEqual(len(self.shown), 1)


if __name__ == "__main__":
    unittest.main()
