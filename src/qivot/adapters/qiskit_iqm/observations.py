"""IQM quality-metric sets as calibration snapshots (IQM-2; ADR 0014, sections e, f and h).
SDK-free: it reads JSON, so every environment projects and reads a set the same way.

A snapshot keeps three things (the user's decision of 2026-12-31):

- ``quality_metric_set``: the set as IQM sent it, redacted, without the placeholders
  iqm-client fills in (``source``, ``tags``, ``dut_label``, an empty
  ``observation_set_ids``) and without the calibration set's metadata. A missing ``source``
  or ``tags`` therefore records that IQM sent none;
- ``calibration_set_id``: the calibration set the metrics describe;
- ``component_names``: the architecture's qubit and computational-resonator names, and
  nothing else of it.

Never the calibration set itself. No value gets a measurement date and no snapshot a
``calibrated_at`` (section e). A value counts only when its name is on Qivot's list
(``metric_names``); an invalid value, a value of an invalid set, a value that is not a finite
real number and a listed metric a component has no value for are unavailable, each with its
reason (section f), and never zero.

Error messages never quote the input: a document can hold anything.
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import JsonValue

from qivot.adapters.qiskit_iqm.adapter_ids import PROVIDER_ID
from qivot.adapters.qiskit_iqm.jsonable import to_jsonable
from qivot.adapters.qiskit_iqm.metric_names import (
    METRIC_NAMES_VERSION,
    UNLISTED_REASON,
    parse_metric_name,
)
from qivot.adapters.qiskit_iqm.redact import redact_iqm_payload
from qivot.core.ports import CapturedCalibration
from qivot.domain.backend import SnapshotSource
from qivot.domain.comparison import CalibrationValue, ComponentKind
from qivot.domain.snapshot import Measurement

EXTRACTION_METHOD = "qivot.iqm.observations"
EXTRACTION_METHOD_VERSION = "1"

SET_KEY = "quality_metric_set"
CALIBRATION_SET_ID_KEY = "calibration_set_id"
NAMES_KEY = "component_names"
MADE_UP_KEY = "qivot_made_up"
"""Set by Qivot's made-up test data only; shown by ``snapshot show`` when present."""

PLACEHOLDER_SOURCE: dict[str, JsonValue] = {"type": "source_not_loaded"}
PLACEHOLDER_TAGS: list[JsonValue] = ["tags_not_loaded"]
PLACEHOLDER_DUT_LABEL = "unknown"
"""What iqm-client 37.1.1's ``ObservationData.from_observation_lite`` fills in."""

INVALID_REASON = "IQM marked this observation invalid"
SET_INVALID_REASON = "IQM marked this quality-metric set invalid"
MISSING_REASON = "IQM's quality-metric set has no value of this metric for this component"
NOT_REAL_REASON = "IQM gave a value that is not a finite real number"
DUPLICATE_REASON = "IQM's quality-metric set has more than one value of this metric"
REDACTED_NAME = "a name Qivot redacted"

QISKIT_GATES: Mapping[str, str] = {"r": "prx", "cz": "cz", "move": "move", "measure": "measure"}
"""Qiskit operation name -> IQM's gate name in metric names."""
SYMMETRIC_GATES = frozenset({"cz"})
"""Gates whose metrics may name the locus in either order. ``move`` is directional."""

KIND_LABELS = {
    ComponentKind.QUBIT: "qubit",
    ComponentKind.COMPUTATIONAL_RESONATOR: "computational_resonator",
}


class QualityMetricsError(ValueError):
    """The document is not a quality-metric set Qivot can store. Never quotes the input."""


# --- projection ------------------------------------------------------------------------------


def _clean_observation(raw: Mapping[str, JsonValue], set_label: JsonValue) -> dict[str, JsonValue]:
    """The observation without iqm-client's placeholders."""
    out = dict(raw)
    if out.get("source") == PLACEHOLDER_SOURCE:
        del out["source"]
    if out.get("tags") == PLACEHOLDER_TAGS:
        del out["tags"]
    if "dut_label" in out and out["dut_label"] in (PLACEHOLDER_DUT_LABEL, set_label):
        del out["dut_label"]
    if out.get("observation_set_ids") == []:
        del out["observation_set_ids"]
    return out


