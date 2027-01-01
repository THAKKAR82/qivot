# ADR 0014: IQM as the second provider

- **Status:** Accepted
- **Date:** 2026-12-28 (proposed); 2026-12-28 (accepted with the user's decisions 1 to 5 and
  amendments A to G; see "Acceptance of 2026-12-28" at the end, which takes precedence over
  any earlier wording it contradicts); 2026-12-31 (the user's IQM access check and the design
  changes it led to; see "Access check of 2026-12-31" at the end, which takes precedence over
  any earlier wording it contradicts); 2026-12-31 (the user's answers on the access-check
  questions and the design note for cross-provider results; see the last two sections)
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
   which name each number meant, and comparisons translate numbers to names first and then
   compare by name. A renumbering alone is a note, never a change.
3. **IQM gives no measurement time.** An IQM observation carries two database times: when it
   was created and when it was last modified. IQM's own model describes them as database
   times, not as the time of the measurement. Qivot will not present either as a
   measurement date, so calibration ages are unavailable for IQM unless IQM documents
   otherwise.
4. **IQM marks values as invalid.** An observation can carry `invalid = true`, which IQM's
   model says "automated systems must not use". Qivot will keep such values in the raw
   record but never count them as usable, in comparisons, ages or checks.
5. **IQM's fake devices ignore most run options.** In iqm-client 37.1.1, a fake's `run`
   reads only the number of shots. A simulator seed is dropped, so `--seed` cannot make an
   IQM fake run repeatable, and Qivot records no simulator seed for it. The `memory` option is
   dropped too, which makes Qiskit's `BackendSamplerV2`, the way Qivot runs IBM fakes, return
   all-zero results on an IQM fake without any error. The IQM adapter therefore runs fakes
   through their own `run` and reads their counts.

Today's footprint code reads IQM circuits as they are: Qiskit's OpenQASM 3 for IQM devices,
including IQM's `r` gate, parsed with exact parity in a test outside the repository. On IQM's
Star devices the `move` gate cannot be exported at all by default. The IQM adapter has to
tell the exporter that `move` is a native gate, and the footprint then comes out right too.

