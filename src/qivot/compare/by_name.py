"""Footprint and hardware comparison by component name (IQM-1b; ADR 0014, F1).

For a provider whose circuit indexes are not stable names (IQM: ``$3`` is whatever component
the backend object put at index 3), the physical resources of each run are translated into
the provider's component names first, each run with its own stored map, and then compared:

- The same component at different indexes is a renumbering: a note, never a change and never
  not_comparable. The same index naming different components is a difference.
- A missing, damaged, incomplete or non-one-to-one map makes both sections not_comparable,
  with the reason. Nothing is compared by index instead.
- Runs on different devices are not_comparable: components with the same name (``QB1``) on
  two devices are different hardware.
- A computational resonator is never reported as a qubit (F2).

Indexes stay visible beside the names: every component is listed with its index in each run.
Calibration is compared only for components and operations identical by name on both sides,
with the decision rules of ``hardware.py``.
"""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from qivot.compare.hardware import (
    compare_footprints,
    compare_parameters,
    decide_hardware,
    hardware_inputs,
    index_calibration,
)
from qivot.compare.values import compare_value
from qivot.core.errors import ComponentMapError
from qivot.core.ports import CalibrationReader, ComponentNames
from qivot.domain.comparison import (
    ComparisonStatus,
    ComponentIndex,
    ComponentKind,
    FootprintComparison,
    FootprintStatus,
    HardwareComparison,
    NamedComponent,
    OperationCountChange,
    OperationRef,
    ParameterComparison,
    PhysicalFootprint,
    ResourceKind,
    SetComparison,
)
from qivot.domain.run import Run

NamedOp = tuple[str, tuple[str, ...]]

_KIND_WORDS = {
    ComponentKind.QUBIT: "qubit",
    ComponentKind.COMPUTATIONAL_RESONATOR: "computational resonator",
}
_RESOURCE_KINDS = {
    ComponentKind.QUBIT: ResourceKind.QUBIT,
    ComponentKind.COMPUTATIONAL_RESONATOR: ResourceKind.COMPUTATIONAL_RESONATOR,
}
_NAME = re.compile(r"(\D*)(\d*)")


def name_key(name: str) -> tuple[str, int, str]:
    """Natural order: QB2 before QB10."""
    match = _NAME.fullmatch(name)
    if match is None or not match.group(2):
        return (name, -1, name)
    return (match.group(1), int(match.group(2)), name)


def _op_key(op: NamedOp) -> tuple[str, list[tuple[str, int, str]]]:
    return (op[0], [name_key(n) for n in op[1]])


def _sorted_names(names: Iterable[str]) -> list[str]:
    return sorted(names, key=name_key)


@dataclass(frozen=True)
class NamedFootprint:
    """One run's footprint in component names."""

    components: dict[str, NamedComponent]
    """Every component the footprint uses, by name."""
    operations: dict[NamedOp, int]
    measured: set[str]
    initial_layout: list[str] | None
    final_layout: list[str] | None

    def names_of(self, kind: ComponentKind) -> list[str]:
        return _sorted_names(n for n, c in self.components.items() if c.kind is kind)


@dataclass(frozen=True)
class ByNameResult:
    footprint: FootprintComparison
    hardware: HardwareComparison
    baseline_footprint: PhysicalFootprint
    """The stored footprint, with the names of the indexes it uses when the map was read."""
    candidate_footprint: PhysicalFootprint


def _device_reason(baseline: Run, candidate: Run) -> str | None:
    b, c = baseline.backend, candidate.backend
    if b is None or c is None or (b.provider, b.name) == (c.provider, c.name):
        return None
    return (
        f"the runs used different devices ({b.name}, {c.name}); components with the same name "
        "on different devices are different hardware"
    )


def _component_map(run: Run, side: str, namer: ComponentNames) -> dict[int, NamedComponent]:
    if run.backend_snapshot is None:
        raise ComponentMapError(f"{side} run has no backend snapshot to name its components")
    try:
        return namer.components(run.backend_snapshot)
    except ComponentMapError as exc:
        raise ComponentMapError(f"{side} run: {exc}") from exc