def _calibration_set_id(document: Mapping[str, JsonValue]) -> str | None:
    described = document.get("describes_id")
    metadata = document.get("calibration_set")
    named = metadata.get("observation_set_id") if isinstance(metadata, dict) else None
    for found in (described, named):
        if found is not None and not isinstance(found, str):
            raise QualityMetricsError("the set's calibration set ID is not text")
    if isinstance(described, str) and isinstance(named, str) and described != named:
        raise QualityMetricsError("the set names two different calibration sets")
    return named if isinstance(named, str) else described if isinstance(described, str) else None


def _names(architecture: JsonValue) -> dict[str, JsonValue]:
    if not isinstance(architecture, dict):
        raise QualityMetricsError("the architecture is not a JSON object")
    found: dict[str, JsonValue] = {}
    seen: set[str] = set()
    for key in ("qubits", "computational_resonators"):
        names = architecture.get(key, [] if key == "computational_resonators" else None)
        if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
            raise QualityMetricsError(f"the architecture's {key} is not a list of names")
        texts = [n for n in names if isinstance(n, str)]
        if seen & set(texts) or len(set(texts)) != len(texts):
            raise QualityMetricsError("the architecture names a component twice")
        seen |= set(texts)
        found[key] = list(names)
    return found


def _json_form(document: Any) -> Any:
    """A pydantic model (iqm-client's) as its JSON dump; anything else as given. Duck-typed,
    so this module imports no provider SDK."""
    dump = getattr(document, "model_dump", None)
    return dump(mode="json") if callable(dump) else document


def project_quality_metrics(
    document: Any, architecture: Any
) -> tuple[dict[str, JsonValue], list[str]]:
    """The snapshot's ``provider_raw`` and the redacted paths. Raises
    ``QualityMetricsError`` for a document that is not a quality-metric set.

    ``document`` is the JSON form or iqm-client's own model (``QualityMetricSet``), which is
    read through its JSON dump, the form the package itself sends and receives."""
    raw_set, set_paths = redact_iqm_payload(to_jsonable(_json_form(document)), f"$.{SET_KEY}")
    raw_arch, arch_paths = redact_iqm_payload(
        to_jsonable(_json_form(architecture)), "$.architecture"
    )
    if not isinstance(raw_set, dict):
        raise QualityMetricsError("the quality-metric set is not a JSON object")
    if raw_set.get("observation_set_type") != "quality-metric-set":
        raise QualityMetricsError("the document is not a quality-metric set")
    observations = raw_set.get("observations")
    if not isinstance(observations, list) or not all(isinstance(o, dict) for o in observations):
        raise QualityMetricsError("the set's observations are not a list of objects")
    label = raw_set.get("dut_label")
    kept = {k: v for k, v in raw_set.items() if k != "calibration_set"}
    ids = [o.get("observation_id") for o in observations if isinstance(o, dict)]
    if kept.get("observation_ids") == ids:
        del kept["observation_ids"]  # iqm-client's deprecated field, derived from observations
    kept["observations"] = [
        _clean_observation(o, label) for o in observations if isinstance(o, dict)
    ]
    provider_raw: dict[str, JsonValue] = {
        SET_KEY: kept,
        CALIBRATION_SET_ID_KEY: _calibration_set_id(raw_set),
        NAMES_KEY: _names(raw_arch),
    }
    return provider_raw, [*set_paths, *arch_paths]


