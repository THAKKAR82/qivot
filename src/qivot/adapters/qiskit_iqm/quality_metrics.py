"""Reading stored IQM quality-metric snapshots for `snapshot compare`, `snapshot ages` and
`check` (IQM-2; ADR 0014, F1 and F3). SDK-free.

A footprint's indexes are one run's circuit indexes, and an IQM index is not a stable name.
Each support is therefore bound to the footprint run (``bind``): its reader and resource
indexes translate that run's indexes into component names with the run's own stored map
(``IqmComponentNames``) and read the snapshot by name. A renumbered run reads the same
components. An unbound support reads nothing.

A run on an IQM fake selects components of a device snapshot only for the device the
explicit list ``FAKE_DEVICES`` names for it, and only by name: the fake's architecture and
error profile are not a copy of the device, and its model inputs are never compared with the
device's metrics (the note ``fake_note`` prints).
"""

import re
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from qivot.adapters.qiskit_iqm.calibration import NAMING_METHOD, IqmComponentNames
from qivot.adapters.qiskit_iqm.metric_names import (
    CHARACTERIZATION_QUANTITIES,
    GATE_METRICS,
    METRIC_NAMES_VERSION,
    UNLISTED_REASON,
)
from qivot.adapters.qiskit_iqm.observations import (
    MADE_UP_KEY,
    MISSING_REASON,
    NAMES_KEY,
    QISKIT_GATES,
    SET_KEY,
    QualityMetricIndex,
    QualityMetricsError,
    gate_resource,
    unlisted_exclusions,
)
from qivot.core.errors import ComponentMapError
from qivot.core.ports import FootprintAgeSupport, SetTimes, SnapshotComparisonSupport
from qivot.domain.backend import BackendSnapshot
from qivot.domain.comparison import (
    ComponentKind,
    FootprintCalibration,
    NamedComponent,
    OperationCalibration,
    QubitCalibration,
)
from qivot.domain.run import Run
from qivot.domain.snapshot import CalibrationSnapshot

READER_NAME = "qivot.adapters.qiskit_iqm.quality_metrics.IqmQualityMetricReader"
FAKE_DEVICES_NAME = "qivot.adapters.qiskit_iqm.quality_metrics.FAKE_DEVICES"
FAKE_DEVICES: Mapping[str, str] = {"iqm_fake_garnet": "garnet"}
"""An IQM fake -> the device whose component names it shares. Explicit: no device name is
derived from a fake's name. ``garnet`` is the quantum computer name IQM's public
documentation uses (``garnet:mock``)."""
PROFILE_DEVICES: Mapping[str, str] = {"Garnet": "garnet"}
"""The error-profile name an IQM fake's run records -> that device (explicit)."""

BASIS = "from the time IQM finalized the set"
NO_VALUE_DATES = "IQM gives no measurement time for a value, so no value has an age of its own"
ASSUMPTION = (
    "the minimum age assumes that a value is measured before it is saved in the set; IQM does "
    "not document this"
)
LIMITATIONS = (
    "This comparison reports what differs between two IQM quality-metric sets of one device, "
    "for the components of one run's footprint, matched by component name. Deltas are "
    "candidate minus baseline.",
    "The footprint run only selects which components are read. The run is not compared with "
    "either snapshot, and an IQM fake's model inputs are never compared with a device's "
    "metrics.",
    "Values are IQM's, compared exactly, with no tolerance. A value whose unit differs between "
    "the sets is not compared, and no unit is converted. Fidelity and error are separate "
    "parameters; neither is derived from the other.",
    f"Only names on Qivot's list of IQM metric names ({METRIC_NAMES_VERSION}) are read; other "
    "names are excluded and listed.",
    "An invalid value, a value of an invalid set and a metric a component has no value for are "
    "unavailable, with IQM's reason; none is read as zero or as unchanged.",
    "IQM gives no measurement time for a value, so no unchanged value is labeled by its dates. "
    "Provider-reported uncertainty is shown and never used in a calculation.",
    "Relevant hardware means calibration data for the components of the footprint. It does "
    "not mean a parameter is known to affect workload performance.",
    "Snapshot comparisons are never stored.",
)


HERALD_SUFFIX = re.compile(r":herald=[^:]*")


