"""The summary says whether a changed result is larger than sampling alone usually produces.

Text only (clear-result-summary step, PLAN.md): the wording comes from
``qivot.cli.sampling_text`` and appears in the summary and the hub, for one provider or two.
"""

import math
import re
from pathlib import Path

import numpy as np
import pytest

from conftest import physical_bell_qasm, physical_run
from qivot.cli.compare_view import comparison_rows
from qivot.cli.render_summary import render_comparison_summary
from qivot.cli.sampling_text import (
    EXCLUDES_ZERO_SENTENCE,
    INCLUDES_ZERO_SENTENCE,
    Side,
    disagreement_notes,
    distribution_reading,
    number_pair,
    observable_reading,
    sampling_percent,
    side_bounds,
)
from qivot.compare.sampling import P_VALUE_TOLERANCE
from qivot.domain.comparison import (
    Comparison,
    ComparisonStatus,
    DistributionComparison,
    ObservableComparison,
    ObservableDifference,
    ObservableSide,
    ObservableSpec,
    SamplingFloor,
)
from qivot.domain.metric import EvidenceKind, Metric
from qivot.services.compare_service import CompareService
from qivot.storage.sqlite import SqliteRunRepository
from test_cross_provider import BELL_IQM, IBM, IQM
from test_cross_provider import compare as compare_across
from test_cross_provider import run as provider_run

README = Path(__file__).resolve().parents[1] / "README.md"
FORBIDDEN = re.compile(
    r"\bpass|fail|better|worse|significan|regress|improv|degrad|verdict|caus", re.IGNORECASE
)
WITHIN_DEFAULT_P, ABOVE_DEFAULT_P = 0.276, 0.012
WITHIN_SENTENCE = (
    "sampling alone gives a difference at least this large about 28% of the time; this does "
    "not show the runs are the same"
)
ABOVE_SENTENCE = (
    "sampling alone gives a difference at least this large about 1.2% of the time; this does "
    "not say why the results differ"
)
SMALLEST_ABOVE = (
    "sampling alone gives a difference at least this large less than 0.1% of the time; this "
    "does not say why the results differ"
)
SHARED_SEED_REASON = (
    "both samples were drawn with the same simulator seed (7), so they are not independent; "
    "the sampling floor assumes independent samples"
)


def metric(name: str, value: float, kind: EvidenceKind = EvidenceKind.STATISTICAL) -> Metric:
    return Metric(name=name, value=value, kind=kind, method="test", method_version="1")


def floor(p95: float, p_value: float) -> SamplingFloor:
    return SamplingFloor(
        method="test",
        method_version="1",
        rng="test",
        seed=0,
        resamples=2000,
        null_p50=metric("tvd_null_p50", p95 / 2),
        null_p95=metric("tvd_null_p95", p95),
        null_p99=metric("tvd_null_p99", p95 * 1.5),
        p_value=metric("tvd_monte_carlo_p_value", p_value),
        caveats=[],
    )


def distribution(
    tvd: float,
    p95: float | None,
    *,
    p: float | None = None,
    reason: str | None = None,
    status: ComparisonStatus = ComparisonStatus.CHANGED,
) -> DistributionComparison:
    return DistributionComparison(
        status=status,
        classical_register="c",
        baseline_shots=1000,
        candidate_shots=1000,
        tvd=metric("tvd", tvd, EvidenceKind.CALCULATED),
        hellinger_distance=metric("hellinger_distance", tvd, EvidenceKind.CALCULATED),
        sampling_floor=None
        if p95 is None
        else floor(
            p95, p if p is not None else WITHIN_DEFAULT_P if tvd <= p95 else ABOVE_DEFAULT_P
        ),
        sampling_floor_unavailable_reason=reason,
    )


def side(k: int) -> ObservableSide:
    return ObservableSide(
        k=k,
        n=1000,
        estimate=metric("estimate", k / 1000, EvidenceKind.CALCULATED),
        wilson_lower=metric("wilson_lower", k / 1000 - 0.01),
        wilson_upper=metric("wilson_upper", k / 1000 + 0.01),
    )


