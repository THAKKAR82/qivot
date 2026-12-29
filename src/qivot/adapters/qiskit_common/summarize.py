"""Convert Qiskit circuits into provider-neutral ``CircuitSummary`` records (IBM and IQM)."""

import qiskit
from qiskit import QuantumCircuit, qasm3

from qivot.domain.circuit import CircuitSummary, Exporter

QASM3_EXPORTER = Exporter(name="qiskit.qasm3", version=qiskit.__version__)
DEFAULT_BASIS_GATES = ("U",)
"""``qiskit.qasm3.dumps``'s own default."""


def exporter_for(extra_basis_gates: tuple[str, ...]) -> Exporter:
    """The exporter, with any export option in its name (IQM-1b, F8): a gate exported as a
    basis gate is written without a definition, so the text means something else."""
    if not extra_basis_gates:
        return QASM3_EXPORTER
    gates = ",".join((*DEFAULT_BASIS_GATES, *extra_basis_gates))
    return Exporter(name=f"qiskit.qasm3 basis_gates={gates}", version=qiskit.__version__)


def summarize_circuit(
    circuit: QuantumCircuit, *, extra_basis_gates: tuple[str, ...] = ()
) -> CircuitSummary:
    """Summarize top-level instructions. Control-flow bodies are not descended into (M0).

    ``extra_basis_gates`` are exported as basis gates, without a definition, besides ``U``;
    the exporter name records them. Qiskit cannot export a gate that has no definition
    otherwise (IQM's ``move``)."""
    two_qubit_count = 0
    edges: set[tuple[int, int]] = set()
    for instruction in circuit.data:
        operation = instruction.operation
        if getattr(operation, "_directive", False) or len(instruction.qubits) != 2:
            continue
        if operation.name in {"measure", "reset", "delay"}:
            continue
        a, b = (circuit.find_bit(q).index for q in instruction.qubits)
        two_qubit_count += 1
        edges.add((min(a, b), max(a, b)))

    qasm_text: str | None
    qasm_error: str | None = None
    try:
        if extra_basis_gates:
            qasm_text = qasm3.dumps(circuit, basis_gates=(*DEFAULT_BASIS_GATES, *extra_basis_gates))
        else:
            qasm_text = qasm3.dumps(circuit)
    except Exception as exc:  # export failure is recorded, not fatal
        qasm_text = None
        qasm_error = f"{type(exc).__name__}: {exc}"

    return CircuitSummary(
        num_qubits=circuit.num_qubits,
        num_clbits=circuit.num_clbits,
        depth=circuit.depth(),
        size=circuit.size(),
        op_counts={name: int(n) for name, n in sorted(circuit.count_ops().items())},
        two_qubit_gate_count=two_qubit_count,
        two_qubit_edges=sorted(edges),
        qasm3=qasm_text,
        qasm3_error=qasm_error,
        exporter=exporter_for(extra_basis_gates),
    )
