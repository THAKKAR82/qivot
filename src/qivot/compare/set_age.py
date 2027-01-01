"""The minimum age of values that have no date of their own (IQM-2; ADR 0014, section e).

IQM dates no value. A value is saved in its quality-metric set before the set is finalized
(iqm-client: observations can be added to a set until it is finalized, and a finalized set
accepts none), so, assuming a value is measured before it is saved, every value is at least
as old as the time since the set was finalized. That lower bound is the only age given: it is
never a measurement age or an exact age, and nothing is calculated from the created time.

Provider-neutral: the adapter reads the times and states the basis and the assumption.
"""

from datetime import datetime

from qivot.core.ports import SetTimes
from qivot.domain.ages import SetAge
from qivot.domain.metric import EvidenceKind, Metric

MINIMUM_AGE_AT_CAPTURE_METHOD = "first live captured_at minus the set's finalized time"
MINIMUM_AGE_AT_AS_OF_METHOD = "as_of minus the set's finalized time"
NOT_FINALIZED = "set not finalized"


def _metric(name: str, method: str, later: datetime, earlier: datetime) -> Metric:
    return Metric(
        name=name,
        value=(later - earlier).total_seconds(),
        unit="s",
        kind=EvidenceKind.CALCULATED,
        method=method,
        method_version="1",
    )


def minimum_age_reason(times: SetTimes, first_live: datetime | None, as_of: datetime) -> str | None:
    """Why there is no minimum age, or None when there is one at capture and at ``as_of``."""
    finalized = times.finalized_at
    if finalized is None:
        if times.finalized_problem in (None, "is missing"):
            return NOT_FINALIZED
        return f"the set's finalized time {times.finalized_problem}"
    if times.created_at is None:
        return (
            f"the set's created time {times.created_problem or 'is missing'}, so the order of "
            "the set's times cannot be checked"
        )
    if finalized < times.created_at:
        return "the set's finalized time is earlier than its created time"
    if first_live is None:
        return "Qivot has no live capture of this snapshot"
    if finalized > first_live:
        return "the set's finalized time is later than the time Qivot captured it"
    if finalized > as_of:
        return "the set's finalized time is later than the as-of time"
    return None


def set_age(times: SetTimes, first_live: datetime | None, as_of: datetime) -> SetAge:
    reason = minimum_age_reason(times, first_live, as_of)
    finalized = times.finalized_at
    at_capture = at_as_of = None
    if reason is None:
        assert finalized is not None and first_live is not None  # no reason: both times known
        at_capture = _metric(
            "minimum_age_at_capture", MINIMUM_AGE_AT_CAPTURE_METHOD, first_live, finalized
        )
        at_as_of = _metric("minimum_age_at_as_of", MINIMUM_AGE_AT_AS_OF_METHOD, as_of, finalized)
    return SetAge(
        created_at=times.created_at,
        finalized_at=finalized,
        minimum_age_at_capture=at_capture,
        minimum_age_at_as_of=at_as_of,
        minimum_age_unavailable_reason=reason,
        basis=times.basis,
        no_value_dates=times.no_value_dates,
        assumption=times.assumption,
    )