def metric_family(parameter: str) -> str:
    """The name without its ``:herald=`` suffix: IQM gives some metrics both plain and
    heralded, and the two are separate parameters that can differ. Used only to name the other
    version in a check's notes; Qivot never combines them or chooses one."""
    return HERALD_SUFFIX.sub("", parameter)


def _index(snapshot: BackendSnapshot | CalibrationSnapshot) -> QualityMetricIndex | str:
    try:
        return QualityMetricIndex.from_raw(snapshot.provider_raw)
    except QualityMetricsError as exc:
        return str(exc)


def _run_components(run: Run) -> dict[int, NamedComponent]:
    if run.backend_snapshot is None:
        raise ComponentMapError("the run has no backend snapshot to name its components")
    return IqmComponentNames().components(run.backend_snapshot)


def _label(component: NamedComponent) -> str:
    kind = "qubit" if component.kind is ComponentKind.QUBIT else "computational resonator"
    return f"{kind} {component.name}"


class IqmQualityMetricReader:
    """``CalibrationReader`` over a stored IQM quality-metric set, for one run's indexes."""

    def __init__(self, components: Mapping[int, NamedComponent]) -> None:
        self._components = dict(components)

    def select(
        self,
        snapshot: BackendSnapshot,
        qubits: Sequence[int],
        operations: Sequence[tuple[str, tuple[int, ...]]],
    ) -> FootprintCalibration:
        index = _index(snapshot)
        if isinstance(index, str):
            return FootprintCalibration(
                qubits=[QubitCalibration(qubit=q, available=False) for q in qubits],
                operations=[
                    OperationCalibration(name=n, qubits=qa, available=False, note=index)
                    for n, qa in operations
                ],
            )
        named = [self._components[q] for q in qubits if q in self._components]
        selected_qubits = []
        for q in qubits:
            component = self._components.get(q)
            params = index.component(component.name, component.kind) if component else []
            selected_qubits.append(
                QubitCalibration(qubit=q, available=bool(params), parameters=params)
            )
        selected_ops = []
        for name, qargs in operations:
            gate = QISKIT_GATES.get(name)
            components = [self._components.get(q) for q in qargs]
            note: str | None = None
            params = []
            if gate is None:
                note = f"IQM's quality metrics are read for {', '.join(sorted(QISKIT_GATES))} only"
            elif any(c is None for c in components):
                note = "an index of this operation has no component name"
            else:
                params = index.gate(gate, tuple(c.name for c in components if c is not None))
                if not params:
                    note = f"IQM's quality-metric set has no metric of {gate}"
            selected_ops.append(
                OperationCalibration(
                    name=name, qubits=qargs, available=bool(params), parameters=params, note=note
                )
            )
        return FootprintCalibration(
            qubits=selected_qubits,
            operations=selected_ops,
            excluded=unlisted_exclusions(index, {c.name for c in named}),
        )


class IqmSnapshotResources:
    """``SnapshotResourceIndex`` for stored IQM quality-metric snapshots, for one run."""

    def __init__(self, components: Mapping[int, NamedComponent]) -> None:
        self._components = dict(components)

    def backend_snapshot(self, snapshot: CalibrationSnapshot) -> BackendSnapshot:
        return BackendSnapshot(
            source=snapshot.source,
            captured_at=snapshot.captured_at,
            calibrated_at=snapshot.calibrated_at,
            basis_gates=[],
            coupling_edges=[],
            provider_raw=snapshot.provider_raw,
        )

    def missing_resources(
        self,
        snapshot: CalibrationSnapshot,
        qubits: Sequence[int],
        operations: Sequence[tuple[str, tuple[int, ...]]],
    ) -> list[str]:
        """Footprint components the snapshot's architecture does not name with the same kind.
        Couplings are not stored (only names are), so operations are checked by their
        components."""
        index = _index(snapshot)
        if isinstance(index, str):
            return [f"every footprint component ({index})"]
        used = sorted(set(qubits) | {q for _, qa in operations for q in qa})
        missing = []
        for q in used:
            component = self._components.get(q)
            if component is None:
                missing.append(f"index {q} (no component name in the footprint run)")
            elif component.name not in index.kinds:
                missing.append(_label(component))
            elif index.kinds[component.name] is not component.kind:
                missing.append(f"{_label(component)} (another kind in the snapshot)")
        return missing

    def has_configuration(self, snapshot: CalibrationSnapshot) -> bool:
        return isinstance(snapshot.provider_raw.get(NAMES_KEY), Mapping)


