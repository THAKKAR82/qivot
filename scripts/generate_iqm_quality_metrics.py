"""Write made-up IQM quality-metric sets for Qivot's tests (IQM-2; ADR 0014, build plan step 3).

MADE-UP DATA. Nothing written here comes from IQM, an IQM device, an IQM account or an IQM
service. Every value, time, ID and label is invented. The component names and couplings are
those of iqm-client 37.1.1's fake Garnet (`iqm/qiskit_iqm/fake_backends/fake_garnet.py`,
public package data, Apache-2.0), so a run on `iqm_fake_garnet` can select components of
these sets; they are not a list received from a device.

Each set is written in two forms:

- ``<name>.short.json``: the short form IQM's server sends for a calibration set's quality
  metrics (iqm-client's ``QualityMetrics``: observations without ``source``, ``tags`` or
  ``dut_label``, and the calibration set's metadata);
- ``<name>.converted.json``: what iqm-client 37.1.1 turns it into (``QualityMetricSet``):
  each observation gets the placeholder ``source`` and ``tags`` and the set's ``dut_label``
  from ``ObservationData.from_observation_lite``, and the calibration set's metadata is
  dropped.

Run from the repository root; the output is deterministic::

    .venv/bin/python scripts/generate_iqm_quality_metrics.py
"""

import json
import random
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

OUT = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "iqm_quality_metrics"

MADE_UP = (
    "MADE-UP DATA for Qivot's tests. Not from IQM, any IQM device, account or service: every "
    "value, time, ID and label is invented. Component names are those of iqm-client's fake "
    "Garnet (public package data)."
)
MARKER_KEY = "qivot_made_up"

QUBITS = [f"QB{n}" for n in range(1, 21)]
"""The qubit names of iqm-client 37.1.1's fake Garnet."""
COUPLINGS = [
    ("QB1", "QB2"), ("QB1", "QB4"), ("QB2", "QB5"), ("QB3", "QB4"), ("QB3", "QB8"),
    ("QB4", "QB5"), ("QB4", "QB9"), ("QB5", "QB6"), ("QB5", "QB10"), ("QB6", "QB7"),
    ("QB6", "QB11"), ("QB7", "QB12"), ("QB8", "QB9"), ("QB8", "QB13"), ("QB9", "QB10"),
    ("QB9", "QB14"), ("QB10", "QB11"), ("QB10", "QB15"), ("QB11", "QB12"), ("QB11", "QB16"),
    ("QB12", "QB17"), ("QB13", "QB14"), ("QB14", "QB15"), ("QB14", "QB18"), ("QB15", "QB16"),
    ("QB15", "QB19"), ("QB16", "QB17"), ("QB16", "QB20"), ("QB18", "QB19"), ("QB19", "QB20"),
]  # fmt: skip
"""The couplings of iqm-client 37.1.1's fake Garnet, as its static architecture lists them."""

DUT_LABEL = "MADE-UP-CHIP-0"
INIT_SUFFIX = ":herald=measure_fidelity.constant:measure=measure.constant"
HERALD_SUFFIX = ":herald=measure_fidelity.constant"

Observation = dict[str, Any]


def made_up_uuid(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"qivot-made-up/{name}"))


def _round(value: float) -> float:
    return float(f"{value:.6g}")


