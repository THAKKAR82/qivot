"""One rule for a circuit with no measurements, on every provider (IQM-1b, provider
conformance; docs/architecture.md).

Such a circuit is executed as asked, and the run is recorded as succeeded with no counts and
a note that the circuit has no measurements. It is never reported as a provider failure, and
counts are never invented. Some providers return values for classical registers that no
measurement wrote (an IBM fake returns all zeros); they are kept raw under the note (rule 3),
never as counts.

The rule applies only when the adapter knows that no operation of the circuit that ran can
write a classical bit (``CompiledCircuit.writes_no_classical_bit``), decided from what each
operation is, not from its name. When that is uncertain, the counts are kept (release 0.3.0,
fix 6: an IBM mid-circuit measurement is named ``measure_2``).
"""

from dataclasses import replace

from pydantic import JsonValue

from qivot.core.ports import ExecutionOutput
from qivot.domain.execution import ExecutionResult

NO_MEASUREMENTS_KEY = "qivot_no_measurements"
"""The key of the note in ``ExecutionResult.provider_metadata``: Qivot's, not the provider's."""
NO_MEASUREMENTS_NOTE = "the circuit has no measurements: no counts are recorded"


def without_counts(output: ExecutionOutput) -> ExecutionOutput:
    """The output with no counts and the note; register values the provider returned move,
    unchanged, under the note."""
    result = output.result
    note: dict[str, JsonValue] = {"note": NO_MEASUREMENTS_NOTE}
    if result.counts:
        note["unmeasured_register_values"] = {
            register: dict(counts) for register, counts in result.counts.items()
        }
    return replace(
        output,
        result=ExecutionResult(
            counts={},
            total_shots=0,
            provider_metadata={**result.provider_metadata, NO_MEASUREMENTS_KEY: note},
        ),
    )


def no_measurements_note(result: ExecutionResult | None) -> str | None:
    """The note of a run the rule applied to, else None."""
    if result is None:
        return None
    recorded = result.provider_metadata.get(NO_MEASUREMENTS_KEY)
    if isinstance(recorded, dict) and isinstance(recorded.get("note"), str):
        return str(recorded["note"])
    return None
