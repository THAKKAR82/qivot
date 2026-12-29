"""``qivot check`` (M2a, ADR 0013): outcomes, reasons, exit codes, snapshot choice, read-only
use of the store, determinism, the output word list and golden output. Fully offline, on
made-up records (``tests/check_data.py``); no IBM data.

Goldens live in ``tests/golden/check/``. To regenerate deliberately:
``QIVOT_REGENERATE_GOLDEN=1 .venv/bin/pytest tests/test_check_cli.py``.
"""

import hashlib
import json
import re
import sqlite3
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import check_data as d
from check_data import (
    AS_OF,
    AS_OF_TEXT,
    CHECK_FILE,
    DEVICE,
    LIVE_AT,
    MISSING_RUN_ID,
    NO_FOOTPRINT_RUN_ID,
    OTHER_DEVICE_RUN_ID,
    RUN_ID,
    SNAPSHOT_ID,
    age_check,
    check_file,
    value_check,
)
from qivot.cli.app import app
from qivot.domain.backend import SnapshotSource
from qivot.services import check_service, footprint_age_service
from qivot.storage.snapshots import SqliteSnapshotRepository
from test_cli_golden import check_golden

GOLDEN = Path(__file__).resolve().parent / "golden" / "check"
HINT = "Regenerate with QIVOT_REGENERATE_GOLDEN=1 .venv/bin/pytest tests/test_check_cli.py."
WORDS = re.compile(
    r"better|worse|regress|improv|degrad|\bpass|fail|significan|verdict|caus|stale|outdated|"
    r"fresh|expired|trust|alarm|healthy",
    re.IGNORECASE,
)
"""ADR 0013 section h: the rule 8 words plus the check-specific ones."""
JUDGING = re.compile(r"\b(close|closest|near|nearest|nearly|safe|safely)\b", re.IGNORECASE)
"""A value is stated as a number, never called close, near or safe."""


@dataclass(frozen=True)
class Out:
    code: int
    stdout: str
    stderr: str

    @property
    def report(self) -> dict[str, Any]:
        data = json.loads(self.stdout)
        assert isinstance(data, dict)
        return data

    def check(self, name: str) -> dict[str, Any]:
        (found,) = [c for c in self.report["checks"] if c["name"] == name]
        assert isinstance(found, dict)
        return found


def _user_strings(text: str) -> list[str]:
    """Every string the user wrote in the file, longest first."""
    try:
        document = tomllib.loads(text)
    except (ValueError, RecursionError):
        return []
    found: list[str] = ["checks.toml"]

    def walk(value: object) -> None:
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, dict):
            for v in value.values():
                walk(v)
        elif isinstance(value, list):
            for v in value:
                walk(v)

    walk(document)
    return sorted({s for s in found if s}, key=len, reverse=True)


def assert_neutral(text: str, output: str) -> None:
    """The word list over the output, after removing the names the user wrote."""
    for written in _user_strings(text):
        output = output.replace(written, "")
    assert not WORDS.findall(output), WORDS.findall(output)
    assert not JUDGING.findall(output), JUDGING.findall(output)


def check(text: str, *args: str) -> Out:
    """``qivot check checks.toml ARGS`` in the current directory, with the word list checked
    over its output."""
    Path("checks.toml").write_text(text, encoding="utf-8")
    result = CliRunner().invoke(app, ["check", "checks.toml", *args])
    assert result.exception is None or isinstance(result.exception, SystemExit), result.exception
    out = Out(result.exit_code, result.stdout, result.stderr)
    assert "Traceback" not in out.stdout + out.stderr
    assert_neutral(text, out.stdout + out.stderr)
    return out


def check_json(text: str, as_of: str = AS_OF_TEXT) -> Out:
    return check(text, "--as-of", as_of, "--json")


def all_outputs(text: str, as_of: str = AS_OF_TEXT) -> Out:
    """Text, verbose and JSON; the word list is checked over each. Returns the JSON."""
    check(text, "--as-of", as_of)
    check(text, "--as-of", as_of, "--verbose")
    return check_json(text, as_of)


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """An empty store directory as QIVOT_HOME, and a working directory for the check file."""
    path = tmp_path / "store"
    path.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    monkeypatch.setenv("QIVOT_HOME", str(path))
    monkeypatch.chdir(work)
    yield path


@pytest.fixture
def home(store: Path) -> Path:
    d.populate(store)
    return store


def with_snapshot(store: Path, *edits: d.Edit) -> Path:
    """The footprint run and one live capture of an edited ``ibm_example`` snapshot."""
    d.save_runs(store, d.run())
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID, *edits), d.live(SNAPSHOT_ID, LIVE_AT))
    return store


# --- outcomes and exit codes -----------------------------------------------------------------


def test_golden_text_and_json(home: Path) -> None:
    text = check(CHECK_FILE, "--as-of", AS_OF_TEXT)
    assert text.code == 3
    check_golden(GOLDEN / "met.summary.txt", text.stdout, HINT)
    as_json = check_json(CHECK_FILE)
    assert as_json.code == 3
    check_golden(GOLDEN / "met.json", as_json.stdout, HINT)


def test_summary_lines_come_first_for_every_exit_code(home: Path) -> None:
    files = {
        3: CHECK_FILE,
        0: check_file(value_check("cz-low", limit=0.01)),
        4: check_file(value_check("gone", footprint_run=MISSING_RUN_ID)),
    }
    for code, text in files.items():
        out = check(text, "--as-of", AS_OF_TEXT)
        assert out.code == code
        first = out.stdout.splitlines()[:3]
        assert re.fullmatch(r"\d+ met(: .+)?", first[0])
        assert re.fullmatch(r"\d+ not met(: .+)?", first[1])
        assert re.fullmatch(r"\d+ could not be evaluated(: .+)?", first[2])


def test_exit_0_when_every_check_is_evaluated_and_none_is_met(home: Path) -> None:
    text = check_file(
        value_check("cz-low", limit=0.01), age_check("t1-age", snapshot_max_age_hours="no_limit")
    )
    out = all_outputs(text)
    assert out.code == 0
    assert out.report["summary"] == {
        "met": {"count": 0, "checks": []},
        "not_met": {"count": 2, "checks": ["cz-low", "t1-age"]},
        "not_evaluated": {"count": 0, "checks": []},
    }


def test_exit_3_with_checks_that_could_not_be_evaluated(home: Path) -> None:
    text = check_file(
        value_check("cz-error"),
        value_check("gone", footprint_run=MISSING_RUN_ID),
        age_check("elsewhere", device="ibm_nothing"),
    )
    out = check(text, "--as-of", AS_OF_TEXT)
    assert out.code == 3
    assert out.stdout.splitlines()[:3] == [
        "1 met: cz-error",
        "0 not met",
        "2 could not be evaluated: gone, elsewhere",
    ]
    report = check_json(text).report
    assert report["summary"]["not_evaluated"] == {"count": 2, "checks": ["gone", "elsewhere"]}