class IqmFakeDevices:
    """``FakeDeviceIndex`` for IQM fakes: ``FAKE_DEVICES``, by component name only."""

    def device_for(self, backend_name: str) -> str | None:
        return FAKE_DEVICES.get(backend_name)

    def recorded_device(self, snapshot: BackendSnapshot) -> tuple[str | None, str | None]:
        profile: Any = snapshot.provider_raw.get("error_profile")
        name = profile.get("name") if isinstance(profile, Mapping) else None
        return (PROFILE_DEVICES.get(name) if isinstance(name, str) else None), None

    def missing_resources(
        self,
        snapshot: BackendSnapshot,
        qubits: Sequence[int],
        operations: Sequence[tuple[str, tuple[int, ...]]],
    ) -> list[str]:
        try:
            components = IqmComponentNames().components(snapshot)
        except ComponentMapError as exc:
            return [f"every footprint component ({exc})"]
        used = sorted(set(qubits) | {q for _, qa in operations for q in qa})
        return [f"index {q}" for q in used if q not in components]


class IqmNonMeasurements:
    """``NonMeasurementIndex``: a parameter not on Qivot's list of IQM metric names. The
    reader reads listed names only, so this is a second guard."""

    source = METRIC_NAMES_VERSION

    def reason(self, operation: str | None, parameter: str) -> str | None:
        stem = parameter.split(":")[0]
        if operation is None:
            return None if stem in CHARACTERIZATION_QUANTITIES else UNLISTED_REASON
        parts = stem.split(".")
        listed = len(parts) == 3 and (parts[0], parts[2]) in GATE_METRICS
        return None if listed else UNLISTED_REASON


class IqmMeasurementResources:
    """``MeasurementResourceIndex`` for the rows ``QualityMetricIndex.measurements`` writes."""

    def __init__(self, components: Mapping[int, NamedComponent]) -> None:
        self._components = dict(components)

    def resource(self, operation: str | None, qubits: Sequence[int]) -> str:
        names = [c.name if (c := self._components.get(q)) else f"index {q}" for q in qubits]
        if operation is None:
            return names[0]
        return gate_resource(QISKIT_GATES.get(operation, operation), names)


def _time(raw: Any) -> tuple[datetime | None, str | None]:
    if raw is None:
        return None, "is missing"
    if not isinstance(raw, str):
        return None, "is not a time"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None, "is not a time"
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None, "has no time zone"
    return parsed, None


def set_times(snapshot: CalibrationSnapshot) -> SetTimes | None:
    """The quality-metric set's created and finalized times, as IQM gave them; None for a
    snapshot that holds no set."""
    document = snapshot.provider_raw.get(SET_KEY)
    if not isinstance(document, Mapping):
        return None
    created, created_problem = _time(document.get("created_timestamp"))
    finalized, finalized_problem = _time(document.get("end_timestamp"))
    return SetTimes(
        created_at=created,
        created_problem=created_problem,
        finalized_at=finalized,
        finalized_problem=finalized_problem,
        basis=BASIS,
        no_value_dates=NO_VALUE_DATES,
        assumption=ASSUMPTION,
    )


def fake_note(fake: str, device: str) -> str:
    return (
        f"{fake} is a simulator whose architecture and error profile are not a copy of "
        f"{device}; only its component names are matched with {device}'s ({FAKE_DEVICES_NAME}), "
        f"and its model inputs are never compared with {device}'s quality metrics. The "
        f"footprint was chosen when compiling for {fake}; a compilation for {device} can "
        "choose other components"
    )


def _comparison(components: Mapping[int, NamedComponent]) -> SnapshotComparisonSupport:
    return SnapshotComparisonSupport(
        reader=IqmQualityMetricReader(components),
        resources=IqmSnapshotResources(components),
        error_parameters=(),
        bind=lambda run: _comparison(_run_components(run)),
        components=dict(components) if components else None,
        naming=NAMING_METHOD,
        rules=METRIC_NAMES_VERSION,
        devices=IqmFakeDevices(),
        mapping_source=FAKE_DEVICES_NAME,
        fake_note=fake_note,
        limitations=LIMITATIONS,
    )


