"""Whether a changed result is larger than sampling alone usually produces: text only.

The summary (``render_summary``) and the interactive hub (``compare_view``) print these strings,
so both say the same thing for every pair, on one provider or two. Nothing is computed here
that the comparison does not already hold: the TVD, the sampling floor's p95 (M1.1) and the
Newcombe 95% interval of each observable (M1.2). No threshold is added. The text is shown
only for a ``changed`` status; ``unchanged``, ``not_comparable`` and ``unavailable`` read as
before, and statuses, JSON, comparison IDs and policies are untouched.

- Above the floor means ``tvd - p95 > P_VALUE_TOLERANCE``: the tie tolerance the Monte Carlo
  p-value already uses. A TVD equal to p95 is within the floor, since at least 5% of the
  resampled TVDs are that large.
- A 95% interval with an endpoint at exactly 0 includes 0.
"""

from dataclasses import dataclass
from enum import StrEnum

from qivot.compare.sampling import P_VALUE_TOLERANCE
from qivot.domain.comparison import (
    Comparison,
    ComparisonStatus,
    DistributionComparison,
    ObservableComparison,
)


class Side(StrEnum):
    """Where a changed result lies relative to what sampling alone usually produces."""

    SAMPLING = "sampling"
    """Within the sampling floor, or a 95% interval that includes 0."""
    BEYOND = "beyond"
    """Above the sampling floor, or a 95% interval that excludes 0."""
    UNKNOWN = "unknown"
    """The floor or the interval was not computed."""


@dataclass(frozen=True)
class Reading:
    headline: str
    """Appended to the status: ``changed, <headline>`` or ``...; <headline>``."""
    sentence: str
    """One plain sentence printed below the status line."""
    side: Side


WITHIN_SENTENCE = (
    "sampling alone often gives a difference this large; this does not show the runs are the same"
)
ABOVE_SENTENCE = (
    "sampling alone rarely gives a difference this large; this does not say why the results differ"
)
INCLUDES_ZERO_SENTENCE = (
    "sampling alone often gives a difference this large; this does not show the two "
    "probabilities are the same"
)
EXCLUDES_ZERO_SENTENCE = (
    "sampling alone rarely gives a difference this large; this does not say why the "
    "probabilities differ"
)
NEITHER = (
    "this output does not say whether sampling alone often or rarely gives a difference this large"
)
MAX_DECIMALS = 12


def _shown(value: float, decimals: int) -> str:
    return f"{value:.{decimals}f}"


def number_pair(a: float, b: float) -> tuple[str, str]:
    """Both values to 3 decimals, or more when two different values would print alike or a
    nonzero value would print as 0."""
    for decimals in range(3, MAX_DECIMALS + 1):
        x, y = _shown(a, decimals), _shown(b, decimals)
        hidden = any(v != 0 and float(s) == 0 for v, s in ((a, x), (b, y)))
        alike = x == y and abs(a - b) > P_VALUE_TOLERANCE
        if not hidden and not alike:
            return x, y
    return repr(a), repr(b)


def distribution_reading(d: DistributionComparison) -> Reading | None:
    """``None`` unless the result distribution is ``changed``."""
    if d.status is not ComparisonStatus.CHANGED or d.tvd is None:
        return None
    if d.sampling_floor is None:
        reason = d.sampling_floor_unavailable_reason or "no reason was recorded"
        return Reading(
            "sampling floor not computed",
            f"the sampling floor is not computed ({reason}); {NEITHER}",
            Side.UNKNOWN,
        )
    tvd, p95 = float(d.tvd.value), float(d.sampling_floor.null_p95.value)
    above = tvd - p95 > P_VALUE_TOLERANCE
    shown_tvd, shown_p95 = number_pair(tvd, p95)
    where = "above" if above else "within"
    return Reading(
        f"{where} the sampling floor (tvd {shown_tvd}, p95 {shown_p95})",
        ABOVE_SENTENCE if above else WITHIN_SENTENCE,
        Side.BEYOND if above else Side.SAMPLING,
    )


def observable_reading(o: ObservableComparison) -> Reading | None:
    """``None`` unless the observable is ``changed`` with a computed difference."""
    if o.status is not ComparisonStatus.CHANGED or o.difference is None:
        return None
    lower, upper = o.difference.newcombe_lower, o.difference.newcombe_upper
    if lower is None or upper is None:
        reason = o.difference_unavailable_reason or "no reason was recorded"
        return Reading(
            "95% interval not computed",
            f"the 95% interval is not computed ({reason}); {NEITHER}",
            Side.UNKNOWN,
        )
    includes = lower.value <= 0 <= upper.value
    return Reading(
        f"the 95% interval {'includes' if includes else 'excludes'} 0",
        INCLUDES_ZERO_SENTENCE if includes else EXCLUDES_ZERO_SENTENCE,
        Side.SAMPLING if includes else Side.BEYOND,
    )


def disagreement_notes(c: Comparison) -> list[str]:
    """One note per observable whose interval points the other way from the floor."""
    floor = distribution_reading(c.distribution)
    if floor is None or floor.side is Side.UNKNOWN:
        return []
    notes = []
    for o in c.observables:
        interval = observable_reading(o)
        if interval is None or interval.side in (Side.UNKNOWN, floor.side):
            continue
        where = "within" if floor.side is Side.SAMPLING else "above"
        notes.append(
            f"the result distribution is {where} the sampling floor and the 95% interval of "
            f"{o.spec.name} {'includes' if interval.side is Side.SAMPLING else 'excludes'} 0; "
            "the floor concerns the whole distribution and the interval one probability, and "
            "this output does not choose between them"
        )
    return notes
