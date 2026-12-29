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
from qivot.cli import providers
from qivot.cli.app import app
from qivot.cli.providers import (
    IBM,
    AmbiguousBackendError,
    Provider,
    calibration_readers,
    provider_for_backend,
    withheld_resource_comparisons,
)
from qivot.core.ports import ProviderAdapter
from qivot.storage.sqlite import SqliteRunRepository

runner = CliRunner()


def stub_provider(
    provider_id: str,
    names: frozenset[str],
    *,
    missing: tuple[str, ...] = (),
    ignored_by: str | None = None,
    lists: bool | None = None,
) -> Provider:
    def lists_backend(name: str) -> bool | None:
        return lists if lists is not None else name in names

    def adapter() -> ProviderAdapter:
        return StubAdapter()

    return Provider(
        provider_id=provider_id,
        extra=f"{provider_id}x",
        missing_sdk_modules=lambda: list(missing),
        lists_backend=lists_backend,
        adapter=adapter,
        simulator_seed_ignored_by=lambda _name: ignored_by,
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
    assert withheld_resource_comparisons([A, IBM]) == {}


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


IGNORING = stub_provider("prov_i", frozenset({"i_fake"}), ignored_by="stubpkg 1.0")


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
        "error: i_fake ignores a simulator seed in stubpkg 1.0; remove --seed-simulator\n"
    )
    assert digest(store) == before


def test_seed_on_a_backend_that_ignores_a_simulator_seed_sets_the_transpiler_seed_only(
    store: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    register(monkeypatch, IGNORING)
    result = runner.invoke(app, ["run", "absent.py", "--backend", "i_fake", "--seed", "7"])
    assert result.exit_code == 0, result.output
    assert result.stderr.startswith(
        "note: i_fake ignores a simulator seed (stubpkg 1.0); --seed set the transpiler seed "
        "only; no simulator seed is recorded\n"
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


def test_the_registry_lists_iqm_with_its_withheld_reason() -> None:
    assert providers.IQM in providers.PROVIDERS
    assert provider_for_backend("iqm_fake_garnet") is providers.IQM
    assert withheld_resource_comparisons() == {
        "qiskit_iqm": "IQM physical resources are compared by name from IQM-1b"
    }
    assert providers.IQM.simulator_seed_ignored_by("iqm_fake_garnet") == "iqm-client 37.1.1"
    assert IBM.simulator_seed_ignored_by("fake_fez") is None
