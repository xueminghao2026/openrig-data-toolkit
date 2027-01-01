"""Explicit timestamp alignment helpers."""

from __future__ import annotations

import pandas as pd


def align_frames(
    left: pd.DataFrame,
    right: pd.DataFrame,
    timestamp_column: str = "timestamp",
    direction: str = "nearest",
    tolerance: str | pd.Timedelta = "1s",
    suffixes: tuple[str, str] = ("_left", "_right"),
) -> pd.DataFrame:
    """Return a new as-of-joined frame; inputs are not modified."""
    if direction not in {"nearest", "backward", "forward"}:
        raise ValueError("direction must be nearest, backward, or forward")
    for label, frame in (("left", left), ("right", right)):
        if timestamp_column not in frame.columns:
            raise ValueError(f"{label} frame is missing timestamp column {timestamp_column!r}")
    ldf = left.copy()
    rdf = right.copy()
    ldf[timestamp_column] = pd.to_datetime(ldf[timestamp_column], errors="raise", utc=True)
    rdf[timestamp_column] = pd.to_datetime(rdf[timestamp_column], errors="raise", utc=True)
    ldf = ldf.sort_values(timestamp_column)
    rdf = rdf.sort_values(timestamp_column)
    return pd.merge_asof(
        ldf, rdf, on=timestamp_column, direction=direction,
        tolerance=pd.Timedelta(tolerance), suffixes=suffixes,
    )