def observable(
    interval: tuple[float, float] | None,
    *,
    reason: str | None = None,
    status: ComparisonStatus = ComparisonStatus.CHANGED,
    name: str = "bell",
) -> ObservableComparison:
    lower, upper = (None, None) if interval is None else interval
    return ObservableComparison(
        spec=ObservableSpec(name=name, bitstrings=["00", "11"]),
        status=status,
        classical_register="c",
        baseline=side(950),
        candidate=side(960),
        difference=ObservableDifference(
            delta=metric("delta", 0.01, EvidenceKind.CALCULATED),
            newcombe_lower=None if lower is None else metric("newcombe_lower", lower),
            newcombe_upper=None if upper is None else metric("newcombe_upper", upper),
        ),
        difference_unavailable_reason=reason,
    )


@pytest.fixture
def base(repo: SqliteRunRepository) -> Comparison:
    """A same-provider comparison whose distribution and observables each test replaces."""
    repo.save(physical_run("BASE", qasm3=physical_bell_qasm(1, 0)))
    repo.save(
        physical_run("CAND", qasm3=physical_bell_qasm(1, 0), counts={"c": {"00": 40, "11": 60}})
    )
    return CompareService(repo, {}).compare("BASE", "CAND")


def with_parts(
    c: Comparison,
    d: DistributionComparison,
    observables: list[ObservableComparison] | None = None,
) -> Comparison:
    return c.model_copy(update={"distribution": d, "observables": observables or []})


def summary_lines(c: Comparison) -> list[str]:
    return render_comparison_summary(c).splitlines()


def status_lines(c: Comparison) -> list[str]:
    """The result distribution line of the summary and the line after it."""
    lines = summary_lines(c)
    (i,) = [n for n, line in enumerate(lines) if line.startswith("  result distribution: ")]
    return lines[i : i + 2]


def hub_notes(c: Comparison) -> list[str]:
    return [row.label for row in comparison_rows(c) if row.note]


# --- the result distribution ------------------------------------------------------------------


def test_within_the_floor(base: Comparison) -> None:
    c = with_parts(base, distribution(0.021, 0.037))
    assert status_lines(c) == [
        "  result distribution: changed, within the sampling floor (tvd 0.021, p95 0.037)",
        f"    note: {WITHIN_SENTENCE}",
    ]


def test_above_the_floor(base: Comparison) -> None:
    c = with_parts(base, distribution(0.080, 0.020))
    assert status_lines(c) == [
        "  result distribution: changed, above the sampling floor (tvd 0.080, p95 0.020)",
        f"    note: {ABOVE_SENTENCE}",
    ]


@pytest.mark.parametrize("excess", [0.0, P_VALUE_TOLERANCE / 2, P_VALUE_TOLERANCE])
def test_equal_to_p95_is_within_the_floor(excess: float) -> None:
    """The p-value's tie tolerance: tvd equal to p95, up to 1e-12, is within."""
    reading = distribution_reading(distribution(0.037 + excess, 0.037))
    assert reading is not None and reading.side is Side.SAMPLING
    assert reading.headline == "within the sampling floor (tvd 0.037, p95 0.037)"


def test_just_above_p95_is_above_and_prints_distinct_numbers() -> None:
    reading = distribution_reading(distribution(0.0370004, 0.037))
    assert reading is not None and reading.side is Side.BEYOND
    assert reading.headline == "above the sampling floor (tvd 0.0370004, p95 0.0370000)"


def test_numbers_get_more_decimals_only_when_needed() -> None:
    assert number_pair(0.021, 0.037) == ("0.021", "0.037")
    assert number_pair(0.0371, 0.0372) == ("0.0371", "0.0372")
    assert number_pair(0.0004, 0.0009) == ("0.0004", "0.0009")
    assert number_pair(0.0, 0.0002) == ("0.0000", "0.0002")
    assert number_pair(0.037, 0.037) == ("0.037", "0.037")


