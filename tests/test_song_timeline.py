"""Offline contracts for the release index and the collection panel."""
import re
import unittest

from app.apink_catalog import RELEASES, MemberCredits, _WRITING
from app.song_timeline import (
    DATES, ITEMS, ITEM_TOPICS, TOPICS, TOPIC_IDS, credit_labels, matching, track_title,
)


def release(day):
    return ITEMS[DATES.index(day)]


class SongTimelineTest(unittest.TestCase):
    def test_bnn_releases_and_related_appearances(self):
        ids = matching(topic="BnN")
        self.assertEqual([(DATES[i], ITEMS[i].tracks[0]) for i in ids], [
            ("2014-06-27", "마이달링 (My Darling)"),
            ("2015-10-21", "잊었니"),
            ("2017-08-14", "I Pray 4 You"),
            ("2018-11-05", "좋겠다 (Wish You Are)"),
            ("2019-02-14", "이상해 (Strange)"),
        ])
        for q in ("Apink BnN", "尹普美", "金南珠", "윤보미", "김남주", "비앤엔"):
            self.assertEqual(matching(query=q, topic="BnN"), ids)
        self.assertEqual(matching("2014", "My Darling", "BnN"), ids[:1])
        self.assertEqual(matching("2015", "Have You Forgotten", "BnN"), ids[1:2])
        related = set(matching(query="BnN")) - set(ids)
        self.assertEqual({ITEMS[i].title for i in related}, {"Pink LUV", "Dear", "Merry Summer · Summer 11"})

    def test_group_albums_include_singles_and_keep_anniversaries(self):
        group = matching(topic="apink_albums")
        self.assertEqual([ITEMS[i] for i in group], [r for r in RELEASES if r.credit in ("KR", "JP")])
        for day in ("2011-04-19", "2014-10-22", "2016-12-15", "2017-12-27", "2026-01-05"):
            self.assertIn(DATES.index(day), group)
        for day in ("2011-08-03", "2014-06-27", "2016-04-18", "2022-07-12", "2026-12-01"):
            self.assertNotIn(DATES.index(day), group)
        self.assertEqual(matching("2018", "奇蹟般的故事", "apink_albums"), matching("2018", topic="419"))
        self.assertNotIn(DATES.index("2020-04-19"), group)
        self.assertEqual(TOPIC_IDS[DATES.index("2018-04-19")], "419")
        self.assertEqual(len(ITEM_TOPICS), len(DATES))
        for topic in ("apink_albums", "BnN"):
            for label in TOPICS[topic].values():
                self.assertEqual(matching(query=label), matching(topic=topic))

    def test_credits_resolve_to_the_named_edition_and_track(self):
        by_key = {r.story_key or r.date: r for r in RELEASES}
        for key, annotations in _WRITING.items():
            item = by_key[key]
            self.assertLessEqual(annotations.keys(), set(item.tracks))
            for track, credits in zip(item.tracks, item.track_credits, strict=True):
                self.assertEqual(credits, annotations.get(track, MemberCredits()))
                if "Inst." in track:
                    self.assertFalse(credits.lyricists)
                for lang in ("zh_TW", "ko", "en"):
                    self.assertEqual(len(credit_labels(credits, lang)),
                                     len(credits.lyricists) + len(credits.composers))
        self.assertEqual(release("2012-04-19").track_credits[0], release("2012-05-09").track_credits[3])
        self.assertEqual(release("2014-03-31").member_credits, MemberCredits(("Chorong",)))
        self.assertEqual(release("2016-12-15").track_credits[7].lyricists, ("Bomi", "Namjoo"))
        self.assertEqual(release("2018-10-17").track_credits[0], MemberCredits(composers=("Eunji",)))
        self.assertEqual(release("2022-04-19").track_credits[0].lyricists,
                         ("Chorong", "Bomi", "Eunji", "Namjoo", "Hayoung"))
        self.assertEqual(release("2026-12-01").track_credits[1], MemberCredits(("Chorong",)))
        for day in ("2019-10-07", "2019-10-14"):
            self.assertEqual(release(day).track_credits, (MemberCredits(("Eunji",), ("Eunji",)),))

    def test_lyricist_and_composer_tags_and_search(self):
        miracle, instrumental = release("2018-04-19").track_credits
        self.assertEqual(credit_labels(miracle, "zh_TW"), ("朴初瓏 · 作詞", "鄭恩地 · 作曲"))
        self.assertEqual(credit_labels(miracle, "ko"), ("박초롱 · 작사", "정은지 · 작곡"))
        self.assertEqual(credit_labels(miracle, "en"), ("Chorong · Lyrics", "Eunji · Music"))
        self.assertEqual(credit_labels(instrumental, "zh_TW"), ())
        for query in ("初瓏作詞", "朴初瓏作詞", "박초롱 작사", "Eunji Music"):
            self.assertEqual(matching("2018", query, "419"), [DATES.index("2018-04-19")])
        self.assertFalse(matching("2018", "初瓏作曲", "419"))
        self.assertEqual(release("2015-04-19").track_credits[0], MemberCredits(("Eunji",), ("Eunji",)))

    def test_localized_titles_preserve_catalogue_text_and_search(self):
        for r in RELEASES:
            for raw in r.tracks:
                for lang in ("ko", "en"):
                    self.assertEqual(track_title(raw, lang), raw)
                localized = track_title(raw, "zh_TW")
                self.assertIn(r, [ITEMS[i] for i in matching(query=localized)])
                if re.search("[가-힣]", raw.split(" · ")[0]):
                    self.assertTrue(localized.startswith(raw + "（"), raw)
                    self.assertIn(r, [ITEMS[i] for i in matching(query=localized[len(raw):])])
                else:
                    self.assertEqual(localized, raw)
        for raw in ("NoNoNo", "Mr. Chu", "LUV", "Wait Me There"):
            self.assertEqual(track_title(raw, "zh_TW"), raw)
        self.assertEqual(track_title("몰라요 (I Don't Know)", "zh_TW"), "몰라요 (I Don't Know)（我不知道）")
        self.assertIn(DATES.index("2018-07-02"), matching(query="一點都沒有"))
        self.assertIn(DATES.index("2019-01-07"), matching(query="嗯嗯"))
        self.assertEqual([ITEMS[i].title for i in matching("2013", "2013-12-03")
                          if i in matching(query="迷你")], ["Skoolooks · Apink × B.A.P"])


if __name__ == "__main__":
    unittest.main()
