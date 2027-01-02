"""Deterministic anomaly fixtures for tests and examples.

All mutations are applied to a copy. This module is for synthetic/test data only;
it does not repair data or infer operational safety.
"""
from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd

SUPPORTED_ANOMALIES = ("missing", "duplicate", "out_of_order", "spike", "constant_run", "out_of_range")


def generate_anomaly_fixtures(
    frame: pd.DataFrame,
    *,
    anomalies: Iterable[str] = SUPPORTED_ANOMALIES,
    seed: int = 0,
    numeric_columns: Iterable[str] | None = None,
) -> tuple[pd.DataFrame, list[dict[str, object]]]:
    """Return a copied frame with deterministic synthetic anomalies and metadata."""
    requested = tuple(anomalies)
    unknown = sorted(set(requested) - set(SUPPORTED_ANOMALIES))
    if unknown:
        raise ValueError(f"unsupported anomaly type(s): {', '.join(unknown)}")
    if not frame.columns.is_unique:
        raise ValueError("input columns must be unique")

    result = frame.copy(deep=True).reset_index(drop=True)
    numeric = list(numeric_columns) if numeric_columns is not None else list(
        result.select_dtypes(include="number").columns
    )
    missing_columns = [name for name in numeric if name not in result.columns]
    if missing_columns:
        raise ValueError(f"unknown numeric column(s): {', '.join(missing_columns)}")
    if any(name not in result.select_dtypes(include="number").columns for name in numeric):
        raise ValueError("selected anomaly columns must have numeric dtype")

    rng = np.random.default_rng(seed)
    metadata: list[dict[str, object]] = []
    for anomaly in requested:
        if anomaly == "duplicate":
            if result.empty:
                raise ValueError("duplicate anomaly requires at least one row")
            source_index = int(rng.integers(0, len(result)))
            result = pd.concat([result, result.iloc[[source_index]]], ignore_index=True)
            metadata.append({"type": anomaly, "source_row": source_index, "injected_row": len(result) - 1})
            continue
        if anomaly == "out_of_order":
            if len(result) < 2 or "timestamp" not in result.columns:
                raise ValueError("out_of_order anomaly requires at least two rows and a timestamp column")
            first = int(rng.integers(0, len(result) - 1))
            second = first + 1
            result.loc[[first, second], "timestamp"] = result.loc[[second, first], "timestamp"].to_numpy()
            metadata.append({"type": anomaly, "rows": [first, second], "column": "timestamp"})
            continue

        if not numeric or len(result) < (3 if anomaly == "constant_run" else 1):
            raise ValueError(f"{anomaly} anomaly requires numeric columns and sufficient rows")
        column = numeric[int(rng.integers(0, len(numeric)))]
        row = int(rng.integers(0, len(result)))
        if anomaly == "missing":
            result.loc[row, column] = np.nan
            metadata.append({"type": anomaly, "row": row, "column": column})
        elif anomaly == "spike":
            values = result[column].dropna()
            scale = float(values.abs().max()) if not values.empty else 1.0
            maximum = result[column].max(skipna=True)
            baseline = float(maximum) if pd.notna(maximum) else 0.0
            result.loc[row, column] = baseline + (scale * 10 if scale else 10)
            metadata.append({"type": anomaly, "row": row, "column": column})
        elif anomaly == "constant_run":
            start = min(row, len(result) - 3)
            baseline = result.loc[start, column]
            if pd.isna(baseline):
                baseline = 0.0
            result.loc[start:start + 2, column] = baseline
            metadata.append({"type": anomaly, "rows": [start, start + 1, start + 2], "column": column})
        elif anomaly == "out_of_range":
            maximum = result[column].max(skipna=True)
            maximum = float(maximum) if pd.notna(maximum) else 0.0
            result.loc[row, column] = maximum + abs(maximum) + 1.0
            metadata.append({"type": anomaly, "row": row, "column": column})
    return result, metadata
