"""IQM quality-metric sets as snapshots (IQM-2; ADR 0014, sections e, f and h). Offline and
provider-free: the sets are made up (``tests/fixtures/iqm_quality_metrics/``) and the
footprint runs are the committed fake-Garnet records, so every case reads the same in the IBM,
IQM and core-only environments."""

import json
import math
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import iqm_quality_data as q
from qivot.adapters.qiskit_iqm.metric_names import (
    METRIC_NAMES_VERSION,
    parse_metric_name,
)
from qivot.adapters.qiskit_iqm.observations import (
    DUPLICATE_REASON,
    INVALID_REASON,
    MISSING_REASON,
    NOT_REAL_REASON,
    SET_INVALID_REASON,
    QualityMetricIndex,
    QualityMetricsError,
    captured_quality_metrics,
    project_quality_metrics,
)
from qivot.adapters.qiskit_iqm.quality_metrics import set_times
from qivot.cli.app import app
from qivot.compare.set_age import minimum_age_reason
from qivot.core.ports import SetTimes
from qivot.domain.comparison import CalibrationValue, ComponentKind
from qivot.services.snapshot_service import snapshot_content_hash
from qivot.storage.snapshots import SqliteSnapshotRepository

runner = CliRunner()
CAPTURED = datetime(2030, 1, 6, 9, 0, 2, tzinfo=UTC)


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    store = tmp_path / "store"
    store.mkdir()
    monkeypatch.setenv("QIVOT_HOME", str(store))
    for name in ("IQM_TOKEN", "IQM_TOKENS_FILE"):
        monkeypatch.delenv(name, raising=False)
    yield store


def cli(*args: str, code: int = 0) -> str:
    result = runner.invoke(app, list(args))
    assert result.exit_code == code, (result.exit_code, result.output, result.exception)
    return result.stdout


def capture(doc: q.Document) -> Any:
    return captured_quality_metrics(
        doc,
        q.architecture(),
        quantum_computer=q.DEVICE,
        captured_at=CAPTURED,
        environment=q.ENVIRONMENT,
    )


# --- the snapshot (items 2 and 6) -------------------------------------------------------------


@pytest.mark.parametrize("name", ["set_a", "set_b", "set_invalid", "set_not_finalized"])
def test_both_input_forms_give_the_same_snapshot(name: str) -> None:
    short = capture(q.document(f"{name}.short.json"))
    converted = capture(q.document(f"{name}.converted.json"))
    assert short.provider_raw == converted.provider_raw
    assert snapshot_content_hash(short) == snapshot_content_hash(converted)
    assert short.measurements == converted.measurements


def test_the_snapshot_keeps_the_set_the_calibration_set_id_and_names_only() -> None:
    doc = q.document("set_a.short.json")
    captured = capture(doc)
    raw = captured.provider_raw
    assert set(raw) == {"quality_metric_set", "calibration_set_id", "component_names"}
    assert raw["calibration_set_id"] == doc["calibration_set"]["observation_set_id"]
    assert "calibration_set" not in raw["quality_metric_set"]
    assert raw["component_names"] == {
        "qubits": q.architecture()["qubits"],
        "computational_resonators": [],
    }
    assert captured.calibrated_at is None
    assert captured.backend_version is None
    assert captured.extraction_method == "qivot.iqm.observations"
    assert captured.extraction_method_version == "1"
    assert all(m.measured_at is None for m in captured.measurements)


def test_placeholders_are_never_stored_and_a_real_source_is_kept() -> None:
    doc = q.document("set_a.converted.json")
    doc["observations"][0]["source"] = {"type": "made_up_source", "detail": "made up"}
    doc["observations"][0]["tags"] = ["made_up_tag"]
    observations = capture(doc).provider_raw["quality_metric_set"]["observations"]
    assert observations[0]["source"] == {"type": "made_up_source", "detail": "made up"}
    assert observations[0]["tags"] == ["made_up_tag"]
    text = json.dumps(observations[1:])
    for placeholder in ("source_not_loaded", "tags_not_loaded", '"dut_label"'):
        assert placeholder not in text
    index = QualityMetricIndex.from_raw(capture(doc).provider_raw)
    n = len(doc["observations"])
    assert (index.observations, index.without_source, index.without_tags) == (n, n - 1, n - 1)


def test_a_full_calibration_set_is_never_stored() -> None:
    doc = q.document("set_a.short.json")
    doc["calibration_set"]["observations"] = [{"dut_field": "controllers.QB1.made_up"}]
    assert "controllers.QB1.made_up" not in json.dumps(capture(doc).provider_raw)


def test_a_set_naming_two_calibration_sets_is_refused() -> None:
    doc = q.document("set_a.short.json")
    doc["describes_id"] = "00000000-0000-0000-0000-00000000abcd"
    with pytest.raises(QualityMetricsError, match="two different calibration sets"):
        capture(doc)


@pytest.mark.parametrize(
    "document",
    [[], {"observation_set_type": "calibration-set", "observations": []}, {"observations": 3}],
)
def test_a_document_that_is_no_quality_metric_set_is_refused(document: Any) -> None:
    with pytest.raises(QualityMetricsError):
        project_quality_metrics(document, q.architecture())