def test_no_floor_says_so_with_the_reason_and_implies_neither_case(base: Comparison) -> None:
    c = with_parts(base, distribution(0.12, None, reason=SHARED_SEED_REASON))
    line, note = status_lines(c)
    assert line == "  result distribution: changed, sampling floor not computed"
    assert note == (
        f"    note: the sampling floor is not computed ({SHARED_SEED_REASON}); this output does "
        "not say how often sampling alone gives a difference at least this large"
    )
    text = render_comparison_summary(c)
    for implied in (WITHIN_SENTENCE, ABOVE_SENTENCE, "within the sampling", "above the sampling"):
        assert implied not in text


def test_no_floor_without_a_recorded_reason_still_says_so() -> None:
    reading = distribution_reading(distribution(0.12, None))
    assert reading is not None and reading.side is Side.UNKNOWN
    assert "(no reason was recorded)" in reading.sentence


def test_identical_counts_read_as_before(repo: SqliteRunRepository) -> None:
    for run_id in ("BASE", "CAND"):
        repo.save(physical_run(run_id, qasm3=physical_bell_qasm(1, 0)))
    c = CompareService(repo, {}).compare("BASE", "CAND")
    assert c.distribution.status is ComparisonStatus.UNCHANGED
    assert c.distribution.sampling_floor is not None  # computed, and not used for the text
    assert distribution_reading(c.distribution) is None
    lines = summary_lines(c)
    assert "  result distribution: unchanged" in lines
    assert not any("sampling floor (" in line or "sampling alone" in line for line in lines)
    assert not any("sampling alone" in note for note in hub_notes(c))


@pytest.mark.parametrize(
    "status",
    [ComparisonStatus.UNCHANGED, ComparisonStatus.NOT_COMPARABLE, ComparisonStatus.UNAVAILABLE],
)
def test_only_a_changed_distribution_gets_a_reading(status: ComparisonStatus) -> None:
    assert distribution_reading(distribution(0.08, 0.02, status=status)) is None


# --- the Monte Carlo p-value as a percentage ---------------------------------------------------


def test_the_reported_pair_near_the_cutoff_says_about_5_3_percent() -> None:
    """The stored pair (tvd 0.047, p95 0.048): p = 107/2001, printed as 0.0535."""
    for p_value in (107 / 2001, 0.0535):
        reading = distribution_reading(distribution(0.047, 0.048, p=p_value))
        assert reading is not None and reading.side is Side.SAMPLING
        assert reading.headline == "within the sampling floor (tvd 0.047, p95 0.048)"
        assert reading.sentence == (
            "sampling alone gives a difference at least this large about 5.3% of the time; "
            "this does not show the runs are the same"
        )


@pytest.mark.parametrize(
    ("p_value", "above", "shown"),
    [
        (0.10, False, "about 10%"),  # whole percents from 0.10
        (0.0999, False, "about 10.0%"),  # one decimal below 0.10
        (0.2851, False, "about 29%"),
        (0.2849, False, "about 28%"),
        (0.03451, True, "about 3.5%"),
        (0.03449, True, "about 3.4%"),
        (0.001, True, "about 0.1%"),
        (0.000999, True, "less than 0.1%"),  # below 0.1%
        (0.012, True, "about 1.2%"),
    ],
)
def test_rounding_on_each_side_of_each_boundary(p_value: float, above: bool, shown: str) -> None:
    assert sampling_percent(p_value, above=above, resamples=2000) == shown


@pytest.mark.parametrize(
    ("p_value", "above", "shown"),
    [
        (0.0504, False, "about 5.1%"),  # half up would print 5.0%, an above value
        (0.0506, False, "about 5.1%"),
        (0.0504, True, "about 5.0%"),
        (0.0496, True, "about 5.0%"),
        (0.0494, True, "about 4.9%"),
        (101 / 2001, False, "about 5.1%"),  # the one p-value both sides can have at B=2000
        (101 / 2001, True, "about 5.0%"),
    ],
)
def test_near_the_cutoff_the_two_sides_never_print_alike(
    p_value: float, above: bool, shown: str
) -> None:
    assert sampling_percent(p_value, above=above, resamples=2000) == shown


