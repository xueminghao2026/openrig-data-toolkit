import pandas as pd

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
