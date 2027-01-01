# ADR 0009: Packaging and first-run usability

> Formerly QCI: written when Qivot was called QCI, so the distribution, commands, module paths and `QCI_HOME` named here use the former names (ADR 0010).

- **Status:** Accepted (2026-10-20), with the user's answers to six review questions: the
  copyright holder is "The QCI Authors" (section 1); license agreements are recorded as pull
  request comments and future contributions use the Developer Certificate of Origin
  (section 1); the repository is private until D29 is resolved (sections 8 and 9); the README
  is self-contained for PyPI (section 7); the `qiskit-ibm-runtime` cap stands for 0.1.0
  (section 2); and stale docs are updated in R1b. Acceptance criteria are in section 10.
- **Date:** 2026-10-20 (proposed), 2026-10-20 (accepted), 2026-10-20 (`LICENSE` and `NOTICE`
  merged in PR #5 with both license agreements, recorded in Findings; R1c split into a local
  test and the TestPyPI upload, section 8), 2026-10-20 (R1b: the IBM-data statement moved out
  of the README and the README written for users, by user decision, sections 1, 7 and 10;
  clarifications from implementation in sections 1, 4, 5 and 10, recorded in Findings),
  2026-12-24 (R1c part 1 run as a rehearsal on a branch build, with the release files rebuilt
  from `main` after the merge, by user decision; sections 8 and 10, recorded in Findings),
  2026-12-26 (the first PyPI release will be 0.2.0 or later, not the frozen 0.1.0; release
  0.2.0 to TestPyPI with an extended clean-machine test, by user decision; sections 8 and 10,
  recorded in Findings), 2026-12-28 (D29(a) no longer gates the PyPI release, and the IBM
  fixture is replaced by a synthetic one so the repository may be public, D29(c), by user
  decision; release 0.2.0 uploaded to PyPI by the user; sections 1, 8, 9 and 10, recorded in
  Findings), 2026-12-28 (R1d: the tag `v0.2.0` and PyPI's hashes recorded; the full name
  check and the quickstart from PyPI stay open; section 10 and Findings)
- **Milestone:** R1, release 1 (`PLAN.md`). This ADR is R1a. R1b implements it, R1c is the
  clean-machine install test and the TestPyPI release, and R1d is the PyPI release.
- **Resolves:** D5 in `PLAN.md` (project-local or user-global store), once R1b ships it.

## Context

QCI is installable today only from a checkout, with `pip install -e '.[dev]'`. Four things
stand between that and a first release that a new user can install and use in a few minutes:

- **Distribution.** The distribution is named `qci`, at version `0.0.1`, with no license, and
  the source distribution (sdist) would be built with hatchling's defaults, which include every
  file git does not ignore. That would ship `tests/fixtures/snapshots/ibm_fez.json`, a real
  IBM calibration document, plus `experiments/`, `docs/` and `site/`. D29 keeps IBM data out of
  anything QCI redistributes.
- **Install weight.** Every install pulls Qiskit, `qiskit-ibm-runtime` and `qiskit-aer`, even
  for a user who only reads and compares stored records.
- **Store location.** The default store is `./.qci/qci.db` in the current directory, so the
  same user sees different histories from different directories (D5).
- **First-run friction.** Every command that reads a record needs a 26-character ID pasted
  from an earlier command, and the comparison text is long, with counts first and magnitudes
  absent (backlog item "summarize footprint differences by magnitude", from M1.4c).

There is also a local problem: on this macOS setup, something sets the `hidden` file flag on
files inside `.venv`, and Python 3.13 skips hidden `.pth` files, so the editable install
disappears (`CLAUDE.md`, Troubleshooting). A non-editable install has no `.pth` file for
QCI.

R1 changes packaging, store location and presentation only. Comparison rules, record schemas
and JSON output stay as they are.

## Findings from the code

Checked on 2026-10-20 against `main` at `842bc4f`, with the installed Python 3.13.9,
`qiskit` 2.5.2, `qiskit-ibm-runtime` 0.50.0 and `qiskit-aer` 0.17.2. No network call was
made, and no package was built (`hatchling` and `build` are not installed in `.venv`).

- **Provider SDK imports.** Only `adapters/qiskit_ibm/adapter.py` and `summarize.py` import
  Qiskit at module level. `adapters/qiskit_ibm/live.py` imports `qiskit_ibm_runtime` inside
  functions. With an import hook that raises `ImportError` for `qiskit`, `qiskit_ibm_runtime`
  and `qiskit_aer`, these all import, and both support constructors run:
  `qci.cli.app`, `qci.adapters.qiskit_ibm.calibration` (`snapshot_comparison_support()` and
  `run_snapshot_comparison_support()`), `qci.adapters.qiskit_ibm.historical`,
  `qci.adapters.qiskit_ibm.redact`, and the compare, snapshot-compare and run-snapshot-compare
  services. The architecture therefore allows a core install without the provider SDKs.
- **Version lookup.** `provenance/environment.py` records `metadata.version("qci")` under the
  package key `qci`. Renaming the distribution makes that lookup return `None`. Run records
  also store `qci.__version__` (`run_service.py`), which is a second, hand-kept copy of the
  version in `pyproject.toml`.
- **Store path.** `cli/app.py:store_dir()` returns `$QCI_HOME` if set and non-empty, else
  `Path.cwd() / ".qci"`. Every CLI test sets `QCI_HOME`.
- **Listing order.** `qci runs` orders by `run_id` descending. Run IDs are ULIDs: 48 bits of
  millisecond time, then 80 random bits, strictly increasing within one process. Two
  processes can create runs in the same millisecond, and their relative order is then random.
  `qci snapshots` orders by `first_captured_at` descending, then `snapshot_id`; a backfill
  stores its oldest grid time last, so the first listed snapshot can be the oldest document.
- **Saved accounts.** In `qiskit-ibm-runtime` 0.50.0, `AccountManager.list(name=...)`
  (`accounts/management.py:94`) reads only the account file, filters out legacy `ibm_quantum`
  accounts, and reads no environment variable. `QiskitRuntimeService.saved_accounts()` returns
  the saved format, which includes the token, so QCI must not use it. `AccountManager.get`
  falls back to environment variables (line 164), so it is unsuitable for a presence check.
- **Payload markers.** `src/` and `README.md` contain no `"last_update_date": "<date>"` text,
  no `{"$datetime": "<date>"}` tag with a date, and no `SQLite format 3` header.
- **Contributors.** Git history has three authors. `site/` has commits by Mit Thakkar and
  `toorha`. `dhruvhptl` authored one commit (`cdf8f90`) touching `site/` files, `README.md`,
  `AGENTS.md` and `tests/test_architecture.py`.

## Decision

### 1. Distribution, license and build contents

**Names.** The PyPI distribution is `bloq-qci`. The import package stays `qci`, and the
console command stays `qci`. Nothing under `src/qci/` is renamed.

**Version.** `0.1.0`, single-sourced: `src/qci/__init__.py` keeps `__version__`, and
`pyproject.toml` declares `dynamic = ["version"]` with
`[tool.hatch.version] path = "src/qci/__init__.py"`. `provenance/environment.py` looks up the
distribution `bloq-qci` and still records it under the package key `qci`, so the record shape
is unchanged. Older runs record `0.0.1` under the same key, and `qci compare` reports the
version difference as an environment change, as for any version change.

**License.** Apache-2.0, declared with PEP 639 metadata: `license = "Apache-2.0"` and
`license-files = ["LICENSE", "NOTICE"]`, which needs `hatchling>=1.27`. `LICENSE` and
`NOTICE` are on `main` since PR #5 (2026-10-20). `LICENSE` is the unmodified Apache License
2.0 text, and `NOTICE` is exactly:

```
QCI
Copyright 2026 The QCI Authors
```

The NOTICE needs no `site/` exclusion: both agreements are recorded (below). The statement
that the IBM data under `tests/fixtures/` is not licensed by this project, and is provided by
IBM under IBM's own terms, is not in the NOTICE. R1b puts it next to the data, in
`tests/fixtures/snapshots/README.md`, and in `CONTRIBUTING.md`, not in the user-facing
`README.md` (user decision, 2026-10-20). (2026-12-28: the committed fixture is now synthetic
and holds no IBM data; both files keep the statement for the IBM capture in older commits;
Findings.)

`AUTHORS` (R1b) is a short file saying that the QCI Authors are the commit authors in the
git history, which `git shortlog -sne` lists. It names no one itself, so it never goes out of
date.

Licensing needs the agreement of every contributor whose work the license covers: the
`site/` authors (Mit Thakkar and `toorha`) for `site/`, and `dhruvhptl` for the parts of
`README.md`, `AGENTS.md` and `tests/test_architecture.py` they wrote. **Recorded
2026-10-20:** `toorha` and `dhruvhptl` each commented on PR #5, which adds `LICENSE`, with
the sentence "I agree to license my contributions to this repository under the Apache
License 2.0." (Findings). The licensing gate on the TestPyPI upload and on R1d is met.
`site/` is outside every built package regardless.

