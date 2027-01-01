"""The IQM test environment (ADR 0014, section l): its guards, and what doctor reports."""

import os
import socket

import pytest
from iqm.iqm_client import IQMClient, IQMServerClient
from iqm.qiskit_iqm.iqm_provider import IQMProvider
from iqm.station_control.client.authentication import TokenManager
from typer.testing import CliRunner

from conftest import IQM_CREDENTIAL_VARIABLES, ForbiddenInTestsError
from qivot.adapters.qiskit_ibm import extra as ibm_extra
from qivot.adapters.qiskit_iqm import extra as iqm_extra
from qivot.cli import doctor
from qivot.cli.app import app

pytestmark = pytest.mark.iqm


def test_the_iqm_sdk_is_found_and_the_ibm_runtime_is_not() -> None:
    assert iqm_extra.missing_sdk_modules() == []
    assert ibm_extra.missing_sdk_modules() == ["qiskit_ibm_runtime"]


def test_no_iqm_credential_variable_reaches_a_test() -> None:
    for name in IQM_CREDENTIAL_VARIABLES:
        assert name not in os.environ


@pytest.mark.parametrize(
    "construct",
    [
        lambda: IQMClient.from_url("https://example.invalid"),
        lambda: IQMServerClient("https://example.invalid", token="SENTINEL"),
        lambda: IQMProvider("https://example.invalid", token="SENTINEL"),
        lambda: TokenManager(token="SENTINEL"),
    ],
)
def test_iqm_clients_cannot_be_constructed(construct: object) -> None:
    assert callable(construct)
    with pytest.raises(ForbiddenInTestsError):
        construct()


def test_the_socket_guard_is_active() -> None:
    with pytest.raises(ForbiddenInTestsError):
        socket.create_connection(("example.invalid", 443))


def test_doctor_reports_the_ibm_extra_as_not_installed() -> None:
    check = doctor.check_ibm_extra(ibm_extra.missing_sdk_modules(), doctor.installed_version)
    assert check.outcome == "note"
    assert check.detail.startswith("not installed;")
    result = CliRunner().invoke(app, ["doctor"])
    assert "note     ibm extra: not installed;" in result.stdout
    # Release 0.4.0: in the IQM environment the note does not say that snapshot capture
    # --provider iqm needs the ibm extra.
    assert "qivot snapshot capture for IBM (--provider iqm needs the iqm extra instead)" in (
        result.stdout
    )
    assert "qivot snapshot capture, " not in result.stdout
    assert "partly installed" not in result.stdout
    # IQM-1b (F5): the IQM environment's own extra, with the installed versions.
    assert "ok       iqm extra: iqm-client 37.1.1, qiskit " in result.stdout
