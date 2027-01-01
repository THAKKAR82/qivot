"""Store Qivot's made-up IQM quality-metric sets and the two committed fake-Garnet runs in a
scratch store, for trying `snapshot show`, `snapshot compare`, `snapshot ages` and `check` on
IQM snapshots offline (IQM-2).

MADE-UP DATA: the sets in `tests/fixtures/iqm_quality_metrics/` are invented (see its README).
Nothing here reads a network or a credential. The store is the one `QIVOT_HOME` names, which
must be set, so the default store is never written::

    QIVOT_HOME=/path/to/scratch .venv/bin/python scripts/store_made_up_iqm_sets.py

Each set is captured at a made-up time one hour after it was finalized (or created).
"""

import json
import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

from qivot.adapters.qiskit_iqm.observations import captured_quality_metrics
from qivot.domain.run import Run
from qivot.services.snapshot_service import SnapshotService
from qivot.storage.location import DB_FILENAME, create_store_directory
from qivot.storage.snapshots import SqliteSnapshotRepository
from qivot.storage.sqlite import SqliteRunRepository

ROOT = Path(__file__).resolve().parent.parent
SETS = ROOT / "tests" / "fixtures" / "iqm_quality_metrics"
RUNS = ROOT / "tests" / "fixtures" / "iqm"
ENVIRONMENT = {"note": "made-up IQM quality-metric set stored by store_made_up_iqm_sets.py"}


def capture_time(document: dict[str, object]) -> datetime:
    when = document.get("end_timestamp") or document.get("created_timestamp")
    assert isinstance(when, str)
    return datetime.fromisoformat(when).astimezone(UTC) + timedelta(hours=1)


def main() -> int:
    home = os.environ.get("QIVOT_HOME")
    if not home:
        print("error: set QIVOT_HOME to a scratch directory first", file=sys.stderr)
        return 2
    directory = Path(home)
    create_store_directory(directory)
    db = directory / DB_FILENAME
    architecture = json.loads((SETS / "garnet_architecture.json").read_text(encoding="utf-8"))
    runs = SqliteRunRepository(db)
    try:
        for name in ("garnet_bell_1.json", "garnet_bell_2.json"):
            run = Run.model_validate_json((RUNS / name).read_text(encoding="utf-8"))
            runs.save(run)
            print(f"run {run.run_id} ({name})")
    finally:
        runs.close()
    snapshots = SqliteSnapshotRepository(db)
    try:
        service = SnapshotService(snapshots)
        for name in ("set_a", "set_b", "set_invalid", "set_not_finalized"):
            document = json.loads((SETS / f"{name}.short.json").read_text(encoding="utf-8"))
            outcome = service.record(
                captured_quality_metrics(
                    document,
                    architecture,
                    quantum_computer="garnet",
                    captured_at=capture_time(document),
                    environment=ENVIRONMENT,
                )
            )
            print(f"snapshot {outcome.snapshot.snapshot_id} ({name}, made up)")
    finally:
        snapshots.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