def captured_quality_metrics(
    document: Any,
    architecture: Any,
    *,
    quantum_computer: str,
    captured_at: datetime,
    environment: Mapping[str, str],
) -> CapturedCalibration:
    """A stored-ready capture of one quality-metric set (both forms: the server's short form
    and iqm-client's converted form give the same result)."""
    provider_raw, redactions = project_quality_metrics(document, architecture)
    index = QualityMetricIndex.from_raw(provider_raw)
    return CapturedCalibration(
        provider=PROVIDER_ID,
        backend_name=quantum_computer,
        backend_version=None,
        source=SnapshotSource.LIVE_CALIBRATION,
        captured_at=captured_at,
        calibrated_at=None,
        capture_options={},
        provider_raw=provider_raw,
        redactions=redactions,
        measurements=index.measurements(),
        extraction_method=EXTRACTION_METHOD,
        extraction_method_version=EXTRACTION_METHOD_VERSION,
        environment=dict(environment),
    )


# --- reading a stored set --------------------------------------------------------------------


@dataclass(frozen=True)
class MetricValue:
    value: float | None
    unit: str | None
    uncertainty: float | None
    reason: str | None


def _real(raw: Any) -> float | None:
    if isinstance(raw, bool) or not isinstance(raw, int | float) or not math.isfinite(raw):
        return None
    return float(raw)


GateKey = tuple[str, tuple[str, ...]]