def test_exit_4_when_none_is_met_and_one_could_not_be_evaluated(home: Path) -> None:
    text = check_file(
        value_check("cz-low", limit=0.01), value_check("gone", footprint_run=MISSING_RUN_ID)
    )
    out = all_outputs(text)
    assert out.code == 4
    assert out.check("cz-low")["outcome"] == "not_met"
    gone = out.check("gone")
    assert gone["outcome"] == "not_evaluated"
    assert gone["reasons"] == [f"footprint run {MISSING_RUN_ID} is not in the store"]


@pytest.mark.parametrize(
    "args, message",
    [
        (["--as-of", "2027-01-12T07:00:00"], "has no UTC offset"),
        (["--as-of", "yesterday"], "is not an ISO 8601 date-time"),
    ],
)
def test_exit_2_for_a_bad_as_of_opens_no_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: list[str], message: str
) -> None:
    missing = tmp_path / "no-store"
    monkeypatch.setenv("QIVOT_HOME", str(missing))
    monkeypatch.chdir(tmp_path)
    out = check(CHECK_FILE, *args)
    assert out.code == 2
    assert message in out.stderr
    assert not missing.exists()


def test_exit_2_for_an_invalid_file_names_check_and_key_and_opens_no_store(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = tmp_path / "no-store"
    monkeypatch.setenv("QIVOT_HOME", str(missing))
    monkeypatch.chdir(tmp_path)
    observable = '[[check]]\nname = "ghz"\nkind = "observable"\n'
    out = check(
        check_file(value_check("v1", limit=d.Raw("inf")), observable), "--as-of", AS_OF_TEXT
    )
    assert out.code == 2
    assert out.stdout == ""
    assert out.stderr.splitlines() == [
        "error: check file checks.toml is not valid:",
        "  check 'v1': key 'limit': must be a finite number, not inf",
        "  check 'ghz': key 'kind': 'observable' is a kind of ADR 0013, and this version does "
        "not support it yet; this version evaluates 'calibration_value' and 'calibration_age'",
    ]
    assert not missing.exists()


def test_exit_2_for_a_file_that_cannot_be_read(store: Path) -> None:
    result = CliRunner().invoke(app, ["check", "no-such-file.toml"])
    assert result.exit_code == 2
    assert result.stderr.startswith("error: cannot read check file no-such-file.toml")


@pytest.mark.parametrize(
    "damage, message",
    [
        ("drop table snapshot_captures", "the snapshot store is damaged: "),
        ("delete from schema_meta where key = 'db_schema'", "the run store is damaged: "),
    ],
)
def test_exit_1_for_a_damaged_store(home: Path, damage: str, message: str) -> None:
    connection = sqlite3.connect(home / "qci.db")
    with connection:
        connection.execute(damage)
    connection.close()
    out = check(CHECK_FILE, "--as-of", AS_OF_TEXT)
    assert out.code == 1
    assert out.stdout == ""
    assert out.stderr.startswith("error: ")
    assert message in out.stderr


# --- reasons a check could not be evaluated ---------------------------------------------------


def not_evaluated(text: str, name: str, as_of: str = AS_OF_TEXT) -> dict[str, Any]:
    out = all_outputs(text, as_of)
    assert out.code == 4, out.stdout
    result = out.check(name)
    assert result["outcome"] == "not_evaluated"
    return result


def test_no_snapshot_of_the_device(home: Path) -> None:
    result = not_evaluated(check_file(value_check("x", device="ibm_nothing")), "x")
    assert result["reasons"] == ["no snapshot of ibm_nothing is stored"]
    assert result["snapshot"] is None


def test_only_historical_lookups(store: Path) -> None:
    d.save_runs(store, d.run())
    snap = d.snapshot("LOOKUP-ONLY", source=SnapshotSource.HISTORICAL_LOOKUP)
    d.save_snapshot(store, snap, d.lookup("LOOKUP-ONLY", LIVE_AT, LIVE_AT - timedelta(hours=1)))
    (reason,) = not_evaluated(check_file(value_check("x")), "x")["reasons"]
    assert reason.startswith(
        f"the 1 stored snapshot(s) of {DEVICE} were reached only by historical lookup"
    )


def test_no_live_capture_at_or_before_as_of(store: Path) -> None:
    d.save_runs(store, d.run())
    later = AS_OF + timedelta(hours=1)
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID), d.live(SNAPSHOT_ID, later))
    (reason,) = not_evaluated(check_file(value_check("x")), "x")["reasons"]
    assert reason == (
        f"no live capture of {DEVICE} at or before as of 2027-01-12T07:00:00Z; the earliest live "
        "capture is from 2027-01-12T08:00:00Z"
    )


def test_a_snapshot_older_than_its_limit(home: Path) -> None:
    as_of = (LIVE_AT + timedelta(hours=26, seconds=1)).isoformat()
    result = not_evaluated(check_file(value_check("x")), "x", as_of)
    assert result["reasons"] == [
        f"the newest live capture of {DEVICE}, of snapshot {SNAPSHOT_ID}, is from "
        "2027-01-12T06:55:00Z, 26 h 0 min 1 s before as of; the stated limit is 26 h"
    ]
    assert result["snapshot"]["snapshot_id"] == SNAPSHOT_ID


def test_a_snapshot_exactly_at_its_limit_is_used(home: Path) -> None:
    as_of = (LIVE_AT + timedelta(hours=26)).isoformat()
    out = check_json(check_file(value_check("x")), as_of)
    assert out.code == 3
    assert out.check("x")["snapshot"]["capture_to_as_of"]["value"] == 26 * 3600


def test_a_missing_footprint_run_is_named(home: Path) -> None:
    result = not_evaluated(check_file(age_check("x", footprint_run=MISSING_RUN_ID)), "x")
    assert result["reasons"] == [f"footprint run {MISSING_RUN_ID} is not in the store"]


def test_a_missing_run_and_a_missing_snapshot_are_both_given(store: Path) -> None:
    text = check_file(value_check("x", footprint_run=MISSING_RUN_ID))
    assert not_evaluated(text, "x")["reasons"] == [
        f"footprint run {MISSING_RUN_ID} is not in the store",
        f"no snapshot of {DEVICE} is stored",
    ]


