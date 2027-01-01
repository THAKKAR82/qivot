"""The provider registry (ADR 0014, fix F4): what the CLI needs from each provider.

Importing this module imports no provider SDK. Each entry names its extra, says whether its
SDK modules are installed (``importlib.util.find_spec``, which imports nothing), lists its
backend names explicitly, and gives factories for its adapter and its SDK-free supports. A
factory imports the provider's code only when it is called.

A backend name selects its provider from the explicit lists only, never by pattern. A name
listed by two providers is refused. A name listed by none goes to the default provider, IBM,
whose adapter records the run as failed at ``resolve_backend`` with "unknown backend", as
before the registry existed.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

from qivot.adapters.qiskit_ibm.adapter_ids import PROVIDER_ID as IBM_PROVIDER_ID
from qivot.adapters.qiskit_iqm import backends as iqm_backends
from qivot.adapters.qiskit_iqm.adapter_ids import PROVIDER_ID as IQM_PROVIDER_ID
from qivot.adapters.qiskit_iqm.boundary import iqm_adapter
from qivot.core.ports import (
    CalibrationReader,
    ComponentNames,
    FootprintAgeSupport,
    PreflightCompiler,
    ProviderAdapter,
    RunSnapshotComparisonSupport,
    SnapshotComparisonSupport,
)
from qivot.domain.counts import CountsConvention
from qivot.domain.snapshot import CalibrationSnapshot


@dataclass(frozen=True)
class Provider:
    provider_id: str
    label: str
    """The provider's name in messages: IBM, IQM."""
    extra: str
    """The optional-dependency group that installs this provider's SDK."""
    missing_sdk_modules: Callable[[], list[str]]
    lists_backend: Callable[[str], bool | None]
    """Whether the adapter's explicit list has the name; None when the list cannot be read
    without the provider's SDK and the SDK is missing."""
    adapter: Callable[[], ProviderAdapter]
    simulator_seed_reason: Callable[[str], str | None]
    """For a backend on which Qivot neither applies nor records a simulator seed, why, naming
    the installed package (fix F9); None when the seed takes effect."""
    listed_backends: Callable[[], tuple[str, ...]] | None = None
    """The explicit backend-name list, when it can be read without the provider's SDK."""
    hub_backend: str | None = None
    """The backend the hub suggests for a run in an environment with this provider's extra."""
    calibration_reader: Callable[[], CalibrationReader] | None = None
    snapshot_comparison_support: Callable[[], SnapshotComparisonSupport] | None = None
    run_snapshot_comparison_support: Callable[[], RunSnapshotComparisonSupport] | None = None
    footprint_age_support: Callable[[], FootprintAgeSupport] | None = None
    preflight_compiler: Callable[[], PreflightCompiler] | None = None
    component_names: Callable[[], ComponentNames] | None = None
    """How to name this provider's components; with it, ``qivot compare`` compares its runs'
    footprints and hardware by name (IQM-1b, F1)."""
    snapshot_details: Callable[[CalibrationSnapshot], list[str]] | None = None
    """Lines `snapshot show` adds for one of this provider's stored snapshots (IQM-2)."""
    counts_convention: Callable[[], CountsConvention] | None = None
    """How this provider's stored counts are written, proven by the conformance tests; with
    it, ``qivot compare`` compares its runs' results with another declared provider's when the
    two conventions are equal (cross-provider results, ADR 0014)."""

    @property
    def extra_message(self) -> str:
        return f"this command needs the {self.extra} extra: pip install 'qivot[{self.extra}]'"


class AmbiguousBackendError(Exception):
    """A backend name is listed by more than one provider."""


# --- IBM -----------------------------------------------------------------------------------


def _ibm_missing() -> list[str]:
    from qivot.adapters.qiskit_ibm.extra import missing_sdk_modules

    return missing_sdk_modules()


def _ibm_lists(name: str) -> bool | None:
    if _ibm_missing():
        return None
    from qivot.adapters.qiskit_ibm.adapter import fake_backend_classes

    return name in fake_backend_classes()


