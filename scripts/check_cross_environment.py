"""Check that runs stored in one environment read the same in the other (ADR 0014, section a).

The ``ibm`` and ``iqm`` extras cannot share an environment, so this drives both environments'
``qivot`` commands against one temporary store (``QIVOT_HOME``):

1. the IQM environment records runs of ``examples/bell.py``: two on ``iqm_fake_garnet``, two
   on ``iqm_fake_deneb`` and one on ``iqm_fake_adonis`` (IQM-1b);
2. the script stores a renumbered copy of the second Garnet run: the same components at other
   indexes (the fake refuses an edited profile, so the record is edited, as in
   ``tests/test_compare_by_name.py``);
3. the IBM environment records two runs on ``fake_fez``;
4. for cross-provider results (ADR 0014, "Cross-provider results"), both environments record
   an asymmetric circuit and a circuit with registers of different sizes, on ``fake_fez`` and
   on ``iqm_fake_garnet``; the IQM environment also records Bell with 4000 shots and a circuit
   with no measurements on ``iqm_fake_garnet``;
5. each environment then runs ``qivot runs``, ``qivot show`` (text and ``--json``) on every
   run, and ``qivot compare`` (summary, ``--json`` and ``--verbose``) on the Garnet pair, the
   renumbered pair, the Deneb pair, Garnet against Adonis, the IBM pair, and IQM-IBM pairs in
   both directions: Bell, the asymmetric circuit, the registers of different sizes, Bell with
   different shot counts, and Bell against the run with no measurements.
6. the script stores Qivot's four made-up IQM quality-metric sets
   (``tests/fixtures/iqm_quality_metrics/``, IQM-2) as snapshots of ``garnet``, and each
   environment runs ``qivot snapshots``, ``snapshot show`` (text and ``--json``) on each,
   ``snapshot compare`` of the first two with the Garnet footprint and the renumbered one
   (with and without ``--allow-footprint-backend-mismatch``), ``snapshot compare-run``,
   ``snapshot ages`` on a finalized and a not-finalized set, and ``qivot check`` with a value
   check and an age check (summary, ``--json`` and ``--verbose`` where the command has them).

Every output of steps 5 and 6 must be byte-identical between the two environments, except the numpy
version a comparison's sampling floor records in ``rng`` (each environment records its own),
and the store's bytes must not change during the reads. Offline: no network, no account. Run
from the checkout:

    .venv/bin/python scripts/check_cross_environment.py \\
        --ibm .venv/bin/qivot --iqm .venv-iqm/bin/qivot
"""

import argparse
import difflib
import hashlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BELL = ROOT / "examples" / "bell.py"
CREDENTIAL_VARIABLES = ("IQM_TOKEN", "IQM_TOKENS_FILE", "IQM_SERVER_URL", "QISKIT_IBM_TOKEN")


CHECK_EXIT_CODES = (0, 3, 4)
"""``qivot check``: none met, a condition met, or none met with a check not evaluated."""


def qivot(command: Path, store: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if k not in CREDENTIAL_VARIABLES}
    env["QIVOT_HOME"] = str(store)
    out = subprocess.run(
        [str(command), *args], capture_output=True, text=True, env=env, check=False
    )
    expected = CHECK_EXIT_CODES if args[:1] == ("check",) else (0,)
    if out.returncode not in expected:
        raise SystemExit(f"{command} {' '.join(args)} exited {out.returncode}:\n{out.stderr}")
    return out.stdout


def record(command: Path, store: Path, backend: str, workload: Path = BELL, *options: str) -> str:
    out = qivot(command, store, "run", str(workload), "--backend", backend, "--seed", "7", *options)
    return out.strip()


WORKLOADS = {
    "asymmetric": """
    qc = QuantumCircuit(3, 3)
    qc.x(0)
    qc.measure([0, 1, 2], [0, 1, 2])
    return qc
""",
    "registers": """
    q = QuantumRegister(5, "q")
    a = ClassicalRegister(3, "a")
    b = ClassicalRegister(2, "b")
    qc = QuantumCircuit(q, a, b)
    qc.x(q[0])
    qc.x(q[4])
    qc.measure([q[0], q[1], q[2]], a)
    qc.measure([q[3], q[4]], b)
    return qc
""",
    "no_measurements": """
    qc = QuantumCircuit(2)
    qc.h(0)
    qc.cx(0, 1)
    return qc
""",
}


def write_workloads(directory: Path) -> dict[str, Path]:
    header = "from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister\n\n\n"
    paths = {}
    for name, body in WORKLOADS.items():
        path = directory / f"{name}.py"
        path.write_text(f"{header}def build() -> QuantumCircuit:{body}", encoding="utf-8")
        paths[name] = path
    return paths


RNG_VERSION = re.compile(r'("rng": "[^"]*; numpy )[^"]+"')


