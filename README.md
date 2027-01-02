# OpenRig Data Toolkit

A Python toolkit for industrial time-series data quality checks and multi-source timestamp alignment.

> This project is a general-purpose data engineering utility. It does not contain rig-specific control logic, PLC integrations, customer data, or operational commands.

## Features

- Validate required columns and configured numeric fields from CSV or JSON record arrays.
- Detect missing, duplicate, invalid, out-of-order and timezone-naive timestamps.
- Detect missing/non-numeric values, configured range violations, spikes, constant runs and stale observations.
- Align multiple CSV time-series sources using nearest, backward or forward matching with a tolerance.
- Report the matched right-side timestamp and signed alignment delta; unmatched rows remain visible.
- Generate synthetic sample data and deterministic anomaly fixtures for tests and examples.
- Write validation reports as JSON.
- Preserve input data: validation and anomaly fixture generation do not modify source files.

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
# CSV validation (backward compatible)
openrig validate samples/example.csv --timestamp timestamp --required sensor_a,sensor_b --report report.json

# JSON validation: a non-empty array of flat objects with scalar values
openrig validate samples/example.json --timestamp timestamp --required sensor_a,sensor_b --report report.json

# CSV-to-CSV timestamp alignment
openrig align samples/left.csv samples/right.csv --timestamp timestamp --direction nearest --tolerance 2s --output aligned.csv

# Generate a clean synthetic CSV sample
openrig generate --rows 100 --output synthetic.csv
```

JSON validation accepts a top-level non-empty array. Each element must be an object; field names must be strings and values must be strings, numbers, booleans, or null. Nested arrays/objects, duplicate object keys, NaN and Infinity are rejected. JSON input is supported for validation; alignment remains CSV-based.

## Python API

```python
import pandas as pd
from openrig import QualityConfig, validate_frame
from openrig.synthetic import generate_anomaly_fixtures

frame = pd.read_csv("samples/example.csv")
report = validate_frame(
    frame,
    timestamp_column="timestamp",
    config=QualityConfig(required_columns=("sensor_a", "sensor_b")),
)
print(report.to_dict())

# Build a deterministic synthetic fixture; the input frame is not changed.
fixture, metadata = generate_anomaly_fixtures(frame, seed=7)
print(metadata)
```

Supported synthetic anomaly fixture types: `missing`, `duplicate`, `out_of_order`, `spike`, `constant_run`, and `out_of_range`. The function returns a new DataFrame and metadata describing each injected change. These fixtures are for tests/examples, not operational simulation or data correction.

## Safety and data handling

- Source files are read-only from the toolkit's perspective.
- No automatic interpolation or silent correction is performed.
- Timestamp alignment is an explicit transformation; unmatched rows remain visible as nulls.
- Alignment normalizes timestamps to UTC. Timezone-aware values are converted to UTC; timezone-naive values are interpreted as UTC, not localized to the machine's timezone. Validate source timezone information before alignment when naive timestamps may represent another timezone. The validator flags timezone-naive timestamps.
- Alignment deltas are signed differences (matched right timestamp minus left timestamp), not corrected measurements.
- Reports identify detected issues and do not claim that data is safe for equipment control.
- Use synthetic or otherwise authorized data in examples and tests.

## Scope

OpenRig Data Toolkit is independent of proprietary drilling and industrial control systems. It is not a controller, safety system, or substitute for engineering review.

## License

Apache-2.0. See [LICENSE](LICENSE).