def _ibm_adapter() -> ProviderAdapter:
    from qivot.adapters.qiskit_ibm import QiskitIbmAdapter

    return QiskitIbmAdapter()


def _ibm_reader() -> CalibrationReader:
    from qivot.adapters.qiskit_ibm.calibration import IbmPropertiesCalibrationReader

    return IbmPropertiesCalibrationReader()


def _ibm_snapshot_support() -> SnapshotComparisonSupport:
    from qivot.adapters.qiskit_ibm.calibration import snapshot_comparison_support

    return snapshot_comparison_support()


def _ibm_run_snapshot_support() -> RunSnapshotComparisonSupport:
    from qivot.adapters.qiskit_ibm.calibration import run_snapshot_comparison_support

    return run_snapshot_comparison_support()


def _ibm_age_support() -> FootprintAgeSupport:
    from qivot.adapters.qiskit_ibm.calibration import footprint_age_support

    return footprint_age_support()


def _ibm_counts_convention() -> CountsConvention:
    from qivot.adapters.qiskit_ibm.counts import COUNTS_CONVENTION

    return COUNTS_CONVENTION


def _ibm_preflight() -> PreflightCompiler:
    from qivot.adapters.qiskit_ibm.preflight import IbmPreflightCompiler

    return IbmPreflightCompiler()


IBM = Provider(
    provider_id=IBM_PROVIDER_ID,
    label="IBM",
    extra="ibm",
    missing_sdk_modules=_ibm_missing,
    lists_backend=_ibm_lists,
    adapter=_ibm_adapter,
    simulator_seed_reason=lambda _name: None,
    calibration_reader=_ibm_reader,
    snapshot_comparison_support=_ibm_snapshot_support,
    run_snapshot_comparison_support=_ibm_run_snapshot_support,
    footprint_age_support=_ibm_age_support,
    preflight_compiler=_ibm_preflight,
    counts_convention=_ibm_counts_convention,
)

# --- IQM (ADR 0014) --------------------------------------------------------------------------


def _iqm_missing() -> list[str]:
    from qivot.adapters.qiskit_iqm.extra import missing_sdk_modules

    return missing_sdk_modules()


def _iqm_reader() -> CalibrationReader:
    from qivot.adapters.qiskit_iqm.calibration import IqmFakeProfileReader

    return IqmFakeProfileReader()


def _iqm_counts_convention() -> CountsConvention:
    from qivot.adapters.qiskit_iqm.counts import COUNTS_CONVENTION

    return COUNTS_CONVENTION


def _iqm_snapshot_comparison_support() -> SnapshotComparisonSupport:
    from qivot.adapters.qiskit_iqm.quality_metrics import snapshot_comparison_support

    return snapshot_comparison_support()


def _iqm_footprint_age_support() -> FootprintAgeSupport:
    from qivot.adapters.qiskit_iqm.quality_metrics import footprint_age_support

    return footprint_age_support()


def _iqm_snapshot_details(snapshot: CalibrationSnapshot) -> list[str]:
    from qivot.adapters.qiskit_iqm.quality_metrics import snapshot_lines

    return snapshot_lines(snapshot)


def _iqm_component_names() -> ComponentNames:
    from qivot.adapters.qiskit_iqm.calibration import IqmComponentNames

    return IqmComponentNames()


IQM = Provider(
    provider_id=IQM_PROVIDER_ID,
    label="IQM",
    extra="iqm",
    missing_sdk_modules=_iqm_missing,
    lists_backend=iqm_backends.lists_backend,
    adapter=iqm_adapter,
    simulator_seed_reason=iqm_backends.simulator_seed_reason,
    listed_backends=iqm_backends.listed_backends,
    hub_backend="iqm_fake_garnet",
    calibration_reader=_iqm_reader,
    snapshot_comparison_support=_iqm_snapshot_comparison_support,
    footprint_age_support=_iqm_footprint_age_support,
    snapshot_details=_iqm_snapshot_details,
    component_names=_iqm_component_names,
    counts_convention=_iqm_counts_convention,
)