def test_the_smallest_possible_p_value() -> None:
    """With the default 2000 resamples and none at least as large: p = 1/2001."""
    reading = distribution_reading(distribution(0.2, 0.03, p=1 / 2001))
    assert reading is not None and reading.sentence == SMALLEST_ABOVE


@pytest.mark.parametrize("above", [False, True])
@pytest.mark.parametrize("missing", [None, math.nan])
def test_a_missing_p_value_leaves_the_percentage_out_and_says_so(
    above: bool, missing: float | None
) -> None:
    d = distribution(0.08 if above else 0.01, 0.02)
    assert d.sampling_floor is not None
    p_metric = (
        None if missing is None else d.sampling_floor.p_value.model_copy(update={"value": missing})
    )
    d = d.model_copy(
        update={"sampling_floor": d.sampling_floor.model_copy(update={"p_value": p_metric})}
    )
    reading = distribution_reading(d)
    assert reading is not None
    assert reading.headline.startswith("above" if above else "within")
    tail = (
        "this does not say why the results differ"
        if above
        else ("this does not show the runs are the same")
    )
    assert reading.sentence == (
        "the Monte Carlo p-value is not available, so this output does not say how often "
        f"sampling alone gives a difference at least this large; {tail}"
    )
    assert "%" not in reading.sentence


def test_the_bounds_where_within_and_above_meet() -> None:
    above_max, within_min = side_bounds(2000)
    assert above_max == within_min  # 101/2001: the one p-value both sides can have
    assert abs(float(above_max) - 100 * 101 / 2001) < 1e-12
    above_max, within_min = side_bounds(2001)  # h = 1900 exactly
    assert above_max < within_min


@pytest.mark.parametrize("resamples", [100, 101, 999, 1981, 2000, 2001, 5000])
def test_within_and_above_never_print_the_same_percentage(resamples: int) -> None:
    """The floor's own definitions over many null distributions, ties included: every
    within result has p > 0.05, and no within percentage equals an above percentage."""
    rng = np.random.default_rng(resamples)
    for _ in range(40):
        null = rng.integers(0, int(rng.integers(5, 400)), size=resamples) / 1000
        p95 = float(np.quantile(null, 0.95, method="linear"))
        candidates = {*null.tolist(), p95, p95 + 1e-13, p95 + 1e-9, p95 - 1e-9}
        shown: dict[bool, set[str]] = {False: set(), True: set()}
        for tvd in candidates:
            exceed = int(np.count_nonzero(null >= tvd - P_VALUE_TOLERANCE))
            p_value = (1 + exceed) / (resamples + 1)
            above = tvd - p95 > P_VALUE_TOLERANCE
            if not above:
                assert p_value > 0.05
            shown[above].add(sampling_percent(p_value, above=above, resamples=resamples))
        assert not shown[False] & shown[True], shown


# --- observables ------------------------------------------------------------------------------


def observable_lines(c: Comparison) -> list[str]:
    lines = summary_lines(c)
    start = lines.index("Observables:") + 1
    return [line for line in lines[start:] if line.startswith(("  bell", "    note:"))]


def test_an_interval_that_includes_zero(base: Comparison) -> None:
    c = with_parts(base, distribution(0.021, 0.037), [observable((-0.006, 0.014))])
    line, note = observable_lines(c)
    assert line.endswith(
        "Newcombe 95% [-0.0060, +0.0140] [statistical]; the 95% interval includes 0"
    )
    assert note == f"    note: {INCLUDES_ZERO_SENTENCE}"


def test_an_interval_that_excludes_zero(base: Comparison) -> None:
    c = with_parts(base, distribution(0.080, 0.020), [observable((0.002, 0.007))])
    line, note = observable_lines(c)
    assert line.endswith("; the 95% interval excludes 0")
    assert note == f"    note: {EXCLUDES_ZERO_SENTENCE}"


@pytest.mark.parametrize("interval", [(0.0, 0.01), (-0.01, 0.0)])
def test_an_endpoint_at_zero_includes_zero(interval: tuple[float, float]) -> None:
    reading = observable_reading(observable(interval))
    assert reading is not None and reading.side is Side.SAMPLING
    assert reading.headline == "the 95% interval includes 0"