def test_a_run_without_a_usable_footprint(home: Path) -> None:
    (reason,) = not_evaluated(check_file(value_check("x", footprint_run=NO_FOOTPRINT_RUN_ID)), "x")[
        "reasons"
    ]
    assert reason.startswith(f"footprint of run {NO_FOOTPRINT_RUN_ID} unavailable")


def test_a_run_of_another_device(home: Path) -> None:
    result = not_evaluated(check_file(value_check("x", footprint_run=OTHER_DEVICE_RUN_ID)), "x")
    (reason,) = result["reasons"]
    assert reason.startswith(
        f"run {OTHER_DEVICE_RUN_ID} is on ibm_other and snapshot {SNAPSHOT_ID}"
    )
    assert result["readings"] == []


def test_a_fake_run_not_listed_against_the_device(store: Path) -> None:
    fake_id = "01JEXAMPLEFAKE000000000001"
    d.save_runs(store, d.run(fake_id, backend="fake_example"))
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID), d.live(SNAPSHOT_ID, LIVE_AT))
    (reason,) = not_evaluated(check_file(value_check("x", footprint_run=fake_id)), "x")["reasons"]
    assert "fake_example has no entry in" in reason


def test_one_check_that_could_not_be_evaluated_never_stops_the_others(home: Path) -> None:
    text = check_file(
        value_check("first", footprint_run=MISSING_RUN_ID),
        value_check("second", device="ibm_nothing"),
        value_check("third", limit=0.01),
        value_check("fourth"),
    )
    out = check_json(text)
    assert [c["outcome"] for c in out.report["checks"]] == [
        "not_evaluated",
        "not_evaluated",
        "not_met",
        "met",
    ]


# --- amendment a: nothing matched is never "not met" --------------------------------------------


def test_an_operation_the_footprint_does_not_use(home: Path) -> None:
    result = not_evaluated(check_file(value_check("x", operation="ecr")), "x")
    assert result["reasons"] == [
        f"nothing matched: the footprint of run {RUN_ID} uses no operation ecr (asked for: "
        "operation ecr, parameter gate_error)"
    ]
    assert result["available"] == [
        "qubit (no operation): T1, T2, readout_error; excluded: readout_length",
        "operation cz: gate_error; excluded: gate_length",
        "operation measure: no parameter read; excluded: all",
        "operation rz: no parameter read; excluded: gate_error, gate_length",
        "operation sx: gate_error; excluded: gate_length",
    ]


@pytest.mark.parametrize(
    "table, asked",
    [
        (value_check("x", parameter="gate_eror"), "operation cz, parameter gate_eror"),
        (age_check("x", parameter="t1"), "qubit, parameter t1"),
        (value_check("x", operation=None, parameter="gate_error"), "qubit, parameter gate_error"),
    ],
)
def test_a_misspelled_parameter(home: Path, table: str, asked: str) -> None:
    result = not_evaluated(check_file(table), "x")
    assert result["reasons"] == [
        f"nothing matched: no footprint resource reports {asked} (asked for: {asked})"
    ]
    assert result["available"]
    assert result["matching_resources"] == 0
    assert result["watched_resources"] == []


@pytest.mark.parametrize(
    "table",
    [value_check("x", parameter="gate_eror"), value_check("x", operation="ecr")],
)
def test_nothing_matched_names_no_watched_hardware(home: Path, table: str) -> None:
    for args in ((), ("--verbose",)):
        text = check(check_file(table), "--as-of", AS_OF_TEXT, *args).stdout
        assert "Watched:" not in text
        assert "  Reason: nothing matched: " in text
        assert "  Available for this footprint:\n    qubit (no operation): T1" in text
        assert f"  Footprint of run {RUN_ID}, backend {DEVICE}:" in text


@pytest.mark.parametrize(
    "operation, parameter, reason",
    [
        ("cz", "gate_length", "configured duration, not a measured value (D24)"),
        ("rz", "gate_error", "virtual gate: rz is applied in software"),
        ("measure", "gate_error", "readout calibration is reported under the measured qubit"),
        (None, "readout_length", "configured duration, not a measured value (D24)"),
    ],
)
def test_an_excluded_parameter(
    home: Path, operation: str | None, parameter: str, reason: str
) -> None:
    table = value_check("x", operation=operation, parameter=parameter, unit="ns")
    (text,) = not_evaluated(check_file(table), "x")["reasons"]
    assert "is excluded: " in text and reason in text


@pytest.mark.parametrize(
    "operation, parameter",
    [
        ("cz", "gate_length"),
        ("rz", "gate_error"),
        ("measure", "gate_error"),
        (None, "readout_length"),
    ],
)
def test_an_excluded_parameter_names_no_watched_hardware(
    home: Path, operation: str | None, parameter: str
) -> None:
    table = check_file(value_check("x", operation=operation, parameter=parameter, unit="ns"))
    result = not_evaluated(table, "x")
    assert result["watched_resources"] == []
    assert result["readings"] == []
    for args in ((), ("--verbose",)):
        text = check(table, "--as-of", AS_OF_TEXT, *args).stdout
        assert "Watched:" not in text
        assert "  Reason: " in text and " is excluded: " in text


# --- calibration values ------------------------------------------------------------------------


def outcome(text: str, name: str = "x", as_of: str = AS_OF_TEXT) -> dict[str, Any]:
    return all_outputs(text, as_of).check(name)


def test_a_value_exactly_at_the_limit_is_not_beyond_it(home: Path) -> None:
    assert outcome(check_file(value_check("x", limit=0.006)))["outcome"] == "not_met"
    below = check_file(value_check("x", when="any_below", limit=0.004))
    assert outcome(below)["outcome"] == "not_met"
    assert outcome(check_file(value_check("x", limit=0.0059)))["outcome"] == "met"
    assert outcome(check_file(value_check("x", when="any_below", limit=0.0041)))["outcome"] == "met"


def test_a_met_value_check_lists_the_resources_beyond_the_limit(home: Path) -> None:
    result = outcome(check_file(value_check("x")))
    assert result["outcome"] == "met"
    assert [(r["qubits"], r["value"], r["beyond_limit"]) for r in result["readings"]] == [
        ([0, 1], 0.004, False),
        ([1, 2], 0.006, True),
    ]
    assert (result["beyond_limit"], result["within_limit"], result["without_usable"]) == (1, 1, 0)
    assert result["footprint"]["run_id"] == RUN_ID
    assert result["footprint"]["qubits"] == [0, 1, 2]


def test_the_footprint_and_its_run_are_printed_for_every_evaluated_check(home: Path) -> None:
    out = check(CHECK_FILE, "--as-of", AS_OF_TEXT)
    assert out.stdout.count(f"Footprint of run {RUN_ID}, backend {DEVICE}: 3 qubits (0, 1, 2)") == 3