def _without_rng_version(output: str) -> str:
    """A comparison records the numpy version that drew its sampling floor (``rng``); each
    environment records its own. Every number must still be equal."""
    return RNG_VERSION.sub(r'\1<version>"', output)


RENUMBERING = {3: 10, 10: 3, 4: 11, 11: 4}
"""The renumbered copy moves the components at indexes 3 and 4 (Bell on Garnet with seed 7
uses QB4 and QB5) to indexes 10 and 11, and the reverse."""


def store_renumbered(store: Path, run_id: str) -> str:
    """Store a copy of ``run_id`` with ``RENUMBERING`` applied to its map, its compiled
    circuit and its layout. Uses the checkout's own code, as the IBM environment's
    ``qivot`` does."""
    sys.path.insert(0, str(ROOT / "src"))
    from qivot.domain.run import Run
    from qivot.storage.sqlite import SqliteRunRepository

    def move(index: int) -> int:
        return RENUMBERING.get(index, index)

    repository = SqliteRunRepository(store / "qci.db")
    try:
        data = repository.get(run_id).model_dump(mode="json")
        data["run_id"] = f"{run_id[:-1]}R"
        raw = data["backend_snapshot"]["provider_raw"]
        raw["iqm_component_indexes"] = {
            str(move(int(k))): v for k, v in raw["iqm_component_indexes"].items()
        }
        output = data["compilation"]["output"]
        output["qasm3"] = re.sub(r"\$(\d+)", lambda m: f"${move(int(m.group(1)))}", output["qasm3"])
        layout = data["compilation"]["layout"]
        layout["initial"] = [move(i) for i in layout["initial"]]
        layout["final"] = [move(i) for i in layout["final"]]
        renumbered = Run.model_validate(data)
        repository.save(renumbered)
    finally:
        repository.close()
    return renumbered.run_id


IQM_SETS = ("set_a", "set_b", "set_invalid", "set_not_finalized")


def store_iqm_sets(store: Path) -> list[str]:
    """Store the made-up IQM sets, each captured one hour after it was finalized (or
    created); their snapshot IDs. Uses the checkout's own code, which needs no IQM SDK."""
    sys.path.insert(0, str(ROOT / "src"))
    import json
    from datetime import UTC, datetime, timedelta

    from qivot.adapters.qiskit_iqm.observations import captured_quality_metrics
    from qivot.services.snapshot_service import SnapshotService
    from qivot.storage.snapshots import SqliteSnapshotRepository

    sets = ROOT / "tests" / "fixtures" / "iqm_quality_metrics"
    architecture = json.loads((sets / "garnet_architecture.json").read_text(encoding="utf-8"))
    repository = SqliteSnapshotRepository(store / "qci.db")
    ids: list[str] = []
    try:
        for name in IQM_SETS:
            document = json.loads((sets / f"{name}.short.json").read_text(encoding="utf-8"))
            when = document["end_timestamp"] or document["created_timestamp"]
            captured = datetime.fromisoformat(when).astimezone(UTC) + timedelta(hours=1)
            outcome = SnapshotService(repository).record(
                captured_quality_metrics(
                    document,
                    architecture,
                    quantum_computer="garnet",
                    captured_at=captured,
                    environment={"note": "made-up IQM quality-metric set"},
                )
            )
            ids.append(outcome.snapshot.snapshot_id)
    finally:
        repository.close()
    return ids


def checks_file(directory: Path, footprint_run: str) -> Path:
    path = directory / "iqm_checks.toml"
    common = (
        f'device = "garnet"\nfootprint_run = "{footprint_run}"\n'
        'snapshot_max_age_hours = "no_limit"\n'
    )
    path.write_text(
        'schema = "qivot.checks.1"\n\n'
        '[[check]]\nname = "t1"\nkind = "calibration_value"\n'
        + common
        + 'parameter = "t1_time"\nunit = "s"\nwhen = "any_below"\nlimit = 2e-5\n\n'
        '[[check]]\nname = "age"\nkind = "calibration_age"\n'
        + common
        + 'parameter = "t1_time"\nolder_than_hours = 24\n',
        encoding="utf-8",
    )
    return path


def iqm_snapshot_reads(
    sets: list[str], garnet: str, renumbered: str, checks: Path
) -> list[list[str]]:
    a, b, _, not_finalized = sets
    reads: list[list[str]] = [["snapshots"], ["snapshots", "--backend", "garnet"]]
    for snapshot in sets:
        reads += [["snapshot", "show", snapshot], ["snapshot", "show", snapshot, "--json"]]
    as_of = ["--as-of", "2030-01-08T08:00:02+00:00"]
    for extra in ([], ["--json"], ["--verbose"]):
        for footprint in (garnet, renumbered):
            compare = ["snapshot", "compare", a, b, "--footprint-run", footprint]
            reads += [compare + extra, [*compare, "--allow-footprint-backend-mismatch", *extra]]
        reads.append(["snapshot", "compare-run", garnet, b, *extra])
        for snapshot in (b, not_finalized):
            reads.append(["snapshot", "ages", snapshot, "--footprint-run", garnet, *as_of, *extra])
        reads.append(["check", str(checks), *as_of, *extra])
    return reads


