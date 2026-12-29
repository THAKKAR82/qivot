"""Comparison of IQM footprints and hardware by component name (IQM-1b, F1).

Provider-free: the runs are the committed ``iqm_fake_garnet`` fixtures, edited where a case
needs another numbering, another component or another profile value (the fake itself refuses
an edited profile). The same definitions run in the IBM and IQM environments, so every case
reads the same in both.
"""

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from qivot.cli.app import app
from qivot.domain.run import Run
from qivot.storage.sqlite import SqliteRunRepository

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "iqm"
runner = CliRunner()
Edit = Callable[[dict[str, Any]], None]


def fixture_data(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


BASELINE = fixture_data("garnet_bell_1.json")
CANDIDATE = fixture_data("garnet_bell_2.json")


def variant(data: dict[str, Any], run_id: str, *edits: Edit) -> Run:
    copy = json.loads(json.dumps(data))
    copy["run_id"] = run_id
    for edit in edits:
        edit(copy)
    return Run.model_validate(copy)


def raw(data: dict[str, Any]) -> dict[str, Any]:
    return data["backend_snapshot"]["provider_raw"]  # type: ignore[no-any-return]


def renumber(moves: dict[int, int]) -> Edit:
    """Move components to other indexes: the map, the compiled circuit and the layout."""

    def edit(data: dict[str, Any]) -> None:
        def move(index: int) -> int:
            return moves.get(index, index)

        names = raw(data)["iqm_component_indexes"]
        raw(data)["iqm_component_indexes"] = {
            str(move(int(k))): v for k, v in sorted(names.items(), key=lambda kv: int(kv[0]))
        }
        output = data["compilation"]["output"]
        output["qasm3"] = re.sub(r"\$(\d+)", lambda m: f"${move(int(m.group(1)))}", output["qasm3"])
        layout = data["compilation"]["layout"]
        layout["initial"] = [move(i) for i in layout["initial"]]
        layout["final"] = [move(i) for i in layout["final"]]

    return edit


def swap_names(a: int, b: int) -> Edit:
    """Index ``a`` names the component ``b`` named, and the reverse: same indexes, other
    components."""

    def edit(data: dict[str, Any]) -> None:
        names = raw(data)["iqm_component_indexes"]
        names[str(a)], names[str(b)] = names[str(b)], names[str(a)]

    return edit


def set_t1(name: str, value: float) -> Edit:
    def edit(data: dict[str, Any]) -> None:
        raw(data)["error_profile"]["t1s"][name] = value

    return edit


def set_map(value: Any) -> Edit:
    def edit(data: dict[str, Any]) -> None:
        if value is None:
            del raw(data)["iqm_component_indexes"]
        else:
            raw(data)["iqm_component_indexes"] = value

    return edit


def set_backend_name(name: str) -> Edit:
    def edit(data: dict[str, Any]) -> None:
        data["backend"]["name"] = name

    return edit


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    home.mkdir()
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def compare(home: Path, baseline: Run, candidate: Run, *args: str) -> Any:
    repository = SqliteRunRepository(home / "qci.db")
    for run in (baseline, candidate):
        repository.save(run)
    repository.close()
    result = runner.invoke(app, ["compare", baseline.run_id, candidate.run_id, *args])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout) if "--json" in args else result.stdout


def pair(home: Path, *candidate_edits: Edit, args: tuple[str, ...] = ("--json",)) -> Any:
    return compare(
        home, variant(BASELINE, "BASE"), variant(CANDIDATE, "CAND", *candidate_edits), *args
    )


# --- renumbering --------------------------------------------------------------------------