def test_a_unit_mismatch_shows_both_units(home: Path) -> None:
    result = not_evaluated(
        check_file(value_check("x", operation=None, parameter="T1", unit="ns", limit=1)), "x"
    )
    assert {r["unusable_reason"] for r in result["readings"]} == {
        'the provider\'s unit is "us" and the file states "ns"; units are never converted'
    }


def test_an_empty_provider_unit_matches_unit_empty_only(home: Path) -> None:
    result = not_evaluated(check_file(value_check("x", unit="us")), "x")
    assert {r["unusable_reason"] for r in result["readings"]} == {
        'the provider\'s unit is "" (no unit) and the file states "us"; units are never converted'
    }


def text_t1_on_qubit_0(p: dict[str, Any]) -> None:
    d.qubit_param(p, 0, "T1")["value"] = "n/a"


def test_a_text_value_is_unusable_and_never_converted(store: Path) -> None:
    with_snapshot(store, text_t1_on_qubit_0)
    table = value_check("x", operation=None, parameter="T1", unit="us", when="any_below", limit=50)
    result = not_evaluated(check_file(table), "x")
    assert (
        result["readings"][0]["unusable_reason"]
        == "text value 'n/a'; a text value is never converted"
    )
    assert result["reasons"] == [
        "1 of 3 matching resources have an entry without a usable value, and no known value is "
        "beyond the limit"
    ]


def test_a_known_value_beyond_the_limit_gives_met_and_lists_the_unknown(store: Path) -> None:
    def edit(p: dict[str, Any]) -> None:
        text_t1_on_qubit_0(p)
        d.qubit_param(p, 1, "T1")["value"] = 10
        p["qubits"][2] = [e for e in p["qubits"][2] if e["name"] != "T1"]
        del d.gate_param(p, "cz", [0, 1], "gate_error")["value"]

    with_snapshot(store, edit)
    table = value_check("x", operation=None, parameter="T1", unit="us", when="any_below", limit=50)
    out = all_outputs(check_file(table, value_check("cz")))
    assert out.code == 3
    result = out.check("x")
    assert result["outcome"] == "met"
    assert [(r["qubits"], r["beyond_limit"], r["unusable_reason"]) for r in result["readings"]] == [
        ([0], None, "text value 'n/a'; a text value is never converted"),
        ([1], True, None),
        ([2], None, "the provider does not report T1"),
    ]
    text = check(check_file(table), "--as-of", AS_OF_TEXT).stdout
    assert "  Without a usable value or age:\n    qubit 0: text value 'n/a'" in text
    assert "    qubit 2: the provider does not report T1" in text
    cz = out.check("cz")
    assert cz["outcome"] == "met"
    assert cz["readings"][0]["unusable_reason"] == (
        "no value: the provider gives none, or one that is not a finite number"
    )


# --- calibration ages --------------------------------------------------------------------------


def test_an_age_exactly_at_the_limit_is_not_older(home: Path) -> None:
    """T1 of qubits 0, 1 and 2 is dated 9, 10 and 11 h before as of."""
    assert outcome(check_file(age_check("x", older_than_hours=11)))["outcome"] == "not_met"
    met = outcome(check_file(age_check("x", older_than_hours=10)))
    assert met["outcome"] == "met"
    assert [r["beyond_limit"] for r in met["readings"]] == [False, False, True]
    assert met["readings"][2]["age_at_as_of"]["value"] == 11 * 3600


def test_an_age_check_reads_operation_dates(home: Path) -> None:
    """cz gate_error is dated 5 h before as of."""
    assert (
        outcome(
            check_file(age_check("x", operation="cz", parameter="gate_error", older_than_hours=5))
        )["outcome"]
        == "not_met"
    )
    assert (
        outcome(
            check_file(age_check("x", operation="cz", parameter="gate_error", older_than_hours=4))
        )["outcome"]
        == "met"
    )


def test_values_without_a_usable_age(store: Path) -> None:
    def edit(p: dict[str, Any]) -> None:
        del d.qubit_param(p, 1, "T1")["date"]
        d.qubit_param(p, 0, "T1")["date"] = {"$datetime": "2027-01-12T08:00:00+00:00"}

    with_snapshot(store, edit)
    result = not_evaluated(check_file(age_check("x", older_than_hours=48)), "x")
    assert [r["unusable_reason"] for r in result["readings"]] == [
        "the provider's date is after as of",
        "the provider gives no date for this value",
        None,
    ]
    assert outcome(check_file(age_check("x", older_than_hours=10)))["outcome"] == "met"


# --- the snapshot ------------------------------------------------------------------------------


def cz_error(value: float) -> d.Edit:
    def edit(p: dict[str, Any]) -> None:
        d.gate_param(p, "cz", [0, 1], "gate_error")["value"] = value

    return edit


@pytest.fixture
def several(store: Path) -> Path:
    """Four snapshots of ibm_example, told apart by the cz(0,1) error they report:

    - A (0.001): live captures 2027-01-11T06:00Z and, with the same content, 2027-01-12T06:30Z.
    - B (0.002): one live capture 2027-01-12T06:00Z.
    - C (0.003): one live capture 2027-01-12T08:00Z, after the default as of.
    - D (0.009): a historical lookup made 2027-01-12T06:59Z, calibrated 2027-01-12T06:00Z.
    """
    d.save_runs(store, d.run())
    day = datetime(2027, 1, 12, tzinfo=UTC)
    d.save_snapshot(
        store,
        d.snapshot("SNAP-A", cz_error(0.001), captured_at=day - timedelta(hours=18)),
        d.live("SNAP-A", day - timedelta(hours=18)),
        d.live("SNAP-A", day + timedelta(hours=6, minutes=30)),
    )
    d.save_snapshot(
        store,
        d.snapshot("SNAP-B", cz_error(0.002), captured_at=day + timedelta(hours=6)),
        d.live("SNAP-B", day + timedelta(hours=6)),
    )
    d.save_snapshot(
        store,
        d.snapshot("SNAP-C", cz_error(0.003), captured_at=day + timedelta(hours=8)),
        d.live("SNAP-C", day + timedelta(hours=8)),
    )
    lookup_at = day + timedelta(hours=6, minutes=59)
    d.save_snapshot(
        store,
        d.snapshot(
            "SNAP-D",
            cz_error(0.009),
            captured_at=lookup_at,
            calibrated_at=day + timedelta(hours=6),
            source=SnapshotSource.HISTORICAL_LOOKUP,
        ),
        d.lookup("SNAP-D", lookup_at, day + timedelta(hours=6, minutes=10)),
    )
    return store