def digest(store: Path) -> str:
    return hashlib.sha256((store / "qci.db").read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--ibm", type=Path, required=True, help="the IBM environment's qivot")
    parser.add_argument("--iqm", type=Path, required=True, help="the IQM environment's qivot")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "store"
        garnet = [record(args.iqm, store, "iqm_fake_garnet") for _ in range(2)]
        deneb = [record(args.iqm, store, "iqm_fake_deneb") for _ in range(2)]
        adonis = record(args.iqm, store, "iqm_fake_adonis")
        renumbered = store_renumbered(store, garnet[1])
        iqm_runs = [*garnet, renumbered, *deneb, adonis]
        ibm_runs = [record(args.ibm, store, "fake_fez") for _ in range(2)]
        workloads = write_workloads(Path(tmp))
        asymmetric = [
            record(env, store, backend, workloads["asymmetric"])
            for env, backend in ((args.ibm, "fake_fez"), (args.iqm, "iqm_fake_garnet"))
        ]
        registers = [
            record(env, store, backend, workloads["registers"])
            for env, backend in ((args.ibm, "fake_fez"), (args.iqm, "iqm_fake_garnet"))
        ]
        more_shots = record(args.iqm, store, "iqm_fake_garnet", BELL, "--shots", "4000")
        no_measurements = record(args.iqm, store, "iqm_fake_garnet", workloads["no_measurements"])
        iqm_runs += [asymmetric[1], registers[1], more_shots, no_measurements]
        ibm_runs += [asymmetric[0], registers[0]]
        iqm_sets = store_iqm_sets(store)
        checks = checks_file(Path(tmp), garnet[0])
        reads: list[list[str]] = [["runs"]]
        for run_id in (*iqm_runs, *ibm_runs):
            reads += [["show", run_id], ["show", run_id, "--json"]]
        bell = ["--observable", "bell=00,11"]
        pairs: tuple[tuple[list[str], list[str]], ...] = (
            (garnet, bell),
            ([garnet[0], renumbered], bell),
            (deneb, bell),
            ([garnet[0], adonis], bell),
            (ibm_runs[:2], bell),
            ([garnet[0], ibm_runs[0]], bell),
            ([ibm_runs[0], garnet[0]], bell),
            (asymmetric, ["--observable", "bit0=001"]),
            (asymmetric[::-1], ["--observable", "bit0=001"]),
            (registers, []),
            (registers[::-1], []),
            ([ibm_runs[0], more_shots], bell),
            ([more_shots, ibm_runs[0]], bell),
            ([ibm_runs[0], no_measurements], []),
            ([no_measurements, ibm_runs[0]], []),
        )
        for (baseline, candidate), observables in pairs:
            for extra in ([], ["--json"], ["--verbose"]):
                reads.append(["compare", baseline, candidate, *observables, *extra])
        reads += iqm_snapshot_reads(iqm_sets, garnet[0], renumbered, checks)
        before = digest(store)
        differ: list[list[str]] = []
        numpy_only: list[list[str]] = []
        for read in reads:
            ibm_out, iqm_out = qivot(args.ibm, store, *read), qivot(args.iqm, store, *read)
            if ibm_out == iqm_out:
                status = "same"
            elif _without_rng_version(ibm_out) == _without_rng_version(iqm_out):
                status = "same, except the recorded numpy version"
                numpy_only.append(read)
            else:
                status = "DIFFERS"
            print(f"{status:8} qivot {' '.join(read)}")
            if status == "DIFFERS":
                differ.append(read)
                diff = difflib.unified_diff(
                    ibm_out.splitlines(), iqm_out.splitlines(), "ibm", "iqm", lineterm="", n=1
                )
                print("\n".join(f"         {line}" for line in list(diff)[:40]))
        unchanged = digest(store) == before
        print(f"IQM runs: {', '.join(iqm_runs)}; IBM runs: {', '.join(ibm_runs)}")
        print(f"IQM snapshots (made up): {', '.join(iqm_sets)}")
        print(
            f"{len(reads) - len(differ)} of {len(reads)} reads identical in both environments, "
            f"{len(numpy_only)} of them except the numpy version a comparison records"
        )
        print(f"store bytes unchanged by the reads: {unchanged}")
        return 0 if not differ and unchanged else 1


if __name__ == "__main__":
    sys.exit(main())
