# Changelog

All notable changes to this project are documented in this file. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow the rules in
ADR 0009, section 8: before 1.0, a minor version for any change to the command surface, an
exit code, a JSON shape or a store schema, and a patch version otherwise.
`ComparisonPolicy.version`, `ENGINE_VERSION` and the store schema versions are independent of
the package version; an entry names any of them that change.

## [Unreleased]

## [0.4.0] - 2027-01-01

Results across providers, a clearer comparison summary, IQM quality-metric snapshots and
checks, and live, read-only IQM capture into a separate private store. Qivot runs nothing on
IQM hardware: `qivot run` uses IQM's fake (simulated) devices only. The `ibm` and `iqm`
extras still cannot be installed in the same environment.

### Added

- Results across providers: `qivot compare` compares the result distribution and observables
  of an IBM run and an IQM run when both providers declare a counts convention and the two
  are equal (`adapters/<provider>/counts.py`; ADR 0014, "Cross-provider results"). Each
  declaration is proven by the shared conformance tests on the provider's fakes, with an
  asymmetric register and registers of different sizes, against a flipped declaration. The
  circuits must have equal logical OpenQASM 3 text; the output names a missing export with
  the exporter's error, or text that differs, which can mean different circuits or one
  circuit written differently by two Qiskit versions. Hardware and footprint stay not
  comparable across providers. Runs stored by 0.3.0 compare without being rewritten.
- IQM quality-metric snapshots, offline (IQM-2; ADR 0014): a quality-metric set becomes an
  immutable snapshot holding the set, its calibration set ID and the component names, never
  the calibration set. `snapshots`, `snapshot show`, `snapshot compare`, `snapshot ages` and
  `check` read these snapshots by component name. Only names on Qivot's closed list
  (`qivot.iqm.metric_names.1`) count; others are excluded and reported. Invalid, missing and
  invalid-set values are unavailable with their reasons; units are kept as given;
  provider-reported uncertainty is shown with `--verbose` and in JSON. IQM dates no value:
  Qivot shows the set's created and finalized times, and a minimum age, "at least X old (from
  the time IQM finalized the set)", which a `calibration_age` check uses only to report a
  condition met. The test data is made up. IBM output, JSON and IDs are unchanged.
