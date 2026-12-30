"""``qivot run`` on ``iqm_fake_garnet`` and the record it stores (ADR 0014; IQM-1a)."""

import hashlib
import json
from pathlib import Path
from typing import Any
from uuid import UUID

import iqm.qiskit_iqm
import pytest
from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister
from typer.testing import CliRunner

import qivot
from qivot.adapters.qiskit_iqm.backends import FAKE_CLASSES
from qivot.adapters.qiskit_iqm.jsonable import from_jsonable
from qivot.adapters.qiskit_iqm.sdk.adapter import split_counts
from qivot.cli.app import app
from qivot.domain.run import SCHEMA_VERSION

pytestmark = pytest.mark.iqm

ROOT = Path(__file__).resolve().parents[2]
BELL = ROOT / "examples" / "bell.py"
GARNET = "iqm_fake_garnet"
runner = CliRunner()


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def run(*args: str) -> Any:
    return runner.invoke(app, ["run", *args])


def record(run_id: str) -> dict[str, Any]:
    result = runner.invoke(app, ["show", run_id, "--json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)  # type: ignore[no-any-return]


def test_a_bell_run_records_counts_with_more_than_one_outcome(store: Path) -> None:
    result = run(str(BELL), "--backend", GARNET, "--seed", "7", "--shots", "400")
    assert result.exit_code == 0, result.output
    r = record(result.stdout.strip())
    assert r["status"] == "succeeded"
    counts = r["result"]["counts"]["c"]
    assert sum(counts.values()) == 400 == r["result"]["total_shots"]
    assert len(counts) > 1
    assert counts.get("00", 0) > 100 and counts.get("11", 0) > 100


def test_the_record_of_an_iqm_fake_run(store: Path) -> None:
    result = run(str(BELL), "--backend", GARNET, "--seed", "7", "--optimization-level", "1")
    assert result.exit_code == 0, result.output
    assert result.stderr.startswith(
        "note: iqm_fake_garnet: the fake ignores a simulator seed (checked on the installed "
        "iqm-client 37.1.1); --seed set the transpiler seed only; no simulator seed is "
        "recorded\n"
    )
    r = record(result.stdout.strip())
    assert r["schema_version"] == SCHEMA_VERSION == 1
    assert r["backend"] == {
        "provider": "qiskit_iqm",
        "name": GARNET,
        "version": None,
        "num_qubits": 20,
        "is_simulator": True,
    }
    compilation = r["compilation"]
    assert compilation["compiler"]["name"] == "iqm.qiskit_iqm.transpile_to_IQM"
    assert compilation["compiler"]["version"] == "37.1.1"
    assert compilation["config"] == {"optimization_level": 1, "seed_transpiler": 7}
    output = compilation["output"]
    assert output["exporter"]["name"] == "qiskit.qasm3"
    assert output["qasm3"].startswith("OPENQASM 3.0;")
    assert output["qasm3_error"] is None
    assert compilation["layout"] is not None
    execution = r["execution"]
    assert execution["primitive"] == "iqm.qiskit_iqm.IQMFakeBackend.run"
    assert execution["config"] == {"shots": 1000, "seed_simulator": None}
    metadata = r["result"]["provider_metadata"]
    assert metadata["simulator_seed"] == {
        "honored": False,
        "note": "iqm_fake_garnet: the fake ignores a simulator seed (checked on the installed "
        "iqm-client 37.1.1); no simulator seed is recorded",
    }
    assert metadata["aer_result"]["success"] is True
    snapshot = r["backend_snapshot"]
    assert snapshot["source"] == "static_fake"
    assert snapshot["calibrated_at"] is None
    assert set(snapshot["basis_gates"]) >= {"cz", "measure", "r"}
    raw = snapshot["provider_raw"]
    assert set(raw) == {
        "qiskit_backend_name",
        "iqm_component_indexes",
        "calibration_set_id",
        "dynamic_quantum_architecture",
        "static_quantum_architecture",
        "error_profile",
    }
    assert raw["qiskit_backend_name"] == "IQMFakeGarnetBackend"
    assert raw["iqm_component_indexes"] == {str(i): f"QB{i + 1}" for i in range(20)}
    assert from_jsonable(raw["calibration_set_id"]) == UUID(int=0)
    profile = from_jsonable(raw["error_profile"])
    assert profile["name"] == "Garnet"
    assert ("QB1", "QB2") in profile["two_qubit_gate_depolarizing_error_parameters"]["cz"]
    packages = r["provenance"]["environment"]["packages"]
    assert {"iqm-client", "qiskit", "qiskit-aer"} <= set(packages)
    assert packages["qci"] == qivot.__version__


def test_the_transpiler_seed_is_honored(store: Path) -> None:
    texts = set()
    for _ in range(2):
        result = run(str(BELL), "--backend", GARNET, "--seed-transpiler", "11")
        assert result.exit_code == 0, result.output
        assert "note:" not in result.stderr
        texts.add(record(result.stdout.strip())["compilation"]["output"]["qasm3"])
    assert len(texts) == 1


@pytest.mark.parametrize("seed_args", [[], ["--seed", "7"]])
def test_an_explicit_simulator_seed_exits_2_before_loading(
    store: Path, seed_args: list[str]
) -> None:
    first = run(str(BELL), "--backend", GARNET)
    assert first.exit_code == 0, first.output
    before = hashlib.sha256((store / "qci.db").read_bytes()).hexdigest()
    result = run("absent.py", "--backend", GARNET, *seed_args, "--seed-simulator", "3")
    assert result.exit_code == 2
    assert result.stderr == (
        "error: iqm_fake_garnet: the fake ignores a simulator seed (checked on the installed "
        "iqm-client 37.1.1); remove --seed-simulator\n"
    )
    assert hashlib.sha256((store / "qci.db").read_bytes()).hexdigest() == before


def test_two_registers_give_per_register_counts(store: Path, tmp_path: Path) -> None:
    workload = tmp_path / "two_registers.py"
    workload.write_text(
        "from qiskit import ClassicalRegister, QuantumCircuit, QuantumRegister\n\n"
        "def build():\n"
        "    q = QuantumRegister(3, 'q')\n"
        "    a = ClassicalRegister(1, 'a')\n"
        "    b = ClassicalRegister(2, 'b')\n"
        "    circuit = QuantumCircuit(q, a, b, name='two_registers')\n"
        "    circuit.x(0)\n"
        "    circuit.x(2)\n"
        "    circuit.measure(0, a[0])\n"
        "    circuit.measure([1, 2], [b[0], b[1]])\n"
        "    return circuit\n"
    )
    result = run(str(workload), "--backend", GARNET, "--shots", "300", "--seed", "3")
    assert result.exit_code == 0, result.output
    counts = record(result.stdout.strip())["result"]["counts"]
    assert list(counts) == ["a", "b"]
    assert sum(counts["a"].values()) == sum(counts["b"].values()) == 300
    # a measures X|0> = 1; b measures (q1, q2) = (0, 1), written with b[1] leftmost: "10".
    assert counts["a"].get("1", 0) > 240
    assert counts["b"].get("10", 0) > 240


def test_split_counts_follows_qiskits_register_order() -> None:
    circuit = QuantumCircuit(
        QuantumRegister(3), ClassicalRegister(1, "a"), ClassicalRegister(2, "b")
    )
    assert split_counts({"10 1": 48, "00 1": 2, "10 0": 1}, circuit) == {
        "a": {"0": 1, "1": 50},
        "b": {"00": 2, "10": 49},
    }
    with pytest.raises(ValueError, match="does not match the registers"):
        split_counts({"101": 3}, circuit)


def test_counts_that_do_not_sum_to_the_shots_store_a_failed_run(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real_run = iqm.qiskit_iqm.IQMFakeBackend.run

    def short_run(self: Any, run_input: Any, **options: Any) -> Any:
        return real_run(self, run_input, shots=options["shots"] - 1)

    monkeypatch.setattr(iqm.qiskit_iqm.IQMFakeBackend, "run", short_run)
    result = run(str(BELL), "--backend", GARNET, "--shots", "100")
    assert result.exit_code == 1
    r = record(result.stdout.strip())
    assert r["status"] == "failed"
    assert r["error"]["stage"] == "execute"
    assert "counts sum to 99, not the 100 shots asked for" in r["error"]["message"]


def test_a_workload_that_cannot_compile_is_stored_failed_at_the_compile_stage(
    store: Path, tmp_path: Path
) -> None:
    workload = tmp_path / "too_large.py"
    workload.write_text(
        "from qiskit import QuantumCircuit\n\n"
        "def build():\n"
        "    circuit = QuantumCircuit(30)\n"
        "    circuit.h(range(30))\n"
        "    circuit.measure_all()\n"
        "    return circuit\n"
    )
    result = run(str(workload), "--backend", GARNET)
    assert result.exit_code == 1
    r = record(result.stdout.strip())
    assert r["status"] == "failed"
    assert r["error"]["stage"] == "compile"
    assert r["backend"]["provider"] == "qiskit_iqm"


SUPPORTED = "iqm_fake_adonis, iqm_fake_apollo, iqm_fake_aphrodite, iqm_fake_deneb, iqm_fake_garnet"


@pytest.mark.parametrize("name", ["fake_fez", "iqm_fake_garnett", "garnet"])
def test_an_unlisted_name_lists_the_names_this_environment_supports(store: Path, name: str) -> None:
    # IQM-1b, build item 5: never "install an extra" because of a mistyped or unlisted name.
    result = run(str(BELL), "--backend", name)
    assert result.exit_code == 2
    assert result.stderr == (
        f"error: unknown backend {name!r} in this environment, which supports: {SUPPORTED}. "
        "IBM backend names need a separate environment with the ibm extra.\n"
    )
    assert not store.exists()


def test_the_adapter_lists_the_five_fakes() -> None:
    assert ", ".join(FAKE_CLASSES) == SUPPORTED
