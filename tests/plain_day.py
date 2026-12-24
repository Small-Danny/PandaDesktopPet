"""Make today an ordinary day for the pet, so tests give the same result on a festival.

Other dates keep their festivals: tests that set the clock to one still see it.
"""
import datetime as dt
from unittest.mock import Mock, patch

from app.daily_actions import festival_occurrence_key, festival_on


def plain_day():
    """Patcher for the festival lookups in app.main (start / stop, or use as a context manager)."""
    def hide_today(lookup):
        return Mock(side_effect=lambda day: None if day == dt.date.today() else lookup(day))
    return patch.multiple("app.main", festival_on=hide_today(festival_on),
                          festival_occurrence_key=hide_today(festival_occurrence_key))
