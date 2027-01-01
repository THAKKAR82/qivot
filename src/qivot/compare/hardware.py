"""Footprint comparison and footprint-scoped hardware/calibration comparison.

"Relevant hardware" means calibration data associated with physical resources the workload
actually used. It does not mean a parameter is known to affect workload performance, nor that a
calibration change caused an observed result change.

Rules (unchanged since policy qci.compare.v1):
- The global snapshot flag covers the whole raw provider payload, including unused hardware.
- Calibration is only ever compared for a physical resource that is identical on both sides
  (same qubit, or same operation name on the same ordered qubits). Different physical resources
  are never presented as a temporal change of one resource.
- ``relevant_hardware_changed`` is only decided when both footprints use exactly the same
  physical resources; otherwise it is null and shared-resource evidence is still reported.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Literal, TypedDict

from qivot.compare.values import compare_set, compare_value
from qivot.core.hashing import hash_json
from qivot.core.ports import CalibrationReader
from qivot.domain.backend import BackendSnapshot, SnapshotSource
from qivot.domain.comparison import (
    CalibrationValue,
    ComparisonStatus,
    ComponentKind,
    FootprintCalibration,
    FootprintComparison,
    FootprintStatus,
    HardwareComparison,
    NamedComponent,
    OperationCountChange,
    OperationRef,
    ParameterComparison,
    PhysicalFootprint,
    ResourceKind,
)
from qivot.domain.run import Run

OpKey = tuple[str, tuple[int, ...]]
ParameterStatus = Literal["unchanged", "changed", "unavailable", "not_comparable"]


class SnapshotFields(TypedDict):
    """Fields every ``HardwareComparison`` with two snapshots carries."""

    global_snapshot_changed: bool
    baseline_snapshot_source: SnapshotSource
    candidate_snapshot_source: SnapshotSource


def _op_counts(footprint: PhysicalFootprint) -> dict[OpKey, int]:
    return {(op.name, op.qubits): op.count for op in footprint.operations}


def _unusable_reason(baseline: PhysicalFootprint, candidate: PhysicalFootprint) -> str | None:
    reasons = []
    for side, fp in (("baseline", baseline), ("candidate", candidate)):
        if fp.status is not FootprintStatus.AVAILABLE:
            reasons.append(f"{side} footprint {fp.status.value}: {fp.reason}")
    return "; ".join(reasons) or None


def _unusable_status(baseline: PhysicalFootprint, candidate: PhysicalFootprint) -> ComparisonStatus:
    dynamic = FootprintStatus.UNSUPPORTED_DYNAMIC
    if dynamic in (baseline.status, candidate.status):
        return ComparisonStatus.NOT_COMPARABLE
    return ComparisonStatus.UNAVAILABLE


def resources_identical(baseline: PhysicalFootprint, candidate: PhysicalFootprint) -> bool:
    return set(baseline.qubits) == set(candidate.qubits) and set(_op_counts(baseline)) == set(
        _op_counts(candidate)
    )


def compare_footprints(
    baseline: PhysicalFootprint, candidate: PhysicalFootprint
) -> FootprintComparison:
    reason = _unusable_reason(baseline, candidate)
    if reason is not None:
        return FootprintComparison(status=_unusable_status(baseline, candidate), reason=reason)

    b_ops, c_ops = _op_counts(baseline), _op_counts(candidate)
    common = sorted(b_ops.keys() & c_ops.keys())
    count_changes = [
        OperationCountChange(
            name=name,
            qubits=q,
            baseline=b_ops[(name, q)],
            candidate=c_ops[(name, q)],
            delta=c_ops[(name, q)] - b_ops[(name, q)],
        )
        for name, q in common
        if b_ops[(name, q)] != c_ops[(name, q)]
    ]
    identical_resources = resources_identical(baseline, candidate)
    initial = compare_value(baseline.initial_layout, candidate.initial_layout)
    final = compare_value(baseline.final_layout, candidate.final_layout)
    unchanged = (
        identical_resources
        and not count_changes
        and initial.status == "unchanged"
        and final.status == "unchanged"
    )
    return FootprintComparison(
        status=ComparisonStatus.UNCHANGED if unchanged else ComparisonStatus.CHANGED,
        reason=None if identical_resources else "physical footprints use different resources",
        resources_identical=identical_resources,
        qubits=compare_set(baseline.qubits, candidate.qubits),
        measured_qubits=compare_set(baseline.measured_qubits, candidate.measured_qubits),
        common_operations=[OperationRef(name=n, qubits=q) for n, q in common],
        baseline_only_operations=[
            OperationRef(name=n, qubits=q) for n, q in sorted(b_ops.keys() - c_ops.keys())
        ],
        candidate_only_operations=[
            OperationRef(name=n, qubits=q) for n, q in sorted(c_ops.keys() - b_ops.keys())
        ],
        operation_count_changes=count_changes,
        initial_layout=initial,
        final_layout=final,
    )


def _resource_label(kind: ResourceKind, operation: str | None, qubits: tuple[int, ...]) -> str:
    if kind is ResourceKind.QUBIT:
        return f"qubit {qubits[0]}"
    return f"{operation}({','.join(str(q) for q in qubits)})"


def compare_parameters(
    kind: ResourceKind,
    operation: str | None,
    qubits: tuple[int, ...],
    baseline: dict[str, CalibrationValue] | None,
    candidate: dict[str, CalibrationValue] | None,
    out: list[ParameterComparison],
    date_changes: list[str],
    unavailable: list[str],
    mismatched: list[str] | None = None,
    *,
    label: str | None = None,
) -> None:
    """``mismatched`` is given only when units must match; it collects their reasons.
    ``label`` names the resource in messages; by default it is built from the indexes."""
    label = label or _resource_label(kind, operation, qubits)
    if baseline is None or candidate is None:
        side = "baseline" if baseline is None else "candidate"
        if baseline is None and candidate is None:
            side = "baseline and candidate"
        unavailable.append(f"{label}: no calibration in {side} snapshot")
        return
    for name in sorted(baseline.keys() | candidate.keys()):
        b, c = baseline.get(name), candidate.get(name)
        b_value = b.value if b else None
        c_value = c.value if c else None
        unit = (b.unit if b else None) or (c.unit if c else None)
        b_unit, c_unit = (b.unit if b else None), (c.unit if c else None)
        status: ParameterStatus
        b_reason = b.unusable_reason if b else None
        c_reason = c.unusable_reason if c else None
        if b_value is None or c_value is None or b_reason or c_reason:
            status = "unavailable"
            given = [
                f"{side}: {reason}"
                for side, reason in (("baseline", b_reason), ("candidate", c_reason))
                if reason
            ]
            unavailable.append(
                f"{label} {name}: unavailable" + (f" ({'; '.join(given)})" if given else "")
            )
        elif mismatched is not None and b_unit != c_unit:
            status, unit = "not_comparable", None
            mismatched.append(
                f"{label} {name}: units differ (baseline {b_unit}, candidate {c_unit}); "
                "not compared"
            )
        else:
            status = "changed" if b_value != c_value else "unchanged"
        delta = None
        if (
            status != "not_comparable"
            and isinstance(b_value, float | int)
            and isinstance(c_value, float | int)
        ):
            delta = float(c_value - b_value)
        b_date = b.calibrated_at if b else None
        c_date = c.calibrated_at if c else None
        if status in ("changed", "unchanged") and b_date != c_date:
            date_changes.append(f"{label} {name}: calibration date {b_date} -> {c_date}")
        out.append(
            ParameterComparison(
                resource_kind=kind,
                operation=operation,
                qubits=qubits,
                parameter=name,
                unit=unit,
                status=status,
                baseline=b_value,
                candidate=c_value,
                delta=delta,
                baseline_calibrated_at=b_date,
                candidate_calibrated_at=c_date,
                baseline_unusable_reason=b_reason,
                candidate_unusable_reason=c_reason,
                baseline_uncertainty=b.uncertainty if b else None,
                candidate_uncertainty=c.uncertainty if c else None,
            )
        )


def index_calibration(
    calibration: FootprintCalibration,
) -> tuple[
    dict[int, dict[str, CalibrationValue] | None], dict[OpKey, dict[str, CalibrationValue] | None]
]:
    qubits = {
        q.qubit: ({p.name: p for p in q.parameters} if q.available else None)
        for q in calibration.qubits
    }
    ops: dict[OpKey, dict[str, CalibrationValue] | None] = {}
    for op in calibration.operations:
        ops[(op.name, op.qubits)] = {p.name: p for p in op.parameters} if op.available else None
    return qubits, ops


@dataclass(frozen=True)
class HardwareInputs:
    """What hardware comparison needs once its preconditions hold."""

    baseline_snapshot: BackendSnapshot
    candidate_snapshot: BackendSnapshot
    reader: CalibrationReader
    notes: list[str]
    common: SnapshotFields


def hardware_inputs(
    baseline: Run,
    candidate: Run,
    baseline_footprint: PhysicalFootprint,
    candidate_footprint: PhysicalFootprint,
    reader_for: Callable[[str], CalibrationReader | None],
) -> HardwareInputs | HardwareComparison:
    """The inputs, or the section's result when a precondition does not hold: a missing
    snapshot, two providers, an unusable footprint or no calibration reader."""
    bs, cs = baseline.backend_snapshot, candidate.backend_snapshot
    if bs is None or cs is None or baseline.backend is None or candidate.backend is None:
        missing = "baseline" if bs is None or baseline.backend is None else "candidate"
        return HardwareComparison(
            status=ComparisonStatus.UNAVAILABLE,
            reason=f"{missing} run has no backend snapshot",
            baseline_snapshot_source=bs.source if bs else None,
            candidate_snapshot_source=cs.source if cs else None,
        )

    common: SnapshotFields = {
        "global_snapshot_changed": hash_json(bs.provider_raw) != hash_json(cs.provider_raw),
        "baseline_snapshot_source": bs.source,
        "candidate_snapshot_source": cs.source,
    }
    notes = []
    if bs.source != cs.source:
        notes.append(f"snapshot sources differ ({bs.source.value} vs {cs.source.value})")

    if baseline.backend.provider != candidate.backend.provider:
        return HardwareComparison(
            status=ComparisonStatus.NOT_COMPARABLE,
            reason="cross-provider hardware comparison is not supported",
            **common,
        )
    unusable = _unusable_reason(baseline_footprint, candidate_footprint)
    if unusable is not None:
        return HardwareComparison(
            status=_unusable_status(baseline_footprint, candidate_footprint),
            reason="; ".join([*notes, unusable]),
            **common,
        )
    reader = reader_for(baseline.backend.provider)
    if reader is None:
        return HardwareComparison(
            status=ComparisonStatus.UNAVAILABLE,
            reason=f"no calibration reader for provider {baseline.backend.provider!r}",
            **common,
        )
    return HardwareInputs(bs, cs, reader, notes, common)


def compare_hardware(
    baseline: Run,
    candidate: Run,
    baseline_footprint: PhysicalFootprint,
    candidate_footprint: PhysicalFootprint,
    reader_for: Callable[[str], CalibrationReader | None],
) -> HardwareComparison:
    inputs = hardware_inputs(
        baseline, candidate, baseline_footprint, candidate_footprint, reader_for
    )
    if isinstance(inputs, HardwareComparison):
        return inputs
    return compare_calibration(
        inputs.baseline_snapshot,
        inputs.candidate_snapshot,
        baseline_footprint,
        candidate_footprint,
        inputs.reader,
        inputs.notes,
        inputs.common,
    )


def compare_calibration(
    baseline_snapshot: BackendSnapshot,
    candidate_snapshot: BackendSnapshot,
    baseline_footprint: PhysicalFootprint,
    candidate_footprint: PhysicalFootprint,
    reader: CalibrationReader,
    notes: list[str],
    common: SnapshotFields,
    *,
    require_matching_units: bool = False,
    names: Mapping[int, NamedComponent] | None = None,
) -> HardwareComparison:
    """Compare the calibration of the physical resources both footprints use.

    Both footprints must be available. ``notes`` are prepended to the reason. With
    ``require_matching_units``, a parameter whose unit differs between the snapshots is
    ``not_comparable`` and never converted (ADR 0005, section 7). Run comparison leaves it off.
    With ``names`` (one run's index -> component, IQM-2), each compared resource is labeled and
    recorded by name; without it, output is as before.
    """
    bs, cs = baseline_snapshot, candidate_snapshot
    shared_qubits = sorted(set(baseline_footprint.qubits) & set(candidate_footprint.qubits))
    shared_ops = sorted(set(_op_counts(baseline_footprint)) & set(_op_counts(candidate_footprint)))
    b_cal = reader.select(bs, shared_qubits, shared_ops)
    c_cal = reader.select(cs, shared_qubits, shared_ops)
    b_qubits, b_ops = index_calibration(b_cal)
    c_qubits, c_ops = index_calibration(c_cal)

    parameters: list[ParameterComparison] = []
    date_changes: list[str] = []
    unavailable: list[str] = []
    mismatched: list[str] = []
    for q in shared_qubits:
        found: list[ParameterComparison] = []
        kind, label, named = _naming(names, ResourceKind.QUBIT, None, (q,))
        compare_parameters(
            kind,
            None,
            (q,),
            b_qubits.get(q),
            c_qubits.get(q),
            found,
            date_changes,
            unavailable,
            mismatched if require_matching_units else None,
            label=label,
        )
        parameters += _with_names(found, named)
    for name, qargs in shared_ops:
        found = []
        kind, label, named = _naming(names, ResourceKind.OPERATION, name, qargs)
        compare_parameters(
            kind,
            name,
            qargs,
            b_ops.get((name, qargs)),
            c_ops.get((name, qargs)),
            found,
            date_changes,
            unavailable,
            mismatched if require_matching_units else None,
            label=label,
        )
        parameters += _with_names(found, named)
    return decide_hardware(
        parameters,
        date_changes,
        unavailable,
        mismatched,
        sorted(set(b_cal.excluded) | set(c_cal.excluded)),
        notes,
        common,
        identical=resources_identical(baseline_footprint, candidate_footprint),
    )


_KIND_WORDS = {
    ComponentKind.QUBIT: "qubit",
    ComponentKind.COMPUTATIONAL_RESONATOR: "computational resonator",
}
_KIND_RESOURCES = {
    ComponentKind.QUBIT: ResourceKind.QUBIT,
    ComponentKind.COMPUTATIONAL_RESONATOR: ResourceKind.COMPUTATIONAL_RESONATOR,
}


def _naming(
    names: Mapping[int, NamedComponent] | None,
    kind: ResourceKind,
    operation: str | None,
    qubits: tuple[int, ...],
) -> tuple[ResourceKind, str | None, tuple[str, ...] | None]:
    """The resource kind, the label and the names of a resource: as before without
    ``names``; by name, with the indexes beside them, with ``names``. An index without a name
    keeps its index label."""
    if names is None or any(q not in names for q in qubits):
        return kind, None, None
    components = [names[q] for q in qubits]
    named = tuple(c.name for c in components)
    where = f"[index {','.join(str(q) for q in qubits)}]"
    if operation is None:
        component = components[0]
        return (
            _KIND_RESOURCES[component.kind],
            f"{_KIND_WORDS[component.kind]} {component.name} {where}",
            named,
        )
    return kind, f"{operation}({','.join(named)}) {where}", named


def _with_names(
    found: list[ParameterComparison], named: tuple[str, ...] | None
) -> list[ParameterComparison]:
    if named is None:
        return found
    return [p.model_copy(update={"names": named}) for p in found]


def decide_hardware(
    parameters: list[ParameterComparison],
    date_changes: list[str],
    unavailable: list[str],
    mismatched: list[str],
    excluded: list[str],
    notes: list[str],
    common: SnapshotFields,
    *,
    identical: bool,
) -> HardwareComparison:
    """The section's status from compared parameters; ``identical`` says whether both
    footprints use the same physical resources."""
    notes = [*notes, *mismatched]
    any_changed = any(p.status == "changed" for p in parameters)

    if not identical:
        notes.append(
            "physical footprints differ: relevant_hardware_changed is undetermined; "
            "calibration is compared only for physical resources present on both sides"
        )
        relevant: bool | None = None
        status = ComparisonStatus.PARTIALLY_COMPARABLE
    elif any_changed:
        relevant, status = True, ComparisonStatus.CHANGED
    elif unavailable:
        notes.append("some relevant calibration data is unavailable")
        relevant, status = None, ComparisonStatus.PARTIALLY_COMPARABLE
    elif mismatched:
        relevant, status = None, ComparisonStatus.PARTIALLY_COMPARABLE
    else:
        relevant, status = False, ComparisonStatus.UNCHANGED

    return HardwareComparison(
        status=status,
        reason="; ".join(notes) or None,
        relevant_hardware_changed=relevant,
        shared_resource_parameters=parameters,
        calibration_date_changes=date_changes,
        unavailable=unavailable,
        excluded=excluded,
        **common,
    )
