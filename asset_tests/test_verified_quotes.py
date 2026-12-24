"""test_verified_quotes.py — the old unsourced quotes stay retired; MEMBER_SAID rows need an internal source."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.personalities import (  # noqa: E402
    VERIFIED_QUOTES,
    WARM_QUOTES,
    get_random_chat_quote,
    get_random_verified_quote,
    get_said_badge,
    quote_badge,
)
from tools.runtime_manifest import RUNTIME_FILES, runtime_files  # noqa: E402

MEMBERS = ["chorong", "bomi", "eunji", "namjoo", "hayoung"]


class TestVerifiedQuotesRetired(unittest.TestCase):
    def test_no_attributed_quotes_are_loaded(self):
        self.assertEqual(VERIFIED_QUOTES, {})
        for m in MEMBERS:
            for lang in ["zh_TW", "ko", "en"]:
                self.assertIsNone(get_random_verified_quote(m, lang=lang))

    def test_runtime_rows_carry_no_source(self):
        for m in MEMBERS:
            self.assertTrue(WARM_QUOTES[m])
            for q in WARM_QUOTES[m]:
                said = str(q.get("quote_id", "")).startswith("said.")
                self.assertEqual(q.get("quote_category"), "MEMBER_SAID" if said else "COMPANION_LINE")
                self.assertFalse([k for k in q if "source" in k or "speaker" in k])
                self.assertNotIn("verification_status", q)
                self.assertNotIn("source", q)

    def test_said_lines_match_the_internal_source_ledger(self):
        ledger = ROOT / "work" / "member_said_sources.json"
        self.assertNotIn("work/member_said_sources.json", runtime_files(ROOT))
        if not ledger.exists():
            self.skipTest("internal ledger is not exported")
        rows = {r["id"]: r for r in json.loads(ledger.read_text(encoding="utf-8"))}
        shipped = {q["quote_id"]: (m, q) for m in MEMBERS for q in WARM_QUOTES[m]
                   if q["quote_category"] == "MEMBER_SAID"}
        self.assertEqual(set(shipped), set(rows))
        for key, (member, q) in shipped.items():
            row = rows[key]
            self.assertEqual((member, q["ko"], q["zh"], q["en"]), (row["member"], row["ko"], row["zh"], row["en"]))
            self.assertTrue(row["source_ref"].startswith("http"))
            if not row["ko_exact_match"]:  # Korean is ours, from official English subtitles
                self.assertEqual(row["ko_origin"], "translated_from_official_en")
                self.assertTrue(row["source_en"] and row["source_en_exact_match"])

    def test_said_badge_only_marks_said_lines(self):
        for lang in ("zh_TW", "ko", "en"):
            self.assertEqual(quote_badge("said.bomi.01", "x", lang), get_said_badge(lang))
            self.assertEqual(quote_badge("zh-abc", "x", lang), "x")
            self.assertEqual(quote_badge("", "x", lang), "x")

    def test_package_does_not_carry_the_unverified_quote_file(self):
        self.assertNotIn("work/quotes_verified.json", RUNTIME_FILES)
        files = runtime_files(ROOT)
        self.assertIn("work/quotes.json", files)
        self.assertFalse([f for f in files if "quotes_verified" in f])
        shipped = (ROOT / "work" / "quotes.json").read_text(encoding="utf-8")
        for marker in ("SOURCE_NAMED_PENDING_URL", "VERIFIED_QUOTE"):
            self.assertNotIn(marker, shipped)

    def test_chat_quote_integration(self):
        for m in MEMBERS:
            for lang in ["zh_TW", "ko", "en"]:
                badge, quote = get_random_chat_quote(m, lang=lang)
                self.assertTrue(len(badge) > 0)
                self.assertTrue(len(quote) > 0)


if __name__ == "__main__":
    unittest.main()
