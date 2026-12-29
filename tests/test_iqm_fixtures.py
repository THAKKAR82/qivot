"""IQM runs read without the IQM SDK, from committed fixtures (ADR 0014, section a; IQM-1a).

Provider-free: runs in both environments. In the IBM environment it shows that ``runs``,
``show`` and ``compare`` read IQM runs there; in the IQM environment, that IBM-shaped runs
read there too.
"""

import getpass
import json
import re
import socket
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from conftest import LOGICAL_BELL_QASM, physical_bell_qasm, physical_run
from qivot.cli.app import app
from qivot.domain.comparison import ComparisonPolicy
from qivot.domain.run import Run
from qivot.storage.sqlite import SqliteRunRepository

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "iqm"
NAMES = ("garnet_bell_1.json", "garnet_bell_2.json")
WITHHELD = "IQM physical resources are compared by name from IQM-1b"
runner = CliRunner()


def text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def fixture(name: str) -> Run:
    return Run.model_validate_json(text(name))


IQM_A, IQM_B = (fixture(name).run_id for name in NAMES)


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    home.mkdir()
    repository = SqliteRunRepository(home / "qci.db")
    for name in NAMES:
        repository.save(fixture(name))
    qasm = physical_bell_qasm(1, 0)
    repository.save(physical_run("IBMRUNA", qasm3=qasm, logical_qasm3=LOGICAL_BELL_QASM))
    repository.save(physical_run("IBMRUNB", qasm3=qasm, logical_qasm3=LOGICAL_BELL_QASM))
    repository.close()
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def cli(*args: str) -> str:
    result = runner.invoke(app, list(args))
    assert result.exit_code == 0, result.output
    return result.stdout


def compare_json(baseline: str, candidate: str) -> dict[str, Any]:
    out = cli("compare", baseline, candidate, "--json", "--observable", "bell=00,11")
    return json.loads(out)  # type: ignore[no-any-return]


# --- the fixtures themselves ----------------------------------------------------------------


@pytest.mark.parametrize("name", NAMES)
def test_a_fixture_is_an_iqm_fake_garnet_run_stored_as_show_json_prints_it(name: str) -> None:
    run = fixture(name)
    assert run.backend is not None and run.backend.provider == "qiskit_iqm"
    assert run.backend.name == "iqm_fake_garnet"
    assert run.schema_version == 1
    assert run.provenance.git is not None and run.provenance.git.dirty is False
    assert run.provenance.environment.packages["iqm-client"] == "37.1.1"
    assert run.model_dump_json(indent=2) + "\n" == text(name)


@pytest.mark.parametrize("name", NAMES)
def test_a_fixture_holds_no_username_hostname_or_local_path(name: str) -> None:
    content = text(name)
    run = fixture(name)
    assert run.workload.source_path == "examples/bell.py"
    assert run.provenance.git is not None and run.provenance.git.remote is None
    for pattern in (r"/Users/", r"/home/", r"[A-Za-z]:\\\\", r"/private/", r"/tmp/", r"file:"):
        assert not re.search(pattern, content), pattern
    host = socket.gethostname()
    for word in {getpass.getuser(), host, host.split(".")[0], str(Path.home())}:
        if len(word) >= 3:
            assert word.lower() not in content.lower(), "found a local name"


def test_the_fixture_folder_states_source_version_and_license() -> None:
    readme = (FIXTURES / "README.md").read_text(encoding="utf-8")
    assert "iqm-client 37.1.1" in readme
    assert "Copyright 2022 IQM Quantum Computers Oyj" in readme
    assert "Apache License, Version 2.0" in readme
    license_text = (FIXTURES / "LICENSE-iqm-client.txt").read_text(encoding="utf-8")
    assert "Apache License" in license_text and "Version 2.0, January 2004" in license_text


# --- runs and show --------------------------------------------------------------------------


def test_runs_lists_iqm_and_ibm_runs(store: Path) -> None:
    out = cli("runs")
    for run_id in (IQM_A, IQM_B, "IBMRUNA", "IBMRUNB"):
        assert run_id in out
    assert out.count("iqm_fake_garnet") == 2


@pytest.mark.parametrize("name", NAMES)
def test_show_reads_an_iqm_run(store: Path, name: str) -> None:
    run_id = fixture(name).run_id
    assert cli("show", run_id, "--json") == text(name)
    shown = cli("show", run_id)
    assert "qiskit_iqm/iqm_fake_garnet" in shown
    assert "primitive: iqm.qiskit_iqm.IQMFakeBackend.run" in shown
    assert "source: static_fake" in shown


def test_show_reads_an_ibm_run(store: Path) -> None:
    assert "stub_backend" in cli("show", "IBMRUNA")


# --- compare --------------------------------------------------------------------------------


def test_two_iqm_runs_compare_distributions_and_observables_and_withhold_resources(
    store: Path,
) -> None:
    c = compare_json(IQM_A, IQM_B)
    assert c["footprint"]["status"] == "unavailable"
    assert c["footprint"]["reason"] == WITHHELD
    assert c["hardware"]["status"] == "unavailable"
    assert c["hardware"]["reason"] == WITHHELD
    assert c["distribution"]["status"] in ("changed", "unchanged")
    assert c["distribution"]["tvd"] is not None
    assert c["distribution"]["sampling_floor"] is not None
    (observable,) = c["observables"]
    assert observable["status"] in ("changed", "unchanged")
    assert observable["difference"] is not None
    assert observable["difference_unavailable_reason"] is None
    assert c["status"] == "partially_comparable"
    assert c["policy"]["version"] == ComparisonPolicy().version
    summary = cli("compare", IQM_A, IQM_B)
    assert f"physical footprint: unavailable: {WITHHELD}" in summary
    assert f"hardware (footprint-scoped): unavailable: {WITHHELD}" in summary


def test_an_iqm_run_against_an_ibm_run_keeps_the_cross_provider_hardware_result(
    store: Path,
) -> None:
    c = compare_json(IQM_A, "IBMRUNA")
    assert c["hardware"]["status"] == "not_comparable"
    assert c["hardware"]["reason"] == "cross-provider hardware comparison is not supported"
    assert c["footprint"]["status"] == "unavailable"
    assert c["footprint"]["reason"] == WITHHELD


def test_two_ibm_runs_are_compared_as_before(store: Path) -> None:
    c = compare_json("IBMRUNA", "IBMRUNB")
    assert c["footprint"]["reason"] != WITHHELD
    assert c["footprint"]["status"] == "unchanged"
    assert c["hardware"]["reason"] != WITHHELD