@pytest.mark.parametrize(
    "as_of, chosen, value",
    [
        ("2027-01-12T07:00:00Z", "SNAP-A", 0.001),
        ("2027-01-12T06:30:00Z", "SNAP-A", 0.001),
        ("2027-01-12T06:29:59Z", "SNAP-B", 0.002),
        ("2027-01-12T05:59:59Z", "SNAP-A", 0.001),
        ("2027-01-12T09:00:00Z", "SNAP-C", 0.003),
    ],
)
def test_the_snapshot_with_the_newest_live_capture_at_or_before_as_of(
    several: Path, as_of: str, chosen: str, value: float
) -> None:
    """A later capture after as of and a newer historical lookup are never chosen; a second
    live capture of identical content counts as when Qivot last read the device."""
    result = check_json(
        check_file(value_check("x", snapshot_max_age_hours="no_limit")), as_of
    ).check("x")
    assert result["snapshot"]["snapshot_id"] == chosen
    assert result["readings"][0]["value"] == value


def test_only_the_chosen_snapshot_is_loaded_and_no_history_is_read(
    several: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Amendment f: snapshots are chosen from list items and captures; ``get`` loads only the
    chosen one, and ``measurement_history`` is never called."""
    loaded: list[str] = []
    real_get = SqliteSnapshotRepository.get

    def get(self: SqliteSnapshotRepository, snapshot_id: str) -> Any:
        loaded.append(snapshot_id)
        return real_get(self, snapshot_id)

    def history(*args: object, **kwargs: object) -> Any:
        raise AssertionError("measurement_history was called")

    monkeypatch.setattr(SqliteSnapshotRepository, "get", get)
    monkeypatch.setattr(SqliteSnapshotRepository, "measurement_history", history)
    out = check_json(
        check_file(
            value_check("x", limit=0.01, snapshot_max_age_hours="no_limit"),
            age_check("y", snapshot_max_age_hours="no_limit"),
        )
    )
    assert out.code == 0
    assert loaded == ["SNAP-A"]


# --- read-only, determinism and the clock ------------------------------------------------------


def _fingerprint(directory: Path) -> dict[str, str]:
    return {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(directory.iterdir())
        if p.is_file()
    }


def test_the_store_is_byte_identical_after_a_check(home: Path) -> None:
    before = _fingerprint(home)
    text = check_file(
        value_check("a"),
        age_check("b"),
        value_check("c", footprint_run=MISSING_RUN_ID),
        value_check("d", device="ibm_nothing"),
    )
    all_outputs(text)
    assert _fingerprint(home) == before


def test_no_store_is_created(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    missing = tmp_path / "no-store"
    monkeypatch.setenv("QIVOT_HOME", str(missing))
    monkeypatch.chdir(tmp_path)
    out = check_json(CHECK_FILE)
    assert out.code == 4
    assert out.check("cz-error")["reasons"] == [
        f"footprint run {RUN_ID} is not in the store",
        f"no snapshot of {DEVICE} is stored",
    ]
    assert not missing.exists()


def test_json_with_as_of_is_byte_identical_across_invocations(home: Path) -> None:
    first = check_json(CHECK_FILE).stdout
    second = check_json(CHECK_FILE).stdout
    assert first == second
    report = json.loads(first)
    assert report["as_of_source"] == "given"
    assert report["check_report_id"].startswith("sha256:")


def fix_clock(monkeypatch: pytest.MonkeyPatch, now: datetime) -> None:
    monkeypatch.setattr(check_service, "utc_now", lambda: now)
    # The rounded default of ``snapshot ages`` must play no part.
    monkeypatch.setattr(footprint_age_service, "utc_now", lambda: now.replace(microsecond=0))


def test_without_as_of_the_time_is_now_at_full_precision(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fix_clock(monkeypatch, datetime(2027, 1, 12, 7, 0, 0, 987654, tzinfo=UTC))
    out = check(CHECK_FILE, "--json")
    assert out.report["as_of"] == "2027-01-12T07:00:00.987654Z"
    assert out.report["as_of_source"] == "now"
    text = check(CHECK_FILE).stdout
    assert "\nAs of 2027-01-12T07:00:00.987654Z (now)\n" in text
    given = check_json(CHECK_FILE, "2027-01-12T07:00:00.987654Z").stdout
    assert out.stdout == given.replace('"given"', '"now"')


SAME_SECOND_CAPTURE = datetime(2027, 1, 12, 12, 0, 0, 200000, tzinfo=UTC)
SAME_SECOND_CHECK = datetime(2027, 1, 12, 12, 0, 0, 900000, tzinfo=UTC)


def test_a_capture_earlier_in_the_same_second_is_used(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A check run 0.7 s after a capture, in the same second, uses that capture."""
    d.save_runs(store, d.run())
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID), d.live(SNAPSHOT_ID, SAME_SECOND_CAPTURE))
    fix_clock(monkeypatch, SAME_SECOND_CHECK)
    text = check_file(value_check("x"), age_check("a", snapshot_max_age_hours=1))
    out = check(text, "--json")
    assert out.code == 3, out.stdout
    for name in ("x", "a"):
        snapshot = out.check(name)["snapshot"]
        assert snapshot["snapshot_id"] == SNAPSHOT_ID
        assert snapshot["newest_live_capture_at"] == "2027-01-12T12:00:00.200000Z"
        assert snapshot["capture_to_as_of"]["value"] == pytest.approx(0.7)
    assert out.check("x")["outcome"] == "met"
    assert out.check("a")["outcome"] == "not_met"
    # The time rounded down to the second is before the capture: nothing to use.
    rounded = check_json(text, "2027-01-12T12:00:00Z")
    assert rounded.code == 4
    assert rounded.check("x")["reasons"] == [
        f"no live capture of {DEVICE} at or before as of 2027-01-12T12:00:00Z; the earliest "
        "live capture is from 2027-01-12T12:00:00.200000Z"
    ]


def test_the_printed_as_of_passed_back_gives_the_same_outcomes(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    d.save_runs(store, d.run())
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID), d.live(SNAPSHOT_ID, SAME_SECOND_CAPTURE))
    fix_clock(monkeypatch, SAME_SECOND_CHECK)
    text = check_file(value_check("x"), age_check("a", snapshot_max_age_hours=1))
    now_text = check(text)
    (printed,) = re.findall(r"^As of (\S+) \(now\)$", now_text.stdout, re.MULTILINE)
    assert printed == "2027-01-12T12:00:00.900000Z"
    given_text = check(text, "--as-of", printed)
    assert given_text.code == now_text.code == 3
    assert given_text.stdout == now_text.stdout.replace(f"{printed} (now)", f"{printed} (given)")
    now_json = check(text, "--json").stdout
    given_json = check_json(text, json.loads(now_json)["as_of"]).stdout
    assert given_json == now_json.replace('"now"', '"given"')