# --- the closed list (item 3) -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "gate", "locus", "parameter"),
    [
        ("characterization.model.QB1.t1_time", None, ("QB1",), "t1_time"),
        ("characterization.model.QB1.t2_echo_time", None, ("QB1",), "t2_echo_time"),
        (
            "characterization.model.QB1.init_error:measure=measure.constant:herald=x.y",
            None,
            ("QB1",),
            "init_error:herald=x.y:measure=measure.constant",
        ),
        (
            "metrics.ssro.measure.constant.QB2.fidelity",
            "measure",
            ("QB2",),
            "ssro.constant.fidelity",
        ),
        (
            "metrics.rb.prx.drag_crf.QB4.fidelity:par=d2",
            "prx",
            ("QB4",),
            "rb.drag_crf.fidelity:par=d2",
        ),
        (
            "metrics.irb.cz.crf.QB4__QB5.fidelity:par=d2",
            "cz",
            ("QB4", "QB5"),
            "irb.crf.fidelity:par=d2",
        ),
        (
            "metrics.qndness.measure.constant.QB1.repeatability",
            "measure",
            ("QB1",),
            "qndness.constant.repeatability",
        ),
    ],
)
def test_listed_names(name: str, gate: str | None, locus: tuple[str, ...], parameter: str) -> None:
    parsed = parse_metric_name(name)
    assert parsed is not None and parsed.listed
    assert (parsed.gate, parsed.locus, parsed.parameter) == (gate, locus, parameter)


@pytest.mark.parametrize(
    "name",
    [
        "characterization.model.QB1.frequency",
        "metrics.rrc.measure.constant.QB1.fidelity",
        "metrics.ssro.measure.constant.QB1.made_up",
        "metrics.ghz_state.QB1__QB2.fidelity",
        "controllers.QB1.drive.frequency",
        "gates.prx.drag_crf.QB1.amplitude",
        "characterization.model.QB1.t1_time:badsuffix",
        "nonsense",
    ],
)
def test_unlisted_names(name: str) -> None:
    parsed = parse_metric_name(name)
    assert parsed is None or not parsed.listed


def test_unlisted_names_are_excluded_and_reported_never_read() -> None:
    index = QualityMetricIndex.from_raw(capture(q.document("set_a.short.json")).provider_raw)
    assert sorted(index.unlisted) == [
        "characterization.model.QB4.frequency",
        "controllers.QB4.drive.frequency",
        "made_up.name.that_no_parser_reads",
        "metrics.ghz_state.QB4__QB5__QB9.fidelity",
        "metrics.rrc.measure.constant.QB5.made_up_quantity",
    ]
    qb4 = {v.name for v in index.component("QB4", ComponentKind.QUBIT)}
    assert "frequency" not in qb4
    rows = capture(q.document("set_a.short.json")).measurements
    assert not [m for m in rows if "frequency" in m.parameter or "made_up" in m.parameter]


# --- unavailable values (item 4) and units (item 5) -------------------------------------------


def _values(doc: q.Document, component: str = "QB4") -> dict[str, CalibrationValue]:
    index = QualityMetricIndex.from_raw(capture(doc).provider_raw)
    return {v.name: v for v in index.component(component, ComponentKind.QUBIT)}


def _gate(doc: q.Document, gate: str, locus: tuple[str, ...]) -> dict[str, CalibrationValue]:
    index = QualityMetricIndex.from_raw(capture(doc).provider_raw)
    return {v.name: v for v in index.gate(gate, locus)}


def test_an_invalid_observation_is_unavailable_with_its_reason() -> None:
    found = _gate(q.document("set_b.short.json"), "prx", ("QB4",))["rb.drag_crf.fidelity:par=d2"]
    assert (found.value, found.unusable_reason) == (None, INVALID_REASON)


def test_every_value_of_an_invalid_set_is_unavailable() -> None:
    values = _values(q.document("set_invalid.short.json"))
    assert values and all(v.value is None for v in values.values())
    assert {v.unusable_reason for v in values.values()} == {SET_INVALID_REASON}


def test_a_missing_metric_is_unavailable_for_that_component() -> None:
    found = _values(q.document("set_b.short.json"), "QB5")["t2_echo_time"]
    assert (found.value, found.unusable_reason) == (None, MISSING_REASON)


@pytest.mark.parametrize("value", [True, "0.5", {"$complex": [0.5, 0.0]}, [0.5], None, math.nan])
def test_a_value_that_is_no_finite_real_number_is_unavailable(value: Any) -> None:
    doc = q.document("set_a.short.json")
    doc["observations"][0]["value"] = value
    found = _values(doc, "QB1")["t1_time"]
    assert (found.value, found.unusable_reason) == (None, NOT_REAL_REASON)
    assert not next(
        m for m in capture(doc).measurements if m.resource == "QB1" and m.parameter == "t1_time"
    ).value


def test_a_name_given_twice_is_unavailable() -> None:
    doc = q.document("set_a.short.json")
    doc["observations"].append(dict(doc["observations"][0], observation_id=99999))
    found = _values(doc, "QB1")["t1_time"]
    assert (found.value, found.unusable_reason) == (None, DUPLICATE_REASON)


