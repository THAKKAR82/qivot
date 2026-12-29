"""Write the committed IQM run fixtures, ``tests/fixtures/iqm/garnet_bell_{1,2}.json``.

Two runs of ``examples/bell.py`` on ``iqm_fake_garnet`` (transpiler seed 7, optimization level
2, 1000 shots), made through the same path as ``qivot run``: the IQM adapter from the provider
registry and ``RunService``, into a temporary store. Each record is written as
``qivot show RUN --json`` prints it.

The backend data in them is the Garnet fake's error profile and architecture, which ship with
iqm-client under Apache-2.0; nothing comes from an IQM device or service. Two fields are
replaced before writing, so the files hold no username, hostname or local path:

- ``workload.source_path``: the absolute path becomes ``examples/bell.py``;
- ``provenance.git.remote``: the remote URL, which names an account, becomes null.

``provenance.environment.config_hash`` is left as computed, so it still covers the original
environment fields (only ``platform`` and the versions are hashed, and neither is replaced).
The sampled counts, run IDs and times differ on every run: the fake ignores a simulator seed
(ADR 0014, section k), so the output is not reproducible byte for byte.

Offline: no network, no account. Needs the ``iqm`` extra, in the IQM environment, from a clean
checkout (so the git provenance says ``dirty=false``):

    PYTHONPATH=src .venv-iqm/bin/python scripts/generate_iqm_run_fixtures.py
"""

import json
import sys
import tempfile
from pathlib import Path

from qivot.cli.providers import IQM
from qivot.domain.circuit import CompileConfig
from qivot.domain.execution import ExecutionConfig
from qivot.domain.run import Run, RunStatus
from qivot.services.run_service import RunRequest, RunService
from qivot.storage.sqlite import SqliteRunRepository

ROOT = Path(__file__).resolve().parents[1]
WORKLOAD = ROOT / "examples" / "bell.py"
OUT = ROOT / "tests" / "fixtures" / "iqm"
NAMES = ("garnet_bell_1.json", "garnet_bell_2.json")
BACKEND = "iqm_fake_garnet"


def scrubbed(run: Run) -> Run:
    data = run.model_dump(mode="json")
    data["workload"]["source_path"] = WORKLOAD.relative_to(ROOT).as_posix()
    if data["provenance"]["git"] is not None:
        data["provenance"]["git"]["remote"] = None
    return Run.model_validate(data)


def main() -> int:
    missing = IQM.missing_sdk_modules()
    if missing:
        print(f"error: {IQM.extra_message}", file=sys.stderr)
        return 2
    request = RunRequest(
        workload_path=WORKLOAD,
        backend_name=BACKEND,
        compile_config=CompileConfig(optimization_level=2, seed_transpiler=7),
        execution_config=ExecutionConfig(shots=1000, seed_simulator=None),
    )
    texts: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        repository = SqliteRunRepository(Path(tmp) / "qci.db")
        try:
            for name in NAMES:
                run = RunService(IQM.adapter(), repository).run(request)
                if run.status is not RunStatus.SUCCEEDED:
                    print(f"error: the run failed: {run.error}", file=sys.stderr)
                    return 1
                if run.provenance.git is None or run.provenance.git.dirty:
                    print("error: run from a clean git checkout", file=sys.stderr)
                    return 1
                texts[name] = scrubbed(repository.get(run.run_id)).model_dump_json(indent=2)
                json.loads(texts[name])
        finally:
            repository.close()
    # Written after every run, so no file makes the checkout dirty for a later run.
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in texts.items():
        (OUT / name).write_text(text + "\n", encoding="utf-8")
        print(f"wrote {OUT / name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