The first build step (IQM-1a) works fully offline: run a circuit on an IQM fake device,
record it, list and show it, and compare two runs' distributions and observables. Reading
live IQM data comes later, and only after IQM has answered the questions in section i and the
user has approved it.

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
- **[user]**: reported by the user on 2026-12-28 from outside tests or from IQM's terms of
  use; recorded as reported, and marked where this ADR reproduced it.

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
- `PreflightCompiler`: fits; deferred to IQM-4.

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
The rule (amendment B): **translate indexes to names first, then compare by name**, for
footprints and for hardware. Both runs' footprints are rewritten from indexes to names with
each run's own map; the footprint comparison and the hardware comparison then match
resources by name only. A resource with the same name on both sides is the same resource,
whatever its indexes; a name on one side only is a footprint difference, reported as today.
A renumbering alone (index 3 is QB4 in the baseline and QB5 in the candidate) is never
`not_comparable` and never a change: it is reported as a note ("renumbered between the runs:
index 3 is QB4 in the baseline, QB5 in the candidate"). `not_comparable` is used only when a
map that is needed is missing or malformed: a `qiskit_iqm` run without the map, a map that is
not one-to-one, or a footprint index the map does not cover. Output labels resources with
names (`QB4 (index 3)`). For snapshots, IQM measurement resources are identified by names
(`QB4`, `cz:QB4__QB5`), never by indexes.

**Shift reproduced.** [test][user] The user's outside test removed QB3's `measure` from the
Garnet fake and saw index 3 move from QB4 to QB5. Reproduced here with IQM's own steps
(`sanitize_architecture`, then the enumeration of `IQMBackendBase.__init__`) on
IQMFakeGarnet's DQA with QB3's `measure` locus removed: index 2 moved from QB3 to QB4, index 3
from QB4 to QB5, and the qubit count from 20 to 19 (script `iqm_index_shift.py`, outside the
repository). Building the fake itself with that profile is refused by the fake's own
validation ("Error profile attribute readout_errors is missing loci").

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
  When the server sends an observation in its short form (`ObservationLite`, without
  `source`, `tags` or `dut_label`), iqm-client 37.1.1 converts it with
  `ObservationData.from_observation_lite`, which fills in the placeholders
  `source={"type": "source_not_loaded"}` and `tags=["tags_not_loaded"]`, and
  `dut_label="unknown"` when the caller gives none [pkg]
  (`iqm/station_control/interface/models/observation.py`). `get_calibration_set` and
  `get_calibration_set_quality_metric_set` always do this on the station-control path; the
  IQM Server path does it for each observation that has no `dut_label` [pkg]
  (`iqm/iqm_server_client/iqm_server_storage.py`, `_parse_observations`). The user's access
  check of 2026-12-31 saw only the placeholder `source`.
- Times: an observation has `created_timestamp` ("Time when the object was created in the
  database") and `modified_timestamp` ("Time when the object was last modified in the
  database"). A set has `created_timestamp` (database) and `end_timestamp` ("Time when the
  observation set was finalized"). `ObservationUpdate` can change an observation's `invalid`
  flag after creation, which is one documented way `modified_timestamp` can move without any
  new measurement. The guide documents job timestamps only, not these [doc].

**Which are measurements** (replaced 2026-12-31; the earlier rule also required `source.type`
to be `measurement_source`, `analysis_source` or `sequence_analysis_source`, which would
exclude every value the user's access check received: each carried the placeholder
`source_not_loaded`). An IQM value counts as a physical measurement only if its name matches
an entry of a **closed list of metric names**, taken from the package. `source` and `tags`
play no part in the decision.

The first list, from iqm-client 37.1.1 [pkg]: the names that IQM's own `ObservationFinder`
(`iqm/station_control/client/qon.py`) reads to build the Qiskit target's qubit and gate
properties, and two that the user added on 2026-12-31, which the package defines in
`iqm/cpc/core/observation/observation_parameters.py`. `<qubit>`, `<gate>`, `<impl>` and
`<locus>` stand for the parts of the name as IQM's qualified observation name parser (`QON`)
splits them.

| Name | Source in the package |
|---|---|
| `characterization.model.<qubit>.t1_time` | `ObservationFinder.get_coherence_times`; `T1_TIME`, "T1 relaxation time", s |
| `characterization.model.<qubit>.t2_time` | `ObservationFinder.get_coherence_times`; `T2_RAMSEY_TIME`, "T2 ramsey relaxation time", s |
| `characterization.model.<qubit>.t2_echo_time` | `T2_ECHO_TIME`, "T2 echo relaxation time", s; in `SINGLE_QUBIT_MODEL_CHARACTERIZATION_PARAMETERS` (added 2026-12-31) |
| `characterization.model.<qubit>.init_error` | `INIT_ERROR`, "SSRO initialization error probability", no unit; `QONCharacterization`'s docstring gives the name `characterization.model.QB1.init_error:herald=…:measure=…` (added 2026-12-31) |
| `metrics.ssro.<gate>.<impl>.<locus>.fidelity` | `ObservationFinder.get_gate_fidelity` (measure) |
| `metrics.ssro.<gate>.<impl>.<locus>.assignment_error` | `ObservationFinder.get_gate_fidelity` (measure, `:herald=` suffix) |
| `metrics.ssro.<gate>.<impl>.<locus>.error_0_to_1` | `ObservationFinder.get_measure_errors` |
| `metrics.ssro.<gate>.<impl>.<locus>.error_1_to_0` | `ObservationFinder.get_measure_errors` |
| `metrics.rb.<gate>.<impl>.<locus>.fidelity` | `ObservationFinder.get_gate_fidelity` (`prx`, `:par=d2` suffix) |
| `metrics.irb.<gate>.<impl>.<locus>.fidelity` | `ObservationFinder.get_gate_fidelity` (other gates, `:par=d2` suffix) |
| `metrics.qndness.<gate>.<impl>.<locus>.repeatability` | `ObservationFinder.get_measure_repeatability` |

Rules for the list:

- A name matches only if the package's `QON` parser accepts it with that shape. The suffixes
  after `:` (for example `:par=d2`) stay part of the parameter's name, so two names that
  differ only in a suffix are two parameters.
- `QONMetricRegistry` knows 20 metric methods in 37.1.1 (`rb`, `irb`, `ssro`,
  `restless_ssro`, `rrc`, `qndness`, `msmt_qndness`, `npopex_echo`, `npopex_long`,
  `coherence_cz`, `ncz_swap`, `entanglement_coherence`, `conditional_reset`,
  `lru_benchmark`, `ghz_state`, `coherence_gef`, `relaxation_ef`,
  `simultaneous_coherence_gef`, `surface_code_memory`, `t1_coupled`) [pkg]. A method being
  known does not put its names on the list: the package does not say what their quantities
  are, so they stay off it until IQM's code or public documentation does and a step adds
  them, with the source.
- **Unknown names are excluded and reported.** A name that is not on the list, in any domain,
  is excluded with the reason "not in Qivot's list of IQM metric names", as D24 does for IBM's
  configured durations, and the snapshot reports which names were excluded. (IQM-2: the
  reader's exclusions carry them, named when they are about a footprint component and
  counted otherwise, and `snapshot show` lists them all; the adapter's `NonMeasurementIndex`
  excludes nothing else, because no listed name is a setting.) Settings (`controllers`, `gates`,
  `gate_definitions`) are never on the list; `ObservationFinder.get_qubit_frequency` reads
  `controllers.<qubit>.drive.frequency`, which is a controller setting and stays excluded.
- **Placeholders are not IQM's data.** When an observation carries the placeholder `source`
  that `from_observation_lite` fills in, Qivot records that IQM sent no `source` and no
  `tags` for it. The same applies to a `dut_label` of `"unknown"` filled in by that function.
  Qivot never stores or shows a placeholder as if IQM had provided it. A `source` or `tags`
  that IQM does send is kept raw (rule 3) and shown as IQM's.
- Changing the list changes which values count, so it is versioned with IQM's policy version
  (IQM-2).

**Timestamps.** Options: (1) no measurement date: `measured_at` is null for every IQM value,
and both database times are kept raw (recommended); (2) use `created_timestamp` as the
measurement date; (3) use the set's `end_timestamp`. Options 2 and 3 present a database time
as a measurement time, which IQM's own model does not claim and which the user ruled out.

**Recommendation: option 1, until IQM documents a measurement time.** Consequences:

- `snapshot ages` on an IQM snapshot lists every value with no date of its own and computes
  no age per value. It still lists the snapshot's own capture time, which is Qivot's.
  (Changed 2026-12-31: it also gives the set's minimum age; see "Minimum ages" below.)
- `qivot check`: `calibration_value` checks work on IQM values (usable values compared with
  the user's limit, in the unit IQM gives). (Changed 2026-12-31: a `calibration_age` check is
  met when the set's minimum age is over the limit, and could not be evaluated otherwise;
  see "Minimum ages" below.) This needs no change to ADR 0013's outcomes.
- `calibrated_at` of an IQM snapshot: null by the same rule. `BACKEND:latest` does not
  select snapshots without `calibrated_at`, so **IQM snapshots are selected by full ID or a
  unique prefix only** (user decision 2, 2026-12-28). F7 is dropped for now. The error for
  `<IQM device>:latest` already says that no snapshot has a `calibrated_at`.
- **The set's own times** (user decision, 2026-12-31). The quality-metric set's
  `created_timestamp` and `end_timestamp` are the set's times, not the times of any
  measurement. They are kept raw and shown only as "set created" and "set finalized" (an
  `end_timestamp` of null as "set not finalized"), never as a measurement time, an age or a
  `calibrated_at`. The observations' own `created_timestamp` and `modified_timestamp` are kept
  raw and are not shown as measurement times either. `measured_at` and `calibrated_at` stay
  null. The access check of 2026-12-31 supports this: every observation of a set shared one
  `created_timestamp`, and the set was finalized almost at once after it was created.

**Minimum ages** (user decisions, 2026-12-31; IQM-2). A value is saved in its quality-metric
set before the set is finalized, so the time since the set was finalized is a lower bound on
the age of every value in it, if a value is measured before it is saved. Qivot shows it only
as "at least X old (from the time IQM finalized the set)", never as a measurement age or an
exact age. `measured_at` and `calibrated_at` stay null.

- *Why the finalized time.* The user's first rule (same day) took the minimum age from the
  set's `created_timestamp`. The package shows that observations can be added to a set after
  it is created and until it is finalized [pkg]: `ObservationSetUpdate` "will only add new
  observations" to a set (`iqm/station_control/interface/models/observation_set.py`), and
  `StorageInterface.finalize_observation_set` says "A finalized set is nearly immutable,
  allowing to change only invalid flag after finalization"
  (`iqm/station_control/interface/storage_interface.py`); `ObservationUpdate` can change only
  an observation's `invalid` flag (`iqm/station_control/interface/models/observation.py`). A
  value added after creation can be younger than the created time says, so the user chose
  (option 1) the finalized time, `end_timestamp` ("Time when the observation set was
  finalized. If None, the set is not finalized yet"), which no value of the set can postdate.
  The created time is shown but no age is calculated from it. Each observation's own
  `created_timestamp` and `modified_timestamp` stay raw; no age is calculated from them or
  shown.
- *No minimum age, with the reason, when* the finalized time is missing ("set not
  finalized"), is not a time or has no time zone, is earlier than the created time, or is
  later than Qivot's first live capture or the as-of time; and when the created time is
  missing, not a time or without a time zone, because the order of the two times cannot then
  be checked.
- *Checks.* A `calibration_age` check is met when the minimum age at as-of is over the limit,
  and the output says the age is a minimum. Equal to the limit or below it, or with no
  minimum age, the check could not be evaluated: each value's own age is unknown and can be
  larger, so "not met" is never reported.
- *The remaining assumption*, stated by `snapshot show`, by `snapshot ages --verbose` and its
  JSON, and in the notes of an age check in `check` (text and JSON): **a value is measured
  before it is saved** in the set. IQM does not document this [none]; it is question 12 of section i.

**Measurement time** (amendment D). Neither the package [pkg] nor IQM's public
documentation [doc] documents a measurement time for an observation or a calibration set.
Whether IQM documents or records one, and for which values, is an open question for IQM
(section i, question 10). Decision 2 stands until IQM answers: no IQM value gets a
measurement date, and no snapshot a `calibrated_at`.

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
- Uncertainty is printed next to the value with `--verbose` and in JSON (`"uncertainty"`,
  a made-up example: `0.002`), labeled "provider-reported uncertainty"; the key is omitted
  when there is none (user decision 3). IQM does not say what
  kind of uncertainty it is (standard deviation, interval half-width) [none], so Qivot never
  uses it in a delta, interval or statistical statement.

**Invalid sets** (user decision, 2026-12-31). A set carries its own `invalid` flag, and
IQM's model says "Automated systems must not use invalid sets" [pkg]
(`ObservationSetBase.invalid`). When IQM marks a quality-metric set invalid, every value in it
is `unavailable`, with the reason "IQM marked this quality-metric set invalid", whatever each
observation's own flag says.

**Missing values** (user decision, 2026-12-31). The access check of 2026-12-31 found
components with no value for some metrics. A metric on the list for which the quality-metric
set has no value for a component is `unavailable` for that component, with the reason "IQM's
quality-metric set has no value of this metric for this component", in every command: never
zero, never `changed` or `unchanged` in a comparison, and "without a usable value" in
`qivot check`.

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
These are checked by the user in IQM-3, on their own account, once section i allows it.

**Not offline: `:mock` environments.** [doc] IQM's public Qiskit guide (section
"Running a quantum circuit on a facade backend") describes a *mock environment* as "an IQM
Server that has no real quantum computer hardware", whose "Results from such executions are
just random bits", and says "IQM Resonance typically provides a mock environment for each
real quantum computer it has", named for example `garnet:mock`. A mock environment is reached
through an IQM Server URL, so it needs the network; whether it needs a token is not stated
[none]. Mock environments are therefore never used as offline tests, never appear in Qivot's
test suite or backend-name lists, and their results are never presented as a device's.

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
  are never stored, as the environment rule of `CalibrationSnapshot` already requires. (Changed in
  IQM-3 by the user's decision of 2026-12-31: the server is fixed to
  `https://resonance.iqm.tech`, no option changes it, and a capture stops when
  `IQM_SERVER_URL` names another server; the device comes from `--backend` only, so
  `IQM_QUANTUM_COMPUTER` is not read. "IQM-3 findings".)
- Captured payloads go through an IQM redactor before storage, with the same contract as
  `adapters/qiskit_ibm/redact.py`: the replaced paths are listed in `redactions`, the values
  are never kept, and a test plants a fake token in every string field and checks that no
  stored byte contains it.
- Automated reads. A capture (IQM-3) makes at most three sequential reads (static
  architecture, dynamic architecture, quality-metric set), never retries and never polls. It
  does not read the calibration set (user decision, 2026-12-31; "Access check of
  2026-12-31"). Whether IQM limits automated reads, and whether iqm-client's own HTTP session
  retries, are unknown [none] (section i, question 6) and are checked before IQM-3. (IQM-3:
  iqm-client 37.1.1 also sends one device-list request when its client is built, allowed by
  the user's decision of 2026-12-31, and its session mounts no retry adapter [pkg]; whether
  IQM limits automated reads is still unknown. "IQM-3 findings".)
- Tests use the fakes and made-up JSON only, and run with `IQM_TOKEN` and `IQM_TOKENS_FILE`
  removed from the environment.

### i. Questions to check in IQM's terms before storing or publishing IQM data

**The terms** (amendment E). [user] IQM Resonance's terms of use are at
`https://resonance.iqm.tech/terms-of-use`, read by the user on 2026-12-28. The page renders
no text for an automated reader (checked 2026-12-28), so the section numbers and their
content below are the user's reading, not quoted here. As reported: **5a** limits use to
research, testing, evaluation and feedback; **5b** and **6d** cover the user's own results,
with credit to IQM; **6a** calls the operation and performance of Resonance confidential;
**7b** requires IQM's written consent to use confidential information to develop or sell goods
or services for others. The version or date of the terms was not reported.

Each question is answered where these sections speak to it, and stays open otherwise. These
are readings of the user's report, **not legal conclusions**.

1. *Which agreement governs?* In part: the Resonance terms of use above, for a Resonance
   account. Open: their version or date, and whether an institutional agreement (for example
   through an HPC center) replaces them for some users.
2. *Who owns calibration sets, quality-metric sets and job results?* In part: 5b and 6d cover
   the user's own results, with credit to IQM. Open: whether calibration and quality-metric
   data are the user's results or fall under 6a ("operation and performance of Resonance",
   confidential). Until IQM answers, Qivot treats them as possibly confidential.
3. *What may users store?* Open; not covered by the sections reported: whether a user may
   keep calibration, quality-metric and job data in a local store, and for how long.
4. *May the user publish, redistribute or commit such data?* Own results: in part, yes with
   credit to IQM (5b, 6d). Calibration and quality data: open, and possibly confidential
   (6a). Not done until IQM answers.
5. *Benchmarking or publishing performance comparisons?* Open. 6a makes the performance of
   Resonance confidential, which may cover comparisons; 5a permits testing and evaluation.
6. *Are automated reads limited?* Open: whether the terms permit scripted reads of
   calibration data, whether a rate or volume limit applies, and whether reading a calibration
   or quality-metric set uses credits.
7. *Commercial use, and a product that records IQM data for others?* In part: 5a limits use to
   research, testing, evaluation and feedback; 7b requires written consent to use confidential
   information to develop or sell goods or services for others. A Qivot feature that records
   IQM calibration or performance data on behalf of others may need IQM's written consent;
   open until IQM says whether such data is confidential information.
8. *Are the fakes' parameters free of these terms?* Open; not covered by the sections reported.
   They ship in the Apache-2.0 `iqm-client` package, and are used in tests on that basis.
9. *Names such as "IQM", "Garnet" or "Deneb" in Qivot's output and docs?* Open.
10. *Does IQM document a measurement time* for calibration and quality-metric values (section
    e, amendment D), and if so, in which field and for which values?
11. *Mock environments* (section g, [doc]): do they publish calibration data, and is reading
    it covered by the same terms?
12. *Is every value of a quality-metric set measured before it is saved in the set* (section
    e, "Minimum ages")? Qivot's minimum age assumes so; IQM does not document it. Also:
    whether `end_timestamp` is set only when a set is finalized, and whether a finalized set
    can be reopened.

**Until IQM answers and the user approves**, no live IQM data is captured, stored, committed or
published: step IQM-3 (live capture) does not start, and no IQM device data enters a fixture,
an export or the repository. This ADR records no IQM calibration value. The
fakes' parameters are used in tests as Apache-2.0 package data, not as device data; Qivot's
own IQM observation test data is made up. (Replaced 2026-12-30 for capture and local storage
by the user's decision at the end of this ADR: private, read-only live capture once IQM-2 is
built. Committing, publishing and the rest stay closed until IQM agrees in writing.)

### j. Stored formats and identifiers

**Nothing existing changes.** Run schema version 1, snapshot schema version 1, both SQLite
tables and their columns, `ComparisonPolicy.version` for IBM-only comparisons, every method
identifier and every existing golden file stay as they are. Existing stores open
unchanged.

**New identifiers.**

- Provider ID `qiskit_iqm` (the adapter path `qivot/adapters/qiskit_iqm/`, mirroring
  `qiskit_ibm`); stored in `Run.backend.provider` and `CalibrationSnapshot.provider`.
- Backend names `iqm_fake_adonis`, `iqm_fake_apollo`, `iqm_fake_aphrodite`, `iqm_fake_deneb`,
  `iqm_fake_garnet`; live devices by the quantum computer name IQM gives.
- The extra `iqm`.
- Extraction method `qivot.iqm.observations` version 1 (snapshots, IQM-3) and a
  fake-profile extraction method for runs (IQM-1a).
- Exporter record for IQM runs: the exporter `name` carries the export option, as
  `qiskit.qasm3 basis_gates=move` for targets with `move` (user decision 4, F8), and plain
  `qiskit.qasm3` otherwise; `version` is the Qiskit version. No new field.
- Raw keys under the run's `provider_raw`: `iqm_component_indexes`, `calibration_set_id`,
  `dynamic_quantum_architecture`, `static_quantum_architecture`, `error_profile` (fakes).

**JSON output** (user decision 3): the new keys (`unusable_reason` and `uncertainty` on
calibration values; resource names and kinds on footprint resources; the renumbering note)
are **omitted when empty**, so every IBM output, text and JSON, stays byte-identical and
every existing golden file is unchanged. IQM-2 proposes whether IQM comparisons need a new
`ComparisonPolicy.version`; until then the policy identifier is unchanged. (Answered in
"IQM-2 findings": no new version; an IQM snapshot comparison names its rules in its own
identifier.)

### k. Run options on IQM fakes (amendment A)

**What iqm-client 37.1.1 does.** [pkg][test] `IQMFakeBackend.run(run_input, **options)`
reads only `shots` and calls `AerSimulator(noise_model=...).run(circuits, shots=shots)`; every
other option is dropped without a warning. [user] An outside test got three different results
from three runs with seed 7. Reproduced here (script `iqm_options.py`, outside the
repository): three direct runs with `seed_simulator=7` gave different counts; `shots` was
honored.

**Every option Qivot sends, checked** [test]:

| Option | Where Qivot sends it | On an IQM fake |
|---|---|---|
| `shots` | execution | honored |
| `seed_simulator` (`--seed`, `--seed-simulator`) | execution | **dropped** |
| `memory=True` (added by `BackendSamplerV2`) | execution, through the sampler | **dropped**; `BackendSamplerV2` then fills every shot with `0x0`: a Bell circuit returned `{'00': 500}`, seeded or not, with no error (script `iqm_sampler_memory.py`) |
| `seed_transpiler` (`--seed`, `--seed-transpiler`) | compilation | honored: three compilations with seed 7 gave the same text, for `transpile_to_IQM` and `qiskit.transpile`, levels 0 to 3; seed 8 gave other text at level 0 |
| `optimization_level` | compilation | honored: levels 0 and 3 gave different text |

**Decision.**

- **Execution.** The IQM executor never uses `BackendSamplerV2` on a fake. It calls the fake's
  `run(circuit, shots=N)`, reads `get_counts()`, splits multi-register keys into Qivot's
  per-register counts, and checks that the counts sum to the shots asked for; otherwise the
  run is stored with `status = failed` at the execution stage (rule 4). The primitive is recorded as
  `iqm.qiskit_iqm.IQMFakeBackend.run`. This departs from the `CLAUDE.md` convention "Execute
  on fake backends with `qiskit.primitives.BackendSamplerV2`", which holds for IBM; IQM-1a
  records the exception in `CLAUDE.md`.
- **`--seed` on an IQM fake** applies to compilation only. The stored `seed_transpiler` is the
  seed; the stored `seed_simulator` is null; the run output prints "note: iqm_fake_garnet
  ignores a simulator seed (iqm-client 37.1.1); --seed set the transpiler seed only; no
  simulator seed is recorded", and `provider_metadata` records the same fact. With a null
  simulator seed, the shared-seed rule (M1.1c) never treats two IQM fake runs as drawn with
  one seed, which is true: their samples are independent.
- **An explicit `--seed-simulator`** on an IQM fake exits 2 before anything is loaded or
  stored, with the reason ("iqm_fake_garnet ignores a simulator seed in iqm-client 37.1.1;
  remove --seed-simulator"). The hub's run action says the same.
- The adapter declares which options its fakes honor (fix F9), so the CLI decides from the
  declaration, never from the backend name. A later iqm-client that honors the seed changes
  the declaration in a reviewed step, with a test.

### l. Testing and CI with two environments (amendment C)

The `ibm` and `iqm` extras cannot share an environment (section a), so the gates run in two
environments. Every test still runs somewhere, and none is skipped for a missing SDK.

**Layout.**

- Code that imports the IQM SDK lives in `src/qivot/adapters/qiskit_iqm/sdk/`. SDK-free IQM
  code (the readers of stored JSON, the backend-name list, the option declaration) lives in
  `src/qivot/adapters/qiskit_iqm/` outside `sdk/`, and is checked in both environments.
- One SDK-free boundary module, `src/qivot/adapters/qiskit_iqm/boundary.py`, is the only
  module outside `sdk/` that names the `sdk` package. Its factory imports the SDK adapter
  inside the function and returns it as the `ProviderAdapter` Protocol of
  `qivot/core/ports.py` with one `typing.cast`. The CLI and every other module reach the IQM
  SDK only through this factory. Inside `sdk/`, a module-level annotated assignment
  (`_CONFORMS: ProviderAdapter = IqmAdapter()`, or the same for each port) makes the IQM
  environment's mypy check the adapter against the Protocol.
- Tests that need the IQM SDK live in `tests/iqm/` and carry `pytestmark = pytest.mark.iqm`.
  Test modules that need the IBM SDK carry `pytestmark = pytest.mark.ibm`. On 2026-12-28, 15
  modules import an IBM SDK module or the IBM adapter's package directly (among them
  `test_cli_e2e.py`, `test_footprint_parity.py`, `test_preflight.py` and
  `test_snapshot_live.py`); others may reach the SDK through the CLI. IQM-1a settles the list
  by running the unmarked tests in the IQM environment, where any test that still needs the
  IBM SDK errors, and marks it. Every other test is provider-free and runs in both
  environments.
- The markers `ibm` and `iqm` are registered in `pyproject.toml`.

**Which environment runs what.**

| Gate | IBM environment (`.[ibm,dev]`) | IQM environment (`.[iqm,dev]`) |
|---|---|---|
| `ruff check .`, `ruff format --check .` | yes | no (environment-independent) |
| `mypy --strict src tests scripts` | yes, with `src/qivot/adapters/qiskit_iqm/sdk/` and `tests/iqm/` excluded by `[tool.mypy] exclude`, and the `follow_imports = "skip"` override below, both in `pyproject.toml` | no |
| `mypy --strict --config-file mypy-iqm.ini src/qivot/adapters/qiskit_iqm src/qivot/core tests/iqm` | no | yes; `mypy-iqm.ini` repeats the strict settings with neither the exclusion nor the override, so `sdk/` is fully checked |
| experiments mypy (`MYPYPATH=...`) | yes | no |
| `pytest -q` | provider-free and `ibm` tests | provider-free and `iqm` tests (`QIVOT_TEST_PROVIDER=iqm`) |
| architecture tests (`tests/test_architecture.py`, provider-free) | yes | yes |

The command `.venv/bin/pytest -q` keeps meaning the IBM environment (`QIVOT_TEST_PROVIDER`
defaults to `ibm`), so the existing gate commands of `CLAUDE.md` keep their text; IQM-1a adds
the IQM environment's commands to `CLAUDE.md`. `mypy --strict` checks files named on its
command line even if `exclude` matches them (checked 2026-12-28 with mypy 2.5.0), so the IQM
environment uses its own config file rather than naming excluded paths.

**Why `exclude` is not enough, and the tested solution.** `[tool.mypy] exclude` only keeps
mypy from *discovering* files; it still *follows* an import into an excluded file, also an
import written inside a function. If any checked module imports `qiskit_iqm.sdk`, the IBM
environment's mypy analyzes the SDK module and reports `import-not-found` for `iqm`. The IBM
environment's `pyproject.toml` therefore adds a per-module override:

```toml
[[tool.mypy.overrides]]
module = ["qivot.adapters.qiskit_iqm.sdk", "qivot.adapters.qiskit_iqm.sdk.*"]
follow_imports = "skip"
```

With `follow_imports = "skip"`, every name imported from `sdk` is `Any`, and `--strict` then
reports the call site (`no-any-return`) wherever an untyped `Any` leaks out. Hence the single
boundary with one `cast` to the Protocol: everything past it is fully typed. Tested on
2026-12-28 with mypy 2.5.0 on a scratch package with the same layout (outside the
repository): `exclude` alone gave `import-not-found` in the SDK module (1 error);
`exclude` and the override without a boundary gave `no-any-return` at the CLI's call
(1 error); `exclude`, the override and the boundary gave "Success: no issues found"; a wrong
argument type at the CLI's call through the boundary was still reported (`arg-type`); a
direct import of `sdk` from the CLI, bypassing the boundary, was reported (`no-any-return`);
in the IQM environment (iqm-client 37.1.1 installed), its own config checked `sdk/`, the
boundary and `tests/iqm` with "Success", and an SDK adapter whose method no longer matched
the Protocol was reported at the conformance assignment. Should a module checked in the IQM
environment ever reach the IBM adapter's SDK modules, `mypy-iqm.ini` gets the mirror override
for them.

**A missing SDK is never a skip.** `tests/conftest.py` reads `QIVOT_TEST_PROVIDER` (`ibm` or
`iqm`, default `ibm`; anything else is a usage error). If that provider's SDK modules cannot
be found, the session stops with a non-zero exit and names the extra to install. The other
provider's marked tests are deselected, so pytest's summary counts them ("N deselected"),
never skipped. The session guards split by provider: the socket guard in both; the IBM
account guard only with `ibm`; with `iqm`, `IQM_TOKEN`, `IQM_TOKENS_FILE` and `IQM_SERVER_URL`
are removed from the environment and the IQM client constructors raise.

**Architecture tests added** (provider-free, both environments):

- `test_only_adapters_import_provider_sdks` and `test_domain_and_core_never_import_provider_sdks`
  extend `PROVIDER_SDKS` with `iqm`.
- `test_iqm_sdk_only_in_its_sdk_package`: only `src/qivot/adapters/qiskit_iqm/sdk/` imports
  `iqm`.
- `test_iqm_sdk_named_only_by_its_boundary`: outside `sdk/`, only
  `src/qivot/adapters/qiskit_iqm/boundary.py` imports `qivot.adapters.qiskit_iqm.sdk`, at any
  depth, including inside functions; `tests/iqm/` may import it too.
- `test_readers_import_without_provider_sdks`: each adapter's SDK-free modules import in a
  subprocess with both providers' SDKs blocked.
- `test_test_markers_match_sdk_imports`: every test module that imports an IBM SDK module (or
  the IBM adapter's SDK modules) is marked `ibm`; every module in `tests/iqm/` is marked
  `iqm`; no test uses `importorskip`, or `skipif` on an SDK.

**CI.** `.github/workflows/ci.yml` keeps its job `gates` unchanged, so its two checks keep
their names: **`gates (Python 3.12)`** and **`gates (Python 3.13)`**. IQM-1a adds a job
`gates-iqm` with `name: gates-iqm (Python ${{ matrix.python-version }})` and the matrix
`["3.12", "3.13"]` (iqm-client 37.1.1 requires Python >=3.11,<3.15 [meta]). Its steps:
install `.[iqm,dev]`; `pip check`; a step that exits non-zero if `qiskit_ibm_runtime` can be found;
the IQM mypy command above; and `QIVOT_TEST_PROVIDER=iqm .venv/bin/pytest -q`. The two new
checks to add to the GitHub ruleset are, exactly:

- **`gates-iqm (Python 3.12)`**
- **`gates-iqm (Python 3.13)`**

They appear only after IQM-1a's workflow change has run once on a pull request, and should
be added to the ruleset then.


## Provider-neutral fixes this forces in the core

Each is reviewable on its own and keeps IBM behavior and output, text and JSON, byte-identical
(new keys are omitted when empty, user decision 3).

- **F1. Physical identity of an index** (IQM-1b; rule of amendment B). A new SDK-free port,
  `PhysicalResourceNames`, gives core the index-to-name map a run recorded, and says whether
  the provider's runs need one (IQM: yes; IBM: no, the index is the physical qubit). Core
  translates each run's footprint from indexes to names with that run's own map, then
  compares footprints and hardware by name (`compare_footprints`, `compare_hardware`,
  `footprint_ages`, `compare_snapshots`, the check service). A renumbering between two runs
  is a note, never `not_comparable` and never a change. `not_comparable` only when a needed
  map is missing or malformed (absent, not one-to-one, or not covering a footprint index).
  `CalibrationReader.select`, `SnapshotResourceIndex.missing_resources` and
  `MeasurementResourceIndex.resource` receive names where the provider uses them.
- **F2. Resource kinds in a footprint** (IQM-1b). The footprint stays integers (ADR 0004
  unchanged). An adapter may label an index with a kind and a name (`resonator CR1`); output
  never calls a resonator a qubit.
- **F3. Unusable values and uncertainty** (IQM-2). `CalibrationValue` gains `unusable_reason`
  (a value with a reason is never usable) and `uncertainty` (provider-reported, never used in
  any calculation), both omitted from output when empty. The calibration comparison treats a
  value with a reason as unavailable. Not persisted: comparisons, ages and checks are never
  stored. IQM-2 proposes whether IQM comparisons need a new policy version.
- **F4. Provider dispatch** (IQM-1a). One registry in the CLI of the installed and SDK-free
  supports of each provider, replacing the hard-wired `{PROVIDER_ID: ...}` maps in `app.py`;
  `qivot run` finds the adapter from the explicit backend-name lists (section a).
- **F5. Doctor and hub per provider** (IQM-1b). Extra checks, credential presence lines and
  hub actions per provider (section a).
- **F6. Neutral fake-package field.** `FakeRunSide.qiskit_ibm_runtime_version` becomes
  `fake_package_version` with the package name beside it. Waits until a provider other than
  IBM has a listed fake; not in this plan.
- **F7. Dropped for now** (user decision 2): IQM snapshots are selected by full ID or prefix
  only; snapshot selectors are unchanged.
- **F8. Export option in the exporter name** (IQM-1b; user decision 4). No new field: the
  IQM adapter records `qiskit.qasm3 basis_gates=move` as the exporter `name` for targets with
  `move`, so Qivot 0.2.0 can still read every IQM run.
- **F9. Run options a fake honors** (IQM-1a; amendment A). Each adapter declares, per backend,
  whether a simulator seed takes effect. The CLI applies `--seed` to compilation only where it
  does not, stores `seed_simulator` as null, prints the note of section k, and exits 2 on an
  explicit `--seed-simulator`. IBM's declaration is "honored", so IBM behavior is unchanged.

## Not in the first version

- No live IQM job execution (paid QPU time), in any step of this plan, and no mock
  environments (`:mock`).
- No live IQM data captured, stored, committed or published until IQM answers section i and
  the user approves it. (Replaced 2026-12-30: capture and storage in a separate local store,
  for the user's private testing, once IQM-2 is built; see "Decision of 2026-12-30".)
- No historical lookups or backfill for IQM.
- No measurement ages for IQM values (section e), and no `calibration_age` check that can be
  met on IQM data; no `calibrated_at` for IQM snapshots, and no `BACKEND:latest` for them.
- No repeatable sampling on IQM fakes: a simulator seed has no effect in iqm-client 37.1.1
  (section k).
- No fake-to-device mapping for IQM, so no `snapshot compare-run` for IQM fakes.
- No pre-flight (`snapshot ages --workload`) on IQM snapshots before IQM-4.
- No cross-provider hardware comparison: IBM and IQM runs compare distributions and
  observables only. (Corrected 2026-12-31: in the code that was built, the result
  distribution of an IBM run against an IQM run is `not_comparable` too, with the reason
  "bit-order convention unverified" (`compare/distribution.py`); the cross-provider step in
  `PLAN.md` addresses it. Since that step, they are compared when both providers declare
  equal counts conventions; see "Cross-provider results: findings".)
- No Cirq or Qrisp workloads; IQM workloads are Qiskit circuits.
- No single environment for both providers (section a).
- No IQM device data in the repository, fixtures, release files or docs.

## Build plan (each step with its own approval)

1. **IQM-1a, offline runs on Garnet (no network).** The `iqm` extra; provider dispatch (F4);
   run options (F9, section k); the two-environment test and CI setup (section l); `qivot
   run`, record, `qivot runs` and `qivot show` on `iqm_fake_garnet`, with the index-to-name
   map stored in the run. IQM runs can be read in the IBM environment. `qivot compare` of two
   IQM runs gives distributions and observables; the footprint and hardware sections are
   withheld with a reason until IQM-1b. Acceptance criteria: `PLAN.md`, section "IQM"
   (proposed for the user's approval).
2. **IQM-1b, comparison by name and the other fakes (no network).** Comparison by name (F1),
   Star devices and resonator labels (F2, F8), the other four fakes with footprint parity,
   and `qivot doctor` and the hub per provider (F5).
3. **IQM-2, IQM observations offline (no network).** The observation projection, the
   non-measurement list, invalid values and uncertainty (F3), on made-up observation-set JSON
   from a committed generator; `snapshot ages` and `check` on such synthetic snapshots stored
   by tests; the proposal on IQM's policy version. No IQM device data. Since 2026-12-31 it
   also covers the closed list of metric names, placeholder `source` and `tags`, the set's
   own times and missing values (section e, section f, "Access check of 2026-12-31"), and
   its made-up JSON includes short-form observations. It starts after the cross-provider
   results (user decision, 2026-12-31).
4. **IQM-3, live read-only capture (by the user; gated on section i and the user's
   approval; since 2026-12-30, on IQM-2 being built, under "Decision of 2026-12-30").** `qivot snapshot capture --provider iqm --backend <IQM device>` (IQM-3: the flag is required) reads the static and dynamic
   architectures and the current calibration set's quality-metric set once, redacted,
   through the user's `IQM_TOKEN`, and stores the quality-metric set, the calibration set ID
   and the architecture needed for names; never the calibration set itself (2026-12-31). The
   user's live check records what real data looks like in this ADR's Findings, without
   values, counts, exact dates or the names received (the repository is public), and revises
   the rules of sections e and f.
5. **IQM-4, pre-flight and release.** `snapshot ages --workload` against a target built from
   a stored IQM snapshot's DQA, the docs (README, `docs/architecture.md`,
   `docs/data-model.md`, `CHANGELOG.md`) and a release under ADR 0009.
   (Split 2027-01-01 by user decision: the release part is release 0.4.0, under ADR 0009;
   the pre-flight part is IQM-5, a later step with its own design, because a stored IQM
   snapshot keeps only component names, not the architecture a target would be built from.)

## Consequences

- **Good:** the second provider tests the ports, as ADR 0002 intended, and finds four
  IBM-shaped assumptions (stable indexes, measurement dates, always-usable values, options a
  simulator always honors) that the core can lose without changing IBM's output.
- **Good:** every read-only command works on every stored run, whichever SDK is installed.
- **Cost:** two environments, two CI jobs and two test selections, until IQM's client accepts
  Qiskit 2.5+ and pydantic 2.13+.
- **Cost:** no calibration ages for IQM, until IQM documents a measurement time; no
  repeatable sampling on IQM fakes, until iqm-client honors a simulator seed.
- **Risk:** IQM marks `ObservationFinder` and `get_calibration_quality_metrics` as
  experimental, with "no backwards compatibility" [pkg]. The adapter reads the documented
  pydantic models (`ObservationData`, `ObservationSetData`) instead, and pins the client's
  major version.
- **Risk:** a fake that drops options without a warning (section k) can return plausible but
  wrong data through a generic primitive. The IQM executor checks its counts against the
  shots asked for, and IQM-1a tests that a Bell circuit on `iqm_fake_garnet` yields more than
  one outcome.
- **Revisit when:** iqm-client supports Qiskit 2.5+ and pydantic 2.13+, or honors a simulator
  seed or `memory`; IQM documents a measurement time; IQM answers section i; QPY or native
  footprints arrive (ADR 0004).

## Acceptance of 2026-12-28

Accepted by the user on 2026-12-28 with these decisions and amendments, applied above. Where
an earlier sentence of this ADR disagrees with them, they take precedence.

**Decisions (the user's, 2026-12-28).**

1. Two environments, one store; the extra `iqm`; the provider ID `qiskit_iqm` (sections a, j).
2. `measured_at` and `calibrated_at` stay null for IQM. IQM snapshots are selected by ID or
   prefix only. F7 is dropped for now (section e).
3. Invalid values are unavailable; uncertainty is shown, never used. New keys are omitted when
   empty, so IBM output stays byte-identical. IQM-2 proposes whether IQM comparisons need a
   new policy version (sections f, j; F3).
4. F8: the export option is recorded in the exporter name; no new field.
5. M2b waits until IQM-1b is done (`PLAN.md`; corrected 2026-12-28 from "IQM-1a").

**Amendments.**

- **A. Seeds and run options** (section k, F9). `IQMFakeBackend.run` reads only `shots`;
  verified in the source and by test. `--seed` on an IQM fake applies to compilation only,
  the stored simulator seed is null and the output says so; an explicit `--seed-simulator`
  exits 2 with the reason. Every other option was checked: `seed_transpiler` and
  `optimization_level` are honored; `memory` is dropped, which makes `BackendSamplerV2`
  return all-zero counts, so the IQM executor uses the fake's `run` and checks its counts.
- **B. Translate, then compare by name** (section d, F1). A renumbering alone is a note,
  never `not_comparable` and never a change; `not_comparable` only for a missing or
  malformed map. The index shift was reproduced.
- **C. Testing and CI** (section l). Two environments, provider markers, no skip for a missing
  SDK, mypy with `exclude`, a `follow_imports = "skip"` override and one typed boundary
  (tested; corrected 2026-12-28, as `exclude` alone does not stop mypy following an import),
  the architecture tests named, and the CI job `gates-iqm` with the checks
  `gates-iqm (Python 3.12)` and `gates-iqm (Python 3.13)`; `gates (Python 3.12)` and
  `gates (Python 3.13)` keep their names.
- **D. Measurement time** (section e): whether IQM documents a measurement time is an open
  question for IQM (section i, question 10). Decision 2 stands.
- **E. The terms** (section i): the user's reading of sections 5a, 5b, 6a, 6d and 7b of the
  Resonance terms of use; questions answered where these speak to them, the rest open. Not
  legal conclusions. No live IQM data is captured, stored, committed or published until IQM
  answers and the user approves it.
- **F. Other facts** (sections g, h, i): open questions on whether automated reads are
  limited and what users may store (section i, questions 3 and 6); mock environments
  (`:mock`), as IQM's public Qiskit guide describes them, return random bits from an IQM
  Server without hardware and are never offline tests. No calibration value is recorded.
- **G. IQM-1 split** into IQM-1a and IQM-1b (build plan).

## IQM-1a findings (2026-12-28)

Recorded while building IQM-1a on branch `feat/iqm-1a-offline-runs`. They clarify how the
accepted decisions were built; none changes a decision.

- **Not collected rather than deselected** (section l). A test module that imports
  `qiskit_ibm_runtime` at module level cannot be imported in the IQM environment, and pytest
  deselects only after importing. `tests/conftest.py` therefore recognizes a module of the
  other provider by its exact line `pytestmark = pytest.mark.ibm` (or `iqm`), without
  importing it, does not collect it, and prints how many modules it left out. A marked test
  function in an unmarked module is deselected. Nothing is skipped, and a missing SDK for the
  selected provider stops the session with exit code 4.
  `test_test_markers_match_sdk_imports` checks the marker line against the imports.
- **Which tests need the IBM SDK** (section l). Running the unmarked suite in the IQM
  environment settled the list: 25 modules carry the `ibm` mark (many reach the IBM fakes
  through the CLI or a module-scoped fixture) and one function carries it in
  `test_calibration_ibm.py`. `qiskit` and `qiskit_aer` are in both environments, so only
  `qiskit_ibm_runtime` and the IBM modules that import it require the mark. Two existing
  tests skip on a platform (`pytest.importorskip("pty")`, `skipif` on `sys.platform`); the
  rule forbids skipping on an SDK.
- **Shared Qiskit code.** The workload loader, the circuit summary and `layout_of` moved to
  `adapters/qiskit_common/`, used by both adapters; the IBM modules re-export them, and IBM
  output is unchanged.
- **Backend names.** IQM-1a lists `iqm_fake_garnet` only; the other four fakes come with
  IQM-1b, as the build plan says. A name no adapter lists goes to IBM, as before the
  registry.
- **Static architecture.** iqm-client 37.1.1 keeps a fake's static quantum architecture only
  in the private attribute `IQMFakeBackend.__sqa`; the adapter reads it there, and a version
  without it stores the run as failed at the snapshot stage.
- **Footprint of an IQM run against an IBM run.** Withheld too, with the same reason, since
  their indexes name different devices' resources; the hardware section keeps the
  cross-provider result (`not_comparable`).
- **Cross-environment reads.** Every `runs`, `show` and `compare` output was byte-identical
  in the two environments except the numpy version (2.5.5 and 2.6.0) that a comparison's
  sampling floor records in `rng`; the numbers were equal.
- **Qivot 0.2.0** reads a store with IQM runs (`runs`, `show`, `compare` exit 0). It compares
  two IQM runs' footprints by Qiskit index, which IQM-1a withholds.

## IQM-1b findings (2026-12-29)

Recorded while building IQM-1b on branch `feat/iqm-1b-compare-by-name`. They clarify how the
accepted decisions were built, and they name where the build differs from the text above.

- **F1 port and scope.** The port is `ComponentNames` (`core/ports.py`), not
  `PhysicalResourceNames`, since an IQM index can name a computational resonator. It applies
  to `qivot compare` only (`compare/by_name.py`). Snapshot comparison, ages and checks are not
  offered for IQM before IQM-2 and IQM-4, and they take names when they are.
  `CalibrationReader.select` still receives indexes: each side is selected with its own
  indexes, and the IQM reader translates them with that snapshot's map. The IQM-1a
  withholding (`IQM_WITHHELD`) is removed.
- **Different devices.** Two runs whose backend names differ are `not_comparable` by name,
  since two devices can both have a `QB1`. This covers an IQM run against an IBM run, whose
  footprint IQM-1a withheld.
- **F2.** A component's kind comes from the stored static architecture (`qubits`,
  `computational_resonators`). `ResourceKind` gains `computational_resonator`, and output
  never calls a resonator a qubit. The transpiled `CircuitSummary.num_qubits` of a Deneb run
  is Qiskit's circuit width and counts `CR1` (7). That field is unchanged; `Backend.num_qubits`
  is 6.
- **F8.** The exporter name is `qiskit.qasm3 basis_gates=U,move`, not `basis_gates=move`:
  `qasm3.dumps` keeps `U` as its default basis gate, and the name records the exact option.
  It is used only when the compiled circuit uses `move`.
- **Fake-profile values.** The error profile's numbers are the inputs of the fake's noise
  model. The hardware section labels them (`value_origin`) as simulator model inputs, not
  device measurements or reported fidelities, and the summary heads their magnitudes
  "Model-input magnitudes". `r` reads the profile's `prx`; `cz` is read in either order and
  `move` only in its own.
- **Engine version.** Unchanged (`qci.compare.engine.4`), so every comparison without names
  keeps its ID and output byte for byte; every IBM golden file is unchanged. A comparison by
  name has different content than IQM-1a gave for the same runs, so it adds its naming
  method (`qiskit_iqm.component_names.v1`) to `comparison_id` and to the new
  `resource_naming` field.
- **Seed note on other versions** (F9). The note names the installed iqm-client. That a fake
  ignores the simulator seed was checked on 37.1.1 only; on any other version in the allowed
  range, Qivot still neither applies nor records a seed, and the note says that the version
  was not checked.
- **Unlisted names.** In an environment where another provider is installed, an unlisted
  name exits 2 with the names the environment supports and the statement that IBM backend
  names need a separate environment with the `ibm` extra. The IBM and core-only environments
  keep their messages.
- **No measurements** (provider conformance, which replaces build item 6). One rule on every
  provider, in `RunService`: the run is succeeded, with no counts and a note. Register values
  that no measurement wrote are kept raw under the note. This changes IBM runs of a circuit
  with classical bits but no measurement, which stored those values as counts. No golden
  file covers such a run.
- **F5.** Doctor reports the `iqm` extra and whether `IQM_TOKEN` or `IQM_TOKENS_FILE` is set.
  It looks up the name only, never the value, and says that no Qivot command uses an IQM
  service yet. The hub runs IQM workloads.
- **Fixture provenance.** The committed Garnet fixtures record git commit `0ae9677` of the
  IQM-1a branch. The rebase merge gave that commit a new hash on `main` (`9a65b5e`), so the
  recorded commit is not on `main`; the tree is the same.

## Decision of 2026-12-30: live IQM data before IQM answers

Recorded from the user's release 0.3.0 prompt (2026-12-30). Documentation only: no code in
that step reads, captures or stores live IQM data.

- **IQM has not answered** the questions of section i.
- **Private live capture is approved.** The user approves live, read-only capture from the
  user's own IQM account, for private testing on the user's own computer, once IQM-2 is
  built. This replaces the rule of section i and "Not in the first version" that nothing is
  captured before IQM answers.
- **Nothing leaves that computer.** Until IQM agrees in writing, no live IQM data, and no
  statistics derived from it, is committed, published, shown in a demo, used in a commercial
  product or exposed to an AI agent.
- **A separate store.** Live IQM data goes in its own store, separate from the default one
  (a `QIVOT_HOME` of its own). No MCP or agent feature may read that store.
- **The user runs every live command.** No agent handles the user's token (section h).
- **Out of scope for this project's agents:** `site/` on `main`, and the MCP branches, which
  are a teammate's work and are not part of 0.3.0.

The user's answers of the same day on IQM-1b's open questions: the compilation section of a
renumbered pair stays as it is (compared by index) and is revisited before live capture; the
Garnet fixtures stay as recorded, with their README naming `9a65b5e` as `0ae9677`'s commit
on `main`; the component name order stays; `qivot doctor` shows the IQM token line only
where the `iqm` extra is installed.

## Access check of 2026-12-31

Recorded from the user's prompt of 2026-12-31. Documentation only. The user ran the check on
their own IQM account, read-only, with iqm-client 37.1.1, before IQM-2, with their own
approval: an exception to "once IQM-2 is built" in the decision of 2026-12-30. No agent ran
it or handled the token. This repository is public, so no calibration value, count, exact
date or name the user received is recorded here or anywhere in it.

**Result.**

- **Access confirmed.** The quality metrics and the calibration set can both be read through
  iqm-client.
- **No `source` from IQM.** `source.type` was `source_not_loaded` on every observation.
  Verified in the package [pkg]: `ObservationData.from_observation_lite` fills in that
  placeholder, and the placeholder `tags`, when the server sends the short form (section e).
- **One time per set.** All observations of a set shared one `created_timestamp`, and the set
  was finalized almost at once after it was created.
- **Gaps.** Some components had no value for some metrics.

**Design changes (the user's decisions, 2026-12-31).** Applied above; where earlier text
disagrees, these take precedence.

1. Section e: the `source.type` rule is replaced by a closed list of metric names, taken from
   the package or IQM's public documentation. Unknown names are excluded and reported.
   Placeholder `source` or `tags` are never stored or shown as if IQM had provided them.
2. A set's `created_timestamp` and `end_timestamp` are its own times, shown as "set created"
   and "set finalized", never as measurement times. `measured_at` and `calibrated_at` stay
   null (section e, "The set's own times").
3. A capture keeps only the quality-metric set, the calibration set ID and the architecture
   needed for names. It does not capture the full calibration set: that set is mostly
   control settings, Qivot does not need it, and it may be confidential (section h, build
   plan step 4). iqm-client's quality-metric response already names its calibration set
   (`QualityMetrics.calibration_set`, the set's metadata without its observations) [pkg].
4. A missing metric for a component is `unavailable`, with a reason (section f, "Missing
   values").
5. The check ran before IQM-2 with the user's approval. The rest of the decision of
   2026-12-30 stands: nothing from live IQM data, and no statistics from it, is committed,
   published, shown in a demo, used in a commercial product or exposed to an AI agent until
   IQM agrees in writing; live data goes in its own store; the user runs every live command.

**The user's answers of the same day (second prompt).**

6. `t2_echo_time` and `init_error` are added to the list of metric names (section e), verified
   in `iqm/cpc/core/observation/observation_parameters.py` [pkg].
7. When IQM marks a quality-metric set invalid, every value in it is `unavailable`, with that
   reason (section f, "Invalid sets").

**Order of work** (user decision, 2026-12-31): the cross-provider results first, then IQM-2.
The cross-provider step compares result distributions and observables between IBM and IQM
runs, which are `not_comparable` today, with the reason that the bit-order convention is unverified
(`PLAN.md`, section "Cross-provider results").

**The user's answers of 2026-12-31 (cross-provider prompt), on the access-check step's open
questions.**

8. None of the five proposed metric names is added. Qivot captures only the quality-metric
   set; a name is revisited if IQM documents it there.
9. `init_error`: each combination of suffixes (`:herald=…:measure=…`) stays its own parameter,
   as the rule of section e for suffixes says.
10. The README keeps naming the released version, 0.3.0.

## Cross-provider results: design (2026-12-31)

Design note for the step "cross-provider results" (`PLAN.md`), written before any code. It
lets `qivot compare` compare the result distribution and observables of an IBM run with an
IQM run, which are `not_comparable` today ("providers differ (...); bit-order convention
unverified", `compare/distribution.py`). Hardware and footprint stay `not_comparable` across
providers (section a, IQM-1b findings), unchanged.

**1. A declared counts convention per provider.** Each adapter declares, in an SDK-free
module, how the counts it stores are written: the bit order inside a key (Qiskit's: the
rightmost character is the register's bit 0), the register order (stored counts are one map
per classical register, keyed by register name; the provider's joined key is split by the
adapter), and the separators (none in a stored key, which holds only `0` and `1`; the raw
Qiskit key joins registers with one space, last register first). The declaration is a small
frozen model with an identifier (for example `qiskit.counts.per_register.rightmost_bit_0.v1`).
Two declarations are equal only if every field is equal. A provider with no declaration has
no convention, never a default one.

**2. A declaration counts only if the conformance tests prove it.** The shared conformance
tests (`tests/test_provider_conformance.py`, both environments, every fake) gain a check that
renders, from the declaration alone, the key each register should hold for circuits whose
answer is known: an asymmetric circuit (one register, `x` on some qubits only, measured to
bits in an order that differs from the qubit order) and circuits with several classical
registers of different sizes. The stored counts must hold that key in most shots, register
by register. A test feeds a deliberately flipped declaration to the same check and expects
it to fail, so the check can tell the two orders apart.

**3. The gate.** Where the providers differ, the distribution and observables are compared
only if both providers declare a convention and the two are equal. Otherwise the section is
`not_comparable`: an undeclared provider keeps today's reason word for word ("providers
differ (A vs B); bit-order convention unverified"), and unequal declarations name both. Every
other rule of the gate stays as it is, among them the limit of one classical register: two
runs with several registers stay `not_comparable` with today's reason, in both directions.

**4. When are two circuits the same?** The evidence is the existing rule of the gate,
unchanged: both runs store a complete logical OpenQASM 3 export (`qasm3_error` null) and the
two texts are equal, character for character. The text is the whole program in a language
with a specification, not a hash of a Qiskit object: it declares every classical register
with its size (`bit[2] c;`), every operation, and which qubit each measurement writes to
which bit. Equal text therefore means the same circuit and the same register shape, whichever
Qiskit version wrote it. A different exporter version alone is shown in the logical-circuit
section (`changed (qasm3_exporter)`, as today) and does not block the distribution. Qivot
never normalizes or reparses the text to make two exports equal: if two Qiskit versions write
the same circuit differently, the result is `not_comparable` ("logical circuit changed
(OpenQASM 3 text differs)"), and in a cross-provider pair the reason adds that the exporters
differ. A missing or failed export stays `not_comparable`. The stored register names of the
counts must also be equal (existing rule), and the key width must agree (existing rule).

**5. Stored runs.** The declaration belongs to the provider ID that every stored run already
records (`backend.provider`). Both adapters have stored this convention since they first
stored counts (IBM since M0; IQM since IQM-1a, in 0.3.0), so runs stored by 0.3.0 compare
without being read differently or rewritten. A future adapter that changes its convention
must record a new identifier in the run; that is not needed now.

**6. Wording.** A cross-provider comparison adds one note to the distribution: the providers
and devices differ (both named), the counts were read under one declared convention (named),
and the comparison does not attribute any difference to a provider, a device or anything
else. No vendor is ranked or named as preferable.

**7. Statistics across providers.** The TVD sampling floor tests H0 "both runs sampled one
shared distribution", estimated by pooling the counts, resampled at each run's own shot
count; the Wilson intervals are per run and the Newcombe interval takes two independent
binomials with their own n. Their assumptions: shots within a run are independent and
identically distributed, and the two runs are independent of each other. Different shot
counts are within these assumptions (each run is resampled and estimated at its own n).
Two runs on different providers' simulators are independent: separate simulator processes,
and an IQM fake records no simulator seed (section k), so the shared-seed rule never applies
to such a pair. On real hardware, drift within a job violates the first assumption; the
existing caveat says so. No statistic is left out, so none needs a reason.

**8. The policy version: the user's decision, before building.** `ComparisonPolicy` is
`qci.compare.v3`, its field `distribution_requires_same_provider` is `true`, and the policy is
hashed into every `comparison_id` and written into every comparison's JSON and every golden
file. Comparing two providers' distributions changes that rule, and `CLAUDE.md` requires a
new policy version for a changed rule. The options:

- **A. One new policy, `qci.compare.v4`, for every comparison.** It replaces
  `distribution_requires_same_provider` with `distribution_requires_equal_counts_conventions`.
  Simple and uniform, but every `comparison_id`, every comparison's JSON, the
  `Comparison sha256:` line of every text output and every IBM golden file change. This
  breaks the rule that same-provider output stays byte-identical.
- **B. `qci.compare.v4` only where the providers differ and both declare a convention
  (recommended).** Every other pair, same-provider pairs and pairs with an undeclared provider
  included, keeps `qci.compare.v3` exactly, so its output, ID and golden files stay
  byte-identical. v4 differs from v3 only in the provider rule, and gives the same result as
  v3 on every pair v3 can compare. The cost: the policy is chosen per pair, which must be
  stated in `docs/architecture.md` and in the comparison's limitations for v4.
- **C. Keep `qci.compare.v3` and add the convention to `comparison_id`**, as IQM-1b did for
  naming. Rejected: the JSON would still say `distribution_requires_same_provider: true`
  above a cross-provider distribution, which is untrue, and a rule would change without a new
  version.

Nothing past this note and the acceptance criteria in `PLAN.md` is built until the user
chooses.

## Cross-provider results: findings (2026-12-31)

**The user's decisions (2026-12-31, second prompt of the step).** Option B: `qci.compare.v4`
only when the providers differ and both declare a counts convention; every other pair keeps
`qci.compare.v3` byte for byte; unequal declared conventions are `not_comparable`; the policy
is chosen per pair, and the docs say so. The one-register limit stays (lifting it is in the
`PLAN.md` backlog); the conformance tests still prove the convention on several registers.
Exact text equality stays: never normalize or guess. The sampling floor and the intervals
assume independent shots from a stable device; the design and `--verbose` output say so.

**An outside check** exported 12 circuits with Qiskit 2.6.3 and 2.1.2. Nine gave identical
text: Bell, GHZ, rotations, mixed standard gates, a decomposed QFT, a custom gate, an
`if_test`, several registers, and reset with delay. A QFT block and `initialize` could not be
exported by either version ("non-unitary subroutine calls are not yet supported"). A circuit
with a raw `unitary` matrix gave different text, because the two versions decompose it
differently.

**Built** (branch `feat/cross-provider-results`):

- `qivot.domain.counts.CountsConvention` (identifier, bit order, one map per register, no
  separator); `adapters/qiskit_ibm/counts.py` and `adapters/qiskit_iqm/counts.py` declare
  `qiskit.counts.per_register.rightmost_bit_0.v1`, SDK-free; the provider registry offers
  them (`counts_conventions()`), and `qivot compare` passes them to `CompareService`.
- `ComparisonPolicy` accepts `qci.compare.v4`, whose only difference is
  `distribution_requires_same_provider: false` with the new field
  `distribution_requires_equal_counts_conventions: true`. The field is left out of v3's JSON,
  and a validator keeps the two versions apart. `ENGINE_VERSION` is unchanged. Under v4 the
  two convention identifiers enter `comparison_id` and the field `counts_conventions`, as
  `resource_naming` did in IQM-1b.
- Under v4 the gate's first note names both providers and devices; a comparable pair adds
  that the counts were read under one declared convention and that no difference is
  attributed to a provider, a device or anything else. The logical-circuit reasons name the
  case: "<side> run has no logical OpenQASM 3 export (<exporter>: <its error>)", followed by
  "without both exports, Qivot cannot tell whether the circuits are the same"; or "logical
  circuit OpenQASM 3 text differs (<exporter> vs <exporter>); this can mean different
  circuits, or one circuit written differently by two Qiskit versions, and Qivot cannot tell
  which"; with one exporter on both sides, "logical circuit changed (OpenQASM 3 text differs;
  <exporter> on both sides)". v3's reasons are unchanged.
- The limitations of a v4 comparison, shown by `--verbose` and in the JSON, add five lines:
  the per-pair policy, no attribution or ranking, no hardware or footprint across providers,
  the text-equality rule with its known limit, and the stable-device assumption.

**Verified before documenting the advice** (2026-12-31; `scripts/export_qasm3_cases.py`,
output committed in `tests/fixtures/qasm3/`, run in both environments). `initialize` and a
QFT appended as a circuit instruction cannot be exported by either version; after
`decompose()` in the workload, both versions write identical text (one to three levels of
`decompose` for `initialize`, one and two for the QFT block, checked outside the repository
as well). A raw two-qubit `unitary` gives different text at every level of `decompose()` (zero
to three), because each version synthesizes the matrix itself; decomposing does not help, and
the documented advice for it is to write its gates explicitly. A one-qubit `unitary` gave
identical text in this check; that is not claimed in general. `QFTGate` appended directly
exports with identical text.

**Multi-register reasons.** Two runs with several registers are `not_comparable` with the
register-limit reason. The gate's width check pools the key widths of all registers, so
registers of different sizes also add "bitstring widths differ ([2, 3])"; that is v3's
existing behavior and is kept, since same-provider output must stay byte-identical.

**Swapping baseline and candidate** gives the same status, TVD and Hellinger distance, the
opposite observable delta and the mirrored Newcombe interval. The sampling floor's Monte
Carlo values differ slightly, because the resampling seed is derived from `comparison_id`,
which depends on the order; this holds for same-provider pairs too.

## IQM-2 findings (2026-12-31)

Built on branch `feat/iqm-2-observations` from made-up data only
(`tests/fixtures/iqm_quality_metrics/`, from `scripts/generate_iqm_quality_metrics.py`); no
IQM service was called and no real IQM value, count, date or name list is recorded.

**Stored.** A quality-metric set, in the server's short form, iqm-client's converted form or
iqm-client's model (read through its JSON dump), becomes a snapshot of provider `qiskit_iqm`,
extraction method `qivot.iqm.observations` version 1, whose `provider_raw` holds three keys:
`quality_metric_set` (the set without `calibration_set` and without iqm-client's placeholders,
whose counts `snapshot show` gives), `calibration_set_id` and `component_names` (qubits and
computational resonators only). The deprecated `observation_ids` of iqm-client's model is
dropped when it equals the observations' own IDs. Both forms give the same document and content
hash (a test; in the IQM environment, iqm-client's own conversion gives it too). Measurement
rows carry `resource_kind` `qubit`, `computational_resonator` or `gate` and resources such as
`QB4` or `cz/QB4__QB5`; `measured_at` is null in every row. Token-like keys and values are
redacted before storing, with the IBM rules plus `tokens_file` and `server_url`.

**Item 8, `check`'s snapshot.** `check` chooses the newest live capture at or before as-of by
Qivot's own `captured_at`, never by `calibrated_at`, so it selects IQM snapshots unchanged (a
test). `BACKEND:latest` still needs `calibrated_at`, so IQM snapshots are selected by ID or
prefix, as section e says.

**Item 9, a fake's footprint against a device's snapshot.** A run on an IQM fake selects
components of a device's snapshot only when all of these hold: (1) the user gives
`--allow-footprint-backend-mismatch`, as for any footprint from another backend; (2) the fake
is paired with that device in an explicit list
(`qivot.adapters.qiskit_iqm.quality_metrics.FAKE_DEVICES`: `iqm_fake_garnet` to `garnet`
only); (3) every component of the footprint, by the name the run's own map gives, is in the
snapshot's stored component names with the same kind. Otherwise the calibration section is
`not_comparable`, naming the rule that is not met. The output says that the fake is a simulator
whose architecture and error profile are not a copy of the device, that only its component
names are matched, and that the footprint was chosen when compiling for the fake. The fake's
model inputs are never compared with the device's metrics: `snapshot compare-run` has no
IQM support, so a run's fake profile and a snapshot are never compared.

**Item 10, policy version.** No new `ComparisonPolicy.version` and no new snapshot-comparison
`method_version` (`qci.compare.snapshot.1`). An IQM snapshot comparison's identifier and JSON
add two keys, set only for IQM: `resource_naming` (`qiskit_iqm.component_names.v1`) and
`value_rules` (`qivot.iqm.metric_names.1`, the closed list). Changing the list bumps
`value_rules`, which changes the identifier. IBM identifiers, text, JSON and golden files are
byte-identical (every existing IBM test and golden file is unchanged and succeeds).

**Minimum ages.** Built as section e, "Minimum ages", says. Reports with a minimum age read no
stored intervals: no value has a date of its own.

**Deviations.** The unknown names go through the reader's exclusions rather than
`NonMeasurementIndex` (section e). iqm-client's placeholders are counted in `snapshot show`,
not listed path by path. IQM has no "error-type parameter equal to 1" listing: IQM's errors
and fidelities are separate parameters and none is derived.

**Release 0.3.0 on a store with IQM snapshots** (run from the `v0.3.0` tag's source against a
scratch store filled by `scripts/store_made_up_iqm_sets.py`): `snapshots`, `snapshot show`
(text and JSON), `runs` and `where` read them; `snapshot compare` is `not_comparable` without
the flag and `unavailable` ("no snapshot comparison support for provider 'qiskit_iqm'") with
it; `snapshot compare-run` and `snapshot ages` are `unavailable` with the same kind of reason;
`check` reports both a value check and an age check as "could not be evaluated" (exit 4),
never met or not met; `doctor` reports both stores healthy. The store's bytes are unchanged.

**Open for IQM-3.** A value IQM sends as a non-finite float is read through iqm-client's JSON
dump, which writes it as null; either way it is unavailable with the same reason, but the raw
document then keeps null, not the original value. Section i, question 12. (Corrected in
IQM-3: iqm-client's models keep the non-finite float, and the raw document keeps it as
`{"$float": "nan"}`. "IQM-3 findings".)

## IQM-3 findings (2026-12-31)

Built on branch `feat/iqm-3-live-capture` and tested offline only: with a fake client, and
with iqm-client's own client whose HTTP requests the tests answer from the made-up sets. No
agent called an IQM service, opened a live IQM store or handled a token. No real IQM value,
count, date or name is recorded here.

**The command** (the user's decisions 1 to 3 of 2026-12-31). `qivot snapshot capture
--provider iqm --backend garnet`. The flag is required; a device name never selects IQM, and
without the flag `snapshot capture` is IBM's, unchanged. The server is fixed to
`https://resonance.iqm.tech`; a capture stops before connecting when `IQM_SERVER_URL` names
another server, and prints the server and device before the first request. A set that is not
finalized is refused and nothing is stored ("try again later"); an invalid set is stored and
marked invalid.

**Requests.** [pkg] Building an iqm-client `IQMServerClient` sends `GET quantum-computers` to
resolve the device (`IQMServerClient.__init__` → `_resolve_quantum_computer`), and
`IQMClient.from_url` builds two such clients. Qivot builds one, with no authentication
argument, and shares it between the executor and the storage, so a capture sends four GET
requests: that device list (allowed by the user's decision of 2026-12-31; its reply, which
lists the account's devices, is never stored or printed), the static architecture, the
dynamic architecture of the default calibration set and the quality-metric set of the default
calibration set. It never submits a job or reads the calibration set, and never retries or
polls; iqm-client 37.1.1's `requests.Session` mounts no retry adapter. A test counts the
requests through iqm-client's real client.

**Consistency.** Both later reads ask for `default`. When the set's calibration set is not the
dynamic architecture's, the default changed between the reads (or the responses disagree):
nothing is stored and Qivot does not read again. The dynamic architecture may list fewer
components than the static one, but never one the static one lacks. Component names come from
the static architecture.

**Token and store.** Only iqm-client reads `IQM_TOKEN` or `IQM_TOKENS_FILE`; Qivot checks only
that exactly one of the names is set. An error is printed as Qivot's message and the error's
type, never its text, which can quote a response body, a tokens-file path or the account's
device list; the raised error is not chained to the original. Live data goes only into a store
named by `QIVOT_HOME` that is not the per-user default (or R1b's), is not inside a git
repository, is private (a new folder is created 0o700; an existing folder others can read is
refused) and holds no other provider's snapshots. The stored environment is the versions of
Qivot and iqm-client. The check reads the store's directory as every command opens it
(`store_location`, with no "~" expansion), and the write refuses if the two differ (found by a
security review of the branch). `qivot snapshot export` exports only the providers its caller
names, IBM from the CLI, so a live IQM snapshot is never written as a fixture.

**Non-finite values** (rule 13). [pkg] iqm-client parses the response with Python's `json`,
which accepts `NaN` and `Infinity`, and its models keep the float: `PydanticBase` sets
`ser_json_inf_nan="constants"`, so `model_dump(mode="json")` returns it unchanged. The IQM-2
finding that the dump writes null was wrong for iqm-client's models. Qivot stores such a value
losslessly as `{"$float": "nan"}` (or `inf`, `-inf`), and it stays unavailable with the reason
"IQM gave a value that is not a finite real number" (a test, through iqm-client's parser).

**Wording** (rules 11 and 12, IQM output only). An IQM age condition reads "more than 24 h
old, by the set's finalized time" (user decision of 2026-12-31: "more than", matching the
strict rule, rather than "at least"); summaries of IQM comparisons count unavailable
parameters apart from compared ones. IBM output is unchanged.

**Open, for the user's live capture.** What a real response contains; whether the static
architecture's component names cover every name in a real set; whether IQM limits the rate
of reads; section i, questions 6, 10 and 12.

## IQM-3 live capture and follow-up (2027-01-01)

**The user's live capture.** Run by the user on their own account on 2027-01-01, into a
separate live store that no agent opened; it succeeded on the first try. Recorded as yes or no
only, with no values, counts, set times or names:

- The device list and the three reads worked with the user's account: yes.
- The set's calibration set ID was present and matched the dynamic architecture's: yes.
- The static and dynamic architectures agreed: yes.
- The set was finalized: yes.
- The components with values can differ between sets: yes.
- The medians of T1, T2 (Ramsey) and T2 (echo) from the stored set equal the ones IQM's
  website shows: yes.
- Compared with IQM's own summary for the device, every metric the user compared agreed
  (coherence times, gate errors and both assignment errors): yes.
- The website's "Measured" time equals the set's created and finalized times, to the minute:
  yes. iqm-client does not call either a measurement time, so the minimum-age wording stays,
  and section i, question 12, stays open for IQM.

**An outside check over HTTP** against a local stand-in server with a planted token found that
the token never reached the output, the store or another host, and three things to fix, now
fixed:

1. *Redirects.* A redirect to another host was followed; the token was not sent there, but that
   host's reply was stored as IQM's data. Now every redirect is refused and nothing is stored.
   Through iqm-client's public interface only: a subclass of `IQMServerClient` overrides its
   public `prepare_request_kwargs`, whose result `send_request` passes to requests, to set
   `allow_redirects=False` and add a requests response hook that raises on any 3xx. It applies
   from the first request (the device list, sent while the client is built). No private
   attribute is used. A test fails if iqm-client stops sending these keyword arguments, and
   tests over real HTTP on 127.0.0.1 refuse redirects to another host, to the same host and to
   plain http, on each of the four requests.
2. *Blank token variables.* An empty or whitespace-only `IQM_TOKEN` or `IQM_TOKENS_FILE` counts
   as not set, and the command stops before connecting; only whether the value is blank is
   checked. A blank variable beside a set one is refused too, since iqm-client would see both.
3. *Error statuses.* [pkg] iqm-client parses an error reply's body with `IQMServerError` and
   catches only its own `ValidationError` and `JSONDecodeError`, so a 4xx body that is JSON of
   another shape raised pydantic's `ValidationError` and lost the status: a 429 read as "a
   response Qivot cannot read", and so did 401 and 403. The same hook now turns any 4xx or 5xx
   reply into an error that keeps only the status code, before iqm-client reads the body:
   401 and 403 are a rejected token, 404 not found, 429 a rate limit, others a server error.

The user's answer to IQM-3 open question 4: an existing store folder that others can read is
refused, and its permissions are not changed.

**Plain and heralded metrics.** IQM gives some metrics in two versions, plain and with a
`:herald=…` suffix (for example `ssro.constant.assignment_error` and
`ssro.constant.assignment_error:herald=measure_fidelity.constant`), and they can differ
noticeably. They stay separate parameters (section e). A calibration check that names one
version notes the other when the snapshot reports it for the footprint; Qivot never combines
them or chooses one. What heralding means for these metrics is not explained here: IQM's
public documentation (docs.iqm.tech, read 2027-01-01: the Qiskit user guide, the API
reference for `CircuitCompilationOptions` and the integration guide) mentions heralding only as
the compile option `heralding_mode`, without defining it or the `:herald=` suffix on metrics.

**QNDness.** `qndness.repeatability` stays on the list, unchanged (`qivot.iqm.metric_names.1`).
Other QNDness quantities, reported under other methods (for example `msmt_qndness`), stay
excluded until IQM publicly documents how they are defined (backlog).

## Decision of 2027-01-01: release 0.4.0 with live IQM capture

Recorded from the user's release 0.4.0 part 2 prompt (2027-01-01).

- **0.4.0 ships with live IQM capture** (`qivot snapshot capture --provider iqm`, IQM-3),
  although IQM has not answered the user's question about its terms.
- **The question stays open.** Section i, and its questions, stay open until IQM answers.
- **The rule on live IQM data is unchanged** ("Decision of 2026-12-30"): none of it, and no
  statistic derived from it, is committed, published, shown, used commercially or exposed to
  an AI agent until IQM agrees in writing. The README tells users that their IQM data is
  covered by the terms of their own IQM account, links those terms, and says that Qivot gives
  no permission (release 0.4.0 part 1).
- **The release build** is recorded in ADR 0009, "Release 0.4.0 part 2: release build".
