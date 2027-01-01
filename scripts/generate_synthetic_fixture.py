"""Write the committed SYNTHETIC calibration fixture, ``synthetic_ibm_fez.json``.

Every calibration value and every parameter date in the fixture is made up here, from a
pseudo-random generator with a fixed seed. Nothing is read from IBM, from a stored snapshot or
from an earlier fixture. The only device facts kept are structural, so that the fixture fits
runs on ``fake_fez``:

- the backend name ``ibm_fez``, because ``qivot snapshot compare-run`` and ``qivot snapshot
  ages`` match a run on ``fake_fez`` only with a snapshot of ``ibm_fez``
  (``FAKE_DEVICE_SOURCES``);
- the 156-qubit CZ coupling map, read from ``FakeFez``'s configuration, which ships with
  ``qiskit-ibm-runtime`` under Apache-2.0;
- the shape of an IBM ``properties`` and ``configuration`` document (gate names, parameter
  names, units), and the edge cases the tests read, listed in ``EDGE CASES`` below.

The two document times are kept from the first committed capture, as capture metadata, not as
calibration values: ``CAPTURED_AT`` and ``LAST_UPDATE_DATE``. The tests' as-of times are set
relative to them.

The snapshot's ``source`` is ``live_calibration``, because the commands that read this fixture
in tests accept only a live snapshot; ``fixture_origin`` is ``synthetic``, ``fixture_note``
starts with ``SYNTHETIC``, and the configuration's ``description`` says the same. The file is
written through the same path as ``qivot snapshot capture`` and ``qivot snapshot export``
(UTC normalization, lossless conversion, redaction, measurement extraction, storage, export).

Offline: no network, no account. Needs the ``ibm`` extra (for ``FakeFez``). The output is
byte-identical on every run with the same installed Qivot.

    PYTHONPATH=src .venv/bin/python scripts/generate_synthetic_fixture.py
    PYTHONPATH=src .venv/bin/python scripts/generate_synthetic_fixture.py --check
"""

import argparse
import random
import sys
import tempfile
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from qivot.adapters.qiskit_ibm.adapter_ids import PROVIDER_ID
from qivot.adapters.qiskit_ibm.live import build_captured_calibration
from qivot.adapters.qiskit_ibm.redact import redact_payload
from qivot.domain.backend import SnapshotSource
from qivot.domain.snapshot import SnapshotFixture
from qivot.services.snapshot_service import SnapshotService, fixture_text
from qivot.storage.snapshots import SqliteSnapshotRepository

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "tests" / "fixtures" / "snapshots" / "synthetic_ibm_fez.json"
SEED = 20261228
BACKEND = "ibm_fez"
BACKEND_VERSION = "0.0.0-synthetic"
N_QUBITS = 156
CAPTURED_AT = datetime(2026, 10, 10, 1, 12, 12, 959668, tzinfo=UTC)
LAST_UPDATE_DATE = datetime(2026, 10, 10, 0, 19, 17, tzinfo=UTC)
ENVIRONMENT = {name: "synthetic" for name in ("qci", "qiskit", "qiskit-ibm-runtime")}
NOTE = (
    "SYNTHETIC: made-up calibration values and dates from scripts/generate_synthetic_fixture.py "
    f"(seed {SEED}). Not IBM data and not a capture of any device. The backend name ibm_fez and "
    "FakeFez's coupling map are kept so the fixture fits runs on fake_fez; the snapshot source "
    "is live_calibration only because the commands under test read live snapshots."
)
DESCRIPTION = "SYNTHETIC: made-up calibration for tests; not an IBM device or IBM data"

# Batch measurement times, made up. T1 is the oldest; the readout batch is later than
# LAST_UPDATE_DATE and earlier than CAPTURED_AT, so parameter dates fall on both sides of it.
T1_AT = datetime(2026, 10, 9, 1, 0, tzinfo=UTC)
# T2 and one-qubit gates are measured in two batches, odd qubits first, so the oldest date
# of a group can tie on some qubits of a footprint and not on others.
T2_ODD_AT = datetime(2026, 10, 9, 2, 0, tzinfo=UTC)
T2_EVEN_AT = datetime(2026, 10, 9, 3, 0, tzinfo=UTC)
INIT_AT = datetime(2026, 10, 9, 4, 0, tzinfo=UTC)
ONE_QUBIT_GATES_ODD_AT = datetime(2026, 10, 9, 7, 0, tzinfo=UTC)
ONE_QUBIT_GATES_EVEN_AT = datetime(2026, 10, 9, 8, 30, tzinfo=UTC)
TWO_QUBIT_GATES_AT = datetime(2026, 10, 9, 14, 0, tzinfo=UTC)
GENERAL_AT = datetime(2026, 10, 9, 18, 0, tzinfo=UTC)
READOUT_AT = datetime(2026, 10, 10, 0, 45, tzinfo=UTC)

