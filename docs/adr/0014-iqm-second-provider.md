# ADR 0014: IQM as the second provider

- **Status:** Proposed
- **Date:** 2026-12-28
- **Milestone:** IQM-design (`PLAN.md`), branch `docs/iqm-adapter-design`. Documentation only:
  no adapter, extra or dependency is added by this ADR. The user decided on 2026-12-28 that
  IQM is the second provider, before CUDA-Q.

## Plain-English summary

Qivot records and compares runs on IBM devices today. This ADR plans how to do the same for
IQM, a second hardware maker, without bending Qivot's provider-neutral core to IQM's shape.

Four findings decide most of the design:

1. **Two environments, one store.** IQM's Qiskit integration (iqm-client 37.1.1) needs an
   older Qiskit and an older pydantic than Qivot's IBM support does, so the two cannot be
   installed together. Users keep one Python environment for IBM and one for IQM. Both use
   the same per-user Qivot store, and every read-only command (`runs`, `show`, `compare`,
   `check`, `snapshot ages`) must work in either environment on runs of either provider.
2. **Qubit numbers are not stable on IQM.** IQM names its qubits (`QB1`, `QB2`, ...). Qiskit
   numbers them by position in the list of qubits that the current calibration set can use.
   If a calibration set leaves a qubit out, every later number shifts. So "qubit 3" in one
   run can be a different physical qubit from "qubit 3" in another. Each IQM run must record
   which name each number meant, and comparisons must use the names.
3. **IQM gives no measurement time.** An IQM observation carries two database times: when it
   was created and when it was last modified. IQM's own model describes them as database
   times, not as the time of the measurement. Qivot will not present either as a
   measurement date, so calibration ages are unavailable for IQM unless IQM documents
   otherwise.
4. **IQM marks values as invalid.** An observation can carry `invalid = true`, which IQM's
   model says "automated systems must not use". Qivot will keep such values in the raw
   record but never count them as usable, in comparisons, ages or checks.

Today's footprint code reads IQM circuits as they are: Qiskit's OpenQASM 3 for IQM devices,
including IQM's `r` gate, parsed with exact parity in a test outside the repository. On IQM's
Star devices the `move` gate cannot be exported at all by default. The IQM adapter has to
tell the exporter that `move` is a native gate, and the footprint then comes out right too.

The first build step works fully offline: run a circuit on an IQM fake device, record it,
show it and compare two runs. Reading live IQM calibration comes later, and only after the
user has answered the terms questions in section i.

## Sources and how each statement was checked

Every statement about IQM below carries one of these marks:

- **[pkg]**: read in the installed source of `iqm-client` 37.1.1 and its dependencies
  (`iqm-station-control-client` 15.1.1, `iqm-exa-common` 29.2.1), installed from PyPI on
  2026-12-28 into a throwaway environment outside the repository (Python 3.13.9, macOS arm64).
- **[meta]**: read from the installed packages' metadata (`importlib.metadata.requires`).
- **[test]**: observed by running a script outside the repository on 2026-12-28 (section c).
- **[doc]**: IQM's official documentation, read on 2026-12-28: the Qiskit user guide
  (`https://docs.iqm.tech/iqm-client/user_guide_qiskit.html`, redirected from
  `docs.meetiqm.com`) and the integration guide
  (`https://docs.iqm.tech/iqm-client/integration_guide.html`).
- **[none]**: neither the package nor the documentation says it; stated as unknown.

No IQM service was called, no account was used, and no IQM device data was read: the fake
devices' parameters ship inside the package.

### The facts from the outside test of 2026-12-28, verified