def test_the_same_components_at_other_indexes_are_unchanged_with_a_note(home: Path) -> None:
    # QB4 and QB5 (indexes 3 and 4 in the baseline) are indexes 10 and 11 in the candidate.
    c = pair(home, renumber({3: 10, 10: 3, 4: 11, 11: 4}))
    footprint, hardware = c["footprint"], c["hardware"]
    assert footprint["status"] == "unchanged"
    assert footprint["resources_identical"] is True
    assert footprint["qubits"]["common"] == ["QB4", "QB5"]
    assert footprint["initial_layout"]["baseline"] == ["QB4", "QB5"]
    assert footprint["components"] == [
        {"name": "QB4", "kind": "qubit", "baseline_index": 3, "candidate_index": 10},
        {"name": "QB5", "kind": "qubit", "baseline_index": 4, "candidate_index": 11},
    ]
    assert footprint["notes"] == [
        "renumbered between the runs, compared by name (not a change): QB4 index 3 -> 10, "
        "QB5 index 4 -> 11"
    ]
    cz = next(op for op in footprint["common_operations"] if op["name"] == "cz")
    assert cz == {"name": "cz", "qubits": [3, 4], "names": ["QB4", "QB5"]}
    assert hardware["status"] == "unchanged"
    assert hardware["relevant_hardware_changed"] is False
    t1 = next(p for p in hardware["shared_resource_parameters"] if p["parameter"] == "t1")
    assert t1["names"] == ["QB4"] and t1["qubits"] == [3] and t1["candidate_qubits"] == [10]
    assert t1["status"] == "unchanged"


def test_a_renumbering_reads_as_a_note_in_the_summary_and_verbose_text(home: Path) -> None:
    summary = pair(home, renumber({3: 10, 10: 3, 4: 11, 11: 4}), args=())
    assert "  physical footprint: unchanged\n" in summary
    assert (
        "    note: renumbered between the runs, compared by name (not a change): QB4 index "
        "3 -> 10, QB5 index 4 -> 11\n"
    ) in summary
    assert "  hardware (footprint-scoped): unchanged\n" in summary


def test_the_verbose_text_shows_names_beside_indexes(home: Path) -> None:
    text = pair(
        home, renumber({3: 10, 10: 3, 4: 11, 11: 4}), set_t1("QB4", 1.0), args=("--verbose",)
    )
    assert "  baseline : components=[3=QB4, 4=QB5] measured=[3, 4]" in text
    assert "  candidate: components=[10=QB4, 11=QB5] measured=[10, 11]" in text
    assert "  component indexes (baseline -> candidate): QB4 3 -> 10, QB5 4 -> 11" in text
    assert "    qubit QB4 [index 3 -> 10] t1: 11555.0 -> 1.0 ns" in text


# --- same numbers, other components ---------------------------------------------------------


def test_the_same_indexes_naming_other_components_are_different(home: Path) -> None:
    # Indexes 3 and 4 name QB11 and QB12 in the candidate.
    c = pair(home, swap_names(3, 10), swap_names(4, 11))
    footprint, hardware = c["footprint"], c["hardware"]
    assert footprint["status"] == "changed"
    assert footprint["resources_identical"] is False
    assert footprint["qubits"]["baseline_only"] == ["QB4", "QB5"]
    assert footprint["qubits"]["candidate_only"] == ["QB11", "QB12"]
    assert footprint["reason"] == "physical footprints use different components"
    assert "notes" not in footprint
    assert hardware["status"] == "partially_comparable"
    assert hardware["relevant_hardware_changed"] is None
    assert hardware["shared_resource_parameters"] == []


# --- one changed profile value ------------------------------------------------------------


def test_a_changed_value_on_a_used_qubit_is_reported_by_name(home: Path) -> None:
    c = pair(home, set_t1("QB4", 12000.0))
    hardware = c["hardware"]
    assert hardware["status"] == "changed"
    assert hardware["relevant_hardware_changed"] is True
    (changed,) = [p for p in hardware["shared_resource_parameters"] if p["status"] == "changed"]
    assert changed["resource_kind"] == "qubit"
    assert changed["names"] == ["QB4"]
    assert changed["parameter"] == "t1" and changed["unit"] == "ns"
    assert (changed["baseline"], changed["candidate"], changed["delta"]) == (
        11555.0,
        12000.0,
        445.0,
    )
    assert "candidate_qubits" not in changed
    assert c["footprint"]["status"] == "unchanged"