def test_units_are_kept_as_given_and_fidelity_and_error_stay_separate() -> None:
    a = _values(q.document("set_a.short.json"))
    b = _values(q.document("set_b.short.json"), "QB5")
    assert a["t1_time"].unit == "s"
    assert b["t2_time"].unit == "us" and b["t2_time"].value == 21.5
    measure = _gate(q.document("set_a.short.json"), "measure", ("QB4",))
    fidelity = measure["ssro.constant.fidelity"].value
    errors = [measure[f"ssro.constant.error_{s}"].value for s in ("0_to_1", "1_to_0")]
    assert fidelity is not None and all(e is not None for e in errors)
    assert measure["ssro.constant.fidelity"].unit == ""


def test_uncertainty_is_kept_and_omitted_from_json_when_none() -> None:
    doc = q.document("set_a.short.json")
    rb = _gate(doc, "prx", ("QB4",))["rb.drag_crf.fidelity:par=d2"]
    t1 = _values(doc)["t1_time"]
    assert rb.uncertainty is not None
    assert "uncertainty" in rb.model_dump_json()
    assert "uncertainty" not in t1.model_dump_json()
    assert "unusable_reason" not in t1.model_dump_json()


def test_cz_is_read_in_either_order_and_move_is_directional() -> None:
    doc = q.document("set_a.short.json")
    assert _gate(doc, "cz", ("QB5", "QB4")) == _gate(doc, "cz", ("QB4", "QB5"))
    index = QualityMetricIndex.from_raw(capture(doc).provider_raw)
    index.gate_values[("move", ("QB1", "QB2"))] = index.gate_values[("cz", ("QB1", "QB2"))]
    assert {v.value for v in index.gate("move", ("QB2", "QB1"))} == {None}


# --- times (items 6 and 7, as changed on 2026-12-31) ------------------------------------------


T0 = datetime(2030, 1, 6, 8, 0, 0, tzinfo=UTC)


def _times(start: datetime | None, end: datetime | None, **problems: str) -> SetTimes:
    return SetTimes(
        created_at=start,
        created_problem=problems.get("created"),
        finalized_at=end,
        finalized_problem=problems.get("finalized", "is missing" if end is None else None),
        basis="from the time IQM finalized the set",
        no_value_dates="IQM gives no measurement time for a value",
        assumption="assumed",
    )


@pytest.mark.parametrize(
    ("times", "first_live", "as_of", "reason"),
    [
        (_times(T0, None), T0, T0, "set not finalized"),
        (
            _times(T0, None, finalized="has no time zone"),
            T0,
            T0,
            "the set's finalized time has no time zone",
        ),
        (
            _times(T0, T0 - timedelta(seconds=1)),
            T0,
            T0,
            "the set's finalized time is earlier than its created time",
        ),
        (
            _times(T0, T0 + timedelta(hours=2)),
            T0 + timedelta(hours=1),
            T0 + timedelta(hours=3),
            "the set's finalized time is later than the time Qivot captured it",
        ),
        (
            _times(T0, T0 + timedelta(hours=1)),
            T0 + timedelta(hours=1),
            T0 + timedelta(minutes=30),
            "the set's finalized time is later than the as-of time",
        ),
        (
            _times(None, T0, created="is missing"),
            T0,
            T0,
            "the set's created time is missing, so the order of the set's times cannot be checked",
        ),
        (
            _times(None, T0, created="has no time zone"),
            T0,
            T0,
            "the set's created time has no time zone, so the order of the set's times cannot be "
            "checked",
        ),
    ],
)
def test_no_minimum_age_with_the_reason(
    times: SetTimes, first_live: datetime, as_of: datetime, reason: str
) -> None:
    assert minimum_age_reason(times, first_live, as_of) == reason


def test_a_minimum_age_when_every_time_is_in_order() -> None:
    times = _times(T0, T0 + timedelta(seconds=2))
    assert minimum_age_reason(times, T0 + timedelta(hours=1), T0 + timedelta(hours=1)) is None


@pytest.mark.parametrize(
    ("end", "problem"),
    [(None, "is missing"), ("2030-01-06T08:00:02", "has no time zone"), (3, "is not a time")],
)
def test_the_set_times_read_from_the_stored_set(end: Any, problem: str) -> None:
    doc = q.document("set_a.short.json")
    doc["end_timestamp"] = end
    repository_snapshot = _snapshot(doc)
    times = set_times(repository_snapshot)
    assert times is not None
    assert times.finalized_at is None and times.finalized_problem == problem


def _snapshot(doc: q.Document) -> Any:
    from qivot.domain.snapshot import CalibrationSnapshot

    captured = capture(doc)
    return CalibrationSnapshot(
        snapshot_id="01MADEUPSNAPSHOT0000000000",
        content_hash=snapshot_content_hash(captured),
        provider=captured.provider,
        backend_name=captured.backend_name,
        backend_version=None,
        source=captured.source,
        captured_at=captured.captured_at,
        calibrated_at=None,
        capture_options={},
        extraction_method=captured.extraction_method,
        extraction_method_version=captured.extraction_method_version,
        redactions=[],
        environment=captured.environment,
        provider_raw=captured.provider_raw,
    )


