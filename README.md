# OpenRig Data Toolkit

A Python toolkit for industrial time-series data quality checks and multi-source timestamp alignment.

> This project is a general-purpose data engineering utility. It does not contain rig-specific control logic, PLC integrations, customer data, or operational commands.

## Features

- Validate required columns and expected data types.
- Detect missing, duplicate, invalid, out-of-order and timezone-naive timestamps.
- Detect missing/non-numeric values, configured range violations, spikes, constant runs and stale observations.
- Align multiple time-series sources using nearest, backward or forward matching with a tolerance.
- Generate synthetic data and deterministic quality reports in JSON.
- Preserve input data: checks and alignment return new data structures and never overwrite source files.

## Install

```bash
python -m pip install .
```

For development:

```bash
python -m pip install -e ".[dev]"
pytest
```

## CLI

```bash
openrig validate samples/example.csv --timestamp timestamp --required sensor_a,sensor_b --report report.json
openrig align samples/left.csv samples/right.csv --timestamp timestamp --direction nearest --tolerance 2s --output aligned.csv
openrig generate --rows 100 --output synthetic.csv
```

## Python API

```python
import pandas as pd
from openrig import QualityConfig, validate_frame

frame = pd.read_csv("samples/example.csv")
report = validate_frame(
    frame,
    timestamp_column="timestamp",
    config=QualityConfig(required_columns=("sensor_a", "sensor_b")),
)
print(report.to_dict())
```

## Safety and data handling

- Source files are read-only from the toolkit's perspective.
- No automatic interpolation or silent correction is performed.
- Timestamp alignment is an explicit transformation; unmatched rows remain visible as nulls.
- Reports identify detected issues and do not claim that data is safe for equipment control.
- Use synthetic or otherwise authorized data in examples and tests.

## Scope

OpenRig Data Toolkit is independent of proprietary drilling and industrial control systems. It is not a controller, safety system, or substitute for engineering review.

## License

Apache-2.0. See [LICENSE](LICENSE).