| Fact as given | Result | How |
|---|---|---|
| iqm-client 37.1.1 with `qiskit` needs qiskit >=1.0,<2.2 and pydantic <2.13; Qivot's `ibm` extra needs qiskit >=2.5, so they cannot share an environment | Confirmed, with one addition: `qiskit-ibm-runtime` 0.50.1 requires `pydantic>=2.13.0`, so pydantic alone also keeps iqm-client 37.1.1 out of an environment with `qivot[ibm]`, with or without its `qiskit` extra | [meta]: iqm-client requires `qiskit<2.2,>=1.0; extra == 'qiskit'`, `qiskit-aer<0.18,>=0.13.1; extra == 'qiskit'` and `pydantic<2.13.0,>=2.12.4` |
| Core Qivot and `iqm-client[qiskit]` installed together without conflict, and IQMFakeGarnet compiled and ran a Bell circuit | Confirmed: Qivot 0.2.0 core (built from this branch's `HEAD`) beside iqm-client 37.1.1, qiskit 2.1.2, qiskit-aer 0.17.2, pydantic 2.12.5; `pip check` reported nothing; Bell and GHZ circuits compiled and ran on IQMFakeGarnet, IQMFakeAdonis and IQMFakeDeneb | [test] |
| iqm-client without the extra can sit beside `qivot[ibm]`, but pip chose 34.0.3 | Confirmed: `pip install 'qivot[ibm]' iqm-client` installed iqm-client 34.0.3 with qiskit 2.6.3, qiskit-ibm-runtime 0.50.1 and pydantic 2.14.4; `pip check` reported nothing. 34.0.3 requires `pydantic<3,>=2.9.2`, which is why the resolver went back to it | [test], [meta] |
| IQM's observation model has a unit, created and modified timestamps, an uncertainty and an `invalid` flag | Confirmed, with details that matter (section e): the timestamps are documented as database times; `invalid` can be changed after creation; values may be bool, str, int, float, complex or a numpy array | [pkg]: `iqm/station_control/interface/models/observation.py` |

## Context

ADR 0002 defined the provider ports and predicted that a second provider would show where they
are IBM-shaped. This ADR is that check, for IQM. Rule 1 of `CLAUDE.md` still holds: provider
code lives only under `qivot/adapters/<provider>/`, and the core never imports a provider SDK.
Existing stores must keep opening unchanged (section j).

## Decision, question by question

### a. Separate environments sharing one store

**Options.**

1. *Two environments, one store (recommended).* `pip install 'qivot[ibm]'` in one virtual
   environment and `pip install 'qivot[iqm]'` in another. Both resolve the same per-user
   store (ADR 0009, section 3) unless `QIVOT_HOME` says otherwise. The extras are declared
   side by side in `pyproject.toml`; installing both in one environment is refused by pip's
   resolver, and the docs say so.
2. *One environment with iqm-client without its `qiskit` extra.* Possible today, but pip picks
   iqm-client 34.0.3 [test], three major versions back, without the Qiskit integration
   (`iqm.qiskit_iqm`) that runs on the fakes. Rejected: Qivot would depend on an old client by
   accident of resolution.
3. *Wait for iqm-client to accept qiskit >=2.5 and pydantic >=2.13.* Outside Qivot's control,
   with no date [none]. Revisit when it happens: then one environment becomes possible and
   option 1 keeps working.
4. *Run one provider in a subprocess or container.* Adds machinery V1 does not need. Rejected.

**Recommendation: option 1.** It needs no new mechanism: the store is already per user, and
the read-only commands already read stored JSON only.

**What each command does when a stored run's provider is not installed.** The rule: a
command that only reads stored records never needs the provider's SDK. Each adapter's readers
of stored JSON (the calibration reader, resource index, non-measurement list, fake list) must
import without its SDK, as `qivot.adapters.qiskit_ibm.calibration` does today; an
architecture test enforces this for both adapters.

- **`qivot runs`, `qivot show`**: unchanged; they read `record_json` only. They work on every
  run in either environment.
- **`qivot compare`**: works on two runs of the same provider in either environment, through
  that provider's SDK-free reader. Two runs of different providers compare their
  distributions and observables as today; the hardware section stays
  `not_comparable` ("cross-provider hardware comparison is not supported", already in
  `compare_hardware`).
- **`qivot check`, `qivot snapshot ages --footprint-run`, `snapshot compare`,
  `snapshot compare-run`**: the same, through SDK-free supports.
- **`qivot run`, `snapshot capture`, `snapshot ages --workload`**: need the extra of the
  provider that owns the backend name. Exit 2 with that provider's install line, as the `ibm`
  extra check does today.
- **`qivot doctor`**: one line per provider extra ("ibm extra: installed", "iqm extra: not
  installed; needed for runs on IQM backends"). A missing extra is a note, not a problem, as
  long as one is installed; the exit code rules of ADR 0009 section 4 are otherwise unchanged.
  The IQM credential line says only whether `IQM_TOKEN` or `IQM_TOKENS_FILE` is set, never a
  value (section h).
- **The hub (`qivot`, `qivot browse`)**: every browse and compare entry works on every
  stored record. "Run workload" asks for the backend, then checks the owning provider's extra
  and shows its install line before any further prompt, as `_hub_lacks_ibm_extra` does today.
  "Capture snapshot" offers the providers whose extras are installed.

Both environments must have the same Qivot version. Domain models reject unknown keys, so an
older Qivot cannot read a record that a newer one wrote with a new optional field; `qivot
doctor` prints the Qivot version so a user can compare the two environments.

How a backend name finds its provider: each adapter lists its backend names explicitly
(IBM's fakes and devices as today; IQM's fakes as `iqm_fake_adonis`, `iqm_fake_apollo`,
`iqm_fake_aphrodite`, `iqm_fake_deneb`, `iqm_fake_garnet`). A name listed by no adapter is
an unknown backend; a name listed by two is refused. A name is never mapped to a provider
by pattern.

### b. Which ports fit IQM unchanged, and the IBM assumptions outside the adapters

**Ports that fit unchanged** (`qivot/core/ports.py`): `WorkloadLoader` (an IQM workload is a
Qiskit `QuantumCircuit` too), `Compiler`, `Executor`, `ProviderAdapter`, `RunRepository`,
`SnapshotRepository`, `CalibrationSource`, `NonMeasurementIndex`, and the data classes
`LoadedWorkload`, `ResolvedBackend`, `CompiledCircuit`, `ExecutionOutput`,
`CapturedCalibration`, `HistorySnapshot`, `HistoryRow`, `MeasurementHistory`. The
`HistoricalCalibrationSource` and `HistoricalLookup` ports are not used for IQM in the first
version (section "Not in the first version").

**Ports that fit with a change** (core fixes, listed in "Provider-neutral fixes"):

- `CalibrationReader.select`, `SnapshotResourceIndex.missing_resources`,
  `MeasurementResourceIndex.resource` and `FakeDeviceIndex.missing_resources` take physical
  resources as plain integers. On IBM an integer is the physical qubit. On IQM it is a position that
  depends on the calibration set (section d), so these calls need the run's own
  index-to-name map. Fix F1.
- `SnapshotComparisonSupport.error_parameters`: fits, but IQM reports fidelities, not errors
  [pkg] (`ObservationFinder.get_gate_fidelity`); the IQM list will be empty or hold only
  error-type names, and no fidelity is ever presented as an error.
- `FakeDeviceIndex` and `RunSnapshotComparisonSupport.fake_package`: fit, but IQM's fakes are
  not frozen copies of a dated device calibration (section g), so the IQM list is empty and
  `snapshot compare-run` reports "not applicable" for IQM fakes.
- `PreflightCompiler`: fits; deferred to step 4.

**Qiskit 2.5+ assumptions outside the adapters: none found.** `grep` over `src/qivot`
outside `adapters/` finds no `qiskit` import; the version floor lives only in `pyproject.toml`
(the `ibm` extra) and in `adapters/qiskit_ibm/`. Workload files are the user's: a workload
written for Qiskit 2.5+ may not load under Qiskit 2.1 in the IQM environment, and Qivot
reports that as a workload load error, as today.

**IBM assumptions outside `src/qivot/adapters/`**, by file and function:

| File | Function or item | Assumption |
|---|---|---|
| `src/qivot/cli/app.py` | `_require_ibm_extra`, `_hub_lacks_ibm_extra` | the only provider extra is `ibm` |
| `src/qivot/cli/app.py` | `run` | imports `QiskitIbmAdapter`; every backend name is IBM's |
| `src/qivot/cli/app.py` | `_comparison_result` | readers map is `{PROVIDER_ID: IbmPropertiesCalibrationReader()}` |
| `src/qivot/cli/app.py` | `snapshot_capture`, `snapshot_backfill`, `snapshot_export`, `AccountOption` | IBM live and historical sources; account saved with `QiskitRuntimeService.save_account`; help texts name IBM devices |
| `src/qivot/cli/app.py` | `snapshot_compare`, `snapshot_compare_run`, `snapshot_ages`, `_preflight_ages`, `check` | supports map holds IBM's only (`snapshot_comparison_support`, `run_snapshot_comparison_support`, `footprint_age_support`, `IbmPreflightCompiler`) |
| `src/qivot/cli/app.py` | hub actions `launch_run` (default backend `fake_fez`), `capture_snapshot_action` ("Live IBM backend name", "Saved IBM account name"), `export_snapshot_action`, `ages_flow` ("sent to IBM"), the action list ("Read and record live IBM calibration") | IBM wording and defaults |
| `src/qivot/cli/doctor.py` | `default_inputs`, `check_ibm_extra`, `check_account` | one extra, one IBM account store |
| `src/qivot/cli/render_run_snapshot_compare.py` | `render_run_snapshot_comparison` | prints `qiskit-ibm-runtime` as the fake package |
| `src/qivot/domain/snapshot.py` | `FakeRunSide.qiskit_ibm_runtime_version` | field name names IBM's package (output only, never stored) |
| `src/qivot/compare/run_snapshot.py` | `compare_run_to_snapshot` | fills that field |
| `src/qivot/compare/hardware.py` | `compare_hardware` | keys resources by integer index, so equal integers mean the same physical qubit (true on IBM) |
| `src/qivot/compare/footprint.py` | `extract_footprint`, `footprint_for_run` | `$n` in Qiskit's OpenQASM 3 is a stable physical qubit; every `$n` is a qubit (IQM Star devices also number resonators) |
| `src/qivot/compare/ages.py` | `footprint_ages` | a fake is built from one device's dated calibration (ADR 0007), and its integers are that device's qubits |
| `src/qivot/core/selectors.py` | `resolve` | example in a message (`ibm_fez:`); snapshots without `calibrated_at` are not selectable by `latest` (section e) |

`qivot.domain`, `qivot.core` (apart from the message above), `qivot.storage` and
`qivot.services` import no provider code; the services already take a provider-keyed map of
supports and report a missing provider as unavailable.

### c. Does Qiskit <2.2's OpenQASM 3 for IQM work with today's footprint code?

**Test.** Two scripts outside the repository (in the session's scratch directory; SHA-256
prefixes `f56a45958e5f6aae` and `29869ded20d404ea`), run on 2026-12-28 with qiskit 2.1.2,
iqm-client 37.1.1, openqasm3 1.0.2 and Qivot 0.2.0 core installed from this branch's `HEAD`.
For IQMFakeGarnet (20 qubits), IQMFakeAdonis (5) and IQMFakeDeneb (6 qubits and one
computational resonator, the Star architecture), they compiled Bell, GHZ-3 and GHZ-5 circuits
with both `qiskit.transpile` and IQM's `transpile_to_IQM`, at optimization levels 0, 1 and 3
(seed 7), exported each with `qiskit.qasm3.dumps`, gave the text to Qivot's own
`qivot.compare.footprint.extract_footprint`, compared the footprint with the native
transpiled circuit (operation names and ordered physical indexes, as
`tests/test_footprint_parity.py` does), and ran each circuit on the fake.

**Result.** [test]

- *Garnet and Adonis:* 36 of 36 cases gave an available footprint with exact parity. The
  native operations were `r`, `cz` and `measure` (and `rz` in one Garnet case at level 0).
  The exporter writes IQM's `r` as a gate definition (`gate r(p0, p1) _gate_q_0 { U(...) }`)
  followed by calls such as `r(pi/2, 3*pi/2) $3;`. The walker skips the definition, as it
  does for every gate definition, and records the call as `r` on `$3`. No change is needed.
- *Deneb (Star) with default export:* 18 of 18 cases raised
  `QASM3ExporterError("failed to export gate 'move' that has no definition")` in the
  exporter, before Qivot's parser is reached. A run recorded this way would store
  `qasm3_error` and its footprint would be unavailable, as ADR 0004 already handles.
- *Deneb with `qasm3.dumps(circuit, basis_gates=["move"])`:* 6 of 6 cases (GHZ-2, 3, 5; both
  transpilers; level 1) gave an available footprint with exact parity. The text has
  `move $1, $6;` calls with no definition; the resonator `CR1` is index 6. Listing all native
  gates instead raised `cannot shadow variable 'cz', as it is already defined as a gate`
  (`cz` is in `stdgates.inc`), so only names absent from `stdgates.inc` may be declared.

**Options for Star devices.** (1) The IQM adapter exports with `basis_gates` set to the
target's native gates that are not in `stdgates.inc` (today `move`), and records that option
with the exporter. (2) Accept an unavailable footprint on Star devices. (3) Capture the
footprint from the native circuit at run time (ADR 0004's "revisit when").

**Recommendation: option 1.** The footprint code is unchanged; the one export option lives in
the adapter; the parity test covers Deneb. `move` is reported as an operation on (qubit,
resonator); the resonator is a physical resource the circuit used, labeled as a resonator
(fix F2), never called a qubit in the output.

### d. IQM qubit names and Qiskit indexes

**What IQM does.** [pkg] `IQMBackendBase.__init__` first restricts the dynamic quantum
architecture (DQA) of the calibration set with `sanitize_architecture`, which keeps only
qubits that have both `prx` and `measure` and only the largest connected part, then numbers
`architecture.qubits + architecture.computational_resonators` in order:
`qb_to_idx = {qb: idx for idx, qb in enumerate(...)}`. Resonators always come after the
qubits. `qubit_name_to_index` and `index_to_qubit_name` expose the map [pkg][doc]. The guide
says "IQM quantum computers identify qubits by their names" and "In Qiskit, qubits are
identified by their indices" [doc]; it does not say that the map can change between
calibration sets [none]. From the code, it can: a calibration set in which one qubit lacks
`prx` or `measure`, or is cut off, shifts the index of every later qubit [pkg].

**Options.** (1) Record, in every IQM run, the full index-to-name map of the backend object
used, with the calibration set ID, and compare by names (recommended). (2) Assume the map is
`QBn -> n-1`. Rejected: false after any sanitization. (3) Rewrite the stored QASM to use
names. Rejected: the stored text must stay what the exporter produced.

**Recommendation: option 1.** Where it is recorded: the run's
`BackendSnapshot.provider_raw`, under an adapter-defined key (for example
`"iqm_component_indexes": {"0": "QB1", ...}`), next to `"calibration_set_id"` and the DQA, all
written by `to_jsonable`. No new run field: rule 3 (keep raw data) and the run schema stay as
they are. The adapter's SDK-free `PhysicalResourceNames` reader (fix F1) gives core the map.
Core then: labels footprint resources with names in the output (`QB4 (index 3)`); compares
hardware between two IQM runs by name; and reports `not_comparable` when the two runs' maps
give one index two different names ("index 3 is QB4 in the baseline and QB5 in the
candidate"), never a change of one resource (rule 8). For snapshots, IQM measurement
resources are identified by names (`QB4`, `cz:QB4__QB5`), never by indexes.

### e. Which IQM values are measurements, their timestamps, and ages and checks

**What IQM provides.** [pkg]

- Observations live in observation sets of type `calibration-set` ("describes an operating
  point of a quantum computer"), `quality-metric-set` ("describes the quality of a
  calibration set at a certain point in time"), `characterization-set` and `generic-set`.
- Observation names follow IQM's "qualified observation name" convention
  (`iqm/station_control/client/qon.py`), whose domains are `controllers` and `gates`
  ("Calibration data", that is, settings), `characterization` (for example
  `characterization.model.QB5.t2_time`), `metrics` (for example
  `metrics.ssro.measure.constant.QB1.fidelity`, `metrics.irb.cz.<impl>.QB1__QB2.fidelity:par=d2`)
  and `gate_definitions`.
- Each stored observation has `source`, a dict whose `type` is one of `analysis_source`,
  `configuration_source`, `measurement_source`, `sequence_analysis_source` or
  `specification_source`. What the other keys of `source` hold is not documented [none].
- Times: an observation has `created_timestamp` ("Time when the object was created in the
  database") and `modified_timestamp` ("Time when the object was last modified in the
  database"). A set has `created_timestamp` (database) and `end_timestamp` ("Time when the
  observation set was finalized"). `ObservationUpdate` can change an observation's `invalid`
  flag after creation, which is one documented way `modified_timestamp` can move without any
  new measurement. The guide documents job timestamps only, not these [doc].

**Which are measurements.** Recommendation: an IQM value counts as a physical measurement
only if its name is in the `characterization.model` or `metrics` domain **and** its
`source.type` is `measurement_source`, `analysis_source` or `sequence_analysis_source`.
Everything in `controllers`, `gates` and `gate_definitions`, and anything with
`configuration_source` or `specification_source`, is listed as excluded through the IQM
adapter's `NonMeasurementIndex`, with the reason, exactly as D24 does for IBM's configured
durations. A name this list does not know is excluded too (closed on unknowns). The list is
written from IQM's convention, then checked against real data in step 3; until then it is
provisional and says so.

**Timestamps.** Options: (1) no measurement date: `measured_at` is null for every IQM value,
and both database times are kept raw (recommended); (2) use `created_timestamp` as the
measurement date; (3) use the set's `end_timestamp`. Options 2 and 3 present a database time
as a measurement time, which IQM's own model does not claim and which the user ruled out.

**Recommendation: option 1, until IQM documents a measurement time.** Consequences:

- `snapshot ages` on an IQM snapshot lists every value with "no provider measurement date"
  and computes no age. It still lists the snapshot's own capture time, which is Qivot's.
- `qivot check`: `calibration_value` checks work on IQM values (usable values compared with
  the user's limit, in the unit IQM gives); `calibration_age` checks are always "could not be
  evaluated", with that reason. This needs no change to ADR 0013.
- `calibrated_at` of an IQM snapshot: null by the same rule. Then `BACKEND:latest` cannot
  select IQM snapshots today, as `resolve` skips snapshots without `calibrated_at`. Options:
  (i) select IQM snapshots by full ID or prefix only; (ii) fix F7, order snapshots without
  `calibrated_at` by first capture time, labeled as Qivot's capture order; (iii) use the
  calibration set's `end_timestamp` as `calibrated_at`, labeled as IQM's finalization time
  of the set. This is a user decision (below); (i) is enough for step 1, which stores no IQM
  snapshot.

### f. Invalid values and uncertainties

**Stored.** The whole observation, `invalid`, `uncertainty`, `unit`, both database times and
`source` included, stays in `provider_raw` (rule 3). IQM values may be bool, str, int, float,
complex or a numpy array [pkg]; IQM serializes complex and array values as tagged dicts, and
Qivot's IQM `to_jsonable` keeps those tags losslessly and raises on anything else, as the IBM
one does. In the projected measurement rows (`snapshot_measurements`), only real scalar values
are given as `value_real`; an invalid observation is projected with `value` null and
`measured_at` null, so no history, age or check can ever read it as usable. No column is
added.

**Shown.** The IQM reader reads the raw observation and returns, for an invalid one,
`value: null` with `unusable_reason: "IQM marked this observation invalid"`, and for a valid
one its uncertainty when given (fix F3). Then:

- `compare` and `snapshot compare`: a parameter that is invalid on either side is
  `unavailable`, never `changed` or `unchanged`, with the reason. A change of the flag alone
  is reported as that, never as a value change.
- `snapshot ages`: an invalid value is listed with its reason and counts as without a usable
  value.
- `qivot check`: an invalid value is "without a usable value" (ADR 0013): it can never make a
  condition met or not met; with no usable value the check is "could not be evaluated".
- Uncertainty is printed next to the value with `--verbose` and in JSON
  (`"uncertainty": 0.002`), labeled "provider-reported uncertainty". IQM does not say what
  kind of uncertainty it is (standard deviation, interval half-width) [none], so Qivot never
  uses it in a delta, interval or statistical statement.

Note: IQM's own `ObservationFinder`, which `IQMBackend(use_metrics=True)` uses, does not look
at `invalid` [pkg]. The IQM adapter therefore reads observations itself and never builds its
values through `ObservationFinder`.

### g. What the fake devices contain, and what can be tested offline

**Contents.** [pkg] Each fake (`iqm.qiskit_iqm.fake_backends`) is an `IQMFakeBackend` built
from a `StaticQuantumArchitecture` (qubit names, resonators, connectivity) and an
`IQMErrorProfile`: per-qubit `t1s` and `t2s` (documented in ns), single- and two-qubit
**depolarizing error parameters** per gate and locus (model inputs "that would be determined
by benchmarking", not reported fidelities), one duration per gate type, per-qubit readout
error probabilities for states 0 and 1, and a `name`. Its DQA is mock data: a single fake
implementation per gate and `calibration_set_id` `00000000-0000-0000-0000-000000000000`.

- `IQMFakeAdonis`: 5 qubits, profile name `sample-chip`.
- `IQMFakeApollo`: 20 qubits, profile name `sample-chip`.
- `IQMFakeAphrodite`: 54 qubits, profile name `sample-aphrodite-noise-model`.
- `IQMFakeDeneb`: 6 qubits and resonator `CR1`, `move` and `cz`, profile name `Deneb`.
- `IQMFakeGarnet`: built as `IQMFakeApollo()` with a Garnet error profile (profile name
  `Garnet`); its Qiskit name is `IQMFakeGarnetBackend`. It is not exported from
  `fake_backends/__init__.py` but is from `iqm.qiskit_iqm`.

**Dates: none.** No fake has a date or a calibration set ID other than the zero UUID [pkg].
The guide calls them "pre-defined, representative noise models" and does not say whether the
values come from a real device [doc]; Adonis's and Apollo's profile names say "sample".

**Consequences.** IQM fake runs are stored with `source = static_fake` and `calibrated_at`
null. Their "calibration" is the error profile, projected under its own parameter names
(`depolarizing_error_parameter`, `t1`, `t2`, `readout_error_0`, `readout_error_1`,
`gate_duration`), never as a device's reported error or fidelity. No IQM fake is listed
against a device, so `snapshot compare-run` and the fake notes of `snapshot ages` do not apply.

**Offline, testable:** run, record, show and compare on all five fakes; footprint parity on
all five, Deneb's `move` included; the recorded index-to-name map; cross-provider compare;
every read-only command on IQM runs in an environment without the IQM SDK (and IBM runs
without the IBM SDK); the reader, invalid, uncertainty, non-measurement and age rules on
**made-up** observation-set JSON written by a committed generator, as for the synthetic IBM
fixture (ADR 0005, section 5).

**Not testable offline:** what real calibration and quality-metric sets contain (names,
units, `source` contents, how often `invalid` is set); whether a real calibration set drops
qubits from the DQA; authentication; rate limits; whether reading these sets costs credits.
These are checked by the user in step 3, on their own account.

### h. Credentials

**What IQM supports.** [pkg][doc] `IQMClient.from_url` and `IQMProvider` take a `token`
argument or a `tokens_file` path, or read the environment variables `IQM_TOKEN` and
`IQM_TOKENS_FILE` (`TokenManager`, `iqm/station_control/client/authentication.py`); giving
both an argument and a variable is an error. The guide says to set `IQM_TOKEN` to the token
from the IQM Server dashboard, or to give `token` to `IQMProvider` [doc]. It describes no
saved-account file of IQM's own [doc].

**Recommendation.** As for IBM, Qivot never sees a credential:

- No command option, prompt, config key or hub field takes a token or a tokens-file path.
  Qivot builds the client with no authentication argument, so iqm-client reads `IQM_TOKEN` or
  `IQM_TOKENS_FILE` itself.
- Qivot never reads those variables' values. `qivot doctor` reports only whether each is set.
- The server URL and the quantum computer name come from an option or `IQM_SERVER_URL` and
  `IQM_QUANTUM_COMPUTER`; only the quantum computer name is stored. URLs, hosts and paths
  are never stored, as the environment rule of `CalibrationSnapshot` already requires.
- Captured payloads go through an IQM redactor before storage, with the same contract as
  `adapters/qiskit_ibm/redact.py`: the replaced paths are listed in `redactions`, the values
  are never kept, and a test plants a fake token in every string field and checks that no
  stored byte contains it.
- Tests use the fakes and made-up JSON only, and run with `IQM_TOKEN` and `IQM_TOKENS_FILE`
  removed from the environment.

### i. Questions to check in IQM's terms before storing or publishing IQM data

No IQM terms of service, terms of use or data-use policy were found on IQM's public pages on
2026-12-28. The Resonance product page links only a privacy policy, a cookie notice, a code of
conduct, an imprint and trademarks; the Resonance dashboard itself rendered no readable text.
The terms are probably shown at account sign-up. These are questions for the user, not legal
conclusions:

1. Which agreement governs the user's IQM account (IQM Resonance terms, an institutional
   agreement such as a national HPC center's, or another), and which version applies?
2. Who owns calibration sets, quality-metric sets and job results, and what may the user do
   with them?
3. May the user store calibration and quality-metric data locally, without a time limit?
4. May the user publish, redistribute or commit such data, or values derived from it (for
   example in a fixture, a paper, a dataset or this repository)?
5. Is there a rule on benchmarking or publishing performance comparisons between IQM devices,
   or between IQM and other providers?
6. Does it permit automated, scripted reads of calibration data, and at what rate? Does reading
   a calibration or quality-metric set consume credits?
7. Is commercial use permitted under the user's plan, and is a product that records IQM data
   for its users a permitted use?
8. Are the fake devices' parameters (Apache-2.0 in `iqm-client`) free of these terms? The
   package license suggests so; confirm that they are not device data under the terms.
9. Does any term restrict the use of names, such as "IQM", "Garnet" or "Deneb", in Qivot's
   output or docs?

Until these are answered and recorded in `PLAN.md` (as D29 is for IBM), no IQM device data is
committed, exported as a fixture or redistributed, and step 3 (live capture) does not start.
The fakes' parameters may be used in tests, as they ship in the Apache-2.0 package; Qivot's
own IQM test data is made up.

### j. Stored formats and identifiers

**Nothing existing changes.** Run schema version 1, snapshot schema version 1, both SQLite
tables and their columns, `ComparisonPolicy.version` for IBM-only comparisons, every method
identifier and every existing golden file stay as they are, unless the user chooses
otherwise in the decisions below. Existing stores open unchanged.

**New identifiers.**

- Provider ID `qiskit_iqm` (the adapter path `qivot/adapters/qiskit_iqm/`, mirroring
  `qiskit_ibm`); stored in `Run.backend.provider` and `CalibrationSnapshot.provider`.
- Backend names `iqm_fake_adonis`, `iqm_fake_apollo`, `iqm_fake_aphrodite`, `iqm_fake_deneb`,
  `iqm_fake_garnet`; live devices by the quantum computer name IQM gives.
- The extra `iqm`.
- Extraction method `qivot.iqm.observations` version 1 (snapshots, step 3) and a
  fake-profile extraction method for runs (step 1).
- Exporter record for IQM runs: `qiskit.qasm3` with its version, and the export option
  `basis_gates=["move"]` (fix F8 decides where it is recorded).
- Raw keys under the run's `provider_raw`: `iqm_component_indexes`, `calibration_set_id`,
  `dynamic_quantum_architecture`, `static_quantum_architecture`, `error_profile` (fakes).

**JSON output changes** (reviewed separately, fixes F1 to F3): new optional keys
(`unusable_reason`, `uncertainty` on calibration values; resource names and kinds on
footprint resources). If they are added as keys with null values in every output, the
comparison goldens change and the JSON shape changes, which is a minor version under ADR 0009
section 8; if the policy's rules change (invalid becomes `unavailable`), the policy becomes
`qci.compare.v4`. A decision below.

## Provider-neutral fixes this forces in the core

Each is reviewable on its own and keeps IBM behavior and output unchanged unless noted.

- **F1. Physical identity of an index.** A new SDK-free port, `PhysicalResourceNames`, that
  gives core the index-to-name map a run recorded (None for IBM, where the index is the
  physical qubit). `compare_hardware`, `footprint_ages`, `compare_snapshots` and the check
  service use it: resources are matched by name when both sides have a map; when an index
  names different resources on the two sides, the hardware result is `not_comparable` with the
  reason. `CalibrationReader.select`, `SnapshotResourceIndex.missing_resources` and
  `MeasurementResourceIndex.resource` receive the map with the integers. IBM output unchanged.
- **F2. Resource kinds in a footprint.** The footprint stays integers (ADR 0004 unchanged).
  An adapter may label an index with a kind and a name (`resonator CR1`); output never calls a
  resonator a qubit. IBM output unchanged.
- **F3. Unusable values and uncertainty.** `CalibrationValue` gains `unusable_reason`
  (a value with a reason is never usable) and `uncertainty` (provider-reported, never used in
  any calculation). The calibration comparison treats a value with a reason as unavailable.
  Not persisted: comparisons, ages and checks are never stored.
- **F4. Provider dispatch.** One registry in the CLI of the installed and SDK-free supports of
  each provider, replacing the hard-wired `{PROVIDER_ID: ...}` maps in `app.py`; `qivot run`
  finds the adapter from the explicit backend-name lists (section a).
- **F5. Doctor and hub per provider.** Extra checks, credential presence lines and hub
  actions per provider (section a).
- **F6. Neutral fake-package field.** `FakeRunSide.qiskit_ibm_runtime_version` becomes
  `fake_package_version` with the package name beside it. A JSON key change in
  `snapshot compare-run` output; can wait until a provider has a listed fake, so not in the
  first version.
- **F7. Snapshots without `calibrated_at` in selectors.** Only if the user chooses option
  (ii) of section e.
- **F8. Exporter options in the record.** `Exporter` gains an optional `options` field, so
  `basis_gates=["move"]` is recorded with the QASM it produced. A new optional field in the
  run record. Domain models forbid unknown keys, so a run written with that field cannot be
  read by Qivot 0.2.0. Alternative: keep the option in the exporter's `name`
  (`qiskit.qasm3 basis_gates=move`), with no new field. A decision below.

## Not in the first version

- No live IQM job execution (paid QPU time), in any step of this plan.
- No historical lookups or backfill for IQM.
- No measurement ages for IQM values (section e), and no `calibration_age` check that can be
  met on IQM data.
- No fake-to-device mapping for IQM, so no `snapshot compare-run` for IQM fakes.
- No pre-flight (`snapshot ages --workload`) on IQM snapshots before step 4.
- No cross-provider hardware comparison: IBM and IQM runs compare distributions and
  observables only.
- No Cirq or Qrisp workloads; IQM workloads are Qiskit circuits.
- No single environment for both providers (section a).
- No IQM data in the repository, fixtures, release files or docs.

## Build plan (four steps, each with its own approval)

1. **IQM-1, offline runs (no network).** The `iqm` extra (`iqm-client[qiskit]` at a version
   range the step fixes); `qivot/adapters/qiskit_iqm/` with loader, catalog (the five fakes),
   compiler (`transpile_to_IQM`), executor (the fake's `run`), QASM export with the Star
   option, the index-to-name map and error profile in `provider_raw`, and an SDK-free reader of
   the fake profile; fixes F1, F2, F4 and F5 (and F8 as decided). Done when, in a fresh
   environment with the `iqm` extra and no network: `qivot run` on `iqm_fake_garnet` and on
   `iqm_fake_deneb` records runs; `qivot show` shows them with names; `qivot compare` of two
   runs gives distribution, footprint and hardware sections; and in the `ibm` environment
   `runs`, `show` and `compare` read the same IQM runs. Footprint parity tests cover all five
   fakes. Every IBM golden is byte-identical.
2. **IQM-2, IQM observations offline (no network).** The observation projection, the
   non-measurement list, invalid and uncertainty (F3), on made-up observation-set JSON from a
   committed generator; `snapshot ages` and `check` on such synthetic snapshots stored by
   tests. No IQM device data.
3. **IQM-3, live read-only capture (by the user, gated on section i).** `qivot snapshot
   capture --backend <IQM device>` reads the current calibration set, its quality-metric set
   and the DQA once, redacted, through the user's `IQM_TOKEN`. The user's live check records
   what real data looks like (names, units, `source`, `invalid`, dropped qubits) in this ADR's
   Findings, and revises the provisional rules of sections e and f.
4. **IQM-4, pre-flight and release.** `snapshot ages --workload` against a target built from a
   stored IQM snapshot's DQA, the docs (README, `docs/architecture.md`, `docs/data-model.md`,
   `CHANGELOG.md`) and a release under ADR 0009.

## Consequences

- **Good:** the second provider tests the ports, as ADR 0002 intended, and finds three
  IBM-shaped assumptions (stable indexes, measurement dates, always-usable values) that the
  core can lose without changing IBM's output.
- **Good:** every read-only command works on every stored run, whichever SDK is installed.
- **Cost:** two environments for users of both providers, until IQM's client accepts Qiskit
  2.5+ and pydantic 2.13+.
- **Cost:** no calibration ages for IQM, until IQM documents a measurement time.
- **Risk:** IQM marks `ObservationFinder` and `get_calibration_quality_metrics` as
  experimental, with "no backwards compatibility" [pkg]. The adapter reads the documented
  pydantic models (`ObservationData`, `ObservationSetData`) instead, and pins the client's
  major version.
- **Revisit when:** iqm-client supports Qiskit 2.5+ and pydantic 2.13+; IQM documents a
  measurement time; the terms questions are answered; QPY or native footprints arrive
  (ADR 0004).

## Decisions needed from the user

1. Two environments sharing one store, the extra named `iqm`, and the provider ID
   `qiskit_iqm` (sections a and j).
2. No measurement date for IQM values (`measured_at` null; ages unavailable), and how IQM
   snapshots are selected (section e: by ID only, capture order, or the set's
   `end_timestamp` labeled as such).
3. Invalid values as `unavailable` with a reason, uncertainty shown but never used (section
   f), and whether the resulting JSON change and policy `qci.compare.v4` are accepted, or the
   new keys are omitted when null so IBM output stays byte-identical.
4. Where the export option is recorded (F8: a new optional `Exporter` field, which Qivot 0.2.0
   cannot read, or the exporter name).
5. The answers to section i, before step 3.
