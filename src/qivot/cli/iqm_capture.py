"""What `qivot snapshot capture --provider iqm` checks before it connects, and what it prints
after a capture (IQM-3; ADR 0014, "Decision of 2026-12-30"). SDK-free.

Live IQM data goes in its own store. The command refuses unless ``QIVOT_HOME`` is set, names
neither the per-user default store nor the R1b one, and is not inside a git repository; a
store that already holds another provider's snapshots is refused; a new store folder is
created readable only by the user, and an existing folder that others can read or enter is
refused. Of a token variable's value Qivot checks only whether it is blank (empty or only
whitespace, which counts as not set); the value is never kept, logged or printed.
"""

import os
import stat
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from qivot.adapters.qiskit_iqm.adapter_ids import PROVIDER_ID
from qivot.adapters.qiskit_iqm.extra import TOKEN_VARIABLES
from qivot.adapters.qiskit_iqm.live import SERVER_URL
from qivot.adapters.qiskit_iqm.observations import MISSING_REASON, QualityMetricIndex
from qivot.adapters.qiskit_iqm.quality_metrics import set_times
from qivot.domain.snapshot import CalibrationSnapshot
from qivot.storage.location import (
    DB_FILENAME,
    HOME_VARIABLE,
    R1B_DATA_DIRECTORY,
    store_location,
    user_data_directory,
)

SERVER_VARIABLE = "IQM_SERVER_URL"
PRIVATE_NOTE = (
    "Live IQM data: for private use on this computer only, until IQM agrees in writing. Do not "
    "commit, publish, share or show it, and do not let an AI agent or MCP feature read this "
    "store (ADR 0014, Decision of 2026-12-30)."
)


class LiveStoreRefusedError(Exception):
    """A check before connecting failed. The message is Qivot's own."""


@dataclass(frozen=True)
class Preflight:
    directory: Path
    """The live store's directory, absolute and resolved."""
    creates_directory: bool


def _is_set(environ: Mapping[str, str], name: str) -> bool:
    return name in environ


def check_server(environ: Mapping[str, str]) -> None:
    if not _is_set(environ, SERVER_VARIABLE):
        return
    if environ[SERVER_VARIABLE].rstrip("/") != SERVER_URL:
        raise LiveStoreRefusedError(
            f"{SERVER_VARIABLE} is set to another server than {SERVER_URL}; Qivot connects only "
            f"to {SERVER_URL}. Unset it (unset {SERVER_VARIABLE}) and run the capture again. "
            "Nothing was read."
        )


def _blank(environ: Mapping[str, str], name: str) -> bool:
    """Whether a set variable's value is empty or only whitespace. Only that is checked; the
    value itself is never kept, logged or printed."""
    return not environ[name].strip()


def check_token(environ: Mapping[str, str]) -> None:
    """Exactly one token variable must be set to a value that is not blank. A blank one counts
    as not set, and while it is set at all it is refused: iqm-client would see it too."""
    present = [name for name in TOKEN_VARIABLES if _is_set(environ, name)]
    blank = [name for name in present if _blank(environ, name)]
    found = [name for name in present if name not in blank]
    if not found:
        empty = (
            f" ({' and '.join(blank)} {'is' if len(blank) == 1 else 'are'} empty)" if blank else ""
        )
        raise LiveStoreRefusedError(
            f"neither IQM_TOKEN nor IQM_TOKENS_FILE is set{empty}; an empty value counts as not "
            "set. iqm-client reads the token from one of them, and Qivot never takes a token "
            "itself. Nothing was read."
        )
    if blank:
        raise LiveStoreRefusedError(
            f"{' and '.join(blank)} is set but empty, which counts as not set; iqm-client would "
            f"still see it beside {found[0]}. Unset it (unset {blank[0]}). Nothing was read."
        )
    if len(found) > 1:
        raise LiveStoreRefusedError(
            "both IQM_TOKEN and IQM_TOKENS_FILE are set; iqm-client accepts only one. Unset one "
            "of them. Nothing was read."
        )


def _git_repository(directory: Path) -> Path | None:
    for folder in (directory, *directory.parents):
        if (folder / ".git").exists():
            return folder
    return None