**Future contributions** use the Developer Certificate of Origin 1.1: every commit carries a
`Signed-off-by: Name <email>` line (`git commit -s`). `CONTRIBUTING.md` states this, with the
DCO text, and `CLAUDE.md`'s step workflow requires it, including for commits made through
Claude Code. Both land in R1b, and R1b's own commits carry the line from its first commit
on. (PR #5's commit already carries one.)

**Python versions.** `requires-python = ">=3.12"`, unchanged, with no upper bound. The tested
versions are 3.12 and 3.13: classifiers name exactly these, R1c installs on both, and
`qci doctor` reports any other version as untested, not as unsupported.

**Wheel contents.** Exactly:

- `qci/**/*.py` and `qci/py.typed` (new, empty, PEP 561: the package is typed);
- `bloq_qci-0.1.0.dist-info/` with `METADATA`, `WHEEL`, `RECORD`, `entry_points.txt`,
  `licenses/LICENSE` and `licenses/NOTICE`.

**Project URLs.** None in 0.1.0: the repository is private until D29 is resolved, so the
metadata has no `[project.urls]` until its visibility is settled. (2026-12-28: the repository
may be public by user decision, D29(c); the released 0.2.0 metadata has no URLs, and adding
them waits for the next version bump.)

**sdist contents.** Exactly `pyproject.toml`, `README.md`, `CHANGELOG.md`, `LICENSE`,
`NOTICE`, `AUTHORS`, `PKG-INFO`, `src/qci/**/*.py` and `src/qci/py.typed`, set with hatchling's
`[tool.hatch.build.targets.sdist] only-include`, plus `.gitignore` (clarified 2026-10-20 in
R1b: hatchling always adds the VCS ignore file to an sdist, whatever `only-include` says, and
it holds no data; Findings). An allow-list, not an exclude list: a new top-level file or
directory stays out unless it is added on purpose.

**Excluded from both:** `tests/` (including `tests/fixtures/snapshots/ibm_fez.json`, since
2026-12-28 `synthetic_ibm_fez.json`, and `tests/golden/`), `experiments/`, `docs/` (including the M1.5d manifest), `site/`,
`examples/`, `scripts/`, `PLAN.md`, `CLAUDE.md`, `AGENTS.md`, and any store or backup
(`*.db`, `.qci*/`). The sdist cannot run the test suite; the repository is where tests run.

**Archive test.** R1b adds `tests/test_distribution_contents.py`. It builds both archives
offline into a temporary directory with `python -m build --no-isolation` (the sdist, then
the wheel built from that sdist, as a user installing from source would get it), with
`build` and `hatchling` added to the `dev` extra. It reports a finding, and the test exits
with an assertion error, when any of these holds for either archive:

1. a member path, after the sdist's `bloq_qci-0.1.0/` prefix, starts with `tests/`,
   `experiments/`, `docs/`, `site/`, `examples/` or `scripts/`;
2. a member is not on the allow-list above;
3. a member is byte-identical (SHA-256) to any file under `tests/fixtures/`;
4. a member's bytes match
   `"last_update_date"\s*:\s*(?:\{\s*"\$datetime"\s*:\s*)?"\d{4}-\d{2}-\d{2}` or
   `\{\s*"\$datetime"\s*:\s*"\d{4}-`, or contain `SQLite format 3\x00` (widened 2026-10-20 in
   R1b to tolerate whitespace and a tagged date, so they match the indented committed fixture;
   a test asserts they do; Findings);
5. a member contains the committed fixture's own `last_update_date` value.

Checks 1 and 2 keep data files out by path; checks 3 to 5 catch a payload pasted into a
Python file or into `README.md`, which becomes the wheel's `METADATA`. A second test runs the
same scanner on a synthetic archive that holds a copy of `ibm_fez.json` under
`tests/fixtures/`, and on one that holds the fixture's text inside a `.py` file, and asserts
that both are reported, so the scanner is shown to detect what it looks for.

### 2. Install and extras

The architecture allows a core install (Findings), so:

| Extra | Adds | Install |
|---|---|---|
| core | `pydantic`, `typer`, `sqlalchemy`, `numpy`, `openqasm3[parser]` | `pip install bloq-qci` |
| `ibm` | `qiskit>=2.5,<3`, `qiskit-ibm-runtime>=0.50,<0.51`, `qiskit-aer>=0.17` | `pip install 'bloq-qci[ibm]'` |
| `dev` | `pytest`, `ruff`, `mypy`, `build`, `hatchling>=1.27` | `pip install -e '.[ibm,dev]'` |

`qiskit-ibm-runtime` gets an upper bound at the verified minor version: the snapshot,
backfill, account and fake-backend code relies on behavior read from the 0.50.0 source
(ADR 0005, ADR 0008), which a minor release can change. Accepted for 0.1.0. Raising the bound
is a reviewed step that checks each new version against that behavior: historical requests,
account handling, logging and redaction (backlog in `PLAN.md`). `numpy` and `openqasm3`
stay in core: the comparisons need them.

**Without the `ibm` extra**, these work: `qci runs`, `qci show`, `qci compare`,
`qci snapshots`, `qci snapshot show`, `qci snapshot compare`, `qci snapshot compare-run`,
`qci where` and `qci doctor`. These need it: `qci run` (workloads are Qiskit circuits run on
IBM fake backends), `qci snapshot capture`, `qci snapshot backfill`, and
`qci snapshot export` (its scan reads the saved account). Each of these checks for the extra
first, before opening the store or loading a workload, and exits 2 with nothing persisted
and the message `this command needs the ibm extra: pip install 'bloq-qci[ibm]'`. The check
is `importlib.util.find_spec` on `qiskit`, `qiskit_ibm_runtime` and `qiskit_aer`, and it
lives in `adapters/qiskit_ibm/`. The exit code tables in `docs/architecture.md` gain this row.

R1b adds a test that runs each command in a subprocess with an import hook that blocks the
three SDKs, over a store prepared in the test session: the first group behaves as with the
SDKs installed (same stdout and exit code), and each command in the second group exits 2 with
the message and leaves the store bytes unchanged.

**The macOS hidden `.pth` problem.** The documented install for users is non-editable, from
PyPI or from a built wheel, into a virtual environment. A non-editable install puts QCI's
files in `site-packages` and writes no `.pth` file for it, so the hidden flag on `.pth` files
does not affect it. The editable install stays the developer path, with the existing
`CLAUDE.md` troubleshooting note. R1c records whether the clean-machine install shows the
problem.

### 3. Default store location

The store becomes per user. `QCI_HOME` still overrides it, with the same meaning: a
directory holding `qci.db`. An empty `QCI_HOME` counts as unset, as now. The per-user
directory is chosen with the standard library only (no `platformdirs` dependency):

| Platform (`sys.platform`) | Store directory |
|---|---|
| `darwin` | `~/Library/Application Support/qci` |
| `win32` | `%LOCALAPPDATA%\qci`; if `LOCALAPPDATA` is unset, `~\AppData\Local\qci` |
| anything else | `$XDG_DATA_HOME/qci` if `XDG_DATA_HOME` is set and absolute, else `~/.local/share/qci` |

This is data, not cache or configuration: the store holds immutable records that must not be
cleared by cache cleaners. On Windows it is local, not roaming, as stores are large (about
560 KB per run, about 2.1 MB per snapshot). Write commands create the directory, on POSIX
with mode `0o700`. Read-only commands never create it, and a missing store reads as empty,
as now.

**`qci where`.** Prints the absolute path of the `qci.db` file that commands will use, alone
on stdout, so that `shasum -a 256 "$(qci where)"` works. On stderr it says where the path
came from (`QCI_HOME` or the per-user default) and whether the file exists. It opens nothing
and exits 0.

**Existing `./.qci` stores.** When `QCI_HOME` is unset and `./.qci/qci.db` exists in the
current directory, every command that opens a store, plus `qci where` and `qci doctor`,
prints to stderr:

```
note: ./.qci/qci.db exists, but QCI now uses <per-user path> by default.
To keep using that store, set QCI_HOME to its directory:
  export QCI_HOME="<absolute path of ./.qci>"
```

The check looks only at the current directory, never its parents. Existence is checked with
`Path.is_file()`; nothing else touches that file, except `qci doctor`, which inspects it
read-only (section 4). QCI never moves, copies, links or merges a store. Exit codes and
stdout are unchanged by the note, so `--json` output stays parseable. When `QCI_HOME` is set,
no note is printed.

Runs can be compared only within one store, so a user who keeps writing to the per-user
store while older runs sit in `./.qci` cannot compare across them. The note is shown on every
command for that reason, and it gives the exact command to keep the old store.

### 4. `qci doctor`

`qci doctor` reads local state and reports one line per check, each `ok`, `note` or
`problem`. It makes no network call, constructs no IBM client, and writes nothing.

| Check | `ok` | `note` | `problem` |
|---|---|---|---|
| Python | 3.12 or 3.13 | another version 3.12 or later (untested) | below 3.12 (only from a source checkout) |
| Package | `bloq-qci` version, from `importlib.metadata`, equal to `qci.__version__` | | the two differ (a stale or mixed install) |
| Core dependencies | each installed, with its version | | one is missing |
| `ibm` extra | all three of `qiskit`, `qiskit-ibm-runtime`, `qiskit-aer` installed, with versions | none installed: lists the commands that need it | only some installed |
| Saved IBM account | an account named `default-ibm-quantum-platform` (the `--account` default) exists | the extra is missing, or no account by that name, or the account file is absent; lists the names of the saved accounts | the account file cannot be parsed |
| Store | for the store `qci where` names, separately for runs and snapshots: `empty` (no file, or none of that store's tables) or `healthy` (its schema version, and the number of runs or snapshots) | `./.qci/qci.db` exists and `QCI_HOME` is unset: its path and its health | `damaged` (`DamagedStoreError`, with what is missing) or `other schema version` (the version found and the one supported) |

**Accounts.** The check calls `AccountManager.list()` from `adapters/qiskit_ibm/live.py`,
inside the existing quiet-logging context, and uses only the returned keys. It calls it only
when the account file exists: `list()` creates an empty account file when there is none
(clarified 2026-10-20 in R1b; Findings), and `qci doctor` writes nothing. A missing file is
the `note` "no account file". It never reads
an `Account`'s fields and never prints a token, instance, CRN, URL, channel or any other
account detail beyond its name. It reads no environment variable for credentials. If the
file cannot be parsed, it prints only the exception type, not its message, which could quote
the file. Tests inject the account lister, as the capture tests inject the client factory;
the session guard keeps blocking `AccountManager.get` and `QiskitRuntimeService`.

**Store.** Both repositories are opened with `read_only=True` (SQLite `mode=ro`), so the
check creates no file, table or row, and a test asserts the store bytes are unchanged.

**Exit codes.** 0 when no check reports `problem` (notes allowed), 1 when at least one does,
and 2 for a usage error. `qci doctor` takes no options in R1.

### 5. Selecting runs and snapshots without pasting IDs

Every argument that takes a run ID (`qci show`, both arguments of `qci compare`,
`qci snapshot compare --footprint-run`, the first argument of `qci snapshot compare-run`) and
every argument that takes a snapshot ID (`qci snapshot show`, `qci snapshot export`, both
arguments of `qci snapshot compare`, the second argument of `qci snapshot compare-run`)
accepts a selector:

```
SELECTOR := ID | PREFIX | [BACKEND ":"] "latest" ["~" N]
```

- **`ID`**: a full 26-character ID. Exact match, as today. An argument equal to a stored ID
  selects it whatever its length (clarified 2026-10-20 in R1b: real IDs are 26-character
  ULIDs, but test stores use shorter IDs such as `BASE`; a selector form is matched first).
- **`PREFIX`**: 8 to 25 characters of an ID, matched case-sensitively against the start of
  every stored ID. Exactly one match selects it.
- **`latest`, `latest~N`** (N an integer, 1 or more; `latest` is `latest~0`): the entry at
  position N, counting from 0, in a fixed order over the entries the backend filter keeps.
  - **Runs:** ordered as `qci runs` lists them, by `run_id` descending, which is creation
    order. Every status counts: a run with `status=failed` can be selected.
  - **Snapshots:** ordered by `calibrated_at` (the provider's stamp on the document)
    descending. A snapshot with no `calibrated_at` is never selected by `latest`. This is not
    the `qci snapshots` order: after a backfill, the most recently stored snapshot can be
    the oldest document, and `latest` is meant to name the newest calibration.
- **`BACKEND:`** keeps only entries whose backend name equals `BACKEND` exactly. It is
  optional for runs and required for snapshots, so that a snapshot selector never mixes
  devices.

No other form exists: no ranges, no dates, no status filters, no fuzzy matching. An ID can
never be confused with a selector: IDs use Crockford base32 and contain no `:` or `~`, and no
ID equals `latest`.

**Ambiguity is reported, never guessed.** Exit 1, nothing selected, with every candidate
listed (at most 10, then a count of the rest):

- a prefix that matches two or more IDs;
- a run at position N whose ID shares its 10-character time part (the same millisecond) with
  the run before or after it in the order, since their creation order is not known;
- a snapshot at position N whose `calibrated_at` equals that of the snapshot before or after
  it in the order.

**Other outcomes.** No match (an unknown ID or prefix, or fewer than N + 1 entries) exits 1,
as an unknown ID does today. A malformed selector (a prefix shorter than 8 characters, `~`
without a positive integer, a snapshot `latest` without `BACKEND:`, or any other text that
fits no form) is a usage error and exits 2.

**Echo.** When an argument was a selector and not a full ID, the command prints to stderr
`<role>: <selector> -> <ID>` (for example `baseline: latest~1 -> 01M4K9G8...`, with the full
ID) before its output. stdout, and so `--json`, is unchanged.

**Where it lives.** Resolution is a pure function in `qci/core/selectors.py` over lists of
`(id, backend, sort_key)` that the repositories already return, with no SQL of its own and no
provider import. The CLI calls it before any service. Selectors read the store read-only and
are never stored.

### 6. Summary-first text output

`qci compare`, `qci snapshot compare` and `qci snapshot compare-run` print a short summary by
default. `--verbose` prints the summary and then today's full text, byte for byte.
`qci show`, `qci snapshot show` and the listings are unchanged in R1.

**The summary**, in this order, at most about 25 lines for a typical comparison:

1. The two inputs (role, ID, backend) and the overall status.
2. One line per section with its status. Only sections whose status is not `unchanged`
   list what differs: the field names, not their values.
3. Key statistics, where present: TVD and Hellinger distance with the sampling floor's p95
   and p-value (or the reason it is unavailable), and each observable's per-run estimates and
   its difference with the Newcombe interval.
4. Calibration magnitudes for the footprint (below).
5. One line: `Full detail: rerun with --verbose. Machine-readable: --json.`

**Magnitudes, not counts.** This is where the backlog item "summarize footprint differences
by magnitude, not counts" lands. Under exact comparison, nearly every re-measured continuous
value counts as changed (M1.4c), so a count of changed parameters says little. For each
calibration parameter name and unit in the comparison (for example `T1` in `us`,
`readout_error` dimensionless, `cz` `gate_error`), the summary shows: the number of footprint
resources compared, the number with status `changed`, the median and the largest absolute
delta with its unit, and the median and the largest relative delta,
`|candidate - baseline| / |baseline|`, each largest one naming its resource. A baseline of
exactly 0 has no relative delta: it is left out of the relative figures and counted as
"baseline 0", never given an infinite value. A parameter that is `unavailable` or
`not_comparable` is counted as such and never enters a figure as 0. `snapshot compare-run`
adds the earliest and latest live-minus-fake date difference, which it already computes.

These figures are summary statistics of deltas the comparison already holds. They are built
by a pure function in `qci/compare/summary.py` from the existing `Comparison`,
`SnapshotComparison` and `RunSnapshotComparison` models, and each figure is a `Metric` with
`EvidenceKind.CALCULATED`, method `qci.summary.magnitude` and method version `1`; the text
labels them `(calculated)`. A delta's direction is candidate minus baseline (for
`compare-run`, live minus fake), and the summary states the direction once in its heading.
The wording follows rule 8 and the M1.4b word list: it says "differs" and "delta", and names
no direction of change as preferable.

**Why `ComparisonPolicy` and `ENGINE_VERSION` do not change.** The comparison models, the
rules and the IDs are untouched. The summary is a view of an existing model, computed only on
the text path, and it is neither persisted nor part of `--json`.

**How unchanged JSON is guaranteed**, in R1b's commit order:

1. The first commit changes no file under `src/`. The 13 files in `tests/golden/compare/`
   pin `CompareService.compare(...).model_dump_json(indent=2)`, the service output, not the
   CLI's. The commit adds CLI-level golden files, generated through the Typer runner, of
   today's `--json` and today's text output of all three commands: `qci compare` over the
   runs of those 13 cases, and `qci snapshot compare` and `qci snapshot compare-run` over
   their existing test cases on the committed fixture. They go in `tests/golden/cli/`, and the
   tests compare bytes.
2. Later commits leave every golden JSON file, the 13 service-level ones and the new
   CLI-level ones, unchanged; `git diff` of the first commit against the last over them is
   empty, and the R1b report shows it.
3. The goldens of today's text become the `--verbose` goldens: `--verbose` output must be
   the summary followed by exactly that text.
4. A test asserts that `--json` and `--json --verbose` print identical bytes for every
   golden case: `--verbose` has no effect on JSON.
5. The existing neutral-wording tests of the three commands' output
   (`tests/test_cli_compare.py`, `tests/test_snapshot_compare.py`,
   `tests/test_run_snapshot_compare.py`) are extended to the default summary output, with the
   M1.4b word list for all three.

### 7. Quickstart for the README

R1b replaces the README's "Quick start" with this. The offline part needs no IBM account and
no network after the install.

**A README for users (user decision, 2026-10-20).** The README is written for users of the
package, in this order: what QCI is; install (core and the `ibm` extra); this quickstart;
core ideas in plain language (runs, comparisons, the sampling floor, observables, footprints,
snapshots, re-measured versus carried over); a command reference; what QCI deliberately does
not do; data and privacy; license and contributing. Developer material (the editable install,
milestones, the step workflow, internal troubleshooting) moves to `CONTRIBUTING.md` and
`docs/`, and the landing-page section to `site/README.md`. A test extracts the quickstart's
offline commands from `README.md` and runs them in a temporary store, so the README cannot
drift from the code. (The Python block below gained a blank line after its import on
2026-10-20 in R1b, as `ruff format` requires for code blocks in Markdown, and the selectors
containing `~` are quoted, `'latest~1'`, since in zsh with `EXTENDED_GLOB` an unquoted `~`
is a pattern operator; user decision, 2026-10-20. On 2026-12-24, in R1c, by user decision,
the quickstart's first paragraph became a `python3 --version` check, saying that 3.12 or
3.13 is needed, how to use `python3.12` or `python3.13` by name, and that the `python3` that
comes with macOS is too old: in the R1c rehearsal, macOS's `python3` 3.9.6 stopped with a pip
error that did not name the Python version; Findings.)

**Self-contained for PyPI (accepted 2026-10-20).** The README is the package's long
description, so it must read completely on PyPI, where links into the repository do not
resolve. It carries inline: the quickstart below; what `qci compare` reports and the two
terms that need care (a changed result distribution, relevant hardware); observables and the
bit order; the extras and what works without `ibm`; the store location, `QCI_HOME`,
`qci where` and the `./.qci` note; selectors; the saved-account prerequisite and what
`capture`, `backfill` and `compare-run` do; and the D29 note that backfilled data stays
local. It has no relative link. Whether it gains absolute links to the repository is decided
when the repository's visibility is settled; until then it names `PLAN.md`, `docs/` and the
ADRs as files in the source repository, without links.

````markdown
## Quickstart (about five minutes)

Qivot needs Python 3.12 or 3.13. Check which version `python3` is:

```bash
python3 --version
```

If it is older than 3.12, use `python3.12` or `python3.13` by name in place of `python3` in the
next block, for example `python3.13 -m venv qci-env`. The `python3` that comes with macOS is
too old. Install into a fresh virtual environment:

```bash
python3 -m venv qci-env
source qci-env/bin/activate
python -m pip install 'bloq-qci[ibm]'
qci doctor
qci where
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
qci run bell.py --backend fake_fez --seed 7
qci run bell.py --backend fake_fez --seed 7 --seed-simulator 8
qci runs
qci compare 'latest~1' latest
qci compare 'latest~1' latest --observable bell=00,11
qci compare 'latest~1' latest --verbose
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
qci doctor
qci snapshot capture --backend ibm_fez
qci snapshot compare-run latest ibm_fez:latest
```
````

### 8. Release process

- **Versioning.** `0.1.0` first. Before 1.0: a minor version for any change to the command
  surface, an exit code, a JSON shape, or a store schema; a patch version otherwise.
  `ComparisonPolicy.version`, `ENGINE_VERSION` and the store schema versions are independent
  of the package version, and the changelog names any of them that change.
- **Changelog.** `CHANGELOG.md` at the root, in the Keep a Changelog format, with an
  `Unreleased` section that each step keeps current. The `0.1.0` entry describes R1 and
  links ADR 0009.
- **Build once.** From a clean checkout of the release commit (`git status` clean), run
  `python -m build`, run the archive test (section 1) over those exact files, and record the
  SHA-256 of both. The same two files are tested locally, then go to TestPyPI and then to
  PyPI; each stage checks the hashes. (Clarified 2026-12-24 by user decision: the
  clean-machine test may first run as a rehearsal, on files built from a fresh clone of the
  committed tip of the R1c branch. After the merge, the release files are built once from a
  clean clone of `main`. If their two hashes equal the rehearsal's, the rehearsal's results
  carry over; otherwise the clean-machine test is repeated on them. Only files built from
  `main` are uploaded. Also by user decision, 2026-12-24: every R1c and R1d build, the
  rehearsal and the rebuild from `main` alike, uses a dedicated build environment with
  `hatchling` pinned and no build isolation, so the build backend cannot change between
  builds. From an empty directory outside the checkout, with Homebrew Python 3.13:
  `python3.13 -m venv build-env`, then
  `build-env/bin/python -m pip install build==1.6.1 hatchling==1.33.0`, then, in the fresh
  clone, `<build-env>/bin/python -m build --no-isolation --outdir <dist> .`, which builds the
  sdist and then the wheel from it.)
- **Credentials.** The user uploads, with `twine` or PyPI trusted publishing. API tokens live
  in the user's keyring or PyPI settings, never in the repository, a command line or a log.
  No agent uploads, tags or pushes.
- **R1c is two parts with different gates.**
  - *Part 1, the local clean-machine test (steps 1 to 3 below),* installs the locally built
    wheel and sdist. Nothing is published, so it has no gate.
  - *Part 2, the TestPyPI upload (step 4),* publishes the package. It was gated on the two
    license agreements, and that gate is met (section 1, Findings). D29 does not gate it: the
    archive test (section 1) checks that neither file holds IBM data, and the metadata has
    no project URLs.
- **Clean-machine test (R1c part 1).** In a directory outside the repository, with `PYTHONPATH`
  unset and `HOME` set to a new empty temporary directory (so the per-user default resolves
  inside it and no real store or saved account is visible):
  1. on Python 3.12 and on 3.13, create a fresh virtual environment and install the built
     wheel file with the `ibm` extra; then, in another fresh environment per version, install
     the built sdist the same way (`'bloq-qci[ibm] @ file:///<absolute path of the sdist>'`);
  2. run the quickstart's offline steps exactly as written, with `QCI_HOME` unset, and
     record every command's output and exit code; `qci where` must name a path under the
     temporary `HOME`, and `qci doctor` must exit 0 with the account check as a note;
  3. in a second fresh environment, install the wheel without the extra: `qci doctor` exits
     0 and reports the extra missing, `qci runs` and `qci compare 'latest~1' latest` read the
     store from step 2, and `qci run bell.py --backend fake_fez` exits 2 with the extra
     message and the store bytes unchanged;
  4. (part 2) upload both files to TestPyPI and repeat steps 1 and 2 installing from TestPyPI, with
     `--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/`
     and the exact version pinned (`bloq-qci[ibm]==0.1.0`), so no other project's
     `bloq-qci` can be picked. (Replaced 2026-12-24 by user decision, before the first run of
     this step: `--extra-index-url` makes pip search both indexes for every requirement, so a
     TestPyPI project that takes the name of a dependency, such as `qiskit` or `numpy`, could
     be installed in its place. Instead: read the two files' URLs and SHA-256 hashes from
     TestPyPI's simple index (`https://test.pypi.org/simple/qivot/`, JSON form); download each
     file directly by URL; stop unless both hashes equal the recorded ones; then install each
     downloaded file with the `ibm` extra, taking every dependency from PyPI only:
     `python -m pip install --index-url https://pypi.org/simple/ 'qivot[ibm] @ file:///<path>'`.
     pip then never resolves or builds anything against TestPyPI; an sdist's build backend
     also comes from PyPI.)
  R1c records the machine, the OS and Python versions, the wheel hash, the outputs, and
  whether the hidden `.pth` problem appeared, in this ADR's Findings.
- **PyPI (R1d).** Gated on D29 being resolved for a public release (section 9). The
  licensing gate is met (section 1). The repository stays private until D29 is resolved.
  Then the user tags `v0.1.0`, uploads the two files whose hashes R1c recorded, and repeats
  the quickstart's offline steps from PyPI in a fresh environment. A packaged file that
  changes after R1c (for example README links once visibility is settled) means a
  new build, and R1c is repeated on it before R1d. (Clarified 2026-12-25 by user decision:
  D29 is split into five questions in `PLAN.md`; only D29(a), publishing the package on
  PyPI, gates R1d, and the repository stays private until D29(c), the `ibm_fez` fixture in
  a public repository, is resolved. Immediately before the PyPI upload, the full name check
  is made and recorded: `qivot` unclaimed on PyPI, the TestPyPI project the user's own, and
  a search of PyPI for a top-level `qivot` package.)
  (Clarified 2026-12-25 by user decision: release 0.1.0 is frozen. Its release content is
  commit `d7fe531` and the two files recorded in `~/qivot-release/0.1.0/` (wheel
  `015b27a0…06847cf8`, sdist `643db890…e728a6`). R1d uploads those exact files and tags
  `v0.1.0` on `d7fe531`, whatever `main` contains by then; a later change on `main` does not
  require a new build or a repeat of R1c. The version on `main` is `0.2.0.dev0`, and
  `CHANGELOG.md` keeps an Unreleased section.)
  (Decided 2026-12-26 by the user: the first PyPI release will be 0.2.0 or later, not the
  frozen 0.1.0, which stays on TestPyPI only. R1d is still gated on D29(a) and the full name
  check above, and uploads the files of that later release, after their own rehearsal,
  release build from `main`, clean-machine test and TestPyPI check. Release 0.2.0 goes to
  TestPyPI now, with the process of this section. After it, M2 starts with alerts
  (user-defined checks), design first; CUDA-Q follows M2. These may proceed while R1d waits on
  IBM; `PLAN.md` records the order.)
  (Decided 2026-12-28 by the user, not an answer from IBM: D29(a) no longer gates the PyPI
  release. The package is the project's own code and holds no IBM data, which the archive test
  checks. The user uploaded the release 0.2.0 files to PyPI on 2026-12-28; Findings. D29(c)
  is settled for the current files: the IBM fixture is replaced by a synthetic one, and the
  repository may then be public. D29(b), (d) and (e) stay open.)
- **Pinned build environment (decided 2026-12-26 by the user).** Every package in the build
  environment is pinned, indirect ones included, to the versions of the first 0.2.0 rehearsal,
  with hashes; the rehearsal and the release build both use this list. The interpreter is
  Homebrew Python 3.13.18, and its pip is the one `python3.13 -m venv` installs from that
  interpreter's `ensurepip`: pip 26.2.2, from the bundled wheel
  `ensurepip/_bundled/pip-26.2.2-py3-none-any.whl` with SHA-256
  `47980dce96ad599cab7e7c297082d672d674a0403647bdfa02d058cf7c6d30c0` (Homebrew's bundled wheel;
  PyPI's wheel of pip 26.2.2 has another hash, `fd7f4dfa…7a254813a70`). The build stops unless
  `python3.13 --version` prints `Python 3.13.18` and the bundled wheel has that hash. The other
  packages are installed with
  `build-env/bin/python -m pip install --require-hashes --no-deps --only-binary :all: -r build-requirements.txt`,
  where `build-requirements.txt` is exactly the block below (its hashes are those of the files
  PyPI serves for these versions, checked 2026-12-26); afterwards `pip list --format=freeze`
  must list exactly these eight packages and pip 26.2.2, and `pip check` must report nothing.

  ```text
  # qivot build environment, ADR 0009 section 8 (2026-12-26)
  build==1.6.1 \
      --hash=sha256:ecd351a4be9d35a9eaaba244a7687143c9c7d4aea6ac964e7e7ddab20cbcf4e7
  hatchling==1.33.0 \
      --hash=sha256:415290b84f464d2884303fca8974d38e7b85579069fab02a15db0828fbb1446d
  packaging==26.4 \
      --hash=sha256:81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2
  pathspec==1.1.1 \
      --hash=sha256:a00ce642f577bf7f473932318056212bc4f8bfdf53128c78bbd5af0b9b20b189
  pluggy==1.7.0 \
      --hash=sha256:7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec
  pyproject_hooks==1.3.3 \
      --hash=sha256:5fc53fdac9f7bd63fbcdc868fb5f90b4784d78a53a3d3388cd738b807441a20b
  tomlkit==0.15.3 \
      --hash=sha256:a83ce6de3b648e68dd9b50aabadad749ba823eb58b1d026f3c0a283c4767a9c1
  trove-classifiers==2026.9.21.13 \
      --hash=sha256:8b1ff4f9c191b1040b71c37f1e445ab99732911e3cd91de52838453a854d7a17
  ```
- **Clean-machine test for 0.2.0 (added 2026-12-26 by user decision).** Steps 1 to 3 above,
  plus, in the same isolated sessions:
  5. the interactive hub, in a pseudo-terminal: `qivot` alone opens the main menu, the Down
     and Up arrow keys move the selection, and Esc quits with exit 0 and the terminal
     restored;
  6. `qivot snapshot ages`, in a temporary store (`QIVOT_HOME` set to a new directory) seeded
     with the committed `ibm_fez` fixture through the installed package: for a stored
     `fake_fez` run (`--footprint-run`) and for a workload file (`--workload`), each with a
     fixed `--as-of`, text and `--json`, exit 0; the fixture is read from the checkout and
     never copied into a package or the default store;
  7. in the core-only environment: `qivot snapshot ages --workload` exits 2 with the extra
     message, `qivot snapshot ages --footprint-run` exits 0, and the hub opens and quits; in
     the hub, "Run workload", "Capture snapshot", "Export fixture" and "Calibration ages" then
     "A new circuit" each show the extra message before any prompt, and "Calibration ages"
     then "A stored run" shows the report (added 2026-12-26 by user decision);
  8. a store created by the 0.1.0 wheel (rebuilt from `d7fe531` with the pinned build
     environment, its hash checked against the recorded one) is read by 0.2.0 with `qivot
     doctor`, `qivot runs`, `qivot show` and `qivot compare`, and its bytes are unchanged.

### 9. Out of scope for R1

- New comparison features: no new section, statistic, rule, threshold or policy version. The
  magnitude summary is a view of existing deltas.
- Hosted services of any kind: no server, telemetry, update check, account system or
  hosted store. Only `qci snapshot capture` and `qci snapshot backfill` use the network.
- Any redistribution of IBM data: no IBM calibration document, fixture, backfilled value,
  store or manifest in any package, and no change to D29's limits. The repository's
  committed `ibm_fez` fixture is outside the packages; the repository is made private until
  D29 is resolved, and whether a public repository may hold the fixture is part of that
  review (since 2026-12-25, D29(c) in `PLAN.md`). A mitigating fact, not a resolution: Qiskit's own fake backends distribute
  equivalent IBM calibration snapshots under Apache-2.0. (2026-12-28, user decision: the
  committed fixture is replaced by a synthetic one with made-up values, and the repository
  may then be public; older commits still contain the capture, which the user accepts for now
  and would remove from the history if IBM objects. Findings.)
- New providers, a Windows-specific installer, conda packages, and a `qci` example command
  (the quickstart writes the workload file instead).

### 10. Acceptance criteria

#### R1b acceptance criteria (approved 2026-10-20)

Commit order and provenance:

- [x] The first R1b commit changes no file under `src/` and adds the CLI-level golden files
      of section 6 (`--json` and text, for `qci compare` over the runs of the 13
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
- [x] `LICENSE` is the unmodified Apache License 2.0 text and `NOTICE` is the two lines in
      section 1 (on `main` since PR #5, 2026-10-20; Findings). R1b leaves both unchanged.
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
      member that meets any of the five conditions of section 1; no member does. The wheel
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
      `ibm` extra and saved-account lines, which report the extra missing by design; clarified
      2026-10-20 in R1b); `qci run`, `qci snapshot capture`,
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
- [x] The `./.qci` note of section 3 is printed to stderr exactly when `QCI_HOME` is unset and
      `./.qci/qci.db` is a file in the current directory, by every command that opens a store
      and by `qci where` and `qci doctor`; never for a parent directory. stdout and exit codes
      are identical with and without it. The legacy file's bytes and modification time are
      unchanged after every command.

`qci doctor`:

- [x] Each check of section 4 has a test for each of its `ok`, `note` and `problem` outcomes,
      with the account lister and the environment injected.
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
- [x] Every argument listed in section 5 accepts each form: full ID, unique prefix of 8 to 25
      characters, `latest`, `latest~N`, and `BACKEND:latest[~N]`. For runs, the order is
      `run_id` descending and includes every status. For snapshots, it is `calibrated_at`
      descending, a snapshot without `calibrated_at` is never selected, and `BACKEND:` is
      required.
- [x] Each ambiguity of section 5 (a prefix with two or more matches, a run sharing its
      millisecond with a neighbor, a snapshot sharing its `calibrated_at` with a neighbor)
      exits 1, selects nothing and lists the candidates, at most 10 and then a count.
- [x] No match exits 1. Each malformed form of section 5 exits 2.
- [x] A selector echoes `<role>: <selector> -> <ID>` on stderr. For each command, stdout with a
      selector is byte-identical to stdout with the full ID it resolved to.

Summary-first output:

- [x] Default text output of the three commands is the summary of section 6. `--verbose`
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

- [x] README is self-contained as in section 7, written for users in the order of section 7:
      the quickstart verbatim, the essential explanations inline, a "License and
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

#### R1c acceptance criteria (approved 2026-10-20, split 2026-10-20; run by the user)

Part 1, local clean-machine test (no gate):

- [ ] Before part 2: the name `bloq-qci` is unclaimed on PyPI and TestPyPI, and a search of
      PyPI for distributions shipping a top-level `qci` package is recorded. (Superseded
      2026-12-29: the R1d name check record below, accepted by the user, covers the released
      name `qivot`.)
- [x] `CHANGELOG.md` has its dated `0.1.0` entry and every packaged file is final before the
      build. The two files are built once with `python -m build` from a clean checkout of the
      release commit on `main`; the archive test is run over those exact files, and both
      SHA-256 hashes are recorded. (2026-12-24: a branch rehearsal may come first; its
      results carry over when the `main` build's hashes equal its own; every build uses the
      pinned build environment of section 8. Met 2026-12-24: built from `49be2f7`, whose
      tree equals `main`'s `d7fe531`; a build of `d7fe531` was byte-identical; Findings.)
- [x] The clean-machine test of section 8, steps 1 to 3, on Python 3.12 and on 3.13, outside
      the repository, with `PYTHONPATH` unset and `HOME` a new empty directory, from the
      locally built wheel and, separately, the locally built sdist: every command and exit
      code is recorded; `qci where` names a path under that `HOME`; `qci doctor` exits 0
      with the account check as a note; the core-only environment reads the store, and
      `qci run` there exits 2 with the extra message and the store bytes unchanged.
- [x] Whether the hidden `.pth` problem appeared is recorded (2026-12-24, Findings).

Part 2, TestPyPI (gated on the two license agreements: met 2026-10-20; not gated on D29):

- [x] Both license agreements are recorded (PR #5, 2026-10-20; Findings).
- [x] Part 1 is complete, on the same two files (hashes checked), except the name check
      above (Findings, R1c part 2).
- [x] The user uploads both files to TestPyPI. Steps 1 and 2 are repeated installing
      `bloq-qci[ibm]==0.1.0` from TestPyPI with the index options of section 8, and the
      installed wheel's hash equals the recorded one. (2026-12-24: with the install method that
      replaced those index options, section 8 step 4.)
- [x] Machine, OS, Python versions, hashes and outputs are recorded in this ADR's Findings. No
      IBM call is made; the quickstart's optional live part is not part of R1c.

#### R1d acceptance criteria (approved 2026-10-20; run by the user)

- [x] D29 is resolved for a public release, with the date and the outcome in `PLAN.md`.
      (2026-12-25: only D29(a), publishing the package on PyPI, gates R1d; section 8.
      2026-12-28: D29(a) no longer gates R1d, by user decision, not an answer from IBM.)
- [x] Immediately before the PyPI upload, the full name check of section 8 is recorded
      (added 2026-12-25). (2026-12-28, in part: the user checked that `qivot` was unclaimed
      on PyPI before the upload. The time of that check, the TestPyPI project and the search
      for a top-level `qivot` package were not reported; Findings. 2026-12-28: just before the
      upload, PyPI returned 404 for `qivot`; the time, the TestPyPI project and the search are
      still not reported, so the criterion stays open. 2026-12-28: the TestPyPI project is the
      user's own, and a web search found no other Python package named `qivot`; the time of
      the PyPI check and a search for a top-level `qivot` package are still not covered, so
      the criterion stays open; Findings. 2026-12-29, met by the user's acceptance of the
      record in Findings, "R1d: closing facts".)
- [x] The comments by `toorha` and `dhruvhptl` on the pull request that adds `LICENSE`, each
      stating "I agree to license my contributions to this repository under the Apache
      License 2.0.", are recorded in this ADR's Findings (PR #5, 2026-10-20). The NOTICE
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
      later, not 0.1.0; the user tags that release's commit and uploads its two recorded
      files, and the criteria above that name 0.1.0 apply to those files in the same way.
      2026-12-28, in part: the user uploaded the two 0.2.0 files after checking both hashes.
      The tag and the hashes PyPI reports were not reported; Findings. 2026-12-28, met for
      0.2.0: PyPI's hashes equal the frozen files', and tag `v0.2.0` is on
      `244cdaed5c3ae215596d26c58fb1feccb7b0f0b2` and on GitHub; Findings.)
- [x] The quickstart's offline steps, run from PyPI in a fresh environment with an empty
      `HOME`, give the same exit codes as in R1c, recorded in this ADR's Findings.
      (2026-12-28, in part: the package installed from PyPI in a fresh environment; the
      quickstart's steps and exit codes were not reported. 2026-12-28: the quickstart from
      the PyPI install is not reported yet; the criterion stays open. 2026-12-28: two
      `fake_fez` runs and one comparison from the PyPI install exited 0; the other steps and
      the empty `HOME` were not reported, so the criterion stays open; Findings. 2026-12-29,
      met: every step exited 0; Findings, "R1d: closing facts".)
- [x] `PLAN.md` marks R1 done (2026-12-29).

## Findings

### Licensing (2026-10-20)

PR #5 ("chore: license the project under the Apache License 2.0", merged into `main` as
`384fd06`, with a `Signed-off-by:` line) adds `LICENSE` and `NOTICE`. `toorha` and
`dhruvhptl` each commented on PR #5 on 2026-10-20 with the exact sentence "I agree to license
my contributions to this repository under the Apache License 2.0.", as reported by the user.
Checked offline on `main` at `384fd06`:

- `LICENSE` has 202 lines and SHA-256
  `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`, byte-identical to the
  unmodified Apache License 2.0 text installed in `.venv` by `stevedore` 5.9.1
  (`stevedore-5.9.1.dist-info/licenses/LICENSE`).
- `NOTICE` is exactly two lines, `QCI` and `Copyright 2026 The QCI Authors`, each ending in a
  newline.

Consequences: the NOTICE needs no `site/` exclusion, the licensing gate on the TestPyPI
upload and on R1d is met, and R1d stays gated on D29.

### R1b implementation (2026-10-20)

Found while implementing R1b, offline, with `hatchling` 1.32.4, `build` 1.6.1 and
`qiskit-ibm-runtime` 0.50.0. Each led to a dated clarification above.

- **The sdist always holds `.gitignore`.** hatchling's sdist builder force-includes the VCS
  ignore file (`SdistBuilder.get_default_build_data`, from `vcs_exclusion_files`), and
  `only-include` and `ignore-vcs` do not remove it. It holds no data. The allow-list and the
  archive test include it; excluding it would need a build hook, itself shipped in the sdist.
- **`AccountManager.list()` writes.** `read_config` calls `_ensure_file_exists`, which creates
  `~/.qiskit/qiskit-ibm.json` (and its directory) when absent. `qci doctor` checks that the
  file exists first. The test session guard now also blocks `AccountManager.list`, and every
  test runs with a fresh `HOME` (and `USERPROFILE`, which `Path.home()` reads on Windows).
- **An unknown channel raises with the channel in the message.** `Account.from_saved_format`
  raises `InvalidAccountError` quoting the saved channel. `qci doctor` prints only the
  exception type, so a sentinel channel never appears; a test covers it.
- **Check 4 did not match the committed fixture as first written.** Both payload patterns
  needed no whitespace where the indented fixture has a newline, and its `last_update_date` is
  a tagged object (`"last_update_date": {` then, on the next line, `"$datetime": ...`), so
  neither matched anywhere in `ibm_fez.json`. By user decision (2026-10-20) the patterns were
  widened to tolerate whitespace and the tagged form (section 1), and
  `test_payload_markers_match_the_committed_fixture` asserts that both match the fixture's
  text and that the scanner reports it inside a packaged file. Check 5 (the fixture's own
  `last_update_date` value) still also reports the fixture's text in any file.
- **Short unknown IDs.** CLI tests that gave short unknown IDs (`NOPE`, `RUN`, `SNAP`) and
  expected exit 1 now give 26-character unknown IDs, as the selector grammar makes short text
  that is not a stored ID a usage error (user decision, 2026-10-20).

### R1c part 1 rehearsal (2026-12-24)

Written after the rename, so it uses the current names (ADR 0010). Run by Claude Code at the
user's request, offline except for package downloads from PyPI; nothing was uploaded and no
IBM service was called. This is the rehearsal of section 8: the release files are built
again from `main` after the merge, and these results carry over only if the hashes match.

- **Machine.** macOS 26.7.3, arm64. Interpreters: Homebrew Python 3.12.16 and 3.13.18 (the
  two tested versions), and Anaconda Python 3.13.9 as an extra check.
- **Build (superseded).** The two files and hashes below are superseded by the second
  rehearsal build (next subsection), made after README and `pyproject.toml` changed; they must
  not be uploaded. A fresh `git clone` of branch `chore/r1c-clean-install` at `37f4764` (the dated
  `0.1.0` changelog entry), into a temporary directory outside the repository and outside
  `~/Documents`; `git status` clean before and after. `python -m build` once, with `build`
  1.6.1 in a Homebrew 3.13 virtual environment; build isolation installed `hatchling` 1.33.0.
  A second build from a fresh clone of the docs-only commit `6d75c2c`, the same way, gave
  identical hashes.
  - `qivot-0.1.0-py3-none-any.whl`, 130152 bytes, SHA-256
    `1431be78d6a99dd7c7e819e16a16e24e52f46f0c0bb0710ecd563170f69fa551`
  - `qivot-0.1.0.tar.gz`, 101450 bytes, SHA-256
    `6ca55914027650c824b59bf5da59c3411d2b45705187edc6fd0a2ebd755dd383`
- **Archive test** over those exact files (`QIVOT_DIST_DIR`): 9 tests, all green.
  `twine check --strict` (twine 7.0.0) on both files: exit 0, no warnings.
- **Clean-machine test, steps 1 to 3,** on Homebrew 3.12 and 3.13, each from the wheel and,
  separately, from the sdist, and on Anaconda 3.13.9 from the wheel. Each session ran in zsh
  under `env -i`, with `HOME` a new empty directory, `PYTHONPATH`, `QIVOT_HOME` and
  `QCI_HOME` unset, a working directory outside the repository and outside `~/Documents`,
  and `python3` resolving to the interpreter under test. The quickstart's offline commands
  were taken from `README.md` inside the built sdist and run as written, except the install
  line, which named the local file (`'qivot[ibm] @ file:///...'`). Results, the same in all
  five sessions:
  - every quickstart command exited 0; `qivot doctor` exited 0 with `ok` for Python, the
    package, core dependencies and the `ibm` extra, the saved IBM account as a `note` (no
    account file), and the store as `empty`;
  - `qivot where` named `<HOME>/Library/Application Support/qivot/qci.db` (per-user default);
  - both runs had the same counts in every session (baseline `00` 510, `01` 10, `10` 3, `11`
    477; candidate 513, 2, 7, 478; TVD 0.008);
  - `qivot` was imported from the virtual environment's `site-packages`, no repository path
    was on `sys.path`, and `direct_url.json` recorded the local file with the hash above (for
    the wheel sessions);
  - in the core-only environment (step 3, same `HOME`): `qiskit`, `qiskit_ibm_runtime` and
    `qiskit_aer` were not importable; `qivot doctor` exited 0 with the `ibm` extra and the
    saved account as `note`s and the store as `healthy, schema version 1, 2 runs`;
    `qivot runs` and `qivot compare 'latest~1' latest` exited 0 and read the step-2 store;
    `qivot run bell.py --backend fake_fez` exited 2 with
    `error: this command needs the ibm extra: pip install 'qivot[ibm]'`, and the store's
    SHA-256 was the same before and after.
  - Dependency versions a new install resolved: qiskit 2.6.3, qiskit-ibm-runtime 0.50.1,
    qiskit-aer 0.18.4, numpy 2.5.5, pydantic 2.14.4, typer 0.29.5, SQLAlchemy 2.1.10,
    openqasm3 1.0.2. The development environment that runs the gates has qiskit 2.5.2,
    qiskit-ibm-runtime 0.50.0, qiskit-aer 0.17.2 and older core versions.
- **The hidden `.pth` problem did not appear in any non-editable install.** None of the
  five `qivot-env` environments held a `.pth` file. With the `hidden` flag set on every entry
  of `site-packages` (136 entries), `qivot runs` exited 0 and `python -v` reported no skipped
  `.pth` file.
- **The editable install.** The site.py of Homebrew 3.12.16, Homebrew 3.13.18 and Anaconda
  3.13.9 each skips `.pth` files with the `UF_HIDDEN` flag, so the problem is not specific to
  3.13 (section 2 and `CLAUDE.md` said 3.13). In a fresh clone outside `~/Documents`, on each
  of the three, `pip install -e .` worked; with the flag set on `_editable_impl_qivot.pth`,
  `import qivot` raised `ModuleNotFoundError`, `python -v` printed `Skipping hidden .pth file`,
  and `qivot where` exited 1; after `chflags nohidden` the import worked again, and four
  minutes later the flag was still clear. In the repository's own `.venv` (Anaconda 3.13.9,
  under `~/Documents`, which is an iCloud Drive file-provider folder), as reported by the user:
  earlier on 2026-12-24 the editable install could not import `qivot` with the flag set, still
  could not after `chflags nohidden`, and the flag was not checked again then;
  `PYTHONPATH=src` worked. Checked in this rehearsal at about 22:55 EST: the flag was set on all 133
  entries of that `site-packages` (both `.pth` files among them) and on `bin/python3.13` and
  `pyvenv.cfg`, and `python -v` skipped both `.pth` files. So the flag was present again, but
  whether it returned after `chflags` or the earlier `chflags` did not take effect is not
  known. That iCloud sets the flag is a hypothesis, not confirmed. The folder also held Finder-
  or iCloud-style copies named `... 2.py` and `_editable_impl_qivot 2.pth`.
- **Found for a new user, not changed here:**
  - On stock macOS, `python3` is Apple's 3.9.6. Following the quickstart with it, pip 21.2.4
    stopped with `ERROR: No matching distribution found for qiskit<3,>=2.5; extra == "ibm"`,
    which does not say that the Python version is the reason. The README says "Python 3.12 or
    3.13" but its command is `python3`.
  - The quickstart's install line names PyPI, so it cannot run until the package is
    published; part 1 substitutes the local file.
  - Installing from the sdist downloads `hatchling` to build the wheel (build isolation), so
    an sdist install needs network access to PyPI even when the sdist is local.
  - For the same two runs, `qivot compare` and `qivot compare --observable bell=00,11` print
    different sampling-floor figures (in one session p95 0.045, Monte Carlo p = 0.831, and
    p95 0.047, p = 0.849). By design: the resampling seed is derived from the comparison ID,
    which includes the observables. The output does not say so.
  - pip prints a notice that a newer pip exists; harmless.

### R1c part 1 second rehearsal (2026-12-24)

The user's decisions on the first rehearsal's findings (2026-12-24): the README gains a Python
version check before the environment is created (section 7) and two sentences on the
sampling-floor seed; an sdist install needing network access is normal; the `pyproject.toml`
comment on hidden `.pth` files is corrected; builds use hatchling pinned without isolation
(section 8); and the checkout moved from `~/Documents/qci` (iCloud Drive) to `~/dev/qivot`.
README and `pyproject.toml` are packaged, so the files were built again and the whole
clean-machine test repeated on them. Same machine and interpreters as above; nothing uploaded,
no IBM service called.

- **Development environment.** The checkout's new `.venv` (Homebrew 3.13.18) was upgraded
  with `pip install -U --upgrade-strategy eager -e '.[ibm,dev]'` to the newest versions the
  constraints allow: qiskit 2.6.3, qiskit-ibm-runtime 0.50.1, qiskit-aer 0.18.4, numpy 2.5.5,
  scipy 1.18.1, pydantic 2.14.4, typer 0.29.5, SQLAlchemy 2.1.10, openqasm3 1.0.2, pytest
  9.2.0, ruff 0.17.8, mypy 2.5.0, build 1.6.1, hatchling 1.33.0. `pip check` found no broken
  requirement. Newer releases exist only where a constraint holds them back:
  qiskit-ibm-runtime 0.53.0 (installed 0.50.1, the `<0.51` cap), mpmath 1.4.1 (installed
  1.3.0; sympy requires `<1.4`) and python-dateutil 4.0.0 (installed 3.0.0; ibm-cloud-sdk-core
  3.28.3, a qiskit-ibm-runtime dependency, requires `<3.1.0`). The full suite on these
  versions: 770 tests, all green, and `git status` clean afterwards, so no golden file
  differed. `mypy --strict src tests scripts` reported one error on these versions, not
  changed here (user decision pending): openqasm3 1.0.2 (1.0.1 before) types
  `QuantumMeasurementStatement.measure` as `QuantumMeasurement | QuantumCallExpression`, and
  `src/qivot/compare/footprint.py:87` reads `.measure.qubit` without narrowing
  (`[union-attr]`). Qiskit's exporter writes a plain `measure`, so no test or rehearsal session
  reached the other branch; a measurement written as a defcal call (`measure_iq q;`) would
  raise `AttributeError` there instead of reporting the footprint as unavailable.
- **Hidden flag in the new checkout.** In `~/dev/qivot/.venv` (not iCloud-synced: `~/dev` has
  no file-provider attribute), no entry of `site-packages` had the `hidden` flag shortly after
  the environment was created (23:05 EST) or at 23:11 EST, `python -v` skipped no `.pth`
  file, and the editable install imported `qivot` from `src` without `PYTHONPATH`. Consistent
  with iCloud as the suspected source in the former checkout; not a confirmation.
- **Build (superseded).** The two files and hashes below are superseded by the third
  rehearsal build (next subsection), made after `src/qivot/compare/footprint.py` changed;
  they must not be uploaded. A fresh `git clone` of `chore/r1c-clean-install` at `8a7323d`,
  into a temporary directory outside the checkout; `git status --ignored` clean before and after. Build
  environment from Homebrew Python 3.13.18 under `env -i` with an empty `HOME`, exactly as in
  section 8: `python3.13 -m venv build-env`;
  `build-env/bin/python -m pip install build==1.6.1 hatchling==1.33.0` (which also installed
  packaging 26.4, pathspec 1.1.1, pluggy 1.7.0, pyproject_hooks 1.3.3, trove-classifiers
  2026.9.21.13; pip 26.2.2); then, in the clone,
  `<build-env>/bin/python -m build --no-isolation --outdir <dist> .`. Once:
  - `qivot-0.1.0-py3-none-any.whl`, 130341 bytes, SHA-256
    `1e6a062d2cf15673f0ac8a6c0ce7f5ce574db76802309736d7b566df89ec41bb`
  - `qivot-0.1.0.tar.gz`, 101627 bytes, SHA-256
    `c89d9d422d135f67ae45d6c8e039ace815cf3466c6aefcb547b02da404252f80`
- **Archive test** over those exact files (`QIVOT_DIST_DIR`): 9 tests, all green.
  `twine check --strict` (twine 7.0.0): exit 0 for both, no warnings.
- **Clean-machine test, steps 1 to 3,** repeated in full as in the first rehearsal: Homebrew
  3.12.16 and 3.13.18, each from the wheel and from the sdist, and Anaconda 3.13.9 from the
  wheel. The quickstart now begins with `python3 --version`, which printed the interpreter
  under test. In all five sessions, every one of the 37 recorded steps exited 0 except
  `qivot run bell.py --backend fake_fez` in the core-only environment, which exited 2 with
  `error: this command needs the ibm extra: pip install 'qivot[ibm]'`, the store's SHA-256
  the same before and after. `qivot where` named
  `<HOME>/Library/Application Support/qivot/qci.db`; `qivot doctor` exited 0 with the saved
  account as a `note`; the core-only `qivot doctor` reported the store as `healthy, schema
  version 1, 2 runs`, and `qivot runs` and `qivot compare 'latest~1' latest` read it. `qivot`
  was imported from each environment's `site-packages`, no checkout path was on `sys.path`,
  and `direct_url.json` recorded the hash of the file installed (the wheel hash above in the
  eight wheel environments, the sdist hash in the four sdist environments). Counts were the
  same as in the first rehearsal in every session. No environment held a `.pth` file; with
  the `hidden` flag set on all 136 entries of `site-packages`, `qivot runs` exited 0 and
  `python -v` skipped nothing.

### R1c part 1 third rehearsal (2026-12-24)

By user decision (2026-12-24), the `mypy` error above was fixed in `src/` without changing
the `openqasm3[parser]>=1.0.1,<2` constraint: a measurement that is not a
`QuantumMeasurement` is reported as `unavailable` (ADR 0004, Findings). No policy, engine or
method version changed and no golden file changed. `src/` is packaged, so the files were built
again and the whole clean-machine test repeated. Same machine, interpreters and session setup
as the second rehearsal; nothing uploaded, no IBM service called.

- **Gates** on the checkout's `.venv` (openqasm3 1.0.2, the versions above): all clean,
  771 tests green. Without the fix, the new test
  `test_measurement_written_as_a_defcal_call_is_unavailable` raised
  `AttributeError: 'QuantumCallExpression' object has no attribute 'qubit'` on 1.0.2. In a
  separate temporary environment with openqasm3 1.0.1: `tests/test_footprint.py` and
  `tests/test_footprint_parity.py` (16 tests) green and `mypy --strict src tests scripts`
  clean; there both test lines are `unavailable` from the parse step, whose 1.0.1 error
  message is empty (reason `OpenQASM 3 parse failed: `).
- **Build.** A fresh `git clone` of `chore/r1c-clean-install` at `e51d6a0`, in a new build
  environment made exactly as in section 8 (the same package versions as the second
  rehearsal); `git status --ignored` clean before and after. Once:
  - `qivot-0.1.0-py3-none-any.whl`, 130378 bytes, SHA-256
    `015b27a0caf709b9be9460182e5601f9f68c91e44ea565a66b938fde06847cf8`
  - `qivot-0.1.0.tar.gz`, 101666 bytes, SHA-256
    `643db890fee036497ce93a982c9315482f22402c40204a590d1596b47fe728a6`
- **Archive test** over those exact files: 9 tests, all green. `twine check --strict`: exit 0
  for both, no warnings.
- **Clean-machine test, steps 1 to 3,** repeated in full: Homebrew 3.12.16 and 3.13.18, wheel
  and sdist each, and Anaconda 3.13.9 from the wheel. The results match the second
  rehearsal's in every point: in all five sessions, 37 steps, all exit 0 except the core-only
  `qivot run`, which exited 2 with the extra message and left the store's SHA-256 unchanged;
  `qivot where` under the temporary `HOME`; `qivot doctor` exit 0 with the account as a
  `note`; the core-only environment read the store; `qivot` imported from `site-packages`
  with no checkout path on `sys.path`; no skipped `.pth` file with the `hidden` flag set; the
  same counts. `direct_url.json` recorded the wheel hash above in the wheel environments and
  the sdist hash in the sdist environments. In the sdist sessions, the wheel pip built from
  the sdist (with its own isolated build backend) had SHA-256 `015b27a0…06847cf8`, identical to
  the wheel above.

### R1c release build (2026-12-24)

The branch was merged into `main` as `d7fe531`, whose tree
(`c1994563727ec1904b2eb6354f9c24277b24e2f8`) is identical to that of the third rehearsal's documentation commit `49be2f7`. The release
files were built once with the pinned build environment of section 8 (Homebrew Python
3.13.18; build 1.6.1, hatchling 1.33.0, `--no-isolation`) into `~/qivot-release/0.1.0/`, which
was empty before and holds only the two files. **They were built from `49be2f7`, not from
`d7fe531`:** the fresh clone was made from a working checkout with no local `main`, so
`git checkout --detach origin/main` stopped with an error, the build script did not halt, and
the clone's default commit `49be2f7` was built. A separate build of `d7fe531` itself, fetched
into a fresh repository with the same build environment, was byte-identical to both files
(`cmp`). The user accepted the files as they are (2026-12-24).

- `qivot-0.1.0-py3-none-any.whl`, 130378 bytes, SHA-256
  `015b27a0caf709b9be9460182e5601f9f68c91e44ea565a66b938fde06847cf8`
- `qivot-0.1.0.tar.gz`, 101666 bytes, SHA-256
  `643db890fee036497ce93a982c9315482f22402c40204a590d1596b47fe728a6`

Both equal the third rehearsal's hashes, so its results carry over (section 8). The archive
test over the two files: 9 tests, all green; `twine check --strict` (twine 7.0.0): exit 0 for
both, no warnings.

### R1c part 2, TestPyPI (2026-12-24)

The user uploaded both files to TestPyPI. Checked from this machine (macOS 26.7.3, arm64),
with the install method of section 8 step 4 that replaced `--extra-index-url`; nothing was
uploaded by the agent and no IBM service was called.

- **Index.** `https://test.pypi.org/simple/qivot/` (JSON form, HTTP 200) listed one version,
  `0.1.0`, with exactly two files, neither yanked, both `requires-python` `>=3.12`, and the
  SHA-256 values above.
- **Download.** Each file was downloaded directly from its `test-files.pythonhosted.org` URL.
  The SHA-256 of the downloaded bytes equaled the recorded hashes, and both files were
  byte-identical to the files in `~/qivot-release/0.1.0/`.
- **Steps 1 and 2** (and step 3), with the same isolation as the rehearsals (zsh under
  `env -i`, an empty `HOME`, `PYTHONPATH`, `QIVOT_HOME` and `QCI_HOME` unset, a working
  directory outside the checkout, no pip configuration file present), on Homebrew Python
  3.12.16 and 3.13.18, from the downloaded wheel and, separately, the downloaded sdist; every
  install used `--index-url https://pypi.org/simple/`. In all four sessions, every one of the
  37 recorded steps exited 0 except the core-only `qivot run`, which exited 2 with the extra
  message and left the store's SHA-256 unchanged. `qivot where` named a path under the
  temporary `HOME`; `qivot doctor` exited 0 with `ok` for the `ibm` extra (qiskit 2.6.3,
  qiskit-ibm-runtime 0.50.1, qiskit-aer 0.18.4) and the saved account as a `note`; `qivot`
  was imported from `site-packages` with no checkout path on `sys.path`; the counts were the
  same as in every rehearsal. `direct_url.json` recorded the wheel hash in the wheel
  environments and the sdist hash in the sdist environments, so the installed files were the
  recorded ones; in the sdist sessions, the wheel pip built from the sdist had the recorded
  wheel hash. No log mentions TestPyPI.
- **Project page.** TestPyPI's JSON metadata for 0.1.0 has `description_content_type`
  `text/markdown`, and its `description` is byte-identical to `README.md` at `d7fe531`;
  `twine check --strict` rendered it with `readme-renderer` without warnings. The rendered
  project page could not be read here: a plain HTTP request received a browser challenge, and
  the page was not viewed in a browser. The user checks the page.
- **Name.** The check "immediately before the first upload" (section 10) was not complete:
  shortly before the upload, at about 23:30 EST on 2026-12-24, PyPI returned 404 for `qivot`
  (checked by the user), but TestPyPI and the top-level-package search were not checked then.
  The criterion stays unticked, and the full check is an R1d precondition (section 8).
  Afterwards, on 2026-12-24 at about 23:50 EST,
  `https://pypi.org/pypi/qivot/json` and `https://pypi.org/simple/qivot/` returned 404: no project named `qivot` on PyPI then.
  No search of PyPI for a distribution shipping a top-level `qivot` package was made.

### Release 0.2.0 rehearsal (2026-12-26, superseded)

**Superseded** by the second rehearsal below (user decision, 2026-12-26): after it, the hub,
the README and `CHANGELOG.md` changed and the build environment was pinned, so its two files
must not be uploaded. Its findings are kept as a record.

Run by Claude Code at the user's request, on branch `chore/release-0.2.0`; offline except for
package downloads from PyPI. Nothing was uploaded, no IBM service was called, and
`~/qivot-release/0.1.0/` was not opened. Same machine as R1c (macOS 26.7.3, arm64; Homebrew
Python 3.12.16 and 3.13.18).

- **Build.** A fresh `git clone` of the branch at `eb5cb5d` (version 0.2.0, the dated
  changelog entry), `git status --ignored` clean before and after, into a temporary
  directory outside the checkout. A new build environment made exactly as in section 8, under
  `env -i` with an empty `HOME`: build 1.6.1, hatchling 1.33.0, and what pip resolved for
  them, packaging 26.4, pathspec 1.1.1, pluggy 1.7.0, pyproject_hooks 1.3.3, tomlkit 0.15.3
  (a hatchling dependency, not listed in the R1c records) and trove-classifiers 2026.9.21.13;
  pip 26.2.2. Once:
  - `qivot-0.2.0-py3-none-any.whl`, 179251 bytes, SHA-256
    `15773e32b1e2b53500e17f5915fcbcba4221d77e102b4471ffefd7b6dd944315`
  - `qivot-0.2.0.tar.gz`, 147028 bytes, SHA-256
    `a9e4a48ab0be73d4dffe9392e4e93193aad55fa2c31488d87f815c6b389a481f`

  A second fresh clone of the branch, built the same way, gave byte-identical files. (It was
  meant to be a clone of `d7fe531`: the checkout command had a wrong commit prefix, and the
  script, a `set -e` chain joined with `&&`, did not halt, the failure mode of the R1c release
  build. The part 2 build checks each step's exit status and halts.)
- **Archive test** over those exact files (`QIVOT_DIST_DIR`): 9 tests, all green.
  `twine check --strict` (twine 7.0.0): exit 0 for both, no warnings.
- **No IBM calibration data.** Besides the archive test, both files were scanned for the
  1684 float values with at least 8 significant digits and the 260 timestamps in the committed
  `ibm_fez` fixture's provider payload: none occurs. Neither file holds SQLite content, the
  fixture's `backend_version`, or a member outside `src/qivot/` and the fixed files. The
  strings `last_update_date`, `$datetime` and `FIXTURE-SNAPSHOT` occur only as field names
  and constants in source code.
- **Clean-machine test, steps 1 to 3 and the 0.2.0 steps 5 to 7** (section 8), on Python
  3.12 and 3.13, from the wheel and, separately, from the sdist: four sessions, each in zsh
  under `env -i`, with `HOME` a new empty directory, `PYTHONPATH`, `QIVOT_HOME` and `QCI_HOME`
  unset, a working directory outside the checkout, and `python3` resolving to the interpreter
  under test. The quickstart's offline lines were taken from `README.md` inside the built sdist
  and run as written, except the install line, which named the local file. In every session,
  each of the 39 recorded steps exited 0 except three, as intended: the core-only `qivot run`
  (2, `error: this command needs the ibm extra: pip install 'qivot[ibm]'`, store SHA-256
  unchanged), `qivot browse` without a terminal (1, with its note), and the core-only
  `qivot snapshot ages --workload` (2, the same extra message).
  - Quickstart: `qivot where` named `<HOME>/Library/Application Support/qivot/qci.db`;
    `qivot doctor` exited 0 with `ok` for the `ibm` extra (qiskit 2.6.3, qiskit-ibm-runtime
    0.50.1, qiskit-aer 0.18.4) and the saved account as a `note`; the counts were the same as
    in every R1c session (baseline `00` 510, `01` 10, `10` 3, `11` 477; candidate 513, 2, 7,
    478). The sampling-floor percentiles and Monte Carlo p differ slightly between sessions
    (p95 0.045 to 0.048), since run IDs, and so comparison IDs and resampling seeds, differ.
  - `qivot` was imported from `site-packages`, with no checkout path on `sys.path`;
    `direct_url.json` recorded the wheel hash above in the wheel sessions and the sdist hash
    in the sdist sessions. In the sdist sessions, the wheel pip built from the sdist had the
    wheel hash above. No environment held a `.pth` file; with the `hidden` flag set on every
    entry of `site-packages`, `qivot runs` exited 0 and `python -v` skipped no `.pth` file.
  - Core-only (step 3): `qiskit`, `qiskit_ibm_runtime` and `qiskit_aer` were not importable;
    `qivot doctor` exited 0 and named the commands that need the extra, `snapshot ages
    --workload` among them; `qivot runs` and `qivot compare 'latest~1' latest` read the store.
  - Interactive hub (step 5), the installed `qivot` with no arguments in a pseudo-terminal
    with real key bytes, in both environments: the main menu opened (6 entries), Down, Down
    and Up moved the selection from 1/6 to 2/6, 3/6 and back to 2/6, and Esc quit with exit
    0, the terminal attributes restored, the cursor shown again and no traceback.
  - Calibration ages (step 6), in a temporary store (`QIVOT_HOME`) seeded with the committed
    fixture through the installed package's own repository, plus one `fake_fez` run (seed 7):
    `qivot snapshot ages ibm_fez:latest --footprint-run latest --as-of 2026-10-11T01:12:12Z`
    exited 0 (status complete, footprint qubits 4 and 5, 8 parameter groups), and so did
    `--workload bell.py --seed-transpiler 7` with the same `--as-of` (qubits 142 and 143,
    seed given), each with `--json` too; without a seed, Qivot chose one and printed it.
  - Core-only (step 7): `snapshot ages --footprint-run` exited 0 and its JSON was
    byte-identical to the `ibm` environment's; `--workload` exited 2 with the extra message.
    In the hub, "Run workload" for `bell.py` on `fake_fez`, confirmed, showed the same
    message in its output panel, and the hub stayed open and quit with exit 0. The ages
    store's SHA-256 was the same before and after every core-only command.
  - A new install resolved 66 packages for `qivot[ibm]` (about 606 MB in the virtual
    environment; the core-only environment about 101 MB).
- **A store created by 0.1.0 (step 8).** The 0.1.0 files were rebuilt from `d7fe531`
  (`d7fe53190c053bbb8b3bdf96ce8c9764ba039873`, checked out by full ID) with the same build
  environment: SHA-256 `015b27a0…06847cf8` and `643db890…e728a6`, equal to the recorded ones.
  On Python 3.12 and on 3.13, with an empty `HOME`, the 0.1.0 wheel with the `ibm` extra made
  the quickstart's two runs and stored the fixture snapshot through its own repository; then
  0.2.0 ran `qivot where`, `doctor` (runs: healthy, schema version 1, 2 runs; snapshots:
  healthy, schema version 2, 1 snapshot), `runs`, `show latest` (text and JSON), `compare`,
  `snapshots`, `snapshot show`, `snapshot compare-run`, `snapshot ages` for the run and for
  the workload, and the hub (open, arrows, Esc): all exit 0. `qivot compare --json` was
  byte-identical between 0.1.0 and 0.2.0. The store directory held only `qci.db` before and
  after, with the same SHA-256. A copy written by 0.2.0 (one more run) was read back by 0.1.0
  (`runs`, `doctor`, `compare`, exit 0).
- **Found for a new user, not changed here:**
  - The install commands in the README name PyPI, where `qivot` is not published, so they
    cannot run until R1d. A TestPyPI user needs the method of section 8 step 4;
    `--extra-index-url` has the dependency risk recorded there.
  - `snapshot ages`, the main new command, needs a stored snapshot, and a snapshot needs an
    IBM Quantum account (`snapshot capture`); packages hold no calibration data (D29), so a
    new user without an account cannot try it, and the README quickstart does not show it.
  - In the hub, "Run workload" in a core-only install asks for the workload, the backend,
    three seeds, shots, the optimization level, the entrypoint, tags and a confirmation
    before it reports that the `ibm` extra is missing.
  - The hub's "Run workload" proposes `fake_sherbrooke` as the backend, while the README uses
    `fake_fez`. `snapshot compare-run` and `snapshot ages --footprint-run` accept fake runs
    only for `fake_fez`, `fake_kingston` and `fake_marrakesh` (README), so a run made with the
    hub's default cannot be used with them.
  - The `ibm` extra installs about 600 MB, including pandas, matplotlib and plotly, which
    `qiskit-ibm-runtime` 0.50.1 requires.
  - The build environment pins only `build` and `hatchling`; their dependencies are resolved
    anew for each build, so a release of one of them between the rehearsal and the release
    build could change the files. The hash comparison of section 8 detects that.

### Release 0.2.0 second rehearsal (2026-12-26)

The user's decisions on the first rehearsal's findings (2026-12-26): the hub checks for the
`ibm` extra before the first prompt of an action that needs it; "Run workload" suggests
`fake_fez`; the README says that `snapshot ages` needs a stored snapshot and that capturing
one needs an IBM Quantum account; the build environment is pinned with hashes (section 8);
trying `snapshot ages` without an account and a smaller `ibm` extra go to the backlog. The
README quickstart and this ADR's quickstart block already used `fake_fez` and show no run
output, so neither changed. Run by Claude Code, as the first rehearsal; nothing uploaded, no
IBM service called, `~/qivot-release/0.1.0/` not opened.

- **Build.** One build with the pinned environment of section 8, by a script that halts at the
  first failed check (each was tried with a bad input: a short commit ID, an unknown commit,
  a non-empty output directory): a fresh clone of the branch, `6633eb0`
  (`6633eb0de4e7ddf9ce487376c415875f4d8c2920`, tree `1326965b…f679c`) checked out by full ID,
  clean before and after; Homebrew Python 3.13.18 and its bundled pip wheel checked; the
  requirements taken from the block in section 8 of that clone and installed with
  `--require-hashes`; `pip list` exactly the nine pinned packages; `pip check` clean.
  - `qivot-0.2.0-py3-none-any.whl`, 179512 bytes, SHA-256
    `7f4b00de6cb199ac416f99d20b60e41d9e792bebdb90272a95fe4932b07af5b4`
  - `qivot-0.2.0.tar.gz`, 147533 bytes, SHA-256
    `4c2154d6c192bb9d94772bc9b65b9da0df26d5bcadf6da80458c4657060c4bed`
- **Archive test** over those files: 9 tests, all green. `twine check --strict` (twine
  7.0.0): exit 0 for both, no warnings.
- **No IBM calibration data:** the scan of the first rehearsal, repeated on these files: none
  of the 1684 values and 260 timestamps of the fixture's payload, no SQLite content, no
  `backend_version` value of the fixture.
- **Clean-machine test,** steps 1 to 3 and 5 to 7, repeated in full in four sessions (Python
  3.12.16 and 3.13.18, wheel and sdist each), isolated as before. In every session, each of
  the 44 recorded steps exited 0 except the same three as before (core-only `qivot run`: 2
  with the extra message and the store's SHA-256 unchanged; `qivot browse` without a
  terminal: 1; core-only `snapshot ages --workload`: 2 with the extra message). The
  quickstart's counts were the same as in every earlier session; `qivot where`, `qivot
  doctor`, the imports from `site-packages`, `direct_url.json` (the hashes above), the wheel
  pip built from the sdist (`7f4b00de…07af5b4`, the wheel above), the absence of `.pth` files
  and the `hidden`-flag check all gave the results of the first rehearsal. `snapshot ages` for
  a stored run and for a workload file, in a store seeded from the fixture, exited 0, and the
  core-only `--footprint-run` JSON was byte-identical to the `ibm` environment's.
- **The hub, in a pseudo-terminal with real key bytes,** each case a new `qivot` process: in
  both environments the menu opened, Down, Down, Up moved 1/6, 2/6, 3/6, 2/6, and Esc quit. In
  the core-only environment, "Run workload", "Capture snapshot", "Calibration ages" then "A
  new circuit", and "Snapshots", a snapshot, "Export fixture" each showed
  `error: this command needs the ibm extra: pip install 'qivot[ibm]'` with no input prompt
  shown; "Calibration ages" then "A stored run" (first run, first snapshot, as-of
  `2026-10-11T01:12:12Z`) showed the ages report. With the extra, "Run workload" asked for the
  workload file. Every case exited 0 with the terminal attributes restored, the cursor shown
  and no traceback.
- **A store created by 0.1.0,** repeated in full on Python 3.12 and 3.13 with the 0.1.0 wheel
  rebuilt from `d7fe531` (SHA-256 `015b27a0…06847cf8`, the recorded hash): every 0.2.0 command
  exited 0; `doctor` reported runs healthy, schema version 1, 2 runs, and snapshots healthy,
  schema version 2, 1 snapshot; `compare --json` was byte-identical between the versions; the
  store directory held only `qci.db`, with the same SHA-256 before and after; 0.1.0 read back
  a copy written by 0.2.0.
- **For a new user,** of the findings of the first rehearsal: the hub's late extra message and
  its `fake_sherbrooke` default are changed; the account a snapshot needs is stated in the
  README; the README's PyPI install line still cannot run before R1d; the size of the `ibm`
  extra (about 600 MB) is unchanged and in the backlog.

### Release 0.2.0 part 2: release build and TestPyPI (2026-12-26)

As reported by the user on 2026-12-26 and recorded on branch `docs/m2-alerts-design`. This
record was written without opening `~/qivot-release/` and without any network call.

- **Build.** The release files were built from `main` at
  `244cdaed5c3ae215596d26c58fb1feccb7b0f0b2`, whose tree
  (`4bfd00ccd3fc3f4a7fc64e3768310d33544044ab`) equals the tree of the branch tip `2d9e416`
  (checked with `git rev-parse` on 2026-12-26).
  - `qivot-0.2.0-py3-none-any.whl`, SHA-256
    `7f4b00de6cb199ac416f99d20b60e41d9e792bebdb90272a95fe4932b07af5b4`
  - `qivot-0.2.0.tar.gz`, SHA-256
    `4c2154d6c192bb9d94772bc9b65b9da0df26d5bcadf6da80458c4657060c4bed`

  Both equal the second rehearsal's hashes, so its results carry over (section 8).
- **Upload.** The user uploaded both files to TestPyPI on 2026-12-26.
- **Check from TestPyPI.** The user downloaded the wheel from TestPyPI; its SHA-256 equaled
  the recorded one, and it installed in a fresh environment. The sdist was not downloaded
  from TestPyPI and checked.
- **Checks on the release files themselves** (part 2's first criterion in `PLAN.md`), as
  recorded in the part 2 report: the archive test over the two files in
  `~/qivot-release/0.2.0/`, 9 passed; `twine check --strict`, exit 0 for both files, with no
  warnings. (Corrected 2026-12-26: the first version of this entry said these checks were
  not recorded.)

### PyPI upload of 0.2.0 and the D29 decisions (2026-12-28)

As reported by the user on 2026-12-28 and recorded on branch `chore/public-ready`. This record
was written without opening `~/qivot-release/` and without any network call.

- **D29(a), user decision, not an answer from IBM.** D29(a) no longer gates the PyPI release.
  The package is the project's own code and holds no IBM data (the archive test checks it).
- **Upload.** The user uploaded the frozen 0.2.0 files (wheel `7f4b00de…07af5b4`, sdist
  `4c2154d6…060c4bed`, Release 0.2.0 part 2 above) to PyPI on 2026-12-28, after checking both
  hashes and that the name `qivot` was unclaimed, and the package installed in a fresh
  environment.
- **Name check.** `qivot` was unclaimed on PyPI before the upload (checked by the user; the
  time was not reported). Not reported: the TestPyPI project check and a search of PyPI for a
  distribution shipping a top-level `qivot` package. Another software project named Qivot
  exists: `github.com/austinkottke/Qivot`, a C++ database library (reported by the user).
- **Not reported, so R1d stays open** (section 10): the tag on the release commit, the hashes
  PyPI reports for the two files, and the quickstart's offline steps from PyPI with their exit
  codes.
- **D29(c), user decision.** The IBM calibration fixture is removed from the current files and
  replaced by `tests/fixtures/snapshots/synthetic_ibm_fez.json`, made-up values from
  `scripts/generate_synthetic_fixture.py` (ADR 0005, section 5); then the repository may be
  public. Older commits still contain the capture. The user accepts that for now; if IBM
  objects, it is removed from the history.
- **Still open:** D29(b), (d) and (e).

### R1d: name check, tag and PyPI hashes (2026-12-28)

As reported by the user on 2026-12-28 and recorded on branch `feat/m2a-check-calibration`.
This record was written without opening `~/qivot-release/` and without any call to PyPI; the
tag was checked with `git fetch` and `git ls-remote`.

- **Name check.** Just before the upload, PyPI returned 404 for `qivot`. The time of the
  check, the TestPyPI project check and the search for a distribution shipping a top-level
  `qivot` package were not reported, so the name check criterion stays open.
- **Hashes.** PyPI's published SHA-256 hashes for both 0.2.0 files equal the frozen files'
  (wheel `7f4b00de…07af5b4`, sdist `4c2154d6…060c4bed`), as reported by the user and confirmed
  by an outside check.
- **Tag.** `v0.2.0` is an annotated tag (object `767e5d9e914304e22f6ba323d2e7bb1997b53323`)
  pointing to `244cdaed5c3ae215596d26c58fb1feccb7b0f0b2`, the commit the release files were
  built from, and it is on GitHub: `git ls-remote --tags origin` lists `refs/tags/v0.2.0` and
  `refs/tags/v0.2.0^{}` at `244cdae…`, and `git rev-parse 'v0.2.0^{commit}'` after `git fetch
  --tags` gives the same commit.
- **Quickstart from PyPI.** Not reported yet; the criterion stays open.
- **Project URLs.** Adding `[project.urls]` waits for the next version bump (backlog in
  `PLAN.md`).
- **R1** is not marked done while the name check and quickstart criteria are open.

### R1d: further facts (2026-12-28)

As reported by the user on 2026-12-28 and recorded on branch `docs/iqm-adapter-design`,
without any call to PyPI or TestPyPI and without opening `~/qivot-release/`.

- **Quickstart from PyPI, in part.** From the PyPI install, two `fake_fez` runs and one
  comparison each ended with exit code 0. Not reported: `qivot doctor`, `qivot where`, `qivot
  runs`, the comparisons with `--observable` and `--verbose`, and whether `HOME` was a new
  empty directory with `QIVOT_HOME` unset. The criterion asks for the quickstart's offline
  steps with the same exit codes as R1c, so it stays open.
- **Name check, in part.** The TestPyPI project `qivot` is the user's own. A web search that
  day found no other Python package named `qivot`, only the C++ library already recorded.
  Not covered: the time of the PyPI check before the upload, and a search of PyPI for a
  distribution that ships a top-level `qivot` import package under another distribution
  name, which a search for the name `qivot` does not answer. The criterion stays open. As
  the upload is done, a check "immediately before the upload" can no longer be made; closing
  this criterion needs the user's decision to accept the record as it is, or a search for a
  top-level `qivot` package made now and recorded with its time.
- **R1** stays not done.

### R1d: closing facts (2026-12-29)

As reported by the user on 2026-12-28 and recorded on branch `docs/iqm-adapter-design`,
without any call to PyPI or TestPyPI and without opening `~/qivot-release/`. Both checks
below were made outside this repository's sessions.

- **Name check.** At 01:37 UTC on 2026-12-29, PyPI's full index listed 981,453 projects, and
  `qivot` was the only name containing "qivot". Distributions that ship a top-level `qivot`
  module under an unrelated name were not searched exhaustively. The TestPyPI project `qivot`
  is the user's own. The user accepts this record, and the missing time of the check made
  just before the upload, as meeting the name check criterion.
- **Quickstart from PyPI.** At 01:40 UTC on 2026-12-29, on Linux with Python 3.13.18, in a
  fresh environment with an empty `HOME`, `qivot` 0.2.0 installed from PyPI: `qivot doctor`
  (the account check shown as a note), `qivot where`, both `fake_fez` runs, `qivot runs`, and
  the plain, `--observable` and `--verbose` comparisons each exited 0, the same exit codes as
  R1c. Not reported: whether `QIVOT_HOME` was unset.
- **R1d and R1** are done (2026-12-29). R1c's open name check criterion is superseded by
  this record.

### Release 0.3.0 part 1 rehearsal (2026-12-30)

Run by Claude Code on branch `chore/release-0.3.0`, with the process of section 8 and its
pinned build environment. Rehearsal files only, built in a temporary folder outside the
repository: not the release. Nothing was uploaded, tagged or pushed; no IBM or IQM service
was called; `~/.qci-live`, `~/qci-archive` and `~/qivot-release` were not opened. Every
command ran with a new, empty `HOME` and, where a store was used, a temporary `QIVOT_HOME` or
the per-user default inside that `HOME`.

- **Project URLs (decided 2026-12-30 by the user).** 0.3.0 adds `[project.urls]`: the
  website `https://qivot.vercel.app/`, the GitHub repository, the changelog and the issue
  tracker. Section 8's statement that "the metadata has no project URLs" describes R1c;
  the archive test now checks exactly these four `Project-URL` lines.
- **Build.** One build, by a script that halts at the first failed check: a fresh clone of
  the repository with commit `d8343b6` (`d8343b6e1f2d2d128cf5d700aeddb65cee118f81`, tree
  `1e1e764a503b0a956e43809ef18b926c69514629`) checked out by full ID, clean before and after;
  Homebrew Python 3.13.18 and its bundled pip wheel (`47980dce…`) checked; the requirements
  taken from the block in section 8 of that clone and installed with `--require-hashes`;
  `pip list` exactly the nine pinned packages; `pip check` clean.
  - `qivot-0.3.0-py3-none-any.whl`, 228382 bytes, SHA-256
    `6cafe139b5a5d40cc5755bf6e869c80366241cd51622c01ff92b093a366cbdf6`
  - `qivot-0.3.0.tar.gz`, 197979 bytes, SHA-256
    `04c33fdcae1b8f1cdab17f5d5bcab2143057ab20b86882f73d4933aa6a7c4b98`

  The later commits of the branch change no packaged file (only `PLAN.md`, this ADR and
  tests); a rebuild from the branch tip gave the same two hashes (below).
- **Archive test** over those files (`QIVOT_DIST_DIR`): 10 passed, with the new sixth
  condition (the IQM run fixtures' device label and T1 values) and the four project URLs.
  `twine check --strict` (twine 7.0.0): exit 0 for both files.
- **No device data.** Both files hold 202 members: Python modules, `py.typed`, the README,
  the changelog, the license files and the build metadata; no JSON, database, CSV or other
  data file. A separate scan found none of 3709 values from every IBM fake's properties file
  in `qiskit-ibm-runtime` 0.50.1 (each `last_update_date` and T1 value), and none of 88 T1
  and T2 values of the five IQM fakes in `iqm-client` 37.1.1.
- **Clean-machine test from the wheel,** on Python 3.13.18 and 3.12.16, each session in a
  new empty `HOME` with `PYTHONPATH` and `QIVOT_HOME` unset, in a working directory outside
  the repository. Three environments per session share the per-user store, as the README
  says: `ibm` extra, `iqm` extra, core only. The commands were read from the README of the
  built commit and run as written, except that each install line installed the built wheel
  (`'qivot[EXTRA] @ file:///…'`) instead of the PyPI release. Not run: `qivot snapshot
  capture --backend ibm_fez` (an IBM service call) and the Python block that saves an IBM
  account. Both sessions gave the same exit codes:
  - IBM quickstart: `python3 --version`, the venv, the install, `doctor`, `where`, the
    workload, both runs, `runs`, the three comparisons: 0. `doctor` again: 0. `snapshot
    compare-run latest ibm_fez:latest`: 1 (no snapshot of `ibm_fez` stored). The check
    example: `RUN=$(qivot run …)` 0, the file 0, `qivot check checks.toml` 4 ("no snapshot of
    ibm_fez is stored").
  - IQM quickstart: the venv, the install, `doctor` (the iqm extra ok on iqm-client 37.1.1,
    the IQM token line not set), both Garnet runs (with the seed note), `runs` (the IBM runs
    listed too), `compare` (footprint and hardware unchanged, values labeled simulator model
    inputs): 0. `qivot run bell.py --backend fake_fez` there: 2, naming the five IQM names
    and the separate `ibm` environment. `qivot check checks.toml`: 4.
  - Core only: `doctor`, `where`, `runs`, `show latest`, an IBM and an IQM `compare`: 0;
    `qivot check checks.toml`: 4; `qivot run` on `fake_fez` and on `iqm_fake_garnet`, and
    `snapshot ages --workload`: 2, each naming the extra it needs.
  - `qivot where` named a path under the temporary `HOME`; no traceback; nothing was written
    in the working directory but the workload, the check file and the environments.
- **Upgrade from 0.2.0.** The 0.2.0 wheel was downloaded from PyPI (SHA-256 `7f4b00de…07af5b4`,
  the recorded hash) and installed with the `ibm` extra in a fresh environment. It created a
  store with six runs: two Bell runs, a circuit with classical bits and no measurement (which
  0.2.0 stores with counts `{"c": {"00": 1000}}`), a circuit without classical bits, a run on
  an unknown backend (failed), and a `measure_2` circuit on `fake_kingston` (failed at
  execute: Aer does not know `measure_2`). 0.2.0 and 0.3.0 then read it with `doctor`,
  `runs`, `show` and `show --json` of every run, and `compare` (text, `--json`, `--verbose`)
  of five pairs. Every command gave the same exit code in both versions, and 29 of the 30
  outputs were byte-identical; `doctor` differs only in the version and the new `iqm extra`
  note. The run 0.2.0 stored with counts for a circuit without measurement reads unchanged:
  stored runs are never rewritten. The store's SHA-256 was the same before and after.
- **0.2.0 reading a store written by 0.3.0.** 0.3.0 added, to a copy of that store, IBM runs
  (Bell, no measurement, no classical bits, `measure_2`) and IQM runs (two Garnet, one
  Deneb, one Garnet without measurement). 0.2.0 read it: every command exited 0, every `show
  --json` equaled 0.3.0's, and the store bytes were unchanged. It differs where expected:
  `show` of a run under the no-measurement rule lacks the note line; it compares IQM pairs
  by Qiskit index and reports no hardware ("no calibration reader for provider
  'qiskit_iqm'"); and for a pair of an IBM and an IQM run it reports the footprint as
  `changed`, where 0.3.0 reports `not_comparable` (different devices).
- **For a new user.** The IQM install pulls `iqm-client` 37 with Qiskit 2.1 into its own
  environment. Asking for both extras in one environment (`pip install --dry-run
  'qivot[ibm,iqm] @ file:///…'`, checked 2026-12-30) stops with "Cannot install
  iqm-client[qiskit]==37.1.1 and qivot[ibm,iqm]==0.3.0 because these package versions have
  conflicting dependencies" (`ResolutionImpossible`, exit 1); the README says so first. The README's PyPI install lines install 0.2.0 until
  0.3.0 is uploaded.

### Release 0.3.0 part 2: release build (2026-12-31)

Run by Claude Code on 2026-12-31 from about 01:03 UTC (2026-12-30 in Toronto), after the user
merged part 1 into `main`, with the process of section 8
and its pinned build environment. Nothing was uploaded, tagged or pushed in this part.

- **Commit.** A fresh clone from GitHub, in a temporary folder, with `origin/main` checked
  out by full ID: `7b4e9417adb134cf2b7c5dc1402a994567076bd9`, tree
  `f85297e24ee9532a13e6548c4db99dfe390b312b`, identical to the release branch's tip (no
  difference at all, `site/` included). No MCP code was present. The merge was a rebase
  merge, so the branch's commits have new IDs on `main`; the rehearsal above names the branch
  commit `d8343b6`, which is not on `main`. The later commits of the branch (a test and these
  records) change no file in either archive.
- **Build.** Once, with the pinned environment (Homebrew Python 3.13.18, the bundled pip
  wheel checked by hash, the build requirements installed with `--require-hashes`, exactly
  the nine pinned packages, `pip check` clean), into a new, empty release folder.
- **Files.** `qivot-0.3.0-py3-none-any.whl`, 228382 bytes, SHA-256
  `6cafe139b5a5d40cc5755bf6e869c80366241cd51622c01ff92b093a366cbdf6`;
  `qivot-0.3.0.tar.gz`, 197979 bytes, SHA-256
  `04c33fdcae1b8f1cdab17f5d5bcab2143057ab20b86882f73d4933aa6a7c4b98`. Both equal the
  rehearsal's, so the rehearsal's clean-machine, upgrade and mixed-store results hold for
  these files without a repeat.
- **Checks on these exact files.** The archive test (`QIVOT_DIST_DIR`, temporary `HOME`): 10
  passed. `twine check --strict`: passed for both files.

### PyPI upload of 0.3.0 and the outside check (2026-12-31)

As reported by the user on 2026-12-31. This record was written without opening
`~/qivot-release/` and without any call to PyPI.

- **TestPyPI skipped (user decision).** 0.3.0 was not uploaded to TestPyPI: it was needed to
  prove the upload process, which 0.2.0 did.
- **Upload.** The user uploaded the two files of part 2 to PyPI on 2026-12-31 at 01:59 UTC
  (2026-12-30 in Toronto). The changelog date stays 2026-12-30 (user decision).
- **Tag.** `v0.3.0` is on the release commit `7b4e9417adb134cf2b7c5dc1402a994567076bd9`.
- **Outside check** (2026-12-31 from 02:01 UTC, Linux, Python 3.13). PyPI's hashes equal the
  release files'. Fresh installs of core, `ibm` and `iqm` worked; runs and comparisons for
  both providers exited 0; all three environments read one store.
- **Not changed:** the changelog says nothing about 0.2.0 reading a store with mixed pairs
  (user decision, 2026-12-30).
- **Backlog.** `test_build_writes_nothing_in_the_working_tree` failed the first time a new
  environment inside the repository ran it: Python wrote `__pycache__` files into that
  environment (seen by an outside check). Fixed after the release on branch
  `docs/iqm-access-result` (2026-12-31): the test ignores bytecode caches inside a virtual
  environment and still reports any other new file.

### Release 0.4.0 part 1 rehearsal (2027-01-01)

Run by Claude Code on branch `chore/release-0.4.0`, with the process of section 8 and its
pinned build environment, on macOS 26.7.3 (arm64). Rehearsal files only, built in a temporary
folder outside the repository: not the release. Nothing was uploaded, tagged, pushed or
merged; no IBM or IQM service was called; no token was handled; `~/.qci-live`,
`~/qci-archive`, `~/qivot-release` and `~/qivot-live-iqm` were not opened. Every session ran
with a new, empty `HOME`, `PYTHONPATH` unset, and a temporary store. Downloads: dependencies
and the published 0.2.0 and 0.3.0 wheels, from PyPI only.

- **Build, twice.** A script that halts at the first failed check: a fresh clone of the
  repository with the commit checked out by full ID, clean before and after the build;
  Homebrew Python 3.13.18 and its bundled pip wheel (`47980dce…`) checked; the requirements
  taken from the block in section 8 of that clone and installed with `--require-hashes`;
  `pip list` exactly the nine pinned packages; `pip check` clean. Run twice, each time from
  its own new clone and build environment, from commit
  `5fadcabf4a496f26ca8cce9ff2f1d68400889c13` (tree
  `2e755b7dfadd0f56405c0588b1ed7aee1a65915a`). The two builds are byte-identical.
  **Superseded 2027-01-01** by the rebuild after the `doctor` wording fix (below): these two
  files are not the release candidates.
  - `qivot-0.4.0-py3-none-any.whl`, 273988 bytes, SHA-256
    `89829c1fd73817979db9c98db2f365b12f2135e0819e80944218835a798fa7dc`
  - `qivot-0.4.0.tar.gz`, 240780 bytes, SHA-256
    `5bb3f3be66d1349a738bd9249e1a43018e55b80dc139492ab92951e2dcf4ae8f`

  An earlier pair of builds, from `7f9489b`, was also identical to each other; it was
  superseded when the README's live IQM example changed (below). The later commits of the
  branch change no packaged file (a test, `PLAN.md` and this ADR); a third build, from
  `a37bbe0`, gave the same two hashes.
- **Contents.** The wheel holds 113 members and the sdist 115: Python modules, `py.typed`,
  the README, the changelog, the license files, `AUTHORS`, `pyproject.toml`, the build
  metadata and, in the sdist, the `.gitignore` hatchling always adds (section 1). No JSON,
  database, CSV, bytecode or `.DS_Store`. A search for local paths (`/Users/`, `/private/`,
  `/tmp/`, `/var/folders`, `/home/`), the user's account and host names, e-mail addresses,
  the private folders named above, and token and key patterns (JWT, `sk-`, `ghp_`, AWS keys,
  private-key headers) found only `.qci-live/`, a folder name in `.gitignore`. The words
  "token" and "secret" occur only as code identifiers and messages. The manifest's
  `Summary` is the new description; the four project URLs are unchanged.
- **No device data.** None of 4374 distinctive values from every IBM fake's properties file in
  `qiskit-ibm-runtime` 0.50.1 (each `last_update_date`, T1 value and T1 date), and none of 88
  T1 and T2 values of the five IQM fakes in `iqm-client` 37.1.1 (176 spellings, matched at
  digit boundaries), occurs in either file. Of 521 distinctive values of the made-up IQM
  quality-metric sets, only `quality-metric-set`, the set type the reader checks in code,
  occurs. Nothing from a live IQM set exists on the branch to be found.
- **Archive test** over those files (`QIVOT_DIST_DIR`): 11 passed. `twine check --strict`
  (twine 7.0.0): passed for both files.
- **Clean-machine test from the wheel,** on Python 3.13.18 and 3.12.16, each session in a
  cleared environment (`env -i`) with a new empty `HOME`, `python3` resolving to Homebrew's
  interpreter of that version, in a working directory outside the repository, under `zsh
  -f`. The commands were taken from the README of the built commit by a script and run as
  written, in README order, except that each install line installed the built wheel
  (`'qivot[EXTRA] @ file:///…'`, dependencies from PyPI only). Not run: `qivot snapshot
  capture --backend ibm_fez` (an IBM service call) and the Python block that saves an IBM
  account. Context steps the README states in words were run: `deactivate` before the IQM
  quickstart, and the IBM environment for the check example. Both sessions gave the same
  exit codes:
  - IBM quickstart: `python3 --version`, the venv, the install, `doctor`, `where` (a path
    under the temporary `HOME`), the workload, both runs, `runs`, the three comparisons: 0.
    `doctor` again: 0. `snapshot compare-run latest ibm_fez:latest`: 1 (no snapshot of
    `ibm_fez` stored).
  - IQM quickstart: the venv, the install, `doctor` (iqm-client 37.1.1; the IQM token line
    "not set; only qivot snapshot capture --provider iqm needs one"), both Garnet runs (with
    the seed note), `runs`, `compare`: 0. The IBM-IQM comparison `qivot compare
    fake_fez:latest iqm_fake_garnet:latest`: 0, `qci.compare.v4`, result distribution
    compared, physical footprint and hardware `not_comparable`.
  - Live IQM example, with no token variable set: `QIVOT_HOME="$HOME/qivot-iqm-live" qivot
    snapshot capture --provider iqm --backend garnet`: 2, "neither IQM_TOKEN nor
    IQM_TOKENS_FILE is set … Nothing was read."; `QIVOT_HOME=… qivot snapshots --backend
    garnet`: 0, "No snapshots recorded yet.".
  - The check example: `RUN=$(qivot run …)` 0, the file 0, `qivot check checks.toml` 4 ("no
    snapshot of ibm_fez is stored").
  - Core only (wheel): `doctor`, `where`, `runs`, `show latest`, an IBM, an IQM and an
    IBM-IQM `compare`: 0; `check checks.toml`: 4; `run` on `fake_fez` and on
    `iqm_fake_garnet`, `snapshot ages --workload` and `snapshot capture --provider iqm`: 2,
    each naming the extra it needs. Core only from the sdist: install, `doctor`, `runs` and
    the IBM-IQM `compare`: 0.
- **One store, three environments.** In each session, the `ibm`, `iqm` and core-only
  environments compared an IBM pair, an IQM pair and the IBM-IQM pair with `--json`: each
  JSON equal across the three environments, apart from the numpy version the sampling floor
  records (`rng`), with one `comparison_id` per pair. The IBM-IQM pair used
  `qci.compare.v4`, the IBM pair `qci.compare.v3`.
- **Live IQM capture without a token.** With `IQM_TOKEN` and `IQM_TOKENS_FILE` unset (checked
  by name only) and `QIVOT_HOME` a new folder under the temporary `HOME`: run inside Python
  with an audit hook for `socket.*`, `http.client.*` and `urllib.*` events, the command exited
  2 with the message above and raised no such event; run under `sandbox-exec` with all
  network access denied, it gave the same message and exit 2. Afterwards the live folder did
  not exist, and the default store's SHA-256 was unchanged. It was never tried with a token.
- **Made-up IQM sets.** `scripts/store_made_up_iqm_sets.py` from the build's clone, run with
  the installed `iqm` environment, stored the four made-up sets and the two committed Garnet
  runs in a temporary store. `snapshots`, `snapshot show` (a set and the invalid set, text
  and `--json`), `snapshot compare` with `--allow-footprint-backend-mismatch` (text and
  `--json`) and `snapshot ages` with a fixed `--as-of` (text and `--json`) exited 0;
  `check` with a `calibration_value` and a `calibration_age` check on `t1_time` exited 3
  (the value check met, the age check not evaluated: IQM gives only a minimum age). All ten
  outputs were byte-identical in the `ibm`, `iqm` and core-only environments.
- **Upgrade from 0.2.0 and 0.3.0.** The published wheels were downloaded from PyPI and their
  hashes equal the recorded ones (0.2.0 `7f4b00de…07af5b4`, 0.3.0 `6cafe139…a366cbdf6`).
  0.2.0 (`ibm` extra) made a store with six runs (two Bell runs, a circuit with classical
  bits and no measurement, one without classical bits, a run on an unknown backend, which
  failed, and a 3-qubit GHZ circuit on `fake_kingston`) and the committed synthetic `ibm_fez`
  snapshot. 0.3.0 (`ibm` and `iqm` extras) made a store with ten runs (the same IBM circuits
  but the failed one; two Garnet Bell runs, a Deneb Bell run, a Garnet circuit without
  measurement and a Garnet GHZ circuit) and the same snapshot. Each store was read by its
  own version and by 0.4.0 from the built wheel (`ibm` and `iqm`), on copies: `runs`,
  `snapshots`, `show` and `show --json` of every run, `compare` (text, `--json`,
  `--verbose`) of every consecutive pair and of a Bell run against every other run, `snapshot
  show`, `snapshot ages`, `snapshot compare`, `snapshot compare-run` and `check` (text and
  `--json`). Every store's SHA-256 was the same before and after every read.
  - 0.2.0 store: 96 of 102 outputs identical between 0.2.0 and 0.4.0. Every run record, every
    comparison JSON and ID, and every snapshot output is unchanged. The differences: one pair's
    summary (text and `--verbose`) now says "within the sampling floor" with the percentage,
    and `check`, which 0.2.0 does not have (exit 2 there; 0.4.0 exit 3).
  - 0.3.0 store: 167 of 214 outputs identical between 0.3.0 and 0.4.0, the same in both
    environments, with the same exit codes. Every run record and every snapshot, ages,
    compare-run and check output is unchanged. All 14 comparisons of two runs of one provider
    give byte-identical JSON, so the same comparison IDs. The 11 JSON differences are all
    IBM-IQM pairs, now compared under `qci.compare.v4` (new ID; result distribution compared
    instead of `not_comparable`). The text differences are the documented ones: the
    within/above-the-floor summary, the count of unavailable parameters in summaries, and
    the IBM-IQM notes and limitations.
  - The 0.4.0 `ibm` and `iqm` environments gave byte-identical outputs on both stores.
- **0.3.0 and 0.2.0 reading a store written by 0.4.0.** 0.4.0 from the wheel made a store with
  the same IBM and IQM runs as above, the synthetic `ibm_fez` snapshot, and the four made-up
  IQM sets with the two Garnet runs of the script. 0.3.0 (both environments) and 0.2.0 read
  it with the 153 commands above. No command failed with an error, and the store was
  unchanged. 0.3.0: every command exited as 0.4.0 did except the IQM `check` (4 instead of
  3, both checks "could not be evaluated": "no footprint age support for provider
  'qiskit_iqm'"); `snapshot show` of an IQM snapshot lacks the quality-metric set's lines;
  `snapshot compare` of two IQM snapshots is `unavailable` ("no snapshot comparison support
  for provider 'qiskit_iqm'") and `snapshot ages` `unavailable` ("no footprint age support
  …"); IBM-IQM pairs keep `qci.compare.v3`, with the result distribution `not_comparable`
  ("providers differ … bit-order convention unverified"); summaries lack the new wording.
  Same-provider comparison JSON equals 0.4.0's. 0.2.0: the same, and in addition it has no
  `check` (exit 2), compares IQM pairs by Qiskit index (as recorded for 0.3.0), and omits
  the no-measurement note in `show`. The changelog's 0.4.0 entry states these limits.
- **Findings.** (1) The README's live IQM example first exported `QIVOT_HOME`, so a reader
  who continued in the same terminal to the check example would have used the live store;
  it now sets `QIVOT_HOME` on each command (commit `5fadcab`, before the recorded build).
  (2) The editable installs of the two development environments kept the metadata of
  `0.4.0.dev0` after the version change, so `qivot doctor` reported a stale install and
  `test_no_account_file_is_never_created` failed; reinstalling the editable package (no
  dependency change) fixed both. (3) `qivot doctor` in an environment with only the `iqm`
  extra says the `ibm` extra is needed by "qivot snapshot capture", although `snapshot
  capture --provider iqm` is not; reported to the user, then fixed with the user's approval
  (below). (4) `qivot run` leaves a
  `__pycache__` folder beside the workload file, because Python writes bytecode when it
  imports the workload; 0.3.0 does the same (checked), so the 0.3.0 record's "nothing was
  written in the working directory but the workload…" was not exact.

### Release 0.4.0 part 1: rebuild after the doctor wording fix (2027-01-01)

The user approved fixing finding 3 above (answers of 2027-01-01: the changelog date stays
2027-01-01; the website's "shared standard" step is listed as a future idea). Same rules: no
service call, token, upload, tag, push or merge.

- **The fix (commit `a364a12`).** Text only, in `qivot doctor`: the `ibm` extra note now names
  "qivot snapshot capture for IBM (--provider iqm needs the iqm extra instead)", and the
  missing-account note says "qivot snapshot capture and backfill for IBM need an account saved
  with QiskitRuntimeService.save_account (IQM uses no saved account)". Outcomes and exit
  codes are unchanged. `tests/test_doctor.py` and `tests/iqm/test_iqm_environment.py` check
  both texts; the changelog's 0.4.0 entry says so.
- **Build, twice,** with the same script and pinned environment, each from its own fresh clone
  of commit `a364a1207d90faf09f301dcedad9f315a1f20fdf` (tree
  `5947ed937c6c8782740be7095eda3995b2fbe6e9`). The two builds are byte-identical:
  - `qivot-0.4.0-py3-none-any.whl`, 274024 bytes, SHA-256
    `e60439c7fb5b4b071adedd63a21cf054ae519785c397304367be905e4fcbd6a8`
  - `qivot-0.4.0.tar.gz`, 240936 bytes, SHA-256
    `94415ea2fe06f269ae8891f84ba2a23a9a77cb7ce927fc1a822e3bfea8f68991`

  These replace the hashes of the rehearsal above (wheel `89829c1f…a798fa7dc`, sdist
  `5bb3f3be…ae8f`), which are superseded.
- **Checks on these files.** Archive test (`QIVOT_DIST_DIR`): 11 passed. `twine check
  --strict`: passed for both. 113 and 115 members, the same kinds as above; the same scans
  found the same results: only `.qci-live/` in `.gitignore`; none of the 4374 IBM and 88 IQM
  fake values; of the made-up IQM sets only the set-type name `quality-metric-set` in code.
- **Clean installs,** on Python 3.13.18 and 3.12.16, each in a cleared environment with a new
  empty `HOME` and the per-user default store inside it, outside the repository: core, `ibm`
  and `iqm` from the wheel, `qivot doctor` in each, `qivot run bell.py --backend fake_fez
  --seed 7` in the `ibm` environment, `qivot run bell.py --backend iqm_fake_garnet --seed 7`
  in the `iqm` environment, and `qivot compare fake_fez:latest iqm_fake_garnet:latest` (text
  and `--json`) in all three. Every command exited 0. `doctor` showed the new texts (the `ibm`
  extra note in the `iqm` and core environments, the account note in the `ibm` environment).
  The comparison used `qci.compare.v4`; its JSON was equal in the three environments apart
  from the recorded numpy version, with one `comparison_id` per session.
- **Not repeated:** the README command run, the made-up IQM sets, the capture without a token,
  the upgrade from 0.2.0 and 0.3.0, and 0.3.0 and 0.2.0 reading a 0.4.0 store. The fix
  changes no store, record, comparison or capture code, only two `doctor` texts and the
  changelog, so their results above hold for these files.

### Release 0.4.0 part 2: release build (2027-01-01)

Run by Claude Code on 2027-01-01, after the user merged part 1 into `main` and approved part 2
(the release build only; the user uploads and tags), with the process of section 8 and its
pinned build environment. Nothing was uploaded, tagged or pushed in this part; no IBM or IQM
service was called; `~/qivot-release` was not opened.

- **Commit.** A fresh clone from GitHub (`https://github.com/THAKKAR82/qivot.git`), in a
  temporary folder, with `main` checked out by full ID:
  `ab9a237356f206fecaeda270130b722b9cbe98eb`, tree
  `a70198bd036b34d658c3e59f4ba065dfb1b31628`, identical to the tree of the release branch's
  tip (`b08b363`) that the rebuild above used for its third build. Clean before and after the
  build. The merge was a rebase merge, so the branch's commits have new IDs on `main`
  (`a364a12` is `c57623b`).
- **Build.** Once, with the pinned environment (Homebrew Python 3.13.18, the bundled pip wheel
  checked by hash, the build requirements from section 8 of that clone installed with
  `--require-hashes`, exactly the nine pinned packages, `pip check` clean), into the new,
  empty folder `~/qivot-release-0.4.0`, which afterwards holds only the two files.
- **Files.** `qivot-0.4.0-py3-none-any.whl`, 274024 bytes, SHA-256
  `e60439c7fb5b4b071adedd63a21cf054ae519785c397304367be905e4fcbd6a8`;
  `qivot-0.4.0.tar.gz`, 240936 bytes, SHA-256
  `94415ea2fe06f269ae8891f84ba2a23a9a77cb7ce927fc1a822e3bfea8f68991`. Both equal the
  rebuild's (above), so its clean-install results, and the rehearsal's results it carried
  over, hold for these files without a repeat.
- **Checks on these exact files.** The archive test (`QIVOT_DIST_DIR=~/qivot-release-0.4.0`,
  temporary `HOME`): 11 passed. `twine check --strict` (twine 7.0.0): passed for both files.
- **Live IQM capture ships before IQM answers (user decision, 2027-01-01).** 0.4.0 includes
  `qivot snapshot capture --provider iqm`, although IQM has not answered the user's question
  on its terms (ADR 0014, section i, which stays open). The rule on live IQM data is unchanged
  (ADR 0014, "Decision of 2027-01-01").

### PyPI upload of 0.4.0 and the outside check (2027-01-01)

As reported by the user on 2027-01-01, with two facts checked by Claude Code: the tag in the
local repository, and PyPI's public JSON page for the release
(`https://pypi.org/pypi/qivot/0.4.0/json`), the only network service used for this record.
`~/qivot-release` was not opened.

- **TestPyPI skipped,** as for 0.3.0: the upload process was proved by 0.2.0.
- **Upload.** The user uploaded the two files of part 2 to PyPI. PyPI's page gives the upload
  times 2027-01-01T21:05:51Z (wheel) and 21:05:52Z (sdist), 16:05 in Toronto; neither file is
  yanked. PyPI's SHA-256 and sizes equal the release files': wheel 274024 bytes
  `e60439c7fb5b4b071adedd63a21cf054ae519785c397304367be905e4fcbd6a8`, sdist 240936 bytes
  `94415ea2fe06f269ae8891f84ba2a23a9a77cb7ce927fc1a822e3bfea8f68991`. The changelog date
  stays 2027-01-01.
- **Tag.** `v0.4.0` is an annotated, unsigned tag on the release commit
  `ab9a237356f206fecaeda270130b722b9cbe98eb`, tagged 2027-01-01 16:06:20 -0500 (checked in the
  local repository: object type `tag`, no signature).
- **Outside check** (2027-01-01, Linux, Python 3.12). Both files downloaded from PyPI have the
  recorded hashes. Fresh installs of core, `ibm` and `iqm` from PyPI passed `qivot doctor`.
  One `fake_fez` run and one `iqm_fake_garnet` run succeeded, and all three environments
  compared them with exit 0 and the same result-distribution line. `qivot snapshot capture
  --provider iqm` with no token exited 2 and read nothing.
- **After the release,** `main` is `0.5.0.dev0`; the README keeps naming 0.4.0, the released
  version.

## Consequences

- **Good:** a user installs with one command, can read and compare records without the
  provider SDKs, has one store per user, selects records without pasting IDs, and sees a
  short summary first. The archive test keeps IBM data out of both packages mechanically.
- **Good:** no record, store schema, comparison rule or JSON output changes. Existing stores
  open unchanged.
- **Cost:** a changed default store location. Users with `./.qci` stores must set
  `QCI_HOME`; the note tells them how. `CLAUDE.md`, `AGENTS.md`, `README.md`,
  `docs/architecture.md` and `docs/data-model.md` describe `./.qci` today and change in R1b.
- **Cost:** the `qiskit-ibm-runtime` upper bound means a reviewed step for each new minor
  version.
- **Cost:** the sdist carries no tests.
- **Risk:** the import name `qci` is shared with any other distribution that ships a
  top-level `qci` package; R1c checks PyPI for such a distribution and for the availability
  of the name `bloq-qci` before the TestPyPI upload.
