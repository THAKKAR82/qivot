"""Read-only capture of one live IQM quality-metric set (IQM-3; ADR 0014, sections h and
build plan step 4). Executes nothing; only the user runs it against IQM.

Qivot builds one iqm-client ``IQMServerClient`` for the fixed server ``SERVER_URL`` and the
device the user names, with no authentication argument, so iqm-client reads ``IQM_TOKEN`` or
``IQM_TOKENS_FILE`` itself and Qivot never reads a token's value. Building it sends
iqm-client's own device-list request (``GET quantum-computers``, in
``IQMServerClient.__init__``; allowed by the user's decision of 2026-12-31); its reply is
never stored or printed. The executor and the storage share that one client, so the list is
requested once, not twice as ``IQMClient.from_url`` would. Then exactly three reads, each once:
the static architecture, the dynamic architecture and the quality-metric set of the current
calibration set. No job is submitted, the calibration set is never read, and nothing is
retried or polled (iqm-client 37.1.1's session mounts no retry adapter).

SDK-free: the client factory and the error classifier that import iqm-client live in
``sdk/live_client.py`` and are passed in (``boundary.iqm_live_source``), so tests in every
environment inject a fake client and never build a real one.
"""

import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, Protocol

from qivot.adapters.qiskit_iqm.capture_checks import (
    check_architectures,
    check_set,
    dynamic_calibration_set_id,
)
from qivot.adapters.qiskit_iqm.observations import (
    QualityMetricsError,
    _json_form,
    captured_quality_metrics,
)
from qivot.core.errors import CaptureRejectedError
from qivot.core.ports import CapturedCalibration
from qivot.provenance.environment import package_version

SERVER_URL = "https://resonance.iqm.tech"
"""The only server Qivot connects to (the user's decision 2 of 2026-12-31)."""
ENVIRONMENT_PACKAGES = ("qci", "iqm-client")
"""``qci`` is Qivot's own key (``provenance.environment.DISTRIBUTIONS``), as for IBM."""
READS = (
    "get_static_quantum_architecture",
    "get_dynamic_quantum_architecture",
    "get_quality_metric_set",
)
"""The only client methods a capture calls, in this order (and ``close``)."""


class ReadClient(Protocol):
    def get_static_quantum_architecture(self) -> Any: ...
    def get_dynamic_quantum_architecture(self) -> Any: ...
    def get_quality_metric_set(self) -> Any: ...
    def close(self) -> None: ...


ClientFactory = Callable[[str], ReadClient]


@contextmanager
def quiet_client_logs() -> Iterator[None]:
    """Drop every log record while the client runs (iqm-client's debug records name the
    server URL and request paths), then restore the previous setting."""
    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        yield
    finally:
        logging.disable(previous)


def capture_environment() -> dict[str, str]:
    return {name: package_version(name) or "not installed" for name in ENVIRONMENT_PACKAGES}


class CaptureReadError(Exception):
    """A read failed. ``message`` is Qivot's own; ``error_type`` is the original exception's
    class name. The original's text, which can quote a response body or the account's device
    list, is never kept here."""

    def __init__(self, message: str, error_type: str) -> None:
        super().__init__(message)
        self.message = message
        self.error_type = error_type


class RedirectRefusedError(Exception):
    """IQM's server answered a request with a redirect (HTTP 3xx). Qivot follows none: a reply
    from elsewhere is never read or stored as IQM's. Only the status code is kept; the
    redirect's target is never kept or printed."""

    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}")
        self.status = status


class HttpStatusError(Exception):
    """IQM's server answered with an error status (HTTP 4xx or 5xx). Only the status code is
    kept, so the message never depends on, quotes or fails to parse the response body."""

    def __init__(self, status: int) -> None:
        super().__init__(f"HTTP {status}")
        self.status = status


def refuse_redirects_and_errors(status: int) -> None:
    """What the response hook does with each reply's status (``sdk/live_client.py``)."""
    if 300 <= status < 400:
        raise RedirectRefusedError(status)
    if status >= 400:
        raise HttpStatusError(status)


def status_message(status: int) -> str:
    """Qivot's message for an error status, by the status alone."""
    if status in (401, 403):
        return REJECTED_TOKEN
    if status == 404:
        return NOT_FOUND
    if status == 429:
        return RATE_LIMITED
    return SERVER_ERROR


def redirect_message(status: int) -> str:
    return (
        f"IQM's server answered with a redirect (HTTP {status}); Qivot follows no redirect, so "
        "nothing from another address was read"
    )


NO_TOKEN = (
    "iqm-client found no usable token: set IQM_TOKEN or IQM_TOKENS_FILE in this shell (the "
    "token in a tokens file may have expired), then run the capture again"
)
REJECTED_TOKEN = (
    "IQM rejected the token: it may be wrong, expired or revoked, or the account has no access "
    "to this device"
)
UNKNOWN_DEVICE = (
    "IQM does not offer a device of this name to this account (the list IQM sent is not shown)"
)
NOT_FOUND = "IQM found no such device, or no current calibration data for it"
NO_NETWORK = "could not reach IQM's server: check the network connection and try again later"
RATE_LIMITED = (
    "IQM limited the rate of requests: Qivot does not retry; wait, then run the capture again"
)
UNREADABLE = "IQM sent a response Qivot cannot read"
SERVER_ERROR = "IQM's server returned an error"
CONFIGURATION = "iqm-client refused its configuration"


class IqmLiveQualityMetricSource:
    """One read-only capture of the current calibration set's quality-metric set."""

    def __init__(
        self,
        client_factory: ClientFactory,
        classify: Callable[[BaseException], CaptureReadError],
    ) -> None:
        self._client_factory = client_factory
        self._classify = classify

    def _read(self, quantum_computer: str) -> tuple[Any, Any, Any, datetime]:
        with quiet_client_logs():
            client = self._client_factory(quantum_computer)
            try:
                static = client.get_static_quantum_architecture()
                dynamic = client.get_dynamic_quantum_architecture()
                quality_metric_set = client.get_quality_metric_set()
                captured_at = datetime.now(UTC)
            finally:
                client.close()
        return static, dynamic, quality_metric_set, captured_at

    def capture(self, quantum_computer: str) -> CapturedCalibration:
        """Raises ``CaptureRejectedError`` when what was read is refused (nothing stored) and
        ``CaptureReadError`` when a read failed."""
        try:
            static, dynamic, quality_metric_set, captured_at = self._read(quantum_computer)
            static_json = _json_form(static)
            dynamic_json = _json_form(dynamic)
            set_json = _json_form(quality_metric_set)
        except CaptureRejectedError:
            raise
        except Exception as exc:
            raise self._classify(exc) from None
        for document in (static_json, dynamic_json, set_json):
            if not isinstance(document, dict):
                raise CaptureReadError(UNREADABLE, type(document).__name__)
        check_architectures(static_json, dynamic_json)
        check_set(set_json, calibration_set_id=dynamic_calibration_set_id(dynamic_json))
        try:
            return captured_quality_metrics(
                quality_metric_set,
                static,
                quantum_computer=quantum_computer,
                captured_at=captured_at,
                environment=capture_environment(),
            )
        except QualityMetricsError as exc:
            raise CaptureReadError(UNREADABLE, type(exc).__name__) from None
