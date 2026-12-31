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
NAMING = "qiskit_iqm.component_names.v1"
VALUE_ORIGIN = (
    "simulator model inputs from the IQM fake's error profile (iqm-client); not device "
    "measurements or reported fidelities"
)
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
    for word in {getpass.getuser(), host, host.split(".")[0]}:
        if len(word) >= 3:
            assert not contains_word(content, word), "found a local name"
    assert str(Path.home()).lower() not in content.lower(), "found the home path"


def contains_word(text: str, word: str) -> bool:
    """``word`` in ``text``, ignoring case, not inside a longer run of letters and digits:
    the host name ``Mac`` is not found in ``macos-26``, but is in ``Mac.local``."""
    pattern = rf"(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def test_a_short_host_name_is_not_found_inside_a_longer_word() -> None:
    platform = '"platform": "macos-26.7.3-arm64-arm-64bit-mach-o"'
    assert not contains_word(platform, "Mac")
    assert not contains_word("macbook", "Mac")


@pytest.mark.parametrize(
    "text",
    [
        "/Users/build-host-7/dev/qivot/examples/bell.py",
        "https://build-host-7.local:8080/runs",
        "the run was recorded on build-host-7 yesterday",
        "BUILD-HOST-7",
        '"hostname": "build-host-7"',
    ],
)
def test_a_real_host_name_is_still_found(text: str) -> None:
    assert contains_word(text, "build-host-7")
    assert contains_word(text.replace("build-host-7", "Mac").replace("BUILD-HOST-7", "MAC"), "Mac")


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


def test_two_iqm_fixtures_compare_by_name(store: Path) -> None:
    # IQM-1b removed the IQM-1a withholding: the IQM-1a records compare by component name.
    c = compare_json(IQM_A, IQM_B)
    assert c["resource_naming"] == NAMING
    footprint = c["footprint"]
    assert footprint["status"] == "unchanged"
    assert footprint["qubits"]["common"] == ["QB4", "QB5"]
    assert footprint["components"] == [
        {"name": "QB4", "kind": "qubit", "baseline_index": 3, "candidate_index": 3},
        {"name": "QB5", "kind": "qubit", "baseline_index": 4, "candidate_index": 4},
    ]
    assert "notes" not in footprint and "resonators" not in footprint
    assert {op["names"][0] for op in footprint["common_operations"]} == {"QB4", "QB5"}
    hardware = c["hardware"]
    assert hardware["status"] == "unchanged"
    assert hardware["relevant_hardware_changed"] is False
    assert hardware["value_origin"] == VALUE_ORIGIN
    assert len(hardware["shared_resource_parameters"]) == 14
    assert c["baseline_footprint"]["components"] == [
        {"index": 3, "name": "QB4", "kind": "qubit"},
        {"index": 4, "name": "QB5", "kind": "qubit"},
    ]
    assert c["distribution"]["status"] in ("changed", "unchanged")
    assert c["distribution"]["tvd"] is not None
    assert c["distribution"]["sampling_floor"] is not None
    (observable,) = c["observables"]
    assert observable["status"] in ("changed", "unchanged")
    assert observable["difference"] is not None
    assert observable["difference_unavailable_reason"] is None
    assert c["policy"]["version"] == ComparisonPolicy().version
    summary = cli("compare", IQM_A, IQM_B)
    assert "  physical footprint: unchanged\n" in summary
    assert "  hardware (footprint-scoped): unchanged\n" in summary
    assert f"    values: {VALUE_ORIGIN}\n" in summary
    assert "Model-input magnitudes of footprint parameters" in summary
    assert "Calibration magnitudes" not in summary


def test_an_iqm_run_against_an_ibm_run_is_never_compared_by_index(store: Path) -> None:
    c = compare_json(IQM_A, "IBMRUNA")
    assert c["hardware"]["status"] == "not_comparable"
    assert c["hardware"]["reason"] == "cross-provider hardware comparison is not supported"
    assert c["footprint"]["status"] == "not_comparable"
    assert c["footprint"]["reason"] == (
        "the runs used different devices (iqm_fake_garnet, stub_backend); components with the "
        "same name on different devices are different hardware"
    )


def test_two_ibm_runs_are_compared_as_before(store: Path) -> None:
    c = compare_json("IBMRUNA", "IBMRUNB")
    assert "resource_naming" not in c
    assert c["footprint"]["status"] == "unchanged"
    assert "components" not in c["footprint"] and "components" not in c["baseline_footprint"]
    assert "value_origin" not in c["hardware"]
