"""IQM component names and the fake-profile reader (IQM-1b; ADR 0014, F1). SDK-free: both
read a stored snapshot only, so every environment compares IQM runs the same way.

A snapshot of an IQM fake stores the index-to-name map (``iqm_component_indexes``), the
static architecture (which names are qubits and which are computational resonators) and the
fake's error profile. The error profile holds the inputs of the fake's noise model, written
into iqm-client: they are neither device measurements nor reported fidelities, and the reader
labels them so (``VALUE_ORIGIN``).
"""

import math
from collections.abc import Mapping, Sequence
from typing import Any

from qivot.adapters.qiskit_iqm.jsonable import from_jsonable
from qivot.core.errors import ComponentMapError
from qivot.domain.backend import BackendSnapshot
from qivot.domain.comparison import (
    CalibrationValue,
    ComponentKind,
    FootprintCalibration,
    NamedComponent,
    OperationCalibration,
    QubitCalibration,
)

NAMING_METHOD = "qiskit_iqm.component_names.v1"
VALUE_ORIGIN = (
    "simulator model inputs from the IQM fake's error profile (iqm-client); not device "
    "measurements or reported fidelities"
)

PROFILE_GATES: Mapping[str, str] = {"r": "prx", "cz": "cz", "move": "move"}
"""Qiskit operation name -> the gate name the error profile uses."""
SYMMETRIC_GATES = frozenset({"cz"})
"""Gates whose profile entry may be stored in either qubit order. ``move`` is directional."""

_MEASURE_NOTE = "readout values are reported under the measured qubit"


def _components_raw(snapshot: BackendSnapshot) -> Any:
    raw = snapshot.provider_raw.get("iqm_component_indexes")
    if raw is None:
        raise ComponentMapError("the snapshot has no index-to-name map (iqm_component_indexes)")
    if not isinstance(raw, Mapping):
        raise ComponentMapError("the index-to-name map is not a mapping")
    return raw


def _kinds(snapshot: BackendSnapshot) -> dict[str, ComponentKind]:
    static = snapshot.provider_raw.get("static_quantum_architecture")
    if not isinstance(static, Mapping):
        raise ComponentMapError("the snapshot has no static architecture to tell component kinds")
    kinds: dict[str, ComponentKind] = {}
    for field, kind in (
        ("qubits", ComponentKind.QUBIT),
        ("computational_resonators", ComponentKind.COMPUTATIONAL_RESONATOR),
    ):
        names = static.get(field)
        if not isinstance(names, list):
            raise ComponentMapError(f"the static architecture's {field} is not a list of names")
        for name in names:
            if not isinstance(name, str):
                raise ComponentMapError(f"the static architecture's {field} has a non-name")
            if name in kinds:
                raise ComponentMapError(f"the static architecture lists {name} twice")
            kinds[name] = kind
    return kinds


class IqmComponentNames:
    """Reads a snapshot's index-to-name map and checks it is complete and one-to-one."""

    method = NAMING_METHOD
    value_origin: str | None = VALUE_ORIGIN

    def components(self, snapshot: BackendSnapshot) -> dict[int, NamedComponent]:
        raw = _components_raw(snapshot)
        kinds = _kinds(snapshot)
        found: dict[int, NamedComponent] = {}
        index_of: dict[str, int] = {}
        for key, name in raw.items():
            if not (isinstance(key, str) and key.isdecimal() and key == str(int(key))):
                raise ComponentMapError(f"the index-to-name map has a key {key!r} that is no index")
            if not isinstance(name, str) or not name:
                raise ComponentMapError(f"index {key} has no component name")
            index = int(key)
            if name in index_of:
                raise ComponentMapError(
                    f"the index-to-name map is not one-to-one: {name} is index "
                    f"{index_of[name]} and index {index}"
                )
            kind = kinds.get(name)
            if kind is None:
                raise ComponentMapError(f"{name} (index {index}) is not in the static architecture")
            index_of[name] = index
            found[index] = NamedComponent(index=index, name=name, kind=kind)
        return found


def _number(raw: Any) -> float | None:
    """A finite number, else None: missing, non-finite (decoded from ``$float``) or not a
    number is unavailable, never zero."""
    if isinstance(raw, bool) or not isinstance(raw, int | float) or not math.isfinite(raw):
        return None
    return float(raw)


def _value(name: str, raw: Any, unit: str | None) -> CalibrationValue:
    return CalibrationValue(name=name, value=_number(raw), unit=unit)


