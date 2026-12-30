"""The MCP server's read tools (ADR 0015, MCP-1).

Each tool is called through the ``mcp`` SDK's in-process client and compared with the
matching ``qivot`` command run through the Typer runner on the same store: on success the
tool's text is the command's standard output, byte for byte; on an error the tool reports an
error that carries the command's message. The store holds two runs, two snapshots of the
committed synthetic ``ibm_fez`` fixture and a footprint run, all provider-free, so this module
runs in both test environments.
"""

import asyncio
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from mcp import Client
from mcp.types import CallToolResult, TextContent, Tool
from typer.testing import CliRunner

from conftest import physical_bell_qasm, physical_run
from qivot.adapters.qiskit_ibm.calibration import extract_measurements
from qivot.cli import app as cli
from qivot.domain.snapshot import CalibrationSnapshot, SnapshotCapture
from qivot.mcp.server import INSTRUCTIONS, RULES, build_server
from qivot.storage.snapshots import SqliteSnapshotRepository
from qivot.storage.sqlite import SqliteRunRepository
from test_snapshot_compare import NEW_DATE, _qubit, derive, fez, footprint_run

READ_TOOLS = {
    "list_runs",
    "show_run",
    "compare_runs",
    "list_snapshots",
    "show_snapshot",
    "compare_snapshots",
    "compare_run_with_snapshot",
    "calibration_ages",
    "evaluate_checks",
    "store_location",
}
COMPARISON_TOOLS = ("compare_runs", "compare_snapshots", "compare_run_with_snapshot")
ACTION_TOOLS = {"record_run", "preflight", "capture_snapshot"}
AS_OF = "2026-10-12T00:00:00Z"


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """A store with two runs on two layouts, two snapshots and a footprint run on ibm_fez."""
    path = tmp_path / "store"
    path.mkdir()
    monkeypatch.setenv("QIVOT_HOME", str(path))
    runs = SqliteRunRepository(path / "qci.db")
    try:
        runs.save(physical_run("01MCPBASE0000000000000000A", qasm3=physical_bell_qasm(0, 1)))
        runs.save(
            physical_run(
                "01MCPCAND0000000000000000B",
                qasm3=physical_bell_qasm(0, 1),
                counts={"c": {"00": 470, "11": 480, "01": 30, "10": 20}},
            )
        )
        runs.save(footprint_run(run_id="01MCPFOOTPRINT00000000000C"))
    finally:
        runs.close()
    _save_snapshots(
        path,
        fez("01MCPFEZA00000000000000000"),
        derive(_later_t1, snapshot_id="01MCPFEZB0000000000000000"),
    )
    yield path


def _later_t1(properties: dict[str, Any]) -> None:
    """The candidate snapshot re-measured qubit 0's T1, so the two snapshots differ."""
    entry = _qubit(properties, 0, "T1")
    entry["value"] += 5.0
    entry["date"] = NEW_DATE


def _save_snapshots(home: Path, *snapshots: CalibrationSnapshot) -> None:
    repository = SqliteSnapshotRepository(home / "qci.db")
    try:
        for snap in snapshots:
            repository.save(
                snap,
                extract_measurements(snap.provider_raw["properties"]),
                SnapshotCapture(
                    capture_id=f"CAP-{snap.snapshot_id}",
                    snapshot_id=snap.snapshot_id,
                    captured_at=snap.captured_at,
                ),
            )
    finally:
        repository.close()


def _list_tools() -> list[Tool]:
    async def go() -> list[Tool]:
        async with Client(build_server()) as client:
            return (await client.list_tools()).tools

    return asyncio.run(go())


def _call(name: str, arguments: dict[str, Any]) -> CallToolResult:
    async def go() -> CallToolResult:
        async with Client(build_server()) as client:
            return await client.call_tool(name, arguments)

    return asyncio.run(go())


def _text(result: CallToolResult) -> str:
    assert len(result.content) == 1
    content = result.content[0]
    assert isinstance(content, TextContent)
    return content.text


def _assert_ok(tool: str, arguments: dict[str, Any], argv: list[str]) -> CallToolResult:
    """Parity, and the call succeeded: the tool returned data, not an error."""
    result = _assert_parity(tool, arguments, argv)
    assert not result.is_error, _text(result)
    return result


def _assert_parity(tool: str, arguments: dict[str, Any], argv: list[str]) -> CallToolResult:
    """The tool reports exactly what ``qivot ARGV`` reports."""
    result = _call(tool, arguments)
    command = CliRunner().invoke(cli.app, argv)
    ok_codes = {0, 3, 4} if tool == "evaluate_checks" else {0}
    if command.exit_code in ok_codes:
        assert not result.is_error, _text(result)
        assert _text(result) == command.stdout.rstrip("\n")
    else:
        assert result.is_error
        assert command.stderr.strip()
        assert command.stderr.strip() in _text(result)
    return result


# --- what the server offers --------------------------------------------------------------------


def test_only_the_read_tools_are_offered() -> None:
    names = {tool.name for tool in _list_tools()}
    assert names == READ_TOOLS
    assert not names & ACTION_TOOLS


def test_every_tool_is_marked_read_only() -> None:
    for tool in _list_tools():
        assert tool.annotations is not None, tool.name
        assert tool.annotations.read_only_hint is True, tool.name
        assert tool.annotations.destructive_hint is False, tool.name
        assert tool.annotations.open_world_hint is False, tool.name