def _ages(components: Mapping[int, NamedComponent]) -> FootprintAgeSupport:
    return FootprintAgeSupport(
        reader=IqmQualityMetricReader(components),
        resources=IqmSnapshotResources(components),
        devices=IqmFakeDevices(),
        mapping_source=FAKE_DEVICES_NAME,
        non_measurements=IqmNonMeasurements(),
        unread_operations={},
        reader_source=READER_NAME,
        measurement_resources=IqmMeasurementResources(components),
        bind=lambda run: _ages(_run_components(run)),
        components=dict(components) if components else None,
        set_times=set_times,
        fake_note=fake_note,
        parameter_family=metric_family,
    )


def snapshot_comparison_support() -> SnapshotComparisonSupport:
    """Unbound: ``compare_snapshots`` binds it to the footprint run."""
    return _comparison({})


def footprint_age_support() -> FootprintAgeSupport:
    """Unbound: ``footprint_ages`` binds it to the footprint run."""
    return _ages({})


def _count(index: QualityMetricIndex) -> tuple[int, dict[str, int]]:
    """Listed values, and the unavailable ones by reason."""
    total = 0
    reasons: dict[str, int] = {}
    tables = [*index.component_values.values(), *index.gate_values.values()]
    for table in tables:
        for found in table.values():
            total += 1
            reason = index.value(found).reason
            if reason is not None:
                reasons[reason] = reasons.get(reason, 0) + 1
    return total, reasons


def snapshot_lines(snapshot: CalibrationSnapshot) -> list[str]:
    """What `snapshot show` adds for a stored IQM quality-metric set: the set's own times,
    the calibration set, what counts and what is excluded. The minimum age is added by the
    caller, from ``set_times``. Empty for any other snapshot."""
    raw = snapshot.provider_raw
    document = raw.get(SET_KEY)
    if not isinstance(document, Mapping):
        return []
    lines = ["  IQM quality-metric set:"]
    made_up = document.get(MADE_UP_KEY)
    if isinstance(made_up, str):
        lines.append(f"    made up: {made_up}")
    times = set_times(snapshot)
    assert times is not None  # the set is stored
    created = (
        times.created_at.isoformat()
        if times.created_at
        else f"unknown (it {times.created_problem})"
    )
    lines.append(f"    set created:    {created} (IQM's time; no age is calculated from it)")
    if times.finalized_at is not None:
        lines.append(f"    set finalized:  {times.finalized_at.isoformat()}")
    elif times.finalized_problem == "is missing":
        lines.append("    set not finalized")
    else:
        lines.append(f"    set finalized:  unknown (it {times.finalized_problem})")
    calibration_set = raw.get("calibration_set_id")
    lines.append(
        f"    calibration set: {calibration_set if isinstance(calibration_set, str) else 'unknown'}"
    )
    index = _index(snapshot)
    if isinstance(index, str):
        lines.append(f"    not readable: {index}")
        return lines
    lines.append(
        "    IQM marked the set invalid: "
        + ("yes (every value is unavailable)" if index.set_invalid else "no")
    )
    total, reasons = _count(index)
    lines.append(f"    metric values on Qivot's list ({METRIC_NAMES_VERSION}): {total}")
    for reason, n in sorted(reasons.items()):
        lines.append(f"      unavailable, {reason}: {n}")
    missing = sum(
        1
        for name, kind in index.kinds.items()
        for v in index.component(name, kind)
        if v.unusable_reason == MISSING_REASON
    )
    lines.append(f"    listed component metrics with no value ({MISSING_REASON}): {missing}")
    lines.append(
        f"    names not on the list, excluded and not read ({UNLISTED_REASON}): "
        f"{len(index.unlisted)}"
    )
    lines += [f"      {name}" for name in sorted(set(index.unlisted))]
    lines.append(
        f"    IQM sent no source for {index.without_source} and no tags for "
        f"{index.without_tags} of {index.observations} observations; iqm-client's placeholders "
        "are not stored"
    )
    return lines
