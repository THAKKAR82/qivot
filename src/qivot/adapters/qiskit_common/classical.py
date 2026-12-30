"""Whether a Qiskit circuit can write a classical bit (IBM and IQM; release 0.3.0, fix 6).

Qivot's rule for a circuit with no measurements (``core/measurements.py``) removes counts. It
applies only when this module is certain that no operation of the circuit that ran can write a
classical bit. The answer comes from what each operation is, never from its name: an IBM
mid-circuit measurement is named ``measure_2``, a ``Store`` can write a classical bit while
listing none, and a control-flow body can measure. When it is not certain, the counts are kept.
"""

from qiskit import QuantumCircuit
from qiskit.circuit import Barrier, CircuitInstruction, Delay, Gate, Reset

NON_WRITING_TYPES = (Gate, Barrier, Delay, Reset)
"""Operation types that cannot write a classical bit: a gate is unitary, and a barrier, a delay
and a reset act on qubits only. Every other operation, known or not, may write one."""


def writes_no_classical_bit(circuit: QuantumCircuit) -> bool:
    """True only when certainly no operation of ``circuit`` can write a classical bit."""
    if circuit.num_clbits == 0:
        return True
    return all(_cannot_write(instruction) for instruction in circuit.data)


def _cannot_write(instruction: CircuitInstruction) -> bool:
    return not instruction.clbits and isinstance(instruction.operation, NON_WRITING_TYPES)
