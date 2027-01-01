"""iqm-client's side of the live capture (IQM-3; ADR 0014, section h): building the one
client and classifying its errors. Reached only through ``boundary.iqm_live_source``."""

import json
from typing import Any

import pydantic
import requests
from exa.common.errors.iqm_error import (
    AuthenticationError,
    ForbiddenError,
    IQMError,
    NotFoundError,
    OperationTimeoutError,
    RateLimitError,
)
from iqm.iqm_client.iqm_client import IQMClient
from iqm.iqm_server_client.iqm_server_client import IQMServerClient
from iqm.iqm_server_client.iqm_server_executor import IQMServerExecutor
from iqm.iqm_server_client.iqm_server_storage import IQMServerStorage
from iqm.station_control.client.authentication import (
    ClientAuthenticationError,
    ClientConfigurationError,
)

from qivot.adapters.qiskit_iqm.live import (
    CONFIGURATION,
    NO_NETWORK,
    NO_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    REJECTED_TOKEN,
    SERVER_ERROR,
    SERVER_URL,
    UNKNOWN_DEVICE,
    UNREADABLE,
    CaptureReadError,
    ReadClient,
)
from qivot.adapters.qiskit_iqm.observations import QualityMetricsError


class _IqmReadClient:
    """The three reads of an ``IQMClient`` whose executor and storage share one server client."""

    def __init__(self, client: IQMClient) -> None:
        self._client = client

    def get_static_quantum_architecture(self) -> Any:
        return self._client.get_static_quantum_architecture()

    def get_dynamic_quantum_architecture(self) -> Any:
        return self._client.get_dynamic_quantum_architecture(None)

    def get_quality_metric_set(self) -> Any:
        return self._client.get_quality_metric_set(None)

    def close(self) -> None:
        self._client.close()


def create_client(quantum_computer: str) -> ReadClient:
    """The only place Qivot builds an iqm-client client. No token, tokens file or other
    authentication argument is passed."""
    server = IQMServerClient(SERVER_URL, quantum_computer=quantum_computer)
    executor, storage = IQMServerExecutor(client=server), IQMServerStorage(client=server)
    return _IqmReadClient(IQMClient(executor=executor, storage=storage))


def classify_error(exc: BaseException) -> CaptureReadError:
    """Qivot's message for an error iqm-client or the network raised. Keeps the type only."""
    kind = type(exc).__name__
    if isinstance(exc, AuthenticationError | ForbiddenError):
        message = REJECTED_TOKEN
    elif isinstance(exc, ClientAuthenticationError):
        message = NO_TOKEN
    elif isinstance(exc, NotFoundError):
        message = NOT_FOUND
    elif isinstance(exc, ClientConfigurationError):
        # iqm-client raises it for an unknown device (listing the account's devices) and for
        # a configuration it refuses; only the first starts with this text. The text itself
        # is never kept or shown.
        unknown = str(exc).startswith('Quantum computer "')
        message = UNKNOWN_DEVICE if unknown else CONFIGURATION
    elif isinstance(exc, RateLimitError):
        message = RATE_LIMITED
    elif isinstance(exc, requests.ConnectionError | requests.Timeout | OperationTimeoutError):
        message = NO_NETWORK
    elif isinstance(
        exc,
        json.JSONDecodeError
        | pydantic.ValidationError
        | QualityMetricsError
        | requests.exceptions.InvalidJSONError,
    ):
        message = UNREADABLE
    elif isinstance(exc, IQMError):
        message = SERVER_ERROR
    else:
        message = "the capture failed"
    return CaptureReadError(message, kind)
