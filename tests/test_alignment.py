import pandas as pd
import pytest

from openrig.alignment import align_frames


def test_nearest_alignment_keeps_unmatched_rows_and_delta():
    left = pd.DataFrame({"timestamp": pd.to_datetime([
        "2025-01-01T00:00:00Z", "2025-01-01T00:00:03Z"
    ]), "a": [1, 2]})
    right = pd.DataFrame({"timestamp": pd.to_datetime([
        "2025-01-01T00:00:01Z"
    ]), "b": [10]})
    left_before, right_before = left.copy(deep=True), right.copy(deep=True)

    result = align_frames(left, right, tolerance="1s")

    assert len(result) == 2
    assert result["b"].notna().sum() == 1
    assert result.loc[0, "alignment_delta"] == pd.Timedelta(seconds=1)
    assert pd.isna(result.loc[1, "alignment_delta"])
    pd.testing.assert_frame_equal(left, left_before)
    pd.testing.assert_frame_equal(right, right_before)


@pytest.mark.parametrize(
    ("direction", "expected"),
    [("backward", 1), ("forward", 2), ("nearest", 1)],
)
def test_alignment_direction(direction, expected):
    left = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-01T00:00:02Z"])})
    right = pd.DataFrame({
        "timestamp": pd.to_datetime([
            "2025-01-01T00:00:01Z", "2025-01-01T00:00:03Z"
        ]),
        "value": [1, 2],
    })
    assert align_frames(left, right, direction=direction).loc[0, "value"] == expected


def test_invalid_direction_and_negative_tolerance_rejected():
    frame = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-01T00:00:00Z"])})
    with pytest.raises(ValueError):
        align_frames(frame, frame, direction="interpolate")
    with pytest.raises(ValueError):
        align_frames(frame, frame, tolerance="-1s")


def test_invalid_timestamp_rejected():
    left = pd.DataFrame({"timestamp": ["not-a-date"]})
    right = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"]})
    with pytest.raises(ValueError):
        align_frames(left, right)


def test_alignment_accepts_mixed_timestamp_formats():
    left = pd.DataFrame({"timestamp": ["2025-01-01T00:00:02Z"]})
    right = pd.DataFrame({
        "timestamp": ["2025-01-01 00:00:01"],
        "value": [7],
    })
    result = align_frames(left, right, tolerance="2s")
    assert result.loc[0, "value"] == 7


def test_alignment_rejects_reserved_right_timestamp_column():
    left = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"]})
    right = pd.DataFrame({
        "timestamp": ["2025-01-01T00:00:00Z"],
        "timestamp_right": ["do-not-overwrite"],
    })
    with pytest.raises(ValueError, match="reserved alignment output"):
        align_frames(left, right)


def test_alignment_rejects_nat_tolerance_and_invalid_suffixes():
    frame = pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"]})
    with pytest.raises(ValueError, match="non-negative duration"):
        align_frames(frame, frame, tolerance="NaT")
    with pytest.raises(ValueError, match="exactly two"):
        align_frames(frame, frame, suffixes=("_left",))
