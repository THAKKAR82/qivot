# Qivot

Qivot records exactly what happened when a quantum workload ran, and reports precisely what
differs between two runs.

Quantum results move for many reasons at once: sampling noise, a different transpiler seed, a
different qubit mapping, a new calibration of the device, a new package version. Without a
record, two runs that disagree leave you guessing which of these changed. Qivot keeps an
immutable, inspectable record of each run (source, environment, circuits, compilation,
backend calibration and counts) and compares two records section by section, so you can see
what changed, and by how much, before you decide what it means.

Qivot is at version 0.4.0 and runs on Python 3.12 and 3.13. Its core is provider-neutral, and
it supports two providers through Qiskit:

- **IBM Quantum:** workloads run on local simulators of IBM devices, and calibration is read
  from the devices themselves.
- **IQM:** workloads run on the fake IQM devices that ship with IQM's `iqm-client` package, on
  your machine. With your own IQM account, Qivot can also read a device's current quality
  metrics once, read-only, into a separate private store (see "Live IQM quality metrics"
  below). Qivot runs nothing on IQM hardware.

An IBM run and an IQM run of the same circuit can be compared: their results are, their
hardware is not (see "Comparing an IBM run with an IQM run" below).

## Install

Qivot needs Python 3.12 or 3.13; the quickstart below shows how to check which version you
have. Install into a virtual environment. With the `ibm` extra, Qivot can run workloads on local IBM
simulators and read IBM calibration data:

```bash
python -m pip install 'qivot[ibm]'
```

With the `iqm` extra, Qivot can run workloads on IQM's simulated devices (`iqm_fake_adonis`,
`iqm_fake_apollo`, `iqm_fake_aphrodite`, `iqm_fake_deneb` and `iqm_fake_garnet`), and read an
IQM device's quality metrics with your own IQM account. It runs nothing on IQM hardware:

```bash
python -m pip install 'qivot[iqm]'
```

**The two extras cannot be installed together.** The `iqm` extra needs `iqm-client` 37, which
needs older versions of Qiskit and pydantic than the `ibm` extra allows. To use both providers,
make two virtual environments, one per extra. Both use the same store, so a run recorded in
one environment is listed, shown and compared in the other (the IQM quickstart below shows
it).

The core install has no provider SDK. It lists, shows and compares runs and snapshots that are
already in your store, and runs `qivot check`, `qivot where` and `qivot doctor`:

```bash
python -m pip install qivot
```

`qivot run` needs the extra of the backend's provider. `qivot snapshot capture --provider
iqm` needs the `iqm` extra. `qivot snapshot capture` for IBM, `qivot snapshot backfill`, `qivot
snapshot export` and `qivot snapshot ages --workload` need the `ibm` extra. Without the extra they need, they exit with code 2 and print the install command. The
`ibm` extra installs `qiskit`, `qiskit-ibm-runtime` (below 0.51, the version whose behavior
Qivot verifies) and `qiskit-aer`. The `iqm` extra installs `iqm-client[qiskit]` (37.1.1 or a
later 37 release; Qivot was checked with 37.1.1). The distribution, the command and the Python
package are all named `qivot`. Qivot was called QCI before version 0.1.0 was released.

## Quickstart (about five minutes)

Qivot needs Python 3.12 or 3.13. Check which version `python3` is:

```bash
python3 --version
```

If it is older than 3.12, use `python3.12` or `python3.13` by name in place of `python3` in the
next block, for example `python3.13 -m venv qivot-env`. The `python3` that comes with macOS is
too old. Install into a fresh virtual environment:

```bash
python3 -m venv qivot-env
source qivot-env/bin/activate
python -m pip install 'qivot[ibm]'
qivot doctor
qivot where
```

Write a two-qubit workload:

```bash
cat > bell.py <<'EOF'
from qiskit import QuantumCircuit


