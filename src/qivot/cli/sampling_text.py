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
- The result distribution's sentence gives the Monte Carlo p-value as a percentage
  (``sampling_percent``). It assumes both runs sampled one shared distribution; it is not the
  probability that the runs are the same. An observable has no p-value, so its sentence gives
  none.
"""

import math
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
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


SAME_RUNS = "this does not show the runs are the same"
WHY_RESULTS = "this does not say why the results differ"
INCLUDES_ZERO_SENTENCE = (
    "sampling alone can give a difference this large; this does not show the two "
    "probabilities are the same"
)
EXCLUDES_ZERO_SENTENCE = (
    "sampling alone rarely gives a difference this large; this does not say why the "
    "probabilities differ"
)
HOW_OFTEN = (
    "this output does not say how often sampling alone gives a difference at least this large"
)
WHETHER_CAN = "this output does not say whether sampling alone can give a difference this large"
NO_P_VALUE = f"the Monte Carlo p-value is not available, so {HOW_OFTEN}"
_TENTH = Decimal("0.1")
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


def _tenths(value: Decimal, rounding: str) -> Decimal:
    return value.quantize(_TENTH, rounding)


def side_bounds(resamples: int) -> tuple[Decimal, Decimal]:
    """In percent: the largest p-value an above result can have, and the smallest a within
    result can have, at this many resamples.

    With ``numpy.quantile(method="linear")`` p95 lies between the sorted null values at
    ``floor(h)`` and ``ceil(h)``, ``h = 0.95 * (resamples - 1)``. An above TVD exceeds p95, so
    at most ``resamples - 1 - floor(h)`` resampled TVDs reach it; a within TVD is reached by
    at least ``resamples - ceil(h)``. The two bounds are equal unless ``h`` is a whole number.
    """
    h = (resamples - 1) * 0.95
    above_max = Decimal(resamples - math.floor(h)) / Decimal(resamples + 1) * 100
    within_min = Decimal(resamples - math.ceil(h) + 1) / Decimal(resamples + 1) * 100
    return above_max, within_min


def sampling_percent(p_value: float, *, above: bool, resamples: int) -> str:
    """The Monte Carlo p-value as "about X%" or "less than 0.1%" (without "of the time").

    Whole percents at 0.10 or more, one decimal below, and "less than 0.1%" below 0.001;
    rounded half up from the stored binary value. Near the p-value where within and above
    meet (``side_bounds``, about 5%), rounding never lets the two sides print alike: a within
    value that would print no higher than the highest above value is rounded up, and an above
    value that would print no lower than the lowest within value is rounded down.
    """
    if p_value < 0.001:
        return "less than 0.1%"
    exact = Decimal(p_value) * 100
    if p_value >= 0.10:
        return f"about {exact.quantize(Decimal(1), ROUND_HALF_UP)}%"
    above_max, within_min = side_bounds(resamples)
    highest_above = _tenths(above_max, ROUND_FLOOR)
    lowest_within = _tenths(within_min, ROUND_CEILING)
    shown = _tenths(exact, ROUND_HALF_UP)
    if not above and shown <= highest_above:
        shown = _tenths(exact, ROUND_CEILING)
    elif above and shown >= lowest_within:
        shown = _tenths(exact, ROUND_FLOOR)
        if shown >= lowest_within:  # both bounds fall on a printed value
            shown -= _TENTH
    return f"about {shown}%"


def distribution_sentence(p_value: float | None, *, above: bool, resamples: int) -> str:
    tail = WHY_RESULTS if above else SAME_RUNS
    if p_value is None or not math.isfinite(p_value):
        return f"{NO_P_VALUE}; {tail}"
    percent = sampling_percent(p_value, above=above, resamples=resamples)
    return f"sampling alone gives a difference at least this large {percent} of the time; {tail}"


def distribution_reading(d: DistributionComparison) -> Reading | None:
    """``None`` unless the result distribution is ``changed``."""
    if d.status is not ComparisonStatus.CHANGED or d.tvd is None:
        return None
    if d.sampling_floor is None:
        reason = d.sampling_floor_unavailable_reason or "no reason was recorded"
        return Reading(
            "sampling floor not computed",
            f"the sampling floor is not computed ({reason}); {HOW_OFTEN}",
            Side.UNKNOWN,
        )
    tvd, p95 = float(d.tvd.value), float(d.sampling_floor.null_p95.value)
    above = tvd - p95 > P_VALUE_TOLERANCE
    shown_tvd, shown_p95 = number_pair(tvd, p95)
    where = "above" if above else "within"
    p_metric = getattr(d.sampling_floor, "p_value", None)
    p_value = None if p_metric is None else float(p_metric.value)
    return Reading(
        f"{where} the sampling floor (tvd {shown_tvd}, p95 {shown_p95})",
        distribution_sentence(p_value, above=above, resamples=d.sampling_floor.resamples),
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
            f"the 95% interval is not computed ({reason}); {WHETHER_CAN}",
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
