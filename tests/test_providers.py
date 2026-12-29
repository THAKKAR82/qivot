"""The provider registry (ADR 0014, fixes F4 and F9), with stub providers: no provider SDK."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

from conftest import StubAdapter, make_run
from qivot.adapters.qiskit_iqm import backends as iqm_backends
from qivot.cli import providers
from qivot.cli.app import app
from qivot.cli.providers import (
    IBM,
    AmbiguousBackendError,
    Provider,
    calibration_readers,
    component_names,
    provider_for_backend,
    unlisted_backend_message,
)
from qivot.core.ports import ProviderAdapter
from qivot.storage.sqlite import SqliteRunRepository

runner = CliRunner()


def stub_provider(
    provider_id: str,
    names: frozenset[str],
    *,
    missing: tuple[str, ...] = (),
    seed_reason: str | None = None,
    lists: bool | None = None,
) -> Provider:
    def lists_backend(name: str) -> bool | None:
        return lists if lists is not None else name in names

    def adapter() -> ProviderAdapter:
        return StubAdapter()

    return Provider(
        provider_id=provider_id,
        label=provider_id.upper(),
        extra=f"{provider_id}x",
        missing_sdk_modules=lambda: list(missing),
        lists_backend=lists_backend,
        adapter=adapter,
        simulator_seed_reason=lambda _name: seed_reason,
        listed_backends=lambda: tuple(sorted(names)),
    )


A = stub_provider("prov_a", frozenset({"a_fake", "shared"}))
B = stub_provider("prov_b", frozenset({"b_fake", "shared"}))


def test_a_name_selects_the_provider_that_lists_it() -> None:
    assert provider_for_backend("a_fake", [A, B], default=IBM) is A
    assert provider_for_backend("b_fake", [A, B], default=IBM) is B


def test_a_name_no_provider_lists_goes_to_the_default() -> None:
    assert provider_for_backend("nowhere", [A, B], default=IBM) is IBM


def test_a_list_that_cannot_be_read_is_not_a_claim() -> None:
    unknown = stub_provider("prov_u", frozenset(), lists=None)
    assert provider_for_backend("a_fake", [unknown, A], default=IBM) is A


def test_a_name_listed_by_two_providers_is_refused() -> None:
    with pytest.raises(AmbiguousBackendError, match=r"'shared' is listed by more than one"):
        provider_for_backend("shared", [A, B], default=IBM)


def test_maps_hold_only_the_providers_that_give_a_support() -> None:
    assert list(calibration_readers([A, IBM])) == ["qiskit_ibm"]
    assert calibration_readers([A, B]) == {}
    assert component_names([A, IBM]) == {}


def test_the_registry_lists_ibm_as_the_default() -> None:
    assert providers.DEFAULT is IBM
    assert IBM in providers.PROVIDERS
    assert IBM.extra_message == "this command needs the ibm extra: pip install 'qivot[ibm]'"


# --- qivot run through the registry --------------------------------------------------------


@pytest.fixture
def store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def register(monkeypatch: pytest.MonkeyPatch, *registered: Provider) -> None:
    monkeypatch.setattr(providers, "PROVIDERS", registered)


def digest(store: Path) -> str:
    return hashlib.sha256((store / "qci.db").read_bytes()).hexdigest()


def seeded_store(store: Path) -> str:
    store.mkdir()
    repository = SqliteRunRepository(store / "qci.db")
    repository.save(make_run())
    repository.close()
    return digest(store)


def stored(store: Path, run_id: str) -> dict[str, object]:
    repository = SqliteRunRepository(store / "qci.db", read_only=True)
    try:
        return json.loads(repository.get(run_id).model_dump_json())  # type: ignore[no-any-return]
    finally:
        repository.close()


def test_run_refuses_a_name_listed_by_two_providers(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, A, B)
    result = runner.invoke(app, ["run", "absent.py", "--backend", "shared"])
    assert result.exit_code == 2
    assert "'shared' is listed by more than one provider (prov_a, prov_b)" in result.stderr
    assert not store.exists()


def test_run_without_the_providers_extra_exits_2_with_its_install_line(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, stub_provider("prov_m", frozenset({"m_fake"}), missing=("m_sdk",)))
    result = runner.invoke(app, ["run", "absent.py", "--backend", "m_fake"])
    assert result.exit_code == 2
    assert result.stderr == (
        "error: this command needs the prov_mx extra: pip install 'qivot[prov_mx]'\n"
    )
    assert not store.exists()


IGNORING = stub_provider(
    "prov_i", frozenset({"i_fake"}), seed_reason="the fake ignores a simulator seed (stubpkg 1.0)"
)


@pytest.mark.parametrize("seed_args", [[], ["--seed", "7"]])
def test_an_explicit_simulator_seed_on_a_backend_that_ignores_it_exits_2_before_loading(
    store: Path, monkeypatch: pytest.MonkeyPatch, seed_args: list[str]
) -> None:
    register(monkeypatch, IGNORING)
    before = seeded_store(store)
    result = runner.invoke(
        app,
        ["run", "absent.py", "--backend", "i_fake", *seed_args, "--seed-simulator", "3"],
    )
    assert result.exit_code == 2
    assert result.stderr == (
        "error: i_fake: the fake ignores a simulator seed (stubpkg 1.0); remove --seed-simulator\n"
    )
    assert digest(store) == before


def test_seed_on_a_backend_that_ignores_a_simulator_seed_sets_the_transpiler_seed_only(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, IGNORING)
    result = runner.invoke(app, ["run", "absent.py", "--backend", "i_fake", "--seed", "7"])
    assert result.exit_code == 0, result.output
    assert result.stderr.startswith(
        "note: i_fake: the fake ignores a simulator seed (stubpkg 1.0); --seed set the "
        "transpiler seed only; no simulator seed is recorded\n"
    )
    record = stored(store, result.stdout.strip())
    assert record["compilation"]["config"]["seed_transpiler"] == 7  # type: ignore[index]
    assert record["execution"]["config"]["seed_simulator"] is None  # type: ignore[index]


def test_no_note_without_seed_on_a_backend_that_ignores_a_simulator_seed(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, IGNORING)
    result = runner.invoke(
        app, ["run", "absent.py", "--backend", "i_fake", "--seed-transpiler", "5"]
    )
    assert result.exit_code == 0, result.output
    assert "note:" not in result.stderr
    record = stored(store, result.stdout.strip())
    assert record["compilation"]["config"]["seed_transpiler"] == 5  # type: ignore[index]
    assert record["execution"]["config"]["seed_simulator"] is None  # type: ignore[index]


def test_seed_on_a_backend_that_honors_it_seeds_both_stages(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, A)
    result = runner.invoke(app, ["run", "absent.py", "--backend", "a_fake", "--seed", "7"])
    assert result.exit_code == 0, result.output
    assert "note:" not in result.stderr
    record = stored(store, result.stdout.strip())
    assert record["compilation"]["config"]["seed_transpiler"] == 7  # type: ignore[index]
    assert record["execution"]["config"]["seed_simulator"] == 7  # type: ignore[index]


# --- the IQM entry, with the IQM SDK blocked ----------------------------------------------

SRC = Path(__file__).resolve().parents[1] / "src"
BLOCKED_LAUNCH = (
    "import sys\n"
    "sys.modules['iqm'] = None\n"
    "from qivot.cli.app import main\n"
    "sys.argv = ['qivot', *sys.argv[1:]]\n"
    "main()\n"
)


def test_iqm_fake_garnet_without_the_iqm_extra_exits_2_before_any_store_exists(
    tmp_path: Path,
) -> None:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "PYTHONPATH": str(SRC),
        "HOME": str(tmp_path),
        "QIVOT_HOME": str(tmp_path / "store"),
    }
    if (systemroot := os.environ.get("SYSTEMROOT")) is not None:
        env["SYSTEMROOT"] = systemroot
    out = subprocess.run(
        [sys.executable, "-c", BLOCKED_LAUNCH, "run", "absent.py", "--backend", "iqm_fake_garnet"],
        capture_output=True,
        text=True,
        env=env,
        cwd=tmp_path,
        timeout=300,
        check=False,
    )
    assert out.returncode == 2
    assert out.stderr == "error: this command needs the iqm extra: pip install 'qivot[iqm]'\n"
    assert not (tmp_path / "store").exists()


def test_the_registry_names_iqm_components_and_reads_the_fake_profile() -> None:
    # IQM-1b removed the IQM-1a withholding: IQM components are compared by name.
    assert providers.IQM in providers.PROVIDERS
    assert provider_for_backend("iqm_fake_garnet") is providers.IQM
    names = component_names()
    assert list(names) == ["qiskit_iqm"]
    assert names["qiskit_iqm"].method == "qiskit_iqm.component_names.v1"
    assert type(calibration_readers()["qiskit_iqm"]).__name__ == "IqmFakeProfileReader"
    assert IBM.simulator_seed_reason("fake_fez") is None
    assert providers.IQM.simulator_seed_reason("fake_fez") is None


# --- names no provider lists (IQM-1b, build item 5) ---------------------------------------

DEFAULT_MISSING = stub_provider("prov_d", frozenset({"d_fake"}), missing=("d_sdk",), lists=None)
OTHER_INSTALLED = stub_provider("prov_o", frozenset({"o_fake_1", "o_fake_2"}))


def test_an_unlisted_name_without_the_defaults_sdk_lists_this_environments_names() -> None:
    message = unlisted_backend_message(
        "o_fake_typo", [DEFAULT_MISSING, OTHER_INSTALLED], default=DEFAULT_MISSING
    )
    assert message == (
        "unknown backend 'o_fake_typo' in this environment, which supports: o_fake_1, o_fake_2. "
        "PROV_D backend names need a separate environment with the prov_dx extra."
    )
    assert "pip install" not in message


def test_no_unlisted_message_when_the_default_handles_the_name_as_before() -> None:
    installed_default = stub_provider("prov_d", frozenset({"d_fake"}), lists=False)
    assert unlisted_backend_message("x", [installed_default, A], default=installed_default) is None
    # No other provider installed: the default's extra message stays, as before IQM-1b.
    missing_other = stub_provider("prov_o", frozenset({"o_fake"}), missing=("o_sdk",))
    assert unlisted_backend_message("x", [DEFAULT_MISSING, missing_other], DEFAULT_MISSING) is None
    # A listed name is never "unknown".
    assert unlisted_backend_message("o_fake_1", [DEFAULT_MISSING, OTHER_INSTALLED]) is None


def test_run_with_an_unlisted_name_exits_2_with_the_supported_names(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, DEFAULT_MISSING, OTHER_INSTALLED)
    monkeypatch.setattr(providers, "DEFAULT", DEFAULT_MISSING)
    result = runner.invoke(app, ["run", "absent.py", "--backend", "o_fake_typo"])
    assert result.exit_code == 2
    assert "supports: o_fake_1, o_fake_2" in result.stderr
    assert "pip install" not in result.stderr
    assert not store.exists()


# --- the simulator-seed reason names the installed iqm-client (build item 7) ---------------


def test_the_seed_reason_on_the_checked_version(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(iqm_backends, "installed_client_version", lambda: "37.1.1")
    assert providers.IQM.simulator_seed_reason("iqm_fake_garnet") == (
        "the fake ignores a simulator seed (checked on the installed iqm-client 37.1.1)"
    )


def test_the_seed_reason_on_an_unchecked_version_claims_nothing_about_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(iqm_backends, "installed_client_version", lambda: "37.4.0")
    reason = providers.IQM.simulator_seed_reason("iqm_deneb_typo")
    assert reason is None
    reason = providers.IQM.simulator_seed_reason("iqm_fake_deneb")
    assert reason == (
        "the fake ignored a simulator seed on iqm-client 37.1.1, the only version checked; the "
        "installed iqm-client 37.4.0 was not checked, so Qivot neither applies nor records one"
    )
    assert iqm_backends.simulator_seed_note("iqm_fake_deneb") == (
        f"iqm_fake_deneb: {reason}; no simulator seed is recorded"
    )
