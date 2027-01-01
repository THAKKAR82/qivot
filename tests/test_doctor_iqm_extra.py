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


def test_the_token_line_says_whether_a_variable_is_set_never_its_value() -> None:
    assert doctor.check_iqm_token(lambda _name: False) == doctor.Check(
        "ok",
        "IQM token",
        "IQM_TOKEN and IQM_TOKENS_FILE not set; only qivot snapshot capture --provider iqm "
        "needs one",
    )
    looked_up: list[str] = []

    def is_set(name: str) -> bool:
        looked_up.append(name)
        return name == "IQM_TOKENS_FILE"

    assert doctor.check_iqm_token(is_set) == doctor.Check(
        "note",
        "IQM token",
        "IQM_TOKENS_FILE set (the value is not read); only qivot snapshot capture "
        "--provider iqm uses it",
    )
    assert looked_up == ["IQM_TOKEN", "IQM_TOKENS_FILE"]


def test_the_token_line_reads_only_the_name_of_a_set_variable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = "not-a-real-token-value"
    monkeypatch.setenv("IQM_TOKEN", secret)
    inputs = doctor.default_inputs()
    check = doctor.check_iqm_token(inputs.variable_is_set)
    assert check.outcome == "note"
    assert secret not in check.detail
    assert check.detail.startswith("IQM_TOKEN set (the value is not read)")
