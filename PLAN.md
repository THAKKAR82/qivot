# PLAN

**Current step: record a finished job by its job ID, read-only, with import from a file
(item a of section "Order after 0.4.0"), design first; not started, and it starts only with
the user's approval of its design step. Release 0.4.0 is done (2027-01-01; section "Release
0.4.0", ADR 0009): built from `main` at `ab9a237356f206fecaeda270130b722b9cbe98eb` (tag
`v0.4.0`, annotated, unsigned), uploaded to PyPI by the user on 2027-01-01 at 21:05 UTC,
TestPyPI skipped, PyPI's hashes equal the release files' (wheel `e60439c7…e4fcbd6a8`, sdist
`94415ea2…3bea8f68991`), and checked from PyPI by an outside check. Development after it is
`0.5.0.dev0`. IQM-3, live read-only capture (section "IQM-3" below): done on branch
`feat/iqm-3-live-capture` (2027-01-01): built and tested offline, the user's one live capture
succeeded on 2027-01-01 (ADR 0014, "IQM-3 live capture and follow-up"), and the outside
check's three findings are fixed; it is on `main` (`ec9f3ab`). IQM-4 is split (user
decision, 2027-01-01): its release part is release 0.4.0, its pre-flight part is IQM-5. IQM-2 is done (2026-12-31): an
outside check reproduced it from an identical copy, including a set with the name patterns
of the user's real account and invented values, and it is on `main` (`4ca35c5`). The clear result summary (section
"Clear result summary") is done and on `main` (`c6ef57e`). Cross-provider results (section "Cross-provider results") are done and on
`main` (`48c9839`), with the user's decisions of 2026-12-31 (option B: `qci.compare.v4` only
for two providers that both declare a counts convention; the one-register limit stays).
Release 0.3.0 is done (section "Release 0.3.0"; ADR 0009): built from `main` at
`7b4e9417adb134cf2b7c5dc1402a994567076bd9` (tag `v0.3.0`), uploaded to PyPI by the user on
2026-12-31 at 01:59 UTC, TestPyPI skipped by the user's decision, and checked from PyPI by an
outside check. Development after it is `0.4.0.dev0`. The
user's IQM access check of 2026-12-31 (section "IQM", ADR 0014 "Access check of 2026-12-31")
confirmed read access and changed IQM-2's design. IQM-1b is done (2026-12-30): an outside check reproduced it
from an identical copy of the branch (both test suites, the cross-environment check, and
edited records for renumbering, changed values and damaged maps), and the user merged it
after all four CI checks passed. The user's decision of 2026-12-30 on live IQM data (section
"IQM", ADR 0014) replaces the earlier terms gate: private, read-only live capture from the
user's own account, once IQM-2 is built, with nothing from it committed, published or
exposed to an AI agent until IQM agrees in writing. IQM-1a is done (2026-12-29): an
outside check reproduced it from an identical copy of the branch (both test suites, the
cross-environment check, and 0.2.0 reading the store), and the user merged it after all four
CI checks passed. IQM-design
is done: [ADR 0014](docs/adr/0014-iqm-second-provider.md) "IQM as the second provider" was
accepted on 2026-12-28 with the user's decisions 1 to 5 and amendments A to G (branch
`docs/iqm-adapter-design`). M2b, the rank method for k candidate runs and its offline
validation (section "M2" below), is not started and waits until IQM-1b is done (user
decision, 2026-12-28). M2a, `qivot check` with calibration
conditions, is done (branch `feat/m2a-check-calibration`; manual check by the user on their own
store, 2026-12-26 and 2026-12-28). M2-design is done:
[ADR 0013](docs/adr/0013-alerts-user-defined-checks.md) was accepted on 2026-12-26 with
amendments a to f. M2c is not started and needs the user's approval. Release 0.2.0 to TestPyPI is done (user decision 2026-12-26; section "Release 0.2.0"
below): part 1 on branch `chore/release-0.2.0`, with the user's changes of 2026-12-26 (the
hub's early check for the `ibm` extra, `fake_fez` in the hub, the README's account note, the
pinned build environment), passed the archive test, `twine check` and the extended
clean-machine test on Python 3.12 and 3.13; part 2, recorded 2026-12-26: the release files
were built from `main` at `244cdae` (wheel `7f4b00de…07af5b4`, sdist `4c2154d6…060c4bed`,
equal to the second rehearsal's) and uploaded to TestPyPI by the user, and the wheel
downloaded from TestPyPI matched its hash and installed in a fresh environment; the sdist
was not downloaded and checked (ADR 0009 Findings). IQM is the second provider, before CUDA-Q
(user decision, 2026-12-28); CUDA-Q follows it. M2b waits until IQM-1b is done (user
decision, 2026-12-28). R1 (release 1: packaging and first-run usability) is done
(2026-12-29): its last step, R1d (PyPI release, by the user), was no longer gated on D29(a)
(user decision of 2026-12-28, not an answer from IBM); the user uploaded the release 0.2.0
files to PyPI on 2026-12-28; tag `v0.2.0` is on the release commit and PyPI's hashes equal
the frozen files'; the name check record and the quickstart from PyPI were reported on
2026-12-29 and accepted by the user (section "R1d acceptance criteria", ADR 0009 Findings). The chore public-ready is done on branch
`chore/public-ready` (2026-12-28; section "Public-ready"): it records these decisions,
replaces the IBM calibration fixture with made-up data so the repository may be public
(D29(c)), and adds the files a public repository needs; the step after it is unchanged.
M1.6 (done), release 0.2.0, M2 and CUDA-Q proceeded while R1d waited (dated exceptions
below). M1.6a is
done ([ADR 0011](docs/adr/0011-footprint-calibration-ages.md) accepted 2026-12-25 with
amendments, branch `docs/m1.6a-staleness-design`). M1.6b is done (`qivot snapshot ages
--footprint-run`, built on the same branch by user decision; live check by the user passed
2026-12-25, ADR 0011 Findings). PR #10 (interactive terminal, an addition approved by the
user) is done (2026-12-25, branch `feat/cli-interactive-browser`; section below). M1.6c
(stored intervals, with amendment e) is done (branch `feat/m1.6c-stored-intervals`; live
check by the user passed 2026-12-25, ADR 0011 Findings). M1.6d (pre-flight, with amendment f)
is done (branch `feat/m1.6d-preflight`; live check by the user passed 2026-12-25, ADR 0011
Findings). M1.6d-hub (snapshot ages in the interactive hub) is done (branch
`feat/m1.6d-hub`; manual check by the user passed 2026-12-25). M1.6e (pre-run estimate design)
is done: [ADR 0012](docs/adr/0012-modeled-no-error-probability.md) accepted 2026-12-26 with the
user's answers and amendments a to f (branch `docs/m1.6e-estimate-design`); its implementation
sub-steps M1.6f, M1.6g and M1.6h are in the deferred backlog, unscheduled. M1.6 is complete.**
Release 0.1.0 is frozen (user decision, 2026-12-25) at `d7fe531` and the two files in
`~/qivot-release/0.1.0/`, and was published on TestPyPI only. By user decision of 2026-12-26, the
first PyPI release (R1d) will be 0.2.0 or later, not 0.1.0. `main` is at `0.2.0`. R1c is done
(2026-12-24, branches `chore/r1c-clean-install` and `chore/r1c-testpypi`), except its name
check (superseded on 2026-12-29 by R1d's, accepted by the user), which was not recorded before the TestPyPI upload (`qivot` was still absent from PyPI
afterwards): the release files in `~/qivot-release/0.1.0/` (wheel `015b27a0…06847cf8`, sdist
`643db890…e728a6`, built with the pinned build environment from `49be2f7`, whose tree equals
`main`'s `d7fe531`) passed the clean-machine test on Python 3.12 and 3.13, were uploaded to
TestPyPI by the user, and installed from TestPyPI with the same results (ADR 0009 Findings).
The rename to Qivot is
done (2026-12-24, branch `chore/rename-qivot`, [ADR 0010](docs/adr/0010-rename-to-qivot.md)):
the distribution, the command and the import package are `qivot`, the store variable is
`QIVOT_HOME` (`QCI_HOME` still honored), and every stored or hashed identifier is unchanged.
R1b is done (2026-10-20, branch `feat/r1b-packaging`, squash-merged as `18ae462`: distribution
`bloq-qci` 0.1.0, the `ibm` extra, the per-user store, `qci where`, `qci doctor`, selectors and
summary-first comparison output; ADR 0009 section 10, with the dated clarifications and
findings recorded there). R1a is
done: [ADR 0009](docs/adr/0009-packaging-and-first-run.md)
accepted 2026-10-20 with the user's answers (branch `docs/r1a-packaging-design`).
M1.5 (historical backfill) is done. The M1.5d data manifest and
reproducibility check are done (branch `chore/m1.5d-data-manifest`,
`docs/experiments/2026-10-calibration-history-manifest.csv`; an offline rerun on the
frozen archive gave identical results). The M1.5d independent re-fetch check is done
(2026-10-20, branch `docs/m1.5d-refetch-check`: sparse sets re-fetched into a fresh store,
0 manifest rows differ). M1.5d is
done: collected and analyzed 2026-10-19, results and discussion
recorded (`docs/experiments/2026-10-calibration-history.md`, branch `docs/m1.5d-results`;
ADR 0008 section 8 Findings). P1, P2 and P4 were supported and P3 was not supported. The
M1.5d analysis script is done (`experiments/calibration_history/`, branch
`exp/m1.5d-analysis`, committed before any data set is collected or read, with a dated
clarification of the reading rule in the design's change history). The M1.5d design is
done: accepted 2026-10-18 (`docs/experiments/2026-10-calibration-history.md`, branch
`docs/m1.5d-experiment-design`), with a dated design clarification of P1 and P2 in ADR 0008
section 8. M1.5c is done (`qci snapshot backfill`,
branch `feat/m1.5c-historical-backfill`; manual live check on `ibm_fez` 2026-10-18, ADR 0008
Findings). The terms-of-service finding was recorded on 2026-10-18 (ADR 0008 section 6):
personal, local research use only (D29). M1.5b is done (D21
verified 2026-10-18 on `ibm_fez`, `ibm_kingston` and `ibm_marrakesh` to 365 days; ADR 0008
Findings). M1.5a is done (ADR 0008 accepted 2026-10-16 with amendments, branch
`docs/m1.5a-historical-backfill-design`).
M1.4 (stale-noise check) is done: M1.4c (live check by the user on three fake/device pairs,
2026-10-16, recorded in ADR 0007 Findings), M1.4b (`qci snapshot compare-run`, branch
`feat/m1.4b-compare-run`) and M1.4a (ADR 0007 accepted 2026-10-16 with amendments, branch
`docs/m1.4a-stale-noise-design`). M1.3 (read-only live calibration snapshots) is
done: M1.3c (footprint-scoped snapshot comparison, branch `feat/m1.3c-snapshot-diff`, live
check 2026-10-10), M1.3b (capture and storage, branch `feat/m1.3b-snapshot-capture`) and M1.3a
(ADR 0005 accepted 2026-10-09). M1.1 (including M1.1v-addendum) and M1.2 are complete.
**Status:** M0 and M1 are complete and committed (`f722eb9`, `07856e0`). Independent seeds
(`80cfe02`) and the GHZ-star workload (`48638a5`) are committed. M1.1a, M1.1b and M1.1v are
complete (`82ccd2e`). M1.1c is complete (`6e5ebe7`).
M1.1v-addendum is complete (predictions `b7f9ae6`). M1.2 is complete (`aec0e3d`, `c564c13`).

Milestones and sub-steps are strictly sequential: M1.1a, M1.1b, M1.1v, M1.1c,
M1.1v-addendum, M1.2, M1.3a, M1.3b, M1.3c, M1.4a, M1.4b, M1.4c, M1.5a (design), the later
M1.5 sub-steps its ADR defines, then R1 (R1a, R1b, R1c, R1d), then M1.6. Do not build a
later step, or anything in the deferred backlog, while an earlier one is open. Each step
follows the step workflow in `CLAUDE.md`.

**Exception (user decision, 2026-12-25):** while R1d waits only on IBM's written answer to
D29(a), M1.6 may proceed. If R1d becomes ready while an M1.6 sub-step is open, that sub-step
is finished or paused before R1d continues. The exception covers M1.6 only.

**Exception (user decision, 2026-12-26):** while R1d waits on IBM's written answer to D29(a),
release 0.2.0 to TestPyPI, then M2 (starting with the alerts design) and then CUDA-Q may
proceed, in that order, each step with its own approval. R1d stays gated on D29(a) and the
full name check (R1d criteria), and its first PyPI release will be 0.2.0 or later, not the
frozen 0.1.0. If R1d becomes ready while one of these steps is open, that step is finished or
paused before R1d continues.

---

## M0: Minimal instrumented run (DONE)

**Goal:** prove the full data path end to end with deliberately boring technology.

Success condition:

```bash
qci run examples/bell.py --backend fake_sherbrooke --seed 7   # creates a persisted Run
qci runs                                                      # lists it
qci show RUN_ID                                               # inspects it
```

### Scope

1. **Workload loading.** `examples/bell.py` defines `build() -> QuantumCircuit`, which is loaded
   from a file path with `importlib`. `--entrypoint` overrides the function name.
2. **Execution.** The circuit runs on `fake_sherbrooke` through Qiskit `SamplerV2`. `--seed`
   sets both `seed_transpiler` and `seed_simulator`. `--shots` defaults to 1000. Independent
   per-stage seeds were added after M1. See "Experimental control: independent seeds".
3. **Git provenance.** Commit, branch, dirty flag and remote with credentials stripped. Every
   field is null outside a git repository.
4. **Environment provenance.** Python version, platform and the versions of qci, qiskit,
   qiskit-ibm-runtime and qiskit-aer.
5. **Circuit summaries.** For both the logical and the transpiled circuit: qubit and clbit
   counts, depth, sorted op counts, two-qubit gate count, the two-qubit interaction edge list,
   OpenQASM 3 text where export succeeds, and exporter name and version. The transpiled
   circuit also records its layout when available.
6. **Backend.** Identity (provider, name, version, qubit count, simulator flag) and a snapshot
   with `source=static_fake`, capture time, calibration time, basis gates and coupling edges.
   The raw properties and configuration payloads are stored inline and verbatim.
7. **Execution record.** `ExecutionConfig` (shots, seeds, primitive, optimization level),
   start and finish times, and counts per classical register.
8. **Metrics.** Only `measured` values (shots, counts) and `calculated` values (circuit
   summaries), each labeled with an evidence kind, method and method version.
9. **Persistence.** An insert-only SQLite repository through SQLAlchemy 2 Core.
10. **CLI.** `qci run`, `qci runs`, `qci show RUN_ID [--json]`.
11. **Tests.** The six files listed under the file tree below.

### Explicitly excluded from M0

Blob store, QPY archival, ideal distributions, Hellinger fidelity, total variation distance
(TVD), golden fixtures, a contract-suite in-memory adapter, `compare`, project or organization
fields, Alembic, and `rich`.

### M0 file tree

```
src/qci/
  __init__.py
  domain/      run.py circuit.py backend.py execution.py metric.py provenance.py
  core/        ports.py hashing.py ids.py
  services/    run_service.py
  provenance/  git.py environment.py
  adapters/qiskit_ibm/  adapter.py summarize.py
  storage/     sqlite.py
  cli/         app.py
tests/
  test_hashing_ids.py   test_domain.py   test_storage.py
  test_architecture.py  test_run_service.py  test_cli_e2e.py
examples/bell.py
```

### M0 acceptance criteria

- [x] 1. `qci run examples/bell.py --backend fake_sherbrooke --seed 7` exits 0 and prints a run ID.
- [x] 2. `qci runs` lists the run with creation time, status, workload, backend and short git commit.
- [x] 3. `qci show RUN_ID` displays provenance, workload source hash, logical and transpiled
      summaries, compile config, the backend with snapshot source and calibration date,
      execution config, counts, and metrics with their evidence kind. `--json` emits the full record.
- [x] 4. Two runs with the same seed have identical counts, transpiled summaries, QASM text and
      config hashes. Only the run ID and timestamps differ.
- [x] 5. The stored record keeps the raw backend properties and configuration verbatim.
- [x] 6. The repository exposes no update or delete, and saving a duplicate run ID fails.
- [x] 7. An execution failure produces a persisted run with `status=failed` that `show` can display.
- [x] 8. `qci.domain` and `qci.core` import no qiskit, and a test enforces this.
- [x] 9. `ruff check`, `ruff format --check`, `mypy --strict src` and `pytest` pass offline,
      without IBM credentials.

### M0 implementation notes (2026-10-01)

- **Executor primitive.** The executor uses `qiskit.primitives.BackendSamplerV2` directly
  instead of `qiskit_ibm_runtime.SamplerV2`. The runtime class is deprecated as of
  qiskit-ibm-runtime 0.50. Its local testing mode delegates to `BackendSamplerV2` anyway, and
  the counts are identical. Its local mode also silently drops `seed_simulator=0`, which makes
  seed-0 runs non-deterministic. See D8.
- **Config field placement.** `optimization_level` lives in `CompileConfig`, not in
  `ExecutionConfig`. `primitive` lives in `ExecutionRecord` as what actually ran, not in
  `ExecutionConfig`, which holds only what was requested.
- **Raw payload encoding.** IBM payloads contain `datetime` and `complex` values. They are
  stored with explicit, lossless tags such as `{"$datetime": ...}` and `{"$complex": [re, im]}`.
  Unknown types raise an error and are never dropped.
- **Backend lookup.** Fake backends are looked up by class, so only the requested one is
  instantiated. `FakeProviderForBackendV2` instantiated all 68 and emitted unrelated warnings.
- **Record size.** A Bell run on `fake_sherbrooke` is about 560 KB, above the original 100 to
  300 KB estimate. Raw calibration data dominates the size. See D4.
- **Extra files beyond the planned tree.** `domain/base.py` holds the shared frozen base model.
  `core/errors.py` holds shared errors. `adapters/qiskit_ibm/jsonable.py` holds the payload
  encoder. `tests/conftest.py` holds Qiskit-free fixtures and the stub adapter.
- **Load failures.** A workload that fails to load records no run. The CLI exits with code 2.
  A failed run exits with code 1, and a successful run exits with code 0.


---

## Experimental control: independent seeds (after M1, implemented)

This separates compilation variation from sampling variation. It is a CLI-only change, because
the Run schema already stores `CompileConfig.seed_transpiler` and `ExecutionConfig.seed_simulator`
separately.

- **New flags.** `--seed-transpiler N` and `--seed-simulator N`.
- **Shorthand kept.** `--seed N` still seeds both stages.
- **Precedence per stage.** The specific flag wins, then `--seed`, then unseeded. A seed of 0
  is a real seed.
- **Compare.** `qci compare` reports a transpiler-seed change under compilation and a
  simulator-seed change under execution.

## M1: Compare two runs (DONE)

M1 answers "what changed between two immutable runs?" It does not answer whether anything
improved or regressed, or why it changed.

### Scope

1. **Directional command.** `qci compare BASELINE_RUN_ID CANDIDATE_RUN_ID [--json]`. Numeric
   deltas are always candidate minus baseline.
2. **Explicit semantic sections.** Source, environment, logical circuit, compilation,
   execution and backend identity are each compared over normalized fields. There is no
   generic JSON diff.
3. **Physical footprint per run.** It is derived from the stored transpiled OpenQASM 3. It
   holds the physical qubits, the measured qubits, the exact operations as name plus ordered
   physical qubits, and the initial and final layouts. See ADR 0004.
4. **Footprint comparison.** It lists common, baseline-only and candidate-only qubits and
   operations, and operation count changes.
5. **Hardware comparison.** The global snapshot change flag covers the whole raw payload.
   Calibration deltas are computed only for physical resources identical on both sides.
   `relevant_hardware_changed` is null whenever the footprints differ. "Relevant" means
   calibration of physical resources the workload actually used. It does not mean the
   parameter is known to affect performance, nor that a change caused a result change.
6. **Distribution comparison.** A `changed` status means the observed empirical distributions
   differ, not that the underlying distribution changed or that the difference is significant.
   TVD and Hellinger distance are computed as `calculated` point
   estimates, behind a conservative comparability gate.
7. **Policy and identity.** `ComparisonPolicy` is versioned as `qci.compare.v1`. The
   comparison ID is deterministic, and the output contains no generation timestamp.
8. **Read-only and unpersisted.** Comparisons are never written to the store.

### M1 acceptance criteria

- [x] 1. `qci compare A B` and `--json` work on existing M0 records without migration or mutation.
- [x] 2. Every user-facing name uses baseline and candidate. Deltas are candidate minus baseline.
- [x] 3. Same-seed Bell runs compare as `unchanged`, with TVD 0.
- [x] 4. Seed 7 versus seed 8 shows seed changes and an observed empirical distribution change
      with labeled TVD and Hellinger distance.
- [x] 5. A successful run compared with a failed run gives `partially_comparable` with
      unavailable sections and no crash.
- [x] 6. A calibration change on an unused qubit gives `global_snapshot_changed=true` and
      `relevant_hardware_changed=false`.
- [x] 7. A changed physical mapping gives `relevant_hardware_changed=null`. Only identical
      shared resources are compared, and different qubits are never compared as a temporal
      delta.
- [x] 8. Two `compare --json` invocations produce byte-identical output.
- [x] 9. The compare, core and domain code import no Qiskit, and a test enforces this.
- [x] 10. ruff, ruff format, `mypy --strict src tests` and offline pytest all pass.

## Pivot rationale (2026-10)

- **Fake backends cannot drift.** Their calibration is static, so they are QCI's offline test
  harness, not its first product environment.
- **Sampling variation is computed, not rerun.** On a fake backend, repeated runs differ only
  by multinomial sampling. Sampling variation is therefore computed from recorded counts.
  Repeated real-hardware runs are needed only for temporal (run-to-run) variation.
- **Full-distribution TVD is a weak primary metric.** It is dominated by rare error outcomes.
  M2 will need workload-specific observables.
- **First real-world evidence costs nothing.** It comes from read-only live calibration
  snapshots, at zero QPU cost, before any paid hardware execution.

## M1.1: Sampling floor for TVD (DONE)

**Goal:** report how large TVD is expected to be from sampling alone, at the observed shot
counts. It reports evidence. It does not decide whether a change is meaningful; that is M2.

### Scope

1. **Pure module `qci/compare/sampling.py`,** with no provider SDK imports.
   - **H0:** both runs sampled one shared distribution. The pooled estimate is the merged
     counts divided by the merged total. Outcomes are ordered lexicographically for
     determinism.
   - **Resampling:** for each of B resamples, draw multinomial(n_baseline, pooled) and
     multinomial(n_candidate, pooled), normalize, and compute TVD with the existing
     `total_variation_distance`.
   - **Outputs:** null quantiles p50, p95 and p99 using `numpy.quantile(method="linear")`, and
     the Monte Carlo p-value `(1 + #{null_tvd >= observed_tvd - 1e-12}) / (B + 1)`.
   - **RNG:** `numpy.random.Generator(numpy.random.PCG64(seed))`. The seed is derived
     deterministically from `comparison_id` by a documented function: the leading 53 bits
     of its SHA-256 digest, so the seed is an exact JSON number for float64 readers.
2. **Domain model.** A `SamplingFloor` model stored at `DistributionComparison.sampling_floor`.
   It is null whenever the existing comparability gate fails or the distribution comparison is
   unavailable. Every number is a `Metric` with `EvidenceKind.STATISTICAL`, a method and a
   method version. Fields: method, method_version, rng (including the installed numpy
   version), seed, resamples, null quantile metrics, p_value metric and caveats.
3. **Caveats, always emitted:**
   - (a) It tests only whether the two observed samples are consistent with one shared
     distribution at these shot counts. It makes no causal claim.
   - (b) The pooled plug-in estimate cannot resample outcomes never observed, so the floor is
     slightly underestimated for sparse distributions.
   - (c) It assumes shots within each run are independent and identically distributed. Drift
     within a job on real hardware violates this.
   - (d) No multiple-comparison correction is applied.
4. **Policy and engine version.** `ComparisonPolicy` version becomes `qci.compare.v2` and adds
   `distribution_null_resamples: int = 2000`, with a minimum of 100. `ENGINE_VERSION` becomes
   `qci.compare.engine.2`. Comparisons are not persisted, so no upcast is needed.
5. **Vocabulary.** The status vocabulary is unchanged. Output must never say significant,
   regression, improvement, better, worse, real change, PASS or FAIL. Update `LIMITATIONS` to
   say that TVD now has a sampling floor and that Hellinger distance still has none.
6. **CLI.** The text renderer shows the floor beside TVD.
7. **Dependency.** numpy becomes an explicit dependency in `pyproject.toml`.

**Out of scope:** a Hellinger floor, chi-square tests, thresholds or verdicts, and multiple
registers.

### M1.1 sub-steps

Each sub-step is reviewed and merged separately, in this order.

- **M1.1a, statistics core.** Branch: `feat/m1.1a-sampling-core`.
  - Scope items 1 and 7 only: the pure `qci/compare/sampling.py` module, the
    `comparison_id`-to-seed derivation function, and the explicit numpy dependency.
  - Every acceptance-criterion unit test that exercises the module directly: identical counts,
    strongly different samples, unequal shots, determinism, false-positive calibration and
    power.
  - No domain, policy, compare-service, CLI or renderer changes.
- **M1.1b, wiring.** Branch: `feat/m1.1b-sampling-floor`.
  - Scope items 2–6: the `SamplingFloor` domain model, policy `qci.compare.v2`, the engine
    version bump, `compare_distributions` integration, `LIMITATIONS` and the CLI renderer.
  - The remaining acceptance criteria: byte-identical `--json`, and `sampling_floor` null for
    not-comparable and unavailable comparisons.
  - Updating the `CLAUDE.md` policy-version convention to `qci.compare.v2`.

### M1.1 acceptance criteria

- [x] (M1.1a) Unit tests: identical counts give p-value 1.0 and nonzero null quantiles; strongly
      different large samples give p-value 1/(B+1); unequal shot counts are each resampled at
      their own size; the same inputs give identical output.
- [x] (M1.1a) False-positive calibration test: 200 seeded sample pairs drawn from one known
      distribution, with B=500. The fraction with p < 0.05 lies in [0.01, 0.10].
- [x] (M1.1a) Power test: a known shifted distribution at a stated shot count is detected (p < 0.05)
      in at least 80% of 100 seeded trials.
- [x] (M1.1b) `qci compare --json` is byte-identical across two invocations.
- [x] (M1.1b) Not-comparable and unavailable comparisons have `sampling_floor` null.
- [x] (M1.1a and M1.1b) All gates pass. The architecture test still passes.

## M1.1v: Sampling-floor validation experiment

**Goal:** test the M1.1 statistic against real draws from its own null, then re-score earlier
results. It is an experiment, not a product feature.

### Scope

1. **Location.** A scripts-only directory `experiments/repeated_sampling/` that uses the
   service API, not the CLI, and a separate store (`QCI_HOME=.qci-exp`, gitignored).
2. **Pre-registration.** Predictions are written and committed BEFORE running, in
   `docs/experiments/2026-10-repeated-sampling.md`, section "Pre-registered predictions".
3. **Groups.**
   - Group A: GHZ-star, `fake_sherbrooke`, optimization level 2, transpiler seed 7, simulator
     seeds 1–10, 1000 shots.
   - Group B: identical except transpiler seed 0.
4. **Analyses.**
   - All 45 within-group pairwise TVDs per group, against their sampling floors.
   - All 100 between-group pairs.
   - A re-score of the earlier compilation sweep (transpiler seeds 0–29, optimization levels
     1–3, fixed simulator seed), regenerated deterministically.
5. **Report.** It states results against the predictions and makes no claim about real
   hardware.

### M1.1v acceptance criteria

- [x] The predictions commit precedes the results commit.
- [x] The report includes raw tables plus the exact commands and seeds.
- [x] No `src/` changes.

## M1.1c: Shared-seed guard

**Goal:** stop reporting a sampling floor when its independence assumption is known to fail.
M1.1v found that runs sharing a simulator seed produce correlated samples, so the floor gives
misleadingly high p-values for them (0.62–0.99 for different compilations; see
`docs/experiments/2026-10-repeated-sampling.md`, "Findings beyond the marked predictions").
Branch: `feat/m1.1c-shared-seed-guard`.

### Scope

1. **Guard.** When both runs executed on simulator backends and both have the same non-null
   `seed_simulator`, the distribution comparison does not compute the sampling floor.
   `sampling_floor` is null, and a new field `sampling_floor_unavailable_reason` states that
   the two samples were drawn with the same simulator seed, so they are not independent, and
   the floor assumes independent samples. This applies whether or not the compiled circuits
   differ.
2. **Unaffected runs.** Runs with different seeds, or where either seed is null (unseeded),
   are unaffected.
3. **Policy and engine version.** `ComparisonPolicy` version becomes `qci.compare.v3` and adds
   `sampling_floor_requires_distinct_simulator_seeds: bool = True`. Bump `ENGINE_VERSION`.
   Update the `CLAUDE.md` policy-version convention.
4. **Limitations and CLI.** `LIMITATIONS` gains one line on this rule. The text renderer
   shows the unavailable reason where the floor would appear.
5. **Reason scope.** `sampling_floor_unavailable_reason` is null whenever the floor is
   computed, and also when the comparability gate failed, because those reasons are already
   reported elsewhere.

### M1.1c acceptance criteria

- [x] Shared seed, different circuits: `sampling_floor` null, reason set.
- [x] Shared seed, identical circuits: status unchanged, `sampling_floor` null, reason set.
- [x] Different seeds: floor present.
- [x] Both unseeded: floor present.
- [x] One seeded and one unseeded: floor present.
- [x] With `sampling_floor_requires_distinct_simulator_seeds=False`, a shared-seed simulator
      pair gets a computed floor and no unavailable reason.
- [x] Equal non-null `seed_simulator` values where the backends are not both simulators: floor
      present.
- [x] `qci compare --json` is byte-identical across two invocations.
- [x] All gates pass.

## M1.1v-addendum: Compilation sweep with distinct simulator seeds

**Goal:** answer the question M1.1v's sweep re-score could not: are the output differences
between compilations larger than sampling alone produces? M1.1v's re-score was invalid
because every sweep run shared simulator seed 7 (see
`docs/experiments/2026-10-repeated-sampling.md`, "Findings beyond the marked predictions").
This reruns the sweep with a distinct simulator seed per run. It is an experiment, not a
product feature. Branch: `exp/m1.1v-addendum-sweep`.

### Design

1. **Runs.** GHZ-star, `fake_sherbrooke`, 1000 shots, transpiler seeds 0–29 at optimization
   levels 1, 2 and 3 (90 runs). Simulator seed = 1000 + 100 × level + transpiler seed, so
   every run has a distinct simulator seed.
2. **Store and scripts.** Scripts under `experiments/repeated_sampling/` use `RunService` and
   `CompareService`, not the CLI, and write to a fresh store `QCI_HOME=.qci-exp-addendum`
   (gitignored). The run script refuses to run if the working tree is dirty.
3. **Comparisons.** Each run is compared against the transpiler-seed-0 run of its level
   (29 pairs per level, 87 in total). Pairs with identical transpiled circuits (same
   transpiled qasm3 hash) are flagged.
4. **GHZ population.** P(00000) + P(11111) per run, with binomial standard error, computed in
   the experiment script only.
5. **Order.** Plan, scripts and pre-registered predictions are committed before any run is
   generated. Results and discussion are appended to the existing experiment document in a
   section "Addendum: sweep with distinct simulator seeds".

### M1.1v-addendum acceptance criteria

- [x] Predictions are committed before any run is generated.
- [x] All runs record git provenance with `dirty=false`.
- [x] Results are appended, with each prediction marked matched, not matched or inconclusive.
- [x] No `src/` changes.
- [x] All gates pass.

## M1.2: Compare-time observables (DONE)

**Goal:** workload-specific figures of merit with uncertainty, without a run schema change.

### Scope

1. **Observable spec** (domain, provider-neutral):
   - name (identifier);
   - kind `bitstring_set_probability`;
   - bitstrings (unique, sorted);
   - register (optional; defaults to the single register). Implemented as
     `classical_register`, because a field named `register` shadows `ABCMeta.register` on
     pydantic models;
   - bit_order `provider_counts_key`.

   The bitstrings must match provider counts keys verbatim. For Qiskit, classical bit 0 is the
   rightmost character. Document this.
2. **Per side:** k, n, the estimate k/n (`CALCULATED`), and a Wilson 95% score interval with
   z = 1.959963984540054 (`STATISTICAL`).
3. **Difference** (candidate minus baseline): a point estimate plus a Newcombe hybrid score
   interval built from the two Wilson intervals (`STATISTICAL`):
   ```
   lower = d - sqrt((p_c - l_c)^2 + (u_b - p_b)^2)
   upper = d + sqrt((u_c - p_c)^2 + (p_b - l_b)^2)
   ```
   where d = p_c - p_b, and (l, u) are the Wilson bounds.
4. **Gate and input rules.** Observables reuse the distribution comparability gate. If the gate
   fails, each observable is `not_comparable` with the same reasons. Bitstrings of the wrong
   width, or containing characters other than 0 and 1, are rejected at input. A bitstring never
   observed counts as 0.
5. **CLI:** `qci compare A B --observable NAME=BITS[,BITS...]`, repeatable.
6. **Identity.** Requested observables are part of the comparison request. Their canonical hash
   is included in the `comparison_id` derivation. Bump `ENGINE_VERSION`.
7. **Statistics on counts, not bitstrings.** The Wilson and Newcombe functions take integer
   arguments (k, n) and know nothing about bitstrings. Converting bitstring counts to (k, n) is
   a separate function. Rationale: a future logical-error-rate observable is also k failures in
   n trials and must reuse the same tested statistics (ADR 0006).
8. **Shared-seed rule.** When the shared-seed guard applies (same rule and policy flag as the
   TVD sampling floor), each run's estimate and Wilson interval are still reported, but the
   Newcombe difference interval is not computed; `difference_unavailable_reason` states why.
   The point difference (calculated) is still reported, as TVD is when the floor is withheld.

**Out of scope:** storing observables in the run record (needs schema v2; tracked as D18), and
parity and expectation-value observables.

### M1.2 acceptance criteria

- [x] Wilson checks: k=5, n=10 gives about [0.2366, 0.7634]; k=0, n=10 gives an upper bound
      of about 0.2775. Both are verified independently in the test.
- [x] Seeded coverage test: the Wilson interval covers the true p in 93–97% of 2000 trials at
      p=0.9, n=1000. The Newcombe interval covers the true difference in at least 93% of 2000
      trials.
- [x] Different observable requests produce different `comparison_id`s. The same request
      produces an identical ID.
- [x] The Wilson and Newcombe functions accept only integer (k, n) arguments and are tested
      without any bitstring input. The bitstring-counts-to-(k, n) conversion is a separate
      function with its own tests.
- [x] Example in docs: `qci compare A B --observable ghz=00000,11111`.
- [x] A shared-seed simulator pair has per-run estimates and Wilson intervals, no Newcombe
      difference interval, and `difference_unavailable_reason` set.
- [x] With `sampling_floor_requires_distinct_simulator_seeds=False`, the same pair gets a
      Newcombe difference interval and no unavailable reason.
- [x] All gates pass.

## M1.3: Read-only live calibration snapshots (DONE)

**Goal:** real drift evidence for a fixed footprint at zero QPU cost. No hardware execution.

Sub-steps, each reviewed separately:

- **M1.3a: design and ADR 0005 only, no code (DONE: ADR 0005 accepted).** ADR number 0005
  is reserved for this step; ADR 0006 was written earlier (2026-10) and is intentionally out
  of numeric order. Resolve:
  - snapshot storage: an insert-only standalone snapshot table, deduplicated by content hash,
    separate from runs;
  - the command surface;
  - credential handling: an IBM saved account, with tokens never stored, logged or put in
    tests;
  - whether historical calibration by datetime is supported by the INSTALLED
    qiskit-ibm-runtime, verified by reading the installed package source, not from memory;
  - how real-device calibration payloads differ from fakes;
  - snapshot storage designed as generic time-stamped measurements (adapter-defined resource
    identifier, parameter, value, unit and timestamp), with the raw provider payload kept
    alongside. The ADR must show how a non-qubit resource, such as a neutral-atom site or a
    logical error-correction patch, would be stored without a schema change (ADR 0006).
- **M1.3b: capture and storage (DONE),** with offline tests on sanitized recorded fixtures.
- **M1.3c: footprint-scoped snapshot-to-snapshot comparison (DONE),** reusing the existing hardware
  comparison logic. Existing compare outputs stay unchanged. Live capture is run manually by
  the user.

**Acceptance:** defined in ADR 0005, approved on 2026-10-09 with amendments, and copied here.
Two M1.3c criteria (error parameters equal to 1, and re-measured versus not re-measured
parameters) were added at the M1.3b review on 2026-10-10. At the start of M1.3c the error-type
parameters became an explicit list, and the re-measured distinction was limited to snapshot
comparison (D23).

M1.3a findings that shape these criteria: the installed qiskit-ibm-runtime 0.50.0 forwards a
`datetime` to the server, but its own docstrings say this is not implemented, so capture is
forward-only. QCI always passes `name=` to `QiskitRuntimeService`, so only a saved account is
used, never environment variables.

### M1.3b acceptance criteria (approved)

- [x] `qci/domain/snapshot.py` defines `Measurement` and `CalibrationSnapshot` as in ADR 0005
      section 2: frozen, `extra="forbid"`, with no provider SDK import (the architecture test
      covers the module).
- [x] `CalibrationSource` port in `qci/core/ports.py`. `SqliteSnapshotRepository` with the
      three tables in ADR 0005 section 1 and `snapshot_db_schema = 1`. It has `save`, `get`,
      `get_by_hash`, `list` and `measurements`, and no update or delete method. A test
      asserts that the class has no attribute named `update*` or `delete*`.
- [x] An existing M0/M1 database opens unchanged. The `runs` table and `DB_SCHEMA_VERSION`
      are untouched, and the snapshot tables are created beside them.
- [x] Capturing identical content twice creates one snapshot and two capture rows. Changed
      content creates a second snapshot. Content hashes do not depend on the local timezone:
      a test captures the same stub payload under two `TZ` settings and gets one snapshot.
- [x] Measurements: one row per reported (resource, parameter). A non-finite or complex value
      is stored with both value columns null. An unreported parameter has no row. No
      unavailable value is stored as 0.
- [x] A test stores rows with `resource_kind` values `site` and `logical_patch` through the
      repository, reads them back unchanged, and runs no migration.
- [x] `qci snapshot capture --backend NAME [--account ACCOUNT]` constructs the client only as
      `QiskitRuntimeService(name=ACCOUNT)`. A test asserts the exact keyword arguments
      through the injected factory. It rejects `fake_*` names and simulators with exit code 2,
      and on any error persists nothing and exits 1.
- [x] `qci snapshots`, `qci snapshot show ID [--json]` and
      `qci snapshot export ID --fixture PATH` work offline. `--json` output
      validates as `CalibrationSnapshot`.
- [x] `redact_payload` and the six sanitization tests in ADR 0005 section 5 exist and pass.
      `sanitize_error_message` redacts CRNs, bearer tokens and JWTs.
- [x] One real sanitized capture is committed under `tests/fixtures/snapshots/` as plain
      JSON with sorted keys and 2-space indentation, not gzip, checked by
      `test_fixture_is_plain_sorted_json`. A test shows the reader and the measurement rows
      agree on every selected value.
- [x] Manual live verification includes the single historical attempt in ADR 0005's Findings,
      `properties(datetime=...)` for 24 hours earlier. The result (honored, ignored, raises or
      inconclusive), the backend and the date are recorded in ADR 0005's Findings. Capture
      stays forward-only regardless.
- [x] No test constructs `QiskitRuntimeService`, enforced by a guard. No test opens a
      network connection.
- [x] `docs/architecture.md` and `docs/data-model.md` describe the snapshot store, and README
      documents the capture command and the saved-account prerequisite.
- [x] All gates pass.

### M1.3c acceptance criteria (approved)

- [x] The first commit adds golden compare JSON for every `compare_hardware` exit listed in
      ADR 0005 section 7 and passes on unmodified `src/`.
- [x] The second commit extracts `compare_calibration` and changes no golden file. Its golden
      test, and all existing compare tests, pass unchanged. `ComparisonPolicy.version`
      stays `qci.compare.v3` and `ENGINE_VERSION` stays `qci.compare.engine.4`.
- [x] `qci snapshot compare BASE CAND --footprint-run RUN
      [--allow-footprint-backend-mismatch] [--json]` compares only the
      calibration of the run's physical footprint, using `IbmPropertiesCalibrationReader`
      unchanged.
- [x] Snapshots from different providers or backends give `not_comparable` with a reason, and
      no parameter comparisons.
- [x] `compare_calibration` takes `require_matching_units`, defaulting to `False`.
      `compare_hardware` does not pass it, and the golden files are unchanged. The snapshot
      path passes `True`.
- [x] In the snapshot path, a parameter whose unit differs between the captures, including
      `None` against a unit, has `status="not_comparable"`, both raw values, `delta=None` and
      a reason in `HardwareComparison.reason` naming the resource, the parameter and both
      units. No unit is converted. With no other `changed` parameter, the status is
      `partially_comparable` and `relevant_hardware_changed` is null.
- [x] A test feeds the same unit mismatch through run comparison and gets the current
      behavior: no `not_comparable` parameter and output identical to before.
- [x] A footprint run whose backend name differs from the snapshots' gives `not_comparable`,
      with a reason naming both backends, unless `--allow-footprint-backend-mismatch` is set.
- [x] With the flag, the output always has a note naming both backends. If any footprint
      resource is missing from either snapshot, the result is `not_comparable`, with a reason
      listing every missing resource, and no parameter comparisons. Tests cover a qubit at or
      above `n_qubits`, a two-qubit gate on an ordered pair not in its `coupling_map`, and a
      `measure` on a present qubit (present).
- [x] Without a backend mismatch, no presence check runs, and a footprint qubit outside a
      snapshot's range is unavailable, as now.
- [x] On the committed real fixture against a synthetic second snapshot derived from it:
      a changed footprint value gives `changed`, with delta = candidate minus baseline; a
      change outside the footprint sets only `global_snapshot_changed`; a removed parameter or
      a gate name absent from the payload gives `unavailable` and
      `relevant_hardware_changed = null`, never 0.
- [x] Identical snapshots (same content hash) give `unchanged` and
      `global_snapshot_changed = false`.
- [x] For the footprint's resources, the output lists every error-type parameter whose value
      is exactly 1, stated as the provider's value with no interpretation. Error-type
      parameters are an explicit, documented list in the IBM adapter: `gate_error`,
      `readout_error` and `init_error`. Names are never matched by substring, and an unlisted
      parameter is never listed.
- [x] In snapshot comparison, when a parameter's value is unchanged between the two snapshots,
      the output distinguishes "re-measured, same value" (its measurement date changed) from
      "not re-measured" (same measurement date), and never presents the second as evidence of
      stability. Run comparison output is unchanged (D23).
- [x] `--json` output is byte-identical across repeated invocations. The comparison is never
      persisted: the database bytes are unchanged after the command.
- [x] Rendered and JSON output contain none of the rule 8 words.
- [x] Docs updated, all gates pass, and the live capture is run manually by the user. No
      test performs one. (Live check by the user on 2026-10-10: two `ibm_fez` captures
      compared over a seeded GHZ-star footprint compiled for `fake_fez`; findings in ADR 0005,
      section 6.)

## M1.4: Stale-noise check (DONE)

**Goal:** show, for one stored fake-backend run, how the calibration frozen into that fake
backend differs from a live snapshot of the corresponding real device, scoped to the run's
physical footprint. It reports differences and measurement ages only. It does not say whether
the fake's noise model is adequate for the workload.

Scope sketch (designed in ADR 0007):

- Inputs: one stored run on a fake backend and one stored live snapshot. Read-only, offline,
  never persisted.
- The fake-to-real device correspondence is explicit and documented. Device names are never
  guessed.
- Direction: fake (baseline) to live (candidate). Deltas are live minus fake.
- Measurement dates on both sides, side by side, and their differences as calculated values.
- Kind differences (a resource or parameter on one side only, unit differences, error-type
  values equal to 1) are each reported explicitly.

Sub-steps, each reviewed separately:

- **M1.4a: design and [ADR 0007](docs/adr/0007-stale-noise-check.md) only, no code (DONE:
  ADR 0007 accepted 2026-10-16 with amendments).** Branch `docs/m1.4a-stale-noise-design`.
- **M1.4b: implementation (DONE, branch `feat/m1.4b-compare-run`),** with offline tests on
  the committed `ibm_fez` fixture and fake backends.
- **M1.4c: live check by the user (DONE, 2026-10-16),** on their own store, recorded in
  ADR 0007 Findings ("Live check (M1.4c)"). All M1.4c criteria in ADR 0007 section 9 are
  ticked.

### M1.4b acceptance criteria (approved 2026-10-16 with amendments; ADR 0007, section 9)

- [x] `FAKE_DEVICE_SOURCES` in `adapters/qiskit_ibm/calibration.py` is an explicit mapping
      with exactly three entries: `fake_fez -> ibm_fez`, `fake_kingston -> ibm_kingston` and
      `fake_marrakesh -> ibm_marrakesh`. Each entry has its own test, which instantiates the
      installed fake and asserts that its properties payload's `backend_name` equals the
      mapped device. A test asserts that the mapping has exactly these keys. No code derives a
      device name from a fake name.
- [x] `qci snapshot compare-run RUN_ID SNAPSHOT_ID [--json]` opens both repositories
      read-only. The database bytes are unchanged after the command, and the existing guard
      shows that no IBM client is constructed. An unknown run or snapshot ID exits 1.
- [x] Each exit in ADR 0007 section 6 has a test that asserts its status and its reason,
      and that no parameter comparisons are produced: no backend snapshot (`unavailable`);
      run snapshot source not `static_fake` (`not_comparable`); snapshot source not
      `live_calibration` (`not_comparable`); provider differs (`not_comparable`); fake not in
      the mapping (`not_comparable`, naming the fake and saying that no device name is
      derived from it); snapshot backend differs from the mapped device (`not_comparable`,
      naming both); the run's recorded properties `backend_name` missing or different from
      the mapped device (`not_comparable`, naming both); footprint not available
      (`unavailable`, or `not_comparable` when dynamic); footprint resources missing from
      either side (`not_comparable`, listing each one per side).
- [x] The calibration comparison is `compare_calibration` with `require_matching_units=True`,
      with the run's stored `BackendSnapshot` as baseline and the live snapshot's
      `BackendSnapshot` view as candidate, and the same footprint on both sides.
      `compare_calibration`, `compare_hardware`, `compare_snapshots`, `missing_resources`,
      `error_values_at_one`, the golden files, `ComparisonPolicy.version` (`qci.compare.v3`)
      and `ENGINE_VERSION` are unchanged, and all existing compare tests pass unmodified.
- [x] On a `fake_fez` run built in the test session and the committed `ibm_fez` fixture:
      `init_error` on each footprint qubit appears in `parameters_on_one_side` with
      `side="candidate"`, has `status="unavailable"` and a null baseline value, never 0.
      `side` names the side that reports the parameter: a synthetic removal from the live
      side appears with `side="baseline"`, and a removal from the fake side with
      `side="candidate"`. A synthetic unrepresentable value is `unavailable` and is not in
      `parameters_on_one_side`. (Wording corrected at M1.4c to match the implementation.)
- [x] A synthetic unit change, including `None` against a unit, gives `not_comparable`, both
      raw values, `delta=None`, the reason naming both units, and one `unit_differences`
      entry with both units. No unit is converted.
- [x] Error-type values of exactly 1 are listed per side with the existing
      `ERROR_PARAMETERS` and `error_values_at_one`. A test plants one on each side, and an
      unlisted parameter with value 1 is not listed.
- [x] `measurement_dates` has one entry per compared parameter, with both provider dates as
      given and `live_minus_fake` as a calculated `Metric` in seconds, null when either date
      is missing, never 0. `live_minus_fake_min`, `live_minus_fake_max` and
      `calibrated_at_difference` are calculated `Metric`s, or null. A test shows that
      changing the run's `backend_snapshot.captured_at` changes no date, difference or
      status in the output.
- [x] The output has no device-wide gate-set, parameter-set or qubit-count fields; only the
      footprint is compared.
- [x] The output carries both backend versions, the recorded device and its version, the
      run's `qiskit-ibm-runtime` version, `device_mapping`, and exactly the limitations in
      ADR 0007 section 7, including: "This compares calibration data: the values the fake
      backend was built from and the live device's reported values. It does not compare the
      noise model a simulator constructs from that data; a simulator may use only some of
      these parameters, in its own way."
- [x] The text renderer shows the unit on every value line (D26, for this command).
- [x] `run_snapshot_comparison_id` is deterministic, lists are sorted as in ADR 0007
      section 6, and `--json` output is byte-identical across two invocations.
- [x] Rendered and JSON output contain none of the rule 8 words, nor `significan`,
      `verdict`, `caus`, `degrad`, `stale`, `outdated`, `accurate`, `realistic` or
      `adequate`, checked by a test.
- [x] `docs/architecture.md`, `docs/data-model.md` and README describe the command, and all
      gates pass.

## M1.5: Historical backfill (DONE)

**Goal:** calibration history from before the first capture, if the provider honors
historical lookups. Resolves D21 first, then captures past calibrations. Feeds research
hypothesis H2 and D27.

Designed in [ADR 0008](docs/adr/0008-historical-backfill.md), accepted 2026-10-16 with
amendments to the M1.5b protocol. Sub-steps, each reviewed separately:

- **M1.5a: design, ADR 0008 and `scripts/verify_historical_calibration.py` (DONE: ADR 0008
  accepted 2026-10-16 with amendments).** Branch `docs/m1.5a-historical-backfill-design`.
- **M1.5b: verification of D21, run by the user (DONE, 2026-10-18; ADR 0008 Findings).**
  Protocol `qci.d21.verify.3` in ADR 0008 section 2: `ibm_fez`, `ibm_kingston` and
  `ibm_marrakesh` at 1, 7, 30, 90, 180 and 365 days back with one repeated request, plus a
  ground-truth cross-check against the stored live snapshots. All 18 offsets `honored`,
  repeats identical, 5 `match` and 1 `different_document:lag_consistent`; proceed for all
  three devices. The terms-of-service check was moved to a gate before M1.5c. No code.
- **M1.5c: `qci snapshot backfill` (DONE, 2026-10-18; ADR 0008 Findings).** Branch
  `feat/m1.5c-historical-backfill`. Terms finding recorded 2026-10-18: personal, local
  research use only (D29). Manual live check on `ibm_fez`: 51 lookups of 47 distinct
  documents, store changed only by backfill additions, and both documents fetched by M1.5b
  and the backfill have identical properties hashes.
  M1.5b supports it for all three devices, each with a depth cap of 365 days. Backfilled
  history is documents by stamp time, not what a user would have seen at a given time
  (publication lag observed: at least 5 min 33 s).
- **M1.5d: research experiment on D27 and the calibration side of H2 (DONE, 2026-10-19;
  results and discussion in the design file, branch `docs/m1.5d-results`; ADR 0008 section 8
  Findings).** P1, P2 and P4 supported, P3 not supported. Exploratory observations, labeled
  as not pre-registered, inform D22, D24, D25 and D27.
  Predictions P1-P4 are pre-registered in ADR 0008 section 8; the analysis script is committed
  before any backfilled value is analyzed. The design must choose the sampling grid and window
  explicitly, with an estimate of storage size, before any larger backfill: `ibm_fez`
  documents were stamped about every 46 to 78 minutes (interquartile range over 3 days), so a
  daily grid samples about one document in 23, and each document took about 2.1 MB in the
  store (ADR 0008 Findings).
  **Design (accepted 2026-10-18, branch `docs/m1.5d-experiment-design`):**
  [docs/experiments/2026-10-calibration-history.md](docs/experiments/2026-10-calibration-history.md).
  It defines a dense set for D27, P1 and P2 (hourly, the 7 days ending at the collection date
  `D`, 169 grid times per device) and a sparse set for P3 and the calibration side of H2
  (every 120 hours over 365 days, 73 grid times per device, so that the grid time 30 days
  before the newest is on the grid) on `ibm_fez`, `ibm_kingston` and `ibm_marrakesh`. Upper
  bound: 795 requests in 9 invocations and 1.67 GB added. The design also gives the exact
  statistics, the marking rules for P1-P4 (thresholds unchanged), the integrity notes
  (including the use of the 51 existing `ibm_fez` lookups) and the backfill commands.
  ADR 0008 section 8 records a dated design clarification (2026-10-18, before collection):
  "across distinct documents" in P1 and P2 is over distinct measurements; thresholds
  unchanged. Remaining M1.5d parts, each a separate approved step: (1) the analysis script
  under `experiments/calibration_history/` (DONE, branch `exp/m1.5d-analysis`), committed
  with offline tests on synthetic stores before any data set is collected or read; the design
  records a dated clarification (2026-10-18): a reading needs no unit, since IBM reports an
  empty unit for dimensionless parameters; (2) collection by the user with the design's
  commands (DONE, 2026-10-19); (3) one analysis run from a clean tree, with the aggregate
  results and marks recorded in the design file (DONE, 2026-10-19).

**Decision rule after M1.5b** (ADR 0008 section 1): per device, the verified depth is the
largest offset that is `honored` (at or before the requested time, different from the
current document, within 48 hours before the requested time, and no newer than any less
distant request's result), with every smaller offset `honored` or
`inconclusive:no_newer_document`. `honored_distant` does not count. Proceed for devices with
a verified depth of at least 30 days, an identical repeat, and no `raises` or `non_monotonic`
outcome; narrow to devices with at least 7 but under 30 days; stop when no device qualifies
or the terms do not permit the planned use. In the cross-check, `match` and
`different_document:lag_consistent` (stored stamp < returned stamp <= capture time) do not
disqualify; `different_document:inconsistent` does. Any `lag_consistent` result means
backfilled history for that device is documents by stamp time, not what a user would have
seen at a given time, and the ADR and M1.5c's docs must say so. Stopping is a valid
outcome: D21 is then resolved as not supported for QCI's use and history stays forward-only.

The M1.5b commands, run in zsh from the repository root:

```bash
mkdir -p ~/qci-m15b
shasum -a 256 ~/.qci-live/qci.db
PYTHONPATH=src .venv/bin/python scripts/verify_historical_calibration.py --account default-ibm-quantum-platform --store "$HOME/.qci-live/qci.db" --pause 5 | tee ~/qci-m15b/d21.txt
shasum -a 256 ~/.qci-live/qci.db
```

### M1.5b acceptance criteria (approved 2026-10-16, amended 2026-10-18; ADR 0008, section 8)

- [x] The user runs the commands in ADR 0008 section 2 (protocol `qci.d21.verify.3`) on the
      three devices. The full output is recorded verbatim in ADR 0008 Findings ("D21
      verification (M1.5b)"), with the anchor time.
- [x] Those Findings record, per device: each offset's outcome, the returned `last_update_date`,
      whether the repeat is identical, any `honored_distant` or `non_monotonic` outcome, and the
      verified depth.
- [x] Those Findings record every cross-check outcome with `L`, `R` and `T`, and classify each
      `different_document` as `lag_consistent` or `inconsistent`. Any
      `different_document:inconsistent` disqualifies its device. If any
      `different_document:lag_consistent` occurs on a qualifying device, Findings state that
      backfilled history for that device is documents by stamp time, not what a user would have
      seen at a given time.
- [x] The store hash is identical in the script's `store_sha256_before` and `store_sha256_after`
      lines and in both `shasum` lines.
- [x] If the script stopped at a too-many-requests response, that is recorded, and the run is
      not repeated before the terms check. (It did not occur.)
- [x] The terms-of-service finding completes ADR 0008 section 6. Moved by the user on
      2026-10-18 to a gate before M1.5c, and recorded on 2026-10-18: personal, local research
      use only; redistribution and commercial use stay open as D29.
- [x] The decision rule in ADR 0008 section 1 is applied and its result (proceed, narrow or
      stop, per device) is recorded. `PLAN.md` is updated to match: on stop, D21 is resolved,
      M1.5c is removed and M1.5d is marked for redesign or dropped.
- [x] No QCI code changes in M1.5b.

### M1.5c acceptance criteria (approved 2026-10-16, amended 2026-10-18; all met 2026-10-18)

- [x] `SnapshotSource.HISTORICAL_LOOKUP`, `SnapshotCapture.method` and
      `SnapshotCapture.requested_before` exist as in ADR 0008 section 3, with the validator. The
      committed `ibm_fez` fixture validates unchanged.
- [x] `snapshot_db_schema = 2` with the `snapshot_lookups` table. A test opens a version 1 store
      read-only (every capture reads as `live_capture`, nothing is written) and for writing (the
      table is created, the version becomes 2, and every existing row is byte-identical). A
      version 1 table set and a version 2 table set are both accepted; any other partial set is
      `DamagedStoreError`.
- [x] The content hash formula is unchanged. Two grid times returning one document give one
      snapshot and two lookup captures. `requested_before` is not in `capture_options`.
- [x] A lookup stores `configuration: null`. A test asserts that the client's `configuration()`
      is not stored for a lookup.
- [x] Requested times are aware UTC datetimes with a zero offset. A stub test asserts the exact
      `datetime` keyword the client receives under two `TZ` settings.
- [x] A returned `last_update_date` that is missing or after `requested_before` stores nothing
      for that request and stops with exit 1, naming the device and both times.
- [x] The grid is as in ADR 0008 section 5 (UTC midnights, newest first, `--step-hours` minimum
      1), and `--days` above the device's verified depth, or a device with no verified depth,
      exits 2 with nothing requested.
- [x] The first too-many-requests response (HTTP 429, or IBM error code 1202 in the exception
      chain) stops the invocation with exit 1, with nothing retried by QCI and everything stored
      before it kept. A stub test raises it on the third request and asserts two stored lookups
      and three requests.
- [x] `--max-requests` defaults to 30 and is capped at 100. `--pause` defaults to 10 and has a
      minimum of 2, unless the ADR 0008 section 6 finding sets other values. A stub test counts
      the requests and the pauses.
- [x] Re-running after a stub error resumes: grid times already stored are skipped without a
      request, and the run completes the rest.
- [x] `fake_*` names and simulators exit 2. The store is checked before any request. The client
      is constructed only as `QiskitRuntimeService(name=ACCOUNT)`, asserted through the injected
      factory. No test constructs the real client or opens a connection.
- [x] `qci snapshot show` prints the source and, for each lookup capture, its
      `requested_before`. `qci snapshots` output for existing stores is unchanged.
- [x] `qci compare`, `qci snapshot compare` and `qci snapshot compare-run` output is unchanged
      for existing inputs, and the golden files are unchanged.
- [x] `docs/architecture.md`, `docs/data-model.md`, README and `CLAUDE.md` describe the command
      and the provenance. Where M1.5b recorded `different_document:lag_consistent` for a device,
      they and `qci snapshot backfill --help` state that its backfilled history is documents by
      stamp time, not what a user would have seen at a given time. All gates pass, and the
      neutral-wording check has no unexplained hit.
- [x] Manual live check by the user: one small backfill (for example `--days 3`) on one
      qualifying device, recorded in ADR 0008 Findings, with the store hash changing only
      through the backfill. (2026-10-18, `ibm_fez`.)

## R1: Release 1, packaging and first-run usability (DONE 2026-12-29)

**Goal:** a new user installs Qivot from PyPI with one command, runs and compares two
simulations offline within about five minutes, and optionally compares a run with live
calibration. Packaging, store location and presentation only: comparison rules, record
schemas and JSON output are unchanged.

Designed in [ADR 0009](docs/adr/0009-packaging-and-first-run.md), accepted 2026-10-20 with
the user's answers to six review questions. Its sections resolve (names as renamed by
[ADR 0010](docs/adr/0010-rename-to-qivot.md); ADR 0009 says `bloq-qci`, `qci` and `QCI_HOME`):

1. **Distribution:** PyPI name `qivot`, import name `qivot`, command `qivot`, version `0.1.0`
   single-sourced from `qivot.__version__`. Apache-2.0 with `LICENSE`, `NOTICE` ("Copyright
   2026 The Qivot Authors", the commit authors in the git history; see `AUTHORS`) and PEP 639
   metadata. `LICENSE` and `NOTICE` are on `main` (PR #5, 2026-10-20), and `toorha` and
   `dhruvhptl` recorded their agreement as comments on PR #5 on 2026-10-20, so the NOTICE
   needs no `site/` exclusion and the licensing gate is met. Future
   contributions use the Developer Certificate of Origin (`Signed-off-by:`), documented in
   `CONTRIBUTING.md` and `CLAUDE.md`. No project URLs while the repository is private. Python 3.12 or later, tested on 3.12 and 3.13.
   Wheel and sdist contents are explicit allow-lists that exclude `tests/` (including the
   `ibm_fez` fixture), `experiments/`, `docs/`, `site/`, `examples/` and `scripts/`, enforced
   by an archive test that also scans for IBM payloads (D29).
2. **Extras:** a core install without provider SDKs, which can list, show and compare
   stored runs and snapshots; an `ibm` extra (`qiskit`, `qiskit-ibm-runtime` capped below
   0.51 for 0.1.0, `qiskit-aer`) for `run`, `snapshot capture`, `snapshot backfill` and
   `snapshot export`, which exit 2 without it. Non-editable installs are the documented user
   path, which avoids the macOS hidden `.pth` problem.
3. **Store:** per user (`~/Library/Application Support/qivot` on macOS, `%LOCALAPPDATA%\qivot` on
   Windows, `$XDG_DATA_HOME/qivot` or `~/.local/share/qivot` elsewhere), `QIVOT_HOME` still
   overriding, and `qivot where`. An existing `./.qci/qci.db` gets a stderr note with the exact
   `QIVOT_HOME` command; nothing is moved or copied (resolves D5 when accepted).
4. **`qivot doctor`:** Python, package and dependency versions, the `ibm` extra, the saved
   account by name only, and read-only store health (empty, healthy, damaged, other schema
   version). Exit 0 without a problem, 1 with one, 2 for usage.
5. **Selectors:** `ID`, an 8-or-more-character unique `PREFIX`, or
   `[BACKEND:]latest[~N]` (runs in listing order; snapshots by provider stamp, backend
   required). Ambiguity exits 1 with the candidates listed.
6. **Summary-first text:** `qivot compare`, `qivot snapshot compare` and
   `qivot snapshot compare-run` print a summary with key statistics and per-parameter
   calibration magnitudes (absolute and relative deltas, labeled calculated); `--verbose`
   adds today's full text, byte for byte. JSON and golden files are unchanged, guaranteed by
   CLI-level goldens committed before any `src/` change.
7. **Quickstart** for the README (text in the ADR). The README is self-contained for PyPI,
   with no relative links; absolute links wait until the repository's visibility is settled.
   It is written for users (user decision, 2026-10-20): developer material moves to
   `CONTRIBUTING.md` and `docs/`, the landing-page section to `site/README.md`, and the
   IBM-data statement to `tests/fixtures/snapshots/README.md` and `CONTRIBUTING.md`.
8. **Release process:** versioning, `CHANGELOG.md`, build once, TestPyPI before PyPI, and the
   clean-machine test.
9. **Out of scope:** new comparison features, hosted services, any redistribution of IBM data.

Sub-steps, each reviewed separately:

- **R1a: design, ADR 0009 only, no code (DONE: ADR 0009 accepted 2026-10-20).** Branch
  `docs/r1a-packaging-design`.
- **R1b: implementation (DONE 2026-10-20, branch `feat/r1b-packaging`),** with offline
  tests. Commit
  order: CLI-level golden files first, on unmodified `src/` (ADR 0009 section 6); then
  packaging and license; then store location, `qivot where` and `qivot doctor`; then selectors;
  then the summary. Docs that describe `./.qci` or the editable install as the user path
  (`CLAUDE.md`, `AGENTS.md`, `README.md`, `docs/architecture.md`, `docs/data-model.md`) are
  updated in the same step, and `CHANGELOG.md` is created.
- **R1c: clean-machine install test and TestPyPI release (DONE 2026-12-24, except the name
  check; see its criteria),** run by the user (ADR 0009
  section 8), in two parts. Part 1, not gated: the locally built wheel and sdist in fresh
  environments on Python 3.12 and 3.13 with an isolated `HOME`, the quickstart's offline
  steps, and a core-only install. Part 2: the TestPyPI upload and the same steps from
  TestPyPI, gated on the two license agreements (met 2026-10-20, PR #5). D29 does not gate
  TestPyPI: the archive test checks that the packages hold no IBM data. Includes the PyPI
  name checks. Recorded in ADR 0009 Findings.
- **R1d: PyPI release (DONE 2026-12-29),** by the user. Gated on D29(a), publishing the package on PyPI (split
  2026-12-25; the repository stays private until D29(c) is resolved). The licensing gate is met (PR #5, 2026-10-20).
  Uploads the exact files R1c tested (hashes checked) and repeats the offline quickstart from
  PyPI. (User decision, 2026-12-26: the first PyPI release will be 0.2.0 or later, not the
  frozen 0.1.0; R1d uploads the files of that release after their own clean-machine test and
  TestPyPI upload. R1d is still gated on D29(a) and the full name check.)
  (User decision, 2026-12-28, not an answer from IBM: D29(a) no longer gates R1d. The user
  uploaded the 0.2.0 files to PyPI on 2026-12-28; R1d's remaining criteria are below. The
  repository may be public once the IBM fixture is removed from the current files, D29(c).)
  (Recorded 2026-12-28 from the user's report: tag `v0.2.0` is on the release commit and
  PyPI's hashes equal the frozen files'. The full name check record and the quickstart from
  PyPI stay open, so R1 is not done.)

### R1b acceptance criteria (approved 2026-10-20; ADR 0009 section 10)

These criteria are a completed record and keep the names of the time (`bloq-qci`, `qci`,
`QCI_HOME`); ADR 0010 renamed them after R1b.

Commit order and provenance:

- [x] The first R1b commit changes no file under `src/` and adds the CLI-level golden files
      of ADR 0009 section 6 (`--json` and text, for `qci compare` over the runs of the 13
      service-level cases, and for `qci snapshot compare` and `qci snapshot compare-run` over
      their existing test cases on the committed fixture), in `tests/golden/cli/`, compared
      byte for byte. They are green on unmodified `src/`.
- [x] Every R1b commit carries a `Signed-off-by:` line (DCO 1.1).

Distribution and license:

- [x] `pyproject.toml`: name `bloq-qci`; `dynamic = ["version"]` read from
      `src/qci/__init__.py`, where `__version__ = "0.1.0"`; `license = "Apache-2.0"` and
      `license-files = ["LICENSE", "NOTICE"]`; build requirement `hatchling>=1.27`;
      `requires-python = ">=3.12"`; classifiers for Python 3.12 and 3.13 only; no
      `[project.urls]`; core dependencies, and the `ibm` and `dev` extras, exactly as in
      section 2, with `qiskit-ibm-runtime>=0.50,<0.51`.
- [x] `LICENSE` is the unmodified Apache License 2.0 text and `NOTICE` is the two lines in ADR
      0009 section 1 (on `main` since PR #5, 2026-10-20; ADR 0009 Findings). R1b leaves both
      unchanged.
- [x] `AUTHORS` says the QCI Authors are the commit authors in the git history and names no
      one. `tests/fixtures/snapshots/README.md` and `CONTRIBUTING.md` say the IBM data under
      `tests/fixtures/` is not licensed by this project and is provided by IBM under IBM's
      own terms (moved from the README by user decision, 2026-10-20).
- [x] `CONTRIBUTING.md` adopts the Developer Certificate of Origin 1.1, includes its text, and
      asks for `git commit -s`. `CLAUDE.md`'s step workflow requires a `Signed-off-by:` line
      on every commit, including commits made through Claude Code.
- [x] `src/qci/py.typed` exists and is in the wheel.
- [x] `provenance/environment.py` reads the version of the distribution `bloq-qci` and
      records it under the package key `qci`; a test shows the key and a non-null version
      with the package installed.
- [x] `tests/test_distribution_contents.py` builds the sdist and the wheel from that sdist
      with `python -m build --no-isolation` into a temporary directory, and reports every
      member that meets any of the five conditions of ADR 0009 section 1; no member does. The wheel
      and the sdist hold exactly the allow-listed members. A scanner self-test reports a
      synthetic archive holding `ibm_fez.json` under `tests/fixtures/`, and one holding the
      fixture's text inside a `.py` file.
- [x] The build test writes nothing in the working tree (`git status` is clean afterwards).

Extras:

- [x] With an import hook that blocks `qiskit`, `qiskit_ibm_runtime` and `qiskit_aer`, in a
      subprocess over a store prepared in the test session: `qci runs`, `qci show`,
      `qci compare`, `qci snapshots`, `qci snapshot show`, `qci snapshot compare`,
      `qci snapshot compare-run`, `qci where` and `qci doctor` print the same stdout and
      exit with the same code as with the SDKs (for `qci doctor`, every line except the
      `ibm` extra and saved-account lines, which report the extra missing by design); `qci
      run`, `qci snapshot capture`,
      `qci snapshot backfill` and `qci snapshot export` exit 2 with the message in
      section 2, before opening the store or loading a workload, and the store bytes are
      unchanged.
- [x] The extra check lives in `adapters/qiskit_ibm/` and uses `importlib.util.find_spec`
      without importing the SDKs. The architecture test still holds.

Store location:

- [x] The per-user directory is tested for `darwin`, `win32` with and without
      `LOCALAPPDATA`, and another platform with `XDG_DATA_HOME` absolute, relative and unset,
      by patching the platform and environment. `QCI_HOME` overrides it; an empty `QCI_HOME`
      counts as unset.
- [x] Read-only commands on a missing per-user directory create nothing and read an empty
      store. The first write creates the directory, with mode `0o700` on POSIX.
- [x] `qci where` prints exactly the absolute `qci.db` path on stdout, its source and whether
      the file exists on stderr, opens no store, and exits 0.
- [x] The `./.qci` note of ADR 0009 section 3 is printed to stderr exactly when `QCI_HOME` is
      unset and `./.qci/qci.db` is a file in the current directory, by every command that opens
      a store and by `qci where` and `qci doctor`; never for a parent directory. stdout and exit
      codes are identical with and without it. The legacy file's bytes and modification time are
      unchanged after every command.

`qci doctor`:

- [x] Each check of ADR 0009 section 4 has a test for each of its `ok`, `note` and `problem`
      outcomes, with the account lister and the environment injected.
- [x] A stub saved account whose token, instance, URL and channel are sentinel strings: none of
      them appears in stdout or stderr; the account name does. An unparseable account file
      prints only the exception type.
- [x] Store outcomes `empty`, `healthy` (with schema versions and counts), `damaged` and
      `other schema version` are each tested, for runs and snapshots separately; the store
      bytes are unchanged after every case.
- [x] Exit 0 with notes only, exit 1 with any `problem`. No IBM client is constructed and no
      connection is opened (the session guard).

Selectors:

- [x] `qci/core/selectors.py` is a pure function over `(id, backend, sort_key)` lists with no
      provider import and no SQL; the architecture test covers it.
- [x] Every argument listed in ADR 0009 section 5 accepts each form: full ID, unique prefix of 8
      to 25 characters, `latest`, `latest~N`, and `BACKEND:latest[~N]`. For runs, the order is
      `run_id` descending and includes every status. For snapshots, it is `calibrated_at`
      descending, a snapshot without `calibrated_at` is never selected, and `BACKEND:` is
      required.
- [x] Each ambiguity of ADR 0009 section 5 (a prefix with two or more matches, a run sharing its
      millisecond with a neighbor, a snapshot sharing its `calibrated_at` with a neighbor)
      exits 1, selects nothing and lists the candidates, at most 10 and then a count.
- [x] No match exits 1. Each malformed form of ADR 0009 section 5 exits 2.
- [x] A selector echoes `<role>: <selector> -> <ID>` on stderr. For each command, stdout with a
      selector is byte-identical to stdout with the full ID it resolved to.

Summary-first output:

- [x] Default text output of the three commands is the summary of ADR 0009 section 6. `--verbose`
      output is that summary followed by exactly the text golden of the first commit.
- [x] `git diff` from the first R1b commit to the last over `tests/golden/` is empty for every
      JSON file, the 13 service-level ones and the CLI-level ones.
- [x] `--json` and `--json --verbose` print identical bytes for every golden case.
- [x] Magnitudes: for each parameter name and unit, counts compared and changed, median and
      largest absolute delta with unit, median and largest relative delta, each largest one
      naming its resource. Tests cover a baseline of exactly 0 (left out of relative figures,
      counted as "baseline 0", no infinite value) and `unavailable` and `not_comparable`
      parameters (counted, never entered as 0).
- [x] Each figure is a `Metric` with `EvidenceKind.CALCULATED`, method
      `qci.summary.magnitude`, version 1, built in `qci/compare/summary.py` from the existing
      models. `ComparisonPolicy.version` (`qci.compare.v3`) and `ENGINE_VERSION` are
      unchanged.
- [x] The existing neutral-wording tests of the three commands cover the default summary,
      with the M1.4b word list.

Docs:

- [x] README is self-contained as in ADR 0009 section 7, written for users in the order of
      section 7: the quickstart verbatim, the essential explanations inline, a "License and
      contributing" section pointing to `CONTRIBUTING.md` (which has the editable install),
      and no relative link (checked by a test). A test runs the quickstart's offline commands,
      extracted from `README.md`, in a temporary store. Developer material is in
      `CONTRIBUTING.md` or `docs/`, and the landing-page section in `site/README.md`. The
      README has no hit in the neutral-wording check, over the whole file.
- [x] `CLAUDE.md`, `AGENTS.md`, `docs/architecture.md` and `docs/data-model.md` describe the
      per-user store, `QCI_HOME`, the extras, `qci where`, `qci doctor`, selectors, the
      summary and `--verbose`, and the exit-code rows for the extra check, `qci doctor`,
      selectors and `qci where`. `CHANGELOG.md` exists with an `Unreleased` section describing
      R1. `PLAN.md` marks D5 resolved.
- [x] All gates are clean, and every neutral-wording hit is justified.

### R1c acceptance criteria (approved 2026-10-20, split 2026-10-20; ADR 0009 section 10; run by the user)

Part 1, local clean-machine test (no gate):

- [ ] Immediately before the first upload (part 2): the name `qivot` is unclaimed on PyPI and
      TestPyPI, and a search of PyPI for distributions shipping a top-level `qivot` package is
      recorded. (`qivot` returned 404 on PyPI on 2026-12-24, as checked by the user: no project
      existed then. ADR 0010.) Not met: shortly before the TestPyPI upload, at about 23:30 EST
      on 2026-12-24, PyPI returned 404 for `qivot` (checked by the user), but TestPyPI and the
      top-level-package search were not checked then. After the upload, at about 23:50 EST,
      PyPI still returned 404 (ADR 0009 Findings, R1c part 2). The full check is an R1d
      precondition, immediately before the PyPI upload (user decision, 2026-12-25).
      (Superseded 2026-12-29: the R1d name check record, accepted by the user, covers it.)
- [x] `CHANGELOG.md` has its dated `0.1.0` entry and every packaged file is final before the
      build. The two files are built once with `python -m build` from a clean checkout of the
      release commit on `main`; the archive test is run over those exact files, and both
      SHA-256 hashes are recorded. (2026-12-24, user decision: a branch rehearsal may come
      first, and its results carry over when the `main` build's hashes equal its own; ADR 0009
      section 8. The changelog entry is dated 2026-12-24; if a packaged file changes before
      the PyPI release, the date is revisited then. Every build uses the pinned build
      environment of ADR 0009 section 8: hatchling 1.33.0, `--no-isolation`. Met 2026-12-24:
      the release files in `~/qivot-release/0.1.0/`, wheel `015b27a0…06847cf8` and sdist
      `643db890…e728a6`, were built from `49be2f7`, whose tree equals `main`'s `d7fe531`; a
      build of `d7fe531` was byte-identical; accepted by the user; ADR 0009 Findings.)
- [x] The clean-machine test of ADR 0009 section 8, steps 1 to 3, on Python 3.12 and on 3.13,
      outside the repository, with `PYTHONPATH` unset and `HOME` a new empty directory, from the
      locally built wheel and, separately, the locally built sdist: every command and exit code
      is recorded; `qivot where` names a path under that `HOME`; `qivot doctor` exits 0 with the
      account check as a note; the core-only environment reads the store, and `qivot run` there
      exits 2 with the extra message and the store bytes unchanged. (Rehearsal done 2026-12-24,
      three times. Superseded, and never to be uploaded: the first build, wheel
      `1431be78…69fa551` and sdist `6ca55914…d755dd383` (README and `pyproject.toml` changed
      after it), and the second, wheel `1e6a062d…9ec41bb` and sdist `c89d9d42…04252f80`
      (`src/` changed after it). The third, built with hatchling 1.33.0 pinned and
      `--no-isolation` from `e51d6a0`, wheel `015b27a0…06847cf8` and sdist
      `643db890…e728a6`: every criterion held on 3.12 and 3.13, wheel and sdist; ADR 0009
      Findings. The `main` build's hashes equal the third's, so its results carry over.)
- [x] Whether the hidden `.pth` problem appeared is recorded (2026-12-24, ADR 0009 Findings).

Part 2, TestPyPI (gated on the two license agreements: met 2026-10-20; not gated on D29):

- [x] Both license agreements are recorded (PR #5, 2026-10-20; ADR 0009 Findings).
- [x] Part 1 is complete, on the same two files (hashes checked), except the name check
      above.
- [x] The user uploads both files to TestPyPI. Steps 1 and 2 are repeated installing
      `qivot[ibm]==0.1.0` from TestPyPI with the index options of ADR 0009 section 8, and the
      installed wheel's hash equals the recorded one. (Met 2026-12-24 with the install method
      that replaced `--extra-index-url` by user decision: files downloaded by URL from
      TestPyPI's index, hashes checked, dependencies from PyPI only; ADR 0009 section 8.)
- [x] Machine, OS, Python versions, hashes and outputs are recorded in ADR 0009 Findings. No
      IBM call is made; the quickstart's optional live part is not part of R1c.

### R1d acceptance criteria (approved 2026-10-20; ADR 0009 section 10; run by the user)

- [x] D29(a), publishing the package on PyPI, is resolved, with the date and the outcome in
      `PLAN.md` (D29 split into five questions on 2026-12-25; only (a) gates R1d). (Resolved
      2026-12-28 by user decision, not an answer from IBM: it no longer gates R1d; table
      below.)
- [x] Immediately before the PyPI upload: the name `qivot` is unclaimed on PyPI, the TestPyPI
      project `qivot` is the user's own upload, and a search of PyPI for distributions shipping
      a top-level `qivot` package is recorded, with the time of each check (precondition added
      2026-12-25 by user decision, as R1c's name check was not complete). (2026-12-28, in part:
      the user checked that `qivot` was unclaimed on PyPI before the upload; the time, the
      TestPyPI project and the top-level-package search were not reported. Another software
      project named Qivot exists: `github.com/austinkottke/Qivot`, a C++ database library,
      reported by the user. ADR 0009 Findings. 2026-12-28, reported by the user: just before
      the upload, PyPI returned 404 for `qivot`. Still not reported: the time of that check,
      the TestPyPI project check and the top-level-package search; the criterion stays
      open. 2026-12-28, reported by the user: the TestPyPI project `qivot` is the user's
      own, and a web search that day found no other Python package named `qivot`, only the
      C++ library above. Still not covered: the time of the PyPI check, and a search of PyPI
      for a distribution shipping a top-level `qivot` package, which a search for packages
      named `qivot` does not answer; the criterion stays open. ADR 0009 Findings.
      2026-12-29, met by the user's acceptance: an outside check at 01:37 UTC found 981,453
      projects in PyPI's full index and `qivot` the only name containing "qivot"; packages
      shipping a top-level `qivot` module under an unrelated name were not searched
      exhaustively. The user accepts this record and the missing time of the pre-upload
      check, and confirms that the TestPyPI project `qivot` is theirs. ADR 0009 Findings.)
- [x] The comments by `toorha` and `dhruvhptl` on the pull request that adds `LICENSE`, each
      stating "I agree to license my contributions to this repository under the Apache
      License 2.0.", are recorded in ADR 0009 Findings (PR #5, 2026-10-20). The NOTICE
      has no `site/` exclusion, so no NOTICE change is needed.
- [x] No packaged file changed since R1c's build; otherwise R1c is repeated on the new build.
      (Clarified 2026-12-25 by user decision: 0.1.0 is frozen. Its release content is commit
      `d7fe531` and the two files recorded in `~/qivot-release/0.1.0/`; this criterion is
      checked against `d7fe531`, not against `main`, which moves on at `0.2.0.dev0`.)
      (2026-12-28: met for 0.2.0. The user uploaded the frozen 0.2.0 files, built from
      `main` at `244cdae` and tested in their own rehearsal, after checking both hashes.)
- [x] The user tags `v0.1.0` on the release commit and uploads to PyPI the two files R1c
      recorded; the hashes PyPI reports equal R1c's. (Clarified 2026-12-25: the tag is on
      `d7fe531` and the files are those in `~/qivot-release/0.1.0/`, whatever `main` contains
      by then. Replaced 2026-12-26 by user decision: the first PyPI release will be 0.2.0 or
      later, not 0.1.0. The user uploads to PyPI the two files of that release whose hashes
      its own rehearsal, release build and TestPyPI check recorded, and tags its release
      commit; the hashes PyPI reports equal the recorded ones. The two criteria above that
      name 0.1.0 apply to that release's files in the same way. 2026-12-28, in part: the user
      uploaded the frozen 0.2.0 files to PyPI after checking both hashes; the tag and the
      hashes PyPI reports were not reported. 2026-12-28, met for 0.2.0: PyPI's published
      hashes for both 0.2.0 files equal the frozen files' (reported by the user and confirmed
      by an outside check); tag `v0.2.0` is an annotated tag on
      `244cdaed5c3ae215596d26c58fb1feccb7b0f0b2` and is on GitHub, checked with `git fetch`
      and `git ls-remote` on 2026-12-28.)
- [x] The quickstart's offline steps, run from PyPI in a fresh environment with an empty
      `HOME`, give the same exit codes as in R1c, recorded in ADR 0009 Findings. (2026-12-28,
      in part: the package installed from PyPI in a fresh environment; the quickstart's steps
      and exit codes were not reported. 2026-12-28: the quickstart from the PyPI install is
      not reported yet; the criterion stays open. 2026-12-28, reported by the user: from the
      PyPI install, two `fake_fez` runs and one comparison each ended with exit code 0. Not
      reported: `qivot doctor`, `qivot where`, `qivot runs`, the other two comparisons, and
      whether `HOME` was empty; the criterion stays open. ADR 0009 Findings. 2026-12-29, met:
      an outside check at 01:40 UTC on Linux, Python 3.13.18, in a fresh environment with an
      empty `HOME` and qivot 0.2.0 from PyPI: `qivot doctor` (the account as a note), `qivot
      where`, both runs, `qivot runs`, and the plain, `--observable` and `--verbose`
      comparisons all exited 0, as in R1c. ADR 0009 Findings.)
- [x] `PLAN.md` marks R1 done. (2026-12-29: header and R1 section.)

## Public-ready (chore; user decisions of 2026-12-28; DONE on its branch)

**Goal:** make the repository fit to be public, separately from M2a. Branch
`chore/public-ready`, from `main` at `b209649`. No change to `src/`, `pyproject.toml` or
`site/`, no version bump, no history rewrite, no IBM call, upload, push or merge.

Decisions recorded 2026-12-28 (user decisions, not answers from IBM; also ADR 0009):

- D29(a) no longer gates PyPI: the package is the project's own code and holds no IBM data.
- The user uploaded the frozen 0.2.0 files to PyPI on 2026-12-28, after checking both hashes
  and that the name was unclaimed, and it installed in a fresh environment.
- D29(c): the IBM fixture is removed from the current files, and the repository may then be
  public. Older commits still contain it; accepted for now; if IBM objects, it is removed from
  the history.
- D29(b), (d) and (e) stay open.
- Name check: another software project named Qivot exists, `github.com/austinkottke/Qivot`, a
  C++ database library.

### Public-ready acceptance criteria (from the user's step prompt, 2026-12-28)

- [x] The decisions above are recorded in `PLAN.md` (header, R1, R1d criteria, D29 rows) and
      in ADR 0009 (sections 1, 8, 9 and 10, Findings), with the name check also in ADR 0010.
- [x] `tests/fixtures/snapshots/ibm_fez.json` is replaced by `synthetic_ibm_fez.json`, made-up
      values and dates written by the committed `scripts/generate_synthetic_fixture.py` (fixed
      seed; `--check` confirms the committed file), with the device layout (from `FakeFez`)
      and the edge cases the tests read; no value is derived from the old file. It is labeled
      `synthetic` in `fixture_origin`, `fixture_note`, the configuration's `description` and
      its recorded environment.
- [x] Only the goldens under `tests/golden/ages/`, `tests/golden/cli/compare_run/` and
      `tests/golden/cli/snapshot_compare/` are regenerated; every other golden is
      byte-identical. Values the tests copied from the old file are updated (the one in
      `tests/test_footprint_ages.py` and the others the change showed); no test is weakened
      or deleted, and the suite collects the same number of tests as `main`.
- [x] Before the old file was deleted, its measured values with 9 or more decimal places were
      counted in every tracked file, before and after. After: none remains in any tracked file
      except 11 values in the four `compare_run` goldens, each of which is `FakeFez`'s own
      baseline value for that qubit and parameter (a multiple of 1/4096), not taken from the
      old file.
- [x] The fixture README, `CONTRIBUTING.md` and every document that described the old fixture
      are updated, with dated notes where a record describes the capture as it was.
- [x] `SECURITY.md`, issue templates for a bug and a feature request, and one GitHub Actions
      workflow running the gates on Python 3.12 and 3.13 (offline tests, no secrets,
      read-only permissions, actions pinned to full commit IDs).
- [x] `README.md` checked as a stranger would read it; items in `PLAN.md`, `CLAUDE.md` and
      `AGENTS.md` the user may not want public are listed in the step report, not removed.
- [x] All gates and the neutral-wording check pass.

## PR #10: Interactive terminal (user-approved addition, DONE)

**Goal:** a keyboard-driven command hub over the existing commands, without changing them.
Approved by the user outside the milestone order (2026-12-25); built by dhruvhptl on branch
`feat/cli-interactive-browser` and finished on the same branch. `qivot` without arguments and
`qivot browse` open the hub in a terminal; `qivot compare` without selectors opens the run
picker. The hub calls the existing command functions; no comparison rule, record, store or
network behavior changes.

### PR #10 acceptance criteria (approved 2026-12-25)

- [x] On POSIX, keys are read as bytes from the terminal's file descriptor: Up and Down in
      both `ESC [` and `ESC O` forms, Page Up and Page Down, unknown sequences ignored, UTF-8
      decoded, closed input ending the session. The terminal mode is set once per session
      without flushing pending input and restored on exit. The Windows path is unchanged.
- [x] Pseudo-terminal tests with real bytes, skipped on Windows: Down moves the selection, two
      quick Downs both register, Esc exits, pasted text arrives complete, terminal settings
      are restored, Ctrl-C exits without a traceback. The arrow test fails on the original
      code.
- [x] The comparison screen shows every entry of `comparison.limitations` and the evidence
      kind of every metric, including the TVD sampling floor and the Monte Carlo p.
- [x] Changed text uses two neutral colors (blue baseline, magenta candidate), never red and
      green; the `*` marker stays, so color is never the only signal.
- [x] A set with more than 10 entries shows its count when unchanged, and only its
      differences with the common count when changed.
- [x] Ctrl-C exits with the cursor, the main screen and the terminal settings restored and no
      traceback. Backspace leaves a submenu.
- [x] Direct command output, JSON, goldens and comparison IDs are unchanged; all gates pass.
- [x] `CHANGELOG.md` (Unreleased), `CLAUDE.md` commands and `README.md` describe the hub.

## M1.6: Footprint staleness and pre-flight (DONE)

**Goal:** report how old the calibration behind a workload's physical footprint is (D25),
without judging it; later, an estimated success probability that is clearly labeled as a
model prediction.

Designed in [ADR 0011](docs/adr/0011-footprint-calibration-ages.md) (accepted 2026-12-25
with the user's answers and amendments a to d; amendment e, the history window, added
2026-12-25 with M1.6c; amendment f, the pre-flight target and output, added 2026-12-25 with
M1.6d). Summary of the design:

- Two calculated ages per in-scope value, never merged: at capture (the snapshot's first
  live capture minus `measured_at`) and at an explicit `as_of` (default now, set with
  `--as-of`, always printed). Lookup-only snapshots have no age at capture.
- Per parameter group: every entry, the oldest of each age with every resource holding it,
  and the median of each age. Footprint-wide, only `oldest_overall`, always naming its
  parameter and resources.
- Context from the user's own stored snapshots only: re-measurement intervals per series,
  with at least 4 distinct dates, store coverage and a set hash. Each interval is labeled as
  an upper bound on the provider's interval, beside the number of dates and the spacing of
  the stored snapshots. No built-in cadence, no threshold, no ratio.
- Non-measurements excluded through an explicit IBM adapter list
  (`NON_MEASUREMENT_PARAMETERS`: every `rz` parameter, `gate_length`, `readout_length`),
  every exclusion reported.
- One command, `qivot snapshot ages <SNAPSHOT> (--footprint-run <RUN> | --workload PATH)`,
  read-only, never stored, no network. No backend-mismatch flag: a fake is accepted only
  against its mapped device (`FAKE_DEVICE_SOURCES`), with the presence check.
- New identifiers `qivot.footprint_ages.1` and `qivot.footprint_ages.preflight.1`. No
  existing policy, ID, golden, schema or store changes.

Sub-steps, each reviewed separately (order confirmed by the user on 2026-12-25):

- **M1.6a: design, ADR 0011 only, no code.** Branch `docs/m1.6a-staleness-design`.
- **M1.6b: ages for a stored run's footprint against a stored snapshot.** ADR 0011
  sections 1, 2, 4, 5, 6 (`--footprint-run` only), 8 and 9. Offline tests on the committed
  `ibm_fez` fixture, fake backends and synthetic snapshots. Built on the branch
  `docs/m1.6a-staleness-design`, after the acceptance commits (user decision, 2026-12-25: an
  approved exception to one branch per step).
- **M1.6c: stored re-measurement intervals.** ADR 0011 section 3, added to the M1.6b report.
- **M1.6d: pre-flight.** ADR 0011 section 7: `--workload`, a target built offline from a
  stored live snapshot.
- **M1.6d-hub: ages in the interactive hub.** Added 2026-12-25 by the user, after M1.6d and
  before M1.6e: offer `qivot snapshot ages` in the hub, on the main menu and in the
  per-snapshot menu, for a stored run and for a workload file, reusing the existing command,
  with real-terminal tests (criteria updated from the user's approval prompt, 2026-12-25).
- **M1.6e: success estimate design.** Its own ADR, design only. Validation against real runs
  is the first paid hardware execution and needs its own approval. Done: designed in
  [ADR 0012](docs/adr/0012-modeled-no-error-probability.md) (accepted 2026-12-26) as the
  "modeled no-error probability". Its implementation sub-steps M1.6f, M1.6g and M1.6h are in
  the deferred backlog, unscheduled, until a user asks for a pre-run estimate (user decision,
  2026-12-26).

### M1.6a acceptance criteria

- [x] ADR 0011 (status proposed) decides, with alternatives and reasons: the two ages and
      `as_of`, historical lookups, per-parameter figures, stored-history context and its
      minimum, the adapter exclusion list, edge cases, the command with example text and
      JSON, exit codes and selectors, pre-flight, and versioning.
- [x] It has a plain-English section with a worked example using made-up numbers, and says
      what the feature does not show.
- [x] Every open question is listed with a recommendation.
- [x] No source or test changes; all gates pass.
- [x] The user accepts ADR 0011, with or without amendments. (Accepted 2026-12-25 with the
      answers to the thirteen open questions and amendments a to d, recorded in the ADR.)

### M1.6b acceptance criteria (approved 2026-12-25; ADR 0011)

- [x] `qivot/domain/ages.py` defines `FootprintAgeReport` and its parts as in ADR 0011
      section 6: frozen, `extra="forbid"`, no provider import (architecture test covers it).
- [x] `core/ports.py` gains `NonMeasurementIndex` (`reason(operation, parameter)` and
      `source`) and a `FootprintAgeSupport` dataclass bundling the existing reader, resource
      index and fake-device index with it. `qivot.compare` and `qivot.core` name no provider
      parameter or gate.
- [x] `NON_MEASUREMENT_PARAMETERS` in `adapters/qiskit_ibm/calibration.py` has exactly the
      three keys of ADR 0011 section 4, tested key by key and for exact size. Names are never
      matched by substring; a test shows that an unlisted parameter (for example
      `rz_like`) gets an age. `rz` `gate_length` is reported once, with the `rz` reason.
- [x] `qivot snapshot ages <SNAPSHOT> --footprint-run <RUN> [--as-of TIME] [--json]
      [--verbose]` accepts every selector form; there is no backend-mismatch flag;
      both repositories open read-only; the store bytes are unchanged after the command; no
      IBM client is constructed (existing guard).
- [x] `age_at_capture` uses the earliest `live_capture` of the snapshot: a test with two live
      captures and one lookup capture of one snapshot shows it. A lookup-only snapshot has
      every `age_at_capture` null and the report-level reason of ADR 0011 section 1, and its
      status is unaffected.
- [x] `--as-of` with no offset, or unparsable, exits 2. Without `--as-of`, the injected clock's
      time truncated to whole seconds is used and printed with `as_of_source="now"`; with it,
      `as_of_source="given"`, and two `--json` invocations are byte-identical.
- [x] `capture_to_as_of` equals `age_at_as_of - age_at_capture` for every entry that has both.
- [x] Per group: entries, counts, `oldest_at_capture` and `oldest_at_as_of` with
      `oldest_measured_at` and every tied resource, and `median_*` by `statistics.median`.
      Tests cover one entry, an even count, ties for the oldest, and a group with no ages.
- [x] `oldest_overall` names its group and every resource holding it. No footprint-wide
      median, mean or score exists in the model.
- [x] Each edge case in ADR 0011 section 5 has a test asserting its reason, the null ages
      (never 0, never negative) and the status: no date, date after `as_of`, date after the
      capture, `as_of` before the capture and before `calibrated_at` (notes), unavailable
      value with a date, `not_reported`, an unavailable resource, footprint unavailable,
      footprint dynamic, a refused device mismatch, a mapped fake (with the mapping, the
      recorded-device check and the note that the footprint came from the fake's layout),
      a mapped fake with every resource present, with missing resources (each named), and
      against a snapshot without configuration (presence not checked, said in a note), and
      the fake-run note.
- [x] `excluded` lists every excluded footprint entry with its reason and source, including
      `general` (D14), `measure` (D22) and `delay`; none of them appears in a group.
- [x] Exit codes as in ADR 0011 section 6: 0 for any report, 1 for selector and store errors,
      2 for usage errors.
- [x] Text summary and `--verbose` as in ADR 0011 section 6, with units on every line. The
      limitations are exactly those of section 9. (Met 2026-12-25 with items 1 to 4, 6 and 7;
      item 5, on stored intervals, is emitted with the intervals in M1.6c, as its criterion
      says.)
- [x] Rendered and JSON output contain none of the words in ADR 0011 section 9, checked by a
      test.
- [x] `ComparisonPolicy.version`, `ENGINE_VERSION`, every existing method identifier, every
      file under `tests/golden/`, the run schema and the snapshot schema are unchanged, and
      all existing tests pass unmodified.
- [x] `docs/architecture.md`, `docs/data-model.md`, README, `CLAUDE.md` (command list) and
      `CHANGELOG.md` (Unreleased) describe the command. All gates pass, and the
      neutral-wording check has no unexplained hit.
- [x] Manual check by the user on their own store: one fake-backend run against a stored live
      snapshot of its mapped device, with `--as-of`, text and twice JSON, store hash before and
      after, recorded in ADR 0011 Findings. (Passed 2026-12-25: `fake_fez` run against an
      `ibm_fez` snapshot, status `complete`, store hash unchanged, both JSON outputs identical;
      ADR 0011 Findings.)

### M1.6c acceptance criteria (approved 2026-12-25; ADR 0011 section 3)

- [x] `SnapshotRepository` gains one read method returning, for given adapter-defined
      resources and parameters of one provider and backend, the rows needed for the series
      (snapshot ID, `calibrated_at`, resource, parameter, `measured_at`). No table, column or
      index is added; a test shows a version 2 store opened read-only is byte-unchanged.
- [x] The adapter maps footprint resources to its resource identifiers; core never builds or
      parses them.
- [x] Series use only snapshots with `calibrated_at` at or before `as_of` and dates at or
      before `as_of`. Distinct dates count once: a value carried over to later documents is
      one measurement (test).
- [x] A series with 3 distinct dates has no interval figures and the "not enough stored
      history" message with both counts; with 4 it has minimum, median and maximum intervals
      as calculated `Metric`s.
- [x] Every interval is labeled, in text and JSON, as an upper bound on the provider's
      interval, with the series' number of distinct dates and the spacing of the stored
      snapshots (count, largest and median gap) beside it. No output calls an interval the
      provider's cadence or schedule (amendment a, test).
- [x] `history_coverage` has the snapshot count, earliest and latest `calibrated_at`, the
      largest gap, `history_snapshot_set` and `minimum_dates`. Adding a snapshot to a test
      store changes the set hash; `age_report_id` does not change.
- [x] No ratio of age to interval, expected next date or threshold exists in the model or the
      output.
- [x] Limitation 5 of ADR 0011 section 9 is emitted. Neutral-wording test, gates and docs as
      in M1.6b. M1.6b's tests pass unmodified, apart from the added history fields, which are
      listed in the report.
- [x] `--history-days N` (amendment e, 2026-12-25): a positive whole number, else exit 2. It
      limits the history to snapshots whose `calibrated_at` is within N days before `as_of`;
      the default is all stored history. The window used is shown in text and JSON. A test
      with a synthetic store that mixes hourly and 5-day snapshots shows the window's effect.
- [x] The history read loads no raw payload (test), and its time on a synthetic store of 500
      snapshots is reported.
- [x] Default text keeps the "Oldest" line first and the table within 100 columns, with the
      group's range of median intervals in one column labeled as an upper bound; per-series
      detail is in `--verbose`.
- [x] Manual check by the user on their own store, recorded in ADR 0011 Findings. (Passed
      2026-12-25: `fake_fez` run against an `ibm_fez` snapshot with and without
      `--history-days 7`, store hash unchanged, both JSON outputs identical, 7-day intervals in
      line with M1.5d's dense set; ADR 0011 Findings.)

### M1.6d acceptance criteria (approved 2026-12-25; ADR 0011 section 7 and amendment f)

- [x] `--workload PATH` with `--entrypoint`, `--seed`, `--seed-transpiler` and
      `--optimization-level` as for `qivot run`, with `qivot run`'s defaults and transpiler
      call (amendment c). Exactly one footprint source; compile options
      without `--workload` exit 2; without the `ibm` extra exits 2 before opening the store; a
      workload that does not load exits 2; a compilation that raises exits 1. Nothing is
      stored (store bytes unchanged).
- [x] `from_jsonable` in `adapters/qiskit_ibm/jsonable.py` inverts `to_jsonable`, tested by
      round trip on the committed fixture's payloads, and raises on unknown tags.
- [x] The target is built with the installed `convert_to_target` from the stored
      configuration and properties, with the options of ADR 0011 section 7 fixed in the
      adapter (`include_fractional_gates=False`, `filter_faulty=True`) and recorded in the
      report. A test pins the behavior of each option on the
      fixture. No network call; the existing guard shows no IBM client.
- [x] A lookup-only snapshot gives `status="unavailable"` with the reason of section 7.
- [x] `footprint_source` records `kind="compilation"`, the workload source hash, the compile
      configuration, the transpiled QASM 3 hash, the package versions and the target options.
      The same seeded inputs give byte-identical `--json` with `--as-of`.
- [x] Without a transpiler seed, Qivot chooses one, uses it, prints it and records it with
      `seed_transpiler_source="chosen"` (amendment c); with one, `"given"`. The compilation
      note of section 7 is always present; the chosen-seed note appears exactly when Qivot
      chose the seed. (Met 2026-12-25; a snapshot without configuration compiles nothing, so
      its report has no compilation note: no qubits were chosen. ADR 0011 Findings.)
- [x] Method identifier `qivot.footprint_ages.preflight.1`. Neutral-wording test, gates and
      docs as in M1.6b.
- [x] Amendment f (ADR 0011, added 2026-12-25 with this step): the plain target is kept, and
      the compilation note and `footprint_source` state that the provider's translation stage
      plugin `ibm_dynamic_circuits` was not applied; a test shows a static circuit gives the
      same transpiled QASM 3 with and without it.
- [x] Amendment f: `include_fractional_gates` and `filter_faulty` are tested on modified copies
      built in the test (an added `rzz`; a `cz` with `operational=0`); the fixture is unchanged.
- [x] Amendment f: for a fake backend, a target rebuilt from its own configuration and
      properties gives the same transpiled QASM 3 as compiling with the backend, for several
      seeds.
- [x] Amendment f: the default text gives the chosen qubits, the two-qubit gate count, the seed
      and the optimization level right after the "Oldest" line, and says that nothing was
      executed and that another seed can choose other qubits.
- [x] Amendment f: `--as-of` and `--history-days` work with `--workload` as with
      `--footprint-run`; a dynamic circuit gives the existing unsupported status with its
      reason, exit 0.
- [x] Amendment f, in its own commit: the uneven-spacing hint is shown only when the report has
      at least one parameter group with history. (Revised after the live check, user decision
      2026-12-25, in its own commit: only when the summary table shows at least one stored
      interval. Only the ages summary goldens changed.)
- [x] JSON for `--footprint-run` reports, every golden outside `tests/golden/ages`, comparison
      IDs and stored records are unchanged.
- [x] Manual check by the user, recorded in ADR 0011 Findings. (Passed 2026-12-25:
      `examples/ghz_star.py` against an `ibm_fez` snapshot with `--as-of` and
      `--history-days 7`, seeds 7, 9 and a chosen seed; store hash unchanged, both seed 7 JSON
      outputs identical, every report states that nothing was executed; ADR 0011 Findings.)

### M1.6d-hub acceptance criteria (approved 2026-12-25 with the user's changes; done)

A small step after M1.6d and before M1.6e (user decision, 2026-12-25): offer `qivot snapshot
ages` in the interactive hub (PR #10) for both footprint sources. Branch `feat/m1.6d-hub`
(the approval prompt's name, replacing the proposed `feat/m1.6d-hub-ages`). No new command
behavior: the hub calls the existing command. The criteria below were rewritten from the
user's approval prompt of 2026-12-25, which takes precedence over the proposal.

- [x] "Calibration ages" is on the main menu, where it asks for a stored run or a new circuit,
      then for the snapshot; and in the action menu of a snapshot chosen under "Snapshots",
      with that snapshot already chosen. Both entries share one flow.
- [x] A stored run is chosen with the existing run picker. A new circuit is a workload file,
      with optional prompts for the transpiler seed, the optimization level and the
      entrypoint, defaulting as the command does. Both then offer the as-of time and the
      history days, where Enter accepts the command's default, and show the command's
      default text in the existing scrollable panel.
- [x] The hub calls the existing `snapshot ages` command function: no age, rule, text, JSON or
      exit code is computed, reworded or changed, and nothing is stored (store bytes
      unchanged).
- [x] The snapshot picker labels each snapshot live or historical lookup, with its device and
      calibration date, newest calibration first. For a new circuit it lists only snapshots
      that can build a target and says how many were left out and why. When the per-snapshot
      menu was opened on a snapshot that cannot build a target, the hub says so before asking
      for a file.
- [x] Opening the picker reads no raw payload (`record_json`), checked by a test; the time to
      open it on a synthetic store of 500 snapshots is measured and reported. (Measured
      2026-12-25: 500 snapshots with the fixture's payload and measurements, 1.06 GB, 3.3
      million measurement rows; 9 to 10 ms median, 42 ms on the first call, warm page cache.)
- [x] Before a workload file is run, the hub says that it runs that file's Python code on this
      computer and that nothing is sent to IBM, and asks to confirm.
- [x] A wrong path, a bad as-of time, a bad number of days, a workload that does not load,
      the missing `ibm` extra, or a run and snapshot from different devices shows the message
      and returns to the menu without a traceback.
- [x] When Qivot chooses the seed, the panel shows it, as the command prints it.
- [x] The existing key handling and neutral colors are used. Pseudo-terminal tests with real
      key bytes (as `tests/test_cli_terminal_keys.py`, skipped on Windows), on a store built in
      the test from the committed fixture and the pinned `fake_fez` run, cover both entry
      points, both choices, cancelling (Esc) at each prompt and picker, and Ctrl-C, with the
      terminal restored.
- [x] Direct command output, JSON, goldens, comparison IDs and stored records are unchanged; all
      gates and the neutral-wording check pass.
- [x] `CHANGELOG.md` (Unreleased), `README.md`, `CLAUDE.md` and `PLAN.md` describe the new hub
      entries.
- [x] Manual check by the user in a real terminal. (Passed 2026-12-25, recorded 2026-12-26 on
      the branch `docs/m1.6e-estimate-design`.)

### M1.6e acceptance criteria (updated 2026-12-26 from the user's step prompt; done)

Branch `docs/m1.6e-estimate-design`. Design only: no source or test changes for M1.6e.

- [x] ADR 0012 (status proposed) decides, with alternatives and reasons: (1) the exact
      quantity and a name that does not oversell it (not the probability of a correct answer,
      not a predicted TVD); (2) the model's gate, readout and idle terms, how decoherence is
      not counted twice, and what is left out (crosstalk, leakage, drift and others);
      (3) inputs, with repeated gates counted every time, and the handling of missing values,
      error values of 1, configured durations, dynamic circuits and old-looking dates, with no
      gap filled silently; (4) uncertainty, with no invented error bars and what is shown
      instead; (5) output labeled `MODEL_PREDICTION`, separate from the ages report, with
      assumptions always visible and no good/bad label, threshold or seed advice;
      (6) validation in two stages, offline against a simulator built from the same snapshot
      (stated as an arithmetic check, not a hardware check), then on hardware with the user's
      separate approval, with circuits, measures and the keep/drop rule fixed before any
      data; (7) the comparison with counting two-qubit gates, recommending dropping the
      estimate if it is not more informative; (8) whether to build it at all, with both sides
      and a recommendation.
- [x] A plain-English section with one worked example using made-up numbers.
- [x] Open questions, each with a recommendation.
- [x] Published evaluations cited only from pages that were read, each marked as full text,
      summary or abstract.
- [x] All gates and the neutral-wording check pass, with raw output in the report.
- [x] Review and acceptance of ADR 0012 by the user, with answers to its open questions.
      (Accepted 2026-12-26 with answers to Q1 to Q11 and amendments a to f: no QFT family,
      only Clifford circuits; a random Pauli layer between C and C†; the M1 bootstrap over the
      9 logical circuits; the count baseline fitted as A·exp(−b·C), with M1 also reported for
      readout error alone and the published product; a two-sided Monte Carlo check in stage
      1; and an outside plausibility simulation recorded. No hardware use is approved. ADR
      0011 section 10 has a dated pointer to ADR 0012.)

## Release 0.2.0 (TestPyPI; user decision, 2026-12-26; DONE)

**Goal:** publish the work since 0.1.0 (calibration ages, pre-flight, the interactive
terminal, the `sys.exit` fix) as 0.2.0 on TestPyPI, with the release process of ADR 0009
section 8, while R1d waits on IBM. Branch `chore/release-0.2.0`. Code changes: the version,
and the hub changes the user asked for after the first rehearsal (below).

Decisions recorded 2026-12-26 (user decisions; also ADR 0009, section 8):

- The first PyPI release will be 0.2.0 or later, not the frozen 0.1.0. Release 0.1.0 stays
  frozen at `d7fe531` and `~/qivot-release/0.1.0/`, published on TestPyPI only.
- R1d is still gated on D29(a) and the full name check.
- After this release, M2 starts with alerts (user-defined checks), design first, in its own
  ADR. CUDA-Q (the second provider, deferred backlog) follows M2. (Superseded 2026-12-28 by
  user decision: IQM is the second provider, before CUDA-Q.)
- This release, M2 and CUDA-Q may proceed while R1d waits on IBM (dated exception above).

### Release 0.2.0 acceptance criteria (from the user's step prompt, 2026-12-26)

Part 1, on the branch:

- [x] These decisions are recorded in `PLAN.md` and ADR 0009, dated 2026-12-26.
- [x] `__version__` is `0.2.0`; `CHANGELOG.md` has a `[0.2.0] - 2026-12-26` entry with an
      empty `Unreleased` section above it; the README names version 0.2.0 and no
      "unreleased" label remains.
- [x] Rehearsal (ADR 0009 section 8): the two files are built once from a fresh clone of the
      committed branch tip with the pinned build environment, both hashes are recorded, and
      the archive test, `twine check --strict` and the full clean-machine test (steps 1 to 3)
      pass on Python 3.12 and 3.13, from the wheel and from the sdist.
- [x] The clean-machine test is extended to the features of 0.2.0: the interactive menu opens
      in a terminal, moves with the arrow keys and quits; `qivot snapshot ages` works for a
      stored run and for a workload file, in a temporary store seeded from the committed
      `ibm_fez` fixture; a core-only install gives a clear message where the `ibm` extra is
      needed.
- [x] A store created by the 0.1.0 wheel opens in 0.2.0 with its bytes unchanged.
- [x] The two files contain no IBM calibration data.
- [x] All gates and the neutral-wording check pass; every problem a new user would hit is
      reported.

Changes before the merge (user decision, 2026-12-26, after the first rehearsal):

- [x] In the hub, "Run workload", "Capture snapshot", "Export fixture" and "Calibration
      ages" then "A new circuit" show the extra's install message before any prompt when the
      `ibm` extra is missing; tested with the hub's key reader and in a pseudo-terminal on a
      core-only install.
- [x] The hub suggests `fake_fez`; the README quickstart uses it (it already did, so ADR
      0009's quickstart block and its test are unchanged).
- [x] The README says, next to `snapshot ages`, that it needs a stored snapshot and that
      capturing one needs an IBM Quantum account, free or paid.
- [x] Every package of the build environment is pinned with its hash in ADR 0009 section 8,
      and the rehearsal and the release build use that list.
- [x] M2 is alerts, with the meaningfulness policy and `test --baseline` as design inputs;
      the backlog has trying `snapshot ages` on made-up data and a smaller `ibm` extra.
- [x] The full rehearsal is repeated on the new commit, with the old-store and no-IBM-data
      checks; the first rehearsal is marked superseded.

Part 2, after the merge (by Claude Code at the user's request; the upload is the user's):

- [x] `origin/main` has the same tree as the branch tip. A fresh clone from GitHub, with
      `origin/main` checked out by its full commit ID, is built once with the pinned build
      environment into a new, empty `~/qivot-release/0.2.0/`. Both hashes equal the second
      rehearsal's; the archive test and `twine check --strict` pass on those files.
      (Recorded 2026-12-26 from the user's report: built from `main` at
      `244cdaed5c3ae215596d26c58fb1feccb7b0f0b2`, whose tree equals the branch tip's; wheel
      `7f4b00de…07af5b4` and sdist `4c2154d6…060c4bed`, equal to the second rehearsal's. On
      the release files themselves, as recorded in the part 2 report: the archive test, 9
      passed; `twine check --strict`, exit 0 for both files, no warnings. ADR 0009
      Findings.)
- [x] The user uploads both files to TestPyPI. (2026-12-26, by the user. The user downloaded
      the wheel from TestPyPI, its hash matched, and it installed in a fresh environment. The
      sdist was not downloaded and checked. ADR 0009 Findings.)

## M2: Alerts (user-defined checks) (M2a done)

User decision, 2026-12-26: M2 is alerts, user-defined checks, designed first in its own ADR,
before any code. Alerts report differences against conditions the user states and follow
rule 8 of `CLAUDE.md`. Qivot sends no notification: the user's script or CI job acts on the
exit code.

**Design (M2-design, done):** [ADR 0013](docs/adr/0013-alerts-user-defined-checks.md),
**accepted** 2026-12-26 with amendments a to f (section "Acceptance of 2026-12-26"). A
read-only, offline command `qivot check FILE` evaluates conditions the user writes in a
version-controlled TOML file (`qivot.checks.1`, read with `tomllib`) against stored records,
and reports per check "condition met", "condition not met" or "could not be evaluated", with
exit codes 3, 0 and 4 (2 for usage, 1 for store errors), the count and names of each outcome
in the first lines of the text and in the JSON `summary`. Calibration conditions (a value or
an age on a stored run's footprint) come first. An observable is checked against a fixed
group of n baseline runs: the condition is met when all k candidate runs lie beyond every
group run and beyond the user's shift, each candidate on its own. Outcomes are not stored.
The former M2 inputs (the meaningfulness policy and `qivot test --baseline`) were removed on
acceptance; ADR 0013 covers what they asked for.

Sub-steps (ADR 0013, "Build plan"), each with its own approval:

- **M2a: `qivot check` with calibration conditions** (value and age), the file format, the
  command, the outcomes and exit codes. **Done** (branch `feat/m2a-check-calibration`;
  manual check by the user, 2026-12-26 and 2026-12-28).
- **M2b: the rank method for k candidate runs and its offline validation, no command**
  (validation scripts committed before they run; acceptance limits fixed in the ADR,
  including shared device conditions between candidate runs). **Next**; not started, needs
  approval.
- **M2c: observable checks in `qivot check`**, with the end-to-end check through the store.
  Not started; needs approval, and only after M2b's V1, V1-control and V6 control are
  accepted.

### M2-design acceptance criteria (from the user's step prompt, 2026-12-26)

- [x] ADR 0013 (status proposed) answers questions a to j, each with options, a
      recommendation and the reason; cites the code it relies on by file and function; and
      states how the shared-seed guard applies within the group and between the group and
      the candidate.
- [x] A plain-English summary at the top; three full examples with made-up numbers (met, not
      met, could not be evaluated), each with the file, the command, the output and the exit
      code.
- [x] A validation plan by offline simulation, with acceptance limits fixed before anything is
      run, including groups with run-to-run variation; not run in this step.
- [x] What M2 will not do, and a build plan of at most four steps, the first useful on its
      own.
- [x] No changes to `src/`, `tests/` or `scripts/`, and no new dependency; all gates and the
      neutral-wording check pass, with raw output in the report.
- [x] Revision after the user's first review (2026-12-26): k candidate runs (the rate
      1/C(n + k, k), its derivation, ties, the trade-off table, other rules for k runs, the
      minimum spacing key and the shared-conditions limit, candidate selection and reuse, the
      shared-seed guard over all n + k runs), the user's decisions recorded, and the
      examples and validation plan updated.
- [x] Review and acceptance of ADR 0013 by the user, with answers to its open questions
      (accepted 2026-12-26 with amendments a to f; the former M2 inputs, the meaningfulness
      policy and `qivot test --baseline`, removed).

### M2a acceptance criteria (from the user's step prompt, 2026-12-26)

- [x] ADR 0013 accepted with amendments a to f; `PLAN.md` names M2a as current and M2b and M2c
      as not started, each needing approval; the old M2 inputs removed (docs-only commit).
- [x] `qivot check FILE [--as-of TIME] [--json] [--verbose]`: read-only, offline, and working
      without the `ibm` extra; kinds `calibration_value` and `calibration_age`;
      `kind = "observable"` refused with exit 2 as not supported by this version.
- [x] The whole file validated before the store is opened, errors naming the check and the
      key; `nan`, `inf`, `-inf` and booleans refused in every numeric key (amendment b).
- [x] Exit codes 0, 3, 4, 2 and 1 as in ADR 0013 section h; the three summary lines first in
      text output and `summary` in JSON.
- [x] Strict limits (a value at the limit is not beyond it; an age of exactly the limit is not
      older), and a snapshot exactly at its maximum age still used; both rules in the docs.
- [x] A unit mismatch and a text value are unusable; a known value beyond the limit gives
      "met" with the resources lacking values listed; nothing matched is never "not met"
      (amendment a); the footprint and its run printed in every evaluated calibration check
      (amendment c).
- [x] Each reason gives "could not be evaluated": no snapshot of the device, only historical
      lookups, no live capture at or before as-of, a snapshot older than its limit, a missing
      footprint run, a run without a usable footprint, a run of another device; one check
      that could not be evaluated never stops the others.
- [x] The snapshot chosen without loading every snapshot's raw payload, and
      `measurement_history` never called (amendment f).
- [x] Offline tests of every outcome, reason and exit code; amendments a and b; exact limits;
      snapshot choice; a byte-identical store and no store created; byte-identical JSON with
      `--as-of`; the output word list; one text and one JSON golden with made-up values.
- [x] Docs: README section (not in 0.2.0), `docs/architecture.md` exit codes, `CLAUDE.md`
      commands, `CHANGELOG.md` (Unreleased), this plan; Qivot sends no notifications.
- [x] All gates and the neutral-wording check, with raw output in the report.
- [x] Manual check by the user on their own store. (As reported by the user; no calibration
      value is recorded here.)
      - 2026-12-26 and 2026-12-28: the calibration value check was evaluated; the age check
        could not be evaluated, because the newest live capture was over its 26 h limit; exit
        code 4.
      - On both days a capture attempt stopped with an IBM account error. The next check gave
        the same outcomes and exit code 4, so the missing data stayed visible.

**Open item (added 2026-12-28 by the user; blocks neither M2a nor M2b):** run `qivot check`
right after a successful live capture, on any contributor's own IBM account, and record the
outcome (no calibration values). The user's account is not available for now, so no fresh
live capture is possible.
- [x] Revision after the user's review of 2026-12-28 (rebased onto `main` after
      `chore/public-ready`): without `--as-of`, as of is the current time at full precision and
      is printed exactly, so a capture made earlier in the same second is used (an outside
      test saw it skipped in 18 of 30 tries with the time rounded down to the second); the
      same rule applies to candidate runs in M2c; `qivot snapshot ages` and ADR 0011 are
      unchanged. A non-string `kind`, a whole number outside TOML's 64-bit range, an integer
      over Python's digit limit and deeply nested values give exit 2, not a traceback. No
      "Watched" line when nothing matched. Durations of 72 h or more also give days.

## IQM: the second provider (user decision, 2026-12-28; IQM-design, IQM-1a, IQM-1b and IQM-2 done)

**Goal:** record and compare runs on IQM devices with the same records and rules as IBM,
without IBM- or IQM-shaped assumptions in the core. Design:
[ADR 0014](docs/adr/0014-iqm-second-provider.md), accepted 2026-12-28 with the user's
decisions 1 to 5 and amendments A to G. IQM comes before CUDA-Q, and M2b waits until IQM-1b
is done (user decisions, 2026-12-28). Steps, each with its own approval: IQM-1a (offline runs
on Garnet), IQM-1b (comparison by name, Star devices, the other fakes, doctor and hub), IQM-2
(IQM observations offline, on made-up data), IQM-3 (live read-only capture, by the user,
gated on IQM's answers to ADR 0014 section i and the user's approval), IQM-4 (pre-flight and
release).

**IQM-4 split (user decision, 2027-01-01).** IQM-4's release part is replaced by release 0.4.0
(section "Release 0.4.0"). Its pre-flight part becomes IQM-5, a later step with its own design
and approval: `snapshot ages --workload` needs a compilation target, and a stored IQM snapshot
keeps only component names (no architecture or configuration to build one from), so the design
must first settle where the target comes from. IQM-5 is not in 0.4.0.

**User answers of 2026-12-29 (IQM-1b prompt).** Verbose and JSON comparison output show IQM
names beside the indexes and never hide the indexes. The fake-profile reader moves from
IQM-2 into IQM-1b, because hardware comparison needs it. README changes for IQM wait for the
0.3.0 release step, not IQM-4.

**Terms gate (user decision, 2026-12-28):** no live IQM data is captured, stored, committed
or published until IQM answers the questions of ADR 0014 section i and the user approves it.
(Replaced 2026-12-30 by the decision below, as far as capture and local storage go.)

**Live IQM data (user decision, 2026-12-30; ADR 0014, "Decision of 2026-12-30").** IQM has
not answered yet.

- The user approves live, read-only capture from the user's own IQM account, for private
  testing on the user's own computer, once IQM-2 is built. This replaces the earlier rule
  that nothing is captured before IQM answers.
- Until IQM agrees in writing, no live IQM data, and no statistics derived from it, is
  committed, published, shown in a demo, used in a commercial product or exposed to an AI
  agent.
- Live IQM data goes in its own store, separate from the default one. No MCP or agent
  feature may read that store.
- The user runs every live command. No agent handles the user's token.
- `main` also holds website changes (`site/`), which agents do not edit. The MCP branches
  are the teammate's work: they are not merged by an agent and are not part of 0.3.0.

**IQM access check (the user's, 2026-12-31; ADR 0014, "Access check of 2026-12-31").** Run by
the user on their own account, read-only, with iqm-client 37.1.1, before IQM-2 and with the
user's approval; the rest of the decision of 2026-12-30 stands. No calibration value, count,
exact date or name received is recorded in this public repository.

- Result: access is confirmed (quality metrics and the calibration set can be read through
  iqm-client); every observation's `source` was the placeholder that iqm-client fills in for
  the server's short form (verified in the package); all observations of a set shared one
  creation time, and the set was finalized almost at once; some components had no value for
  some metrics.
- Design changes for IQM-2 and IQM-3: (1) a closed list of metric names, from the package or
  IQM's public documentation, replaces the `source.type` rule; unknown names are excluded and
  reported; placeholder `source` or `tags` are never stored or shown as IQM's. (2) A set's
  times are shown as "set created" and "set finalized", never as measurement times;
  `measured_at` and `calibrated_at` stay null. (3) A capture keeps only the quality-metric
  set, the calibration set ID and the architecture needed for names, never the full
  calibration set. (4) A missing metric for a component is `unavailable`, with a reason.
- Second prompt of 2026-12-31: `t2_echo_time` and `init_error` join the list (defined in
  iqm-client's `observation_parameters.py`); when IQM marks a quality-metric set invalid,
  every value in it is `unavailable`, with that reason.
- Order of work: the cross-provider results first, then IQM-2.

**User answers of 2026-12-30 (release 0.3.0 prompt), on the IQM-1b open questions.**
1. Renumbered pairs: the compilation section stays as it is (it compares stored layouts and
   text by index, so a renumbered pair shows `compilation: changed`); revisit before live
   IQM capture.
2. The Garnet fixtures stay as recorded; their README says that commit `0ae9677` is
   `9a65b5e` on `main` after the rebase.
3. Every manual command, `doctor` included, uses a temporary `HOME` from now on.
4. The component name order (natural sort, so `CR1` before `QB1`) stays.
5. `qivot doctor` shows the IQM token line only where the `iqm` extra is installed.

### IQM-design acceptance criteria (from the user's step prompt, 2026-12-28)

- [x] Commit 1: `qivot check` names no watched hardware for an excluded parameter, with a
      test and ADR 0013 corrected; the R1d facts of 2026-12-28 recorded (both criteria stay
      open, ADR 0009 Findings); IQM recorded as the second provider, before CUDA-Q.
- [x] ADR 0014, status Proposed, documentation only, with a plain-English summary at the top,
      every statement about IQM marked as checked against the installed package, its metadata,
      a test or IQM's documentation.
- [x] The four facts of the outside test of 2026-12-28 verified (one addition: pydantic alone
      also keeps iqm-client 37.1.1 out of an environment with `qivot[ibm]`).
- [x] Questions a to j answered with options, a recommendation and the reason; section c
      tested with scripts outside the repository.
- [x] What the first version will not do; a build plan of four steps, the first fully
      offline; the provider-neutral core fixes listed separately (F1 to F8).
- [x] No IBM or IQM service call, account, upload, push or merge; no new dependency or
      version bump; no IQM device data committed.
- [x] The user reviews ADR 0014 and gives the decisions it lists; then it is accepted or
      revised, and IQM-1 needs its own approval. (2026-12-28: accepted with decisions 1 to 5
      and amendments A to G, in a final revision on the same branch; R1d closed and R1 marked
      done in the same commit; IQM-1 split into IQM-1a and IQM-1b.)

### IQM-1a acceptance criteria (approved 2026-12-28 with the user's additions; built 2026-12-28)

Scope: ADR 0014 build plan step 1, sections a, k and l, fixes F4 and F9. No network, no IQM
or IBM service call, no account, no IQM device data. Branch: `feat/iqm-1a-offline-runs`, from
`main` at `6b5d161`. The user approved the criteria below on 2026-12-28 (the `CLAUDE.md`
exception, the doctor fix, committed run fixtures from `iqm_fake_garnet`) and added four
(section "IQM-1a additions" below).

Packaging and layout:

- [x] `pyproject.toml` gains the extra `iqm = ["iqm-client[qiskit]>=37.1.1,<38"]`; the `ibm`,
      `dev` and core dependencies are unchanged. `pip install '.[ibm,iqm]'` is refused by the
      resolver (recorded in the step report, not tested). The version stays `0.2.0` until a
      release step; `CHANGELOG.md` Unreleased describes the change. (Superseded by addition
      4 of 2026-12-28: the version on `main` is `0.3.0.dev0`.)
- [x] The adapter is `src/qivot/adapters/qiskit_iqm/`, provider ID `qiskit_iqm`; code that
      imports the IQM SDK is only under its `sdk/` package; the backend-name list and the run
      option declaration are SDK-free.

Dispatch and run options (F4, F9; ADR 0014 sections a and k):

- [x] One provider registry in the CLI replaces the hard-wired `{PROVIDER_ID: ...}` maps; a
      backend name selects its adapter from the adapters' explicit lists only; a name listed
      by no adapter is an unknown backend as today; a name listed by two is refused (tested
      with a stub adapter). `qivot run --backend iqm_fake_garnet` without the `iqm` extra
      exits 2 with `pip install 'qivot[iqm]'`, and without the `ibm` extra an IBM name exits
      2 as today.
- [x] `--seed N` on `iqm_fake_garnet` stores `seed_transpiler = N` and `seed_simulator =
      null`, prints the note of section k, and records the fact in `provider_metadata`;
      `--seed-simulator` (with or without `--seed`) exits 2 with the reason before any
      workload is loaded, and the store's bytes are unchanged. Every existing seed test for
      IBM passes unchanged.
- [x] The IQM executor runs the fake's `run(circuit, shots=N)` (never `BackendSamplerV2`),
      splits multi-register counts, and stores the run as failed at the execution stage when
      the counts do not sum to the shots. A Bell circuit on `iqm_fake_garnet` gives counts
      that sum to the shots and contain more than one outcome; a two-register circuit gives
      correct per-register counts.

Record, `runs` and `show`:

- [x] A run on `iqm_fake_garnet` records: `provider = qiskit_iqm`; the compilation by
      `transpile_to_IQM` with `seed_transpiler` and `optimization_level`; the transpiled
      OpenQASM 3 with exporter `qiskit.qasm3`; a `BackendSnapshot` with `source =
      static_fake`, `calibrated_at` null, and in `provider_raw` (through the IQM adapter's
      `to_jsonable`, lossless and raising on unknown types) `iqm_component_indexes`,
      `calibration_set_id`, the static and dynamic architectures and the error profile; the
      packages `iqm-client`, `qiskit` and `qiskit-aer` in environment provenance; the
      primitive `iqm.qiskit_iqm.IQMFakeBackend.run`. Run schema version 1, unchanged. A
      workload that raises during compilation is stored with `status = failed` and the stage.
- [x] `qivot runs`, `qivot show` and `qivot show --json` work on IQM runs in the IQM
      environment and, from committed run fixtures, in the IBM environment; IBM runs work in
      the IQM environment. The fixtures are written by a committed script from
      `iqm_fake_garnet` and contain the fake's Apache-2.0 parameters, no IQM device data
      (needs the user's explicit approval before the first commit of such a fixture).

Compare (ADR 0014 build plan step 1):

- [x] `qivot compare` of two IQM runs reports the distribution and observable sections as for
      IBM runs; the footprint and hardware sections have status `unavailable` with the reason
      "IQM physical resources are compared by name from IQM-1b". An IQM run against an IBM run
      keeps the existing cross-provider hardware result. Every existing golden file is
      byte-identical; IBM output, text and JSON, is unchanged; `ComparisonPolicy.version` is
      unchanged.

Credentials and network:

- [x] No option, prompt or config key takes an IQM token or tokens-file path. Under the `iqm`
      test selection, `IQM_TOKEN`, `IQM_TOKENS_FILE` and `IQM_SERVER_URL` are removed and the
      IQM client constructors raise; the socket guard covers both selections.

Testing and CI (ADR 0014 section l):

- [x] The markers `ibm` and `iqm` are registered; `tests/conftest.py` selects by
      `QIVOT_TEST_PROVIDER` (default `ibm`), stops with a non-zero exit and the extra to
      install when the selected provider's SDK is missing, and deselects (never skips) the
      other provider's tests. No test uses `importorskip`, or `skipif` on an SDK.
- [x] In `pyproject.toml`, `[tool.mypy] exclude` covers `src/qivot/adapters/qiskit_iqm/sdk/`
      and `tests/iqm/`, and a `[[tool.mypy.overrides]]` entry sets `follow_imports = "skip"`
      for `qivot.adapters.qiskit_iqm.sdk` and `qivot.adapters.qiskit_iqm.sdk.*`; the CLI
      reaches the IQM SDK only through `src/qivot/adapters/qiskit_iqm/boundary.py`, which
      returns the `ProviderAdapter` Protocol with one `cast`; `sdk/` holds a conformance
      assignment to the Protocol. `mypy-iqm.ini` (no exclusion, no override) checks
      `src/qivot/adapters/qiskit_iqm`, `src/qivot/core` and `tests/iqm` strictly in the IQM
      environment. Both mypy commands report no issues (ADR 0014 section l).
- [x] The architecture tests of section l exist and run in both environments:
      `test_iqm_sdk_only_in_its_sdk_package`, `test_iqm_sdk_named_only_by_its_boundary`,
      `test_readers_import_without_provider_sdks` and `test_test_markers_match_sdk_imports`,
      and `PROVIDER_SDKS` includes `iqm`.
- [x] `.github/workflows/ci.yml` keeps the job `gates` unchanged (checks `gates (Python 3.12)`
      and `gates (Python 3.13)`) and adds the job `gates-iqm`, named `gates-iqm (Python
      ${{ matrix.python-version }})` for 3.12 and 3.13: install `.[iqm,dev]`, `pip check`, a
      step that exits non-zero if `qiskit_ibm_runtime` can be found, the IQM mypy command and
      `QIVOT_TEST_PROVIDER=iqm .venv/bin/pytest -q`. The user adds `gates-iqm (Python 3.12)`
      and `gates-iqm (Python 3.13)` to the GitHub ruleset after the first run. (2026-12-28:
      the workflow is changed and both environments' gates are clean locally. 2026-12-29: all
      four CI checks passed on the pull request, and the user merged it.)
- [x] `qivot doctor` in the IQM environment reports the `ibm` extra as not installed (a
      note), not as "partly installed", since `qiskit` is present there without
      `qiskit_ibm_runtime` (proposed here, ahead of F5's other parts in IQM-1b).

Docs and gates:

- [x] `CLAUDE.md` gives the IQM environment's commands and gates, and records the exception
      to "Execute on fake backends with `qiskit.primitives.BackendSamplerV2`" for IQM fakes
      (section k); `docs/architecture.md` describes the two environments and the provider
      registry. All gates are clean in both environments, and every neutral-wording hit is
      justified.

### IQM-1a additions (the user's step prompt, 2026-12-28)

- [x] The version on `main` is `0.3.0.dev0`, so development runs are not recorded as `0.2.0`;
      historical records are unchanged.
- [x] A regression test shows why `BackendSamplerV2` is not used: on iqm-client 37.1.1 it
      returns only zeros for a Bell circuit, seeded or not; its failure message says clearly
      when a later version no longer does (`tests/iqm/test_iqm_sampler.py`).
- [x] A run stored in the IQM environment reads the same in the IBM environment, and the
      reverse, with one temporary store (`scripts/check_cross_environment.py`: 18 of 18 reads
      identical, one except the numpy version a comparison's sampling floor records; the store
      unchanged), and in CI from the committed fixtures (`tests/test_iqm_fixtures.py`).
- [x] What Qivot 0.2.0 does with a store that holds IQM runs, tested from PyPI in a throwaway
      environment with a temporary store (2026-12-28): `runs`, `show`, `show --json` and
      `compare` exit 0 and the store's bytes are unchanged; one IQM run does not break `runs`.
      0.2.0 compares the footprints of two IQM runs by Qiskit index ("physical footprint:
      unchanged") and reports their hardware as unavailable ("no calibration reader for
      provider 'qiskit_iqm'"); an IQM run against an IBM run gives a changed footprint and the
      cross-provider hardware result.

### IQM-1b acceptance criteria (from the user's step prompt, 2026-12-29; done 2026-12-30)

Scope: ADR 0014 build plan step 2, fixes F1, F2, F5 and F8, the fake-profile reader (moved
from IQM-2), and the provider conformance tests (the user's addition, which replaces build
item 6). No network, no IQM or IBM service call, no account, no IQM device data, no version
change. Branch: `feat/iqm-1b-compare-by-name`, from `main` at `859fb91`.

Compare by name (F1):

- [x] Footprints and hardware of runs whose provider records an index-to-name map are compared
      by name: each run's indexes are translated with its own map first. A renumbering alone
      is a note, never a change and never `not_comparable`. A missing map, a map that is not
      one-to-one, or one that does not cover a footprint index gives `not_comparable` with the
      reason. The IQM-1a withholding is removed.
- [x] Verbose and JSON output show the names beside the indexes; the indexes stay. New JSON
      keys are omitted when empty, so every IBM output, text and JSON, is byte-identical and no
      golden file changes.
- [x] Two runs on different devices are never compared as the same hardware, even where the
      devices share names (Garnet against Adonis: `QB1` on one is not `QB1` on the other).
- [x] `ENGINE_VERSION` and `ComparisonPolicy.version`: decided and explained in the report;
      IBM comparison IDs and output unchanged.

Fake-profile reader:

- [x] An SDK-free reader of the stored error profile of an IQM fake, matched by name, used
      for hardware comparison. Its values are labeled as simulator model inputs, never as
      device measurements or reported fidelities.

The five fakes (F2, F8):

- [x] `iqm_fake_adonis`, `iqm_fake_apollo`, `iqm_fake_aphrodite`, `iqm_fake_deneb` and
      `iqm_fake_garnet` run. The index-to-name map covers computational resonators. For a
      target with `move` (Deneb), the exporter name records the option
      (`qiskit.qasm3 basis_gates=move`; built as `basis_gates=U,move`, since `U` stays a
      basis gate: ADR 0014, IQM-1b findings). Output never calls a resonator a qubit.
- [x] Footprint parity on all five fakes: the footprint read from the stored OpenQASM 3 equals
      the native transpiled circuit's operations.

Run options and names:

- [x] Doctor and hub per provider (F5): `qivot doctor` reports each provider's extra, a
      missing one as a note while one is installed, and whether an IQM token variable is
      set, never its value; the hub runs an IQM workload in the IQM environment.
- [x] A backend name no provider lists, in an environment without the `ibm` extra, exits 2
      with the names this environment supports and the statement that IBM names need a
      separate environment with the `ibm` extra; never "install an extra" because of a
      mistyped or unlisted IQM name. Behavior in the IBM environment is unchanged.
- [x] The simulator-seed note names the installed iqm-client version and claims the behavior
      only for a version on which it was checked; the behavior on an untested version within
      the allowed range is decided and documented.

Provider conformance (the user's addition, 2026-12-29):

- [x] One set of test definitions, run in the IBM and the IQM environments, that every
      provider's fakes pass: a known non-zero answer (X, then measure) comes back mostly;
      an asymmetric circuit with several classical registers keeps register and bit order;
      counts sum to the shots; every option stored in the record was applied, and an
      unsupported option is refused or recorded as not applied; a circuit with no
      measurements follows one rule on every provider (recorded with no counts and a clear
      note, never a provider failure, no invented counts); a provider error gives a clear
      Qivot message and the original error stays in the record.
- [x] `docs/architecture.md` states these rules as the minimum for calling a provider
      "supported", and that passing on a simulator does not prove the same behavior on real
      hardware.

Tests and gates:

- [x] Tests: same physical qubits with different numbers (footprint and hardware unchanged,
      with the renumbering note); same numbers on different physical qubits (reported as
      different); one changed error-profile value on a used qubit reported against its name,
      and the same change on an unused qubit not reported as relevant; a missing or damaged
      map; Garnet against Adonis; the IQM-1a records and fixtures still open and compare;
      footprint parity on all five fakes; every IQM comparison reads the same in both
      environments.
- [x] All gates clean in both environments; every neutral-wording hit justified; docs
      updated (`CLAUDE.md`, `docs/architecture.md`, `CHANGELOG.md`, ADR 0014 findings). README
      unchanged until the 0.3.0 release step.

## Cross-provider results (user decision, 2026-12-31; done on its branch)

**Goal:** compare result distributions and observables between an IBM run and an IQM run.
Before this step `qivot compare` reports them `not_comparable`, with the reason "providers
differ (...); bit-order convention unverified" (`compare/distribution.py`,
`distribution_requires_same_provider` in `ComparisonPolicy`). This step comes before IQM-2
(user decision, 2026-12-31). Design: [ADR 0014](docs/adr/0014-iqm-second-provider.md),
"Cross-provider results: design (2026-12-31)".

### Cross-provider results acceptance criteria (from the user's step prompt, 2026-12-31)

Scope: no IBM or IQM service call, upload, tag, push or merge; no version change; no edit to
`site/`; IQM-2 not started. Branch: `feat/cross-provider-results`, from `main` at `72bd2f3`.

Decision before building:

- [x] The policy version (ADR 0014, design item 8): the user chose option B on 2026-12-31:
      `qci.compare.v4` only when the providers differ and both declare a counts convention;
      every other pair keeps v3 byte for byte; the policy is chosen per pair, documented.
      The one-register limit stays (backlog). Same-provider output, comparison IDs and every
      IBM golden file stay byte-identical.

Conventions (rules 1 and 2):

- [x] Each adapter declares its counts convention (bit order, register order, separators) in
      an SDK-free module; equal means every field equal; no default for an undeclared
      provider.
- [x] The shared conformance tests prove each declaration on that provider's fakes, in both
      environments, with an asymmetric circuit and with several classical registers of
      different sizes; a deliberately flipped declaration fails the same check.
- [x] Results of two providers are compared only when both declare a convention and the two
      are equal. An undeclared provider is `not_comparable` with today's reason word for
      word; unequal declarations are `not_comparable` and name both; never a number.

Circuit and register identity (rule 3):

- [x] Same circuit means equal, complete logical OpenQASM 3 text, whatever the exporter
      version (design item 4); the text is never normalized. Different text, or a missing
      export, is `not_comparable`; in a cross-provider pair the reason names the case: a
      missing export with the exporter's own error, or texts that differ, which can mean
      different circuits or one circuit written differently by two Qiskit versions, and
      Qivot cannot tell which (user decision, 2026-12-31). Equal register names and key
      widths are required, as today.
- [x] Tests for a case that matches, a missing export and a `unitary` mismatch, with
      committed text for the cross-version cases. The limit is documented, and the advice
      that decomposing a block before running it may allow the comparison is verified
      before it is written.
- [x] Several classical registers stay `not_comparable` under the policy's register limit,
      with today's reason.

Unchanged and wording (rules 4 to 7):

- [x] Hardware and footprint stay `not_comparable` across providers, with today's reasons.
- [x] A cross-provider result states that the providers and devices differ, names the
      convention, and attributes no difference to anything; no vendor is ranked.
- [x] Runs stored by 0.3.0 compare without being rewritten (a stored-record test).
- [x] Same-provider output, text and JSON, stays byte-identical; every IBM golden file
      unchanged (or as the user's policy decision says).

Statistics (rule 8):

- [x] The sampling floor and the observable intervals are computed for a cross-provider pair
      with different shot counts; their assumptions are stated in the ADR (design item 7).
      A statistic whose assumption does not hold is left out with a reason. The design and
      `--verbose` output state that they assume independent shots from a stable device,
      which holds for simulators and may not hold on real hardware (user decision,
      2026-12-31).

Tests:

- [x] The same Bell circuit on `fake_fez` and `iqm_fake_garnet`; an asymmetric circuit whose
      answer would be wrong with the bit order flipped; several registers of different sizes;
      a flipped convention (`not_comparable`, never a wrong number); different circuits, and
      the same circuit with different registers; different shot counts, a run with no
      measurements and a failed run; an undeclared provider; baseline and candidate swapped
      give the matching opposite result; every comparison reads the same in both
      environments (the cross-environment check).
- [x] All gates clean in both environments, the cross-environment check and the
      neutral-wording check; docs updated (`CLAUDE.md`, `docs/architecture.md`,
      `CHANGELOG.md`, ADR 0014 findings). README unchanged (it names 0.3.0; user answer,
      2026-12-31).

## Clear result summary (user decision, 2026-12-31)

**Goal:** the comparison summary says whether a `changed` result distribution is larger than
sampling alone usually produces. Before this step, `result distribution: changed` appears
whenever the counts are not identical, even with Monte Carlo p = 0.276, and readers take it to
mean something is wrong. Text output only: the floor and the intervals Qivot already computes
(M1.1, M1.2) are read, never recomputed, and no threshold is added.

### Clear result summary acceptance criteria (from the user's step prompt, 2026-12-31)

Scope: no IBM or IQM service call, upload, tag, push or merge; no version change; no edit to
`site/`; IQM-2 not started. Branch: `feat/clear-result-summary`, from `main` at `48c9839`.
User decisions of 2026-12-31: the summary line limit of the golden test rises from 30 to 32
(the `observable` golden is already at 30); the sentence above the floor ends "this does not
say why the results differ", because the word lists of the README and summary tests reject
"caus".

Unchanged (rule 1):

- [x] Statuses, `--json` output, comparison IDs, policy versions and stored data are unchanged:
      every JSON golden is byte-identical, and the `--verbose` full text after the summary is
      byte-identical (ADR 0009, section 6).

Result distribution (rules 2 to 4):

- [x] A `changed` result distribution with a floor reads `result distribution: changed,
      within the sampling floor (tvd X, p95 Y)` or `..., above the sampling floor (tvd X, p95
      Y)`, from the stored TVD and the floor's p95, with no new threshold.
- [x] Above means tvd - p95 > 1e-12, the tie tolerance the Monte Carlo p-value already uses
      (`P_VALUE_TOLERANCE`); tvd equal to p95 is within, because at least 5% of the
      resampled differences are that large. Numbers have 3 decimals, more when two different
      values would print alike or a nonzero value would print as 0.
- [x] One sentence below it. Within: "sampling alone often gives a difference this large;
      this does not show the runs are the same". Above: "sampling alone rarely gives a
      difference this large; this does not say why the results differ".
- [x] Without a floor, the line says `sampling floor not computed`, and the sentence gives the
      reason and says the output does not say whether sampling alone often or rarely gives a
      difference this large. It never implies either case.
- [x] `unchanged` (identical counts), `not_comparable` and `unavailable` lines are unchanged.

Observables (rules 5 and 6):

- [x] A `changed` observable with a Newcombe interval says whether the 95% interval includes
      0 (an endpoint at exactly 0 includes it), with one sentence below in the same form.
      Without an interval, the sentence gives the reason and says the output does not say
      either way.
- [x] When the floor and an observable's interval point different ways, a note shows both and
      does not choose between them.

Wording and surfaces (rules 7 and 9):

- [x] Never "pass", "fail", "better", "worse", "significant" or "regression"; the summary
      and README word-list tests cover the new text.
- [x] The same strings in the summary and the interactive hub, for same-provider and
      cross-provider pairs, from one function.

Goldens, docs and tests (rule 8):

- [x] IBM golden text files change only in the result-distribution and observable lines;
      every changed golden line is listed in the report; no JSON golden changes.
- [x] Tests: within, above and equal to the floor; no floor; identical counts; an observable
      including and excluding 0 and with no interval; a disagreement (rule 6); the hub; a
      cross-provider pair.
- [x] README shows examples of both cases, and a test renders them from the code.
- [x] All gates in both environments, the cross-environment check and the neutral-wording
      check; docs updated (`docs/architecture.md`, `CHANGELOG.md`, `CLAUDE.md`). The first
      round had one failure from the machine, not the branch (the host name `Mac` found
      inside the fixtures' `macos-26.7.3-...`); the amendment fixes that test, and every
      test passes in both environments.

### Clear result summary amendment (the user's correction, 2026-12-31)

Same branch, limits and rules. "Sampling alone often gives a difference this large" was
wrong near the cutoff: a stored pair (tvd 0.047, p95 0.048) has Monte Carlo p = 0.0535,
about 5% of the time, while its observable said "rarely". These criteria replace the
sentences of rule 3 above; every other criterion stands.

- [x] The result distribution's sentence gives the Monte Carlo p-value already computed,
      within and above the floor: "sampling alone gives a difference at least this large
      about 5.3% of the time; this does not show the runs are the same" and "... about 1.2%
      of the time; this does not say why the results differ".
- [x] The number: whole percents at p = 0.10 or more, one decimal below, "less than 0.1% of
      the time" below 0.001. Rounding never makes a within result and an above result show
      the same percentage or contradict the headline. A missing p-value leaves the
      percentage out and says so.
- [x] An observable gets no p-value: an interval including 0 reads "sampling alone can give
      a difference this large; this does not show the two probabilities are the same"; an
      interval excluding 0 keeps its sentence.
- [x] The not-computed sentences no longer say "often or rarely".
- [x] README and docs use the same wording and say in one sentence that the percentage
      assumes both runs share one underlying distribution and is not the probability that
      the runs are the same.
- [x] `tests/test_iqm_fixtures.py::test_a_fixture_holds_no_username_hostname_or_local_path`
      matches the username and the host name as whole words only; the home-path check is
      unchanged. Tested: "Mac" does not match "macos-26"; a real host name inside a path, a
      URL or a sentence is still found.
- [x] No cap on the number of observables; the limitation about multiple comparisons stays.
- [x] Tests: p = 0.0535 within the floor; a p just above and just below each rounding
      boundary; the smallest possible p; a missing p. JSON, IDs, statuses and stored data
      unchanged; every changed golden line listed; every test passes in both environments.

## IQM-2: IQM observations offline (user decision, 2026-12-31; DONE)

**Goal:** read, store and show IQM quality metrics offline, from made-up data (ADR 0014 build
plan step 3). Nothing here reads, captures or stores live IQM data; the live capture command
is IQM-3.

### IQM-2 acceptance criteria (from the user's step prompt, 2026-12-31)

Scope: no IBM or IQM service call, upload, tag, push or merge; no live capture command; no
version change; no edit to `site/`; `~/.qci-live`, `~/qci-archive` and `~/qivot-release` not
opened; no token handled. This repository is public: no real IQM value, count, date or
received name list. Branch: `feat/iqm-2-observations`, from `main` at `c6ef57e`. User
decisions of 2026-12-31: the minimum age of a value is taken from the set's finalized time
(option 1); item 8 needs no change.

Made-up input (item 1):

- [x] A committed generator (`scripts/generate_iqm_quality_metrics.py`) writes made-up
      quality-metric sets, each marked as made up in the file and in a `qivot_made_up` key,
      in both forms: the short form IQM's server sends (`QualityMetrics`, with
      `calibration_set`) and the form iqm-client converts it to (`QualityMetricSet`, with the
      placeholder `source`, `tags` and `dut_label` of `from_observation_lite`). One created
      time per set. The sets include a missing component value, an invalid value, an invalid
      set, uncertainties, names with suffixes, unknown names and a set that is not finalized.
      Component names are those of iqm-client's fake Garnet (public package data), never a
      received list; every value and time is made up.
- [x] The committed files equal the generator's output (a test), and iqm-client's own models
      validate every file and its own `QON` parser agrees with Qivot's list on every name (a
      test in the IQM environment).

Snapshot (items 2 and 11):

- [x] An SDK-free projection turns a set into a `CapturedCalibration`: the raw set with
      iqm-client's placeholders removed (counted by `snapshot show`; not listed path by path,
      a deviation: ADR 0014, "IQM-2 findings"), the calibration set ID,
      and only the component names and kinds of the architecture (qubits and computational
      resonators). Never the calibration set's observations. `measured_at` and
      `calibrated_at` are null; extraction method `qivot.iqm.observations` version 1; source
      `live_calibration`. Both input forms give the same stored document and content hash.
- [x] A redactor with the contract of `adapters/qiskit_ibm/redact.py`. A test plants a
      token-like value in every string field and every key of an input document: it never
      reaches the store, any command's text or JSON output, or an error message.

Metric names (item 3):

- [x] Qivot's closed list of ADR 0014 section e, versioned `qivot.iqm.metric_names.1`, decides
      what counts. A name not on the list is excluded with the reason "not in Qivot's list of
      IQM metric names" and reported by `snapshot show` and in each command's exclusions;
      never silently dropped. Suffixes stay part of the parameter name.

Unavailable values (item 4):

- [x] An invalid observation, a value of an invalid set, and a listed metric a component has
      no value for are unavailable, each with its ADR 0014 section f reason. A value that is
      not a finite real number is unavailable with its reason. None is ever read as zero, as
      `unchanged`, or as a met or not-met condition.

Units (item 5):

- [x] The unit IQM gives is kept as given, never converted; values with different units are
      never compared. Fidelity and error are separate parameters; neither is derived.
      Uncertainty is shown with `--verbose` and in JSON as "provider-reported uncertainty",
      never used in a calculation; its keys are omitted when empty.

Times and minimum ages (items 6 and 7, as changed by the user on 2026-12-31):

- [x] "set created", "set finalized" (or "set not finalized") and Qivot's capture time are
      shown separately. `measured_at` and `calibrated_at` stay null; each observation's own
      times stay raw and no age is calculated from them or from the created time.
- [x] A minimum age is calculated from the set's finalized time only and shown as "at least X
      old (from the time IQM finalized the set)", never as a measurement age or an exact age.
      There is none, with the reason, when the finalized time is missing ("set not
      finalized"), has no time zone, is earlier than the created time, or is later than
      Qivot's capture time or the as-of time; also when the created time is missing or has no
      time zone, because the order cannot then be checked.
- [x] The assumption is stated in ADR 0014 and the verbose output: a value is measured before
      it is saved, which IQM does not document; it is an open question for IQM. ADR 0014
      records why the finalized time replaced the created time, citing the package files.
- [x] `snapshot ages` on an IQM snapshot shows the minimum age and explains why there is no
      per-value age. A `calibration_age` check is met when the minimum age is over the limit,
      and says the age is a minimum; otherwise it could not be evaluated, never "not met".

Commands (items 7, 8 and 9):

- [x] `snapshots`, `snapshot show`, `snapshot compare`, `snapshot ages` and `check` work on
      these snapshots, matched by component name through the footprint run's own map; a
      renumbered footprint still matches by name.
- [x] `check` selects an IQM snapshot whose `calibrated_at` is null (a test); the snapshot
      rule is unchanged.
- [x] A run on `iqm_fake_garnet` selects components of a `garnet` snapshot only under the
      stated rule (report, item 9), and the output says the fake is not a copy of the device;
      the fake's model inputs are never compared with the snapshot's metrics.

Identity and compatibility (item 10 and the tests):

- [x] The proposal on IQM's policy version is in the report. IBM output, IDs and golden files
      stay byte-identical.
- [x] Every command reads these snapshots the same in the IBM, IQM and core-only
      environments (cross-environment check).
- [x] What 0.3.0 does with a store containing them is tested and stated.
- [x] All gates in both environments, the cross-environment check and the neutral-wording
      check; docs updated.

## IQM-3: live read-only capture (user decision, 2026-12-31; DONE)

**Goal:** `qivot snapshot capture --provider iqm --backend garnet` reads one real IQM
quality-metric set, read-only, and stores it in a separate live store (ADR 0014 build plan
step 4, "Decision of 2026-12-30"). Built and tested offline with a fake client only; the user
runs the one live capture.

### IQM-3 acceptance criteria (from the user's step prompt, 2026-12-31)

Scope: no IBM or IQM service call by an agent, no upload, tag, push or merge; no token
handled, asked for or printed; `~/.qci-live`, `~/qci-archive`, `~/qivot-release` and any live
IQM store not opened; no edit to `site/`; no version change. This repository is public: no
real IQM value, count, date or received name. Branch: `feat/iqm-3-live-capture`, from `main`
at `4ca35c5`. User decisions of 2026-12-31 during the step: iqm-client's one device-list
request is allowed (below); an IQM age condition reads "more than 24 h old, by the set's
finalized time".

Command and server (decisions 1 and 2):

- [x] `qivot snapshot capture --provider iqm --backend garnet` captures from IQM. The flag is
      required for IQM; no provider is inferred from a device name. Without it (or with
      `--provider ibm`), IBM's behaviour is byte-identical. `--account` is refused with
      `--provider iqm`. Without the `iqm` extra the command exits 2 with the extra message.
- [x] The server is fixed to `https://resonance.iqm.tech`; no option changes it. When
      `IQM_SERVER_URL` is set to anything else, the command stops before connecting. The
      server and the device are printed before the first request.

Reads (rule 4):

- [x] One iqm-client `IQMServerClient`, built with no authentication argument, shared by the
      executor and the storage. Its construction sends iqm-client's own device-list request
      (`GET quantum-computers`; user decision of 2026-12-31), whose reply is never stored or
      printed. Then at most: the static architecture, the dynamic architecture and the
      quality-metric set, each once. No job, no calibration set, no retry, no poll. A test
      asserts that no other client method is called and that the client is built once.

Token (rule 5):

- [x] Only iqm-client reads the token, from `IQM_TOKEN` or `IQM_TOKENS_FILE`. With neither set
      (or both), the command stops before connecting. A test plants a token-like value in the
      environment, in every response and in every error: it never reaches the output, an
      error, a traceback, the store or the stored environment data.

Live store (rule 6):

- [x] The command refuses unless `QIVOT_HOME` is set, is not the per-user default store, and
      is not inside a git repository. It refuses a store that already holds another
      provider's snapshots. A new store folder is created readable only by the user (0o700);
      an existing folder that others can read is refused.

Consistency and sets (rule 7, decision 3):

- [x] When the two architectures disagree, when the set's calibration set ID differs from the
      dynamic architecture's, or when the calibration changed between the reads, nothing is
      stored and the command says why.
- [x] A set that is not finalized is refused, nothing is stored, and the message says to try
      again later. An invalid set is stored and marked invalid.

Messages (rule 8):

- [x] Clear messages for no token, a rejected token, an unknown device, no network, a rate
      limit and a response Qivot cannot read. Each keeps the error type and never prints a
      response body, a device list or the exception's own text.

Storing and output (rules 9 and 10):

- [x] Capturing the same set twice stores one snapshot and records both capture times, as for
      IBM.
- [x] After a capture: the device, the set's created and finalized times, how many values
      were read, unavailable and excluded, and that the data is for private use until IQM
      agrees in writing.

Wording, IQM only (rules 11 to 13); IBM output unchanged:

- [x] An IQM age check never says "dated more than 24 h before as of"; it says "more than
      24 h old, by the set's finalized time".
- [x] Summaries of IQM comparisons count unavailable parameters separately from compared ones.
- [x] How a non-finite value reaches Qivot from iqm-client is checked and recorded; it stays
      unavailable.

Security review of the branch (2026-12-31): the store check uses the directory the store is
opened in (`store_location`, no "~" expansion), and `qivot snapshot export` exports IBM
snapshots only, so a live IQM snapshot is never written as a fixture.

Follow-up after the user's live capture (2027-01-01; the user's prompt):

- [x] The live capture's yes/no findings are in ADR 0014, with no values, counts or set times.
- [x] Every redirect is refused and nothing is stored, through iqm-client's public
      `prepare_request_kwargs` (no private attribute); tested over real local HTTP, with a
      redirect to another host, to the same host and to plain http, and a test that fails if
      iqm-client stops sending these keyword arguments.
- [x] An empty or whitespace-only `IQM_TOKEN` or `IQM_TOKENS_FILE` counts as not set; the
      command stops before connecting.
- [x] An error status is reported by its code (429 a rate limit; 401 and 403 a rejected token)
      whatever its body.
- [x] An existing store folder others can read is refused and its permissions are not changed
      (the user's answer).
- [x] A check that names one version of an IQM metric (plain or `:herald=`) notes the other
      when it exists; versions are never combined or chosen. IBM output unchanged. What
      heralding means is not explained: IQM's public documentation does not say (ADR 0014).

Gates and report:

- [x] All gates in both environments, the cross-environment check and the neutral-wording
      check; docs updated; the exact commands for the user's one live capture, with the token
      entered at a hidden prompt and cleared afterwards, not run.

## Release 0.3.0 (user decision, 2026-12-30; done 2026-12-31)

**Goal:** publish the work since 0.2.0 (`qivot check`, IQM on simulated devices, comparison by
component name, the no-measurement rule, doctor and hub per provider) as 0.3.0, with the
release process of ADR 0009 section 8 and the pinned build environment. Branch
`chore/release-0.3.0`, from `main` at `aee5b00`. Part 1 prepares and rehearses; part 2
builds the release files from the merged commit and is the user's to approve. No agent tags,
pushes, merges or uploads. The MCP branches are not part of 0.3.0, and `site/` is not edited.

### Release 0.3.0 part 1 acceptance criteria (from the user's step prompt, 2026-12-30)

Records:

- [x] IQM-1b is marked done; the user's answers on its open questions and the decision of
      2026-12-30 on live IQM data are recorded here and in ADR 0014 (documentation only).
- [x] The IQM fixture README says that commit `0ae9677` is `9a65b5e` on `main`.
- [x] `qivot doctor` shows the IQM token line only where the `iqm` extra is installed.

Fix 6, the no-measurement rule:

- [x] The rule no longer looks for an operation named `measure`. It applies only when the
      adapter knows that no operation of the circuit that ran can write a classical bit,
      decided from what each operation is; when that is uncertain, the counts are kept.
- [x] Tested with IBM's `measure_2` (`MidCircuitMeasure`) as far as it can be tested
      offline. No IBM golden file changes.

Release content:

- [x] `__version__` is `0.3.0`. `CHANGELOG.md` has a `[0.3.0] - <date>` entry, with an empty
      `Unreleased` section above it, that covers `qivot check`, IQM on simulated devices,
      comparison by name, the no-measurement rule (including what changed for IBM), and the
      doctor and hub changes.
- [x] The README says how to install for IBM and for IQM, in separate environments that
      share one store, and has a short, tested IQM quickstart and a short, tested `qivot
      check` example with made-up limits. It states plainly: IQM support is for simulated
      devices only, with no live IQM data or hardware; `qivot check` runs only when you run
      it and sends no notification; the two extras cannot be installed together.
- [x] `[project.urls]` names the GitHub repository, `https://qivot.vercel.app/`, the
      changelog and the issue tracker.
- [x] README, docs, `NOTICE` and the package metadata hold no wording that 0.3.0 makes wrong
      ("IBM only", "test release", "unreleased" and the like); `site/` is not edited, and
      what the website needs is listed for the teammate.

Rehearsal (files in a temporary folder; not the release):

- [x] The wheel and the sdist are built once, with the pinned build environment, from a
      fresh clone of the committed branch tip; both hashes are recorded. `twine check
      --strict` and the archive test pass, and neither file holds IBM or IQM device data.
- [x] From the built wheel, in fresh environments outside the repository with an empty
      `HOME`: core only, the `ibm` extra and the `iqm` extra. Every README command is run
      exactly as written, and each exit code is recorded.
- [x] Upgrade: a store created by qivot 0.2.0 from PyPI is opened with 0.3.0, and every run
      reads the same. What 0.2.0 does with a store written by 0.3.0 is recorded.
- [x] All gates pass in both environments, with the neutral-wording check against
      `origin/main`.

Results (2026-12-30; ADR 0009, "Release 0.3.0 part 1 rehearsal"): wheel
`6cafe139…a366cbdf6` and sdist `04c33fdc…6a7c4b98` (hashes in full in
ADR 0009); archive test 10 passed; `twine check --strict` exit 0; no IBM or IQM device data;
README commands from the wheel on Python 3.13.18 and 3.12.16 with the expected exit codes
(`snapshot capture` not run: an IBM call); a 0.2.0 store reads the same in 0.3.0 (29 of 30
outputs byte-identical, `doctor` differing in the version and the iqm line), and 0.2.0
reads a 0.3.0 store with exit 0 everywhere, comparing IQM runs by index.

### Release 0.3.0 part 2 and the PyPI upload (done 2026-12-31)

ADR 0009, "Release 0.3.0 part 2: release build" and "PyPI upload of 0.3.0 and the outside
check".

- [x] Part 2: built once, with the pinned build environment, from a fresh GitHub clone of
      `main` at `7b4e9417adb134cf2b7c5dc1402a994567076bd9`, tree identical to the release
      branch's; both hashes equal the rehearsal's (wheel
      `6cafe139b5a5d40cc5755bf6e869c80366241cd51622c01ff92b093a366cbdf6`, sdist
      `04c33fdcae1b8f1cdab17f5d5bcab2143057ab20b86882f73d4933aa6a7c4b98`); archive test 10
      passed; `twine check --strict` passed.
- [x] TestPyPI skipped by the user's decision: 0.2.0 had already proved the upload process.
- [x] Uploaded to PyPI by the user on 2026-12-31 at 01:59 UTC (2026-12-30 in Toronto); tag
      `v0.3.0` on `7b4e9417adb134cf2b7c5dc1402a994567076bd9`. The changelog date stays
      2026-12-30.
- [x] Outside check (2026-12-31 from 02:01 UTC, Linux, Python 3.13): PyPI's hashes equal the
      release files'; fresh installs of core, `ibm` and `iqm` worked; runs and comparisons
      for both providers exited 0; all three environments read one store.

## Release 0.4.0 (user decision, 2027-01-01; done 2027-01-01)

**Goal:** publish the work since 0.3.0 (results across providers, the clearer comparison
summary, IQM quality-metric snapshots and checks, and live IQM capture) as 0.4.0, with the
release process of ADR 0009 section 8 and the pinned build environment. Branch
`chore/release-0.4.0`, from `main` at `ec9f3ab`. Part 1 prepares and rehearses; part 2
builds the release files from the merged commit and is the user's to approve. No agent tags,
pushes, merges or uploads. No IBM or IQM service call; no key or token handled;
`~/.qci-live`, `~/qci-archive`, `~/qivot-release` and `~/qivot-live-iqm` not opened; `site/`
not edited; nothing from the MCP branches. No live IQM data, statistics from it, set times or
received names anywhere: only made-up sets and the fakes. No new features: a bug found is
reported before it is fixed.

Out of 0.4.0: IQM pre-flight (`snapshot ages --workload` for IQM), which needs its own design
because stored IQM snapshots keep only component names. It becomes its own later step
(IQM-5 below). IQM-4's release part is replaced by this release.

### Order after 0.4.0 (user decision, 2027-01-01)

After release 0.4.0, in this order:

a. Record a finished job by its job ID, read-only, with import from a file.
b. Live runs: one small circuit, IQM first and then IBM.
c. Result alerts (M2b, then M2c).
d. PennyLane circuits, then finding a cause by changing one thing at a time.

Rules for live runs (step b): the user names the device every time; Qivot never picks or
recommends one; it shows the cost and waits for a yes; a spending limit applies; it never
resubmits a job; it saves the job ID immediately. Each of steps a to d needs its own design
and the user's approval. No hardware job is approved.

IQM-5 (IQM pre-flight, `snapshot ages --workload` against an IQM snapshot) is not in this
order; it needs its own design and approval (section "IQM").

### Release 0.4.0 part 1 acceptance criteria (from the user's step prompt, 2027-01-01)

Release content:

- [x] `__version__` is `0.4.0`. `CHANGELOG.md` has a `[0.4.0] - <date>` entry, with an empty
      `Unreleased` section above it, made from the Unreleased entries as 0.3.0 was, and
      checked against the real changes since `v0.3.0` (`git log v0.3.0..main`); anything
      missing is added.
- [x] The description in `pyproject.toml` and the docstring of `src/qivot/__init__.py` no
      longer say "execution intelligence"; they say, in the vision's meaning, that Qivot
      keeps a record of how each quantum result was made and the evidence to judge whether it
      can be trusted. `[project.urls]` exists (it does, since 0.3.0).
- [x] The README is true for 0.4.0: every sentence that 0.4.0 makes false ("IQM, on
      simulated devices only", "Qivot reads no live IQM data", "no Qivot command uses an IQM
      service" and the like) is found and corrected, keeping the true part that Qivot runs
      nothing on IQM hardware.
- [x] The README has a short section on comparing an IBM run with an IQM run: what is
      compared, what is not, and why the two providers' calibrations are not comparable.
- [x] The README has a short section on live IQM capture: the separate private
      `QIVOT_HOME` outside any git repository; the token read by iqm-client, never by Qivot;
      one read-only capture with no retries; IQM dates no individual value, so Qivot gives
      only a minimum age.
- [x] The README states that a user's IQM data is covered by the terms of their own IQM
      account, that they should read those terms before sharing, publishing or using it
      commercially, and that Qivot gives no permission, linking
      `https://resonance.iqm.tech/terms-of-use`, without interpreting the terms.
- [x] `docs/product.md`, `docs/architecture.md`, `docs/data-model.md` and the CLI help are
      checked for statements 0.4.0 makes wrong, and corrected.

Plan:

- [x] The user's decision of 2027-01-01 on the order after 0.4.0 is recorded here (section
      "Order after 0.4.0"), with the rules for live runs and that each step needs its own
      design and approval, and that no hardware job is approved.
- [x] IQM pre-flight is recorded as its own later step (IQM-5), and IQM-4's release part is
      marked replaced by this release.

Rehearsal (files in a temporary folder; not the release):

- [x] The wheel and the sdist are built twice, each time with the pinned build environment
      from a fresh clone of the committed branch tip; the two builds' hashes are compared and
      recorded.
- [x] The files' contents are inspected for private data, local paths, tokens and stray
      files; the archive test and `twine check --strict` pass.
- [x] In new virtual environments outside the repository, with `PYTHONPATH` unset and
      temporary stores: core only, `qivot[ibm]` and `qivot[iqm]`, on Python 3.12 and 3.13.
- [x] Every README command that needs no account is run exactly as written, with its exit
      code recorded.
- [x] An IBM fake run and an IQM fake run in one store are compared from both environments.
- [x] A made-up IQM set is read by `snapshots`, `snapshot show`, `snapshot compare`,
      `snapshot ages` and `check`.
- [x] `snapshot capture --provider iqm` with no token set refuses, makes no network request
      and stores nothing; it is never tried with a token.
- [x] Upgrade: stores made with the published 0.2.0 and 0.3.0 are opened with 0.4.0, and
      their records, IDs and comparisons are unchanged.
- [x] The reverse: a 0.4.0 store opened with 0.3.0; exactly what happens is recorded, and any
      limit is documented in the changelog.
- [x] The full test suite, ruff, mypy `--strict` and the cross-environment script pass in
      both environments.
- [x] ADR 0009 holds the rehearsal record; the report lists the website changes for 0.4.0
      (page, current sentence, new sentence), including "workload routing" in
      `site/index.html` if it is still there, without editing `site/`.

Results (2027-01-01; ADR 0009, "Release 0.4.0 part 1 rehearsal"): built twice from
`5fadcab`, byte-identical: wheel `89829c1f…a798fa7dc`, sdist `5bb3f3be…ae8f` (superseded:
see the rebuild below); archive test 11 passed; `twine check --strict` passed; no device data, local path,
account name or token. README commands from the wheel on Python 3.13.18 and 3.12.16 with the
same exit codes (`snapshot capture --backend ibm_fez` not run: an IBM call); the IBM-IQM
comparison equal in the `ibm`, `iqm` and core-only environments; the made-up IQM sets read
identically in all three; `snapshot capture --provider iqm` without a token exits 2, with no
network event and nothing stored. Stores of 0.2.0 and 0.3.0 read the same in 0.4.0 (records,
snapshots and same-provider comparison IDs unchanged; IBM-IQM pairs now under
`qci.compare.v4`). 0.3.0 reads a 0.4.0 store without an error, with the limits the changelog
states. Gates: ruff and mypy `--strict` in both environments, pytest 1726 passed (IBM) and
1397 passed (IQM), the cross-environment script 108 of 108 identical.

User answers of 2027-01-01 to the part 1 questions: (1) fix the `doctor` wording that says
IBM's capture needs the `ibm` extra; (2) the changelog date stays 2027-01-01; (3) the
website's "shared standard" step goes on the website list as a future idea, not a feature;
`site/` is not edited.

- [x] `qivot doctor` says that IBM's `snapshot capture` needs the `ibm` extra and does not
      imply that `snapshot capture --provider iqm` does; the saved-IBM-account line says the
      same (commit `a364a12`); tests updated; no other behavior change.
- [x] Rebuilt twice from fresh clones of `a364a12` with the pinned tools, byte-identical:
      wheel `e60439c7…e4fcbd6a8`, sdist `94415ea2…3bea8f68991` (in full in ADR 0009, "Release
      0.4.0 part 1: rebuild after the doctor wording fix"); archive test 11 passed; `twine
      check --strict` passed; clean installs of core, `ibm` and `iqm` on Python 3.12 and 3.13
      with `doctor`, one run per provider and the IBM-IQM comparison, all exit 0. The upgrade
      and reverse tests are not repeated: no store or comparison code changed.

### Release 0.4.0 part 2: the release build (user approval of 2027-01-01; done)

ADR 0009, "Release 0.4.0 part 2: release build"; ADR 0014, "Decision of 2027-01-01".

- [x] Built once, with the pinned build environment, from a fresh GitHub clone of `main` at
      `ab9a237356f206fecaeda270130b722b9cbe98eb` (tree `a70198bd…`, identical to the release
      branch's tip), into the new, empty folder `~/qivot-release-0.4.0`; `~/qivot-release`
      not opened.
- [x] Both hashes equal the rehearsal's: wheel
      `e60439c7fb5b4b071adedd63a21cf054ae519785c397304367be905e4fcbd6a8`, sdist
      `94415ea2fe06f269ae8891f84ba2a23a9a77cb7ce927fc1a822e3bfea8f68991`.
- [x] Archive test on those files: 11 passed. `twine check --strict`: passed for both.
- [x] The user's decision of 2027-01-01 is recorded: 0.4.0 ships with live IQM capture
      although IQM has not answered the question about its terms, which stays open (ADR 0014
      section i); the rule on live IQM data is unchanged.
- [x] Upload to PyPI and tag `v0.4.0` on `ab9a237`: done by the user.

### Release 0.4.0: PyPI upload, tag and outside check (done 2027-01-01)

ADR 0009, "PyPI upload of 0.4.0 and the outside check".

- [x] TestPyPI skipped, as for 0.3.0.
- [x] Uploaded to PyPI by the user on 2027-01-01 (PyPI: wheel 21:05:51 UTC, sdist 21:05:52
      UTC); PyPI's hashes and sizes equal the release files'.
- [x] Tag `v0.4.0`, annotated and unsigned, on `ab9a237356f206fecaeda270130b722b9cbe98eb`,
      tagged 2027-01-01 16:06:20 -0500. The changelog date stays 2027-01-01.
- [x] Outside check (2027-01-01, Linux, Python 3.12): both files from PyPI have the recorded
      hashes; fresh installs of core, `ibm` and `iqm` passed `doctor`; one `fake_fez` and one
      `iqm_fake_garnet` run succeeded, and all three environments compared them with exit 0
      and the same result-distribution line; live IQM capture with no token exited 2 and read
      nothing.
- [x] `main` is `0.5.0.dev0`; the README keeps naming 0.4.0.

## Deferred backlog (unplanned order)

None of these is scheduled. M0.5 stays unscheduled. The rest have no planned order:

- M0.5: archival and richer measurement (details below).
- Pre-run estimate, the "modeled no-error probability", a labeled `MODEL_PREDICTION`
  (designed in M1.6e, [ADR 0012](docs/adr/0012-modeled-no-error-probability.md), accepted
  2026-12-26). Unscheduled until a user asks for a pre-run estimate (user decision,
  2026-12-26). Then, in order, each with its own approval: M1.6f, the core computation and
  the offline validation (stage 1, no command); M1.6g, hardware validation (stage 2), which
  also needs approval of any hardware use (the device, sessions and 180 s cap in the ADR are a
  proposal only); M1.6h, the command, only if M1.6g's keep/drop rule keeps the method.
- Device-wide gate-set and qubit-count differences between a fake and its live device
  (removed from M1.4b at the ADR 0007 review, 2026-10-16).
- Summarize footprint differences by magnitude (relative and absolute), not only counts;
  under exact comparison nearly every re-measured continuous value counts as changed
  (M1.4c, 2026-10-16). Now scheduled in R1b (ADR 0009 section 6).
- A Hellinger sampling floor.
- Lift the one-classical-register limit of the distribution comparison (user decision,
  2026-12-31, cross-provider step): today two runs with several registers are
  `not_comparable`, on one provider or two. A later design states how several registers are
  compared, needs a new policy version, and fixes the width check, which pools the widths of
  all registers ("bitstring widths differ" for registers of different sizes). Repeated by the
  user on 2026-12-31 (clear-result-summary step).
- Give `qci.compare.v3` the clearer logical-circuit mismatch reasons that v4 gives (added
  2026-12-31 by the user): v3 says only "logical circuit changed (OpenQASM 3 text differs)"
  or "logical circuit OpenQASM 3 unavailable"; v4 names a missing export with the exporter's
  error, or texts that differ. The reasons are in the JSON, so this needs a policy decision
  (a new policy version, or a documented exception) before it is built.
- A way to try `qivot snapshot ages` without an IBM account (added 2026-12-26 by the user):
  clearly made-up calibration data, labeled synthetic wherever it appears, never IBM data
  (D29), so a new user can see the report before capturing a snapshot.
- Reduce the size of the `ibm` extra (added 2026-12-26 by the user): a new install resolves
  66 packages, about 600 MB, including pandas, matplotlib and plotly, which
  `qiskit-ibm-runtime` 0.50.1 requires (ADR 0009 Findings, release 0.2.0).
- Compare a rewritten circuit with a baseline group (added 2026-12-26 by user decision on
  ADR 0013 Q2): a candidate whose logical circuit differs from the group's, for example a
  refactored or re-decomposed circuit with the same observable, is not checkable in M2. A
  later design would state what makes the observable comparable across circuits and how
  the user declares it. Not scheduled.
- Add `[project.urls]` to `pyproject.toml` at the next version bump (added 2026-12-28 by the
  user): the released 0.2.0 metadata has none, and the repository may now be public (ADR 0009,
  section 1, "Project URLs").
- A clearer message when IBM rejects the login (added 2026-12-28 by the user). A failed
  capture prints IBM's client message "Unable to retrieve instances. Please check that you are
  using a valid API token", which the client also gives for a network problem or a blocked
  account. Say that the key, the network or the account itself may be the cause, without
  printing any secret.
- A store file that is not SQLite at all (added 2026-12-26 by the user, from the M2a
  report): every read-only command (`qivot runs`, `qivot show`, `qivot compare`,
  `qivot snapshots`, `qivot snapshot show`, `qivot snapshot export`, `qivot snapshot compare`,
  `qivot snapshot compare-run`, `qivot snapshot ages`, `qivot check`, and `qivot doctor`'s
  store check) prints a raw SQLAlchemy traceback ("file is not a database") instead of a
  `DamagedStoreError` and exit 1. Damage to a SQLite store (missing tables or version rows)
  is already reported cleanly. Not fixed in M2a.
- Old-goal wording outside the docs (added 2026-12-26 by the user, after the vision update):
  replace "execution intelligence" in `pyproject.toml` (`description`) and in the docstring
  of `src/qivot/__init__.py` at the next version bump, since the description is part of the
  release files' metadata; and, as a separate website change, "workload routing" in
  `site/index.html`. Neither may present device selection or routing as a Qivot goal.
- A device filter for the hub's "Calibration ages" snapshot picker (added 2026-12-25 by the
  user after M1.6d-hub): with several hundred stored snapshots, choose a device first or
  filter the list by device. Unscheduled.
- qivot-pqc (added 2026-12-25): a separate add-on, not part of the `qivot` package, that
  records which key exchange a server actually negotiates with several client profiles,
  compares two such records, and reports a silent fallback from a post-quantum to a
  classical key exchange. Only for servers the user owns or is authorized to test. Before any
  design: evidence of demand from security teams, then its own ADR.
- Error-correction experiment records (added 2026-12-25): record a QEC experiment's code,
  distance, rounds, decoder and decoder version, the calibration snapshot the decoder used and
  its age, and the logical error rate with intervals. Qivot records and compares these; it
  ships no decoders or codes of its own. Before any design: evidence of user demand, then its
  own ADR.
- Resource-estimate comparison (added 2026-12-25): run existing resource estimators on the
  same inputs and report the range of their estimates and the assumptions behind each. Qivot
  ships no estimator of its own. Before any design: evidence of user demand, then its own ADR.
- With openqasm3 1.0.1, a parse error can carry an empty message, so the footprint reason
  reads `OpenQASM 3 parse failed: ` with nothing after it (found in R1c, 2026-12-24; left
  as is by user decision).
- compare-run goldens depend on the Qiskit transpiler; revisit (recorded fixture or pinned dev
  environment) when Qiskit is upgraded. (R1b, 2026-10-20: `tests/golden/cli/compare_run/`
  pins a seeded `fake_fez` run whose footprint comes from the installed transpiler; a
  golden that differs says so and how to regenerate and review.)
- Test suite runtime (about 2 min 20 s): consider parallel test execution or separating slow
  tests. (R1b, 2026-10-20.)
- Chi-square tests.
- Multiple registers and FDR.
- Run-recorded observables (schema v2; D18).
- Probe runs as ordinary runs (research H3).
- Live hardware execution.
- Rename `sampling_floor_requires_distinct_simulator_seeds` to reflect that it also governs
  observable difference intervals, at the next policy bump made for another reason.
- Invariant: per-register counts sum to `total_shots` for succeeded runs. Verify every stored
  run satisfies it before adding a validator, because validators also run when old records
  load.
- At the next policy bump, treat a register with no counts as `not_comparable` in the
  distribution gate (currently it crashes the sampling floor; unreachable through the Qiskit
  adapter).
- Evidence-based attribution.
- Repeated executions and experiment grouping (D7).
- More providers.
- A short guide for capturing IQM quality metrics once a day, after the device's evening
  calibration, run by the user (added 2027-01-01 by the user). No scheduling code.
- Other IQM QNDness metrics (added 2027-01-01 by the user): review them if IQM publicly
  documents how they are defined. `qndness.repeatability` is already on the list and is not
  the same quantity; the others stay excluded until then.
- Circuits written in PennyLane (added 2026-12-31 by the user), run through the existing
  providers. PennyLane writes results with wire 0 on the left, the opposite of Qiskit, so its
  counts convention must be declared and proven first. Start with circuits that return
  counts. Recording runs made through PennyLane's own devices is a later, separate step.
- Import runs from a file (added 2026-12-31 by the user): circuit, counts and details supplied
  by the user, labelled as imported.
- Third-party provider packages, found when installed (added 2026-12-31 by the user). Only
  after a third vendor that does not depend on Qiskit. They must pass the shared conformance
  tests, and unproven ones are labelled "not verified by Qivot".
- Widen the `qiskit-ibm-runtime<0.51` cap (ADR 0009 section 2) only after checking each new
  version against the behavior Qivot depends on: historical requests, account handling,
  logging and redaction.
- Summary-first text output for `qivot show` and `qivot snapshot show` (ADR 0009 section 6 covers
  only the three comparison commands).
- IQM adapter as the second provider, before CUDA-Q (user decision, 2026-12-28). Design
  first: ADR 0014 (step IQM-design, section "IQM" above).
- CUDA-Q adapter, after IQM (user decision 2026-12-28; before, the second provider after M2,
  user decision 2026-12-26): tests vendor neutrality; needs a Linux NVIDIA-GPU environment
  for GPU features.
- Run provenance: record simulator method, device (CPU or GPU) and numerical precision.
- Watch item: NVIDIA Ising (AI calibration and decoding) and NVQLink: relevant to
  calibration and decoder provenance in the error-correction era (ADR 0006); revisit with
  operator customers.
- Long-term backend snapshot history beyond M1.3's forward-only capture log, such as
  historical capture by datetime (D10; ADR 0005). Historical capture is now sketched in M1.5.
- Research datasets. See `docs/research.md` and `docs/product.md`.
- Revisit data version control tooling (for example DVC) when there are multiple datasets,
  collaborators, or a storage location D29 permits.

### M0.5: Archival and richer measurement (deferred, not started)

- A content-addressed blob store under `.qci/objects/`.
- Archival of raw QPY, QASM and provider payloads. Inline `provider_raw` moves to blob
  references, which requires a `schema_version` bump and an explicit upcast.
- Fuller provenance: complete installed-package list, diff hash and source snapshot.
- An ideal distribution by exact statevector for small circuits, plus Hellinger fidelity and
  TVD, all labeled `calculated` with method versions.
- Golden fixtures, serialization round-trip tests, and a provider contract suite run against
  both the Qiskit adapter and an in-memory adapter.

---

## Open decisions

None of these are settled. Each one should be resolved by an ADR when it becomes blocking.

| # | Question | Current position |
|---|---|---|
| D1 | What is the canonical identity of a circuit or workload? | Unresolved. M0 preserves the inputs and defines no identity. See `docs/data-model.md`. |
| D2 | Workload contract: `build()`, a decorator, or observe mode wrapping user code? | M0 uses `build()`. The rest is open. |
| D3 | What does "reproducible" mean? | A reconstructable record. Identical results are expected only for seeded simulators. |
| D4 | Should raw payloads stay inline or move to blobs? | Inline in M0, measured at about 560 KB per `fake_sherbrooke` run. Blobs in M0.5, where identical snapshots should also dedupe. |
| D5 | Project-local or user-global store? | **Resolved 2026-10-20 (R1b, branch `feat/r1b-packaging`):** a per-user store (`~/Library/Application Support/qivot` on macOS, `%LOCALAPPDATA%\qivot` on Windows, `$XDG_DATA_HOME/qivot` or `~/.local/share/qivot` elsewhere), `QIVOT_HOME` still overriding, `qivot where` printing the path, and existing `./.qci` stores never moved (a stderr note gives the `QIVOT_HOME` setting). Decided in [ADR 0009](docs/adr/0009-packaging-and-first-run.md) section 3. Before R1: project-local `.qci/` with a `QIVOT_HOME` override. |
| D6 | Migration tooling? | Hand-rolled when the first migration exists. Alembic waits for hosted storage. |
| D7 | Multiple circuits, sweeps and repeated executions per run? | One circuit per run in M0. The modeling is open. |
| D8 | Why does `SamplerV2` warn on fake backends? | **Resolved.** It is a `DeprecationWarning` from qiskit-ibm-runtime 0.50. M0 uses `qiskit.primitives.BackendSamplerV2`. The client-side `executor_sampler.Sampler` targets IBM cloud execution and should be re-evaluated when live hardware is added. |
| D9 | Package manager? | pip and venv for now. uv may be adopted later. |
| D10 | How should backend snapshots be modeled over time, as history versus a point capture? | M0 stores a point capture per run. History modeling is open. |
| D11 | Should a workload that fails to load be recorded as a run? | M0 records nothing and exits with code 2. Open. |
| D12 | Transpiled summaries report all 127 device qubits. Should Qivot also record the active qubit set? | **Resolved by M1.** The compare-time physical footprint lists exactly the referenced physical qubits. |
| D13 | Should the footprint be captured at run time from the native circuit? | Not in M1, which derives it from stored QASM3 per ADR 0004. Revisit with QPY in M0.5. |
| D14 | How should IBM `general` pairwise calibration (`jq_6272`, `zz_6272`) map to qubit pairs? | The key encoding is ambiguous, so the data is excluded from footprint scoping and reported as excluded. Open. |
| D15 | Should delay operations count as relevant hardware with unavailable calibration? | Yes in M1, conservatively. Delay has no provider calibration, so a footprint containing delays makes `relevant_hardware_changed` null. Open. |
| D16 | Should a numerical tolerance apply to calibration value equality? | No. M1 uses exact equality and reports raw deltas. Open. |
| D17 | Who is the initial customer: HPC centers operating QPUs, or teams running error-mitigated experiments? | Unresolved. This is a product decision with no code impact yet. |
| D18 | Where are observables declared? | Compare-time now (M1.2). Workload-declared intent in the run record later, which requires schema v2. Open. |
| D19 | How should standalone calibration snapshots be stored, and how is their history kept? | **Resolved by [ADR 0005](docs/adr/0005-live-calibration-snapshots.md).** An insert-only snapshot store beside the runs table, deduplicated by content hash. History is a forward-only capture log. Measurements are stored as generic rows with adapter-defined resource identifiers, and the raw payload is kept. |
| D20 | Run comparison does not check that baseline and candidate units agree. | Open. Fix at the next policy bump. Snapshot comparison (M1.3c) will report a unit mismatch as `not_comparable` for that parameter and never converts units (ADR 0005 section 7). |
| D21 | Historical calibration backfill. | **Resolved by M1.5b (2026-10-18, [ADR 0008](docs/adr/0008-historical-backfill.md) Findings).** `properties(datetime=...)` is honored on `ibm_fez`, `ibm_kingston` and `ibm_marrakesh` at 1, 7, 30, 90, 180 and 365 days back: every returned document is older than the requested time by at most 1 h 41 min, monotonic, and repeatable, and 5 of 6 cross-checks against stored captures match. The sixth shows publication lag (at least 5 min 33 s), so backfilled history is documents by stamp time, not what a user would have seen at a given time. `configuration()` has no history. Backfill (M1.5c) was gated on the user's terms-of-service check, recorded 2026-10-18 (ADR 0008 section 6): personal, local research use only (D29). |
| D22 | The calibration reader ignores `measure` gate entries (`gate_error`, `gate_length`, `threshold`). Should snapshot comparison report them? | Open. Out of scope for M1.3b and M1.3c. Observed on `ibm_fez` (ADR 0005, section 6). M1.5d (2026-10-19, exploratory): `measure` `gate_error` has statistics identical to `readout_error` on all 15 footprint qubits in both data sets, which is evidence that it duplicates `readout_error` there ([results](docs/experiments/2026-10-calibration-history.md#c-exploratory-observations-not-pre-registered)). |
| D23 | Run comparison reports unchanged parameter values the same way whether or not they were re-measured; make the distinction at the next policy bump. | Open. Snapshot comparison (M1.3c) makes the distinction; run comparison output stays unchanged until the next policy bump. |
| D24 | Some provider parameters are not physically measured: virtual gates such as `rz` (IBM reports `gate_error` 0 and `gate_length` 0, dated with the document timestamp) and configured durations such as `gate_length`. Their date can change without a measurement. | Open. Classify them through an explicit adapter list and exclude them from the "re-measured, same value" evidence. Observed in the first live comparison (ADR 0005, section 6). Supported by M1.5d P4 (2026-10-19): on 3,305 of 3,305 (document, footprint qubit) pairs on three devices, `rz` `gate_error` is exactly 0 and dated with the document's stamp, so `rz` is never physically measured. The adapter list can proceed in a future step. Designed in [ADR 0011](docs/adr/0011-footprint-calibration-ages.md) section 4 (accepted 2026-12-25): `NON_MEASUREMENT_PARAMETERS` in the IBM adapter, used by M1.6 ages; run and snapshot comparison are unchanged. |
| D25 | Report, for a footprint, the age of each relevant measurement at capture time and the oldest one, as a calculated value. | Open. Scheduled in M1.6. In the first live comparison, values that were not re-measured were about 1 h (T2) to about 22 h (cz) old at the later capture. Informed by M1.5d (2026-10-19, exploratory): over one week on three devices, `T1`, `T2`, `sx` and `cz` were re-measured about daily, and `readout_error`, `prob_meas*` and `init_error` every 1.3 to 4.9 h on most series, so measurement ages depend on the parameter. Designed in [ADR 0011](docs/adr/0011-footprint-calibration-ages.md) (accepted 2026-12-25): two ages (at capture and at an explicit as-of time), per-parameter oldest and median, context from the user's stored snapshots only. |
| D26 | Show units in the text renderer (T1 and T2 in microseconds, lengths in nanoseconds). | Open. Checked on 2026-10-10: the JSON carries `unit` on every `hardware.shared_resource_parameters` entry (`us`, `ns`, or null for dimensionless values and unit mismatches). `unchanged_values` and `error_values_at_one` entries have no unit field. The text renderer shows the unit only on changed lines. `qivot snapshot compare-run` (M1.4b, ADR 0007) shows the unit on every value line. |
| D27 | Research: estimate the noise in provider calibration estimates by tracking the same parameter across many recalibrations. | Partially addressed by M1.5d (2026-10-19, [results](docs/experiments/2026-10-calibration-history.md#results)). IBM publishes no uncertainty for these estimates: each parameter carries only `name`, `value`, `unit` and `date`. A `changed` value means only that the reported value changed. The spread across re-measurements is now quantified on 15 footprint qubits over one week (P1: median `T1` CV 0.19 to 0.27; `readout_error` CV and `d / m` larger on every device). Physical change and estimation noise are not separated. |
| D28 | Historical snapshots have no configuration (ADR 0008 section 3): `qivot snapshot compare` with `--allow-footprint-backend-mismatch` lists every footprint resource as missing, and `elapsed_between_captures` is the difference of request times. | Open. Raised in M1.5a. Comparison code is unchanged in M1.5. Decide in a later step whether presence for a historical snapshot may use another snapshot's configuration, and how elapsed time is reported for lookups. |
| D29 | Review the IBM Quantum service agreement for redistribution of calibration data and commercial use under the Open Plan before any public release, hosted service, or shared dataset. | Open. Raised 2026-10-18 by the terms finding in [ADR 0008](docs/adr/0008-historical-backfill.md) section 6: M1.5c proceeds for personal, local research use only, and backfilled data is never committed to the repository or redistributed. The committed M1.5d manifest contains, per backfilled document, IBM's last_update_date and Qivot's content hash, but no parameter values. These are treated as identifying metadata, not IBM data content; if the D29 review concludes otherwise, the provider_stamp column is removed. Split into five questions on 2026-12-25 (user decision), D29(a) to D29(e) below; only D29(a) gates the PyPI release (R1d, [ADR 0009](docs/adr/0009-packaging-and-first-run.md)). The built packages contain no IBM data, enforced by an archive test. The repository is made private until D29 is resolved (user decision, 2026-10-20); since 2026-12-25, until D29(c) is resolved. Mitigating fact, not a resolution: Qiskit's own fake backends distribute equivalent IBM calibration snapshots under Apache-2.0. User decisions of 2026-12-28 (not answers from IBM): D29(a) no longer gates PyPI, and D29(c) is settled for the current files, so the repository may be public; D29(b), (d) and (e) stay open. |
| D29(a) | May the `qivot` package be published on PyPI? It holds no IBM data (archive test). | **Resolved 2026-12-28 by user decision, not an answer from IBM:** D29(a) no longer gates PyPI. The package is the project's own code and holds no IBM data. The user uploaded the frozen 0.2.0 files to PyPI on 2026-12-28, after checking both hashes and that the name was unclaimed, and it installed in a fresh environment ([ADR 0009](docs/adr/0009-packaging-and-first-run.md) Findings). Until then: open, awaiting IBM's written answer (2026-12-25); first PyPI release 0.2.0 or later, not the frozen 0.1.0 (user decision, 2026-12-26). |
| D29(b) | May users use Qivot commercially with their own IBM Quantum accounts? | Open, awaiting IBM's written answer (2026-12-25; still open by user decision, 2026-12-28). |
| D29(c) | May a public repository hold the committed `ibm_fez` calibration fixture? | **Settled for the current files 2026-12-28 by user decision, not an answer from IBM:** the IBM fixture is removed from the current files and replaced by a synthetic one with made-up values (branch `chore/public-ready`, ADR 0005 section 5), and the repository may then be public. Older commits still contain the capture; the user accepts that for now, and if IBM objects, it is removed from the history. Until then: open, awaiting IBM's written answer (2026-12-25), with the repository private. |
| D29(d) | May aggregate statistics derived from IBM calibration data be published? | Open, awaiting IBM's written answer (2026-12-25; still open by user decision, 2026-12-28). |
| D29(e) | May Qivot be offered as a hosted service that reads IBM calibration data? | Open, awaiting IBM's written answer (2026-12-25; still open by user decision, 2026-12-28). |
