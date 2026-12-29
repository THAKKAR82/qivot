"""The IQM component names and fake-profile reader on synthetic snapshots (IQM-1b). SDK-free:
runs in both environments. The snapshot follows Deneb's shape: six qubits and the
computational resonator CR1, which ``move`` and ``cz`` reach."""

from datetime import UTC, datetime
from typing import Any

import pytest

from qivot.adapters.qiskit_iqm.calibration import (
    VALUE_ORIGIN,
    IqmComponentNames,
    IqmFakeProfileReader,
)
from qivot.core.errors import ComponentMapError
from qivot.domain.backend import BackendSnapshot, SnapshotSource
from qivot.domain.comparison import ComponentKind


def items(pairs: dict[tuple[str, str], float]) -> dict[str, Any]:
    """``to_jsonable``'s encoding of a mapping with tuple keys."""
    return {"$items": [[list(k), v] for k, v in pairs.items()]}


def snapshot(**overrides: Any) -> BackendSnapshot:
    raw: dict[str, Any] = {
        "iqm_component_indexes": {"0": "QB1", "1": "QB2", "2": "CR1"},
        "static_quantum_architecture": {
            "qubits": ["QB1", "QB2"],
            "computational_resonators": ["CR1"],
        },
        "error_profile": {
            "t1s": {"QB1": 35000.0, "QB2": 34000.0, "CR1": 5400.0},
            "t2s": {"QB1": 33000.0, "QB2": 32000.0, "CR1": 10800.0},
            "single_qubit_gate_depolarizing_error_parameters": {
                "prx": {"QB1": 0.0002, "QB2": 0.0003}
            },
            "two_qubit_gate_depolarizing_error_parameters": {
                "cz": items({("QB1", "CR1"): 0.0128}),
                "move": items({("QB2", "CR1"): 0.0}),
            },
            "single_qubit_gate_durations": {"prx": 40.0},
            "two_qubit_gate_durations": {"cz": 120.0, "move": 96.0},
            "readout_errors": {"QB1": {"0": 0.02, "1": 0.03}, "QB2": {"0": 0.01, "1": 0.04}},
            "name": "Deneb-shaped",
        },
    }
    raw.update(overrides)
    return BackendSnapshot(
        source=SnapshotSource.STATIC_FAKE,
        captured_at=datetime(2026, 12, 29, tzinfo=UTC),
        basis_gates=["cz", "measure", "move", "r"],
        coupling_edges=[],
        provider_raw=raw,
    )


def values(found: Any) -> dict[str, Any]:
    return {p.name: (p.value, p.unit) for p in found.parameters}


def test_components_carry_their_kind() -> None:
    components = IqmComponentNames().components(snapshot())
    assert [(c.index, c.name, c.kind) for c in components.values()] == [
        (0, "QB1", ComponentKind.QUBIT),
        (1, "QB2", ComponentKind.QUBIT),
        (2, "CR1", ComponentKind.COMPUTATIONAL_RESONATOR),
    ]


def test_a_name_in_both_architecture_lists_is_refused() -> None:
    static = {"qubits": ["QB1", "CR1"], "computational_resonators": ["CR1"]}
    with pytest.raises(ComponentMapError, match="lists CR1 twice"):
        IqmComponentNames().components(snapshot(static_quantum_architecture=static))


def test_qubit_and_resonator_values_by_name() -> None:
    found = IqmFakeProfileReader().select(snapshot(), [0, 2], [])
    qubit, resonator = found.qubits
    assert values(qubit) == {
        "t1": (35000.0, "ns"),
        "t2": (33000.0, "ns"),
        "readout_error_given_0": (0.02, None),
        "readout_error_given_1": (0.03, None),
    }
    # A resonator has t1 and t2 in the profile, and no readout.
    assert values(resonator) == {"t1": (5400.0, "ns"), "t2": (10800.0, "ns")}


def test_r_reads_the_prx_entry() -> None:
    (r,) = IqmFakeProfileReader().select(snapshot(), [], [("r", (1,))]).operations
    assert r.available
    assert values(r) == {"depolarizing_error_parameter": (0.0003, None), "duration": (40.0, "ns")}


def test_cz_is_found_in_either_order_and_move_only_in_its_own() -> None:
    reader = IqmFakeProfileReader()
    ops = [("cz", (0, 2)), ("cz", (2, 0)), ("move", (1, 2)), ("move", (2, 1))]
    cz, cz_reversed, move, move_reversed = reader.select(snapshot(), [], ops).operations
    assert (
        values(cz)
        == values(cz_reversed)
        == {
            "depolarizing_error_parameter": (0.0128, None),
            "duration": (120.0, "ns"),
        }
    )
    # A profile value of exactly 0 is a value, not a missing one.
    assert values(move) == {"depolarizing_error_parameter": (0.0, None), "duration": (96.0, "ns")}
    assert not move_reversed.available
    assert move_reversed.note == "the fake's error profile has no move entry for CR1, QB2"


def test_measure_and_unknown_operations() -> None:
    measure, delay = (
        IqmFakeProfileReader().select(snapshot(), [], [("measure", (0,)), ("delay", (0,))])
    ).operations
    assert measure.available and measure.parameters == []
    assert measure.note == "readout values are reported under the measured qubit"
    assert not delay.available
    assert delay.note == "the fake's error profile has no values for delay"


def test_a_missing_value_is_unavailable_never_zero() -> None:
    profile = snapshot().provider_raw["error_profile"]
    assert isinstance(profile, dict)
    damaged: dict[str, Any] = {**profile}
    damaged["t1s"] = {"QB1": {"$float": "nan"}, "QB2": 1.0, "CR1": 1.0}
    (qubit,) = IqmFakeProfileReader().select(snapshot(error_profile=damaged), [0], []).qubits
    assert values(qubit)["t1"] == (None, "ns")


def test_without_a_map_everything_is_unavailable_with_the_reason() -> None:
    raw = snapshot().provider_raw
    bare = snapshot()
    bare = bare.model_copy(
        update={"provider_raw": {k: v for k, v in raw.items() if k != "iqm_component_indexes"}}
    )
    found = IqmFakeProfileReader().select(bare, [0], [("r", (0,))])
    assert not found.qubits[0].available
    assert found.operations[0].note == (
        "the snapshot has no index-to-name map (iqm_component_indexes)"
    )


def test_the_values_are_labelled_as_model_inputs() -> None:
    assert VALUE_ORIGIN == (
        "simulator model inputs from the IQM fake's error profile (iqm-client); not device "
        "measurements or reported fidelities"
    )
    assert IqmComponentNames().value_origin == VALUE_ORIGIN