def listed_observations(rng: random.Random) -> list[tuple[str, float, str, float | None]]:
    """(name, value, unit, uncertainty) of every listed metric, for every component."""
    found: list[tuple[str, float, str, float | None]] = []
    for q in QUBITS:
        found += [
            (f"characterization.model.{q}.t1_time", _round(rng.uniform(2e-5, 6e-5)), "s", None),
            (f"characterization.model.{q}.t2_time", _round(rng.uniform(1e-5, 4e-5)), "s", None),
            (
                f"characterization.model.{q}.t2_echo_time",
                _round(rng.uniform(2e-5, 5e-5)),
                "s",
                None,
            ),
            (
                f"characterization.model.{q}.init_error{INIT_SUFFIX}",
                _round(rng.uniform(0.001, 0.02)),
                "",
                None,
            ),
            (
                f"metrics.ssro.measure.constant.{q}.fidelity",
                _round(rng.uniform(0.9, 0.99)),
                "",
                None,
            ),
            (
                f"metrics.ssro.measure.constant.{q}.assignment_error{HERALD_SUFFIX}",
                _round(rng.uniform(0.01, 0.08)),
                "",
                None,
            ),
            (
                f"metrics.ssro.measure.constant.{q}.error_0_to_1",
                _round(rng.uniform(0.005, 0.05)),
                "",
                None,
            ),
            (
                f"metrics.ssro.measure.constant.{q}.error_1_to_0",
                _round(rng.uniform(0.01, 0.09)),
                "",
                None,
            ),
            (
                f"metrics.qndness.measure.constant.{q}.repeatability",
                _round(rng.uniform(0.9, 0.99)),
                "",
                None,
            ),
            (
                f"metrics.rb.prx.drag_crf.{q}.fidelity:par=d2",
                _round(rng.uniform(0.99, 0.9995)),
                "",
                _round(rng.uniform(1e-4, 9e-4)),
            ),
        ]
    for a, b in COUPLINGS:
        found.append(
            (
                f"metrics.irb.cz.crf.{a}__{b}.fidelity:par=d2",
                _round(rng.uniform(0.95, 0.995)),
                "",
                _round(rng.uniform(1e-3, 9e-3)),
            )
        )
    return found


UNLISTED: list[tuple[str, float, str]] = [
    ("characterization.model.QB4.frequency", 4.5e9, "Hz"),
    ("metrics.rrc.measure.constant.QB5.made_up_quantity", 0.5, ""),
    ("metrics.ghz_state.QB4__QB5__QB9.fidelity", 0.7, ""),
    ("controllers.QB4.drive.frequency", 4.5e9, "Hz"),
    ("made_up.name.that_no_parser_reads", 1.0, ""),
]
"""Names that are not on Qivot's list: an unlisted quantity and an unlisted method on
footprint components, a system metric, a controller setting and an unparseable name."""


Edit = Callable[[list[Observation]], None]


def set_value(name: str, value: float) -> Edit:
    def edit(observations: list[Observation]) -> None:
        next(o for o in observations if o["dut_field"] == name)["value"] = value

    return edit


def set_field(name: str, field: str, value: Any) -> Edit:
    def edit(observations: list[Observation]) -> None:
        next(o for o in observations if o["dut_field"] == name)[field] = value

    return edit


def drop(name: str) -> Edit:
    def edit(observations: list[Observation]) -> None:
        observations[:] = [o for o in observations if o["dut_field"] != name]

    return edit


def observations(created: str, first_id: int, *edits: Edit) -> list[Observation]:
    rng = random.Random(20300105)  # the same values in every set, before its edits
    found: list[Observation] = []
    rows = [(n, v, u, unc) for n, v, u, unc in listed_observations(rng)]
    rows += [(n, v, u, None) for n, v, u in UNLISTED]
    for offset, (name, value, unit, uncertainty) in enumerate(rows):
        found.append(
            {
                "dut_field": name,
                "value": value,
                "unit": unit,
                "uncertainty": uncertainty,
                "invalid": False,
                "observation_id": first_id + offset,
                "created_timestamp": created,
                "modified_timestamp": created,
            }
        )
    for edit in edits:
        edit(found)
    return found


def short_form(
    name: str, created: str, finalized: str | None, invalid: bool, obs: list[Observation]
) -> dict[str, Any]:
    calibration_set = made_up_uuid(f"{name}/calibration-set")
    return {
        MARKER_KEY: MADE_UP,
        "observation_set_type": "quality-metric-set",
        "describes_id": calibration_set,
        "invalid": invalid,
        "dut_label": DUT_LABEL,
        "observation_set_id": made_up_uuid(f"{name}/quality-metric-set"),
        "created_timestamp": created,
        "end_timestamp": finalized,
        "observations": obs,
        "observation_ids": [o["observation_id"] for o in obs],
        "calibration_set": {
            "observation_set_type": "calibration-set",
            "describes_id": None,
            "invalid": False,
            "dut_label": DUT_LABEL,
            "observation_set_id": calibration_set,
            "created_timestamp": created,
            "end_timestamp": created,
            "observation_ids": None,
        },
    }


