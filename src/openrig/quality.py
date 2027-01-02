"""Non-destructive quality checks for tabular time-series data."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from numbers import Real
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class QualityConfig:
    required_columns: tuple[str, ...] = ()
    numeric_columns: tuple[str, ...] = ()
    ranges: dict[str, tuple[float | None, float | None]] = field(default_factory=dict)
    spike_thresholds: dict[str, float] = field(default_factory=dict)
    constant_run_length: int = 5
    stale_after: str | None = None


@dataclass
class QualityReport:
    rows: int
    columns: list[str]
    issues: list[dict[str, Any]]

    @property
    def passed(self) -> bool:
        return not self.issues

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "rows": self.rows,
            "columns": self.columns,
            "issues": self.issues,
        }


def validate_frame(
    frame: pd.DataFrame,
    timestamp_column: str = "timestamp",
    config: QualityConfig | None = None,
) -> QualityReport:
    """Inspect a DataFrame without mutating it; return machine-readable findings."""
    cfg = config or QualityConfig()
    if (
        isinstance(cfg.constant_run_length, bool)
        or not isinstance(cfg.constant_run_length, int)
        or cfg.constant_run_length < 1
    ):
        raise ValueError("constant_run_length must be a positive integer")

    for name, bounds in cfg.ranges.items():
        if not isinstance(bounds, tuple) or len(bounds) != 2:
            raise ValueError(f"range for {name!r} must be a (lower, upper) tuple")
        lower, upper = bounds
        for bound in (lower, upper):
            if bound is not None and (
                isinstance(bound, bool)
                or not isinstance(bound, Real)
                or not math.isfinite(bound)
            ):
                raise ValueError(f"range bounds for {name!r} must be finite numbers or None")
        if lower is not None and upper is not None and lower > upper:
            raise ValueError(f"range lower bound exceeds upper bound for {name!r}")

    for name, threshold in cfg.spike_thresholds.items():
        if (
            isinstance(threshold, bool)
            or not isinstance(threshold, Real)
            or not math.isfinite(threshold)
            or threshold < 0
        ):
            raise ValueError(f"spike threshold for {name!r} must be a finite non-negative number")

    if cfg.stale_after is not None:
        try:
            stale_duration = pd.Timedelta(cfg.stale_after)
        except (TypeError, ValueError) as exc:
            raise ValueError("stale_after must be a valid non-negative duration") from exc
        if pd.isna(stale_duration) or stale_duration < pd.Timedelta(0):
            raise ValueError("stale_after must be a valid non-negative duration")

    issues: list[dict[str, Any]] = []
    columns = list(frame.columns)

    for name in cfg.required_columns:
        if name not in frame.columns:
            issues.append({"code": "missing_column", "column": name})

    numeric_names = set(cfg.numeric_columns) | set(cfg.ranges) | set(cfg.spike_thresholds)
    numeric_values: dict[str, pd.Series] = {}
    for name in sorted(numeric_names):
        if name not in frame.columns:
            if name in cfg.numeric_columns:
                issues.append({"code": "missing_numeric_column", "column": name})
            continue
        converted = pd.to_numeric(frame[name], errors="coerce")
        numeric_values[name] = converted
        invalid = int((frame[name].notna() & converted.isna()).sum())
        if invalid:
            issues.append({"code": "non_numeric_values", "column": name, "count": invalid})

    if timestamp_column in frame.columns:
        raw_timestamps = frame[timestamp_column]
        parsed_values = pd.to_datetime(raw_timestamps, errors="coerce", utc=True, format="mixed")
        invalid = int(parsed_values.isna().sum())
        if invalid:
            issues.append(
                {"code": "invalid_timestamp", "column": timestamp_column, "count": invalid}
            )
        valid = parsed_values.dropna()
        if valid.duplicated().any():
            issues.append(
                {
                    "code": "duplicate_timestamp",
                    "column": timestamp_column,
                    "count": int(valid.duplicated(keep="first").sum()),
                }
            )
        if not valid.is_monotonic_increasing:
            issues.append({"code": "out_of_order_timestamp", "column": timestamp_column})

        naive_count = 0
        for value in raw_timestamps.dropna():
            try:
                stamp = pd.Timestamp(value)
                if stamp.tzinfo is None:
                    naive_count += 1
            except (TypeError, ValueError):
                continue
        if naive_count:
            issues.append(
                {
                    "code": "timezone_naive_timestamp",
                    "column": timestamp_column,
                    "count": naive_count,
                }
            )

        if cfg.stale_after and len(valid):
            cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(cfg.stale_after)
            if valid.max() < cutoff:
                issues.append(
                    {
                        "code": "stale_data",
                        "column": timestamp_column,
                        "latest": valid.max().isoformat(),
                    }
                )
    else:
        issues.append({"code": "missing_timestamp_column", "column": timestamp_column})

    for name, (lower, upper) in cfg.ranges.items():
        if name not in numeric_values:
            continue
        values = numeric_values[name]
        bad = pd.Series(False, index=frame.index)
        if lower is not None:
            bad |= values < lower
        if upper is not None:
            bad |= values > upper
        count = int((bad & values.notna()).sum())
        if count:
            issues.append(
                {
                    "code": "out_of_range",
                    "column": name,
                    "count": count,
                    "lower": lower,
                    "upper": upper,
                }
            )

    for name, threshold in cfg.spike_thresholds.items():
        if name not in numeric_values:
            continue
        count = int((numeric_values[name].diff().abs() > threshold).sum())
        if count:
            issues.append(
                {"code": "spike", "column": name, "count": count, "threshold": threshold}
            )

    if cfg.constant_run_length > 1:
        for name in frame.select_dtypes(include="number").columns:
            groups = frame[name].ne(frame[name].shift()).cumsum()
            lengths = frame.groupby(groups)[name].transform("size")
            count = int((lengths >= cfg.constant_run_length).sum())
            if count:
                issues.append(
                    {
                        "code": "constant_run",
                        "column": str(name),
                        "rows_in_runs": count,
                        "minimum_run": cfg.constant_run_length,
                    }
                )

    for name in frame.columns:
        missing = int(frame[name].isna().sum())
        if missing:
            issues.append({"code": "missing_values", "column": str(name), "count": missing})

    return QualityReport(rows=len(frame), columns=[str(c) for c in columns], issues=issues)
