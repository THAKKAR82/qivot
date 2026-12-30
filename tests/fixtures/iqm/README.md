# IQM run fixtures

`garnet_bell_1.json` and `garnet_bell_2.json` are two Qivot run records of
`examples/bell.py` on `iqm_fake_garnet`, IQM's fake Garnet backend, a local simulator.
They were written on 2026-12-28 by `scripts/generate_iqm_run_fixtures.py`, committed before
it was run (each record's git provenance names that commit, with `dirty=false`). Tests use
them to read IQM runs in the IBM environment, where the IQM SDK is not installed (ADR 0014,
section a).

The commit those records name, `0ae9677`, is a commit of the IQM-1a branch. The rebase merge
gave it a new ID on `main`: it is `9a65b5e` there, with the same tree
(`3a2bc3817f964acca4915056bb6f0bab7a04c1e1`, checked 2026-12-30). The records are kept as
they were written (user decision, 2026-12-30).

## Source and license

The backend data in each record (`backend_snapshot.provider_raw`: the error profile, the
static and dynamic quantum architectures, the calibration set ID and the qubit names) comes
from the fake backend in **iqm-client 37.1.1**, file
`iqm/qiskit_iqm/fake_backends/fake_garnet.py`:

> Copyright 2022 IQM Quantum Computers Oyj
>
> Licensed under the Apache License, Version 2.0

A copy of that license, as iqm-client 37.1.1 ships it, is in `LICENSE-iqm-client.txt`.
iqm-client ships no NOTICE file. The data is a fake's profile that ships with the package:
nothing here comes from an IQM device, an IQM account or an IQM service.

Changes made to that data: it was converted to Qivot's run record (stored JSON, through the
IQM adapter's lossless `to_jsonable`), next to the counts of one simulation each. The
counts, run IDs and times are the output of those simulations; the fake ignores a simulator
seed, so they are not reproducible.

## What was replaced

So that the files hold no username, hostname or local path, the script replaces two fields
before writing (`tests/test_iqm_fixtures.py` checks the result):

- `workload.source_path` is `examples/bell.py` instead of the absolute path;
- `provenance.git.remote` is null instead of the remote URL.

Regenerate only in a reviewed step, from a clean checkout in the IQM environment:

```bash
PYTHONPATH=src .venv-iqm/bin/python scripts/generate_iqm_run_fixtures.py
```
