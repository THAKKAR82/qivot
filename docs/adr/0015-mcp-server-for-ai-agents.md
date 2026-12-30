# ADR 0015: An MCP server for AI agents

- **Status:** Accepted
- **Date:** 2026-12-30 (proposed); 2026-12-30 (accepted with the user's decisions; see
  "Acceptance of 2026-12-30" at the end, which takes precedence over any earlier wording it
  contradicts)
- **Milestone:** MCP-design (`PLAN.md`), branch `docs/mcp-server-design`. Documentation only:
  no code, extra or dependency is added by this ADR.

## Plain-English summary

Researchers now give much of their work to AI agents (Claude Code, Cursor, Codex and others).
"Why did my quantum result change?" is the kind of question that a person gives to an agent.
Today an agent can use Qivot only by running its commands in a shell and parsing their output.

This ADR plans `qivot mcp`: a server that speaks the Model Context Protocol (MCP), so an agent
can call Qivot directly. The agent gets Qivot's records and comparisons as structured data,
with the same evidence labels and limitations as `--json`.

The design has three levels. This ADR decides the first two and only outlines the third.

1. **Read (on by default).** The agent lists, shows and compares runs and snapshots, reads
   calibration ages and evaluates checks. Nothing runs, nothing is stored and the network is
   not used.
2. **Act locally (off by default).** If the user starts the server with an explicit flag, the
   agent can also record runs on local simulators, compile a workload for pre-flight, and
   capture a live calibration snapshot. Each of these runs the user's Python file or uses the
   network and the user's IBM account, so each has its own flag.
3. **Run on real hardware (not in this ADR).** An agent that submits jobs to a quantum
   computer reverses a stated rule of Qivot ("it does not run on quantum hardware"), spends
   money and queue time, and touches the provider terms that D29 still waits on. Section g
   lists what a later ADR must decide first.

Qivot's own rules travel with the tools: the tool descriptions tell the agent not to present a
correlation as a cause, not to call a change better or worse, and to read the sampling floor
before it discusses any result difference.

## a. Context

- Every comparison and record is already available as JSON (`show --json`, `compare --json`,
  the `snapshot` commands with `--json`, `check --json`). The JSON carries an `EvidenceKind`
  on every metric and a `limitations` list on every comparison (CLAUDE.md rules 5 and 8).
- MCP is an open protocol from Anthropic. Claude Code, Cursor and other agents connect to an
  MCP server as a local process over standard input and output (stdio).
- The reference implementation for Python is the `mcp` package. On 2026-12-30 PyPI listed
  `mcp` 2.4.1 (MIT license, Python 3.11 or later, `pydantic>=2.12` below Python 3.15). Its
  dependencies include an HTTP stack (starlette, uvicorn, sse-starlette, httpx2) and
  opentelemetry-api. **[PyPI metadata, read 2026-12-30; not installed yet]**
- `pydantic>=2.12` fits the core (`pydantic>=2.12,<3`), the `ibm` extra (which needs
  2.13 or later) and the `iqm` extra (which needs below 2.13). Whether the `mcp` package
  installs in the same environment as each extra must be tested in MCP-1 (criterion below).

## b. Decision

### b1. Command and packaging

- A new command, `qivot mcp`, starts a server on stdio. It opens no network port.
- A new optional extra, `mcp`, holds the `mcp` package, with an upper bound on the major
  version, as for `qiskit-ibm-runtime` (ADR 0009, section 2). The core install stays without
  it. Without the extra, `qivot mcp` exits with code 2 and prints the install command, as the
  provider commands do.
- Install and connect:

  ```bash
  python -m pip install "qivot[ibm,mcp]"
  claude mcp add qivot -- qivot mcp
  ```

- A new command and a new extra change the command surface, so the release that ships them is
  a minor version (ADR 0009, section 8): 0.3.0, the version on `main` already.

### b2. Where the code goes

