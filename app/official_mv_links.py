"""Curated official Apink YouTube MV lookup and safe browser opener.

All 11-character video IDs in this module were verified offline against
YouTube's official oEmbed metadata (Apink official channel or 1theK official
distributor uploads). No network requests or API keys are used at runtime;
unmapped releases return None so callers can fall back to OFFICIAL_CHANNEL_URL.
"""
from __future__ import annotations

import re
from types import MappingProxyType
from typing import Mapping
import webbrowser

OFFICIAL_CHANNEL_URL = "https://www.youtube.com/channel/UCmW1Pq56lA-k-GWpX1z8WPg"

_VIDEO_ID_RE = re.compile(r"\A[A-Za-z0-9_-]{11}\Z")
_WATCH_URL_RE = re.compile(r"\Ahttps://www\.youtube\.com/watch\?v=([A-Za-z0-9_-]{11})\Z")


def _entry(video_id: str, label: str, channel: str) -> Mapping[str, str]:
    return MappingProxyType({
        "video_id": video_id,
        "label": label,
        "channel": channel,
    })


# Keyed by (release.date, release.title) from app.apink_catalog.RELEASES.
# Every video_id below was verified via YouTube oEmbed on 2026-12-21.
OFFICIAL_MV_LINKS: Mapping[tuple[str, str], Mapping[str, str]] = MappingProxyType({
    ("2011-04-19", "Seven Springs of Apink"): _entry(
        "zI6MvzIZ3CA", "I Don't Know (몰라요)", "1theK (원더케이)",
    ),
    ("2011-11-22", "Snow Pink"): _entry(
        "dA9niwM2r9Q", "MY MY", "1theK (원더케이)",
    ),
    ("2012-05-09", "Une Année"): _entry(
        "q-67jToInT0", "HUSH", "Apink (에이핑크)",
    ),
    ("2013-07-05", "Secret Garden"): _entry(
        "n3XJQtJWKJM", "NoNoNo", "Apink (에이핑크)",
    ),
    ("2014-03-31", "Pink Blossom"): _entry(
        "fS9xABgSk_g", "Mr. Chu", "Apink (에이핑크)",
    ),
    ("2014-11-24", "Pink LUV"): _entry(
        "dME1pCQQZQM", "LUV", "Apink (에이핑크)",
    ),
    ("2015-07-16", "Pink Memory"): _entry(
        "akoSG0kRcXw", "Remember", "Apink (에이핑크)",
    ),
    ("2016-04-18", "Dream"): _entry(
        "nzDO6tAB6ng", "Hopefully Sky (하늘바라기)", "1theK (원더케이)",
    ),
    ("2016-09-26", "Pink Revolution"): _entry(
        "kCSFdRf0210", "Only One (내가 설렐 수 있게)", "1theK (원더케이)",
    ),
    ("2017-06-26", "Pink Up"): _entry(
        "Ae1m5tlTiyc", "FIVE", "Apink (에이핑크)",
    ),
    ("2018-07-02", "One & Six"): _entry(
        "F4oHuML9U2A", "I'm so sick (1도 없어)", "1theK (원더케이)",
    ),
    ("2019-01-07", "Percent"): _entry(
        "499YUeNoYVE", "%% (Eung Eung / 응응)", "1theK (원더케이)",
    ),
    ("2019-08-21", "OH!"): _entry(
        "xpDlghQYvoo", "Don't Make Me Laugh", "1theK (원더케이)",
    ),
    ("2020-04-13", "LOOK"): _entry(
        "mrP_cpcuNEc", "Dumhdurum (덤더럼)", "1theK (원더케이)",
    ),
    ("2020-09-07", "Bird"): _entry(
        "u80NOL0TEqQ", "Bird", "1theK (원더케이)",
    ),
    ("2022-02-14", "HORN"): _entry(
        "RP4lbSymeZ4", "Dilemma", "Apink (에이핑크)",
    ),
    ("2023-04-05", "SELF"): _entry(
        "X6MAjL5LvuE", "D N D", "Apink (에이핑크)",
    ),
    ("2024-03-18", "BAD"): _entry(
        "kpjbD6C3Fl4", "BAD", "1theK (원더케이)",
    ),
    ("2024-04-19", "Wait Me There"): _entry(
        "OLFDr2QuqDc", "Wait Me There (기억, 그 아름다움)", "Apink (에이핑크)",
    ),
    ("2025-04-19", "Tap Clap"): _entry(
        "zA0kX7V5x30", "Tap Clap", "Apink (에이핑크)",
    ),
    ("2026-01-05", "RE : LOVE"): _entry(
        "y2os26sMjOg", "Love Me More", "Apink (에이핑크)",
    ),
})

_CASEFOLD_INDEX: Mapping[tuple[str, str], tuple[str, str]] = MappingProxyType({
    (date_str, title.casefold()): (date_str, title)
    for date_str, title in OFFICIAL_MV_LINKS
})


def is_valid_video_id(vid: str) -> bool:
    """Return True iff `vid` is a strict 11-character YouTube video ID."""
    return isinstance(vid, str) and bool(_VIDEO_ID_RE.match(vid))


def official_watch_url(vid: str) -> str | None:
    """Return canonical YouTube watch URL for a valid 11-char ID, else None."""
    if not is_valid_video_id(vid):
        return None
    return f"https://www.youtube.com/watch?v={vid}"


def lookup_official_mv(
    date_str: str,
    title: str,
    track: str | None = None,
) -> dict[str, str] | None:
    """Return a fresh dict with url/video_id/label/channel for a verified official MV, or None."""
    if not isinstance(date_str, str) or not isinstance(title, str):
        return None
    d = date_str.strip()
    t_str = title.strip()
    entry = OFFICIAL_MV_LINKS.get((d, t_str))
    if entry is None:
        canonical_key = _CASEFOLD_INDEX.get((d, t_str.casefold()))
        if canonical_key is not None:
            entry = OFFICIAL_MV_LINKS[canonical_key]
    if entry is None:
        return None
    vid = entry["video_id"]
    url = official_watch_url(vid)
    if url is None:
        return None
    # Return a fresh dict so callers cannot mutate the read-only module table.
    return {
        "url": url,
        "video_id": vid,
        "label": entry["label"],
        "channel": entry["channel"],
    }


def is_allowed_youtube_url(url: str) -> bool:
    """Allow only OFFICIAL_CHANNEL_URL or canonical 11-char YouTube watch URLs."""
    if not isinstance(url, str):
        return False
    if url == OFFICIAL_CHANNEL_URL:
        return True
    return bool(_WATCH_URL_RE.match(url))


def open_official_youtube(url: str) -> bool:
    """Open an allow-listed official YouTube URL in a new browser tab."""
    if not is_allowed_youtube_url(url):
        return False
    try:
        return bool(webbrowser.open_new_tab(url))
    except Exception:
        return False
