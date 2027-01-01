"""The one module outside the ``sdk`` package that reaches it (ADR 0014, section l).

The factory imports the SDK adapter inside the function, so importing this module imports
no SDK, and returns it as the ``ProviderAdapter`` Protocol with one ``cast``. In the IBM
environment, mypy does not follow imports into ``sdk`` (``follow_imports = "skip"`` in
``pyproject.toml``), so the import is ``Any`` there; everything past the cast is typed. In
the IQM environment, ``mypy-iqm.ini`` checks ``sdk`` itself, where a conformance assignment
checks the adapter against the Protocol.
"""

from collections.abc import Callable
from typing import cast

from qivot.adapters.qiskit_iqm.live import (
    CaptureReadError,
    ClientFactory,
    IqmLiveQualityMetricSource,
)
from qivot.core.ports import ProviderAdapter


def iqm_adapter() -> ProviderAdapter:
    from qivot.adapters.qiskit_iqm.sdk.adapter import IqmAdapter

    return cast(ProviderAdapter, IqmAdapter())


def iqm_live_source() -> IqmLiveQualityMetricSource:
    """The live quality-metric source with iqm-client's client factory and error classifier
    (IQM-3). Builds no client: that happens when ``capture`` is called."""
    from qivot.adapters.qiskit_iqm.sdk.live_client import classify_error, create_client

    return IqmLiveQualityMetricSource(
        client_factory=cast(ClientFactory, create_client),
        classify=cast(Callable[[BaseException], CaptureReadError], classify_error),
    )