# EDGE CASES the tests read (tests/test_snapshot_fixtures.py, tests/test_snapshot_compare.py,
# tests/test_run_snapshot_compare.py, tests/test_footprint_ages.py, tests/test_preflight.py and
# the goldens under tests/golden/ages/ and tests/golden/cli/):
# - the qubits in KEEP_ALL report every qubit parameter, except that qubit 1 has no init_error,
#   so a footprint on qubits 0 and 1 holds a parameter only one of them reports. KEEP_ALL holds
#   qubits 0 and 1, the footprint of the seeded fake_fez GHZ-star run (136, 141 to 144), the
#   qubits a seeded pre-flight compilation of examples/ghz_star.py chooses on this fixture
#   (56, 61 to 64; transpiler seed 7, optimization level 2), and qubits 72 and 100;
# - elsewhere, one qubit has no T2, 39 more have no init_error, and 4 report prob_meas1_prep0
#   as the integer 0 (their readout_error still uses the drawn value);
# - gate_error is exactly 1 on both directions of four CZ connections and on qubit 72's
#   single-qubit gates other than rz, and on no qubit parameter or measure entry;
# - rz is virtual: gate_error 0 and gate_length 0, dated LAST_UPDATE_DATE;
# - properties hold rx and rzz entries that the configuration does not list (fractional gates
#   filtered from the configuration only), and gate entries for measure and reset;
# - general holds jq_/zz_ entries per connection (D14) and lf_ entries with general_qlists.
KEEP_ALL = frozenset({0, 1, 56, 61, 62, 63, 64, 72, 100, 136, 141, 142, 143, 144})
ERROR_ONE_CONNECTIONS = ((27, 28), (32, 33), (71, 72), (72, 73))
ERROR_ONE_QUBIT = 72
NO_T2 = 1
NO_INIT_ERROR = 40
NO_INIT_ERROR_ON = (1,)
INTEGER_PROB_MEAS = 4

ONE_QUBIT_GATES = ("id", "rx", "rz", "sx", "x", "xslow")
ONE_QUBIT_LENGTH_NS = {"id": 32, "rx": 32, "rz": 0, "sx": 32, "x": 32, "xslow": 128}
TWO_QUBIT_LENGTH_NS = {"cz": 72, "rzz": 72}
READOUT_LENGTH_NS = 1600
RESET_LENGTH_NS = 1920
MEASURE_GATES = ("measure", "measure_2", "measure_reset", "measure_reset_2")
RESET_GATES = ("reset", "reset_2")
BASIS_GATES = ["cz", "id", "rz", "sx", "x", "xslow"]
SUPPORTED_INSTRUCTIONS = [
    "cz",
    "id",
    "delay",
    "measure",
    "measure_reset",
    "measure_2",
    "measure_reset_2",
    "reset",
    "reset_2",
    "rz",
    "sx",
    "x",
    "if_else",
    "store",
    "xslow",
]


def coupling_map() -> list[tuple[int, int]]:
    """FakeFez's CZ coupling map: the device layout, no calibration values."""
    from qiskit_ibm_runtime.fake_provider import FakeFez

    configuration = FakeFez().configuration()
    pairs = [(int(a), int(b)) for a, b in configuration.coupling_map]
    ordered = set(pairs)
    if configuration.n_qubits != N_QUBITS or len(pairs) != len(ordered):
        raise SystemExit("FakeFez's layout is not the 156-qubit map this fixture expects")
    if any((b, a) not in ordered for a, b in ordered):
        raise SystemExit("FakeFez's coupling map does not list every connection both ways")
    return sorted(ordered)


def param(name: str, unit: str, value: float | int, at: datetime) -> dict[str, Any]:
    return {"date": at, "name": name, "unit": unit, "value": value}


def rounded(rng: random.Random, low: float, high: float, digits: int) -> float:
    return round(rng.uniform(low, high), digits)


