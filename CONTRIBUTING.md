# Contributing

Thanks for considering a contribution.

## Before opening an issue

- Use synthetic or otherwise authorized data only.
- Do not include customer names, well identifiers, rig telemetry, credentials, proprietary algorithms, or operational parameters.
- Describe the expected behavior, observed behavior, and a minimal reproducible example.

## Pull requests

1. Keep changes focused and explain the problem they solve.
2. Add or update tests for behavior changes.
3. Run `ruff check src tests` and `pytest`.
4. Document compatibility or behavior changes.
5. Never add automatic interpolation, source-file mutation, or equipment-control behavior without an explicit design review.

## Scope

This repository is a general-purpose data quality and timestamp alignment toolkit. Contributions must not add proprietary drilling-control logic, PLC command paths, or customer-specific datasets.
