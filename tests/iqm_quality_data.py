"""Shared test data for IQM quality-metric snapshots (IQM-2): the made-up sets of
``tests/fixtures/iqm_quality_metrics/`` (invented values; see its README) and the committed
fake-Garnet runs of ``tests/fixtures/iqm/``. Provider-free: no IQM SDK is needed."""

import copy
import json
import re
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from qivot.adapters.qiskit_iqm.observations import captured_quality_metrics
from qivot.domain.run import Run
from qivot.services.snapshot_service import SnapshotService
from qivot.storage.snapshots import SqliteSnapshotRepository
from qivot.storage.sqlite import SqliteRunRepository

FIXTURES = Path(__file__).resolve().parent / "fixtures"
SETS = FIXTURES / "iqm_quality_metrics"
RUNS = FIXTURES / "iqm"
DEVICE = "garnet"
ENVIRONMENT = {"note": "made-up IQM quality-metric set (tests)"}
FOOTPRINT_RUN = "01MAZZKG9H26SYVBSW08E0REJG"
"""``garnet_bell_1.json``: Bell on ``iqm_fake_garnet``, using QB4 (index 3) and QB5 (4)."""
RENUMBERED_RUN = "01MAZZKG9H26SYVBSW08E0RENR"
RENUMBERING = {3: 10, 10: 3, 4: 11, 11: 4}

Document = dict[str, Any]


def document(name: str) -> Document:
    return json.loads((SETS / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def architecture() -> Document:
    return document("garnet_architecture.json")


def finalized(doc: Document) -> datetime:
    return datetime.fromisoformat(doc["end_timestamp"]).astimezone(UTC)


def run_data(name: str = "garnet_bell_1.json") -> Document:
    return json.loads((RUNS / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def renumbered(data: Document, run_id: str = RENUMBERED_RUN) -> Run:
    """The run with the components at indexes 3 and 4 moved to 10 and 11 (and back)."""
    data = copy.deepcopy(data)

    def move(index: int) -> int:
        return RENUMBERING.get(index, index)

    data["run_id"] = run_id
    raw = data["backend_snapshot"]["provider_raw"]
    raw["iqm_component_indexes"] = {
        str(move(int(k))): v for k, v in raw["iqm_component_indexes"].items()
    }
    output = data["compilation"]["output"]
    output["qasm3"] = re.sub(r"\$(\d+)", lambda m: f"${move(int(m.group(1)))}", output["qasm3"])
    layout = data["compilation"]["layout"]
    layout["initial"] = [move(i) for i in layout["initial"]]
    layout["final"] = [move(i) for i in layout["final"]]
    return Run.model_validate(data)


def save_runs(home: Path, *runs: Run) -> None:
    repository = SqliteRunRepository(home / "qci.db")
    try:
        for run in runs:
            repository.save(run)
    finally:
        repository.close()


def save_set(
    home: Path,
    doc: Document,
    captured_at: datetime,
    *,
    arch: Document | None = None,
    device: str = DEVICE,
) -> str:
    """Store one set as a snapshot captured at ``captured_at``; its snapshot ID."""
    repository = SqliteSnapshotRepository(home / "qci.db")
    try:
        outcome = SnapshotService(repository).record(
            captured_quality_metrics(
                doc,
                arch if arch is not None else architecture(),
                quantum_computer=device,
                captured_at=captured_at,
                environment=ENVIRONMENT,
            )
        )
    finally:
        repository.close()
    return outcome.snapshot.snapshot_id


def standard_store(home: Path) -> dict[str, str]:
    """The Garnet runs, a renumbered copy and sets a and b, each captured one hour after it
    was finalized. Keys: the set names and ``run``, ``renumbered``."""
    base = run_data()
    save_runs(
        home,
        Run.model_validate(base),
        Run.model_validate(run_data("garnet_bell_2.json")),
        renumbered(base),
    )
    ids = {"run": FOOTPRINT_RUN, "renumbered": RENUMBERED_RUN}
    for name in ("set_a", "set_b"):
        doc = document(f"{name}.short.json")
        ids[name] = save_set(home, doc, finalized(doc) + timedelta(hours=1))
    return ids


Edit = Callable[[Document], None]


def edited(name: str, *edits: Edit) -> Document:
    doc = document(name)
    for edit in edits:
        edit(doc)
    return doc