def qubit_parameters(rng: random.Random, qubits: Iterable[int]) -> list[list[dict[str, Any]]]:
    """Every value is drawn for every qubit, so the values do not depend on which qubits lose
    a parameter; those are chosen with their own generator, outside ``KEEP_ALL``."""
    choose = random.Random(SEED + 1)
    pool = sorted(set(range(N_QUBITS)) - KEEP_ALL)
    no_t2 = set(choose.sample(pool, NO_T2))
    no_init = {*NO_INIT_ERROR_ON, *choose.sample(pool, NO_INIT_ERROR - len(NO_INIT_ERROR_ON))}
    integer_prob = set(choose.sample(pool, INTEGER_PROB_MEAS))
    out: list[list[dict[str, Any]]] = []
    for q in qubits:
        t1 = rounded(rng, 40.0, 320.0, 3)
        t2 = rounded(rng, 15.0, min(2 * t1, 300.0), 3)
        p01 = rounded(rng, 0.002, 0.04, 5)
        p10 = rounded(rng, 0.001, 0.03, 5)
        init = rounded(rng, 0.0002, 0.008, 6)
        entries = [param("T1", "us", t1, T1_AT)]
        if q not in no_t2:
            entries.append(param("T2", "us", t2, T2_ODD_AT if q % 2 else T2_EVEN_AT))
        entries += [
            param("readout_error", "", round((p01 + p10) / 2, 6), READOUT_AT),
            param("prob_meas0_prep1", "", p01, READOUT_AT),
            param("prob_meas1_prep0", "", 0 if q in integer_prob else p10, READOUT_AT),
            param("readout_length", "ns", READOUT_LENGTH_NS, READOUT_AT),
        ]
        if q not in no_init:
            entries.append(param("init_error", "", init, INIT_AT))
        out.append(entries)
    return out


def gate_entry(gate: str, qubits: list[int], parameters: list[dict[str, Any]]) -> dict[str, Any]:
    name = gate + "_".join(str(q) for q in qubits)
    return {"gate": gate, "name": name, "parameters": parameters, "qubits": qubits}