def test_no_interval_says_so_with_the_reason(base: Comparison) -> None:
    reason = SHARED_SEED_REASON.replace("sampling floor", "Newcombe interval")
    c = with_parts(
        base, distribution(0.12, None, reason=SHARED_SEED_REASON), [observable(None, reason=reason)]
    )
    line, note = observable_lines(c)
    assert line.endswith(f"; Newcombe interval unavailable: {reason}")
    assert "includes 0" not in line and "excludes 0" not in line
    assert note == (
        f"    note: the 95% interval is not computed ({reason}); this output does not say whether "
        "sampling alone can give a difference this large"
    )


def test_an_unchanged_observable_gets_no_reading() -> None:
    assert observable_reading(observable((-0.01, 0.01), status=ComparisonStatus.UNCHANGED)) is None


# --- the floor and an interval pointing different ways (rule 6) --------------------------------


def test_within_the_floor_and_an_interval_excluding_zero_shows_both(base: Comparison) -> None:
    c = with_parts(base, distribution(0.007, 0.010), [observable((0.002, 0.007))])
    lines = summary_lines(c)
    assert lines[lines.index("Observables:") + 3] == (
        "  note: the result distribution is within the sampling floor and the 95% interval of "
        "bell excludes 0; the floor concerns the whole distribution and the interval one "
        "probability, and this output does not choose between them"
    )
    text = render_comparison_summary(c)
    assert WITHIN_SENTENCE in text and EXCLUDES_ZERO_SENTENCE in text


def test_above_the_floor_and_an_interval_including_zero_shows_both(base: Comparison) -> None:
    c = with_parts(base, distribution(0.08, 0.02), [observable((-0.01, 0.01), name="ghz")])
    (note,) = disagreement_notes(c)
    assert note.startswith(
        "the result distribution is above the sampling floor and the 95% interval of ghz "
        "includes 0;"
    )


@pytest.mark.parametrize(
    ("d", "o"),
    [
        (distribution(0.007, 0.010), observable((-0.01, 0.01))),
        (distribution(0.08, 0.02), observable((0.002, 0.007))),
        (distribution(0.12, None, reason="r"), observable((0.002, 0.007))),
        (distribution(0.007, 0.010), observable(None, reason="r")),
    ],
)
def test_no_note_when_they_agree_or_one_is_missing(
    base: Comparison, d: DistributionComparison, o: ObservableComparison
) -> None:
    assert disagreement_notes(with_parts(base, d, [o])) == []


# --- the hub ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("d", "o"),
    [
        (distribution(0.021, 0.037), observable((-0.006, 0.014))),
        (distribution(0.080, 0.020), observable((0.002, 0.007))),
        (distribution(0.007, 0.010), observable((0.002, 0.007))),
        (distribution(0.12, None, reason=SHARED_SEED_REASON), observable(None, reason="r")),
    ],
)
def test_the_hub_shows_the_summarys_words(
    base: Comparison, d: DistributionComparison, o: ObservableComparison
) -> None:
    c = with_parts(base, d, [o])
    notes = hub_notes(c)
    dist = distribution_reading(d)
    interval = observable_reading(o)
    assert dist is not None and interval is not None
    assert f"result distribution: changed, {dist.headline}" in notes
    assert dist.sentence in notes
    assert f"bell: {interval.headline}" in notes
    assert interval.sentence in notes
    assert all(note in notes for note in disagreement_notes(c))
    summary = render_comparison_summary(c)
    assert (
        f"  result distribution: changed, {dist.headline}\n    note: {dist.sentence}\n" in summary
    )


# --- same provider and across providers -------------------------------------------------------


