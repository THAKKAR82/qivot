"""Provider conformance: the minimum every provider's fake backends must meet to be called
supported (docs/architecture.md, "Supported providers"; IQM-1b).

The same definitions run in both environments: on IBM fakes with ``QIVOT_TEST_PROVIDER=ibm``
and on every IQM fake with ``QIVOT_TEST_PROVIDER=iqm``. They drive ``qivot run`` with
workload files and read the stored record, so they test what Qivot stores, not an adapter
alone. Passing on a simulator does not show the same behavior on real hardware.
"""

import json
import textwrap
import warnings
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from conftest import selected_provider
from qivot.cli.app import app
from qivot.cli.providers import provider_for_backend
from qivot.core.measurements import NO_MEASUREMENTS_KEY, NO_MEASUREMENTS_NOTE
from qivot.domain.counts import BitOrder, CountsConvention

FAKES = {
    "ibm": ["fake_fez", "fake_sherbrooke"],
    "iqm": [
        "iqm_fake_adonis",
        "iqm_fake_apollo",
        "iqm_fake_aphrodite",
        "iqm_fake_deneb",
        "iqm_fake_garnet",
    ],
}[selected_provider()]
SHOTS = 400
runner = CliRunner()


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def workload(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / f"{name}.py"
    source = "from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister\n\n\n"
    source += "def build() -> QuantumCircuit:\n" + textwrap.indent(textwrap.dedent(body), "    ")
    path.write_text(source, encoding="utf-8")
    return path


def run(path: Path, backend: str, *args: str) -> Any:
    return runner.invoke(
        app, ["run", str(path), "--backend", backend, "--shots", str(SHOTS), *args]
    )


def record(result: Any) -> dict[str, Any]:
    assert result.stdout.strip(), result.output
    shown = runner.invoke(app, ["show", result.stdout.strip().splitlines()[0], "--json"])
    assert shown.exit_code == 0, shown.output
    return json.loads(shown.stdout)  # type: ignore[no-any-return]


def succeeded(result: Any) -> dict[str, Any]:
    assert result.exit_code == 0, result.output
    r = record(result)
    assert r["status"] == "succeeded"
    return r


def mostly(counts: dict[str, int], outcome: str) -> bool:
    """Simulated noise allows other outcomes; the known one holds at least 80% of the shots."""
    return counts.get(outcome, 0) >= 0.8 * sum(counts.values())


X_THEN_MEASURE = """
    qc = QuantumCircuit(1, 1)
    qc.x(0)
    qc.measure(0, 0)
    return qc
"""

ASYMMETRIC = """
    q = QuantumRegister(3, "q")
    a = ClassicalRegister(2, "a")
    b = ClassicalRegister(1, "b")
    qc = QuantumCircuit(q, a, b)
    qc.x(q[0])
    qc.x(q[2])
    qc.measure(q[0], a[1])
    qc.measure(q[1], a[0])
    qc.measure(q[2], b[0])
    return qc
"""


@pytest.mark.parametrize("backend", FAKES)
def test_a_known_answer_is_mostly_returned(home: Path, tmp_path: Path, backend: str) -> None:
    r = succeeded(run(workload(tmp_path, "x", X_THEN_MEASURE), backend, "--seed", "7"))
    counts = r["result"]["counts"]["c"]
    assert mostly(counts, "1"), counts


@pytest.mark.parametrize("backend", FAKES)
def test_several_registers_keep_register_and_bit_order(
    home: Path, tmp_path: Path, backend: str
) -> None:
    # a[1] holds q0 (1) and a[0] holds q1 (0): the bitstring of a, written a[1]a[0], is "10".
    r = succeeded(run(workload(tmp_path, "asym", ASYMMETRIC), backend, "--seed", "7"))
    counts = r["result"]["counts"]
    assert list(counts) == ["a", "b"]
    assert mostly(counts["a"], "10"), counts
    assert mostly(counts["b"], "1"), counts


ONE_REGISTER = """
    q = QuantumRegister(3, "q")
    c = ClassicalRegister(3, "c")
    qc = QuantumCircuit(q, c)
    qc.x(q[0])
    qc.measure(q[0], c[0])
    qc.measure(q[1], c[1])
    qc.measure(q[2], c[2])
    return qc
"""
ONE_REGISTER_BITS = {"c": [1, 0, 0]}

REGISTERS_OF_DIFFERENT_SIZES = """
    q = QuantumRegister(5, "q")
    a = ClassicalRegister(3, "a")
    b = ClassicalRegister(2, "b")
    qc = QuantumCircuit(q, a, b)
    qc.x(q[0])
    qc.x(q[4])
    qc.measure(q[0], a[0])
    qc.measure(q[1], a[1])
    qc.measure(q[2], a[2])
    qc.measure(q[3], b[0])
    qc.measure(q[4], b[1])
    return qc
"""
REGISTERS_OF_DIFFERENT_SIZES_BITS = {"a": [1, 0, 0], "b": [0, 1]}
"""Bit i of each register as the circuit sets it. Neither register's bits read the same in
both orders, so a flipped declaration renders other keys."""


def convention_holds(
    convention: CountsConvention, counts: dict[str, dict[str, int]], bits: dict[str, list[int]]
) -> bool:
    """Whether the stored counts hold, register by register and in most shots, the key that
    the declaration alone renders for the known bits."""
    return list(counts) == list(bits) and all(
        mostly(counts[name], convention.key(register)) for name, register in bits.items()
    )


@pytest.mark.parametrize(
    ("body", "bits"),
    [
        (ONE_REGISTER, ONE_REGISTER_BITS),
        (REGISTERS_OF_DIFFERENT_SIZES, REGISTERS_OF_DIFFERENT_SIZES_BITS),
    ],
    ids=["one_register", "registers_of_different_sizes"],
)
@pytest.mark.parametrize("backend", FAKES)
def test_the_declared_counts_convention_holds_and_a_flipped_one_does_not(
    home: Path, tmp_path: Path, backend: str, body: str, bits: dict[str, list[int]]
) -> None:
    """Cross-provider results (ADR 0014): a provider's declaration counts only if its fakes
    prove it here. The flipped declaration is the control: the check tells the orders apart."""
    declared = provider_for_backend(backend).counts_convention
    assert declared is not None, f"{backend}: its provider declares no counts convention"
    convention = declared()
    counts = succeeded(run(workload(tmp_path, "convention", body), backend, "--seed", "7"))[
        "result"
    ]["counts"]
    assert convention_holds(convention, counts, bits), counts
    flipped = convention.model_copy(
        update={
            "bit_order": BitOrder.LEFTMOST_IS_BIT_0
            if convention.bit_order is BitOrder.RIGHTMOST_IS_BIT_0
            else BitOrder.RIGHTMOST_IS_BIT_0
        }
    )
    assert not convention_holds(flipped, counts, bits), counts


@pytest.mark.parametrize("backend", FAKES)
def test_counts_sum_to_the_requested_shots(home: Path, tmp_path: Path, backend: str) -> None:
    r = succeeded(run(workload(tmp_path, "asym", ASYMMETRIC), backend, "--seed", "7"))
    assert r["execution"]["config"]["shots"] == SHOTS
    assert r["result"]["total_shots"] == SHOTS
    for register, counts in r["result"]["counts"].items():
        assert sum(counts.values()) == SHOTS, register


@pytest.mark.parametrize("backend", FAKES)
def test_stored_compile_options_were_applied(home: Path, tmp_path: Path, backend: str) -> None:
    path = workload(tmp_path, "asym", ASYMMETRIC)
    args = ("--seed-transpiler", "11", "--optimization-level", "2")
    first, second = (succeeded(run(path, backend, *args)) for _ in range(2))
    for r in (first, second):
        config = r["compilation"]["config"]
        assert (config["seed_transpiler"], config["optimization_level"]) == (11, 2)
    # The same stored seed gives the same compiled circuit: the seed reached the transpiler.
    assert first["compilation"]["output"]["qasm3"] == second["compilation"]["output"]["qasm3"]


@pytest.mark.parametrize("backend", FAKES)
def test_a_simulator_seed_is_applied_or_refused_never_stored_unapplied(
    home: Path, tmp_path: Path, backend: str
) -> None:
    path = workload(tmp_path, "x", X_THEN_MEASURE)
    reason = provider_for_backend(backend).simulator_seed_reason(backend)
    if reason is None:
        first, second = (succeeded(run(path, backend, "--seed-simulator", "5")) for _ in range(2))
        assert first["execution"]["config"]["seed_simulator"] == 5
        assert first["result"]["counts"] == second["result"]["counts"]
        return
    refused = run(path, backend, "--seed-simulator", "5")
    assert refused.exit_code == 2
    assert refused.stderr == f"error: {backend}: {reason}; remove --seed-simulator\n"
    assert not home.exists()
    r = succeeded(run(path, backend, "--seed", "5"))
    assert r["execution"]["config"]["seed_simulator"] is None
    assert r["compilation"]["config"]["seed_transpiler"] == 5


NO_MEASUREMENT_CIRCUITS = {
    "no_classical_bits": """
        qc = QuantumCircuit(2)
        qc.h(0)
        qc.cx(0, 1)
        return qc
    """,
    "classical_bits_never_written": """
        qc = QuantumCircuit(2, 2)
        qc.h(0)
        qc.cx(0, 1)
        return qc
    """,
}


@pytest.mark.parametrize("circuit", list(NO_MEASUREMENT_CIRCUITS))
@pytest.mark.parametrize("backend", FAKES)
def test_a_circuit_without_measurements_is_recorded_with_no_counts_and_a_note(
    home: Path, tmp_path: Path, backend: str, circuit: str
) -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        result = run(workload(tmp_path, circuit, NO_MEASUREMENT_CIRCUITS[circuit]), backend)
    # Qiskit's BackendSamplerV2 (IBM) warns that a circuit without classical registers gives an
    # empty result. That is what Qivot's rule records; any other warning is unexpected.
    for warning in caught:
        assert "has no output classical registers" in str(warning.message), warning
    r = succeeded(result)
    assert r["error"] is None
    assert r["result"]["counts"] == {}
    assert r["result"]["total_shots"] == 0
    note = r["result"]["provider_metadata"][NO_MEASUREMENTS_KEY]
    assert note["note"] == NO_MEASUREMENTS_NOTE
    # Values the provider returned for registers no measurement wrote are kept raw, never
    # as counts.
    assert set(note) <= {"note", "unmeasured_register_values"}
    assert f"note: {NO_MEASUREMENTS_NOTE}\n" in result.stderr
    shown = runner.invoke(app, ["show", r["run_id"]])
    assert f"  note: {NO_MEASUREMENTS_NOTE}\n" in shown.stdout


WIDE = """
    qc = QuantumCircuit(200, 1)
    qc.h(0)
    for i in range(199):
        qc.cx(i, i + 1)
    qc.measure(199, 0)
    return qc
"""


@pytest.mark.parametrize("backend", FAKES)
def test_a_provider_error_is_a_clear_message_and_the_original_is_recorded(
    home: Path, tmp_path: Path, backend: str
) -> None:
    result = run(workload(tmp_path, "wide", WIDE), backend)
    assert result.exit_code == 1
    r = record(result)
    assert r["status"] == "failed"
    error = r["error"]
    assert error["stage"] == "compile"
    # The provider's own exception type and message are kept, not replaced by Qivot's.
    assert not error["error_type"].startswith("qivot.")
    assert error["message"]
    assert result.stderr.startswith(
        f"run failed at stage 'compile': {error['error_type']}: {error['message']}\n"
        "The failed run was recorded."
    )
