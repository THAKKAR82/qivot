"""Whether a compiled circuit can write a classical bit (qiskit_common/classical.py; release
0.3.0, fix 6). Qivot's rule for a circuit with no measurements applies only when the answer is
certain. Qiskit only: these tests run in the IBM and the IQM environment."""

from qiskit import QuantumCircuit
from qiskit.circuit import Gate, Instruction
from qiskit.circuit.classical import expr, types

from qivot.adapters.qiskit_common.classical import writes_no_classical_bit


def test_gates_barriers_delays_and_resets_write_no_classical_bit() -> None:
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.barrier()
    qc.delay(16, 0)
    qc.reset(1)
    assert writes_no_classical_bit(qc)


def test_a_circuit_without_classical_bits_writes_none() -> None:
    qc = QuantumCircuit(2)
    qc.h(0)
    assert writes_no_classical_bit(qc)


def test_a_measurement_can_write_one() -> None:
    qc = QuantumCircuit(1, 1)
    qc.measure(0, 0)
    assert not writes_no_classical_bit(qc)


def test_the_decision_is_not_made_from_names() -> None:
    """An unknown instruction with a classical bit may write it, whatever it is called, and a
    gate called "measure" is still a unitary gate."""
    other = QuantumCircuit(1, 1)
    other.append(Instruction("readout_variant", 1, 1, []), [0], [0])
    assert not writes_no_classical_bit(other)

    gate = QuantumCircuit(1, 1)
    gate.append(Gate("measure", 1, []), [0])
    assert writes_no_classical_bit(gate)


def test_a_store_to_a_classical_bit_can_write_it_while_listing_none() -> None:
    qc = QuantumCircuit(1, 1)
    qc.store(qc.clbits[0], expr.lift(True))
    assert qc.data[0].clbits == ()
    assert not writes_no_classical_bit(qc)


def test_uncertain_operations_keep_the_counts() -> None:
    """A store to a variable, a control-flow body and an unknown instruction without classical
    bits are not known to leave every classical bit unwritten."""
    variable = QuantumCircuit(1, 1)
    flag = variable.add_input("flag", types.Bool())
    variable.store(flag, expr.lift(False))
    assert not writes_no_classical_bit(variable)

    control = QuantumCircuit(1, 1)
    with control.if_test((control.clbits[0], True)):
        control.x(0)
    assert not writes_no_classical_bit(control)

    unknown = QuantumCircuit(1, 1)
    unknown.append(Instruction("vendor_op", 1, 0, []), [0])
    assert not writes_no_classical_bit(unknown)
