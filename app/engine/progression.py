"""Per-member, append-only discoveries. Dates and content are supplied by callers."""
from __future__ import annotations

from datetime import date
from hashlib import sha256
import unicodedata

from app.engine.contracts import MEMBER_KEYS

VERSION = 1


def _text(value) -> str:
    return value.strip() if isinstance(value, str) else ""


QUOTE_CATEGORIES = ("COMPANION_LINE", "MEMBER_SAID")


def quote_catalog(rows, lang: str) -> dict[str, str]:
    """Prefer an authored ID. Pin the original hash as quote_id before editing zh."""
    catalog = {}
    for row in rows if isinstance(rows, list) else ():
        if not isinstance(row, dict) or row.get("quote_category", "COMPANION_LINE") not in QUOTE_CATEGORIES:
            continue
        zh = _text(row.get("zh"))
        if not zh:
            continue
        key = _text(row.get("quote_id"))
        if not key:
            canonical = " ".join(unicodedata.normalize("NFC", zh).split())
            key = "zh-" + sha256(canonical.encode("utf-8")).hexdigest()
        catalog.setdefault(key, _text(row.get(lang)) or zh)
    return catalog


def _count(value) -> int:
    return value if type(value) is int and value > 0 else 0


def _ids(values) -> list[str]:
    if not isinstance(values, list):
        return []
    return list(dict.fromkeys(_text(v) for v in values if _text(v)))


def collected(catalog, history) -> list[str]:
    """Newest discoveries first. Retired keys stay in history for later reactivation."""
    return [key for key in reversed(history) if key in catalog]


def normalize(runtime: dict, *, today: date | None = None) -> None:
    """Upgrade absent/unversioned records. Leave newer versions intact and read-only."""
    raw = runtime.get("progression")
    if not isinstance(raw, dict):
        raw = {}
    if _count(raw.get("version")) > VERSION:
        return
    members = {}
    ceiling = (today or date.max).toordinal()
    source = raw.get("members", {})
    if isinstance(source, dict):
        for member, row in source.items():
            if not _text(member) or not isinstance(row, dict):
                continue
            last = _count(row.get("last_day"))
            days = _count(row.get("days"))
            quotes, actions = _ids(row.get("quotes")), _ids(row.get("actions"))
            members[member] = dict(
                # An incorrect future clock must not suspend earning after restart.
                days=days, last_day=min(last, ceiling),
                fed_day=min(_count(row.get("fed_day")), ceiling),
                quotes=quotes, actions=actions,
                affinity=max(_count(row.get("affinity")), days + len(quotes) + len(actions)),
            )
    runtime["progression"] = dict(version=VERSION, members=members)


def returning(progress: dict, today: date) -> bool:
    if progress["version"] != VERSION:
        return False
    last = max((row["last_day"] for row in progress["members"].values()), default=0)
    return bool(last and today.toordinal() - last >= 14)


def milestone(old_n: int, new_n: int) -> int | None:
    """Return the highest newly crossed threshold, even for batch discoveries."""
    if new_n >= 100:
        threshold = new_n // 50 * 50
        return threshold if threshold > old_n else None
    return next((n for n in (50, 30, 10, 1) if old_n < n <= new_n), None)


def advance(progress: dict, member: str, today: date, *, quote_id="", action="", fed: bool = False) -> dict:
    """Copy on change so only a successful runtime write publishes new points."""
    if progress["version"] != VERSION or member not in MEMBER_KEYS:
        return progress
    members = progress["members"]
    row = members.get(member, dict(days=0, last_day=0, fed_day=0, affinity=0, quotes=[], actions=[]))
    updated = row.copy()
    day = today.toordinal()
    if day > row["last_day"]:
        updated.update(last_day=day, days=row["days"] + 1, affinity=row["affinity"] + 1)
    # Only signal fed after successfully feeding a non-disliked food.
    if fed and day > row.get("fed_day", 0):
        updated["fed_day"] = day
        updated["affinity"] += 1
    for field, key in (("quotes", _text(quote_id)), ("actions", _text(action))):
        if key and key not in row[field]:
            updated[field] = [*row[field], key]
            updated["affinity"] += 1
    if updated == row:
        return progress
    return dict(version=VERSION, members={**members, member: updated})