def test_limitations_are_in_json_and_verbose_text(home: Path) -> None:
    report = check_json(CHECK_FILE).report
    assert report["limitations"][-1].startswith("A calibration check watches the physical qubits")
    assert report["limitations"][-2] == "This outcome is not stored."
    verbose = check(CHECK_FILE, "--as-of", AS_OF_TEXT, "--verbose").stdout
    assert "Limitations:\n  - A check reports whether the condition written in the file" in verbose
    assert "Every matching resource:" in verbose


def test_the_command_works_without_the_ibm_extra(home: Path, tmp_path: Path) -> None:
    """The same output and exit code with the provider SDKs blocked."""
    from test_ibm_extra import qivot

    path = tmp_path / "work" / "checks.toml"
    path.write_text(CHECK_FILE, encoding="utf-8")
    sdk_home = tmp_path / "home"
    sdk_home.mkdir()
    args = ("check", str(path), "--as-of", AS_OF_TEXT, "--json")
    with_sdks = qivot(*args, home=sdk_home, store=home, blocked=False)
    without = qivot(*args, home=sdk_home, store=home, blocked=True)
    assert with_sdks.returncode == without.returncode == 3, without.stderr
    assert with_sdks.stdout == without.stdout


# --- the numbers behind every evaluated check ----------------------------------------------------


def block(stdout: str, name: str) -> str:
    """The text of one check, from its outcome line to the blank line after it."""
    start = stdout.index(f"\n{name}: ") + 1
    end = stdout.find("\n\n", start)
    return stdout[start:end]


def unwrapped(text: str) -> str:
    """``text`` with wrapped continuation lines joined. Valid only for lines whose next line
    is not a four-space list item."""
    return re.sub(r"\n {4}(?! *(qubit|cz|sx)\()", " ", text)


def t1_table(**keys: Any) -> str:
    base: dict[str, Any] = {"operation": None, "parameter": "T1", "unit": "us"}
    return value_check("x", **{**base, **keys})


def test_not_met_prints_the_largest_value_and_its_resource(home: Path) -> None:
    text = check_file(value_check("x", limit=0.01))
    lines = block(check(text, "--as-of", AS_OF_TEXT).stdout, "x").splitlines()
    assert lines[0] == "x: condition not met"
    assert '  Largest value: 0.006 "" (no unit), at cz(1,2)' in lines
    assert "  Watched: gate_error of cz on (0,1) (1,2)" in lines
    assert check_json(text).check("x")["extreme"] == {
        "which": "largest_value",
        "value": 0.006,
        "unit": "",
        "age_at_as_of": None,
        "measured_at": None,
        "resources": [[1, 2]],
        "covers": "all_matching_resources",
        "resources_covered": 2,
    }


def test_any_below_prints_the_smallest_value(home: Path) -> None:
    text = check_file(t1_table(when="any_below", limit=50))
    out = block(check(text, "--as-of", AS_OF_TEXT).stdout, "x")
    assert '  Smallest value: 95.0 "us", at qubit 1' in out.splitlines()
    assert "  Watched: T1 of qubits 0, 1, 2" in out.splitlines()
    extreme = check_json(text).check("x")["extreme"]
    assert (extreme["which"], extreme["value"], extreme["resources"]) == (
        "smallest_value",
        95.0,
        [[1]],
    )


def tie_cz(p: dict[str, Any]) -> None:
    d.gate_param(p, "cz", [0, 1], "gate_error")["value"] = 0.006


def test_every_resource_holding_a_tied_value_is_listed(store: Path) -> None:
    with_snapshot(store, tie_cz)
    text = check_file(value_check("x", limit=0.01))
    out = block(check(text, "--as-of", AS_OF_TEXT).stdout, "x")
    assert '  Largest value: 0.006 "" (no unit), at cz(0,1), cz(1,2)' in out.splitlines()
    assert check_json(text).check("x")["extreme"]["resources"] == [[0, 1], [1, 2]]


def test_met_lists_every_resource_beyond_the_limit(store: Path) -> None:
    with_snapshot(store, tie_cz)
    out = block(check(check_file(value_check("x")), "--as-of", AS_OF_TEXT).stdout, "x")
    assert out.splitlines()[-4:] == [
        '  Largest value: 0.006 "" (no unit), at cz(0,1), cz(1,2)',
        "  Above 0.005:",
        '    cz(0,1) 0.006 "" (no unit)',
        '    cz(1,2) 0.006 "" (no unit)',
    ]


def test_met_with_one_resource_states_its_value_once(home: Path) -> None:
    out = block(check(check_file(value_check("x")), "--as-of", AS_OF_TEXT).stdout, "x")
    assert out.splitlines()[-2:] == [
        "  Matching resources: 2; above 0.005: 1; not above 0.005: 1; not usable: 0",
        '  Largest value: 0.006 "" (no unit), at cz(1,2)',
    ]
    assert out.count("0.006") == 1


def test_an_age_check_prints_the_oldest_age_with_its_date(home: Path) -> None:
    text = check_file(age_check("x"))
    out = block(check(text, "--as-of", AS_OF_TEXT).stdout, "x")
    assert "  Oldest age: 11 h, dated 2027-01-11T20:00:00Z, at qubit 2" in out.splitlines()
    extreme = check_json(text).check("x")["extreme"]
    assert extreme["which"] == "oldest_age"
    assert extreme["measured_at"] == "2027-01-11T20:00:00Z"
    assert extreme["age_at_as_of"]["value"] == 11 * 3600
    assert extreme["age_at_as_of"]["kind"] == "calculated"
    assert extreme["resources"] == [[2]]


def test_tied_oldest_ages_list_every_resource(store: Path) -> None:
    def edit(p: dict[str, Any]) -> None:
        d.qubit_param(p, 1, "T1")["date"] = {"$datetime": "2027-01-11T20:00:00+00:00"}

    with_snapshot(store, edit)
    out = block(check(check_file(age_check("x")), "--as-of", AS_OF_TEXT).stdout, "x")
    assert "  Oldest age: 11 h, dated 2027-01-11T20:00:00Z, at qubit 1, qubit 2" in out.splitlines()


