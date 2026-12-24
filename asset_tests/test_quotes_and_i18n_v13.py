"""tests/test_quotes_and_i18n_v13.py — Verification of Module L & Q (DEF-L01 / DEF-Q01).

Run:  python -m unittest tests.test_quotes_and_i18n_v13 -v
Release: python -B -X utf8 -m tests.test_quotes_and_i18n_v13 --release
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.i18n import LOCALES  # noqa: E402
from app.engine.progression import quote_catalog  # noqa: E402
from app.personalities import (  # noqa: E402
    get_companion_line_badge,
    get_member_badge,
    get_random_chat_quote,
    get_random_verified_quote,
    get_random_warm_quote,
    get_said_badge,
    hobby_quote_rows,
    member_quote_catalog,
)

MEMBER_KEYS = ("chorong", "bomi", "eunji", "namjoo", "hayoung")
# 50 original lines each, plus the retired attributed quotes rewritten as companion lines (plus user additions).
V13_MINIMUM = {"chorong": 62, "bomi": 61, "eunji": 64, "namjoo": 61, "hayoung": 61}


class QuotesAndI18nV13Test(unittest.TestCase):
    check_release = False

    def assert_preserved(self, rows, released, retired=(), *, release=False):
        """Append new IDs to quote_ids.json at release. Retire explicitly, never erase."""
        active = set(quote_catalog(rows, "zh_TW"))
        self.assertEqual(len(released), len(set(released)), "duplicate baseline ID")
        self.assertLessEqual(set(retired), set(released))
        self.assertFalse(active.intersection(retired), "remove reinstated IDs from retired")
        missing = set(released).difference(active, retired)
        self.assertFalse(missing, f"Restore these quote_id values on edited lines or retire them: {sorted(missing)}")
        if release:
            new = sorted(active.difference(released))
            self.assertFalse(new, f"Append these new IDs to tests/quote_ids.json before release: {json.dumps(new)}")

    def test_edited_line_requires_original_id_or_explicit_retirement(self):
        row = {"zh": "一起走"}
        key = next(iter(quote_catalog([row], "zh_TW")))
        edited = {"zh": "一起走～"}
        with self.assertRaisesRegex(AssertionError, key):
            self.assert_preserved([edited], [key])
        expanded = [dict(edited, quote_id=key), {"zh": "新語錄"}]
        self.assert_preserved(expanded, [key])
        with self.assertRaisesRegex(AssertionError, "Append these new IDs"):
            self.assert_preserved(expanded, [key], release=True)
        self.assert_preserved(expanded, list(quote_catalog(expanded, "zh_TW")), release=True)
        self.assert_preserved([], [key], [key])

    def test_english_new_year_preview_menu_label(self) -> None:
        self.assertEqual(LOCALES["en"]["preview_event_newyearseve"],
                         "🎆 New Year Countdown & Group Cheer")

    def test_quotes_json_includes_v13_and_accepts_new_companion_lines(self) -> None:
        data = json.loads((ROOT / "work" / "quotes.json").read_text(encoding="utf-8"))
        ledger = json.loads(Path(__file__).with_name("quote_ids.json").read_text(encoding="utf-8"))
        self.assertEqual(set(data), set(MEMBER_KEYS))
        self.assertEqual(set(ledger["released"]), set(data))
        self.assertLessEqual(set(ledger["retired"]), set(data))
        for member in MEMBER_KEYS:
            with self.subTest(member=member):
                released = ledger["released"][member]
                hobby_rows = hobby_quote_rows(member)
                full_rows = [*data[member], *hobby_rows]
                self.assertEqual(len(hobby_rows), 5)
                self.assertGreaterEqual(len(released), V13_MINIMUM[member] + len(hobby_rows))
                self.assert_preserved(full_rows, released, ledger["retired"].get(member, []),
                                      release=self.check_release)
                self.assertEqual(len(quote_catalog(data[member], "zh_TW")), len(data[member]))
                self.assertEqual(len(member_quote_catalog(member, "zh_TW")), len(full_rows))
        entries = [item for member in MEMBER_KEYS for item in data[member]]
        self.assertTrue(any("truly magical and deeply moving" in item["en"] for item in entries))
        self.assertFalse(any("trulymagical" in item["en"] for item in entries))
        self.assertTrue(any("希望自己成為被需要的人" in item["zh"] and "不會讓你後悔喜歡上我" in item["zh"] for item in data["eunji"]))
        for item in entries:
            self.assertEqual(set(item) - {"quote_id"}, {"zh", "ko", "en", "quote_category"})
            if "quote_id" in item:
                self.assertIsInstance(item["quote_id"], str)
                self.assertTrue(item["quote_id"].strip())
            said = item.get("quote_id", "").startswith("said.")
            self.assertEqual(item["quote_category"], "MEMBER_SAID" if said else "COMPANION_LINE")
            for lang in ("zh", "ko", "en"):
                self.assertTrue(item[lang].strip())
        for lang in ("zh", "ko", "en"):
            texts = [item[lang] for item in entries]
            self.assertEqual(len(texts), len(set(texts)), f"duplicate {lang} line")

    def test_chat_quotes_only_use_companion_or_hobby_badges(self) -> None:
        for member in MEMBER_KEYS:
            for lang in ("zh_TW", "ko", "en"):
                self.assertIsNone(get_random_verified_quote(member, lang))
                self.assertTrue(get_random_warm_quote(member, lang))
                allowed = {get_companion_line_badge(lang), get_member_badge(member, lang), get_said_badge(lang)}
                for _ in range(30):
                    badge, quote = get_random_chat_quote(member, lang)
                    self.assertIn(badge, allowed)
                    self.assertTrue(quote)
                    self.assertNotIn("🎙", badge)

    def test_i18n_locales_have_identical_keys(self) -> None:
        zh_keys = set(LOCALES["zh_TW"].keys())
        ko_keys = set(LOCALES["ko"].keys())
        en_keys = set(LOCALES["en"].keys())
        self.assertEqual(zh_keys, ko_keys)
        self.assertEqual(zh_keys, en_keys)


if __name__ == "__main__":
    if "--release" in sys.argv:
        sys.argv.remove("--release")
        QuotesAndI18nV13Test.check_release = True
    unittest.main()