def build() -> QuantumCircuit:
    qc = QuantumCircuit(2, 2, name="bell")
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    return qc
EOF
```

Run it twice on a local simulator of the `ibm_fez` device, with different sampling seeds,
then compare the two runs (baseline first):

```bash
qivot run bell.py --backend fake_fez --seed 7
qivot run bell.py --backend fake_fez --seed 7 --seed-simulator 8
qivot runs
qivot compare 'latest~1' latest
qivot compare 'latest~1' latest --observable bell=00,11
qivot compare 'latest~1' latest --verbose
```

`fake_fez` runs on your machine with a frozen copy of IBM's calibration as its noise model.

### Optional: compare with live calibration (needs an IBM Quantum account)

Save your account once, in an interactive Python session so the token stays out of your
shell history:

```python
from qiskit_ibm_runtime import QiskitRuntimeService

QiskitRuntimeService.save_account(token="...", instance="...", name="default-ibm-quantum-platform")
```

Then read the calibration `ibm_fez` publishes now (read-only: nothing runs on the device)
and compare it with the calibration frozen into `fake_fez`, for the qubits your run used:

```bash
qivot doctor
qivot snapshot capture --backend ibm_fez
qivot snapshot compare-run latest ibm_fez:latest
```

### IQM quickstart (simulated devices)

This part runs on IQM's fake Garnet device, a simulator on your machine; nothing is sent to
IQM. It needs a second virtual environment: the `iqm` extra cannot share one with the `ibm`
extra. In the directory that holds `bell.py`, open a new terminal (or run `deactivate` first),
then:

```bash
python3 -m venv qivot-iqm-env
source qivot-iqm-env/bin/activate
python -m pip install 'qivot[iqm]'
qivot doctor
qivot run bell.py --backend iqm_fake_garnet --seed 7
qivot run bell.py --backend iqm_fake_garnet --seed 7
qivot runs
qivot compare 'iqm_fake_garnet:latest~1' iqm_fake_garnet:latest
```

The IQM fakes ignore a simulator seed, so `--seed` sets only the transpiler seed, and the two
runs sample independently; `qivot run` prints a note that says so. `qivot runs` also lists the
IBM runs from the quickstart above: both environments use the same store. `qivot compare`
compares IQM qubits by name (`QB4`), with the Qiskit index beside it, and labels the
hardware values as the fake's simulator model inputs, not device measurements.

### Comparing an IBM run with an IQM run

Still in the IQM environment, compare the IBM run from the first quickstart with the IQM run
(baseline first):

```bash
qivot compare fake_fez:latest iqm_fake_garnet:latest
```

Qivot compares the result distributions and observables of an IBM run and an IQM run (under
the comparison policy `qci.compare.v4`) only when both of these hold:

- both providers declare how they write counts, and the declarations are equal. IBM's and
  IQM's are: for both, classical bit 0 is the rightmost character of an outcome, with one set
  of counts per register. Qivot's tests check each declaration on the provider's fakes.
- the two logical circuits have the same OpenQASM 3 text, character for character. The two
  extras install different Qiskit versions, which can write one circuit differently (a raw
  `unitary` matrix, for example); such a pair is reported as not comparable, with the reason.

The physical footprint and the hardware calibration are always `not_comparable` across
providers. The two runs used different devices, so no qubit or gate of one is a qubit or gate
of the other, even when their names or numbers match, and Qivot never compares the calibration
of two different physical resources as if it were one. The two providers also report their
values under different names and definitions. The other sections (environment, compilation,
backend) report what differs, as for any pair.

A difference in the result distribution is reported as a fact about the two samples; the
output names both providers and devices and attributes the difference to neither. The sampling
floor and the intervals assume independent shots from a stable device, which holds for
simulators; on real hardware it may not.

## Core ideas

### Runs

A run is one execution of a workload: a Python file with a `build()` function that returns a
Qiskit `QuantumCircuit` (`--entrypoint NAME` calls another function). `qivot run` records:

- the workload's source hash, and the git commit, branch and dirty state of its directory;
- the Python version, the platform and the versions of Qivot and the provider packages;
- the logical and transpiled circuits, including their OpenQASM 3 text;
- the transpiler settings, seed and qubit layout;
- the backend's identity and calibration, with the provider's raw payload kept verbatim;
- the execution settings, timing and measured counts;
- labeled metrics: each value says whether it was measured or calculated, and how.

Runs are immutable: Qivot writes each record once and never edits or deletes it. A run that
stops with an error after its workload loaded is still recorded, with the stage where it
stopped and the error. `--seed N` seeds both the transpiler and the simulator;
`--seed-transpiler` and `--seed-simulator` set one stage each and take precedence for it, so
you can vary one source of randomness while holding the other fixed. The IQM fakes ignore a
simulator seed, so there `--seed` sets only the transpiler seed, no simulator seed is
recorded, and `--seed-simulator` is refused.

### Comparisons

`qivot compare BASELINE CANDIDATE` reports what differs from the baseline run to the candidate
run, section by section: source, environment, logical circuit, compilation, execution,
backend, physical footprint, calibration of that footprint, and result distribution. Every
delta is candidate minus baseline. The default output is a short summary: each section's
status, the names of the fields that differ, the key statistics and the calibration
magnitudes. `--verbose` adds the full detail, and `--json` prints the complete comparison as
JSON. Comparisons are computed when you ask for them and are never stored.

Two terms need care:

- **A changed result distribution** means the observed, sampled distributions differ. It does
  not mean the underlying probability distribution changed.
- **Relevant hardware** means the calibration of the physical resources the workload used. It
  does not mean those parameters are known to affect the result.

### The sampling floor

Two samples from one distribution almost never give identical counts, so their total
variation distance (TVD) is rarely 0. The sampling floor estimates how large TVD would be from
sampling alone: Qivot pools both runs' counts as one shared distribution, draws 2000 pairs of
samples of the observed sizes from it, and reports the 50th, 95th and 99th percentiles of
their TVD, plus a Monte Carlo p-value: (1 + the number of resampled TVDs at least as large
as the observed one) / 2001. The resampling is seeded from the comparison, so the numbers
are reproducible. Adding `--observable` makes a different comparison with a different seed,
so for the same two runs the floor percentiles and the Monte Carlo p-value can shift slightly.
When both runs were simulated with the same simulator seed, their samples
are not independent, and Qivot does not compute the floor; the output says why. The
Hellinger distance is reported without a floor.

When the result distribution is `changed`, the summary says where its TVD lies relative to
the floor's 95th percentile (p95), with one sentence below it that gives the Monte Carlo
p-value as a percentage:

```text
  result distribution: changed, within the sampling floor (tvd 0.021, p95 0.037)
    note: sampling alone gives a difference at least this large about 28% of the time; this does not show the runs are the same
