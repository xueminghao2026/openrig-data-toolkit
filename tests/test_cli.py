import json
import sys

import pandas as pd
import pytest

from openrig.cli import _read_validation_input, main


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
    monkeypatch.setattr(sys, "argv", ["openrig", "validate", str(source), "--report", str(report)])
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
    monkeypatch.setattr(sys, "argv", ["openrig", "align", str(left), str(right), "--tolerance", "2s", "--output", str(output)])
    main()
    result = pd.read_csv(output)
    assert result.loc[0, "b"] == 2
    assert "alignment_delta" in result.columns


def test_read_json_records(tmp_path):
    source = tmp_path / "records.json"
    source.write_text(json.dumps([{"timestamp": "2025-01-01T00:00:00Z", "sensor_a": 1, "sensor_b": 2.5}]), encoding="utf-8")
    frame = _read_validation_input(source)
    assert frame.to_dict(orient="records") == [{"timestamp": "2025-01-01T00:00:00Z", "sensor_a": 1, "sensor_b": 2.5}]


@pytest.mark.parametrize("content", [
    "{broken", "{}", "[]", '[{"timestamp": "x"}, 3]',
    '[{"timestamp": {"nested": 1}}]', '[{"timestamp": ["nested"]}]',
    '[{"value": NaN}]', '[{"value": 1, "value": 2}]',
])
def test_read_json_rejects_invalid_or_unsupported_payloads(tmp_path, content):
    source = tmp_path / "invalid.json"
    source.write_text(content, encoding="utf-8")
    with pytest.raises((TypeError, ValueError)):
        _read_validation_input(source)


def test_validate_json_cli_and_source_is_unchanged(tmp_path, monkeypatch):
    source = tmp_path / "input.json"
    original = '[{"timestamp":"2025-01-01T00:00:00Z","sensor_a":1,"sensor_b":2}]'
    source.write_text(original, encoding="utf-8")
    report = tmp_path / "report.json"
    monkeypatch.setattr(sys, "argv", ["openrig", "validate", str(source), "--required", "sensor_a,sensor_b", "--report", str(report)])
    main()
    assert json.loads(report.read_text(encoding="utf-8"))["passed"] is True
    assert source.read_text(encoding="utf-8") == original


def test_csv_reader_remains_backward_compatible(tmp_path):
    source = tmp_path / "input.csv"
    pd.DataFrame({"timestamp": ["2025-01-01T00:00:00Z"], "value": [1]}).to_csv(source, index=False)
    frame = _read_validation_input(source)
    assert list(frame.columns) == ["timestamp", "value"]
    assert frame.loc[0, "value"] == 1


def test_anomaly_fixtures_support_non_range_dataframe_index():
    source = _frame().set_axis([f"row-{i}" for i in range(8)])
    original = source.copy(deep=True)
    result, metadata = generate_anomaly_fixtures(source, seed=11)
    assert len(result) == len(source) + 1
    assert metadata
    pd.testing.assert_frame_equal(source, original)
