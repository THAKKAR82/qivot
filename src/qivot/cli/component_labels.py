"""Labels for physical resources in comparison output. Without component names (IBM) every
label is the one used before IQM-1b; with names, the names come first and the indexes stay
beside them (IQM-1b, F1). A computational resonator is never called a qubit (F2)."""

from collections.abc import Sequence

from qivot.domain.comparison import (
    ComponentKind,
    NamedComponent,
    ParameterComparison,
    PhysicalFootprint,
    ResourceKind,
)

KIND_WORDS = {
    ComponentKind.QUBIT: "qubit",
    ComponentKind.COMPUTATIONAL_RESONATOR: "computational resonator",
}


def _indexes(qubits: Sequence[int]) -> str:
    return ",".join(str(q) for q in qubits)


def operation_label(name: str, qubits: Sequence[int], names: Sequence[str] | None) -> str:
    """``cz[3, 4]``, or by name ``cz(QB4,QB5) [index 3,4]``."""
    if names is None:
        return f"{name}{list(qubits)}"
    return f"{name}({','.join(names)}) [index {_indexes(qubits)}]"


def parameter_resource(p: ParameterComparison) -> str:
    """The resource of a compared parameter, with its indexes in each run when named."""
    if p.names is None:
        if p.resource_kind is ResourceKind.QUBIT:
            return f"qubit {p.qubits[0]}"
        return f"{p.operation}{list(p.qubits)}"
    where = f"index {_indexes(p.qubits)}"
    if p.candidate_qubits is not None:
        where = f"index {_indexes(p.qubits)} -> {_indexes(p.candidate_qubits)}"
    if p.resource_kind is ResourceKind.OPERATION:
        return f"{p.operation}({','.join(p.names)}) [{where}]"
    kind = "qubit" if p.resource_kind is ResourceKind.QUBIT else "computational resonator"
    return f"{kind} {p.names[0]} [{where}]"


def resource_label(
    kind: ResourceKind, operation: str | None, qubits: Sequence[int], names: Sequence[str] | None
) -> str:
    """``qubit 3`` and ``cz[3, 4]``; by name ``qubit QB4 [index 3]`` and
    ``cz(QB4,QB5) [index 3,4]``."""
    if names is None:
        return f"qubit {qubits[0]}" if kind is ResourceKind.QUBIT else f"{operation}{list(qubits)}"
    if kind is ResourceKind.OPERATION:
        return operation_label(operation or "", qubits, names)
    word = "qubit" if kind is ResourceKind.QUBIT else "computational resonator"
    return f"{word} {names[0]} [index {_indexes(qubits)}]"


def uncertainty_text(baseline: float | None, candidate: float | None) -> str:
    """`` (provider-reported uncertainty 0.002 -> 0.004)``, or "" when there is none."""
    if baseline is None and candidate is None:
        return ""
    shown = [f"{u:g}" if u is not None else "none" for u in (baseline, candidate)]
    return f"  (provider-reported uncertainty {shown[0]} -> {shown[1]})"


def component_text(component: NamedComponent) -> str:
    """``3=QB4``, or ``6=CR1 (computational resonator)``."""
    text = f"{component.index}={component.name}"
    if component.kind is not ComponentKind.QUBIT:
        text += f" ({KIND_WORDS[component.kind]})"
    return text


def footprint_components(fp: PhysicalFootprint) -> str | None:
    if fp.components is None:
        return None
    return ", ".join(component_text(c) for c in fp.components)