- A new module, `qivot/mcp/`, is the only place that imports `mcp`.
  `tests/test_architecture.py` gains a rule: `qivot.domain`, `qivot.core` and
  `qivot.services` never import `mcp` (CLAUDE.md rule 1 applies to protocol SDKs the same way
  as to provider SDKs).
- The tools call the existing services and repositories in the same process, not the `qivot`
  command in a subprocess. They use the same selector resolution (ADR 0009, section 5) and
  the same error messages as the CLI.
- Each tool returns the same JSON as the matching `--json` option, made by the same
  `model_dump_json` call. There is no second JSON shape to keep in step.

### b3. Level 1: read tools (on by default)

| Tool | Same as | Inputs |
|---|---|---|
| `list_runs` | `qivot runs` | `limit` |
| `show_run` | `qivot show --json` | `run` (selector) |
| `compare_runs` | `qivot compare --json` | `baseline`, `candidate`, `observables` (list of `NAME=BITS,...`) |
| `list_snapshots` | `qivot snapshots` | `backend`, `limit` |
| `show_snapshot` | `qivot snapshot show --json` | `snapshot` |
| `compare_snapshots` | `qivot snapshot compare --json` | `baseline`, `candidate`, `footprint_run`, `allow_footprint_backend_mismatch` |
| `compare_run_with_snapshot` | `qivot snapshot compare-run --json` | `run`, `snapshot` |
| `calibration_ages` | `qivot snapshot ages --footprint-run --json` | `snapshot`, `footprint_run`, `as_of`, `history_days` |
| `evaluate_checks` | `qivot check --json` | `file`, `as_of` |
| `store_location` | `qivot where` | none |

- `list_runs` and `list_snapshots` return a JSON list of the same fields as the text tables.
  This is new JSON, so it is specified in MCP-1 and frozen by golden tests.
- Read tools open the store read-only (`mode=ro`), as the read commands do, and never create
  it.
- `evaluate_checks` reads a TOML file that the agent names. It reads the file only; it does
  not run it.

### b4. Level 2: local actions (off by default)

| Tool | Same as | Enabled by |
|---|---|---|
| `record_run` | `qivot run` (local simulators only) | `qivot mcp --allow-run` |
| `preflight` | `qivot snapshot ages --workload --json` | `qivot mcp --allow-run` |
| `capture_snapshot` | `qivot snapshot capture` | `qivot mcp --allow-network` |

- `record_run` and `preflight` import the workload file as ordinary Python. That runs the
  file's code on the user's computer, so they need `--allow-run`.
- `capture_snapshot` uses the network and the user's saved IBM account, so it needs
  `--allow-network`. It uses only accounts saved with `QiskitRuntimeService.save_account`
  and never takes a token as a tool input (CLAUDE.md, store and credentials rules).
- If a flag is off, the server does not list the tool at all. The agent then cannot call it,
  and it cannot claim that it can.
- `snapshot backfill` (many network requests) and `snapshot export` (writes a fixture) have no
  tool. They stay CLI-only.

### b5. Qivot's rules in the tool descriptions

Each tool description is part of what the agent reads before it calls the tool. The comparison
tools carry these sentences, word for word, and a test asserts that they are present:

- "This result reports differences. It does not report causes. Do not present a correlation
  as a cause."
- "Do not describe a change as better, worse, a regression or an improvement."
- "Before you discuss a result difference, read distribution.sampling_floor. If it is null,
  read distribution.sampling_floor_unavailable_reason."
- "State the entries in limitations that apply to your answer."

The server also sends a short instruction text at connection time (MCP server
`instructions`) with the same rules and a one-paragraph description of Qivot.

### b6. Errors

- A selector that matches nothing or more than one ID, a missing extra or a store error
  returns an MCP tool error (`isError`) with the CLI's message. The server keeps running.
- A run that stops with an error after its workload loaded is recorded, as in the CLI, and
  `record_run` returns its run ID and the error.

### b7. Tests

All tests stay offline (CLAUDE.md rule 6):

