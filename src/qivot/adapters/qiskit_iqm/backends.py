"""The IQM adapter's backend names and the run options its fakes honor (ADR 0014, sections a
and k; fixes F4 and F9). SDK-free: the CLI reads it without the IQM SDK.

IQM-1a lists the Garnet fake only; the other fakes (Adonis, Apollo, Aphrodite, Deneb) come
with IQM-1b. A name is never mapped to IQM by pattern.
"""

FAKE_CLASSES = {"iqm_fake_garnet": "IQMFakeGarnet"}
"""Qivot's backend name -> the class name in ``iqm.qiskit_iqm``."""

SIMULATOR_SEED_IGNORED_BY = "iqm-client 37.1.1"
"""``IQMFakeBackend.run`` reads only ``shots`` and drops every other option, the simulator
seed among them (checked with iqm-client 37.1.1; ADR 0014, section k). A later iqm-client
that honors the seed changes this declaration in a reviewed step, with a test."""


def lists_backend(name: str) -> bool:
    return name in FAKE_CLASSES


def simulator_seed_ignored_by(name: str) -> str | None:
    """The package that ignores a simulator seed on ``name``, or None when it takes effect."""
    return SIMULATOR_SEED_IGNORED_BY if name in FAKE_CLASSES else None


def simulator_seed_note(name: str) -> str:
    """The fact the run records in ``provider_metadata``, in the words the CLI prints."""
    return (
        f"{name} ignores a simulator seed ({SIMULATOR_SEED_IGNORED_BY}); no simulator seed is "
        "recorded"
    )