PROVIDERS: tuple[Provider, ...] = (IBM, IQM)
DEFAULT = IBM


def _registered(providers: Sequence[Provider] | None) -> Sequence[Provider]:
    # Read at call time, so tests can register a stub provider.
    return PROVIDERS if providers is None else providers


def provider_for_backend(
    name: str, providers: Sequence[Provider] | None = None, default: Provider | None = None
) -> Provider:
    """The provider whose explicit list has ``name``; ``default`` when none lists it.

    Raises ``AmbiguousBackendError`` when two or more list it.
    """
    owners = [p for p in _registered(providers) if p.lists_backend(name) is True]
    if len(owners) > 1:
        ids = ", ".join(provider.provider_id for provider in owners)
        raise AmbiguousBackendError(
            f"backend name {name!r} is listed by more than one provider ({ids}); "
            "Qivot does not choose between them"
        )
    if owners:
        return owners[0]
    return DEFAULT if default is None else default


def unlisted_backend_message(
    name: str, providers: Sequence[Provider] | None = None, default: Provider | None = None
) -> str | None:
    """For a name no provider lists, in an environment without the default provider's SDK
    but with another provider's: the message that lists the names this environment supports.
    None when the default provider handles the name as before (its SDK is installed, or no
    other provider is), or when a provider lists the name."""
    registered = _registered(providers)
    fallback = DEFAULT if default is None else default
    if any(p.lists_backend(name) is True for p in registered):
        return None
    if not fallback.missing_sdk_modules():
        return None
    installed = [
        p
        for p in registered
        if p is not fallback and p.listed_backends is not None and not p.missing_sdk_modules()
    ]
    if not installed:
        return None
    names = [n for p in installed if p.listed_backends is not None for n in p.listed_backends()]
    return (
        f"unknown backend {name!r} in this environment, which supports: {', '.join(names)}. "
        f"{fallback.label} backend names need a separate environment with the "
        f"{fallback.extra} extra."
    )


def calibration_readers(
    providers: Sequence[Provider] | None = None,
) -> dict[str, CalibrationReader]:
    return {
        p.provider_id: p.calibration_reader()
        for p in _registered(providers)
        if p.calibration_reader
    }


def snapshot_comparison_supports(
    providers: Sequence[Provider] | None = None,
) -> dict[str, SnapshotComparisonSupport]:
    return {
        p.provider_id: p.snapshot_comparison_support()
        for p in _registered(providers)
        if p.snapshot_comparison_support
    }


def run_snapshot_comparison_supports(
    providers: Sequence[Provider] | None = None,
) -> dict[str, RunSnapshotComparisonSupport]:
    return {
        p.provider_id: p.run_snapshot_comparison_support()
        for p in _registered(providers)
        if p.run_snapshot_comparison_support
    }


def footprint_age_supports(
    providers: Sequence[Provider] | None = None,
) -> dict[str, FootprintAgeSupport]:
    return {
        p.provider_id: p.footprint_age_support()
        for p in _registered(providers)
        if p.footprint_age_support
    }


def preflight_compilers(
    providers: Sequence[Provider] | None = None,
) -> dict[str, PreflightCompiler]:
    return {
        p.provider_id: p.preflight_compiler()
        for p in _registered(providers)
        if p.preflight_compiler
    }


def component_names(providers: Sequence[Provider] | None = None) -> dict[str, ComponentNames]:
    return {p.provider_id: p.component_names() for p in _registered(providers) if p.component_names}


def counts_conventions(
    providers: Sequence[Provider] | None = None,
) -> dict[str, CountsConvention]:
    return {
        p.provider_id: p.counts_convention() for p in _registered(providers) if p.counts_convention
    }


def snapshot_details(
    snapshot: CalibrationSnapshot, providers: Sequence[Provider] | None = None
) -> list[str]:
    """The provider's extra `snapshot show` lines for a stored snapshot; none for IBM."""
    for p in _registered(providers):
        if p.provider_id == snapshot.provider and p.snapshot_details is not None:
            return p.snapshot_details(snapshot)
    return []