def _translate(
    footprint: PhysicalFootprint, components: dict[int, NamedComponent], side: str
) -> NamedFootprint:
    used = set(footprint.qubits)
    used |= set(footprint.initial_layout or []) | set(footprint.final_layout or [])
    missing = sorted(used - components.keys())
    if missing:
        raise ComponentMapError(
            f"{side} run: the index-to-name map does not cover index "
            f"{', '.join(str(i) for i in missing)}"
        )

    def names(indexes: Iterable[int]) -> tuple[str, ...]:
        return tuple(components[i].name for i in indexes)

    operations: dict[NamedOp, int] = {}
    for op in footprint.operations:
        key = (op.name, names(op.qubits))
        operations[key] = operations.get(key, 0) + op.count
    return NamedFootprint(
        components={components[i].name: components[i] for i in used},
        operations=operations,
        measured=set(names(footprint.measured_qubits)),
        initial_layout=list(names(footprint.initial_layout))
        if footprint.initial_layout is not None
        else None,
        final_layout=list(names(footprint.final_layout))
        if footprint.final_layout is not None
        else None,
    )


def _set(baseline: Iterable[str], candidate: Iterable[str]) -> SetComparison:
    b, c = set(baseline), set(candidate)
    return SetComparison(
        status="changed" if b != c else "unchanged",
        common=list(_sorted_names(b & c)),
        baseline_only=list(_sorted_names(b - c)),
        candidate_only=list(_sorted_names(c - b)),
    )


def _kind_conflicts(b: NamedFootprint, c: NamedFootprint) -> str | None:
    for name in _sorted_names(b.components.keys() & c.components.keys()):
        b_kind, c_kind = b.components[name].kind, c.components[name].kind
        if b_kind is not c_kind:
            return (
                f"{name} is a {_KIND_WORDS[b_kind]} in the baseline and a "
                f"{_KIND_WORDS[c_kind]} in the candidate"
            )
    return None


def _component_indexes(b: NamedFootprint, c: NamedFootprint) -> list[ComponentIndex]:
    rows = []
    for name in _sorted_names(b.components.keys() | c.components.keys()):
        b_comp, c_comp = b.components.get(name), c.components.get(name)
        kind = b_comp.kind if b_comp else c.components[name].kind
        rows.append(
            ComponentIndex(
                name=name,
                kind=kind,
                baseline_index=b_comp.index if b_comp else None,
                candidate_index=c_comp.index if c_comp else None,
            )
        )
    return rows


def renumbering_note(rows: list[ComponentIndex]) -> str | None:
    moved = [
        f"{r.name} index {r.baseline_index} -> {r.candidate_index}"
        for r in rows
        if r.baseline_index is not None
        and r.candidate_index is not None
        and r.baseline_index != r.candidate_index
    ]
    if not moved:
        return None
    return "renumbered between the runs, compared by name (not a change): " + ", ".join(moved)


def _identical(b: NamedFootprint, c: NamedFootprint) -> bool:
    return b.components.keys() == c.components.keys() and b.operations.keys() == c.operations.keys()


def _indexes(side: NamedFootprint, names: tuple[str, ...]) -> tuple[int, ...]:
    return tuple(side.components[n].index for n in names)