def gates(
    rng: random.Random, pairs: list[tuple[int, int]], qubits: list[list[dict[str, Any]]]
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for gate in ONE_QUBIT_GATES:
        for q in range(N_QUBITS):
            length = ONE_QUBIT_LENGTH_NS[gate]
            if gate == "rz":
                error: float = 0
                at = LAST_UPDATE_DATE
            else:
                error = 1 if q == ERROR_ONE_QUBIT else rounded(rng, 0.00008, 0.0012, 7)
                at = ONE_QUBIT_GATES_ODD_AT if q % 2 else ONE_QUBIT_GATES_EVEN_AT
            out.append(
                gate_entry(
                    gate,
                    [q],
                    [param("gate_error", "", error, at), param("gate_length", "ns", length, at)],
                )
            )
    at_one = {p for a, b in ERROR_ONE_CONNECTIONS for p in ((a, b), (b, a))}
    for gate in ("cz", "rzz"):
        connection_error: dict[tuple[int, int], float] = {}
        for a, b in pairs:
            key = (min(a, b), max(a, b))
            if key not in connection_error:
                connection_error[key] = rounded(rng, 0.0012, 0.012, 6)
            error = 1 if gate == "cz" and (a, b) in at_one else connection_error[key]
            out.append(
                gate_entry(
                    gate,
                    [a, b],
                    [
                        param("gate_error", "", error, TWO_QUBIT_GATES_AT),
                        param("gate_length", "ns", TWO_QUBIT_LENGTH_NS[gate], TWO_QUBIT_GATES_AT),
                    ],
                )
            )
    for gate in MEASURE_GATES:
        for q in range(N_QUBITS):
            parameters: list[dict[str, Any]] = []
            if gate in ("measure", "measure_2"):
                (readout,) = [e for e in qubits[q] if e["name"] == "readout_error"]
                parameters.append(param("gate_error", "", readout["value"], READOUT_AT))
            parameters.append(param("gate_length", "ns", READOUT_LENGTH_NS, READOUT_AT))
            parameters.append(param("threshold", "", rounded(rng, -0.5, 0.5, 4), READOUT_AT))
            out.append(gate_entry(gate, [q], parameters))
    for gate in RESET_GATES:
        for q in range(N_QUBITS):
            out.append(
                gate_entry(gate, [q], [param("gate_length", "ns", RESET_LENGTH_NS, READOUT_AT)])
            )
    return out


def general(
    rng: random.Random, pairs: list[tuple[int, int]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    entries: list[dict[str, Any]] = []
    for a, b in sorted({(min(a, b), max(a, b)) for a, b in pairs}):
        entries.append(param(f"jq_{a}{b}", "GHz", rounded(rng, 0.002, 0.006, 5), GENERAL_AT))
        entries.append(param(f"zz_{a}{b}", "GHz", rounded(rng, -0.0001, 0.0, 7), GENERAL_AT))
    neighbours: dict[int, list[int]] = {}
    for a, b in pairs:
        neighbours.setdefault(a, []).append(b)
    qlists: list[dict[str, Any]] = []
    for index in range(1, 21):
        chain = [rng.randrange(N_QUBITS)]
        while len(chain) < 3 + index:
            options = [n for n in sorted(neighbours[chain[-1]]) if n not in chain]
            if not options:
                break
            chain.append(rng.choice(options))
        name = f"lf_{index}"
        qlists.append({"name": name, "qubits": chain})
        entries.append(param(name, "", rounded(rng, 0.5, 0.99, 4), GENERAL_AT))
    return entries, qlists


def configuration(pairs: list[tuple[int, int]]) -> dict[str, Any]:
    single = [[q] for q in range(N_QUBITS)]
    two = [[a, b] for a, b in pairs]

    def gate(name: str, qubits: int, coupling: list[list[int]] | None) -> dict[str, Any]:
        args = ", ".join(f"q{i}" for i in range(qubits))
        entry: dict[str, Any] = {
            "name": name,
            "parameters": ["theta"] if name == "rz" else [],
            "qasm_def": f"gate {name} {args} {{ }}",
        }
        if coupling is not None:
            entry["coupling_map"] = coupling
        return entry

    return {
        "backend_name": BACKEND,
        "backend_version": BACKEND_VERSION,
        "basis_gates": BASIS_GATES,
        "conditional": False,
        "coupling_map": two,
        "credits_required": False,
        "description": DESCRIPTION,
        "dt": 5e-10,
        "dtm": 5e-10,
        "gates": [
            *(gate(name, 1, single) for name in ("id", "rz", "sx", "x", "xslow")),
            gate("cz", 2, two),
            *(gate(name, 1, None) for name in (*RESET_GATES, *MEASURE_GATES)),
        ],
        "local": False,
        "max_experiments": 300,
        "max_shots": 100000,
        "meas_map": [list(range(N_QUBITS))],
        "memory": True,
        "multi_meas_enabled": True,
        "n_qubits": N_QUBITS,
        "online_date": datetime(2026, 1, 1, tzinfo=UTC),
        "open_pulse": False,
        "processor_type": {"family": "synthetic", "revision": "0"},
        "rep_delay_range": [0.0, 0.0005],
        "default_rep_delay": 0.00025,
        "sample_name": "synthetic",
        "simulator": False,
        "supported_instructions": SUPPORTED_INSTRUCTIONS,
        "timing_constraints": {
            "acquire_alignment": 16,
            "granularity": 16,
            "min_length": 64,
            "pulse_alignment": 16,
        },
        "url": "https://example.invalid/synthetic",
    }


def properties(rng: random.Random, pairs: list[tuple[int, int]]) -> dict[str, Any]:
    qubits = qubit_parameters(rng, range(N_QUBITS))
    general_entries, qlists = general(rng, pairs)
    return {
        "backend_name": BACKEND,
        "backend_version": BACKEND_VERSION,
        "gates": gates(rng, pairs, qubits),
        "general": general_entries,
        "general_qlists": qlists,
        "last_update_date": LAST_UPDATE_DATE,
        "qubits": qubits,
    }


def fixture() -> str:
    rng = random.Random(SEED)
    pairs = coupling_map()
    result = build_captured_calibration(
        backend_name=BACKEND,
        backend_version=BACKEND_VERSION,
        source=SnapshotSource.LIVE_CALIBRATION,
        properties=properties(rng, pairs),
        configuration=configuration(pairs),
        capture_options={"use_fractional_gates": False},
        captured_at=CAPTURED_AT,
        environment=ENVIRONMENT,
    )
    with tempfile.TemporaryDirectory() as tmp:
        repository = SqliteSnapshotRepository(Path(tmp) / "qci.db")
        try:
            service = SnapshotService(repository)
            outcome = service.record(result)
            exported = service.export_fixture(
                outcome.snapshot.snapshot_id,
                redact=redact_payload,
                secrets=[],
                exportable_providers=(PROVIDER_ID,),
                note=NOTE,
            )
        finally:
            repository.close()
    labeled = SnapshotFixture.model_validate_json(exported).model_copy(
        update={"fixture_origin": "synthetic"}
    )
    return fixture_text(SnapshotFixture.model_validate(labeled.model_dump()))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument(
        "--check", action="store_true", help="compare with the committed file; write nothing"
    )
    args = parser.parse_args(argv)
    text = fixture()
    if args.check:
        same = OUTPUT.is_file() and OUTPUT.read_text(encoding="utf-8") == text
        print(f"{OUTPUT.relative_to(ROOT)}: {'identical' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)} ({len(text)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
