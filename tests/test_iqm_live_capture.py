"""`qivot snapshot capture --provider iqm` (IQM-3), offline and provider-free: a fake client
returns the made-up sets of ``tests/fixtures/iqm_quality_metrics/`` in their JSON form, so
every case runs the same in the IBM, IQM and core-only environments. iqm-client's own client,
models and errors are tested in ``tests/iqm/test_iqm_live_client.py``.

No test connects to anything, and no real token is used: ``TOKEN`` is made up."""

import copy
import dataclasses
import os
import stat
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import iqm_quality_data as q
from qivot.adapters.qiskit_iqm import boundary
from qivot.adapters.qiskit_iqm.capture_checks import (
    NOT_FINALIZED,
    check_architectures,
    check_set,
)
from qivot.adapters.qiskit_iqm.live import (
    READS,
    SERVER_URL,
    CaptureReadError,
    IqmLiveQualityMetricSource,
)
from qivot.cli import providers
from qivot.cli.app import app
from qivot.cli.iqm_capture import PRIVATE_NOTE
from qivot.core.errors import CaptureRejectedError
from qivot.storage.snapshots import SqliteSnapshotRepository

runner = CliRunner()
TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJtYWRlLXVwIn0.c2lnbmF0dXJlLW1hZGUtdXA"
"""A made-up JWT-shaped token."""


def _dynamic(doc: q.Document, *, qubits: list[str] | None = None) -> q.Document:
    arch = q.architecture()
    return {
        "calibration_set_id": doc["describes_id"],
        "qubits": arch["qubits"] if qubits is None else qubits,
        "computational_resonators": arch["computational_resonators"],
        "gates": {},
    }


class FakeClient:
    """Records every attribute the capture touches; only the three reads and close exist."""

    def __init__(self, responses: dict[str, Any], calls: list[str]) -> None:
        self._responses = responses
        self._calls = calls

    def __getattr__(self, name: str) -> Callable[..., Any]:
        self._calls.append(name)
        if name == "close":
            return lambda: None
        if name not in READS:
            raise AssertionError(f"the capture called {name}")
        response = self._responses[name]

        def read() -> Any:
            if isinstance(response, BaseException):
                raise response
            return copy.deepcopy(response)

        return read


@dataclasses.dataclass
class Fake:
    responses: dict[str, Any]
    calls: list[str] = dataclasses.field(default_factory=list)
    built: list[str] = dataclasses.field(default_factory=list)

    def factory(self, device: str) -> FakeClient:
        self.built.append(device)
        return FakeClient(self.responses, self.calls)


def _classify(exc: BaseException) -> CaptureReadError:
    return CaptureReadError("a read failed (test classifier)", type(exc).__name__)


def fake_for(set_name: str = "set_a.short.json", /, **changes: Any) -> Fake:
    doc = q.document(set_name)
    responses: dict[str, Any] = {
        "get_static_quantum_architecture": q.architecture(),
        "get_dynamic_quantum_architecture": _dynamic(doc),
        "get_quality_metric_set": doc,
    }
    responses.update(changes)
    return Fake(responses)