```

```text
  result distribution: changed, above the sampling floor (tvd 0.044, p95 0.037)
    note: sampling alone gives a difference at least this large about 1.2% of the time; this does not say why the results differ
```

The percentage assumes that both runs sampled one shared underlying distribution; it is not
the probability that the runs are the same. It is given in whole percents from 10%, with one
decimal below that, and as "less than 0.1%" below 0.1%; near the cutoff, rounding never makes
a result within the floor and one above it show the same percentage. A TVD equal to p95 is
within the floor. When the floor is not computed, the line says `sampling floor not
computed`, and the sentence gives the reason and says that the output does not say how often
sampling alone gives a difference at least this large. Identical counts read `result
distribution: unchanged`, as before. The interactive hub shows the same words.

### Observables

`--observable NAME=BITS[,BITS...]` adds a workload-specific figure: the probability that a
shot's outcome is in the given set of bitstrings. It is repeatable. For each run Qivot reports
k of n shots with a Wilson 95% interval, and for the difference (candidate minus baseline) a
Newcombe 95% interval. The intervals describe sampling uncertainty at the observed shot
counts.

When an observable is `changed`, the summary says whether its 95% interval includes 0 (an
endpoint at exactly 0 counts as including it), with a sentence below it. An interval has no
p-value, so the sentence gives no percentage: "the 95% interval includes 0" is followed by
"sampling alone can give a difference this large; this does not show the two probabilities
are the same", and "the 95% interval excludes 0" by "sampling alone rarely gives a
difference this large; this does not say why the probabilities differ". The floor concerns the whole distribution and an interval one
probability, so the two can point different ways; the summary then shows both and does not
choose between them.

Bitstrings must match the provider's counts keys exactly. For Qiskit, classical bit 0 is the
**rightmost** character, so in a 3-bit register `001` means bit 0 is 1. A bitstring that was
never observed counts as 0, and bitstrings of the wrong width are rejected.

### Footprints

A run's physical footprint is the set of physical qubits and operations its transpiled
circuit used, read from the stored OpenQASM 3 text. Calibration is compared only for
resources that are in both runs' footprints, one resource with itself: Qivot never compares the
calibration of qubit 3 in one run with qubit 5 in another. When two runs used different
qubits, the comparison says so and compares only what they share. A missing calibration value
is reported as unavailable, never as 0.

IQM runs are compared by component name, translated with each run's own stored map from
Qiskit indexes to IQM names. The same qubit at another index is a renumbering, reported as a
note and not as a change; runs on different devices are not compared at all, even when both
have a qubit named `QB1`; and a computational resonator, such as Deneb's `CR1`, is never
called a qubit. The compilation section still compares the stored layouts by index.

A circuit with no measurements is recorded with no counts and a note that says so, on every
provider. Values a simulator returns for classical bits that no operation wrote are kept in
the record, but never as counts.

The summary gives, for each calibration parameter of the footprint (grouped by qubit or
operation, parameter name and unit), how many resources were compared and how many differ,
and the median and largest absolute and relative deltas, each largest one naming its
resource. A baseline of exactly 0 has no relative delta and is counted as "baseline 0".

### Snapshots

A calibration snapshot is the calibration document a device publishes, stored as an immutable
record in the same store as your runs. Snapshots are read-only: nothing runs on the device.

- `qivot snapshot capture --backend ibm_fez` reads the calibration the device publishes now,
  once. Capturing identical content again records one more capture of the same snapshot.
- `qivot snapshot backfill --backend ibm_fez --days N` looks up documents the device published
  in the past, one request per grid time (one UTC midnight per day by default), bounded per
  invocation and resumable. Backfilled history is documents by the provider's time stamp, not
  what a user would have seen at a given time.
- `qivot snapshot compare BASELINE CANDIDATE --footprint-run RUN` compares two snapshots for the
  footprint of one run. The run only selects which qubits and operations are read.
- `qivot snapshot compare-run RUN SNAPSHOT` compares the calibration frozen into a fake
  backend, as recorded in a run, with a live snapshot of the device the fake was built from
  (`fake_fez` with `ibm_fez`, `fake_kingston` with `ibm_kingston`, `fake_marrakesh` with
  `ibm_marrakesh`). Deltas are live minus fake. It compares calibration data, not the noise
  model a simulator builds from it.
- `qivot snapshot ages SNAPSHOT --footprint-run RUN` (since 0.2.0) needs a snapshot of the
  device in your store, and capturing one with `qivot snapshot capture` needs an IBM Quantum
  account, free or paid. It reports how old each calibration value of the run's footprint is in
  that snapshot: at the snapshot's first live capture, and as of a time you state with
  `--as-of` (default: now). It says when the provider dated each value, not whether that
  matters. Values that are not physical measurements (`rz`, `gate_length`, `readout_length`)
  are listed as excluded. A run on a fake is accepted only against the device the fake was
  built from. Beside the ages, it shows the intervals between distinct dates of each value seen
  in the snapshots of that device in your store, each labeled as an upper bound on the
  provider's interval (a re-measurement between two stored snapshots is not seen).
  `--history-days N` reads only snapshots calibrated in the N days before the as-of time; the
  window used is always shown. With `--workload PATH` instead of `--footprint-run` (pre-flight,
  needs the `ibm` extra), the footprint comes from compiling the workload once, offline,
  against a target built from the snapshot's own stored configuration and error rates; nothing
  is executed or stored. The report gives the qubits chosen, the transpiler seed (chosen and
  printed when you give none) and the optimization level. Another seed, a later calibration or
  the provider's own compilation can choose other qubits.

Fakes and simulators cannot be captured, a parameter whose unit differs between the two sides
is not compared, and units are never converted.

### Live IQM quality metrics

With your own IQM account, `qivot snapshot capture --provider iqm --backend garnet` reads the
quality-metric set of the device's current calibration once and stores it as a snapshot. It
runs nothing on the device.

- **A separate, private store.** Live IQM data goes only into a store of its own: set
  `QIVOT_HOME` to a folder that is not your default store and is not inside a git repository.
  Qivot creates a new folder readable only by you, refuses an existing folder that other users
  can read, and refuses a store that holds another provider's snapshots. Use the same
  `QIVOT_HOME` to read it back.
- **Your token stays with iqm-client.** Set `IQM_TOKEN` or `IQM_TOKENS_FILE` as IQM describes.
  `iqm-client` reads it; Qivot never reads, asks for, stores or prints the token, and checks
  only that exactly one of the two variables is set and not empty.
- **One read-only capture, no retries.** The server is fixed to `https://resonance.iqm.tech`.
  One capture sends four read requests (iqm-client's device list, the static and dynamic
  architectures, and the quality-metric set) and never retries or polls. A set IQM has not
  finalized is refused, and on any error or disagreement between the replies nothing is
  stored.
