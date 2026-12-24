"""Offline unit tests for app.official_mv_links (zero network calls)."""
import unittest
from unittest.mock import patch

from app.apink_catalog import RELEASES
from app.official_mv_links import (
    OFFICIAL_CHANNEL_URL,
    OFFICIAL_MV_LINKS,
    is_allowed_youtube_url,
    is_valid_video_id,
    lookup_official_mv,
    official_watch_url,
    open_official_youtube,
)


class OfficialMvLinksTest(unittest.TestCase):
    def test_all_curated_entries_have_valid_ids_and_match_apink_catalog(self):
        catalog_keys = {(r.date, r.title) for r in RELEASES}
        self.assertGreaterEqual(len(OFFICIAL_MV_LINKS), 15)
        seen_ids = set()
        for (date_str, title), meta in OFFICIAL_MV_LINKS.items():
            self.assertIn((date_str, title), catalog_keys, f"Unknown catalog key: {(date_str, title)}")
            vid = meta["video_id"]
            self.assertTrue(is_valid_video_id(vid), f"Invalid video ID for {(date_str, title)}: {vid!r}")
            self.assertNotIn(vid, seen_ids, f"Duplicate video ID: {vid}")
            seen_ids.add(vid)
            self.assertTrue(meta["label"].strip())
            self.assertTrue(meta["channel"].strip())
            info = lookup_official_mv(date_str, title)
            self.assertIsNotNone(info)
            self.assertEqual(info["video_id"], vid)
            self.assertEqual(info["url"], f"https://www.youtube.com/watch?v={vid}")
            self.assertTrue(is_allowed_youtube_url(info["url"]))

    def test_video_id_and_watch_url_validation(self):
        self.assertTrue(is_valid_video_id("n3XJQtJWKJM"))
        self.assertTrue(is_valid_video_id("q-67jToInT0"))
        self.assertTrue(is_valid_video_id("fS9xABgSk_g"))
        for bad in ("", "short", "waytoolong12", "n3XJQtJWKJM\n", "n3XJQtJWKJ!", "n3XJQtJWKJ ", None, 12345678901):
            self.assertFalse(is_valid_video_id(bad), f"Should reject {bad!r}")
            self.assertIsNone(official_watch_url(bad))
        self.assertEqual(official_watch_url("n3XJQtJWKJM"), "https://www.youtube.com/watch?v=n3XJQtJWKJM")

    def test_lookup_returns_fresh_dict_and_none_for_unknown(self):
        hit = lookup_official_mv("2013-07-05", "Secret Garden")
        self.assertIsNotNone(hit)
        self.assertEqual(hit["video_id"], "n3XJQtJWKJM")
        # Mutating returned dict must not affect module table
        hit["video_id"] = "tampered"
        again = lookup_official_mv("2013-07-05", "secret garden", track="NoNoNo")
        self.assertEqual(again["video_id"], "n3XJQtJWKJM")
        self.assertIsNone(lookup_official_mv("2099-01-01", "Nonexistent Album"))
        self.assertIsNone(lookup_official_mv(None, "Secret Garden"))  # type: ignore[arg-type]

    def test_is_allowed_youtube_url_strict_allowlist(self):
        self.assertTrue(is_allowed_youtube_url(OFFICIAL_CHANNEL_URL))
        self.assertTrue(is_allowed_youtube_url("https://www.youtube.com/watch?v=n3XJQtJWKJM"))
        disallowed = [
            "",
            "http://www.youtube.com/watch?v=n3XJQtJWKJM",
            "https://youtube.com/watch?v=n3XJQtJWKJM",
            "https://youtu.be/n3XJQtJWKJM",
            "https://www.youtube.com/watch?v=n3XJQtJWKJM&list=PL123",
            "https://www.youtube.com/watch?v=short",
            "https://www.youtube.com/watch?v=n3XJQtJWKJM\n",
            "https://www.youtube.com/channel/UCotherchannelid123456",
            "https://evil.example.com/watch?v=n3XJQtJWKJM",
            "javascript:alert(1)",
            "file:///C:/Windows/win.ini",
            None,
        ]
        for url in disallowed:
            self.assertFalse(is_allowed_youtube_url(url), f"Should reject URL: {url!r}")

    def test_open_official_youtube_only_opens_allowed_urls(self):
        with patch("app.official_mv_links.webbrowser.open_new_tab", return_value=True) as mock_open:
            self.assertTrue(open_official_youtube(OFFICIAL_CHANNEL_URL))
            mock_open.assert_called_once_with(OFFICIAL_CHANNEL_URL)
            mock_open.reset_mock()

            watch = official_watch_url("y2os26sMjOg")
            self.assertTrue(open_official_youtube(watch))
            mock_open.assert_called_once_with(watch)
            mock_open.reset_mock()

            self.assertFalse(open_official_youtube("https://evil.example.com/"))
            self.assertFalse(open_official_youtube("https://www.youtube.com/watch?v=bad"))
            mock_open.assert_not_called()

        with patch("app.official_mv_links.webbrowser.open_new_tab", side_effect=OSError("no browser")):
            self.assertFalse(open_official_youtube(OFFICIAL_CHANNEL_URL))


if __name__ == "__main__":
    unittest.main()