def test_a_partly_usable_footprint_labels_the_figure_as_covering_usable_resources(
    store: Path,
) -> None:
    def edit(p: dict[str, Any]) -> None:
        text_t1_on_qubit_0(p)
        del d.qubit_param(p, 2, "T1")["date"]

    with_snapshot(store, edit)
    text = check_file(t1_table(when="any_below", limit=50), age_check("a"))
    stdout = check(text, "--as-of", AS_OF_TEXT).stdout
    value = unwrapped(block(stdout, "x"))
    assert value.startswith("x: could not be evaluated")
    assert (
        "  Smallest usable value (over the 2 of 3 matching resources with a usable value): "
        '95.0 "us", at qubit 1'
    ) in value
    age = unwrapped(block(stdout, "a"))
    assert (
        "  Oldest usable age (over the 2 of 3 matching resources with a usable age): 10 h, "
        "dated 2027-01-11T21:00:00Z, at qubit 1"
    ) in age
    extreme = check_json(text).check("x")["extreme"]
    assert (extreme["covers"], extreme["resources_covered"]) == ("resources_with_usable_value", 2)


def test_no_figure_when_no_value_is_usable(home: Path) -> None:
    result = check_json(check_file(t1_table(unit="ns", limit=1))).check("x")
    assert result["extreme"] is None
    out = block(check(check_file(t1_table(unit="ns", limit=1)), "--as-of", AS_OF_TEXT).stdout, "x")
    assert "Largest" not in out


def test_verbose_lists_every_matching_resource_with_its_value_and_age(home: Path) -> None:
    out = check(
        check_file(t1_table(when="any_below", limit=50)), "--as-of", AS_OF_TEXT, "--verbose"
    )
    lines = block(out.stdout, "x").splitlines()
    assert lines[-4:] == [
        "  Every matching resource:",
        '    qubit 0: 120.0 "us"; dated 2027-01-11T22:00:00Z, 9 h before as of; not below 50',
        '    qubit 1: 95.0 "us"; dated 2027-01-11T21:00:00Z, 10 h before as of; not below 50',
        '    qubit 2: 140.0 "us"; dated 2027-01-11T20:00:00Z, 11 h before as of; not below 50',
    ]


# --- duplicate provider entries ------------------------------------------------------------------


def duplicate_t1_on_qubit_1(p: dict[str, Any]) -> None:
    """Qubit 1 reports T1 twice: 95 us, and a text value."""
    p["qubits"][1].append({**d.qubit_param(p, 1, "T1"), "value": "n/a"})


@pytest.mark.parametrize(
    "limit, outcome, counts",
    [
        (50, "not_evaluated", (3, 0, 2, 1)),
        (100, "met", (3, 1, 2, 0)),
    ],
)
def test_one_usable_and_one_unusable_entry_for_one_resource(
    store: Path, limit: int, outcome: str, counts: tuple[int, int, int, int]
) -> None:
    """Counts are of distinct resources. "Not met" needs every entry usable; an entry beyond
    the limit gives "met"."""
    with_snapshot(store, duplicate_t1_on_qubit_1)
    out = all_outputs(check_file(t1_table(when="any_below", limit=limit)))
    result = out.check("x")
    assert result["outcome"] == outcome
    assert len(result["readings"]) == 4
    assert (
        result["matching_resources"],
        result["beyond_limit"],
        result["within_limit"],
        result["without_usable"],
    ) == counts
    assert result["watched_resources"] == [[0], [1], [2]]
    assert result["extreme"]["resources"] == [[1]]
    assert result["extreme"]["covers"] == "resources_with_usable_value"
    assert result["extreme"]["resources_covered"] == 3


# --- more than 12 matching resources ------------------------------------------------------------


@pytest.fixture
def wide(store: Path) -> Path:
    """15 qubits and cz on (q-1, q) for q from 1 to 14: 14 cz resources."""
    d.save_runs(store, d.run(qasm=d.chain_qasm(15)))
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID, d.widen(15)), d.live(SNAPSHOT_ID, LIVE_AT))
    return store


def test_more_than_12_resources_show_the_first_12_and_a_count(wide: Path) -> None:
    text = check_file(value_check("cz", limit=0.01), t1_table(when="any_below", limit=50))
    stdout = check(text, "--as-of", AS_OF_TEXT).stdout
    pairs = " ".join(f"({q - 1},{q})" for q in range(1, 13))
    assert (
        f"  Watched: gate_error of cz on {pairs}, and 2 more (--verbose lists every one)\n"
        in unwrapped(block(stdout, "cz"))
    )
    qubits = ", ".join(str(q) for q in range(12))
    assert (
        f"  Watched: T1 of qubits {qubits}, and 3 more (--verbose lists every one)\n"
        in unwrapped(block(stdout, "x"))
    )
    verbose = check(text, "--as-of", AS_OF_TEXT, "--verbose").stdout
    every = " ".join(f"({q - 1},{q})" for q in range(1, 15))
    assert f"  Watched: gate_error of cz on {every}" in verbose.replace("\n    ", " ")
    assert len(re.findall(r"^    cz\(\d+,\d+\): ", verbose, flags=re.MULTILINE)) == 14
    result = check_json(text).check("cz")
    assert len(result["watched_resources"]) == 14
    assert result["extreme"]["resources"] == [[1, 2]]


def test_a_long_list_of_unusable_resources_is_capped(store: Path) -> None:
    d.save_runs(store, d.run(qasm=d.chain_qasm(15)))
    d.save_snapshot(store, d.snapshot(SNAPSHOT_ID, d.widen(15)), d.live(SNAPSHOT_ID, LIVE_AT))
    out = block(check(check_file(t1_table(unit="ns", limit=1)), "--as-of", AS_OF_TEXT).stdout, "x")
    assert "    and 3 more (--verbose lists every one)" in out.splitlines()


# --- the footprint's backend --------------------------------------------------------------------


def test_a_fake_footprint_names_its_backend_and_mapped_device(home: Path) -> None:
    from qivot.cli.render_check import render_check
    from qivot.domain.checks import CheckReport

    report = CheckReport.model_validate_json(check_json(check_file(value_check("x"))).stdout)
    result = report.checks[0]
    assert result.footprint is not None
    footprint = result.footprint.model_copy(
        update={
            "backend_name": "fake_example",
            "mapped_device": DEVICE,
            "mapping_source": "qiskit_ibm FAKE_DEVICE_SOURCES",
        }
    )
    text = render_check(
        report.model_copy(update={"checks": [result.model_copy(update={"footprint": footprint})]})
    )
    assert (
        f"  Footprint of run {RUN_ID}, backend fake_example, mapped to {DEVICE} (qiskit_ibm "
        "FAKE_DEVICE_SOURCES): 3 qubits (0, 1, 2); 8 operations on distinct qubits (cz 2, "
        "measure 3, rz 1, sx 2)"
    ) in text.replace("\n    ", " ")


