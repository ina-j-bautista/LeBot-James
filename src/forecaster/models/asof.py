"""Hard leakage guard: data used to forecast a game must be dated strictly before the game date."""

from __future__ import annotations

import pandas as pd


class LeakageError(RuntimeError):
    pass


def check_before(df: pd.DataFrame | pd.Series | None, cols, as_of, what: str) -> None:
    """Raise LeakageError if any of `cols` in `df` holds a date on or after `as_of`."""
    if df is None or len(df) == 0:
        return
    as_of = pd.Timestamp(as_of).normalize()
    for c in [cols] if isinstance(cols, str) else cols:
        vals = pd.to_datetime(pd.Series(df[c]) if isinstance(df, pd.DataFrame) else pd.Series([df[c]]),
                              errors="coerce").dropna()
        if len(vals) and vals.max().normalize() >= as_of:
            raise LeakageError(f"{what}: {c} reaches {vals.max().date()}, on/after the forecast date {as_of.date()}")
