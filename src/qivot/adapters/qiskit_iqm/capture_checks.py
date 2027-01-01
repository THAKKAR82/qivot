"""Checks on what one live IQM capture read, before anything is stored (IQM-3; ADR 0014,
build plan step 4). SDK-free: each check takes the JSON form of iqm-client's models (their
``model_dump(mode="json")``), so the core-only environment tests them too.

A capture reads the static architecture, then the dynamic architecture of the current default
calibration set, then the quality-metric set of the current default calibration set. Both of
the later reads ask for ``default``, so the calibration set IDs they return agree only when
the default did not change between the reads; a change is refused rather than read again.

Every message is Qivot's own and never quotes the input: a response can hold anything.
"""

from collections.abc import Mapping
from typing import Any

from qivot.core.errors import CaptureRejectedError

NOT_FINALIZED = (
    "IQM has not finalized this quality-metric set yet, so values may still be added to it; "
    "nothing was stored. Try again later."
)


def _names(architecture: Mapping[str, Any], key: str) -> set[str] | None:
    names = architecture.get(key, [])
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return None
    return set(names)


def _text(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def check_architectures(static: Mapping[str, Any], dynamic: Mapping[str, Any]) -> None:
    """The dynamic architecture names only components of the static one, and of the same
    kind. A dynamic architecture that lists fewer components is not a disagreement: a
    calibration set can leave components out."""
    for key in ("qubits", "computational_resonators"):
        static_names, dynamic_names = _names(static, key), _names(dynamic, key)
        if static_names is None or dynamic_names is None:
            raise CaptureRejectedError(
                f"IQM's architectures do not list {key.replace('_', ' ')} as names; nothing "
                "was stored"
            )
        if not dynamic_names <= static_names:
            raise CaptureRejectedError(
                "IQM's static and dynamic architectures disagree: the dynamic one names "
                f"{key.replace('_', ' ')} the static one does not have; nothing was stored"
            )


def dynamic_calibration_set_id(dynamic: Mapping[str, Any]) -> str:
    found = _text(dynamic.get("calibration_set_id"))
    if found is None:
        raise CaptureRejectedError(
            "IQM's dynamic architecture names no calibration set; nothing was stored"
        )
    return found


def check_set(quality_metric_set: Mapping[str, Any], *, calibration_set_id: str) -> None:
    """The set describes the dynamic architecture's calibration set and is finalized."""
    described = _text(quality_metric_set.get("describes_id"))
    metadata = quality_metric_set.get("calibration_set")
    named = _text(metadata.get("observation_set_id")) if isinstance(metadata, dict) else None
    ids = {i for i in (described, named) if i is not None}
    if not ids:
        raise CaptureRejectedError(
            "IQM's quality-metric set names no calibration set; nothing was stored"
        )
    if len(ids) > 1:
        raise CaptureRejectedError(
            "IQM's quality-metric set names two different calibration sets; nothing was stored"
        )
    if ids != {calibration_set_id}:
        raise CaptureRejectedError(
            "the quality-metric set is for another calibration set than the dynamic "
            "architecture: IQM's current calibration changed between the reads, or the two "
            "responses disagree. Nothing was stored; Qivot does not read again. Run the "
            "capture again later."
        )
    if quality_metric_set.get("end_timestamp") is None:
        raise CaptureRejectedError(NOT_FINALIZED)