# --- long durations ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "seconds, text",
    [
        (0, "0 s"),
        (72 * 3600 - 1, "71 h 59 min 59 s"),
        (72 * 3600, "72 h (3.0 days)"),
        (1697 * 3600 + 46 * 60 + 31, "1697 h 46 min 31 s (70.7 days)"),
        (1697 * 3600 + 46 * 60 + 31.99, "1697 h 46 min 31 s (70.7 days)"),
        (5 * 86400 - 1, "119 h 59 min 59 s (4.9 days)"),
    ],
)
def test_a_duration_of_72_h_or_more_also_gives_days_rounded_down(seconds: float, text: str) -> None:
    from qivot.compare.checks import duration

    assert duration(seconds) == text


def test_long_ages_print_days_in_text_and_seconds_in_json(home: Path) -> None:
    """T1 of qubit 2 is dated 2027-01-11T20:00:00Z; as of 1697 h 46 min 31 s later."""
    as_of = "2027-03-23T13:46:31Z"
    text = check_file(age_check("a", snapshot_max_age_hours="no_limit"))
    out = unwrapped(block(check(text, "--as-of", as_of).stdout, "a"))
    assert (
        "  Oldest age: 1697 h 46 min 31 s (70.7 days), dated 2027-01-11T20:00:00Z, at qubit 2"
    ) in out
    assert "(no limit)" in out
    result = check_json(text, as_of).check("a")
    assert result["extreme"]["age_at_as_of"]["value"] == 1697 * 3600 + 46 * 60 + 31
    assert result["snapshot"]["capture_to_as_of"]["value"] == 6072691


# --- no invalid file gives a traceback -----------------------------------------------------------

TOML_VALUES = {
    "a string": '"x"',
    "a whole number": "7",
    "a number": "1.5",
    "a boolean": "true",
    "a date-time": "2027-01-12T07:00:00Z",
    "a local date-time": "2027-01-12T07:00:00",
    "a date": "2027-01-12",
    "a time": "07:00:00",
    "an array": '["calibration_value"]',
    "an empty array": "[]",
    "an array of tables": "[{a = 1}]",
    "a table": "{a = 1}",
    "a whole number past 64 bits": "1" + "0" * 400,
    "a negative whole number past 64 bits": "-1" + "0" * 400,
}
VALID = {
    "name": {"a string"},
    "device": {"a string"},
    "operation": {"a string"},
    "parameter": {"a string"},
    "unit": {"a string"},
    "footprint_run": set(),
    "kind": set(),
    "when": set(),
    "limit": {"a whole number", "a number"},
    "snapshot_max_age_hours": {"a whole number"},
    "older_than_hours": {"a whole number"},
}
"""Which of ``TOML_VALUES`` each key accepts. ``"x"`` is not a full run ID, kind or ``when``."""
WRONG = [
    (key, label)
    for key, accepted in VALID.items()
    for label in TOML_VALUES
    if label not in accepted
]


@pytest.mark.parametrize("key, label", WRONG)
def test_a_wrong_toml_type_for_any_key_gives_exit_2_naming_the_check_and_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, key: str, label: str
) -> None:
    missing = tmp_path / "no-store"
    monkeypatch.setenv("QIVOT_HOME", str(missing))
    monkeypatch.chdir(tmp_path)
    make = age_check if key == "older_than_hours" else value_check
    keys: dict[str, Any] = {"name": "x", key: d.Raw(TOML_VALUES[label])}
    out = check(check_file(make(**keys)), "--as-of", AS_OF_TEXT)
    assert out.code == 2, out.stdout
    assert out.stdout == ""
    owner = "check 1" if key == "name" else "check 'x'"
    assert f"  {owner}: key '{key}': " in out.stderr
    assert not missing.exists()


@pytest.mark.parametrize("label", list(TOML_VALUES))
def test_a_wrong_toml_type_for_schema_or_check_gives_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, label: str
) -> None:
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path / "no-store"))
    monkeypatch.chdir(tmp_path)
    value = TOML_VALUES[label]
    schema = check(f"schema = {value}\n\n" + value_check("x"), "--as-of", AS_OF_TEXT)
    assert schema.code == 2
    assert "  file: key 'schema': " in schema.stderr
    tables = check(f'schema = "qivot.checks.1"\ncheck = {value}\n', "--as-of", AS_OF_TEXT)
    assert tables.code == 2
    assert "  file: key 'check': " in tables.stderr or "  check 1: " in tables.stderr


@pytest.mark.parametrize(
    "text, message",
    [
        (
            check_file(value_check("x", limit=d.Raw("1" + "0" * 5000))),
            "the file cannot be read: it holds a whole number too long to read (TOML integers "
            "are 64-bit)",
        ),
        (
            check_file(value_check("x", limit=d.Raw("[" * 5000 + "]" * 5000))),
            "the file cannot be read: its arrays or tables are nested too deeply",
        ),
        (
            check_file(value_check("x", limit=d.Raw("{a = " * 5000 + "1" + "}" * 5000))),
            "the file cannot be read: its arrays or tables are nested too deeply",
        ),
    ],
)
def test_a_file_tomllib_cannot_read_gives_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, text: str, message: str
) -> None:
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path / "no-store"))
    monkeypatch.chdir(tmp_path)
    out = check(text, "--as-of", AS_OF_TEXT)
    assert out.code == 2
    assert out.stderr.splitlines() == [
        "error: check file checks.toml is not valid:",
        f"  {message}",
    ]


@pytest.mark.parametrize(
    "key, value, message",
    [
        (
            "kind",
            '["calibration_value"]',
            "an array; must be 'calibration_value' or 'calibration_age'",
        ),
        ("kind", "{a = 1}", "a table; must be 'calibration_value' or 'calibration_age'"),
        (
            "limit",
            "1" + "0" * 400,
            "must be a whole number from -2**63 to 2**63 - 1 (TOML's integer range), not a "
            "whole number of 401 digits",
        ),
    ],
)
def test_the_reported_crashes_give_the_usual_message(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, key: str, value: str, message: str
) -> None:
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path / "no-store"))
    monkeypatch.chdir(tmp_path)
    out = check(check_file(value_check("x", **{key: d.Raw(value)})), "--as-of", AS_OF_TEXT)
    assert out.code == 2
    assert out.stderr.splitlines() == [
        "error: check file checks.toml is not valid:",
        f"  check 'x': key '{key}': {message}",
    ]


def test_the_largest_64_bit_whole_numbers_are_accepted(home: Path) -> None:
    top = str(2**63 - 1)
    out = check_json(
        check_file(
            value_check("x", limit=d.Raw(top)),
            age_check("a", older_than_hours=d.Raw(top), snapshot_max_age_hours=d.Raw(top)),
        )
    )
    assert out.code == 0, out.stderr
    assert out.check("x")["limit"] == 2**63 - 1