@dataclass
class QualityMetricIndex:
    """A stored set's listed values by component and by gate, and its unlisted names."""

    set_invalid: bool
    kinds: dict[str, ComponentKind]
    component_values: dict[str, dict[str, list[Mapping[str, Any]]]] = field(default_factory=dict)
    gate_values: dict[GateKey, dict[str, list[Mapping[str, Any]]]] = field(default_factory=dict)
    unlisted: list[str] = field(default_factory=list)
    """Every name not on the list, as given (a redacted name as ``REDACTED_NAME``)."""
    unlisted_about: dict[str, tuple[str, ...]] = field(default_factory=dict)
    """An unlisted name -> the components it names, when its shape names any."""
    observations: int = 0
    without_source: int = 0
    without_tags: int = 0

    @classmethod
    def from_raw(cls, raw: Mapping[str, Any]) -> "QualityMetricIndex":
        document = raw.get(SET_KEY)
        names = raw.get(NAMES_KEY)
        if not isinstance(document, Mapping) or not isinstance(names, Mapping):
            raise QualityMetricsError("the snapshot holds no IQM quality-metric set")
        kinds: dict[str, ComponentKind] = {}
        for key, kind in (
            ("qubits", ComponentKind.QUBIT),
            ("computational_resonators", ComponentKind.COMPUTATIONAL_RESONATOR),
        ):
            listed = names.get(key)
            if not isinstance(listed, list):
                raise QualityMetricsError(f"the snapshot's {key} is not a list of names")
            kinds.update({n: kind for n in listed if isinstance(n, str)})
        index = cls(set_invalid=document.get("invalid") is True, kinds=kinds)
        observations = document.get("observations")
        for o in observations if isinstance(observations, list) else []:
            if isinstance(o, Mapping):
                index._add(o)
        return index

    def _add(self, o: Mapping[str, Any]) -> None:
        self.observations += 1
        self.without_source += "source" not in o
        self.without_tags += "tags" not in o
        name = o.get("dut_field")
        parsed = parse_metric_name(name) if isinstance(name, str) else None
        if parsed is None or not parsed.listed:
            shown = name if isinstance(name, str) else REDACTED_NAME
            self.unlisted.append(shown)
            if parsed is not None:
                self.unlisted_about[shown] = parsed.locus
            return
        if parsed.gate is None:
            table = self.component_values.setdefault(parsed.locus[0], {})
        else:
            table = self.gate_values.setdefault((parsed.gate, parsed.locus), {})
        table.setdefault(parsed.parameter, []).append(o)

    def value(self, found: Sequence[Mapping[str, Any]] | None) -> MetricValue:
        """One listed metric of one resource, from its observations (none: missing)."""
        if not found:
            gap = SET_INVALID_REASON if self.set_invalid else MISSING_REASON
            return MetricValue(None, None, None, gap)
        o = found[0]
        unit = o.get("unit") if isinstance(o.get("unit"), str) else None
        uncertainty = _real(o.get("uncertainty"))
        value = _real(o.get("value"))
        reason: str | None = None
        if self.set_invalid:
            reason = SET_INVALID_REASON
        elif len(found) > 1:
            reason, uncertainty = DUPLICATE_REASON, None
        elif o.get("invalid", False) is not False:
            reason = INVALID_REASON
        elif value is None:
            reason = NOT_REAL_REASON
        return MetricValue(None if reason else value, unit, uncertainty, reason)

    def _expected_component(self, kind: ComponentKind) -> set[str]:
        return {
            p
            for name, table in self.component_values.items()
            if self.kinds.get(name, ComponentKind.QUBIT) is kind
            for p in table
        }

    def _expected_gate(self, gate: str, size: int) -> set[str]:
        return {
            p
            for (g, locus), table in self.gate_values.items()
            if g == gate and len(locus) == size
            for p in table
        }

    @staticmethod
    def _values(
        index: "QualityMetricIndex",
        table: Mapping[str, Sequence[Mapping[str, Any]]],
        expected: Iterable[str],
    ) -> list[CalibrationValue]:
        found = []
        for parameter in sorted(set(expected) | set(table)):
            v = index.value(table.get(parameter))
            found.append(
                CalibrationValue(
                    name=parameter,
                    value=v.value,
                    unit=v.unit,
                    unusable_reason=v.reason,
                    uncertainty=v.uncertainty,
                )
            )
        return found

    def component(self, name: str, kind: ComponentKind) -> list[CalibrationValue]:
        """Every listed metric IQM gives for a component of this kind, this one's or
        unavailable with the reason."""
        table = self.component_values.get(name, {})
        return self._values(self, table, self._expected_component(kind))

    def gate(self, gate: str, locus: tuple[str, ...]) -> list[CalibrationValue]:
        table = self.gate_values.get((gate, locus))
        if table is None and gate in SYMMETRIC_GATES:
            table = self.gate_values.get((gate, tuple(reversed(locus))))
        return self._values(self, table or {}, self._expected_gate(gate, len(locus)))

    def measurements(self) -> list[Measurement]:
        """One row per listed (resource, parameter) IQM gives; invalid and unusable values are
        null, and no row is dated (section f)."""
        rows = []
        for name, table in sorted(self.component_values.items()):
            kind = self.kinds.get(name)
            for parameter, found in sorted(table.items()):
                v = self.value(found)
                rows.append(
                    Measurement(
                        resource_kind=KIND_LABELS[kind] if kind else "component",
                        resource=name,
                        parameter=parameter,
                        value=v.value,
                        unit=v.unit,
                    )
                )
        for (gate, locus), table in sorted(self.gate_values.items()):
            for parameter, found in sorted(table.items()):
                v = self.value(found)
                rows.append(
                    Measurement(
                        resource_kind="gate",
                        resource=gate_resource(gate, locus),
                        parameter=parameter,
                        value=v.value,
                        unit=v.unit,
                    )
                )
        return rows

    def unlisted_for(self, components: set[str]) -> tuple[list[str], int]:
        """Unlisted names about the given components only, and how many others there are."""
        about = sorted(
            n
            for n in set(self.unlisted)
            if (c := self.unlisted_about.get(n)) and set(c) <= components
        )
        return about, len(self.unlisted) - sum(self.unlisted.count(n) for n in about)


def gate_resource(gate: str, locus: Sequence[str]) -> str:
    return f"{gate}/{'__'.join(locus)}"


def unlisted_exclusions(index: QualityMetricIndex, components: set[str]) -> list[str]:
    """The reader's exclusions: each unlisted name about the footprint's components, and the
    count of the others, which ``snapshot show`` lists."""
    about, others = index.unlisted_for(components)
    found = [f"{name}: {UNLISTED_REASON} ({METRIC_NAMES_VERSION})" for name in about]
    if others:
        found.append(
            f"{others} other observation name(s) of the set: {UNLISTED_REASON} "
            f"({METRIC_NAMES_VERSION}); `qivot snapshot show` lists them"
        )
    return found
