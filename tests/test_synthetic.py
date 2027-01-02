import pandas as pd
import pytest

from openrig.synthetic import SUPPORTED_ANOMALIES, generate_anomaly_fixtures


def _frame():
    return pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=8, freq="s", tz="UTC"),
        "sensor": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
    })


def test_all_anomaly_fixtures_are_deterministic_and_non_destructive():
    source = _frame()
    original = source.copy(deep=True)
    first, first_metadata = generate_anomaly_fixtures(source, seed=42)
    second, second_metadata = generate_anomaly_fixtures(source, seed=42)
    assert first.equals(second)
    assert first_metadata == second_metadata
    assert {item["type"] for item in first_metadata} == set(SUPPORTED_ANOMALIES)
    pd.testing.assert_frame_equal(source, original)
    assert len(first) == len(source) + 1


def test_unknown_anomaly_is_rejected():
    with pytest.raises(ValueError, match="unsupported anomaly"):
        generate_anomaly_fixtures(_frame(), anomalies=("invented",))


def test_numeric_column_must_exist_and_be_numeric():
    with pytest.raises(ValueError, match="unknown numeric"):
        generate_anomaly_fixtures(_frame(), numeric_columns=("missing",))
    with pytest.raises(ValueError, match="numeric dtype"):
        generate_anomaly_fixtures(_frame(), numeric_columns=("timestamp",))


def test_anomaly_fixtures_support_non_range_dataframe_index():
    source = _frame().set_axis([f"row-{i}" for i in range(8)])
    original = source.copy(deep=True)
    result, metadata = generate_anomaly_fixtures(source, seed=11)
    assert len(result) == len(source) + 1
    assert metadata
    pd.testing.assert_frame_equal(source, original)
