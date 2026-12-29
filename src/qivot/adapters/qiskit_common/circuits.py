"""Qiskit circuit helpers shared by the Qiskit-based adapters."""

from qiskit import QuantumCircuit

from qivot.domain.circuit import Layout


def native_circuit(handle: object) -> QuantumCircuit:
    if not isinstance(handle, QuantumCircuit):
        raise TypeError(f"expected a Qiskit QuantumCircuit handle, got {type(handle).__name__}")
    return handle


def layout_of(compiled: QuantumCircuit) -> Layout | None:
    """The physical layout the transpiler reports, or None when it reports none."""
    if compiled.layout is None:
        return None
    return Layout(
        initial=[int(q) for q in compiled.layout.initial_index_layout(filter_ancillas=True)],
        final=[int(q) for q in compiled.layout.final_index_layout()],
    )