# --- commands (items 7, 8 and 9) --------------------------------------------------------------


def test_snapshots_and_snapshot_show(home: Path) -> None:
    ids = q.standard_store(home)
    listing = cli("snapshots")
    assert ids["set_a"] in listing and "garnet" in listing
    shown = cli("snapshot", "show", ids["set_b"])
    assert "calibrated at:  unknown" in shown
    assert "first captured: 2030-01-06T09:00:02+00:00" in shown
    assert "set created:    2030-01-06T08:00:00+00:00 (IQM's time; no age is calculated" in shown
    assert "set finalized:  2030-01-06T08:00:02+00:00" in shown
    assert "minimum age at capture: every value was at least 1.0 h old (from the time IQM " in shown
    assert "made up: MADE-UP DATA" in shown
    assert "unavailable, IQM marked this observation invalid: 1" in shown
    assert "characterization.model.QB4.frequency" in shown
    assert (
        "assumption: the minimum age assumes that a value is measured before it is saved" in shown
    )
    data = json.loads(cli("snapshot", "show", ids["set_b"], "--json"))
    assert data["calibrated_at"] is None


def test_a_set_that_is_not_finalized_shows_no_minimum_age(home: Path) -> None:
    doc = q.document("set_not_finalized.short.json")
    snapshot = q.save_set(home, doc, CAPTURED + timedelta(days=3))
    shown = cli("snapshot", "show", snapshot)
    assert "    set not finalized" in shown
    assert "minimum age at capture: none (set not finalized)" in shown


def test_snapshot_compare_by_name_with_a_fake_footprint(home: Path) -> None:
    ids = q.standard_store(home)
    args = ["snapshot", "compare", ids["set_a"], ids["set_b"], "--footprint-run", ids["run"]]
    refused = json.loads(cli(*args, "--json"))
    assert refused["status"] == "not_comparable"
    assert "allow_footprint_backend_mismatch" in refused["hardware"]["reason"]
    found = json.loads(cli(*args, "--allow-footprint-backend-mismatch", "--json"))
    assert found["status"] == "changed"
    assert found["resource_naming"] == "qiskit_iqm.component_names.v1"
    assert found["value_rules"] == METRIC_NAMES_VERSION
    assert "not a copy of garnet" in found["footprint_note"]
    params = {(p["operation"], tuple(p["names"]), p["parameter"]): p for p in _params(found)}
    t1 = params[(None, ("QB4",), "t1_time")]
    assert t1["status"] == "changed" and t1["qubits"] == [3]
    invalid = params[("r", ("QB4",), "rb.drag_crf.fidelity:par=d2")]
    assert (invalid["status"], invalid["candidate_unusable_reason"]) == (
        "unavailable",
        INVALID_REASON,
    )
    assert invalid["baseline"] is not None and invalid["candidate"] is None
    missing = params[(None, ("QB5",), "t2_echo_time")]
    assert (missing["status"], missing["candidate_unusable_reason"]) == (
        "unavailable",
        MISSING_REASON,
    )
    units = params[(None, ("QB5",), "t2_time")]
    assert units["status"] == "not_comparable" and units["delta"] is None
    cz = params[("cz", ("QB4", "QB5"), "irb.crf.fidelity:par=d2")]
    assert cz["baseline_uncertainty"] is not None and cz["candidate_uncertainty"] == 0.004321
    assert cz["delta"] == pytest.approx(0.961234 - cz["baseline"])
    excluded = found["hardware"]["excluded"]
    assert any("characterization.model.QB4.frequency" in x for x in excluded)
    assert any("3 other observation name(s)" in x for x in excluded)
    summary = cli(*args, "--allow-footprint-backend-mismatch")
    assert (
        "note: iqm_fake_garnet is a simulator whose architecture and error profile are not a "
        in summary
    )
    verbose = cli(*args, "--allow-footprint-backend-mismatch", "--verbose")
    assert "provider-reported uncertainty" in verbose
    assert "qubit QB4 [index 3] t1_time" in verbose


def _params(comparison: dict[str, Any]) -> list[dict[str, Any]]:
    return comparison["hardware"]["shared_resource_parameters"]  # type: ignore[no-any-return]


def test_a_renumbered_footprint_reads_the_same_components(home: Path) -> None:
    ids = q.standard_store(home)
    base = ["snapshot", "compare", ids["set_a"], ids["set_b"], "--allow-footprint-backend-mismatch"]
    first = json.loads(cli(*base, "--footprint-run", ids["run"], "--json"))
    moved = json.loads(cli(*base, "--footprint-run", ids["renumbered"], "--json"))

    def by_name(c: dict[str, Any]) -> dict[Any, Any]:
        return {
            (p["operation"], tuple(p["names"]), p["parameter"]): (
                p["status"],
                p["baseline"],
                p["candidate"],
            )
            for p in _params(c)
        }

    assert by_name(first) == by_name(moved)
    assert {tuple(p["qubits"]) for p in _params(moved)} >= {(10,), (11,), (10, 11)}
    assert first["snapshot_comparison_id"] != moved["snapshot_comparison_id"]