- The `mcp` package's in-memory client calls each tool against a temporary store filled from
  the committed run and snapshot fixtures.
- For each read tool, the tool's JSON equals the matching command's `--json` output, byte for
  byte, on the same store.
- With no flag, the action tools are not listed. With each flag, only its tools are listed.
- The rule sentences of section b5 are present in the tool descriptions.
- The architecture test rejects an `mcp` import outside `qivot/mcp/`.

## c. Options considered

1. **An agent skill file only (a Markdown file that teaches an agent the CLI).** Cheap, but
   the agent still runs shell commands and parses text, and nothing enforces the rules.
   Rejected by the user on 2026-12-30 in favor of MCP.
2. **MCP server, calling the CLI in a subprocess.** Simple, but it starts Python for each call
   and parses stdout. Rejected for b2's in-process design.
3. **MCP server, in process (this ADR).**
4. **An HTTP API.** Needs a network listener, authentication and a hosted service. Out of
   scope (CLAUDE.md rule 7: no web UI, auth or cloud infrastructure).

## d. What this does not change

- The domain, the store schema, the comparison policy (`qivot.compare.v3`) and every CLI
  command stay the same.
- No telemetry: the server sends nothing anywhere. Only `capture_snapshot`, when enabled,
  uses the network, exactly as `qivot snapshot capture` does.

## e. Questions for the user (with recommendations)

1. **Order.** Where does MCP-1 go relative to IQM-1b and M2b? Recommendation: after IQM-1b,
   because the read tools must then show IQM runs by name, and before M2b.
2. **Tool names.** Plain names (`compare_runs`) or a prefix (`qivot_compare_runs`)?
   Recommendation: plain names. MCP clients already group tools by server.
3. **Pre-flight as an action.** `preflight` only compiles, but it imports the workload, which
   runs the file's code. Recommendation: keep it behind `--allow-run`.
4. **List JSON.** `list_runs` and `list_snapshots` need a JSON shape that the CLI does not
   have. Recommendation: also add `--json` to `qivot runs` and `qivot snapshots` in MCP-1, so
   the two stay the same.
5. **Transport.** stdio only, or also Streamable HTTP for remote agents? Recommendation: stdio
   only in this ADR.

## f. Build plan

- **MCP-1:** the `mcp` extra, `qivot mcp`, the level 1 read tools, `--json` for `runs` and
  `snapshots` (if decision 4 is yes), the tests of b7, a docs page and README section.
- **MCP-2:** the level 2 action tools behind `--allow-run` and `--allow-network`, with tests.
- **MCP-3 (not planned):** see section g.

## g. Level 3, running on real hardware: what a later ADR must decide

- Whether Qivot submits jobs at all. This reverses the rule "it does not run on quantum
  hardware" in the README and needs the user's explicit decision.
- The provider terms: D29 and IBM's written answer, and the same for IQM (ADR 0014,
  section i).
- A spending limit per server session (shots, jobs or provider credits), set by the user and
  checked before every submission.
- A confirmation for every job, through MCP elicitation, that names the device, the shots
  and the estimated cost, and that the agent cannot answer for the user.
- A record for every submitted job, with the provider job ID, in the same immutable store.

## Acceptance of 2026-12-30

The user accepted this ADR on 2026-12-30 with these decisions:

1. **Order (e1):** MCP is a separate feature. It does not wait on IQM-1b or M2b, and they do
   not wait on it.
2. **Tool names (e2):** plain names, as recommended.
3. **Pre-flight (e3):** behind `--allow-run`, as recommended.
4. **List JSON (e4):** `qivot runs` and `qivot snapshots` get `--json` in MCP-1, as
   recommended.
5. **Transport (e5):** stdio only, as recommended.
6. **Level 3 (section g):** deferred. Real-hardware runs cost money. The server must first work
   on simulators (MCP-1 and MCP-2). Level 3 is not planned until then.
7. **Approval to build:** MCP-1 and MCP-2 are approved, to show that the server works on
   simulators.
