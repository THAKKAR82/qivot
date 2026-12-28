# Calibration fixtures

`synthetic_ibm_fez.json` is **SYNTHETIC**: every calibration value and parameter date in it is
made up by `scripts/generate_synthetic_fixture.py` from a pseudo-random generator with a fixed
seed. It is not IBM data and not a capture of any device. The file says so in
`fixture_origin` (`synthetic`), in `fixture_note` and in the configuration's `description`.

To fit runs on `fake_fez`, it keeps the backend name `ibm_fez`, the 156-qubit CZ coupling map of
`FakeFez` (which ships with `qiskit-ibm-runtime` under Apache-2.0), the shape of an IBM
calibration document, and the edge cases the tests read (listed in the script). Its snapshot
source is `live_calibration` only because the commands under test, such as
`qivot snapshot compare-run`, read live snapshots. It is written through the same path as
`qivot snapshot capture` and `qivot snapshot export`.

To regenerate it, or to check that the committed file is what the script writes (offline;
needs the `ibm` extra):

```bash
PYTHONPATH=src .venv/bin/python scripts/generate_synthetic_fixture.py --check
PYTHONPATH=src .venv/bin/python scripts/generate_synthetic_fixture.py
```

A change to the file changes the goldens under `tests/golden/ages/`,
`tests/golden/cli/compare_run/` and `tests/golden/cli/snapshot_compare/`, and the values some
tests copy from it.

**History.** Until 2026-12-28 this directory held `ibm_fez.json`, a calibration document
published by IBM for the `ibm_fez` device, captured on 2026-10-10 with `qivot snapshot capture`
and written with `qivot snapshot export`. It was removed from the current files by user
decision (D29(c) in `PLAN.md`). Older commits still contain it. That IBM data is not licensed
by this project: it is provided by IBM under IBM's own terms, and the Apache License 2.0 in
`LICENSE` covers the Qivot Authors' work only.

These files are test inputs. They are excluded from the built wheel and sdist, which
`tests/test_distribution_contents.py` checks (ADR 0009, section 1). Backfilled historical
calibration is never committed here or anywhere else (ADR 0008, D29 in `PLAN.md`), and neither
is any other calibration data read from IBM.