def test_a_fake_not_listed_against_the_device_is_not_comparable(home: Path) -> None:
    ids = q.standard_store(home)
    data = q.run_data()
    data["run_id"] = "01MAZZKG9H26SYVBSW08E0APOL"
    data["backend"]["name"] = "iqm_fake_apollo"
    from qivot.domain.run import Run

    q.save_runs(home, Run.model_validate(data))
    found = json.loads(
        cli(
            "snapshot",
            "compare",
            ids["set_a"],
            ids["set_b"],
            "--footprint-run",
            data["run_id"],
            "--allow-footprint-backend-mismatch",
            "--json",
        )
    )
    assert found["status"] == "not_comparable"
    assert "iqm_fake_apollo has no entry in" in found["hardware"]["reason"]
    assert _params(found) == []


def test_a_footprint_component_missing_from_the_snapshot_is_not_comparable(home: Path) -> None:
    ids = q.standard_store(home)
    arch = q.architecture()
    arch["qubits"] = [n for n in arch["qubits"] if n != "QB5"]
    doc = q.document("set_a.short.json")
    doc["observation_set_id"] = "00000000-0000-0000-0000-0000000000a1"
    small = q.save_set(home, doc, CAPTURED, arch=arch)
    found = json.loads(
        cli(
            "snapshot",
            "compare",
            small,
            ids["set_b"],
            "--footprint-run",
            ids["run"],
            "--allow-footprint-backend-mismatch",
            "--json",
        )
    )
    assert found["status"] == "not_comparable"
    assert "qubit QB5" in found["hardware"]["reason"]


def test_a_run_without_a_component_map_is_not_comparable(home: Path) -> None:
    ids = q.standard_store(home)
    data = q.run_data()
    data["run_id"] = "01MAZZKG9H26SYVBSW08E0NOMP"
    del data["backend_snapshot"]["provider_raw"]["iqm_component_indexes"]
    from qivot.domain.run import Run

    q.save_runs(home, Run.model_validate(data))
    found = json.loads(
        cli(
            "snapshot",
            "compare",
            ids["set_a"],
            ids["set_b"],
            "--footprint-run",
            data["run_id"],
            "--allow-footprint-backend-mismatch",
            "--json",
        )
    )
    assert found["status"] == "not_comparable"
    assert "cannot be named" in found["hardware"]["reason"]


def test_the_fake_is_never_compared_with_the_device(home: Path) -> None:
    ids = q.standard_store(home)
    out = cli("snapshot", "compare-run", ids["run"], ids["set_b"], "--json")
    found = json.loads(out)
    assert found["hardware"]["shared_resource_parameters"] == []
    assert found["status"] in ("unavailable", "not_comparable")


def test_snapshot_ages_shows_the_minimum_age_and_why_there_is_no_age(home: Path) -> None:
    ids = q.standard_store(home)
    args = ["snapshot", "ages", ids["set_b"], "--footprint-run", ids["run"]]
    text = cli(*args, "--as-of", "2030-01-08T08:00:02+00:00")
    assert (
        "Oldest: no value has an age of its own; every value is at least 2.0 days old (from "
        in text
    )
    assert "no per-value age: IQM gives no measurement time for a value" in text
    assert "set created 2030-01-06 08:00:00Z; set finalized 2030-01-06 08:00:02Z" in text
    assert "not a copy of garnet" in text
    assert "from the fake's calibration" not in text
    assert "footprint: 2 qubits (3=QB4, 4=QB5)" in text
    data = json.loads(cli(*args, "--as-of", "2030-01-08T08:00:02+00:00", "--json"))
    age = data["set_age"]
    assert age["minimum_age_at_as_of"]["value"] == 172800.0
    assert age["minimum_age_at_capture"]["value"] == 3600.0
    assert all(e["measured_at"] is None for g in data["groups"] for e in g["entries"])
    assert all(e["age_at_as_of"] is None for g in data["groups"] for e in g["entries"])
    assert data["history_coverage"] is None
    assert all(g["history"] is None for g in data["groups"])
    assert data["limitations"][0].startswith("The provider dates no value. The only age given")
    verbose = cli(*args, "--as-of", "2030-01-08T08:00:02+00:00", "--verbose")
    assert (
        "assumption: the minimum age assumes that a value is measured before it is saved" in verbose
    )
    assert "value unavailable (IQM marked this observation invalid)" in verbose
    assert "Stored history:\n  not read: no value has a date of its own" in verbose
    assert "stored interval" not in text and "stored history window" not in text


def test_snapshot_ages_without_a_minimum_age(home: Path) -> None:
    ids = q.standard_store(home)
    text = cli(
        "snapshot", "ages", ids["set_b"], "--footprint-run", ids["run"], "--as-of",
        "2030-01-06T08:00:01+00:00",
    )  # fmt: skip
    assert "minimum age: none (the set's finalized time is later than the as-of time)." in text


# --- check (items 7 and 8) --------------------------------------------------------------------


