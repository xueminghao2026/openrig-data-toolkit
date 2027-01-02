import pandas as pd
import pytest

from openrig.quality import QualityConfig, validate_frame


def test_clean_utc_frame_passes():
    frame = pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=3, tz="UTC"),
                          "value": [1.0, 2.0, 3.0]})
    report = validate_frame(frame, config=QualityConfig(required_columns=("value",)))
    assert report.passed


def test_detects_duplicate_and_missing_values():
    frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z", "2025-01-01T00:00:00Z"],
                          "value": [1.0, None]})
    report = validate_frame(frame)
    codes = {issue["code"] for issue in report.issues}
    assert "duplicate_timestamp" in codes
    assert "missing_values" in codes


def test_detects_range_and_spike():
    frame = pd.DataFrame({"timestamp": pd.date_range("2025-01-01", periods=3, tz="UTC"),
                          "value": [1.0, 2.0, 20.0]})
    report = validate_frame(frame, config=QualityConfig(
        ranges={"value": (0, 10)}, spike_thresholds={"value": 5}, constant_run_length=99))
    codes = {issue["code"] for issue in report.issues}
    assert "out_of_range" in codes
    assert "spike" in codes


def test_detects_invalid_naive_and_out_of_order_timestamps():
    frame = pd.DataFrame({
        "timestamp": ["2025-01-01T00:00:02Z", "2025-01-01 00:00:01", "invalid"],
        "value": [1, 2, 3],
    })
    codes = {issue["code"] for issue in validate_frame(frame).issues}
    assert {"invalid_timestamp", "timezone_naive_timestamp", "out_of_order_timestamp"} <= codes


def test_non_numeric_and_missing_numeric_column():
    frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], "value": ["oops"]})
    issues = validate_frame(frame, config=QualityConfig(
        numeric_columns=("value", "missing"), constant_run_length=99)).issues
    codes = {issue["code"] for issue in issues}
    assert {"non_numeric_values", "missing_numeric_column"} <= codes


def test_validation_does_not_mutate_input():
    frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], "value": [1]})
    before = frame.copy(deep=True)
    validate_frame(frame)
    pd.testing.assert_frame_equal(frame, before)


@pytest.mark.parametrize(
    "config",
    [
        QualityConfig(ranges={"value": (10, 1)}),
        QualityConfig(ranges={"value": ("low", 10)}),
        QualityConfig(spike_thresholds={"value": -1}),
        QualityConfig(spike_thresholds={"value": float("nan")}),
        QualityConfig(constant_run_length=0),
        QualityConfig(stale_after="-1s"),
        QualityConfig(stale_after="not-a-duration"),
    ],
)
def test_rejects_invalid_quality_configuration(config):
    frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], "value": [1]})
    with pytest.raises(ValueError):
        validate_frame(frame, config=config)


def test_accepts_valid_zero_spike_threshold_and_open_range_bounds():
    frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], "value": [1]})
    report = validate_frame(
        frame,
        config=QualityConfig(
            ranges={"value": (None, 2)},
            spike_thresholds={"value": 0},
            constant_run_length=1,
        ),
    )
    assert report.passed


def test_missing_timestamp_column_is_reported():
    frame = pd.DataFrame({"value": [1, 2, 3]})
    report = validate_frame(frame)
    assert not report.passed
    assert {"code": "missing_timestamp_column", "column": "timestamp"} in report.issues