def _footprint(b: NamedFootprint, c: NamedFootprint) -> FootprintComparison:
    common = sorted(b.operations.keys() & c.operations.keys(), key=_op_key)
    count_changes = [
        OperationCountChange(
            name=name,
            qubits=_indexes(b, names),
            baseline=b.operations[(name, names)],
            candidate=c.operations[(name, names)],
            delta=c.operations[(name, names)] - b.operations[(name, names)],
            names=names,
        )
        for name, names in common
        if b.operations[(name, names)] != c.operations[(name, names)]
    ]
    identical = _identical(b, c)
    initial = compare_value(b.initial_layout, c.initial_layout)
    final = compare_value(b.final_layout, c.final_layout)
    unchanged = (
        identical
        and not count_changes
        and initial.status == "unchanged"
        and final.status == "unchanged"
    )
    rows = _component_indexes(b, c)
    note = renumbering_note(rows)
    resonator = ComponentKind.COMPUTATIONAL_RESONATOR
    uses_resonators = bool(b.names_of(resonator) or c.names_of(resonator))
    return FootprintComparison(
        status=ComparisonStatus.UNCHANGED if unchanged else ComparisonStatus.CHANGED,
        reason=None if identical else "physical footprints use different components",
        resources_identical=identical,
        qubits=_set(b.names_of(ComponentKind.QUBIT), c.names_of(ComponentKind.QUBIT)),
        measured_qubits=_set(b.measured, c.measured),
        common_operations=[OperationRef(name=n, qubits=_indexes(b, q), names=q) for n, q in common],
        baseline_only_operations=[
            OperationRef(name=n, qubits=_indexes(b, q), names=q)
            for n, q in sorted(b.operations.keys() - c.operations.keys(), key=_op_key)
        ],
        candidate_only_operations=[
            OperationRef(name=n, qubits=_indexes(c, q), names=q)
            for n, q in sorted(c.operations.keys() - b.operations.keys(), key=_op_key)
        ],
        operation_count_changes=count_changes,
        initial_layout=initial,
        final_layout=final,
        resonators=_set(b.names_of(resonator), c.names_of(resonator)) if uses_resonators else None,
        components=rows,
        notes=[note] if note else None,
    )


def _named_parameters(
    found: list[ParameterComparison], names: tuple[str, ...], candidate_qubits: tuple[int, ...]
) -> list[ParameterComparison]:
    return [
        p.model_copy(
            update={
                "names": names,
                "candidate_qubits": candidate_qubits if candidate_qubits != p.qubits else None,
            }
        )
        for p in found
    ]


def _hardware(
    baseline: Run,
    candidate: Run,
    b_fp: PhysicalFootprint,
    c_fp: PhysicalFootprint,
    b: NamedFootprint,
    c: NamedFootprint,
    reader_for: Callable[[str], CalibrationReader | None],
    value_origin: str | None,
) -> HardwareComparison:
    inputs = hardware_inputs(baseline, candidate, b_fp, c_fp, reader_for)
    if isinstance(inputs, HardwareComparison):
        return inputs
    shared = _sorted_names(b.components.keys() & c.components.keys())
    shared_ops = sorted(b.operations.keys() & c.operations.keys(), key=_op_key)
    b_cal = inputs.reader.select(
        inputs.baseline_snapshot,
        [b.components[n].index for n in shared],
        [(op, _indexes(b, names)) for op, names in shared_ops],
    )
    c_cal = inputs.reader.select(
        inputs.candidate_snapshot,
        [c.components[n].index for n in shared],
        [(op, _indexes(c, names)) for op, names in shared_ops],
    )
    b_components, b_ops = index_calibration(b_cal)
    c_components, c_ops = index_calibration(c_cal)

    parameters: list[ParameterComparison] = []
    date_changes: list[str] = []
    unavailable: list[str] = []
    for name in shared:
        bi, ci = b.components[name].index, c.components[name].index
        kind = b.components[name].kind
        found: list[ParameterComparison] = []
        compare_parameters(
            _RESOURCE_KINDS[kind],
            None,
            (bi,),
            b_components.get(bi),
            c_components.get(ci),
            found,
            date_changes,
            unavailable,
            label=f"{_KIND_WORDS[kind]} {name}",
        )
        parameters += _named_parameters(found, (name,), (ci,))
    for op, names in shared_ops:
        bq, cq = _indexes(b, names), _indexes(c, names)
        found = []
        compare_parameters(
            ResourceKind.OPERATION,
            op,
            bq,
            b_ops.get((op, bq)),
            c_ops.get((op, cq)),
            found,
            date_changes,
            unavailable,
            label=f"{op}({','.join(names)})",
        )
        parameters += _named_parameters(found, names, cq)
    result = decide_hardware(
        parameters,
        date_changes,
        unavailable,
        [],
        sorted(set(b_cal.excluded) | set(c_cal.excluded)),
        inputs.notes,
        inputs.common,
        identical=_identical(b, c),
    )
    return result.model_copy(update={"value_origin": value_origin})