def _check_file(older_than: int | None = None, **value: Any) -> str:
    head = (
        'schema = "qivot.checks.1"\n\n[[check]]\nname = "c"\n'
        f'device = "garnet"\nfootprint_run = "{q.FOOTPRINT_RUN}"\n'
        'snapshot_max_age_hours = "no_limit"\n'
    )
    if older_than is not None:
        return (
            head
            + f'kind = "calibration_age"\nparameter = "t1_time"\nolder_than_hours = {older_than}\n'
        )
    lines = [f"{k} = {json.dumps(v)}" for k, v in value.items()]
    return head + 'kind = "calibration_value"\n' + "\n".join(lines) + "\n"


def run_check(home: Path, text: str, as_of: str, *extra: str, code: int) -> str:
    path = home.parent / "checks.toml"
    path.write_text(text, encoding="utf-8")
    return cli("check", str(path), "--as-of", as_of, *extra, code=code)


def test_check_selects_an_iqm_snapshot_whose_calibrated_at_is_null(home: Path) -> None:
    ids = q.standard_store(home)
    repository = SqliteSnapshotRepository(home / "qci.db", read_only=True)
    try:
        assert repository.get(ids["set_b"]).calibrated_at is None
    finally:
        repository.close()
    out = run_check(
        home,
        _check_file(parameter="t1_time", unit="s", when="any_below", limit=2e-5),
        "2030-01-06T12:00:00+00:00",
        "--json",
        code=3,
    )
    (found,) = json.loads(out)["checks"]
    assert found["snapshot"]["snapshot_id"] == ids["set_b"]
    assert found["outcome"] == "met"


# The minimum age of set b at as-of is (as-of - 2030-01-06T08:00:02Z).
FINALIZED_B = datetime(2030, 1, 6, 8, 0, 2, tzinfo=UTC)


@pytest.mark.parametrize(
    ("offset", "outcome", "code"),
    [
        (timedelta(hours=24, seconds=-1), "not_evaluated", 4),
        (timedelta(hours=24), "not_evaluated", 4),
        (timedelta(hours=24, seconds=1), "met", 3),
    ],
)
def test_an_age_check_is_met_only_above_the_limit(
    home: Path, offset: timedelta, outcome: str, code: int
) -> None:
    q.standard_store(home)
    as_of = (FINALIZED_B + offset).isoformat()
    report = json.loads(run_check(home, _check_file(older_than=24), as_of, "--json", code=code))
    (found,) = report["checks"]
    assert found["outcome"] == outcome
    assert found["outcome"] != "not_met"
    readings = found["readings"]
    assert {r["minimum_age_at_as_of"]["value"] for r in readings} == {offset.total_seconds()}
    text = run_check(home, _check_file(older_than=24), as_of, "--verbose", code=code)
    assert "this is a lower bound: each value's own age is unknown and can be larger" in text
    assert "Note: The minimum age assumes that a value is measured before it is saved" in text
    assert "dated" not in text
    assert found["condition"].startswith(
        "any qubit t1_time of the footprint more than 24 h old, by the set's finalized time;"
    )
    if outcome == "met":
        assert "more than 24 h old, by the set's finalized time: 2" in text
    else:
        assert "more than 24 h old, by the set's finalized time: 0" in text
        assert "no usable age: the minimum age is not over the limit" in text


def test_an_age_check_without_a_minimum_age_could_not_be_evaluated(home: Path) -> None:
    doc = q.document("set_not_finalized.short.json")
    q.save_runs(
        home, __import__("qivot.domain.run", fromlist=["Run"]).Run.model_validate(q.run_data())
    )
    q.save_set(home, doc, CAPTURED + timedelta(days=3))
    report = json.loads(
        run_check(home, _check_file(older_than=1), "2030-02-01T00:00:00+00:00", "--json", code=4)
    )
    (found,) = report["checks"]
    assert found["outcome"] == "not_evaluated"
    assert all("set not finalized" in r["unusable_reason"] for r in found["readings"])


def test_a_value_check_never_reads_an_unusable_value(home: Path) -> None:
    q.standard_store(home)
    report = json.loads(
        run_check(
            home,
            _check_file(
                operation="r",
                parameter="rb.drag_crf.fidelity:par=d2",
                unit="",
                when="any_above",
                limit=0.0,
            ),
            "2030-01-06T12:00:00+00:00",
            "--json",
            code=3,
        )
    )
    (found,) = report["checks"]
    invalid = [r for r in found["readings"] if r["qubits"] == [3]]
    assert invalid[0]["beyond_limit"] is None
    assert invalid[0]["unusable_reason"] == INVALID_REASON


def test_a_value_check_in_another_unit_is_never_converted(home: Path) -> None:
    q.standard_store(home)
    report = json.loads(
        run_check(
            home,
            _check_file(parameter="t2_time", unit="s", when="any_above", limit=1.0),
            "2030-01-06T12:00:00+00:00",
            "--json",
            code=4,
        )
    )
    (found,) = report["checks"]
    qb5 = next(r for r in found["readings"] if r["qubits"] == [4])
    assert qb5["beyond_limit"] is None and "units are never converted" in qb5["unusable_reason"]


