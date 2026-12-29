"""``qivot compare`` of real IQM fake runs by component name (IQM-1b, F1 and F2)."""

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from qivot.cli.app import app

pytestmark = pytest.mark.iqm

ROOT = Path(__file__).resolve().parents[2]
BELL = ROOT / "examples" / "bell.py"
runner = CliRunner()


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def run(backend: str, seed: str = "7") -> str:
    result = runner.invoke(app, ["run", str(BELL), "--backend", backend, "--seed", seed])
    assert result.exit_code == 0, result.output
    return result.stdout.strip()


def compare(*args: str) -> Any:
    result = runner.invoke(app, ["compare", *args])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout) if "--json" in args else result.stdout


def test_two_deneb_runs_name_the_resonator_and_never_call_it_a_qubit(store: Path) -> None:
    a, b = run("iqm_fake_deneb"), run("iqm_fake_deneb")
    c = compare(a, b, "--json")
    footprint, hardware = c["footprint"], c["hardware"]
    assert footprint["status"] == "unchanged"
    assert "CR1" not in footprint["qubits"]["common"]
    assert footprint["resonators"]["common"] == ["CR1"]
    cr1 = next(row for row in footprint["components"] if row["name"] == "CR1")
    assert cr1 == {
        "name": "CR1",
        "kind": "computational_resonator",
        "baseline_index": 6,
        "candidate_index": 6,
    }
    assert hardware["status"] == "unchanged"
    resonator = [p for p in hardware["shared_resource_parameters"] if p["names"] == ["CR1"]]
    assert {p["parameter"] for p in resonator} == {"t1", "t2"}
    assert {p["resource_kind"] for p in resonator} == {"computational_resonator"}
    assert any(p["operation"] == "move" for p in hardware["shared_resource_parameters"])

    verbose = compare(a, b, "--verbose")
    assert "6=CR1 (computational resonator)" in verbose
    assert "computational resonators: common=['CR1']" in verbose
    assert "qubit CR1" not in verbose
    summary = compare(a, b)
    assert "qubit CR1" not in summary
    assert "computational_resonator t1 [ns]" in summary


def test_garnet_against_adonis_is_not_comparable(store: Path) -> None:
    garnet, adonis = run("iqm_fake_garnet"), run("iqm_fake_adonis")
    c = compare(garnet, adonis, "--json")
    reason = (
        "the runs used different devices (iqm_fake_garnet, iqm_fake_adonis); components with "
        "the same name on different devices are different hardware"
    )
    assert (c["footprint"]["status"], c["footprint"]["reason"]) == ("not_comparable", reason)
    assert (c["hardware"]["status"], c["hardware"]["reason"]) == ("not_comparable", reason)
    assert c["hardware"]["shared_resource_parameters"] == []
