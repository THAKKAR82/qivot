"""CompareService: directional comparison of two stored runs (baseline -> candidate).

Read-only: it never writes to the repository. It reports what changed; it never judges better
or worse and never attributes cause.
"""

from collections.abc import Mapping, Sequence

from qivot.compare.by_name import compare_by_name
from qivot.compare.distribution import SAMPLING_FLOOR_CAVEATS, compare_distributions
from qivot.compare.footprint import footprint_for_run
from qivot.compare.hardware import compare_footprints, compare_hardware
from qivot.compare.observables import compare_observables, observables_hash
from qivot.compare.sampling import seed_from_comparison_id
from qivot.compare.sections import (
    compare_backend,
    compare_compilation,
    compare_environment,
    compare_execution,
    compare_logical_circuit,
    compare_source,
)
from qivot.core.hashing import hash_json
from qivot.core.ports import CalibrationReader, ComponentNames, RunRepository
from qivot.domain.comparison import (
    Comparison,
    ComparisonPolicy,
    ComparisonStatus,
    ObservableSpec,
)
from qivot.domain.counts import CountsConvention
from qivot.domain.run import Run

ENGINE_VERSION = "qci.compare.engine.4"
"""Engine 4 adds compare-time observables and includes their request in ``comparison_id``.

Comparison by component name (IQM-1b) leaves the engine version as it is, so every ID and
output of runs without names stays the same; a comparison by name instead adds its naming
method to ``comparison_id`` (``resource_naming``)."""

LIMITATIONS = [
    "This comparison reports what differs between the baseline and candidate runs.",
    "It makes no regression, improvement, better/worse or pass/fail judgment.",
    "It makes no causal attribution: a difference listed in one section is not evidence that "
    "it caused a difference in another.",
    "TVD and Hellinger distance are empirical point estimates; seeded or repeated runs can "
    "differ by sampling noise alone.",
    "TVD has a sampling floor when the distributions are comparable: null TVD quantiles and a "
    "Monte Carlo p-value under H0 that both runs sampled one shared distribution, at the "
    "observed shot counts. Hellinger distance still has no sampling floor.",
    *(f"Sampling floor caveat: {caveat}" for caveat in SAMPLING_FLOOR_CAVEATS),
    "The TVD sampling floor is not computed when both runs were simulated with the same "
    "simulator seed: their samples are not independent, and the floor assumes independent "
    "samples.",
    "A changed result distribution means the observed empirical (sampled) distributions "
    "differ. It does not establish that the underlying probability distribution changed, nor "
    "that the difference is statistically significant.",
    "Relevant hardware means calibration data for the physical resources the workload actually "
    "used. It does not mean a parameter is known to affect workload performance, nor that a "
    "calibration change caused any result change.",
    "Hardware calibration is compared only for physical resources identical on both sides.",
    "Observable intervals (Wilson for each run, Newcombe for the difference) describe sampling "
    "uncertainty at the observed shot counts, assuming independent shots. They are not "
    "verdicts, and no multiple-comparison correction is applied across observables. The "
    "Newcombe interval is not computed when both runs were simulated with the same simulator "
    "seed, because the samples are then not independent.",
]

CROSS_PROVIDER_LIMITATIONS = [
    "This comparison used policy qci.compare.v4, which Qivot applies only to two runs of "
    "different providers that both declare a counts convention; every other pair uses "
    "qci.compare.v3. v4 replaces v3's same-provider rule with equal declared counts "
    "conventions and changes no other rule.",
    "The two runs are on different providers and devices. A difference in their results is not "
    "attributed to either, nor to anything else, and no provider or device is ranked.",
    "Hardware and physical footprints of different providers are not compared.",
    "Two circuits are taken to be the same only when their logical OpenQASM 3 texts are equal. "
    "Text written by two Qiskit versions can differ for one circuit (for example a unitary "
    "matrix that each version decomposes in its own way); the result is then not comparable.",
    "The sampling floor and the observable intervals assume independent shots from a stable "
    "device. That holds for simulators. On real hardware the device can drift during a run, "
    "so the assumption may not hold.",
]

_INCOMPLETE = {
    ComparisonStatus.UNAVAILABLE,
    ComparisonStatus.NOT_COMPARABLE,
    ComparisonStatus.PARTIALLY_COMPARABLE,
}


def comparison_id(
    baseline_run_id: str,
    candidate_run_id: str,
    policy_hash: str,
    observables: Sequence[ObservableSpec] = (),
    resource_naming: str | None = None,
    counts_conventions: Sequence[str] | None = None,
) -> str:
    """``resource_naming`` enters the hash only when components are compared by name, and
    ``counts_conventions`` only under ``qci.compare.v4``, so the IDs of every other comparison
    are unchanged."""
    fields = {
        "baseline_run_id": baseline_run_id,
        "candidate_run_id": candidate_run_id,
        "engine_version": ENGINE_VERSION,
        "observables_hash": observables_hash(observables),
        "policy_hash": policy_hash,
    }
    if resource_naming is not None:
        fields["resource_naming"] = resource_naming
    if counts_conventions is not None:
        return hash_json({**fields, "counts_conventions": list(counts_conventions)})
    return hash_json(fields)


