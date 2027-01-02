import json
import sys

import pandas as pd
import pytest

from openrig.cli import main


def test_generate_writes_synthetic_csv(tmp_path, monkeypatch):
    output = tmp_path / "synthetic.csv"
    monkeypatch.setattr(sys, "argv", ["openrig", "generate", "--rows", "3", "--output", str(output)])

    main()

    frame = pd.read_csv(output)
    assert len(frame) == 3
    assert {"timestamp", "sensor_a", "sensor_b"} <= set(frame.columns)


def test_validate_writes_json_report_and_returns_failure_for_issues(tmp_path, monkeypatch):
    source = tmp_path / "input.csv"
    report = tmp_path / "report.json"
    pd.DataFrame({"timestamp": ["invalid"], "value": [1]}).to_csv(source, index=False)
    monkeypatch.setattr(
        sys,
        "argv",
        ["openrig", "validate", str(source), "--report", str(report)],
    )

    with pytest.raises(SystemExit) as exc:
        main()

    assert exc.value.code == 1
    payload = json.loads(report.read_text(encoding="utf-8"))
    assert payload["passed"] is False
    assert any(issue["code"] == "invalid_timestamp" for issue in payload["issues"])


def test_align_writes_csv_output(tmp_path, monkeypatch):
    left = tmp_path / "left.csv"
    right = tmp_path / "right.csv"
    output = tmp_path / "aligned.csv"
    pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], "a": [1]}).to_csv(left, index=False)
    pd.DataFrame({"timestamp": ["2025-01-01 00:00:01"], "b": [2]}).to_csv(right, index=False)
    monkeypatch.setattr(
        sys,
        "argv",
        ["openrig", "align", str(left), str(right), "--tolerance", "2s", "--output", str(output)],
    )

    main()

    result = pd.read_csv(output)
    assert result.loc[0, "b"] == 2
    assert "alignment_delta" in result.columns
