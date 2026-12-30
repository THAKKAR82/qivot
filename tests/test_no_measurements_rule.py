"""Qivot's rule for a circuit with no measurements (core/measurements.py; IQM-1b). SDK-free.

The rule applies only when the adapter knows that no operation of the compiled circuit can
write a classical bit (release 0.3.0, fix 6); the stub adapter states it directly here, and
tests/test_classical_writes.py checks how the Qiskit adapters decide it.
"""

import dataclasses
from pathlib import Path

from conftest import StubAdapter, StubCompiler
from qivot.core.measurements import (
    NO_MEASUREMENTS_KEY,
    NO_MEASUREMENTS_NOTE,
    no_measurements_note,
    without_counts,
)
from qivot.core.ports import CompiledCircuit, ExecutionOutput, LoadedWorkload, ResolvedBackend
from qivot.domain.circuit import CompileConfig
from qivot.domain.execution import ExecutionConfig, ExecutionResult
from qivot.domain.run import RunStatus
from qivot.services.run_service import RunRequest, RunService
from qivot.storage.sqlite import SqliteRunRepository


class FlaggedCompiler(StubCompiler):
    """The stub compiler, stating whether no operation can write a classical bit."""

    def __init__(self, writes_no_classical_bit: bool) -> None:
        self.flag = writes_no_classical_bit

    def compile(
        self, workload: LoadedWorkload, backend: ResolvedBackend, config: CompileConfig
    ) -> CompiledCircuit:
        compiled = super().compile(workload, backend, config)
        return dataclasses.replace(compiled, writes_no_classical_bit=self.flag)


def _run(tmp_path: Path, repo: SqliteRunRepository, flag: bool | None) -> ExecutionResult:
    adapter = StubAdapter()
    if flag is not None:
        adapter.compiler = FlaggedCompiler(flag)
    request = RunRequest(
        workload_path=tmp_path / "workload.py",
        backend_name="stub_backend",
        compile_config=CompileConfig(optimization_level=1, seed_transpiler=3),
        execution_config=ExecutionConfig(shots=10, seed_simulator=3),
        tags={},
    )
    run = RunService(adapter, repo).run(request)
    assert run.status is RunStatus.SUCCEEDED
    assert run.result is not None
    return run.result


def test_the_rule_applies_only_when_no_operation_can_write_a_classical_bit(
    tmp_path: Path, repo: SqliteRunRepository
) -> None:
    applied = _run(tmp_path, repo, True)
    assert applied.counts == {} and applied.total_shots == 0
    assert no_measurements_note(applied) == NO_MEASUREMENTS_NOTE


def test_when_an_operation_can_write_a_classical_bit_the_counts_are_kept(
    tmp_path: Path, repo: SqliteRunRepository
) -> None:
    kept = _run(tmp_path, repo, False)
    assert kept.counts == {"c": {"00": 10}} and kept.total_shots == 10
    assert no_measurements_note(kept) is None


def test_by_default_it_is_uncertain_and_the_counts_are_kept(
    tmp_path: Path, repo: SqliteRunRepository
) -> None:
    """An adapter that says nothing has not shown that no operation can write a bit."""
    kept = _run(tmp_path, repo, None)
    assert kept.counts == {"c": {"00": 10}}
    assert no_measurements_note(kept) is None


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
