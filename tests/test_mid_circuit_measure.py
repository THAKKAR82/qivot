"""IBM's mid-circuit measurement, named ``measure_2`` (qiskit-ibm-runtime's
``MidCircuitMeasure``), writes a classical bit, so Qivot keeps its counts (release 0.3.0, fix
6). Offline, Qiskit Aer cannot execute ``measure_2`` (``AerError: unknown instruction:
measure_2``), so these tests go as far as is possible without a device: the IBM adapter's own
compilation against ``fake_kingston``, whose target lists ``measure_2``, then a stub execution
that returns counts."""

from pathlib import Path

import pytest
from qiskit import QuantumCircuit
from qiskit_ibm_runtime.circuit import MidCircuitMeasure

from conftest import StubExecutor
from qivot.adapters.qiskit_common.classical import writes_no_classical_bit
from qivot.adapters.qiskit_ibm.adapter import QiskitIbmAdapter
from qivot.core.measurements import no_measurements_note
from qivot.domain.circuit import CompileConfig
from qivot.domain.execution import ExecutionConfig
from qivot.domain.run import RunStatus
from qivot.services.run_service import RunRequest, RunService
from qivot.storage.sqlite import SqliteRunRepository

pytestmark = pytest.mark.ibm

WORKLOAD = """\
from qiskit import QuantumCircuit
from qiskit_ibm_runtime.circuit import MidCircuitMeasure


def build() -> QuantumCircuit:
    qc = QuantumCircuit(2, 2, name="mid_circuit_measure")
    qc.x(0)
    qc.append(MidCircuitMeasure(), [0], [0])
    qc.append(MidCircuitMeasure(), [1], [1])
    return qc
"""


class IbmCompilationStubExecution:
    """The IBM adapter's loader, catalog and compiler, with a stub execution."""

    provider_id = "qiskit_ibm"
    relevant_packages: tuple[str, ...] = ()

    def __init__(self) -> None:
        ibm = QiskitIbmAdapter()
        self.loader = ibm.loader
        self.catalog = ibm.catalog
        self.compiler = ibm.compiler
        self.executor = StubExecutor()


def test_measure_2_can_write_a_classical_bit() -> None:
    qc = QuantumCircuit(1, 1)
    qc.append(MidCircuitMeasure(), [0], [0])
    assert qc.count_ops() == {"measure_2": 1}
    assert not writes_no_classical_bit(qc)


def test_a_run_with_only_measure_2_keeps_its_counts(
    tmp_path: Path, repo: SqliteRunRepository
) -> None:
    workload = tmp_path / "mid_circuit_measure.py"
    workload.write_text(WORKLOAD, encoding="utf-8")
    run = RunService(IbmCompilationStubExecution(), repo).run(
        RunRequest(
            workload_path=workload,
            backend_name="fake_kingston",
            compile_config=CompileConfig(optimization_level=1, seed_transpiler=7),
            execution_config=ExecutionConfig(shots=10, seed_simulator=7),
            tags={},
        )
    )
    assert run.status is RunStatus.SUCCEEDED
    assert run.compilation is not None and run.result is not None
    ops = run.compilation.output.op_counts
    assert ops.get("measure_2") == 2 and "measure" not in ops
    assert run.result.counts == {"c": {"00": 10}} and run.result.total_shots == 10
    assert no_measurements_note(run.result) is None