def test_a_cross_provider_pair_within_the_floor(repo: SqliteRunRepository) -> None:
    c = compare_across(repo, provider_run("IBMBELL", IBM), provider_run("IQMBELL", IQM, BELL_IQM))
    assert c.policy.version == "qci.compare.v4"
    reading = distribution_reading(c.distribution)
    assert reading is not None and reading.side is Side.SAMPLING
    line, note = status_lines(c)
    assert line == f"  result distribution: changed, {reading.headline}"
    assert reading.headline.startswith("within the sampling floor (tvd 0.025, p95 0.")
    assert c.distribution.sampling_floor is not None
    p_value = c.distribution.sampling_floor.p_value.value
    assert note == (
        f"    note: sampling alone gives a difference at least this large "
        f"{sampling_percent(p_value, above=False, resamples=2000)} of the time; this does not "
        "show the runs are the same"
    )
    assert note.removeprefix("    note: ") in hub_notes(c)


def test_a_cross_provider_pair_above_the_floor(repo: SqliteRunRepository) -> None:
    c = compare_across(
        repo,
        provider_run("IBMBELL", IBM),
        provider_run("IQMBELL", IQM, {"c": {"00": 2600, "01": 200, "10": 200, "11": 1000}}),
    )
    assert c.policy.version == "qci.compare.v4"
    line, note = status_lines(c)
    assert line.startswith("  result distribution: changed, above the sampling floor (tvd 0.")
    assert note == f"    note: {SMALLEST_ABOVE}"
    assert SMALLEST_ABOVE in hub_notes(c)


def test_a_same_provider_pair_reads_the_same_way(repo: SqliteRunRepository) -> None:
    repo.save(
        physical_run("BASE", qasm3=physical_bell_qasm(1, 0), counts={"c": {"00": 500, "11": 500}})
    )
    repo.save(
        physical_run("CAND", qasm3=physical_bell_qasm(1, 0), counts={"c": {"00": 700, "11": 300}})
    )
    c = CompareService(repo, {}).compare("BASE", "CAND")
    assert c.policy.version == "qci.compare.v3"
    line, note = status_lines(c)
    assert line.startswith("  result distribution: changed, above the sampling floor (tvd 0.200, ")
    assert note == f"    note: {SMALLEST_ABOVE}"
    assert SMALLEST_ABOVE in hub_notes(c)


# --- wording ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("d", "o"),
    [
        (distribution(0.021, 0.037), observable((-0.006, 0.014))),
        (distribution(0.080, 0.020), observable((0.002, 0.007))),
        (distribution(0.007, 0.010), observable((0.002, 0.007))),
        (distribution(0.080, 0.020), observable((-0.006, 0.014))),
        (distribution(0.12, None, reason=SHARED_SEED_REASON), observable(None, reason="r")),
    ],
)
def test_no_judgment_words(
    base: Comparison, d: DistributionComparison, o: ObservableComparison
) -> None:
    c = with_parts(base, d, [o])
    readings = [r for r in (distribution_reading(d), observable_reading(o)) if r is not None]
    added = [*(t for r in readings for t in (r.headline, r.sentence)), *disagreement_notes(c)]
    assert len(added) >= 4
    for text in (render_comparison_summary(c), *added):
        assert FORBIDDEN.search(text) is None, FORBIDDEN.search(text)
    assert set(added) <= {
        n.removeprefix("result distribution: changed, ").removeprefix("bell: ")
        for n in hub_notes(c)
    }


# --- README -----------------------------------------------------------------------------------


def test_the_readme_examples_are_what_the_summary_prints(base: Comparison) -> None:
    """The two ``text`` blocks are the summary's lines verbatim; the observable wording, which
    the README wraps in prose, is compared with whitespace collapsed."""
    readme = README.read_text(encoding="utf-8")
    prose = " ".join(readme.split())
    for d, o in (
        (distribution(0.021, 0.037), observable((-0.006, 0.014))),
        (distribution(0.044, 0.037), observable((0.002, 0.007))),
    ):
        c = with_parts(base, d, [o])
        example = "\n".join(status_lines(c))
        assert f"```text\n{example}\n```" in readme
        line, note = observable_lines(c)
        reading = observable_reading(o)
        assert reading is not None
        assert line.endswith(f"; {reading.headline}")
        assert note == f"    note: {reading.sentence}"
        assert (
            f'"{reading.headline}" is followed by "{reading.sentence}"' in prose
            or f'and "{reading.headline}" by "{reading.sentence}"' in prose
        )
