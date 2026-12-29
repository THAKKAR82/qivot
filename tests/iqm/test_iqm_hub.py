"""The hub runs an IQM workload in the IQM environment (IQM-1b, F5)."""

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import qivot.cli.app as cli
import qivot.cli.interactive as interactive
from qivot.cli.app import app

pytestmark = pytest.mark.iqm

ROOT = Path(__file__).resolve().parents[2]
BELL = ROOT / "examples" / "bell.py"
ENTER, ESC = "ENTER", "ESC"


def typed(text: str) -> list[str]:
    return [*text, ENTER]


class Hub:
    """The real hub, driven by a key list; output views and prompts are recorded."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.screens: list[str] = []
        self.outputs: list[tuple[str, str]] = []
        self.prompts: list[str] = []
        captured: list[interactive.Action] = []
        real_run = interactive.run_interactive
        monkeypatch.setattr(interactive, "run_interactive", lambda value: captured.extend(value))
        cli.interactive_hub()
        monkeypatch.setattr(interactive, "run_interactive", real_run)
        self.actions = captured
        outputs, prompts = self.outputs, self.prompts
        monkeypatch.setattr(
            interactive.InteractiveUI,
            "show_output",
            lambda _self, title, output: outputs.append((title, output)),
        )
        real_prompt = interactive.InteractiveUI.prompt

        def prompt(ui: interactive.InteractiveUI, label: str, default: str | None = None) -> Any:
            prompts.append(f"{label} [{default}]" if default is not None else label)
            return real_prompt(ui, label, default)

        monkeypatch.setattr(interactive.InteractiveUI, "prompt", prompt)

    def drive(self, keys: Sequence[str]) -> "Hub":
        remaining = iter(keys)
        interactive.run_interactive(
            self.actions,
            key_reader=lambda: next(remaining),
            writer=self.screens.append,
            height=40,
        )
        return self


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "store"
    monkeypatch.setenv("QIVOT_HOME", str(home))
    return home


def test_the_hub_runs_an_iqm_workload_and_asks_only_for_the_transpiler_seed(
    home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    keys = [
        ENTER,  # Run workload
        *typed(str(BELL)),
        ENTER,  # the suggested backend
        *typed("7"),  # transpiler seed
        ENTER,  # shots
        ENTER,  # optimization level
        ENTER,  # entrypoint
        ENTER,  # tags
        *typed("y"),
        "q",
    ]
    hub = Hub(monkeypatch).drive(keys)
    assert hub.prompts == [
        "Workload Python file",
        "Backend [iqm_fake_garnet]",
        "Transpiler seed (optional)",
        "Shots [1000]",
        "Optimization level [2]",
        "Workload entrypoint [build]",
        "Tags key=value separated by semicolons (optional)",
        "This will execute the workload and record a run. Continue? (y to confirm) [n]",
    ]
    [(title, output)] = hub.outputs
    assert title == "Run result"
    assert "note: iqm_fake_garnet: the fake ignores a simulator seed" in output
    assert "Run succeeded." in output
    run_id = output.splitlines()[1]
    shown = CliRunner().invoke(app, ["show", run_id, "--json"])
    record = json.loads(shown.stdout)
    assert record["backend"]["name"] == "iqm_fake_garnet"
    assert record["compilation"]["config"]["seed_transpiler"] == 7
    assert record["execution"]["config"]["seed_simulator"] is None


@pytest.mark.parametrize("backend", ["fake_fez", "iqm_fake_garnett"])
def test_an_unsupported_name_stops_after_the_backend_prompt(
    home: Path, monkeypatch: pytest.MonkeyPatch, backend: str
) -> None:
    hub = Hub(monkeypatch).drive([ENTER, *typed(str(BELL)), *typed(backend), "q"])
    [(title, output)] = hub.outputs
    assert title == "Run result"
    assert output.startswith(f"error: unknown backend {backend!r} in this environment")
    assert "IBM backend names need a separate environment with the ibm extra." in output
    assert hub.prompts == ["Workload Python file", "Backend [iqm_fake_garnet]"]
    assert not home.exists()