def test_a_value_check_on_an_invalid_set_could_not_be_evaluated(home: Path) -> None:
    q.standard_store(home)
    doc = q.document("set_invalid.short.json")
    q.save_set(home, doc, q.finalized(doc) + timedelta(hours=1))
    report = json.loads(
        run_check(
            home,
            _check_file(parameter="t1_time", unit="s", when="any_above", limit=0.0),
            "2030-01-07T12:00:00+00:00",
            "--json",
            code=4,
        )
    )
    (found,) = report["checks"]
    assert {r["unusable_reason"] for r in found["readings"]} == {SET_INVALID_REASON}


# --- no measurement time, no token -----------------------------------------------------------

MEASUREMENT_WORDS = re.compile(r"measurement (time|age|date)|measured at|exact age", re.I)


def _outputs(home: Path, ids: dict[str, str]) -> list[str]:
    compare = ["snapshot", "compare", ids["set_a"], ids["set_b"], "--footprint-run", ids["run"]]
    ages = ["snapshot", "ages", ids["set_b"], "--footprint-run", ids["run"]]
    as_of = ["--as-of", "2030-01-08T08:00:02+00:00"]
    found = [
        cli("snapshots"),
        cli("snapshot", "show", ids["set_b"]),
        cli("snapshot", "show", ids["set_b"], "--json"),
    ]
    for extra in ([], ["--json"], ["--verbose"]):
        found.append(cli(*compare, "--allow-footprint-backend-mismatch", *extra))
        found.append(cli(*ages, *as_of, *extra))
        found.append(run_check(home, _check_file(older_than=24), as_of[1], *extra, code=3))
    return found


def test_no_output_calls_a_minimum_age_a_measurement_time(home: Path) -> None:
    ids = q.standard_store(home)
    for output in _outputs(home, ids):
        for line in output.splitlines():
            if re.search(r"at least [^;]* old|minimum.age", line, re.I):
                assert not MEASUREMENT_WORDS.search(line), line


TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJtYWRlLXVwIn0.c2lnbmF0dXJlLW1hZGUtdXA"
"""A made-up JWT-shaped token."""


KEPT = frozenset(
    {
        "observation_set_id", "describes_id", "observation_set_type", "created_timestamp",
        "end_timestamp", "dut_field", "unit", "invalid", "qubits", "computational_resonators",
    }
)  # fmt: skip
"""Fields whose meaning the projection checks; a token in each of them is tested apart."""


def _plant(value: Any) -> Any:
    """Every other string becomes the token; every mapping gains a token-named key and a
    ``token`` key."""
    if isinstance(value, dict):
        out = {k: v if k in KEPT else _plant(v) for k, v in value.items()}
        out[TOKEN] = "made up"
        out["token"] = "made-up-secret-value"
        return out
    if isinstance(value, list):
        return [_plant(v) for v in value]
    if isinstance(value, str):
        return f"Bearer {TOKEN}"
    return value


def test_a_token_anywhere_in_the_input_never_reaches_the_store_output_or_errors(
    home: Path,
) -> None:
    q.save_runs(
        home, __import__("qivot.domain.run", fromlist=["Run"]).Run.model_validate(q.run_data())
    )
    doc = q.document("set_a.short.json")
    planted = _plant(doc)
    planted["observations"][-1]["dut_field"] = TOKEN
    planted["observations"][-2]["unit"] = TOKEN
    arch = _plant(q.architecture())
    snapshot = q.save_set(home, planted, CAPTURED, arch=arch)
    assert TOKEN.encode() not in (home / "qci.db").read_bytes()
    assert b"made-up-secret-value" not in (home / "qci.db").read_bytes()
    outputs = [
        cli("snapshot", "show", snapshot),
        cli("snapshot", "show", snapshot, "--json"),
        cli(
            "snapshot", "ages", snapshot, "--footprint-run", q.FOOTPRINT_RUN, "--as-of",
            "2030-01-08T08:00:02+00:00", "--verbose",
        ),
        cli(
            "snapshot", "compare", snapshot, snapshot, "--footprint-run", q.FOOTPRINT_RUN,
            "--allow-footprint-backend-mismatch", "--verbose",
        ),
    ]  # fmt: skip
    for output in outputs:
        assert TOKEN not in output and "made-up-secret-value" not in output
    assert "a name Qivot redacted" in outputs[0]
    for key in KEPT - {"dut_field", "unit", "qubits", "computational_resonators"}:
        bad = q.document("set_a.short.json")
        bad[key] = TOKEN
        bad["calibration_set"][key] = TOKEN
        try:
            project_quality_metrics(bad, q.architecture())
        except QualityMetricsError as error:
            assert TOKEN not in str(error)
        else:
            assert TOKEN not in json.dumps(capture(bad).provider_raw)


# --- environments ----------------------------------------------------------------------------

SDKS = ("qiskit", "qiskit_ibm_runtime", "qiskit_aer", "iqm")
CORE_ONLY = (
    "import sys\n"
    f"for name in {SDKS!r}:\n"
    "    sys.modules[name] = None\n"
    "from qivot.cli.app import app\n"
    "app(prog_name='qivot')\n"
)


