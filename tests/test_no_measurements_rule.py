"""Qivot's rule for a circuit with no measurements (core/measurements.py; IQM-1b). SDK-free."""

from qivot.core.measurements import (
    NO_MEASUREMENTS_KEY,
    NO_MEASUREMENTS_NOTE,
    has_no_measurements,
    no_measurements_note,
    without_counts,
)
from qivot.core.ports import ExecutionOutput
from qivot.domain.circuit import CircuitSummary, Exporter
from qivot.domain.execution import ExecutionResult


def summary(op_counts: dict[str, int]) -> CircuitSummary:
    return CircuitSummary(
        num_qubits=2,
        num_clbits=2,
        depth=1,
        size=sum(op_counts.values()),
        op_counts=op_counts,
        two_qubit_gate_count=0,
        two_qubit_edges=[],
        qasm3=None,
        qasm3_error=None,
        exporter=Exporter(name="test", version="0"),
    )


def test_the_rule_applies_only_without_any_measurement() -> None:
    assert has_no_measurements(summary({"h": 1, "cx": 1}))
    assert not has_no_measurements(summary({"h": 1, "measure": 2}))
    # A measurement may sit inside a control-flow body, which op_counts does not count.
    assert not has_no_measurements(summary({"h": 1, "if_else": 1}))
    assert not has_no_measurements(summary({"box": 1}))


def test_provider_register_values_are_kept_raw_never_as_counts() -> None:
    output = ExecutionOutput(
        result=ExecutionResult(
            counts={"c": {"00": 50}}, total_shots=50, provider_metadata={"raw": 1}
        ),
        primitive="p",
        provider_job_id="j",
    )
    applied = without_counts(output)
    assert applied.result.counts == {} and applied.result.total_shots == 0
    assert applied.result.provider_metadata == {
        "raw": 1,
        NO_MEASUREMENTS_KEY: {
            "note": NO_MEASUREMENTS_NOTE,
            "unmeasured_register_values": {"c": {"00": 50}},
        },
    }
    assert (applied.primitive, applied.provider_job_id) == ("p", "j")
    assert no_measurements_note(applied.result) == NO_MEASUREMENTS_NOTE
    assert no_measurements_note(output.result) is None
    assert no_measurements_note(None) is None


def test_without_register_values_only_the_note_is_added() -> None:
    output = ExecutionOutput(
        result=ExecutionResult(counts={}, total_shots=0, provider_metadata={}),
        primitive="p",
        provider_job_id=None,
    )
    assert without_counts(output).result.provider_metadata == {
        NO_MEASUREMENTS_KEY: {"note": NO_MEASUREMENTS_NOTE}
    }