def _not_comparable_hardware(
    baseline: Run,
    candidate: Run,
    b_fp: PhysicalFootprint,
    c_fp: PhysicalFootprint,
    reader_for: Callable[[str], CalibrationReader | None],
    reason: str,
) -> HardwareComparison:
    """not_comparable with ``reason``, unless a precondition of hardware comparison already
    decides the section (a missing snapshot, two providers, an unusable footprint)."""
    inputs = hardware_inputs(baseline, candidate, b_fp, c_fp, reader_for)
    if isinstance(inputs, HardwareComparison):
        return inputs
    return HardwareComparison(
        status=ComparisonStatus.NOT_COMPARABLE, reason=reason, **inputs.common
    )


def compare_by_name(
    baseline: Run,
    candidate: Run,
    b_fp: PhysicalFootprint,
    c_fp: PhysicalFootprint,
    namer: ComponentNames,
    reader_for: Callable[[str], CalibrationReader | None],
) -> ByNameResult:
    device = _device_reason(baseline, candidate)
    if device is not None:
        return ByNameResult(
            FootprintComparison(status=ComparisonStatus.NOT_COMPARABLE, reason=device),
            _not_comparable_hardware(baseline, candidate, b_fp, c_fp, reader_for, device),
            b_fp,
            c_fp,
        )
    usable = FootprintStatus.AVAILABLE
    if b_fp.status is not usable or c_fp.status is not usable:
        # The index comparison reports unusable footprints; there is nothing to name.
        return ByNameResult(
            compare_footprints(b_fp, c_fp),
            hardware_inputs_result(baseline, candidate, b_fp, c_fp, reader_for),
            b_fp,
            c_fp,
        )
    try:
        b_map = _component_map(baseline, "baseline", namer)
        c_map = _component_map(candidate, "candidate", namer)
        b_named = _translate(b_fp, b_map, "baseline")
        c_named = _translate(c_fp, c_map, "candidate")
        conflict = _kind_conflicts(b_named, c_named)
        if conflict is not None:
            raise ComponentMapError(conflict)
    except ComponentMapError as exc:
        reason = f"components cannot be compared by name: {exc}"
        return ByNameResult(
            FootprintComparison(status=ComparisonStatus.NOT_COMPARABLE, reason=reason),
            _not_comparable_hardware(baseline, candidate, b_fp, c_fp, reader_for, reason),
            b_fp,
            c_fp,
        )
    return ByNameResult(
        _footprint(b_named, c_named),
        _hardware(
            baseline, candidate, b_fp, c_fp, b_named, c_named, reader_for, namer.value_origin
        ),
        _with_components(b_fp, b_map),
        _with_components(c_fp, c_map),
    )


def hardware_inputs_result(
    baseline: Run,
    candidate: Run,
    b_fp: PhysicalFootprint,
    c_fp: PhysicalFootprint,
    reader_for: Callable[[str], CalibrationReader | None],
) -> HardwareComparison:
    """The hardware section when a footprint is unusable: a precondition always decides it."""
    inputs = hardware_inputs(baseline, candidate, b_fp, c_fp, reader_for)
    if not isinstance(inputs, HardwareComparison):  # pragma: no cover - unreachable
        raise AssertionError("an unusable footprint decides the hardware section")
    return inputs


def _with_components(
    footprint: PhysicalFootprint, components: dict[int, NamedComponent]
) -> PhysicalFootprint:
    used = set(footprint.qubits)
    used |= set(footprint.initial_layout or []) | set(footprint.final_layout or [])
    return footprint.model_copy(update={"components": [components[i] for i in sorted(used)]})