def test_every_command_reads_the_same_without_any_provider_sdk(home: Path) -> None:
    """The core-only environment: every provider SDK is blocked before ``qivot`` loads."""
    ids = q.standard_store(home)
    reads: list[list[str]] = [["snapshots"]]
    for snapshot in (ids["set_a"], ids["set_b"]):
        reads += [["snapshot", "show", snapshot], ["snapshot", "show", snapshot, "--json"]]
    for extra in ([], ["--json"], ["--verbose"]):
        reads.append(
            [
                "snapshot", "compare", ids["set_a"], ids["set_b"], "--footprint-run",
                ids["renumbered"], "--allow-footprint-backend-mismatch", *extra,
            ]
        )  # fmt: skip
        reads.append(
            [
                "snapshot", "ages", ids["set_b"], "--footprint-run", ids["run"], "--as-of",
                "2030-01-08T08:00:02+00:00", *extra,
            ]
        )  # fmt: skip
    env = {k: v for k, v in os.environ.items() if k not in ("IQM_TOKEN", "IQM_TOKENS_FILE")}
    env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent / "src")
    for read in reads:
        here = cli(*read)
        core = subprocess.run(
            [sys.executable, "-c", CORE_ONLY, *read],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert core.returncode == 0, core.stderr
        assert core.stdout == here, read


def test_an_iqm_summary_counts_unavailable_parameters_apart_from_compared_ones(
    home: Path,
) -> None:
    """IQM-3, rule 12: "compared" counts only parameters that were compared."""
    ids = q.standard_store(home)
    text = cli(
        "snapshot",
        "compare",
        ids["set_a"],
        ids["set_b"],
        "--footprint-run",
        ids["run"],
        "--allow-footprint-backend-mismatch",
    )
    assert "  qubit t2_echo_time [s]: 1 compared, 0 changed, 1 unavailable;" in text
    assert "  r rb.drag_crf.fidelity:par=d2 [no unit]: 1 compared, 0 changed, 1 unavailable;" in (
        text
    )
    assert (
        "  qubit t2_time units differ: 0 compared, 0 changed, 0 unavailable, 1 not compared "
        "(units differ)" in text
    )
    assert "  qubit t1_time [s]: 2 compared, 1 changed, 0 unavailable;" in text


# --- plain and heralded versions of a metric (IQM-3 addition) ------------------------------------

PLAIN = "ssro.constant.assignment_error"
HERALDED = "ssro.constant.assignment_error:herald=measure_fidelity.constant"


def _with_plain_assignment_error(home: Path) -> None:
    """Set b with a plain assignment error beside the heralded one for QB4 and QB5."""
    q.save_runs(
        home, __import__("qivot.domain.run", fromlist=["Run"]).Run.model_validate(q.run_data())
    )
    doc = q.document("set_b.short.json")
    last = max(o["observation_id"] for o in doc["observations"])
    for n, component in enumerate(("QB4", "QB5"), start=1):
        doc["observations"].append(
            {
                "dut_field": f"metrics.ssro.measure.constant.{component}.assignment_error",
                "value": 0.01 * n,
                "unit": "",
                "uncertainty": None,
                "invalid": False,
                "observation_id": last + n,
                "created_timestamp": doc["created_timestamp"],
                "modified_timestamp": doc["created_timestamp"],
            }
        )
    q.save_set(home, doc, CAPTURED)


def _assignment_check(parameter: str) -> str:
    return _check_file(
        operation="measure", parameter=parameter, unit="", when="any_above", limit=1.0
    )


@pytest.mark.parametrize(("named", "other"), [(PLAIN, HERALDED), (HERALDED, PLAIN)])
def test_a_check_naming_one_version_notes_the_other(home: Path, named: str, other: str) -> None:
    _with_plain_assignment_error(home)
    check = _assignment_check(named)
    report = json.loads(run_check(home, check, "2030-01-06T12:00:00+00:00", "--json", code=0))
    (found,) = report["checks"]
    (note,) = [n for n in found["notes"] if "another version" in n]
    assert note == (
        f"The snapshot also reports {other} for the footprint's operation measure: another "
        f"version of {named}, which this check names. They are separate parameters and can "
        "differ; this check reads only the one it names, and Qivot never combines them or "
        "chooses one."
    )
    assert found["parameter"] == named
    text = run_check(home, check, "2030-01-06T12:00:00+00:00", code=0)
    assert f"  Note: The snapshot also reports {other}" in text


def test_no_note_when_only_one_version_exists(home: Path) -> None:
    q.standard_store(home)
    report = json.loads(
        run_check(home, _assignment_check(HERALDED), "2030-01-06T12:00:00+00:00", "--json", code=0)
    )
    (found,) = report["checks"]
    assert not any("another version" in n for n in found["notes"])


def test_the_family_drops_only_the_herald_suffix() -> None:
    from qivot.adapters.qiskit_iqm.quality_metrics import metric_family

    assert metric_family(HERALDED) == PLAIN
    assert metric_family(
        "init_error:herald=measure_fidelity.constant:measure=measure.constant"
    ) == ("init_error:measure=measure.constant")
    assert metric_family("rb.drag_crf.fidelity:par=d2") == "rb.drag_crf.fidelity:par=d2"
