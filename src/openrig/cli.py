"""Command-line interface."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import pandas as pd

from .alignment import align_frames
from .quality import QualityConfig, validate_frame


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise ValueError(f"non-standard JSON numeric constant is not supported: {value}")


def _read_validation_input(path: str | Path) -> pd.DataFrame:
    """Read CSV or a strict JSON array of flat records without modifying the source."""
    source = Path(path)
    if source.suffix.lower() != ".json":
        return pd.read_csv(source)
    try:
        payload = json.loads(
            source.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(f"invalid JSON input: {exc}") from exc
    if not isinstance(payload, list) or not payload:
        raise ValueError("JSON input must be a non-empty array of objects")
    for index, row in enumerate(payload):
        if not isinstance(row, dict):
            raise TypeError(f"JSON row {index} must be an object")
        for key, value in row.items():
            if not isinstance(key, str):
                raise TypeError(f"JSON row {index} contains a non-string field name")
            if isinstance(value, (dict, list)):
                raise TypeError(f"JSON row {index}, field {key!r}: nested objects and arrays are not supported")
            if value is not None and not isinstance(value, (str, int, float, bool)):
                raise TypeError(f"JSON row {index}, field {key!r}: unsupported value type")
            if isinstance(value, float) and not math.isfinite(value):
                raise ValueError(f"JSON row {index}, field {key!r}: non-finite numbers are not supported")
    return pd.DataFrame.from_records(payload)


def main() -> None:
    parser = argparse.ArgumentParser(prog="openrig")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="check a CSV or JSON time-series file")
    validate.add_argument("input")
    validate.add_argument("--timestamp", default="timestamp")
    validate.add_argument("--required", default="")
    validate.add_argument("--report", default="quality-report.json")
    align = sub.add_parser("align", help="align two CSV time-series files")
    align.add_argument("left")
    align.add_argument("right")
    align.add_argument("--timestamp", default="timestamp")
    align.add_argument("--direction", choices=["nearest", "backward", "forward"], default="nearest")
    align.add_argument("--tolerance", default="1s")
    align.add_argument("--output", default="aligned.csv")
    generate = sub.add_parser("generate", help="generate synthetic sample data")
    generate.add_argument("--rows", type=int, default=100)
    generate.add_argument("--output", default="synthetic.csv")
    args = parser.parse_args()

    if args.command == "validate":
        try:
            frame = _read_validation_input(args.input)
        except (OSError, TypeError, ValueError) as exc:
            parser.error(str(exc))
        required = tuple(x.strip() for x in args.required.split(",") if x.strip())
        report = validate_frame(frame, args.timestamp, QualityConfig(required_columns=required))
        Path(args.report).write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(json.dumps(report.to_dict(), indent=2))
        raise SystemExit(0 if report.passed else 1)
    if args.command == "align":
        result = align_frames(pd.read_csv(args.left), pd.read_csv(args.right),
                              args.timestamp, args.direction, args.tolerance)
        result.to_csv(args.output, index=False)
        print(f"Wrote {len(result)} aligned rows to {args.output}")
        return
    if args.rows < 1:
        parser.error("--rows must be positive")
    frame = pd.DataFrame({
        "timestamp": pd.date_range("2025-01-01", periods=args.rows, freq="s", tz="UTC"),
        "sensor_a": range(args.rows),
        "sensor_b": [float(i) / 10 for i in range(args.rows)],
    })
    frame.to_csv(args.output, index=False)
    print(f"Wrote {len(frame)} synthetic rows to {args.output}")


if __name__ == "__main__":
    main()
