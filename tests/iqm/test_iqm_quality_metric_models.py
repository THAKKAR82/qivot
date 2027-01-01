"""The made-up quality-metric sets against the installed iqm-client (IQM-2; ADR 0014, section
e): the package's own models accept every file, its own conversion of the short form gives the
snapshot Qivot stores from the converted form, its QON parser reads Qivot's listed names the same
way, and the generator's component names are the fake Garnet's. Offline: no service is called."""

import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from iqm.qiskit_iqm import IQMFakeGarnet
from iqm.station_control.client.qon import QON, QONCharacterization, QONGateMetric
from iqm.station_control.interface.models.observation import ObservationData
from iqm.station_control.interface.models.observation_set import (
    QualityMetrics,
    QualityMetricSet,
)

from qivot.adapters.qiskit_iqm.metric_names import parse_metric_name
from qivot.adapters.qiskit_iqm.observations import MADE_UP_KEY, captured_quality_metrics
from qivot.services.snapshot_service import snapshot_content_hash

pytestmark = [
    pytest.mark.iqm,
    pytest.mark.filterwarnings(
        "ignore:Direct instantiation of `ObservationLite` is deprecated:DeprecationWarning"
    ),
]
"""iqm-client 37.1.1's own server model, ``QualityMetrics``, holds ``ObservationLite``
observations, and the package builds them itself when it receives a set
(``StationControlStorage.get_calibration_set_quality_metric_set``); the warning is about that
model, not about Qivot's code, which never builds one."""

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests" / "fixtures" / "iqm_quality_metrics"
GENERATOR = ROOT / "scripts" / "generate_iqm_quality_metrics.py"
SETS = ("set_a", "set_b", "set_invalid", "set_not_finalized")


def load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def generator() -> ModuleType:
    spec = importlib.util.spec_from_file_location("generate_iqm_quality_metrics", GENERATOR)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def package_conversion(short: dict[str, Any]) -> QualityMetricSet:
    """What ``StationControlStorage.get_calibration_set_quality_metric_set`` does with the
    server's short form, without the request."""
    metrics = QualityMetrics.model_validate(short)
    observations = [
        ObservationData.from_observation_lite(o, dut_label=metrics.dut_label)
        for o in metrics.observations
    ]
    return QualityMetricSet(
        **metrics.model_dump(exclude={"observations"}), observations=observations
    )


def snapshot_of(document: object) -> Any:
    from datetime import UTC, datetime

    return captured_quality_metrics(
        document,
        load("garnet_architecture.json"),
        quantum_computer="garnet",
        captured_at=datetime(2030, 1, 6, 9, 0, 2, tzinfo=UTC),
        environment={"note": "made up"},
    )


@pytest.mark.parametrize("name", SETS)
def test_the_package_accepts_both_forms(name: str) -> None:
    QualityMetrics.model_validate(load(f"{name}.short.json"))
    QualityMetricSet.model_validate(load(f"{name}.converted.json"))


@pytest.mark.parametrize("name", SETS)
def test_the_package_conversion_gives_the_stored_snapshot(name: str) -> None:
    """The live capture (IQM-3) receives the package's converted model; the snapshot is the
    one the committed short form gives, except the made-up marker, which the package's model
    does not keep (it ignores keys it does not know)."""
    from_package = snapshot_of(package_conversion(load(f"{name}.short.json")))
    from_short = snapshot_of(load(f"{name}.short.json"))
    expected = json.loads(json.dumps(from_short.provider_raw))
    del expected["quality_metric_set"][MADE_UP_KEY]
    assert from_package.provider_raw == expected
    assert from_package.measurements == from_short.measurements


def test_the_package_conversion_drops_the_calibration_set_and_adds_placeholders() -> None:
    converted = package_conversion(load("set_a.short.json")).model_dump(mode="json")
    assert "calibration_set" not in converted
    first = converted["observations"][0]
    assert first["source"] == {"type": "source_not_loaded"}
    assert first["tags"] == ["tags_not_loaded"]


def _names() -> list[str]:
    return sorted(
        {o["dut_field"] for name in SETS for o in load(f"{name}.short.json")["observations"]}
    )


@pytest.mark.parametrize("name", _names())
def test_qon_reads_every_listed_name_the_same_way(name: str) -> None:
    parsed = parse_metric_name(name)
    if parsed is None or not parsed.listed:
        return
    qon = QON.from_str(name)
    assert str(qon) == name
    if parsed.gate is None:
        assert isinstance(qon, QONCharacterization)
        assert (qon.component,) == parsed.locus
        assert parsed.parameter.startswith(qon.quantity)
    else:
        assert isinstance(qon, QONGateMetric)
        assert (qon.gate, tuple(qon.locus)) == (parsed.gate, parsed.locus)
        assert parsed.parameter.startswith(f"{qon.method}.{qon.implementation}.{qon.metric}")


def test_the_generator_uses_the_fake_garnets_component_names() -> None:
    gen = generator()
    architecture = IQMFakeGarnet().architecture
    assert list(architecture.qubits) == gen.QUBITS
    assert {frozenset(c) for c in gen.COUPLINGS} == {
        frozenset(locus) for locus in architecture.gates["cz"].loci
    }
    assert load("garnet_architecture.json")["qubits"] == list(architecture.qubits)


def test_a_made_up_set_validates_as_the_package_short_form_with_snapshot_hashes_equal() -> None:
    short = snapshot_of(load("set_b.short.json"))
    converted = snapshot_of(load("set_b.converted.json"))
    assert snapshot_content_hash(short) == snapshot_content_hash(converted)