def _get(mapping: Any, *keys: Any) -> Any:
    for key in keys:
        if not isinstance(mapping, Mapping):
            return None
        mapping = mapping.get(key)
    return mapping


_COMPONENT_PARAMETERS: tuple[tuple[str, str, tuple[str, ...], str | None], ...] = (
    ("t1", "t1s", (), "ns"),
    ("t2", "t2s", (), "ns"),
    # readout_errors[name]["0"] is P(not 0 | prepared 0); ["1"] is P(not 1 | prepared 1).
    ("readout_error_given_0", "readout_errors", ("0",), None),
    ("readout_error_given_1", "readout_errors", ("1",), None),
)
"""(parameter, error-profile table, keys under the component, unit). A parameter is listed
for a component its table names: a resonator has t1 and t2 but no readout."""


def _component_parameters(
    profile: Mapping[str, Any], component: NamedComponent
) -> list[CalibrationValue]:
    found = []
    for parameter, table, keys, unit in _COMPONENT_PARAMETERS:
        entries = profile.get(table)
        if isinstance(entries, Mapping) and component.name in entries:
            found.append(_value(parameter, _get(entries, component.name, *keys), unit))
    return found


def _operation_parameters(
    profile: Mapping[str, Any], operation: str, names: tuple[str, ...]
) -> tuple[list[CalibrationValue], str | None]:
    """The profile values of one operation on ordered components, or a note on why none."""
    gate = PROFILE_GATES.get(operation)
    if gate is None:
        return [], f"the fake's error profile has no values for {operation}"
    if len(names) == 1:
        error = _get(profile, "single_qubit_gate_depolarizing_error_parameters", gate)
        duration = _get(profile, "single_qubit_gate_durations", gate)
        key: Any = names[0]
    else:
        error = _get(profile, "two_qubit_gate_depolarizing_error_parameters", gate)
        duration = _get(profile, "two_qubit_gate_durations", gate)
        key = names
        if isinstance(error, Mapping) and key not in error and operation in SYMMETRIC_GATES:
            key = tuple(reversed(names))
    if not isinstance(error, Mapping) or key not in error:
        return [], f"the fake's error profile has no {gate} entry for {', '.join(names)}"
    return [
        _value("depolarizing_error_parameter", error[key], None),
        _value("duration", duration, "ns"),
    ], None


class IqmFakeProfileReader:
    """``CalibrationReader`` for IQM fakes: selects error-profile values by component name.

    Indexes are this snapshot's own; each is translated with this snapshot's map, so two runs
    with different numbering read the values of the same named components."""

    value_origin = VALUE_ORIGIN

    def select(
        self,
        snapshot: BackendSnapshot,
        qubits: Sequence[int],
        operations: Sequence[tuple[str, tuple[int, ...]]],
    ) -> FootprintCalibration:
        try:
            components = IqmComponentNames().components(snapshot)
            profile = from_jsonable(snapshot.provider_raw.get("error_profile"))
        except (ComponentMapError, ValueError) as exc:
            return _unavailable(qubits, operations, str(exc))
        if not isinstance(profile, Mapping):
            return _unavailable(qubits, operations, "the snapshot has no IQM error profile")

        selected_qubits = []
        for q in qubits:
            component = components.get(q)
            params = _component_parameters(profile, component) if component else []
            selected_qubits.append(
                QubitCalibration(qubit=q, available=bool(params), parameters=params)
            )
        selected_ops = []
        for name, qargs in operations:
            if name == "measure":
                selected_ops.append(
                    OperationCalibration(
                        name=name, qubits=qargs, available=True, note=_MEASURE_NOTE
                    )
                )
                continue
            named = [components.get(q) for q in qargs]
            if any(c is None for c in named):
                note: str | None = "an index of this operation has no component name"
                params = []
            else:
                params, note = _operation_parameters(
                    profile, name, tuple(c.name for c in named if c is not None)
                )
            selected_ops.append(
                OperationCalibration(
                    name=name, qubits=qargs, available=bool(params), parameters=params, note=note
                )
            )
        return FootprintCalibration(qubits=selected_qubits, operations=selected_ops)


def _unavailable(
    qubits: Sequence[int], operations: Sequence[tuple[str, tuple[int, ...]]], note: str
) -> FootprintCalibration:
    return FootprintCalibration(
        qubits=[QubitCalibration(qubit=q, available=False) for q in qubits],
        operations=[
            OperationCalibration(name=n, qubits=qa, available=False, note=note)
            for n, qa in operations
        ],
    )
