"""``qivot doctor``: local checks of the installation and the store (ADR 0009, section 4).

Each check reports one line, ``ok``, ``note`` or ``problem``. Nothing here makes a network
call, constructs an IBM client or writes a file: stores are opened read-only (SQLite
``mode=ro``), and the saved-account check reads only account names. Every input is injected
through ``DoctorInputs``, so tests replace the account lister and the environment.
"""

import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib import metadata
from pathlib import Path
from typing import Literal

import qivot
from qivot.adapters.qiskit_ibm import extra
from qivot.adapters.qiskit_ibm import live as ibm_live
from qivot.adapters.qiskit_iqm import backends as iqm_backends
from qivot.adapters.qiskit_iqm import extra as iqm_extra
from qivot.core.errors import DamagedStoreError, SchemaVersionError
from qivot.storage.location import DB_FILENAME, StoreLocation, legacy_stores, store_location
from qivot.storage.snapshots import snapshot_store_summary
from qivot.storage.sqlite import run_store_summary

Outcome = Literal["ok", "note", "problem"]
VersionLookup = Callable[[str], str | None]
AccountLister = Callable[[], list[str] | None]
"""Saved account names, or None when there is no account file."""

DISTRIBUTION = "qivot"
CORE_DISTRIBUTIONS = ("pydantic", "typer", "sqlalchemy", "numpy", "openqasm3")
TESTED_PYTHON = ((3, 12), (3, 13))


@dataclass(frozen=True)
class Check:
    outcome: Outcome
    name: str
    detail: str

    def line(self) -> str:
        return f"{self.outcome:<7}  {self.name}: {self.detail}"


@dataclass(frozen=True)
class DoctorInputs:
    python_version: tuple[int, int, int]
    version_of: VersionLookup
    """Installed version of a distribution, or None."""
    missing_sdk_modules: Callable[[], list[str]]
    account_lister: AccountLister
    location: StoreLocation
    legacy: list[Path]
    """Stores from earlier versions (``legacy_stores``): ``./.qci`` and the R1b per-user ``qci``
    directory, each when its ``qci.db`` exists and neither home variable is set."""
    missing_iqm_modules: Callable[[], list[str]] = iqm_extra.missing_sdk_modules
    """The IQM SDK modules that cannot be found (IQM-1b, F5)."""
    variable_is_set: Callable[[str], bool] = lambda name: name in os.environ
    """Whether an environment variable is set. Only the name is looked up, never the value."""


def installed_version(distribution: str) -> str | None:
    try:
        return metadata.version(distribution)
    except metadata.PackageNotFoundError:
        return None


def default_inputs() -> DoctorInputs:
    v = sys.version_info
    return DoctorInputs(
        python_version=(v.major, v.minor, v.micro),
        version_of=installed_version,
        missing_sdk_modules=extra.missing_sdk_modules,
        account_lister=ibm_live.saved_account_names,
        location=store_location(),
        legacy=legacy_stores(Path.cwd()),
    )


def check_python(version: tuple[int, int, int]) -> Check:
    text = ".".join(str(part) for part in version)
    if version[:2] in TESTED_PYTHON:
        return Check("ok", "Python", text)
    if version[:2] > (3, 12):
        return Check("note", "Python", f"{text} (untested; Qivot is tested on 3.12 and 3.13)")
    return Check("problem", "Python", f"{text} (Qivot needs 3.12 or later)")


def check_package(version_of: VersionLookup) -> Check:
    installed = version_of(DISTRIBUTION)
    if installed == qivot.__version__:
        return Check("ok", "package", f"{DISTRIBUTION} {installed}")
    found = f"{DISTRIBUTION} {installed}" if installed else f"no {DISTRIBUTION} distribution"
    return Check(
        "problem",
        "package",
        f"{found}, but the imported qivot is {qivot.__version__} (a stale or mixed install; "
        f"reinstall {DISTRIBUTION})",
    )


def check_core(version_of: VersionLookup) -> Check:
    versions = {name: version_of(name) for name in CORE_DISTRIBUTIONS}
    missing = [name for name, v in versions.items() if v is None]
    if missing:
        return Check("problem", "core dependencies", f"missing {', '.join(missing)}")
    return Check(
        "ok", "core dependencies", ", ".join(f"{name} {v}" for name, v in versions.items())
    )


def check_ibm_extra(missing_modules: list[str], version_of: VersionLookup) -> Check:
    if not missing_modules:
        return Check(
            "ok",
            "ibm extra",
            ", ".join(f"{name} {version_of(name)}" for name in extra.SDK_DISTRIBUTIONS),
        )
    # qiskit_ibm_runtime is the module only the ibm extra brings: qiskit and qiskit_aer are
    # also installed by the iqm extra (ADR 0014, section a), so without qiskit_ibm_runtime
    # the ibm extra is not installed, not partly installed.
    if extra.EXTRA_ONLY_MODULE in missing_modules:
        return Check(
            "note",
            "ibm extra",
            f"not installed; {', '.join(extra.EXTRA_COMMANDS)} need it: pip install 'qivot[ibm]'",
        )
    return Check(
        "problem",
        "ibm extra",
        f"partly installed, {', '.join(missing_modules)} missing: pip install 'qivot[ibm]'",
    )