@pytest.fixture
def live(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """A live store folder that does not exist yet, a token variable set to a made-up value,
    the IQM extra reported as installed and no real client."""
    home = tmp_path / "user"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    store = tmp_path / "live-iqm"
    monkeypatch.setenv("QIVOT_HOME", str(store))
    monkeypatch.delenv("QCI_HOME", raising=False)
    monkeypatch.delenv("IQM_TOKENS_FILE", raising=False)
    monkeypatch.delenv("IQM_SERVER_URL", raising=False)
    monkeypatch.setenv("IQM_TOKEN", TOKEN)
    monkeypatch.setattr(
        providers, "IQM", dataclasses.replace(providers.IQM, missing_sdk_modules=lambda: [])
    )
    yield store


def use(monkeypatch: pytest.MonkeyPatch, fake: Fake) -> None:
    monkeypatch.setattr(
        boundary,
        "iqm_live_source",
        lambda: IqmLiveQualityMetricSource(client_factory=fake.factory, classify=_classify),
    )


def capture(*extra: str, code: int = 0) -> tuple[str, str]:
    result = runner.invoke(
        app, ["snapshot", "capture", "--provider", "iqm", "--backend", "garnet", *extra]
    )
    assert result.exit_code == code, (result.exit_code, result.output, result.exception)
    assert TOKEN not in result.output
    return result.stdout, result.stderr


def stored(store: Path) -> list[tuple[str, int]]:
    db = store / "qci.db"
    if not db.exists():
        return []
    repository = SqliteSnapshotRepository(db, read_only=True)
    try:
        return [(i.snapshot_id, i.capture_count) for i in repository.list_snapshots()]
    finally:
        repository.close()


# --- success, storing and output (rules 4, 9 and 10) -------------------------------------------


def test_a_capture_reads_three_times_and_stores_one_snapshot(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = fake_for()
    use(monkeypatch, fake)
    out, err = capture()
    assert fake.built == ["garnet"]
    assert fake.calls == [*READS, "close"]
    snapshot_id = out.strip()
    assert stored(live) == [(snapshot_id, 1)]
    assert err.startswith(
        f"server: {SERVER_URL}\ndevice: garnet\nreading once, read-only, with no retries"
    )
    for line in (
        "New snapshot.",
        "set created:   2030-01-05T08:00:00+00:00 (IQM's time)",
        "set finalized: 2030-01-05T08:00:02+00:00 (IQM's time)",
        "values read: ",
        "listed component metrics with no value: ",
        "names excluded (not on Qivot's list): ",
        PRIVATE_NOTE,
        f"Inspect it with: qivot snapshot show {snapshot_id}",
    ):
        assert line in err
    assert "(Qivot's time)" in err


def test_the_output_counts_read_unavailable_and_excluded_values(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use(monkeypatch, fake_for("set_b.short.json"))
    out, err = capture()
    shown = runner.invoke(app, ["snapshot", "show", out.strip()]).stdout
    read = next(line for line in err.splitlines() if line.startswith("values read: "))
    total = shown.split("metric values on Qivot's list (qivot.iqm.metric_names.1): ")[1]
    assert read.startswith(f"values read: {total.splitlines()[0]} on Qivot's list; 1 of them")
    assert "listed component metrics with no value: 1" in err
    assert "names excluded (not on Qivot's list): 5" in err


def test_the_same_set_twice_is_one_snapshot_with_two_captures(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use(monkeypatch, fake_for())
    first, _ = capture()
    second, err = capture()
    assert first == second
    assert "Content identical to this existing snapshot; recorded one more capture." in err
    assert stored(live) == [(first.strip(), 2)]


def test_an_invalid_set_is_stored_and_marked_invalid(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use(monkeypatch, fake_for("set_invalid.short.json"))
    out, err = capture()
    assert "IQM marked this set invalid: it is stored, and every value is unavailable" in err
    shown = runner.invoke(app, ["snapshot", "show", out.strip()]).stdout
    assert "IQM marked the set invalid: yes (every value is unavailable)" in shown


def test_the_new_store_folder_is_readable_only_by_the_user(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    use(monkeypatch, fake_for())
    capture()
    if os.name == "posix":
        assert stat.S_IMODE(live.stat().st_mode) == 0o700


# --- refused before connecting (rules 2, 5 and 6) ----------------------------------------------


def _refused(monkeypatch: pytest.MonkeyPatch, message: str, store: Path) -> None:
    fake = fake_for()
    use(monkeypatch, fake)
    _, err = capture(code=2)
    assert message in err
    assert "Nothing was read." in err
    assert fake.built == [] and fake.calls == []
    assert "server:" not in err
    assert stored(store) == []


def test_another_server_is_refused(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("IQM_SERVER_URL", "https://example.invalid")
    _refused(monkeypatch, "IQM_SERVER_URL is set to another server", live)


@pytest.mark.parametrize("value", [SERVER_URL, SERVER_URL + "/"])
def test_the_fixed_server_in_the_variable_is_accepted(
    live: Path, monkeypatch: pytest.MonkeyPatch, value: str
) -> None:
    monkeypatch.setenv("IQM_SERVER_URL", value)
    use(monkeypatch, fake_for())
    capture()


def test_no_token_variable_is_refused(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("IQM_TOKEN")
    _refused(monkeypatch, "neither IQM_TOKEN nor IQM_TOKENS_FILE is set", live)


def test_both_token_variables_are_refused(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("IQM_TOKENS_FILE", str(live / "tokens.json"))
    _refused(monkeypatch, "both IQM_TOKEN and IQM_TOKENS_FILE are set", live)


def test_no_live_store_is_refused(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("QIVOT_HOME")
    monkeypatch.setenv("QCI_HOME", str(live))
    _refused(monkeypatch, "live IQM data needs its own store: set QIVOT_HOME", live)


def test_the_default_store_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from qivot.storage.location import store_location

    monkeypatch.delenv("QIVOT_HOME")
    default = store_location().directory
    monkeypatch.setenv("QIVOT_HOME", str(default))
    _refused(monkeypatch, "QIVOT_HOME names the default store", default)


def test_a_store_inside_a_git_repository_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repository = tmp_path / "checkout"
    (repository / ".git").mkdir(parents=True)
    store = repository / "data" / "live"
    monkeypatch.setenv("QIVOT_HOME", str(store))
    _refused(monkeypatch, "QIVOT_HOME is inside a git repository", store)
    assert not store.exists()


def test_a_store_folder_others_can_read_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    if os.name != "posix":
        pytest.skip("POSIX permissions")
    live.mkdir(mode=0o755)
    live.chmod(0o755)
    _refused(monkeypatch, "can be read or entered by other users (mode 755)", live)


def test_a_store_with_another_providers_snapshots_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from qivot.adapters.qiskit_ibm.live import build_captured_calibration
    from qivot.domain.backend import SnapshotSource
    from qivot.services.snapshot_service import SnapshotService

    live.mkdir(mode=0o700)
    live.chmod(0o700)
    repository = SqliteSnapshotRepository(live / "qci.db")
    try:
        SnapshotService(repository).record(
            build_captured_calibration(
                backend_name="ibm_made_up",
                backend_version=None,
                source=SnapshotSource.LIVE_CALIBRATION,
                properties=None,
                configuration=None,
                capture_options={},
                captured_at=q.finalized(q.document("set_a.short.json")),
                environment={},
            )
        )
    finally:
        repository.close()
    fake = fake_for()
    use(monkeypatch, fake)
    _, err = capture(code=2)
    assert "the store already holds snapshots of another provider (qiskit_ibm)" in err
    assert fake.built == []


def test_an_existing_private_iqm_store_is_used(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    use(monkeypatch, fake_for())
    capture()
    use(monkeypatch, fake_for("set_b.short.json"))
    capture()
    assert len(stored(live)) == 2


def test_the_ibm_account_option_is_refused(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = fake_for()
    use(monkeypatch, fake)
    _, err = capture("--account", "someone", code=2)
    assert "--account names a saved IBM account; IQM uses none" in err
    assert fake.built == []


def test_an_unknown_provider_is_refused(live: Path) -> None:
    result = runner.invoke(
        app, ["snapshot", "capture", "--provider", "other", "--backend", "garnet"]
    )
    assert result.exit_code == 2
    assert "--provider must be ibm or iqm, not 'other'" in result.stderr


def test_without_the_iqm_extra_the_command_exits_2(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        providers,
        "IQM",
        dataclasses.replace(providers.IQM, missing_sdk_modules=lambda: ["iqm.iqm_client"]),
    )
    fake = fake_for()
    use(monkeypatch, fake)
    _, err = capture(code=2)
    assert "this command needs the iqm extra: pip install 'qivot[iqm]'" in err
    assert fake.built == []


# --- refused after reading, nothing stored (rule 7 and decision 3) -----------------------------


def _rejected(monkeypatch: pytest.MonkeyPatch, fake: Fake, message: str, store: Path) -> None:
    use(monkeypatch, fake)
    _, err = capture(code=2)
    assert message in err
    assert stored(store) == []


def test_a_set_not_finalized_is_refused(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake = fake_for("set_not_finalized.short.json")
    _rejected(monkeypatch, fake, NOT_FINALIZED, live)
    assert "Try again later." in NOT_FINALIZED


def test_architectures_that_disagree_are_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = q.document("set_a.short.json")
    fake = fake_for(get_dynamic_quantum_architecture=_dynamic(doc, qubits=["QB1", "QB99"]))
    _rejected(monkeypatch, fake, "IQM's static and dynamic architectures disagree", live)


def test_a_calibration_change_between_the_reads_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = q.document("set_b.short.json")
    fake = fake_for(get_dynamic_quantum_architecture=_dynamic(other))
    _rejected(monkeypatch, fake, "IQM's current calibration changed between the reads", live)
    assert fake.calls == [*READS, "close"]


def test_a_set_naming_two_calibration_sets_is_refused() -> None:
    doc = q.document("set_a.short.json")
    doc["describes_id"] = q.document("set_b.short.json")["describes_id"]
    with pytest.raises(CaptureRejectedError, match="names two different calibration sets"):
        check_set(doc, calibration_set_id=doc["describes_id"])


def test_a_dynamic_architecture_with_fewer_components_is_accepted() -> None:
    doc = q.document("set_a.short.json")
    check_architectures(q.architecture(), _dynamic(doc, qubits=["QB1", "QB2"]))


def test_a_dynamic_architecture_without_a_calibration_set_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dynamic = _dynamic(q.document("set_a.short.json"))
    del dynamic["calibration_set_id"]
    fake = fake_for(get_dynamic_quantum_architecture=dynamic)
    _rejected(monkeypatch, fake, "IQM's dynamic architecture names no calibration set", live)


# --- read errors (rule 8) and the token (rule 5) -----------------------------------------------


@pytest.mark.parametrize("method", READS)
def test_a_failed_read_stores_nothing_and_keeps_only_the_error_type(
    live: Path, monkeypatch: pytest.MonkeyPatch, method: str
) -> None:
    class ResponseError(Exception):
        pass

    fake = fake_for(**{method: ResponseError(f"body: Bearer {TOKEN} devices QB-secret")})
    use(monkeypatch, fake)
    _, err = capture(code=1)
    assert "error: a read failed (test classifier) (ResponseError). Nothing was stored." in err
    assert "body" not in err and "QB-secret" not in err
    assert fake.calls[-1] == "close"
    assert stored(live) == []


def test_a_token_in_the_environment_and_in_every_response_never_reaches_the_store(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    doc = q.document("set_a.short.json")
    doc["observations"][0]["dut_field"] = TOKEN
    doc["observations"][1]["unit"] = f"Bearer {TOKEN}"
    arch = q.architecture()
    arch["token"] = TOKEN
    dynamic = _dynamic(doc)
    dynamic["gates"] = {"prx": {"note": TOKEN}}
    use(
        monkeypatch,
        fake_for(
            get_quality_metric_set=doc,
            get_static_quantum_architecture=arch,
            get_dynamic_quantum_architecture=dynamic,
        ),
    )
    out, _ = capture()
    snapshot_id = out.strip()
    assert TOKEN.encode() not in (live / "qci.db").read_bytes()
    for args in (["snapshot", "show", snapshot_id], ["snapshot", "show", snapshot_id, "--json"]):
        result = runner.invoke(app, args)
        assert result.exit_code == 0
        assert TOKEN not in result.output
    shown = runner.invoke(app, ["snapshot", "show", snapshot_id, "--json"]).stdout
    assert '"qci"' in shown and "iqm-client" in shown
    assert "IQM_TOKEN" not in shown


def test_the_rejected_error_is_not_chained_to_the_original(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = fake_for(get_quality_metric_set=RuntimeError(TOKEN))
    source = IqmLiveQualityMetricSource(client_factory=fake.factory, classify=_classify)
    with pytest.raises(CaptureReadError) as caught:
        source.capture("garnet")
    assert caught.value.__cause__ is None
    assert caught.value.__suppress_context__
    assert TOKEN not in str(caught.value)


# --- IBM without the flag (decision 1) ---------------------------------------------------------


def test_the_provider_flag_is_required_for_iqm(live: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Without --provider, a device name never selects IQM: the IBM path runs."""
    from qivot.adapters.qiskit_ibm import live as ibm_live

    def no_ibm_client(*, name: str) -> Any:
        raise RuntimeError("the IBM path was taken; no client is built in tests")

    monkeypatch.setattr(ibm_live, "create_service", no_ibm_client)
    fake = fake_for()
    use(monkeypatch, fake)
    for flag in ([], ["--provider", "ibm"]):
        result = runner.invoke(app, ["snapshot", "capture", "--backend", "garnet", *flag])
        assert fake.built == []
        assert "server:" not in result.output
        assert result.exit_code in (1, 2)
        assert (
            "capture failed: RuntimeError: the IBM path was taken" in result.stderr
            or "this command needs the ibm extra" in result.stderr
        )


# --- the security review's findings ------------------------------------------------------------


def test_a_tilde_in_the_store_variable_is_checked_where_the_store_is_opened(
    live: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """``QIVOT_HOME`` is not "~"-expanded when the store is opened, so the check must not
    expand it either: from inside a git repository, "~/x" is a folder in that repository."""
    repository = tmp_path / "checkout"
    (repository / ".git").mkdir(parents=True)
    monkeypatch.chdir(repository)
    monkeypatch.setenv("QIVOT_HOME", "~/live-iqm")
    _refused(monkeypatch, "QIVOT_HOME is inside a git repository", repository / "~" / "live-iqm")
    assert not (repository / "~").exists()


def test_a_live_iqm_snapshot_is_never_exported_as_a_fixture(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from qivot.core.errors import FixtureExportError
    from qivot.services.snapshot_service import SnapshotService

    use(monkeypatch, fake_for())
    out, _ = capture()
    repository = SqliteSnapshotRepository(live / "qci.db", read_only=True)
    try:
        with pytest.raises(FixtureExportError, match="'qiskit_iqm' are never exported"):
            SnapshotService(repository).export_fixture(
                out.strip(),
                redact=lambda raw: (raw, []),
                secrets=[],
                exportable_providers=("qiskit_ibm",),
            )
    finally:
        repository.close()


# --- the outside check's findings: blank token variables and statuses ---------------------------


@pytest.mark.parametrize("value", ["", " ", "\t \n"])
@pytest.mark.parametrize("name", ["IQM_TOKEN", "IQM_TOKENS_FILE"])
def test_a_blank_token_variable_counts_as_not_set(
    live: Path, monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.delenv("IQM_TOKEN")
    monkeypatch.setenv(name, value)
    _refused(monkeypatch, f"neither IQM_TOKEN nor IQM_TOKENS_FILE is set ({name} is empty)", live)


def test_a_blank_second_token_variable_is_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("IQM_TOKENS_FILE", "  ")
    _refused(monkeypatch, "IQM_TOKENS_FILE is set but empty, which counts as not set", live)


def test_both_token_variables_blank_are_refused(
    live: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("IQM_TOKEN", "")
    monkeypatch.setenv("IQM_TOKENS_FILE", " ")
    _refused(monkeypatch, "(IQM_TOKEN and IQM_TOKENS_FILE are empty)", live)


@pytest.mark.parametrize("status", [300, 301, 302, 303, 304, 307, 308, 399])
def test_every_3xx_status_is_a_refused_redirect(status: int) -> None:
    from qivot.adapters.qiskit_iqm.live import RedirectRefusedError, refuse_redirects_and_errors

    with pytest.raises(RedirectRefusedError) as caught:
        refuse_redirects_and_errors(status)
    assert caught.value.status == status


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (400, "SERVER"),
        (401, "REJECTED"),
        (403, "REJECTED"),
        (404, "NOT_FOUND"),
        (429, "RATE"),
        (500, "SERVER"),
        (503, "SERVER"),
    ],
)
def test_an_error_status_keeps_only_its_code(status: int, expected: str) -> None:
    from qivot.adapters.qiskit_iqm import live as live_module

    with pytest.raises(live_module.HttpStatusError) as caught:
        live_module.refuse_redirects_and_errors(status)
    assert caught.value.status == status
    messages = {
        "SERVER": live_module.SERVER_ERROR,
        "REJECTED": live_module.REJECTED_TOKEN,
        "NOT_FOUND": live_module.NOT_FOUND,
        "RATE": live_module.RATE_LIMITED,
    }
    assert live_module.status_message(status) == messages[expected]


@pytest.mark.parametrize("status", [200, 201, 204, 299])
def test_a_success_status_passes_through(status: int) -> None:
    from qivot.adapters.qiskit_iqm.live import refuse_redirects_and_errors

    refuse_redirects_and_errors(status)
