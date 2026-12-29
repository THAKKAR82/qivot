"""``qivot doctor``'s iqm extra line (IQM-1b, F5), with injected inputs. SDK-free: runs in
both environments."""

import pytest

from qivot.adapters.qiskit_iqm.extra import SDK_MODULES
from qivot.cli import doctor

VERSIONS = {"iqm-client": "37.1.1", "qiskit": "2.1.2", "qiskit-aer": "0.17.2"}


def test_installed_on_the_checked_version() -> None:
    assert doctor.check_iqm_extra([], VERSIONS.get) == doctor.Check(
        "ok", "iqm extra", "iqm-client 37.1.1, qiskit 2.1.2, qiskit-aer 0.17.2"
    )


def test_installed_on_an_unchecked_version_is_a_note() -> None:
    versions = {**VERSIONS, "iqm-client": "37.4.0"}
    assert doctor.check_iqm_extra([], versions.get) == doctor.Check(
        "note",
        "iqm extra",
        "iqm-client 37.4.0, qiskit 2.1.2, qiskit-aer 0.17.2; Qivot was checked with "
        "iqm-client 37.1.1 only",
    )


@pytest.mark.parametrize("missing", [["iqm.iqm_client", "iqm.qiskit_iqm"], list(SDK_MODULES)])
def test_without_the_iqm_modules_the_extra_is_not_installed(missing: list[str]) -> None:
    # In the IBM environment qiskit and qiskit_aer are installed and the IQM modules are not.
    check = doctor.check_iqm_extra(missing, VERSIONS.get)
    assert check.outcome == "note"
    assert check.detail == (
        "not installed; qivot run on IQM fakes needs it, in an environment of its own (it "
        "cannot share one with the ibm extra): pip install 'qivot[iqm]'"
    )


@pytest.mark.parametrize("missing", [["iqm.qiskit_iqm"], ["qiskit_aer"]])
def test_partly_installed_is_a_problem(missing: list[str]) -> None:
    check = doctor.check_iqm_extra(missing, VERSIONS.get)
    assert check.outcome == "problem"
    assert check.detail == (f"partly installed, {missing[0]} missing: pip install 'qivot[iqm]'")
