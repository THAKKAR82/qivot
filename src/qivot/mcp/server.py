"""``qivot mcp``: a Model Context Protocol server with Qivot's read tools (ADR 0015, MCP-1).

Each tool runs the matching ``qivot`` command in this process, with ``--json``, and returns
its standard output unchanged, so a tool's JSON is the command's JSON byte for byte and both
use the same selectors and error messages. A command that exits with an error becomes an MCP
tool error that carries the command's message. Every tool here only reads: the commands open
the store read-only, run no workload and use no network.
"""

import threading
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

import typer
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from qivot import __version__
from qivot.cli.app import app

RULES = (
    "This result reports differences. It does not report causes. Do not present a "
    "correlation as a cause.",
    "Do not describe a change as better, worse, a regression or an improvement.",
    "Before you discuss a result difference, read distribution.sampling_floor. If it is null, "
    "read distribution.sampling_floor_unavailable_reason.",
    "State the entries in limitations that apply to your answer.",
)
"""ADR 0015, section b5: carried word for word by the comparison tools' descriptions."""

INSTRUCTIONS = (
    "Qivot records each run of a quantum program (the code, the compiler settings, the "
    "physical qubits, the calibration and the counts) and compares two runs section by "
    "section. These tools read stored runs and calibration snapshots. They run nothing and "
    "use no network. Runs and snapshots are named by selectors: a full ID, a unique ID prefix "
    "of 8 or more characters, latest, latest~1, or BACKEND:latest (a snapshot selector must "
    "name the device). Every number in the results states its evidence kind (measured, "
    "calculated, heuristic or statistical); keep that kind when you quote it. " + " ".join(RULES)
)
"""Sent to the agent when it connects (MCP server instructions)."""

_READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
_COMMAND = typer.main.get_command(app)
_LOCK = threading.Lock()
"""Standard output and error are process-wide, so commands run one at a time."""


def run_command(args: list[str], ok_codes: frozenset[int] = frozenset({0})) -> str:
    """Run ``qivot ARGS`` in this process and return its standard output.

    An exit code outside ``ok_codes``, or a usage error, raises ``ToolError`` with the
    command's message, which the agent reads as the tool's error.
    """
    out, err = StringIO(), StringIO()
    with _LOCK, redirect_stdout(out), redirect_stderr(err):
        try:
            code = _COMMAND.main(args, prog_name="qivot", standalone_mode=False)
        except Exception as exc:
            # A usage error (a bad option or value). Typer 0.31 raises its bundled Click's
            # exceptions and older Typer raises click's; both carry format_message().
            format_message = getattr(exc, "format_message", None)
            if not callable(format_message):
                raise
            raise ToolError(f"error: {format_message()}") from exc
    exit_code = code if isinstance(code, int) else 0
    if exit_code not in ok_codes:
        message = err.getvalue().strip() or f"qivot exited with code {exit_code}"
        raise ToolError(message)
    return out.getvalue().rstrip("\n")


def _comparison(summary: str) -> str:
    return f"{summary} {' '.join(RULES)}"


def build_server() -> MCPServer:
    """The server with the level 1 read tools of ADR 0015, section b3."""
    server: MCPServer = MCPServer(name="qivot", version=__version__, instructions=INSTRUCTIONS)

    @server.tool(
        description="List recorded runs, newest first, as JSON. Same as `qivot runs --json`.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def list_runs(limit: int = 20) -> str:
        return run_command(["runs", "--limit", str(limit), "--json"])

    @server.tool(
        description="Show one run's full record as JSON. Same as `qivot show RUN --json`. "
        "`run` is a selector.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def show_run(run: str) -> str:
        return run_command(["show", run, "--json"])

    @server.tool(
        description=_comparison(
            "Compare two runs, baseline to candidate, section by section, as JSON. Same as "
            "`qivot compare BASELINE CANDIDATE --json`. Deltas are candidate minus baseline. "
            "`observables` items look like NAME=BITS[,BITS...]; in Qiskit, classical bit 0 is "
            "the rightmost character."
        ),
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def compare_runs(baseline: str, candidate: str, observables: list[str] | None = None) -> str:
        args = ["compare", baseline, candidate, "--json"]
        for item in observables or []:
            args += ["--observable", item]
        return run_command(args)

    @server.tool(
        description="List stored calibration snapshots as JSON. Same as `qivot snapshots --json`.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def list_snapshots(backend: str | None = None, limit: int = 20) -> str:
        args = ["snapshots", "--limit", str(limit), "--json"]
        if backend is not None:
            args += ["--backend", backend]
        return run_command(args)

    @server.tool(
        description="Show one calibration snapshot as JSON. Same as "
        "`qivot snapshot show SNAPSHOT --json`. A snapshot selector must name the device, "
        "for example ibm_fez:latest.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def show_snapshot(snapshot: str) -> str:
        return run_command(["snapshot", "show", snapshot, "--json"])

    @server.tool(
        description=_comparison(
            "Compare two calibration snapshots for the physical resources one run used, as "
            "JSON. Same as `qivot snapshot compare BASELINE CANDIDATE --footprint-run RUN "
            "--json`."
        ),
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def compare_snapshots(
        baseline: str,
        candidate: str,
        footprint_run: str,
        allow_footprint_backend_mismatch: bool = False,
    ) -> str:
        args = ["snapshot", "compare", baseline, candidate, "--footprint-run", footprint_run]
        if allow_footprint_backend_mismatch:
            args.append("--allow-footprint-backend-mismatch")
        return run_command([*args, "--json"])

    @server.tool(
        description=_comparison(
            "Compare the frozen calibration recorded in a fake-backend run with a live "
            "snapshot of the device the fake was built from, as JSON. Deltas are live minus "
            "fake. Same as `qivot snapshot compare-run RUN SNAPSHOT --json`."
        ),
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def compare_run_with_snapshot(run: str, snapshot: str) -> str:
        return run_command(["snapshot", "compare-run", run, snapshot, "--json"])

    @server.tool(
        description="Report how old each calibration value of a run's footprint is in a "
        "snapshot, as JSON. Same as `qivot snapshot ages SNAPSHOT --footprint-run RUN --json`. "
        "`as_of` needs an explicit UTC offset, such as 2027-01-11T06:30:00Z. An age says when "
        "the provider dated a value, not whether the value matters.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def calibration_ages(
        snapshot: str,
        footprint_run: str,
        as_of: str | None = None,
        history_days: int | None = None,
    ) -> str:
        args = ["snapshot", "ages", snapshot, "--footprint-run", footprint_run, "--json"]
        if as_of is not None:
            args += ["--as-of", as_of]
        if history_days is not None:
            args += ["--history-days", str(history_days)]
        return run_command(args)

    @server.tool(
        description="Evaluate the calibration checks in a TOML file (schema qivot.checks.1) "
        "against stored records, as JSON. Same as `qivot check FILE --json`. Each check is "
        "'condition met', 'condition not met' or 'could not be evaluated'. The file is read, "
        "never run.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def evaluate_checks(file: str, as_of: str | None = None) -> str:
        args = ["check", file, "--json"]
        if as_of is not None:
            args += ["--as-of", as_of]
        # 3: a condition is met; 4: none met and one could not be evaluated. Both are results.
        return run_command(args, ok_codes=frozenset({0, 3, 4}))

    @server.tool(
        description="The path of the Qivot store in use. Same as `qivot where`.",
        annotations=_READ_ONLY,
        structured_output=False,
    )
    def store_location() -> str:
        return run_command(["where"])

    return server


def serve() -> None:
    """Run the server on standard input and output until the client disconnects."""
    build_server().run("stdio")