def check_iqm_extra(missing_modules: list[str], version_of: VersionLookup) -> Check:
    """The iqm extra (IQM-1b, F5). It cannot share an environment with the ibm extra (ADR
    0014, section a), so a note in one environment is expected for the other extra."""
    name = "iqm extra"
    if not missing_modules:
        versions = ", ".join(f"{d} {version_of(d)}" for d in iqm_extra.SDK_DISTRIBUTIONS)
        client = version_of(iqm_backends.CLIENT_DISTRIBUTION)
        if client != iqm_backends.SEED_CHECKED_ON:
            return Check(
                "note",
                name,
                f"{versions}; Qivot was checked with iqm-client {iqm_backends.SEED_CHECKED_ON} "
                "only",
            )
        return Check("ok", name, versions)
    if all(m in missing_modules for m in iqm_extra.EXTRA_ONLY_MODULES):
        return Check(
            "note",
            name,
            "not installed; qivot run on IQM fakes needs it, in an environment of its own "
            "(it cannot share one with the ibm extra): pip install 'qivot[iqm]'",
        )
    return Check(
        "problem",
        name,
        f"partly installed, {', '.join(missing_modules)} missing: pip install 'qivot[iqm]'",
    )


def check_iqm_token(variable_is_set: Callable[[str], bool]) -> Check:
    """Whether an IQM token variable is set (F5). The value is never read."""
    name = "IQM token"
    found = [v for v in iqm_extra.TOKEN_VARIABLES if variable_is_set(v)]
    if not found:
        return Check(
            "ok",
            name,
            f"{' and '.join(iqm_extra.TOKEN_VARIABLES)} not set; only qivot snapshot capture "
            "--provider iqm needs one",
        )
    return Check(
        "note",
        name,
        f"{', '.join(found)} set (the value is not read); only qivot snapshot capture "
        "--provider iqm uses it",
    )


def check_account(extra_check: Check, lister: AccountLister) -> Check:
    name = "saved IBM account"
    if extra_check.outcome != "ok":
        return Check("note", name, "not checked: the ibm extra is not installed")
    try:
        names = lister()
    except Exception as exc:
        # Only the type: the message could quote the account file.
        return Check("problem", name, f"the account file cannot be read ({type(exc).__name__})")
    if names is None:
        return Check(
            "note",
            name,
            "no account file; qivot snapshot capture and backfill for IBM need an account saved "
            "with QiskitRuntimeService.save_account (IQM uses no saved account)",
        )
    if ibm_live.DEFAULT_ACCOUNT in names:
        return Check("ok", name, ibm_live.DEFAULT_ACCOUNT)
    saved = ", ".join(names) if names else "none"
    return Check(
        "note",
        name,
        f"no account named {ibm_live.DEFAULT_ACCOUNT}; saved accounts: {saved} "
        "(select one with --account NAME)",
    )


def store_health(db: Path) -> list[tuple[Outcome, str]]:
    """Runs, then snapshots: ``(ok, "empty" or "healthy, ...")`` or ``(problem, ...)``."""
    found: list[tuple[Outcome, str]] = []
    for label, summarize in (("runs", run_store_summary), ("snapshots", snapshot_store_summary)):
        try:
            summary = summarize(db)
        except DamagedStoreError as exc:
            found.append(("problem", f"{label} damaged: {exc}"))
            continue
        except SchemaVersionError as exc:
            found.append(("problem", f"{label} other schema version: {exc}"))
            continue
        if summary is None:
            found.append(("ok", f"{label} empty"))
        else:
            version, count = summary
            found.append(("ok", f"{label} healthy, schema version {version}, {count} {label}"))
    return found


def check_store(location: StoreLocation) -> list[Check]:
    where = f"{location.db} ({location.source})"
    return [
        Check(outcome, "store", f"{detail}; {where}")
        for outcome, detail in store_health(location.db)
    ]


def check_legacy(legacy: list[Path]) -> list[Check]:
    """One note per store from an earlier version, with its health."""
    checks = []
    for directory in legacy:
        db = directory / DB_FILENAME
        health = "; ".join(detail for _, detail in store_health(db))
        checks.append(
            Check(
                "note",
                "legacy store",
                f"{db} is from an earlier version and neither QIVOT_HOME nor QCI_HOME is set: "
                f"{health}",
            )
        )
    return checks


def run_checks(inputs: DoctorInputs) -> list[Check]:
    extra_check = check_ibm_extra(inputs.missing_sdk_modules(), inputs.version_of)
    missing_iqm = inputs.missing_iqm_modules()
    # The token line only where the iqm extra is installed (user decision, 2026-12-30).
    iqm_token = [] if missing_iqm else [check_iqm_token(inputs.variable_is_set)]
    return [
        check_python(inputs.python_version),
        check_package(inputs.version_of),
        check_core(inputs.version_of),
        extra_check,
        check_account(extra_check, inputs.account_lister),
        check_iqm_extra(missing_iqm, inputs.version_of),
        *iqm_token,
        *check_store(inputs.location),
        *check_legacy(inputs.legacy),
    ]
