import pandas as pd
import pytest

from openrig.alignment import align_frames


def test_nearest_alignment_keeps_unmatched_rows():
    left = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-01T00:00:00Z",
                                                       "2025-01-01T00:00:03Z"]),
                         "a": [1, 2]})
    right = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-01T00:00:01Z"]),
                          "b": [10]})
    result = align_frames(left, right, tolerance="1s")
    assert len(result) == 2
    assert result["b"].notna().sum() == 1
    assert "b" not in left.columns


def test_invalid_direction_rejected():
    frame = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-01T00:00:00Z"])})
    with pytest.raises(ValueError):
        align_frames(frame, frame, direction="interpolate")
