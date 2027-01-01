"""Qivot's closed list of IQM metric names (ADR 0014, section e). SDK-free.

An observation name (IQM's ``dut_field``) counts only when it has one of these shapes, which
iqm-client 37.1.1's ``QON`` parser reads the same way (a test in the IQM environment checks
every made-up name against it):

- ``characterization.model.<component>.<quantity>[:suffixes]``, quantity ``t1_time``,
  ``t2_time``, ``t2_echo_time`` or ``init_error``;
- ``metrics.<method>.<gate>.<implementation>.<locus>.<metric>[:suffixes]`` for the methods
  and metrics of ``GATE_METRICS``.

Suffixes (``:par=d2``) stay part of the parameter's name, in the sorted order the package
writes them, so two names that differ in a suffix are two parameters. Every other name is not
on the list: it is excluded with ``UNLISTED_REASON`` and reported, never read. Changing the
list changes which values count, so it carries a version (``METRIC_NAMES_VERSION``) that is
part of every IQM snapshot comparison's identity.
"""

import re
from dataclasses import dataclass

METRIC_NAMES_VERSION = "qivot.iqm.metric_names.1"
UNLISTED_REASON = "not in Qivot's list of IQM metric names"

CHARACTERIZATION_QUANTITIES = frozenset({"t1_time", "t2_time", "t2_echo_time", "init_error"})
"""``characterization.model.<component>.<quantity>``: ADR 0014, section e."""
GATE_METRICS = frozenset(
    {
        ("ssro", "fidelity"),
        ("ssro", "assignment_error"),
        ("ssro", "error_0_to_1"),
        ("ssro", "error_1_to_0"),
        ("rb", "fidelity"),
        ("irb", "fidelity"),
        ("qndness", "repeatability"),
    }
)
"""(method, metric) of ``metrics.<method>.<gate>.<impl>.<locus>.<metric>``: ADR 0014, e."""

GATE_METHODS = frozenset(
    {
        "rb",
        "irb",
        "ssro",
        "restless_ssro",
        "rrc",
        "qndness",
        "msmt_qndness",
        "npopex_echo",
        "npopex_long",
        "coherence_cz",
        "ncz_swap",
        "entanglement_coherence",
        "conditional_reset",
        "lru_benchmark",
    }
)
"""The methods iqm-client 37.1.1 parses with the gate shape (``QONGateMetric``). Used only to
tell which component an unlisted name is about; being here does not put a name on the list."""

LOCUS_SEPARATOR = "__"
_PART = re.compile(r"[A-Za-z0-9_]+")
_COMPONENT = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*")


@dataclass(frozen=True)
class MetricName:
    """What an observation name is about, when it has a shape Qivot reads."""

    listed: bool
    """Whether the name is on Qivot's list."""
    gate: str | None
    """IQM's gate name for a gate metric; None for a component's characterization."""
    locus: tuple[str, ...]
    """The component (characterization) or the gate's ordered components."""
    parameter: str
    """Qivot's parameter name: ``<quantity><suffixes>`` for a component,
    ``<method>.<implementation>.<metric><suffixes>`` for a gate."""


def _suffixes(fragments: list[str]) -> str | None:
    """The suffixes in sorted order, or None when one is malformed."""
    pairs: dict[str, str] = {}
    for fragment in fragments:
        if fragment.count("=") != 1:
            return None
        key, value = fragment.split("=")
        if not key or key in pairs:
            return None
        pairs[key] = value
    return "".join(f":{k}={v}" for k, v in sorted(pairs.items()))


def _locus(text: str) -> tuple[str, ...] | None:
    names = tuple(text.split(LOCUS_SEPARATOR))
    if not all(_COMPONENT.fullmatch(n) for n in names):
        return None
    return names


def parse_metric_name(name: str) -> MetricName | None:
    """The name's component or gate and Qivot's parameter name, or None when it names no
    component or gate Qivot can read (a system metric, a setting, an unparseable name)."""
    fragments = name.split(":")
    suffix = _suffixes(fragments[1:])
    if suffix is None:
        return None
    path = fragments[0].split(".")
    if len(path) == 4 and path[:2] == ["characterization", "model"]:
        component, quantity = path[2], path[3]
        if not _COMPONENT.fullmatch(component) or not quantity:
            return None
        return MetricName(
            listed=quantity in CHARACTERIZATION_QUANTITIES,
            gate=None,
            locus=(component,),
            parameter=f"{quantity}{suffix}",
        )
    if len(path) == 6 and path[0] == "metrics" and path[1] in GATE_METHODS:
        method, gate, implementation, locus_text, metric = path[1:]
        locus = _locus(locus_text)
        if locus is None or not all(_PART.fullmatch(p) for p in (gate, implementation, metric)):
            return None
        return MetricName(
            listed=(method, metric) in GATE_METRICS,
            gate=gate,
            locus=locus,
            parameter=f"{method}.{implementation}.{metric}{suffix}",
        )
    return None


def is_listed(name: str) -> bool:
    parsed = parse_metric_name(name)
    return parsed is not None and parsed.listed