def _provider(run: Run) -> str | None:
    return run.backend.provider if run.backend else None


class CompareService:
    def __init__(
        self,
        repository: RunRepository,
        calibration_readers: Mapping[str, CalibrationReader],
        policy: ComparisonPolicy | None = None,
        *,
        component_names: Mapping[str, ComponentNames] | None = None,
        counts_conventions: Mapping[str, CountsConvention] | None = None,
    ) -> None:
        """``component_names``: provider ID -> how to name its components. Runs of such a
        provider have footprints and hardware compared by name (IQM-1b, F1).
        ``counts_conventions``: provider ID -> its declared counts convention. Two runs of
        different providers that both declare one are compared under ``qci.compare.v4``."""
        self._repository = repository
        self._readers = dict(calibration_readers)
        self._policy = policy or ComparisonPolicy()
        self._names = dict(component_names or {})
        self._conventions = dict(counts_conventions or {})

    def compare(
        self,
        baseline_run_id: str,
        candidate_run_id: str,
        observables: Sequence[ObservableSpec] = (),
    ) -> Comparison:
        baseline = self._repository.get(baseline_run_id)
        candidate = self._repository.get(candidate_run_id)
        conventions = self._declared_conventions(baseline, candidate)
        policy = self._policy if conventions is None else self._policy.across_providers()
        policy_hash = hash_json(policy)
        namer = self._namer(baseline, candidate)
        naming = namer.method if namer else None
        convention_ids = [c.identifier for c in conventions] if conventions else None
        cid = comparison_id(
            baseline.run_id, candidate.run_id, policy_hash, observables, naming, convention_ids
        )

        b_fp, c_fp = footprint_for_run(baseline), footprint_for_run(candidate)
        source = compare_source(baseline, candidate)
        environment = compare_environment(baseline, candidate)
        logical_circuit = compare_logical_circuit(baseline, candidate)
        compilation = compare_compilation(baseline, candidate)
        execution = compare_execution(baseline, candidate)
        backend = compare_backend(baseline, candidate)
        if namer is None:
            footprint = compare_footprints(b_fp, c_fp)
            hardware = compare_hardware(baseline, candidate, b_fp, c_fp, self._readers.get)
        else:
            named = compare_by_name(baseline, candidate, b_fp, c_fp, namer, self._readers.get)
            footprint, hardware = named.footprint, named.hardware
            b_fp, c_fp = named.baseline_footprint, named.candidate_footprint
        distribution = compare_distributions(
            baseline,
            candidate,
            b_fp,
            c_fp,
            policy,
            seed=seed_from_comparison_id(cid),
            counts_conventions=conventions,
        )
        observable_comparisons = compare_observables(
            observables, baseline, candidate, distribution, policy
        )

        statuses = {
            source.status,
            environment.status,
            logical_circuit.status,
            compilation.status,
            execution.status,
            backend.status,
            footprint.status,
            hardware.status,
            distribution.status,
            *(o.status for o in observable_comparisons),
        }
        if statuses & _INCOMPLETE:
            overall = ComparisonStatus.PARTIALLY_COMPARABLE
        elif ComparisonStatus.CHANGED in statuses:
            overall = ComparisonStatus.CHANGED
        else:
            overall = ComparisonStatus.UNCHANGED

        return Comparison(
            comparison_id=cid,
            engine_version=ENGINE_VERSION,
            policy=policy,
            policy_hash=policy_hash,
            baseline_run_id=baseline.run_id,
            candidate_run_id=candidate.run_id,
            status=overall,
            baseline_footprint=b_fp,
            candidate_footprint=c_fp,
            baseline_counts=baseline.result.counts if baseline.result else None,
            candidate_counts=candidate.result.counts if candidate.result else None,
            limitations=LIMITATIONS
            if conventions is None
            else LIMITATIONS + CROSS_PROVIDER_LIMITATIONS,
            source=source,
            environment=environment,
            logical_circuit=logical_circuit,
            compilation=compilation,
            execution=execution,
            backend=backend,
            footprint=footprint,
            hardware=hardware,
            distribution=distribution,
            observables=observable_comparisons,
            resource_naming=naming,
            counts_conventions=convention_ids,
        )

    def _declared_conventions(
        self, baseline: Run, candidate: Run
    ) -> tuple[CountsConvention, CountsConvention] | None:
        """Both runs' declared counts conventions when their providers differ and both
        declare one (the pair then uses ``qci.compare.v4``); otherwise None (``v3``)."""
        bp, cp = _provider(baseline), _provider(candidate)
        if bp == cp:
            return None
        b, c = self._conventions.get(bp or ""), self._conventions.get(cp or "")
        return None if b is None or c is None else (b, c)

    def _namer(self, baseline: Run, candidate: Run) -> ComponentNames | None:
        """How to name components when either run's provider names them, else None. A run of
        another provider is then on a different device, and nothing is compared by index."""
        for run in (baseline, candidate):
            namer = self._names.get(_provider(run) or "")
            if namer is not None:
                return namer
        return None
