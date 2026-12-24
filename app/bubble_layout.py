"""Headless Unicode-aware wrapping shared by bubble rendering and measurement.

This implements a practical subset of Unicode grapheme boundaries, not full UAX
#29 or language-specific word segmentation. Render contiguous nonemoji clusters
as one text run, and emoji clusters as fixed-width cells matching emoji_width.
"""
from __future__ import annotations

from collections.abc import Callable, Iterator
import math
import unicodedata


def _regional(char: str) -> bool:
    return 0x1F1E6 <= ord(char) <= 0x1F1FF


def _extend(char: str) -> bool:
    code = ord(char)
    return (unicodedata.category(char).startswith("M")
            or 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF
            or 0x1F3FB <= code <= 0x1F3FF or 0xE0020 <= code <= 0xE007F)


def _hangul(char: str) -> str:
    code = ord(char)
    if 0x1100 <= code <= 0x115F or 0xA960 <= code <= 0xA97C:
        return "L"
    if 0x1160 <= code <= 0x11A7 or 0xD7B0 <= code <= 0xD7C6:
        return "V"
    if 0x11A8 <= code <= 0x11FF or 0xD7CB <= code <= 0xD7FB:
        return "T"
    if 0xAC00 <= code <= 0xD7A3:
        return "LV" if (code - 0xAC00) % 28 == 0 else "LVT"
    return ""


def iter_clusters(text: str) -> Iterator[str]:
    """Keep combining marks, modifiers, keycaps, ZWJ chains and flag pairs intact."""
    cluster = ""
    for char in text:
        if not cluster:
            cluster = char
            continue
        previous = cluster[-1]
        left, right = _hangul(previous), _hangul(char)
        hangul_join = ((left == "L" and right in ("L", "V", "LV", "LVT"))
                       or (left in ("LV", "V") and right in ("V", "T"))
                       or (left in ("LVT", "T") and right == "T"))
        if previous == "\r" and char == "\n":
            cluster += char
        elif previous in "\r\n" or char in "\r\n":
            yield cluster
            cluster = char
        elif (_extend(char) or char == "\u200d" or previous == "\u200d"
              or hangul_join
              or (_regional(char) and len(cluster) == 1 and _regional(cluster))):
            cluster += char
        else:
            yield cluster
            cluster = char
    if cluster:
        yield cluster


def is_emoji(cluster: str) -> bool:
    """Identify emoji cells, honoring explicit VS15 text presentation."""
    if not cluster or "\ufe0e" in cluster and "\ufe0f" not in cluster:
        return False
    if cluster.endswith("\u20e3") and cluster[0] in "0123456789#*":
        return True
    for char in cluster:
        code = ord(char)
        if (0x1F000 <= code <= 0x1FAFF or 0x2600 <= code <= 0x27BF
                or 0x2194 <= code <= 0x2199 or 0x23E9 <= code <= 0x23F3
                or 0x23F8 <= code <= 0x23FA or 0x25FB <= code <= 0x25FE
                or 0x2B05 <= code <= 0x2B07
                or code in (0xA9, 0xAE, 0x203C, 0x2049, 0x2122, 0x2139,
                            0x21A9, 0x21AA, 0x231A, 0x231B, 0x2328, 0x23CF,
                            0x24C2, 0x25AA, 0x25AB, 0x25B6, 0x25C0,
                            0x2934, 0x2935, 0x2B1B, 0x2B1C, 0x2B50, 0x2B55,
                            0x3030, 0x303D, 0x3297, 0x3299)):
            return True
    return False


_NO_LINE_START = frozenset("，。、！？；：）」』】》〉…—～·,.!?;:)]}%")
_NO_LINE_END = frozenset("（「『【《〈([{")


def _is_han_or_kana(cluster: str) -> bool:
    code = ord(cluster[0])
    return 0x3400 <= code <= 0x9FFF or 0x3040 <= code <= 0x30FF or cluster in _NO_LINE_START and code > 0x2000