def converted_form(short: dict[str, Any]) -> dict[str, Any]:
    """What iqm-client 37.1.1's ``get_calibration_set_quality_metric_set`` returns, dumped to
    JSON: ``ObservationData.from_observation_lite`` per observation, no calibration set."""
    converted_obs = [
        {
            "dut_field": o["dut_field"],
            "value": o["value"],
            "unit": o["unit"],
            "uncertainty": o["uncertainty"],
            "invalid": o["invalid"],
            "dut_label": short["dut_label"],
            "source": {"type": "source_not_loaded"},
            "tags": ["tags_not_loaded"],
            "observation_id": o["observation_id"],
            "created_timestamp": o["created_timestamp"],
            "modified_timestamp": o["modified_timestamp"],
            "observation_set_ids": [],
        }
        for o in short["observations"]
    ]
    return {
        MARKER_KEY: MADE_UP,
        "observation_set_type": short["observation_set_type"],
        "describes_id": short["describes_id"],
        "invalid": short["invalid"],
        "dut_label": short["dut_label"],
        "observation_set_id": short["observation_set_id"],
        "created_timestamp": short["created_timestamp"],
        "end_timestamp": short["end_timestamp"],
        "observations": converted_obs,
        "observation_ids": short["observation_ids"],
    }


SETS: list[tuple[str, str, str | None, bool, list[Edit]]] = [
    # The baseline: every listed metric of every component, finalized.
    ("set_a", "2030-01-05T08:00:00Z", "2030-01-05T08:00:02Z", False, []),
    # The candidate: changed, invalid and missing values, another unit, a changed uncertainty.
    (
        "set_b",
        "2030-01-06T08:00:00Z",
        "2030-01-06T08:00:02Z",
        False,
        [
            set_value("characterization.model.QB4.t1_time", 1.23456e-5),
            set_value("metrics.irb.cz.crf.QB4__QB5.fidelity:par=d2", 0.961234),
            set_field("metrics.irb.cz.crf.QB4__QB5.fidelity:par=d2", "uncertainty", 0.004321),
            set_field("metrics.rb.prx.drag_crf.QB4.fidelity:par=d2", "invalid", True),
            drop("characterization.model.QB5.t2_echo_time"),
            set_value("characterization.model.QB5.t2_time", 21.5),
            set_field("characterization.model.QB5.t2_time", "unit", "us"),
        ],
    ),
    # A set IQM marked invalid: every value is unavailable, whatever its own flag says.
    ("set_invalid", "2030-01-07T08:00:00Z", "2030-01-07T08:00:02Z", True, []),
    # A set that is not finalized: no minimum age.
    ("set_not_finalized", "2030-01-08T08:00:00Z", None, False, []),
]


def documents() -> dict[str, dict[str, Any]]:
    """File name -> document, for every file this script writes."""
    found: dict[str, dict[str, Any]] = {}
    for index, (name, created, finalized, invalid, edits) in enumerate(SETS):
        obs = observations(created, 1 + 1000 * index, *edits)
        short = short_form(name, created, finalized, invalid, obs)
        found[f"{name}.short.json"] = short
        found[f"{name}.converted.json"] = converted_form(short)
    found["garnet_architecture.json"] = {
        MARKER_KEY: MADE_UP,
        "dut_label": DUT_LABEL,
        "qubits": QUBITS,
        "computational_resonators": [],
        "connectivity": [list(pair) for pair in COUPLINGS],
    }
    return found


def text(document: dict[str, Any]) -> str:
    """JSON with one top-level key, and one observation, per line."""
    lines = []
    for key, value in document.items():
        if key == "observations":
            rows = ",\n".join(f"  {json.dumps(o, ensure_ascii=True)}" for o in value)
            lines.append(f" {json.dumps(key)}: [\n{rows}\n ]")
        else:
            lines.append(f" {json.dumps(key)}: {json.dumps(value, ensure_ascii=True)}")
    return "{\n" + ",\n".join(lines) + "\n}\n"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, document in documents().items():
        (OUT / name).write_text(text(document), encoding="utf-8")
        print(f"wrote {OUT / name}")


if __name__ == "__main__":
    main()
