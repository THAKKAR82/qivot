"""The IQM adapter's backend names and the run options its fakes honor (ADR 0014, sections a
and k; fixes F4 and F9). SDK-free: the CLI reads it without the IQM SDK.

A name is never mapped to IQM by pattern.
"""

from importlib.metadata import PackageNotFoundError, version

FAKE_CLASSES = {
    "iqm_fake_adonis": "IQMFakeAdonis",
    "iqm_fake_apollo": "IQMFakeApollo",
    "iqm_fake_aphrodite": "IQMFakeAphrodite",
    "iqm_fake_deneb": "IQMFakeDeneb",
    "iqm_fake_garnet": "IQMFakeGarnet",
}
"""Qivot's backend name -> the class name in ``iqm.qiskit_iqm``."""

CLIENT_DISTRIBUTION = "iqm-client"
SEED_CHECKED_ON = "37.1.1"
"""The iqm-client version on which ``IQMFakeBackend.run`` was checked to read only ``shots``
and drop every other option, the simulator seed among them (ADR 0014, section k). On another
version Qivot claims nothing about the seed: it still neither applies nor records one (a seed
stored in a record must have been applied), and its notes say the version was not checked.
Checking a new version and changing this declaration is a reviewed step, with a test."""


def installed_client_version() -> str | None:
    """The installed iqm-client version, read from package metadata without importing it."""
    try:
        return version(CLIENT_DISTRIBUTION)
    except PackageNotFoundError:
        return None


def lists_backend(name: str) -> bool:
    return name in FAKE_CLASSES


def listed_backends() -> tuple[str, ...]:
    return tuple(FAKE_CLASSES)


def simulator_seed_reason(name: str) -> str | None:
    """Why Qivot neither applies nor records a simulator seed on ``name``, naming the
    installed iqm-client; None for a name that is not an IQM fake."""
    if name not in FAKE_CLASSES:
        return None
    installed = installed_client_version()
    if installed == SEED_CHECKED_ON:
        return (
            f"the fake ignores a simulator seed (checked on the installed iqm-client {installed})"
        )
    found = f"the installed iqm-client {installed}" if installed else "no installed iqm-client"
    return (
        f"the fake ignored a simulator seed on iqm-client {SEED_CHECKED_ON}, the only version "
        f"checked; {found} was not checked, so Qivot neither applies nor records one"
    )


def simulator_seed_note(name: str) -> str:
    """The fact a run records in ``provider_metadata``."""
    return f"{name}: {simulator_seed_reason(name)}; no simulator seed is recorded"