def _can_break(before: str, after: str) -> bool:
    """After whitespace, or beside a Chinese/Japanese character (Hangul wraps at spaces)."""
    if before.isspace():
        return True
    if after.isspace() or after in _NO_LINE_START or before in _NO_LINE_END or is_emoji(after):
        return False
    return _is_han_or_kana(before) or _is_han_or_kana(after)


def layout_lines(
    text: str,
    max_width: float,
    measure: Callable[[str], float],
    emoji_width: float,
) -> tuple[tuple[str, ...], ...]:
    """Wrap at whitespace or between Chinese characters, otherwise at intact clusters.

    Explicit LF/CRLF/CR and blank paragraphs survive. Spaces are retained, including
    spaces at soft line ends. Nonemoji text is measured in contiguous runs so font
    kerning/shaping matches rendering. One oversized nonemoji cluster is returned
    alone; callers may shrink its font. An oversized emoji raises ValueError so a
    caller cannot silently render an icon outside its available width.
    """
    if not math.isfinite(max_width) or max_width <= 0:
        raise ValueError("max_width must be finite and positive")
    if not math.isfinite(emoji_width) or emoji_width < 0:
        raise ValueError("emoji_width must be finite and nonnegative")

    # Same results as appending one cluster at a time and re-measuring the whole
    # pending line after every append (the original greedy rule), but the first
    # overflowing cluster of each line is found by galloping + binary search, and
    # every distinct run is measured once.  This relies on a line never getting
    # narrower when a cluster is appended, which holds for Tk font metrics.
    # Long notices drop from ~1 measure per cluster per candidate width to a few
    # per line (975 chars: thousands of Tk round trips -> a few hundred).
    memo: dict[str, float] = {}

    def run_width(run: str) -> float:
        value = memo.get(run)
        if value is None:
            value = measure(run)
            if not math.isfinite(value) or value < 0:
                raise ValueError("measure must return finite nonnegative widths")
            memo[run] = value
        return value

    lines: list[tuple[str, ...]] = []
    for paragraph in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        clusters = list(iter_clusters(paragraph))
        emoji = [is_emoji(c) for c in clusters]
        if emoji_width > max_width and any(emoji):
            raise ValueError("emoji_width exceeds max_width; reduce icon size")
        n = len(clusters)

        def fits(start: int, end: int) -> bool:
            """width(clusters[start:end]) <= max_width (end > start)."""
            total, run_start = 0.0, start
            for i in range(start, end):
                if emoji[i]:
                    if i > run_start:
                        total += run_width("".join(clusters[run_start:i]))
                    total += emoji_width
                    run_start = i + 1
            if end > run_start:
                total += run_width("".join(clusters[run_start:end]))
            return total <= max_width

        start, end, guess = 0, 0, 1  # pending = clusters[start:end] fits (or is empty)
        while end < n:
            # Smallest e in (end, n] with clusters[start:e] overflowing, if any.
            lo = end                 # clusters[start:lo] is known to fit
            probe = min(n, max(end + 1, start + guess))
            hi = None
            step = 1
            while True:
                if fits(start, probe):
                    lo = probe
                    if probe == n:
                        break
                    probe = min(n, probe + step)
                    step *= 2
                else:
                    hi = probe
                    break
            if hi is None:           # the rest of the paragraph fits on this line
                end = n
                break
            while hi - lo > 1:       # invariant: [start:lo] fits, [start:hi] overflows
                mid = (lo + hi) // 2
                if fits(start, mid):
                    lo = mid
                else:
                    hi = mid
            end = hi
            line_start = start
            while end > start and not fits(start, end):
                if end - start == 1:
                    lines.append((clusters[start],))
                    start = end
                    break
                # The last natural break in the fitting prefix fills the line best.
                split = next((i for i in range(end - 1, start, -1)
                              if _can_break(clusters[i - 1], clusters[i])), end - 1)
                lines.append(tuple(clusters[start:split]))
                start = split
            guess = max(1, start - line_start)
        if end > start or not paragraph:
            lines.append(tuple(clusters[start:end]))
    return tuple(lines)