- **Only a minimum age.** IQM gives no measurement time for an individual value, only the
  times the set was created and finalized. Qivot therefore shows no age for a value, only a
  minimum: "at least X old (from the time IQM finalized the set)".

```bash
QIVOT_HOME="$HOME/qivot-iqm-live" qivot snapshot capture --provider iqm --backend garnet
QIVOT_HOME="$HOME/qivot-iqm-live" qivot snapshots --backend garnet
```

Setting `QIVOT_HOME` on each command, as here, keeps your other commands on your default store.

IQM snapshots are read by `snapshots`, `snapshot show`, `snapshot compare`, `snapshot ages`
and `check`, by component name (`QB4`, `cz/QB4__QB5`). Only metric names on Qivot's list
count; others are listed as excluded. A snapshot of an IQM device has no calibration date, so
`garnet:latest` selects nothing: select it by its ID, or an ID prefix of 8 or more characters,
as `qivot snapshots` lists them. A run on `iqm_fake_garnet` can select the components of a
`garnet` snapshot (in `snapshot compare` with `--allow-footprint-backend-mismatch`); the output
says that the fake is not a copy of the device. Pre-flight (`snapshot ages --workload`) is
not available for IQM snapshots.

**Your IQM data and IQM's terms.** The data you capture from your IQM account is covered by the
terms of that account. Read them before you share, publish or commercially use that data:
<https://resonance.iqm.tech/terms-of-use>. Qivot gives no permission to do any of these.

