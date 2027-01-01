"""Non-destructive quality checks for tabular time-series data."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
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
        return {"passed": self.passed, "rows": self.rows, "columns": self.columns, "issues": self.issues}


def validate_frame(
    frame: pd.DataFrame,
    timestamp_column: str = "timestamp",
    config: QualityConfig | None = None,
) -> QualityReport:
    """Inspect a DataFrame without mutating it; return machine-readable findings."""
    cfg = config or QualityConfig()
    issues: list[dict[str, Any]] = []
    columns = list(frame.columns)

    for name in cfg.required_columns:
        if name not in frame.columns:
            issues.append({"code": "missing_column", "column": name})

    for name in cfg.numeric_columns:
        if name in frame.columns and not pd.api.types.is_numeric_dtype(frame[name]):
            issues.append({"code": "non_numeric_column", "column": name})

    if timestamp_column in frame.columns:
        parsed = pd.to_datetime(frame[timestamp_column], errors="coerce", utc=False)
        invalid = int(parsed.isna().sum())
        if invalid:
            issues.append({"code": "invalid_timestamp", "column": timestamp_column, "count": invalid})
        valid = parsed.dropna()
        if valid.duplicated().any():
            issues.append({"code": "duplicate_timestamp", "column": timestamp_column,
                           "count": int(valid.duplicated(keep="first").sum())})
        if not valid.is_monotonic_increasing:
            issues.append({"code": "out_of_order_timestamp", "column": timestamp_column})
        if getattr(parsed.dt, "tz", None) is None and len(valid):
            issues.append({"code": "timezone_naive_timestamp", "column": timestamp_column})
        if cfg.stale_after and len(valid):
            cutoff = pd.Timestamp.now(tz="UTC") - pd.Timedelta(cfg.stale_after)
            utc_values = pd.to_datetime(valid, utc=True)
            if utc_values.max() < cutoff:
                issues.append({"code": "stale_data", "column": timestamp_column,
                               "latest": utc_values.max().isoformat()})

    for name, (lower, upper) in cfg.ranges.items():
        if name not in frame.columns:
            issues.append({"code": "range_column_missing", "column": name})
            continue
        values = pd.to_numeric(frame[name], errors="coerce")
        mask = values.notna()
        bad = pd.Series(False, index=frame.index)
        if lower is not None:
            bad |= values < lower
        if upper is not None:
            bad |= values > upper
        count = int((bad & mask).sum())
        if count:
            issues.append({"code": "out_of_range", "column": name, "count": count,
                           "lower": lower, "upper": upper})

    for name, threshold in cfg.spike_thresholds.items():
        if name not in frame.columns:
            continue
        values = pd.to_numeric(frame[name], errors="coerce")
        count = int((values.diff().abs() > threshold).sum())
        if count:
            issues.append({"code": "spike", "column": name, "count": count,
                           "threshold": threshold})

    if cfg.constant_run_length > 1:
        for name in frame.select_dtypes(include="number").columns:
            groups = frame[name].ne(frame[name].shift()).cumsum()
            lengths = frame.groupby(groups)[name].transform("size")
            count = int((lengths >= cfg.constant_run_length).sum())
            if count:
                issues.append({"code": "constant_run", "column": name,
                               "rows_in_runs": count, "minimum_run": cfg.constant_run_length})

    for name in frame.columns:
        missing = int(frame[name].isna().sum())
        if missing:
            issues.append({"code": "missing_values", "column": str(name), "count": missing})

    return QualityReport(rows=len(frame), columns=[str(c) for c in columns], issues=issues)