def test_comparison_tools_carry_the_rules_word_for_word() -> None:
    descriptions = {tool.name: tool.description or "" for tool in _list_tools()}
    for name in COMPARISON_TOOLS:
        for rule in RULES:
            assert rule in descriptions[name], (name, rule)


def test_the_server_sends_the_rules_at_connection() -> None:
    async def go() -> str | None:
        async with Client(build_server()) as client:
            return client.instructions

    instructions = asyncio.run(go())
    assert instructions == INSTRUCTIONS
    for rule in RULES:
        assert rule in INSTRUCTIONS


# --- each tool reports what its command reports -------------------------------------------------


def test_list_runs(home: Path) -> None:
    result = _assert_ok("list_runs", {"limit": 5}, ["runs", "--limit", "5", "--json"])
    assert "01MCPBASE0000000000000000A" in _text(result)


def test_list_runs_on_an_empty_store_is_an_empty_list(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path))
    result = _assert_ok("list_runs", {}, ["runs", "--limit", "20", "--json"])
    assert _text(result) == "[]"


def test_show_run_by_prefix(home: Path) -> None:
    _assert_ok("show_run", {"run": "01MCPBASE"}, ["show", "01MCPBASE", "--json"])


def test_compare_runs_with_an_observable(home: Path) -> None:
    result = _assert_ok(
        "compare_runs",
        {"baseline": "01MCPBASE", "candidate": "01MCPCAND", "observables": ["bell=00,11"]},
        ["compare", "01MCPBASE", "01MCPCAND", "--json", "--observable", "bell=00,11"],
    )
    assert '"limitations"' in _text(result)


def test_list_snapshots_of_one_device(home: Path) -> None:
    _assert_ok(
        "list_snapshots",
        {"backend": "ibm_fez"},
        ["snapshots", "--limit", "20", "--json", "--backend", "ibm_fez"],
    )


def test_show_snapshot(home: Path) -> None:
    _assert_ok(
        "show_snapshot",
        {"snapshot": "01MCPFEZA"},
        ["snapshot", "show", "01MCPFEZA", "--json"],
    )


def test_compare_snapshots(home: Path) -> None:
    result = _assert_ok(
        "compare_snapshots",
        {
            "baseline": "01MCPFEZA",
            "candidate": "01MCPFEZB",
            "footprint_run": "01MCPFOOTPRINT",
        },
        [
            "snapshot",
            "compare",
            "01MCPFEZA",
            "01MCPFEZB",
            "--footprint-run",
            "01MCPFOOTPRINT",
            "--json",
        ],
    )
    assert '"relevant_hardware_changed": true' in _text(result)


def test_compare_run_with_snapshot(home: Path) -> None:
    _assert_ok(
        "compare_run_with_snapshot",
        {"run": "01MCPFOOTPRINT", "snapshot": "01MCPFEZA"},
        ["snapshot", "compare-run", "01MCPFOOTPRINT", "01MCPFEZA", "--json"],
    )


def test_calibration_ages(home: Path) -> None:
    _assert_ok(
        "calibration_ages",
        {"snapshot": "01MCPFEZA", "footprint_run": "01MCPFOOTPRINT", "as_of": AS_OF},
        [
            "snapshot",
            "ages",
            "01MCPFEZA",
            "--footprint-run",
            "01MCPFOOTPRINT",
            "--json",
            "--as-of",
            AS_OF,
        ],
    )


def test_evaluate_checks_reports_an_invalid_file_as_the_command_does(
    home: Path, tmp_path: Path
) -> None:
    checks = tmp_path / "checks.toml"
    checks.write_text('schema = "not-a-schema"\n', encoding="utf-8")
    result = _assert_parity(
        "evaluate_checks", {"file": str(checks)}, ["check", str(checks), "--json"]
    )
    assert result.is_error


def test_store_location(home: Path) -> None:
    result = _assert_ok("store_location", {}, ["where"])
    assert _text(result) == str(home / "qci.db")


# --- errors -------------------------------------------------------------------------------------


def test_an_unknown_run_is_a_tool_error_with_the_command_message(home: Path) -> None:
    result = _assert_parity("show_run", {"run": "nope12345"}, ["show", "nope12345", "--json"])
    assert "no run ID starts with 'nope12345'" in _text(result)


def test_a_bad_option_value_is_a_tool_error() -> None:
    result = _call("list_runs", {"limit": 0})
    assert result.is_error
    assert "--limit" in _text(result)


def test_the_server_keeps_running_after_an_error(home: Path) -> None:
    async def go() -> tuple[CallToolResult, CallToolResult]:
        async with Client(build_server()) as client:
            first = await client.call_tool("show_run", {"run": "nope12345"})
            second = await client.call_tool("list_runs", {})
            return first, second

    first, second = asyncio.run(go())
    assert first.is_error
    assert not second.is_error


# --- the command --------------------------------------------------------------------------------


def test_qivot_mcp_without_the_extra_exits_2_with_the_install_command(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)
    result = CliRunner().invoke(cli.app, ["mcp"])
    assert result.exit_code == 2
    assert "pip install 'qivot[ibm,mcp]'" in result.stderr