### Re-measured versus carried over

Each calibration value carries the date the provider measured it. When a value is the same in
both snapshots, Qivot says which of three cases it is:

- **re-measured, same value:** the measurement date changed, and the new measurement gave the
  same value;
- **not re-measured:** the date is the same, so it is one measurement carried over and
  reported twice. This is not evidence that the value held constant between the captures;
- **measurement date unavailable:** the provider gave no date.

## Command reference

| Command | What it does | Needs an extra |
|---|---|---|
| `qivot run WORKLOAD --backend NAME` | Run a workload on a local simulator and record it. Options: `--seed`, `--seed-transpiler`, `--seed-simulator` (not on IQM fakes), `--shots` (default 1000), `--optimization-level` (default 2), `--entrypoint`, `--tag KEY=VALUE`. | `ibm` or `iqm`, by backend |
| `qivot runs` | List recorded runs, newest first (`--limit`, default 20). | no |
| `qivot show RUN` | Show a run (`--json` for the full record). | no |
| `qivot compare BASELINE CANDIDATE` | Compare two runs (`--observable`, `--verbose`, `--json`). | no |
| `qivot snapshot capture --backend NAME` | Read an IBM device's current calibration once and store it. Uses the network. | `ibm` |
| `qivot snapshot capture --provider iqm --backend NAME` | Read an IQM device's current quality-metric set once into a separate live store (`QIVOT_HOME`). Uses the network. Since 0.4.0. | `iqm` |
| `qivot snapshot backfill --backend NAME --days N` | Look up past IBM calibration documents (`--step-hours`, `--max-requests`, `--pause`). Uses the network. | `ibm` |
| `qivot snapshots` | List stored snapshots (`--backend`, `--limit`). | no |
| `qivot snapshot show SNAPSHOT` | Show a snapshot (`--json`). | no |
| `qivot snapshot compare BASELINE CANDIDATE --footprint-run RUN` | Compare two snapshots for a run's footprint (`--allow-footprint-backend-mismatch`, `--verbose`, `--json`). | no |
| `qivot snapshot compare-run RUN SNAPSHOT` | Compare a fake-backend run's frozen calibration with a live snapshot (`--verbose`, `--json`). | no |
| `qivot snapshot ages SNAPSHOT --footprint-run RUN` | Report the calibration ages of a run's footprint in a snapshot, beside stored intervals (`--as-of TIME`, `--history-days N`, `--verbose`, `--json`). Needs a stored snapshot; capturing one needs an IBM Quantum or IQM account. Since 0.2.0. | no |
| `qivot snapshot ages SNAPSHOT --workload PATH` | Pre-flight: the same report for the qubits one offline compilation against the snapshot chooses, with nothing executed (`--seed`, `--seed-transpiler`, `--optimization-level`, `--entrypoint`, and the options above). Since 0.2.0. | `ibm` |
| `qivot check FILE` | Evaluate the conditions written in a check file against stored records (`--as-of TIME`, `--verbose`, `--json`). Since 0.3.0. | no |
| `qivot snapshot export SNAPSHOT --fixture PATH` | Write a sanitized test fixture, for developers. | `ibm` |
| `qivot browse` (or `qivot` alone) | Open the interactive command hub in a terminal. Since 0.2.0. | no |
| `qivot where` | Print the path of the store file in use. | no |
| `qivot doctor` | Check the installation, both extras, the saved IBM account, whether an IQM token variable is set, and the store. | no |

