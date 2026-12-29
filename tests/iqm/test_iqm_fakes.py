"""The five IQM fakes (IQM-1b): runs, the component map with resonators (F2), the ``move``
export option (F8), and footprint parity with what Qiskit compiled."""

import json
from collections import Counter
from pathlib import Path
from typing import Any

import iqm.qiskit_iqm
import pytest
from iqm.qiskit_iqm import transpile_to_IQM
from qiskit import QuantumCircuit
from typer.testing import CliRunner

from qivot.adapters.qiskit_iqm.backends import FAKE_CLASSES
from qivot.cli.app import app
from qivot.compare.footprint import footprint_for_run
from qivot.domain.comparison import FootprintStatus
from qivot.domain.run import Run

pytestmark = pytest.mark.iqm

ROOT = Path(__file__).resolve().parents[2]
BELL = ROOT / "examples" / "bell.py"
runner = CliRunner()


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def bell_run(backend: str) -> Run:
    result = runner.invoke(app, ["run", str(BELL), "--backend", backend, "--seed", "7"])
    assert result.exit_code == 0, result.output
    shown = runner.invoke(app, ["show", result.stdout.strip(), "--json"])
    assert shown.exit_code == 0, shown.output
    return Run.model_validate(json.loads(shown.stdout))


def compiled_operations(circuit: QuantumCircuit) -> Counter[tuple[str, tuple[int, ...]]]:
    """What Qiskit compiled, read from the circuit object rather than from Qivot's QASM."""
    found: Counter[tuple[str, tuple[int, ...]]] = Counter()
    for instruction in circuit.data:
        if instruction.operation.name == "barrier":
            continue
        qubits = tuple(circuit.find_bit(q).index for q in instruction.qubits)
        found[(instruction.operation.name, qubits)] += 1
    return found


@pytest.mark.parametrize("backend", list(FAKE_CLASSES))
def test_footprint_parity_on_every_fake(store: Path, backend: str) -> None:
    run = bell_run(backend)
    assert run.status.value == "succeeded"
    assert (
        run.result is not None
        and sum(run.result.counts["c"].values()) == run.result.total_shots == 1000
    )
    footprint = footprint_for_run(run)
    assert footprint.status is FootprintStatus.AVAILABLE, footprint.reason

    native = getattr(iqm.qiskit_iqm, FAKE_CLASSES[backend])()
    assert run.compilation is not None
    config = run.compilation.config
    circuit = QuantumCircuit(2, 2)
    circuit.h(0)
    circuit.cx(0, 1)
    circuit.measure([0, 1], [0, 1])
    compiled = transpile_to_IQM(
        circuit,
        backend=native,
        optimization_level=config.optimization_level,
        seed_transpiler=config.seed_transpiler,
    )
    stored = Counter({(op.name, op.qubits): op.count for op in footprint.operations})
    assert stored == compiled_operations(compiled)

    # Every index the footprint uses has a name, and it is the backend's own name for it.
    assert run.backend_snapshot is not None
    names = run.backend_snapshot.provider_raw["iqm_component_indexes"]
    assert isinstance(names, dict)
    for index in footprint.qubits:
        assert names[str(index)] == native.index_to_qubit_name(index)


@pytest.mark.parametrize("backend", list(FAKE_CLASSES))
def test_the_component_map_holds_qubits_then_resonators(store: Path, backend: str) -> None:
    run = bell_run(backend)
    assert run.backend_snapshot is not None and run.backend is not None
    raw = run.backend_snapshot.provider_raw
    static = raw["static_quantum_architecture"]
    assert isinstance(static, dict)
    qubits, resonators = static["qubits"], static["computational_resonators"]
    assert isinstance(qubits, list) and isinstance(resonators, list)
    expected = {str(i): name for i, name in enumerate([*qubits, *resonators])}
    assert raw["iqm_component_indexes"] == expected
    # The backend's qubit count never counts a resonator (F2).
    assert run.backend.num_qubits == len(qubits)


def test_deneb_uses_its_resonator_through_move(store: Path) -> None:
    run = bell_run("iqm_fake_deneb")
    assert run.compilation is not None and run.backend_snapshot is not None
    output = run.compilation.output
    # F8: move has no Qiskit definition, so it is exported as a basis gate, and the
    # exporter name says so.
    assert output.qasm3_error is None
    assert output.exporter.name == "qiskit.qasm3 basis_gates=U,move"
    assert output.qasm3 is not None and "move $" in output.qasm3
    footprint = footprint_for_run(run)
    names = run.backend_snapshot.provider_raw["iqm_component_indexes"]
    assert isinstance(names, dict)
    used = {names[str(i)] for i in footprint.qubits}
    assert "CR1" in used
    assert any(op.name == "move" for op in footprint.operations)


@pytest.mark.parametrize("backend", [b for b in FAKE_CLASSES if b != "iqm_fake_deneb"])
def test_fakes_without_move_keep_the_plain_exporter(store: Path, backend: str) -> None:
    run = bell_run(backend)
    assert run.compilation is not None
    assert run.compilation.output.exporter.name == "qiskit.qasm3"


def test_exported_text_differs_only_when_move_is_used() -> None:
    from qivot.adapters.qiskit_common.summarize import summarize_circuit

    circuit = QuantumCircuit(1, 1)
    circuit.x(0)
    circuit.measure(0, 0)
    plain: Any = summarize_circuit(circuit)
    assert plain.exporter.name == "qiskit.qasm3"
    assert summarize_circuit(circuit, extra_basis_gates=()).qasm3 == plain.qasm3