def check_store(
    environ: Mapping[str, str],
    *,
    home: Path | None = None,
    platform: str | None = None,
    other_providers: Callable[[Path], list[str]],
) -> Preflight:
    """``other_providers`` lists the providers of the snapshots in an existing store file."""
    location = store_location(platform=platform, environ=environ, home=home)
    if location.source != HOME_VARIABLE:
        raise LiveStoreRefusedError(
            f"live IQM data needs its own store: set {HOME_VARIABLE} to a folder of its own, "
            "outside any git repository. Nothing was read."
        )
    # The directory the store is opened in (``store_location``, as every command uses it),
    # resolved only to compare: a "~" is not expanded there, so it is not expanded here.
    directory = location.directory.resolve()
    home = home or Path.home()
    platform = sys.platform if platform is None else platform
    defaults = {
        user_data_directory(platform, environ, home).absolute().resolve(),
        user_data_directory(platform, environ, home, R1B_DATA_DIRECTORY).absolute().resolve(),
    }
    if directory in defaults:
        raise LiveStoreRefusedError(
            f"{HOME_VARIABLE} names the default store; live IQM data needs a store of its own. "
            "Nothing was read."
        )
    repository = _git_repository(directory)
    if repository is not None:
        raise LiveStoreRefusedError(
            f"{HOME_VARIABLE} is inside a git repository ({repository}); live IQM data must "
            "never be committed. Choose a folder outside it. Nothing was read."
        )
    if directory.exists():
        if not directory.is_dir():
            raise LiveStoreRefusedError(f"{HOME_VARIABLE} is not a folder. Nothing was read.")
        mode = stat.S_IMODE(directory.stat().st_mode)
        if os.name == "posix" and mode & 0o077:
            raise LiveStoreRefusedError(
                f"the store folder can be read or entered by other users (mode {mode:o}); "
                f'make it private with: chmod 700 "{directory}". Nothing was read.'
            )
        db = directory / DB_FILENAME
        others = sorted(set(other_providers(db)) - {PROVIDER_ID}) if db.is_file() else []
        if others:
            raise LiveStoreRefusedError(
                f"the store already holds snapshots of another provider ({', '.join(others)}); "
                "live IQM data needs a store of its own. Nothing was read."
            )
        return Preflight(directory, creates_directory=False)
    return Preflight(directory, creates_directory=True)


def _count(snapshot: CalibrationSnapshot) -> tuple[int, int, int, int]:
    """Listed values read, the unavailable ones among them, excluded names, and listed
    component metrics with no value."""
    index = QualityMetricIndex.from_raw(snapshot.provider_raw)
    tables = [*index.component_values.values(), *index.gate_values.values()]
    values = [index.value(found) for table in tables for found in table.values()]
    missing = sum(
        1
        for name, kind in index.kinds.items()
        for v in index.component(name, kind)
        if v.unusable_reason == MISSING_REASON
    )
    unavailable = sum(v.reason is not None for v in values)
    return len(values), unavailable, len(index.unlisted), missing


def _when(value: datetime | None, problem: str | None) -> str:
    return value.isoformat() if value is not None else f"unknown (it {problem})"


def stored_lines(
    snapshot: CalibrationSnapshot, *, created: bool, captured_at: datetime
) -> list[str]:
    """What the command prints after a capture (to stderr; the ID goes to stdout)."""
    times = set_times(snapshot)
    read, unavailable, excluded, missing = _count(snapshot)
    if times is None:
        created_text = finalized_text = "unknown"
    else:
        created_text = _when(times.created_at, times.created_problem)
        finalized_text = (
            "not finalized"
            if times.finalized_at is None and times.finalized_problem == "is missing"
            else _when(times.finalized_at, times.finalized_problem)
        )

    invalid = QualityMetricIndex.from_raw(snapshot.provider_raw).set_invalid
    lines = [
        "New snapshot."
        if created
        else "Content identical to this existing snapshot; recorded one more capture.",
        f"device: {snapshot.backend_name}",
        f"set created:   {created_text} (IQM's time)",
        f"set finalized: {finalized_text} (IQM's time)",
        f"captured at:   {captured_at.isoformat()} (Qivot's time)",
        f"values read: {read} on Qivot's list; {unavailable} of them unavailable",
        f"listed component metrics with no value: {missing}",
        f"names excluded (not on Qivot's list): {excluded}",
    ]
    if invalid:
        lines.append("IQM marked this set invalid: it is stored, and every value is unavailable")
    lines += [PRIVATE_NOTE, f"Inspect it with: qivot snapshot show {snapshot.snapshot_id}"]
    return lines