- Live IQM capture (IQM-3; ADR 0014): `qivot snapshot capture --provider iqm --backend
  garnet` reads the current calibration set's quality-metric set once, read-only, from
  `https://resonance.iqm.tech` (no option changes the server), through one iqm-client client
  that reads `IQM_TOKEN` or `IQM_TOKENS_FILE` itself: iqm-client's device-list request, then
  the static architecture, the dynamic architecture and the set, with no retries. It stores
  only in a separate live store (`QIVOT_HOME`, not the default store, outside any git
  repository, private, with no other provider's snapshots), refuses a set that is not
  finalized and responses that disagree, stores an invalid set marked invalid, and prints
  errors by type without a response body. Without `--provider iqm`, `snapshot capture` is
  IBM's, unchanged. `qivot doctor`'s IQM token line names the command. Every redirect is
  refused, an error status is reported by its code alone, and a blank token variable counts
  as not set.
- IQM checks: a calibration check that names one version of a metric (plain or with a
  `:herald=` suffix) notes the other when the snapshot reports it; versions are never
  combined.
- A run on an IQM fake selects the components of an IQM device's snapshot in `snapshot
  compare`, `snapshot ages` and `check` only with `--allow-footprint-backend-mismatch` (in
  `snapshot compare`), a listed pairing (`iqm_fake_garnet` with `garnet`) and every footprint
  component named in the snapshot; the output says the fake is not a copy of the device.
- `qivot snapshot capture --provider iqm` exit codes: 2 when it refuses before connecting
  (the `iqm` extra missing, `--account` given, `IQM_SERVER_URL` naming another server, no
  token variable or both, a store that is not a separate live store) or when the responses
  disagree or the set is not finalized; 1 when a read fails. Nothing is stored in either case.
- `ComparisonPolicy.version` `qci.compare.v4`, used only for a pair of runs of two providers
  that both declare a counts convention; the policy is chosen per pair. It replaces v3's
  same-provider rule with equal declared counts conventions, adds the conventions to
  `comparison_id` and to the new JSON field `counts_conventions`, and adds limitations, among
  them that the sampling floor and intervals assume independent shots from a stable device.
  Every other comparison keeps `qci.compare.v3`, `ENGINE_VERSION` is unchanged, and their
  output and IDs are byte-identical.

### Changed

- IQM output only: an IQM age condition reads "more than N h old, by the set's finalized
  time", never "dated ... before as of"; summaries of IQM comparisons count unavailable
  parameters apart from compared ones. IBM output is unchanged.
- The `qivot compare` summary and the interactive hub say whether a `changed` result
  distribution is within or above the sampling floor, from the TVD and the floor's p95
  already computed (for example `result distribution: changed, within the sampling floor
  (tvd 0.021, p95 0.037)`), with one sentence below that gives the Monte Carlo p-value
  already computed as a percentage: "sampling alone gives a difference at least this large
  about 28% of the time; this does not show the runs are the same", or, above the floor,
  "... about 1.2% of the time; this does not say why the results differ". The percentage
  assumes both runs sampled one shared underlying distribution; it is not the probability
  that the runs are the same. Whole percents from 10%, one decimal below, "less than 0.1%"
  below 0.1%; near the cutoff, rounding never makes a within and an above result show the
  same percentage. A TVD equal to p95, up to the p-value's tie tolerance of 1e-12, is
  within. A `changed` observable says whether its 95% interval includes 0 ("sampling alone
  can give a difference this large") or excludes it ("sampling alone rarely gives a
  difference this large"); it gets no percentage, because an interval has no p-value.
  Without a floor, an interval or a p-value, the output says so and gives the reason. When
  the floor and an interval point different ways, a note shows both and chooses neither.
  Text only: statuses, `--json`, comparison IDs, `ComparisonPolicy.version`,
  `ENGINE_VERSION`, stored data and the `--verbose` full text are unchanged.
- `qivot snapshot export` exports IBM snapshots only. A snapshot of any other provider, a live
  IQM snapshot included, exits 1 and nothing is written: live IQM data stays in the local
  store.
- `qivot doctor` names IBM's capture where it says which commands need the `ibm` extra ("qivot
  snapshot capture for IBM (--provider iqm needs the iqm extra instead)") and where it notes
  a missing IBM account file ("qivot snapshot capture and backfill for IBM need an account …
  (IQM uses no saved account)"). Text only; outcomes and exit codes are unchanged.

New identifiers: `ComparisonPolicy.version` `qci.compare.v4` (for cross-provider pairs only),
the IQM metric list `qivot.iqm.metric_names.1` and the extraction method
`qivot.iqm.observations` (version 1). No change to `qci.compare.v3`, `ENGINE_VERSION`
(`qci.compare.engine.4`), the run and snapshot record schemas, or the store schemas: 0.4.0
opens stores written by 0.2.0 and 0.3.0 without changing them. A pair of runs of one provider
keeps its comparison ID and JSON; a pair of an IBM run and an IQM run, `not_comparable` in
its result distribution before, is now compared under `qci.compare.v4`, with a new ID.

Qivot 0.3.0 reads a store written by 0.4.0 without an error and without changing it, with
these limits: it shows an IQM quality-metric snapshot without the set's details; it reports
`snapshot compare` and `snapshot ages` on such a snapshot as unavailable ("no snapshot
comparison support" or "no footprint age support for provider 'qiskit_iqm'") and a check on
it as not evaluated (exit 4); and it reports the result distribution of an IBM-IQM pair as
not comparable. Qivot 0.2.0 has these limits too and has no `qivot check`.

## [0.3.0] - 2026-12-30

`qivot check`, IQM on simulated devices, comparison by component name, one rule for circuits
with no measurements, and `doctor` and the hub per provider. IQM support is for IQM's fake
(simulated) devices only: no live IQM data and no IQM hardware. The `ibm` and `iqm` extras
cannot be installed in the same environment.

### Added

- `qivot check FILE [--as-of TIME] [--json] [--verbose]` (M2a, ADR 0013): evaluates the
  conditions written in a version-controlled TOML file (`schema = "qivot.checks.1"`, read with
  `tomllib`) against stored records, and reports for each check "condition met", "condition
  not met" or "could not be evaluated". This version evaluates two kinds on a stored run's
  fixed footprint: `calibration_value` (any reported value strictly above or below the
  user's limit, in the unit the file states, never converted) and `calibration_age` (any
  value dated strictly more than `older_than_hours` before as of). The snapshot is the
  device's snapshot with the newest live capture at or before as of; historical lookups are
  never used, and a capture older than `snapshot_max_age_hours` (or `"no_limit"`) makes the
  check not evaluated, while one exactly that old is used. A known value beyond the limit
  gives "met"; "not met" needs a usable value for every matching resource; nothing matched
  is never "not met". New exit codes, used by this command only: 3 (a condition met) and 4
  (none met, one or more not evaluated); 0, 2 (invalid file, every error naming the check and
  the key) and 1 (damaged store) keep their meaning. The first three lines of the text, and
  the JSON `summary`, give the count and names of each outcome. Every evaluated check prints
  the hardware it watches (the footprint run, its backend and the qubits of each matching
  resource) and, whatever the outcome, the largest value (`any_above`), the smallest
  (`any_below`) or the oldest age with every resource holding it; durations of 72 h or more
  also give days. Without `--as-of`, as of is the current time at full precision, printed
  exactly, so a capture made earlier in the same second is used. Read-only, offline, works
  without the `ibm` extra, never stored. It runs only when you run it and sends no
  notification. `kind = "observable"` is refused with exit 2 until M2c. New identifiers:
  file schema `qivot.checks.1`, policy `qivot.check.v1`, methods
  `qivot.check.calibration_value` and `qivot.check.calibration_age` (version 1).
- IQM as the second provider, on simulated devices only (IQM-1a and IQM-1b, ADR 0014). The
  `iqm` extra (`iqm-client[qiskit]>=37.1.1,<38`) cannot share an environment with the `ibm`
  extra: install each in its own environment; both use the same store. `qivot run --backend
  NAME` records runs on IQM's five fake backends, `iqm_fake_adonis`, `iqm_fake_apollo`,
  `iqm_fake_aphrodite`, `iqm_fake_deneb` and `iqm_fake_garnet` (provider `qiskit_iqm`):
  compilation by `transpile_to_IQM`, execution by the fake's own `run` (primitive
  `iqm.qiskit_iqm.IQMFakeBackend.run`, never `BackendSamplerV2`, which reports only zeros
  there), the transpiled OpenQASM 3, and a `static_fake` snapshot whose `provider_raw` holds
  the index-to-name map (the qubits, then the computational resonators: Deneb's `CR1` is
  index 6), the calibration set ID, the architectures and the error profile. A compiled
  circuit that uses IQM's `move` gate is exported with `move` as a basis gate beside `U`, and
  the exporter name says so (`qiskit.qasm3 basis_gates=U,move`); every other export is
  unchanged. The fakes ignore a simulator seed: `--seed` sets the transpiler seed only and
  prints a note naming the installed iqm-client and whether that version was checked (37.1.1
  was); no simulator seed is stored; `--seed-simulator` exits 2. `runs`, `show` and `compare`
  read IQM and IBM runs in either environment. Nothing is read from an IQM service or device.
- `qivot compare` compares IQM footprints and hardware by component name (IQM-1b, ADR 0014
  F1). Each run's indexes are translated with its own stored map:
  - the same component at other indexes is a renumbering, a note and never a change;
  - the same index naming another component is a difference;
  - a missing, damaged, incomplete or non-one-to-one map makes both sections
    `not_comparable`, with the reason;
  - runs on different devices (Garnet against Adonis, or an IQM run against an IBM run)
    are `not_comparable`.

  Indexes stay beside the names. A computational resonator is never called a qubit. Hardware
  values come from the fake's error profile, labeled in a new `value_origin` as simulator
  model inputs, not device measurements or reported fidelities. New JSON keys, left out when
  empty, appear only in comparisons by name: `resource_naming`, the footprint's `components`,
  `resonators` and `notes`, `names` on operations and parameters, `candidate_qubits`,
  `value_origin`, and the stored footprints' `components`. The compilation section still
  compares stored layouts and text by index, so a renumbered pair shows it as changed.
- Provider conformance tests (`tests/test_provider_conformance.py`), the minimum for a
  supported provider (`docs/architecture.md`). The same definitions run on the IBM fakes and
  on all five IQM fakes. Passing them on a simulator does not show the same behavior on real
  hardware.
- `qivot doctor` reports the `iqm` extra and, where it is installed, whether an IQM token
  variable is set (never its value). The hub's "Run workload" suggests an IQM fake in the IQM
  environment and asks only for the transpiler seed where a simulator seed is not applied.
- A provider registry: a backend name selects its provider from explicit lists; a name listed
  by two providers exits 2.
- Project URLs in the package metadata: the website, the repository, this changelog and the
  issue tracker.

### Changed

- A circuit with no measurements follows one rule on every provider (IQM-1b). The run is
  recorded as succeeded with no counts and the note "the circuit has no measurements: no
  counts are recorded" under `provider_metadata.qivot_no_measurements`; `run` and `show`
  print it. The rule applies only when no operation of the circuit that ran can write a
  classical bit, decided from what each operation is, not from its name: only gates,
  barriers, delays and resets qualify. A measurement, IBM's mid-circuit measurement
  `measure_2`, a `Store`, control flow or an unknown instruction keeps the counts.
  **What changed for IBM:** on an IBM fake, a circuit with classical bits but no operation
  that writes them stored its unwritten register values as counts (`{"c": {"00": N}}`). Such
  a run now has no counts, and those values are kept raw under the note. Runs stored by
  0.2.0 are not changed. On an IQM fake such a circuit failed with "No counts for
  experiment"; it now succeeds under the same rule.
- In an environment where another provider is installed, a backend name no provider lists
  exits 2 with the names the environment supports and the statement that IBM backend names
  need a separate environment with the `ibm` extra. It never asks to install an extra. The
  IBM and core-only environments keep their messages.
- `qivot doctor` reports the `ibm` extra as not installed (a note) when `qiskit_ibm_runtime`
  is missing, also when `qiskit` and `qiskit_aer` are present, as in an environment with the
  `iqm` extra; it reported "partly installed" (a problem) there. Without the `ibm` extra,
  its note names "qivot run on IBM backends".
- The README covers both extras, an IQM quickstart and a `qivot check` example.
- Tests and CI run in two environments: `QIVOT_TEST_PROVIDER` selects `ibm` (default) or
  `iqm`, and CI adds the checks `gates-iqm (Python 3.12)` and `gates-iqm (Python 3.13)`.

No change to `ComparisonPolicy.version` (`qci.compare.v3`), `ENGINE_VERSION`
(`qci.compare.engine.4`), any existing method identifier, any golden file, the run schema or
the snapshot schema. A comparison by component name adds the naming method
`qiskit_iqm.component_names.v1` to its `comparison_id`, so comparisons without names keep
their IDs. Qivot 0.2.0 reads a store with IQM runs: `runs`, `show` and `compare` work, but it
compares IQM footprints by Qiskit index and reports no hardware for them ("no calibration
reader for provider 'qiskit_iqm'").

## [0.2.0] - 2026-12-26

Calibration ages of a run's footprint, pre-flight, and the interactive terminal. Comparison
rules, record schemas and JSON output are unchanged.

### Added

- `qivot snapshot ages SNAPSHOT --footprint-run RUN [--as-of TIME] [--json] [--verbose]`
  (M1.6b, ADR 0011): for each calibration value of a stored run's footprint in a stored
  snapshot, two calculated ages, at the snapshot's first live capture and as of a stated time
  (default now, to the second; `--as-of` needs an explicit offset, exit 2 otherwise), with the
  oldest and median per parameter and the oldest overall. Values that are not physical
  measurements are listed as excluded (`NON_MEASUREMENT_PARAMETERS` in the IBM adapter). A
  run on a fake is accepted only against its listed device, with every footprint resource
  checked in the device's configuration. Read-only, offline, never stored. New method
  identifier `qivot.footprint_ages.1`; `ComparisonPolicy.version`, `ENGINE_VERSION`, every
  existing method identifier and both store schemas are unchanged.
- Stored re-measurement intervals in `qivot snapshot ages` (M1.6c, ADR 0011 section 3 and
  amendment e): per footprint value, the distinct provider dates across the stored snapshots
  of the device up to the as-of time, and, with at least 4 dates, the minimum, median and
  maximum interval between them, each labeled as an upper bound on the provider's interval.
  The summary adds one column with the range of each group's median intervals; `--verbose`
  lists every series. `history_coverage` gives the snapshots read, their earliest and latest
  `calibrated_at`, median and largest gap, and `history_snapshot_set`. `--history-days N`
  (a positive whole number) limits the history to snapshots calibrated in the N days before
  the as-of time; `history_window` is always shown. A new read method reads no raw payload
  and adds no table, column or index. `age_report_id` is unchanged. The default text wraps
  every line outside the table at 100 columns and, without `--history-days`, adds a line that
  names it, since snapshots stored at uneven spacing can lengthen the intervals; that line is
  shown only when the table shows at least one stored interval (M1.6d, amendment f).
- Pre-flight in `qivot snapshot ages` (M1.6d, ADR 0011 section 7 and amendment f):
  `--workload PATH` with `--entrypoint`, `--seed`, `--seed-transpiler` and
  `--optimization-level` (the defaults of `qivot run`) compiles the workload once, offline,
  against a transpiler target built from the snapshot's stored configuration and properties,
  and reports the ages for the footprint it chose. Nothing is executed or stored. Needs the
  `ibm` extra (exit 2 without it); a workload that does not load exits 2, a compilation that
  cannot be done exits 1. Without a transpiler seed Qivot chooses one, prints it and records
  it. The target is built with fixed options (`include_control_flow=True`,
  `include_fractional_gates=False`, `filter_faulty=True`), without the provider's translation
  stage plugin `ibm_dynamic_circuits`, which the report states. A circuit with control flow
  gets the footprint's `unsupported_dynamic` status, and a snapshot without configuration the
  status `unavailable`. `from_jsonable` decodes stored payloads. New method identifier
  `qivot.footprint_ages.preflight.1`; the JSON of `--footprint-run` reports is unchanged.
- An interactive terminal (PR #10, by dhruvhptl, an addition approved by the user): `qivot`
  without arguments and `qivot browse` open a keyboard-driven command hub to run a workload,
  browse runs and snapshots, compare runs and snapshots, capture a snapshot and export a
  fixture, through the existing commands. In a terminal, `qivot compare` without selectors
  opens the run picker. The comparison screen shows baseline and candidate side by side,
  marks changed rows with `*` and changed text in blue (baseline) and magenta (candidate),
  shows every limitation and the evidence kind of every metric, and summarizes sets of more
  than 10 entries. Ctrl-C and closed input end the session with the terminal restored.
  `qivot browse` outside a terminal prints a note and exits 1. Direct command output, JSON,
  goldens, `ComparisonPolicy.version`, `ENGINE_VERSION`, comparison IDs and both store
  schemas are unchanged.
- "Calibration ages" in the interactive hub (M1.6d-hub), on the main menu and in the menu of
  a chosen snapshot: `qivot snapshot ages` for a stored run or for a new circuit (a workload
  file, with optional transpiler seed, optimization level and entrypoint), then the as-of time
  and the history days, with the command's defaults on Enter. The hub calls the existing
  command and shows its default text; output, JSON and exit codes are unchanged. The snapshot
  picker labels each snapshot live or historical lookup with its device and calibration date,
  newest first, and for a new circuit leaves out and counts historical lookups, which hold no
  configuration to build a target from. It reads list columns only, never a raw payload
  (`SnapshotListItem` gains `source`, read from the existing column; no schema change).
  Before a workload file is run, the hub says that it runs the file's Python code on this
  computer and that nothing is sent to IBM, and asks to confirm. Esc cancels at every prompt
  (`InteractiveUI.prompt` returns an empty string, not None, for Enter on an empty line).
- In the interactive hub, command output that does not fit in the panel can be expanded to
  the full terminal with `f`, as the comparison screen can, and shrunk again with `f`;
  Backspace returns from either view, and the main screen is restored on every exit,
  Ctrl-C included. The output text is unchanged; only its wrapping follows the panel width.

### Changed

- In the interactive hub, an action that needs the `ibm` extra ("Run workload", "Capture
  snapshot", "Export fixture", and "A new circuit" under "Calibration ages") shows the extra's
  install message as soon as it is chosen, before any prompt, when the extra is missing. "Run
  workload" suggests `fake_fez` as the backend (before, `fake_sherbrooke`), so its run can be
  used with `qivot snapshot ages` and `qivot snapshot compare-run`; `qivot run --help` and the
  message for an unknown backend name `fake_fez` too.
- Version 0.2.0. Release 0.1.0 stays frozen at commit `d7fe531` and the two files recorded
  for it, which were published on TestPyPI only; the first PyPI release will be 0.2.0 or
  later (ADR 0009, section 8, clarifications of 2026-12-25 and 2026-12-26).

### Fixed

- A workload that calls `sys.exit()` at import or inside its entrypoint is now a workload load
  error, reported as `workload PATH:ENTRYPOINT called sys.exit(CODE) while loading`. Before,
  `qivot run` on such a file printed nothing, recorded nothing and exited 0 (or exited with
  the workload's own code), and the interactive hub closed. Now `qivot run` and `qivot snapshot
  ages --workload` exit 2 like other load errors, nothing is recorded, and the hub shows the
  message and stays open. Ctrl-C is not caught and still stops Qivot.

## [0.1.0] - 2026-12-24

Release 1 (R1, ADR 0009): packaging and first-run usability. Comparison rules, record schemas
and JSON output are unchanged.

### Added

- Distribution `qivot` (import package and command `qivot`), version 0.1.0, under the Apache
  License 2.0, with `LICENSE`, `NOTICE` and `AUTHORS`. The package is typed (`py.typed`).
- An `ibm` extra for the provider SDKs (`qiskit`, `qiskit-ibm-runtime` below 0.51,
  `qiskit-aer`). Without it, `qivot run`, `qivot snapshot capture`, `qivot snapshot backfill` and
  `qivot snapshot export` exit 2 with the install command; every other command works.
- `qivot where`: the path of the `qci.db` file that commands use.
- `qivot doctor`: local, read-only checks of Python, the package, its dependencies, the `ibm`
  extra, the saved IBM account (by name only) and the store. Exit 1 when a check reports a
  problem.
- Selectors: every run or snapshot argument accepts a full ID, a unique ID prefix of 8 or
  more characters, or `[BACKEND:]latest[~N]` (`BACKEND:` required for snapshots, which are
  ordered by `calibrated_at`). Ambiguity exits 1 with the candidates listed.
- A summary printed first by `qivot compare`, `qivot snapshot compare` and
  `qivot snapshot compare-run`, with per-parameter calibration magnitudes (median and largest
  absolute and relative deltas, labeled calculated). `--verbose` adds the previous full text.
- `CONTRIBUTING.md`, with the Developer Certificate of Origin 1.1 for contributions.

### Changed

- The default store is per user (`~/Library/Application Support/qivot` on macOS,
  `%LOCALAPPDATA%\qivot` on Windows, `$XDG_DATA_HOME/qivot` or `~/.local/share/qivot` elsewhere),
  no longer `./.qci` in the current directory. `QIVOT_HOME` overrides it. An existing
  `./.qci/qci.db` is never moved; commands print a note with the `QIVOT_HOME` setting that keeps
  using it.
- The default text output of the three comparison commands is the summary; use `--verbose`
  for the full text. `--json` output is unchanged.
- An argument shorter than 8 characters that is not a stored ID is now a usage error (exit 2)
  instead of an unknown ID (exit 1).
- Run and snapshot records keep the version of the `qivot` distribution under the package
  key `qci`.
- Renamed to Qivot (ADR 0010): the distribution, the command and the import package are
  `qivot`, the store variable is `QIVOT_HOME` (`QCI_HOME` is honored when `QIVOT_HOME` is
  unset; when both are set and differ, `QIVOT_HOME` wins and `qivot where` says so), the
  per-user directory is `qivot`, and the base exception is `QivotError`. A store in the R1b
  per-user `qci` directory gets the same note as `./.qci`. Stored and hashed identifiers are
  unchanged: the `qci.db` file name, the `qci` package key, `qci_version`, and every
  `qci.compare.*`, `qci.snapshot.*` and `qci.summary.*` method and version string, so existing
  stores open unchanged and comparison IDs are the same.

Unchanged: `ComparisonPolicy.version` (`qci.compare.v3`), the comparison engine version
(`qci.compare.engine.4`), the run and snapshot record schemas (version 1), and the store
schemas (run 1, snapshot 2).
