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
    """As-of join two frames and expose the matched right timestamp and signed delta.

    The delta is right timestamp minus left timestamp. Unmatched rows retain null
    right-side values and a null delta. Neither input frame is modified.

    Timestamps are normalized to UTC. Naive timestamps are interpreted as UTC;
    callers should validate their source timezone before alignment when it is
    not explicitly UTC. Use validate_frame to flag timezone-naive timestamps.
    """
    if direction not in {"nearest", "backward", "forward"}:
        raise ValueError("direction must be nearest, backward, or forward")
    if len(suffixes) != 2:
        raise ValueError("suffixes must contain exactly two strings")
    for label, frame in (("left", left), ("right", right)):
        if timestamp_column not in frame.columns:
            raise ValueError(
                f"{label} frame is missing timestamp column {timestamp_column!r}"
            )
    try:
        tolerance_value = pd.Timedelta(tolerance)
    except (TypeError, ValueError) as exc:
        raise ValueError("tolerance must be a valid non-negative duration") from exc
    if pd.isna(tolerance_value) or tolerance_value < pd.Timedelta(0):
        raise ValueError("tolerance must be a valid non-negative duration")

    right_timestamp = f"{timestamp_column}{suffixes[1]}"
    delta_column = "alignment_delta"
    if (
        right_timestamp in left.columns
        or right_timestamp in right.columns
        or delta_column in left.columns
        or delta_column in right.columns
    ):
        raise ValueError("input contains a reserved alignment output column")

    ldf = left.copy()
    rdf = right.copy()
    ldf[timestamp_column] = pd.to_datetime(
        ldf[timestamp_column], errors="raise", utc=True, format="mixed"
    )
    rdf[timestamp_column] = pd.to_datetime(
        rdf[timestamp_column], errors="raise", utc=True, format="mixed"
    )
    ldf = ldf.sort_values(timestamp_column)
    rdf = rdf.rename(columns={timestamp_column: right_timestamp})
    rdf = rdf.sort_values(right_timestamp)

    result = pd.merge_asof(
        ldf,
        rdf,
        left_on=timestamp_column,
        right_on=right_timestamp,
        direction=direction,
        tolerance=tolerance_value,
        suffixes=suffixes,
    )
    result[delta_column] = result[right_timestamp] - result[timestamp_column]
    return result