`capture`, `backfill` and `export` take `--account NAME`, the name of a saved IBM account
(default `default-ibm-quantum-platform`); `capture --provider iqm` refuses it. Exit codes: 0 when the command did what was asked;
1 when something was not found, a selector is ambiguous, a run stopped with an error, a
capture or lookup request returned an error, the store is damaged, or a `qivot doctor` check
reports a problem; 2 for a usage error, a workload that cannot be loaded, a missing extra,
a backend name the environment does not list, or a backend that `capture` or `backfill` does
not accept (a fake, a simulator, or a lookup beyond the device's verified depth). `qivot
check` also uses 3 and 4 (below).

### Checks (since 0.3.0)

`qivot check FILE` reads conditions you write in a small TOML file, kept in version control,
and reports for each one "condition met", "condition not met" or "could not be evaluated".
It runs only when you run it, and it sends no notification. This version checks the IBM
calibration or the IQM quality metrics of the qubits and gates a stored run used: a reported value beyond a limit
(`calibration_value`), or a value dated more than a number of hours before the check
(`calibration_age`). Every number is yours; Qivot suggests none, and the limit below is made
up. In the IBM environment of the quickstart, in the directory that holds `bell.py`:

```bash
RUN=$(qivot run bell.py --backend fake_fez --seed 7)
cat > checks.toml <<EOF
schema = "qivot.checks.1"

[[check]]
name = "cz-error"
kind = "calibration_value"
device = "ibm_fez"
footprint_run = "$RUN"
operation = "cz"
parameter = "gate_error"
unit = ""
when = "any_above"
limit = 0.005
snapshot_max_age_hours = 26
EOF
qivot check checks.toml
```

`footprint_run` is a full run ID (here the one `qivot run` printed). Leave `operation` out for
a qubit parameter such as T1; `unit` is as the provider reports it, and `""` is no unit;
`when` is `any_above` or `any_below`; `snapshot_max_age_hours` may be `"no_limit"`. Without a
stored snapshot of `ibm_fez`, as here, the check could not be evaluated: the report says "no
snapshot of ibm_fez is stored" and the command exits 4. With an IBM Quantum account, `qivot
snapshot capture --backend ibm_fez` stores one, and the same command then reports "condition
met" (exit 3) or "condition not met" (exit 0).

The check uses the device's snapshot with the newest live capture at or before the check
time, and is not evaluated when that capture is more than `snapshot_max_age_hours` old (a
capture exactly that old is used). "Above", "below" and "older than" are strict: a value
exactly at the limit does not meet the condition. Units are compared, never converted. The
footprint is fixed: the check watches the qubits and gates of the run you name.

Exit codes: 3 when at least one condition is met, 0 when every check was evaluated and none
is met, 4 when none is met and at least one could not be evaluated, 2 for an invalid file,
1 for a damaged store. The first three lines always give the count and names of each
outcome. Qivot sends no notification: your script, cron job or CI job acts on the exit code
or on the JSON (`--json`). Nothing is stored. See ADR 0013 in the repository.

### Interactive terminal

Run `qivot` without arguments or use `qivot browse` to open the command hub. Use the arrow
keys and Enter to run a workload, browse saved runs and snapshots, compare runs, or capture a
snapshot. Choose a saved record to view details, see its JSON, or open related actions. The hub
asks for confirmation before executing a workload, capturing calibration, or exporting a fixture.
Without the `ibm` extra, choosing an action that needs it shows the install command at once,
before any question. "Run workload" suggests `fake_fez` as the backend, or `iqm_fake_garnet`
in an environment with the `iqm` extra, where it asks only for a transpiler seed.

"Calibration ages", on the main menu and in the menu of a chosen snapshot, runs
`qivot snapshot ages` for a stored run or for a new circuit (a workload file, with an optional
transpiler seed, optimization level and entrypoint). The snapshot picker marks each snapshot
live or historical lookup, with its device and calibration date, newest first; for a new
circuit it lists only live snapshots, since historical lookups hold no configuration to build
a target from, and says how many it left out. The as-of time and the history days default as
the command does when you press Enter. Before a workload file is run, the hub says that it
runs that file's Python code on this computer and that nothing is sent to IBM; when Qivot
chooses the seed, the report shows it. Esc cancels at any prompt or picker.

In a terminal, `qivot compare` without arguments opens the run picker. The comparison shows
the baseline and candidate side by side and marks differing fields with `*`; changed text is
also shown in blue (baseline) and magenta (candidate). It lists every limitation of the
comparison and the evidence kind of every metric, and a set of more than 10 entries, such as
coupling edges, shows its count, or only its differences when it changed. Use Up/Down or
Page Up/Page Down to scroll, `f` to toggle full-screen view, and Backspace to return. Command
output that does not fit in the panel, such as a calibration ages report, can be expanded the
same way: `f` expands it and `f` shrinks it again, and Backspace returns from either view. Ctrl-C
leaves the hub with the terminal restored.

### Selecting runs and snapshots

Every argument that names a run or a snapshot accepts:

| Form | Selects |
|---|---|
| `01M5E0T0VJBDHTTA4YJW9NXVC5` | The run or snapshot with this ID. |
| `01M5E0T0` | The one ID that starts with this prefix of 8 to 25 characters. |
| `latest`, `'latest~1'`, `'latest~2'` | Runs: the newest, the one before, and so on, as `qivot runs` lists them. |
| `'fake_fez:latest~1'` | The same, among runs on one backend. |
| `ibm_fez:latest`, `'ibm_fez:latest~1'` | Snapshots: the newest calibration of one device, then the one before. The backend is required for snapshots. |

Quote a selector that contains `~`, as above: in zsh with the `EXTENDED_GLOB` option, an
unquoted `~` is a pattern operator. Snapshots are ordered by the provider's calibration date,
not by when you stored them. When
a selector is not the full ID, the command prints `role: selector -> ID` on stderr. A prefix
that matches more than one ID, or a `latest` position shared by two runs created in the same
millisecond (or two snapshots with the same calibration date), is reported with the
candidates, and nothing is selected.

## What Qivot deliberately does not do

- **It does not judge.** Qivot reports what differs and by how much. It never labels a run, a
  device or a change as good or bad, and it never reduces a comparison to a single grade.
- **It does not explain why.** A calibration difference next to a result difference is
  reported as two facts. Qivot makes no claim that one produced the other.
- **It does not run on quantum hardware.** `qivot run` executes only on local simulators,
  IBM's and the simulated devices of `iqm-client`. `capture` and `backfill` read published
  IBM calibration, and `capture --provider iqm` reads an IQM quality-metric set; none of them
  runs anything on a device.
- **It does not watch for you.** `qivot check` evaluates its conditions when you run it and
  sends no notification; a script, cron job or CI job of yours acts on its exit code.
- **It does not send your data anywhere.** There is no telemetry, no account system, no
  hosted service and no update check. `qivot snapshot capture` and `qivot snapshot backfill` are
  the only commands that use the network, and they only read: from IBM, or with `--provider
  iqm` from IQM.

## Data and privacy

- **Where your data lives.** Runs and snapshots are stored in one SQLite file, `qci.db`. By
  default it is per user: `~/Library/Application Support/qivot` on macOS,
  `%LOCALAPPDATA%\qivot` on Windows, and `$XDG_DATA_HOME/qivot` or `~/.local/share/qivot`
  elsewhere. Set `QIVOT_HOME` to a directory to use another store, and run `qivot where` to see
  the file in use. `QCI_HOME`, the variable's name before the rename, is still honored when
  `QIVOT_HOME` is unset; when both are set, `QIVOT_HOME` wins and `qivot where` says so. Qivot creates the
  directory on the first write, readable only by you on macOS and Linux. Commands that only
  read never create it.
- **Stores from earlier versions.** Versions before 0.1.0 kept the store in `./.qci` in the
  current directory, and development builds of 0.1.0 named the per-user directory `qci`
  instead of `qivot`. Qivot never moves or copies a store: when it finds `./.qci/qci.db` or
  the per-user `qci/qci.db`, and neither variable is set, it prints the
  `export QIVOT_HOME=...` line that keeps using it. Runs can be
  compared only within one store.
- **Credentials.** Qivot never asks for, stores, logs or prints a token. For IBM, it uses only
  accounts saved with `QiskitRuntimeService.save_account`, selected by name, and reads no
  credential from an environment variable. For IQM, `iqm-client` reads `IQM_TOKEN` or
  `IQM_TOKENS_FILE` itself, and only in `qivot snapshot capture --provider iqm`; Qivot checks
  only that exactly one of them is set and not empty. `qivot doctor` reports saved IBM accounts
  by name only and, where the `iqm` extra is installed, whether either IQM variable is set,
  without reading the value.
  Credential-like values in calibration payloads (tokens, instance CRNs, URLs, emails) are
  replaced with a `{"$redacted": ...}` marker before anything is stored.
- **IBM data stays local.** Calibration you capture or backfill is IBM's data, provided under
  IBM's terms. Qivot keeps it in your local store and never uploads it, and
  `qivot snapshot export` refuses backfilled data.
- **IQM data stays local.** A quality-metric set you capture is covered by the terms of your
  IQM account (<https://resonance.iqm.tech/terms-of-use>); Qivot gives no permission to share,
  publish or commercially use it. Qivot keeps it in the separate live store and never uploads
  it, and `qivot snapshot export` refuses every IQM snapshot. An IQM run records the error
  profile of the fake device it ran on, from the installed `iqm-client` package.
- **The packages hold no device data.** The Qivot packages contain no IBM or IQM calibration
  data.

## License and contributing

Qivot is licensed under the Apache License 2.0; see the `LICENSE` and `NOTICE` files in the
distribution. The copyright holder is "The Qivot Authors", the authors of the commits in the
project's git history (`AUTHORS`).

Contributions are accepted under the Developer Certificate of Origin 1.1: every commit
carries a `Signed-off-by:` line (`git commit -s`). `CONTRIBUTING.md` in the source repository
has the certificate, the developer install and the project's workflow. The design is
documented in the source repository: `PLAN.md` (milestones), `docs/architecture.md`,
`docs/data-model.md` and the decision records in `docs/adr/`.

The source repository is <https://github.com/THAKKAR82/qivot>. Report problems in its issues,
and security problems privately as `SECURITY.md` there describes; never post a token.