def test_the_same_change_on_an_unused_qubit_is_not_relevant(home: Path) -> None:
    c = pair(home, set_t1("QB1", 1.0))
    hardware = c["hardware"]
    assert hardware["status"] == "unchanged"
    assert hardware["relevant_hardware_changed"] is False
    assert hardware["global_snapshot_changed"] is True
    assert all(p["names"][0] != "QB1" for p in hardware["shared_resource_parameters"])


# --- missing or damaged maps ----------------------------------------------------------------

DAMAGED = [
    (set_map(None), "the snapshot has no index-to-name map (iqm_component_indexes)"),
    (set_map(["QB1"]), "the index-to-name map is not a mapping"),
    (set_map({"x": "QB1"}), "the index-to-name map has a key 'x' that is no index"),
    (set_map({"03": "QB4"}), "the index-to-name map has a key '03' that is no index"),
    (set_map({"3": ""}), "index 3 has no component name"),
    (
        set_map({"3": "QB4", "4": "QB4"}),
        "the index-to-name map is not one-to-one: QB4 is index 3 and index 4",
    ),
    (set_map({"3": "QB4", "4": "QB99"}), "QB99 (index 4) is not in the static architecture"),
    (set_map({"3": "QB4"}), "the index-to-name map does not cover index 4"),
]


@pytest.mark.parametrize(("edit", "reason"), DAMAGED)
def test_a_missing_or_damaged_map_is_not_comparable_with_the_reason(
    home: Path, edit: Edit, reason: str
) -> None:
    c = pair(home, edit)
    expected = f"components cannot be compared by name: candidate run: {reason}"
    assert (c["footprint"]["status"], c["footprint"]["reason"]) == ("not_comparable", expected)
    assert c["hardware"]["status"] == "not_comparable"
    assert c["hardware"]["reason"] == expected
    assert c["hardware"]["shared_resource_parameters"] == []


def test_a_map_damaged_in_the_baseline_names_the_baseline(home: Path) -> None:
    c = compare(
        home, variant(BASELINE, "BASE", set_map(None)), variant(CANDIDATE, "CAND"), "--json"
    )
    assert c["footprint"]["reason"] == (
        "components cannot be compared by name: baseline run: the snapshot has no "
        "index-to-name map (iqm_component_indexes)"
    )


def test_a_missing_static_architecture_is_not_comparable(home: Path) -> None:
    def drop(data: dict[str, Any]) -> None:
        del raw(data)["static_quantum_architecture"]

    c = pair(home, drop)
    assert c["footprint"]["status"] == "not_comparable"
    assert "no static architecture" in c["footprint"]["reason"]


# --- different devices ----------------------------------------------------------------------


def test_runs_on_different_devices_never_share_hardware(home: Path) -> None:
    # Garnet and Adonis both name a qubit QB1; they are different hardware. The candidate is
    # the Garnet record labelled as an Adonis run, so every name and value is shared.
    c = pair(home, set_backend_name("iqm_fake_adonis"))
    reason = (
        "the runs used different devices (iqm_fake_garnet, iqm_fake_adonis); components with "
        "the same name on different devices are different hardware"
    )
    assert (c["footprint"]["status"], c["footprint"]["reason"]) == ("not_comparable", reason)
    assert c["hardware"]["status"] == "not_comparable"
    assert c["hardware"]["reason"] == reason
    assert c["hardware"]["shared_resource_parameters"] == []


# --- the comparison ID ----------------------------------------------------------------------


def test_the_naming_method_is_part_of_the_comparison_id(home: Path) -> None:
    from qivot.services.compare_service import comparison_id

    c = pair(home)
    assert c["resource_naming"] == "qiskit_iqm.component_names.v1"
    named = comparison_id("BASE", "CAND", c["policy_hash"], (), c["resource_naming"])
    assert c["comparison_id"] == named
    assert comparison_id("BASE", "CAND", c["policy_hash"]) != named
