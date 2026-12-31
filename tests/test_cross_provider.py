"""Cross-provider results (ADR 0014, "Cross-provider results"): result distributions and
observables of two providers that declare one counts convention.

Provider-free: these tests build or read stored records only, so they run in both
environments. The text two Qiskit versions write comes from ``tests/fixtures/qasm3/``.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from conftest import make_run
from qivot.adapters.qiskit_ibm.counts import COUNTS_CONVENTION as IBM_CONVENTION
from qivot.adapters.qiskit_iqm.counts import COUNTS_CONVENTION as IQM_CONVENTION
from qivot.cli.app import app
from qivot.cli.providers import counts_conventions
from qivot.domain.circuit import CircuitSummary, Exporter
from qivot.domain.comparison import (
    Comparison,
    ComparisonPolicy,
    ComparisonStatus,
    ObservableSpec,
)
from qivot.domain.counts import BitOrder, CountsConvention
from qivot.domain.run import Run, RunError, RunStage, RunStatus
from qivot.services.compare_service import (
    CROSS_PROVIDER_LIMITATIONS,
    LIMITATIONS,
    CompareService,
)
from qivot.storage.sqlite import SqliteRunRepository

QASM3 = Path(__file__).parent / "fixtures" / "qasm3"
IQM_FIXTURES = Path(__file__).parent / "fixtures" / "iqm"
IBM, IQM = "qiskit_ibm", "qiskit_iqm"
NEW, OLD = "2.6.3", "2.1.2"
DEVICE = {IBM: "fake_fez", IQM: "iqm_fake_garnet", "other": "other_device"}
CONVENTIONS = {IBM: IBM_CONVENTION, IQM: IQM_CONVENTION}
FLIPPED = IQM_CONVENTION.model_copy(update={"bit_order": BitOrder.LEFTMOST_IS_BIT_0})
BELL = {"c": {"00": 480, "01": 12, "10": 18, "11": 490}}
BELL_IQM = {"c": {"00": 470, "01": 30, "10": 25, "11": 475}}
BELL_SPEC = ObservableSpec(name="bell", bitstrings=["00", "11"])

ASYMMETRIC_QASM = """OPENQASM 3.0;
include "stdgates.inc";
bit[3] c;
qubit[3] q;
x q[0];
c[0] = measure q[0];
c[1] = measure q[1];
c[2] = measure q[2];
"""
"""Bit 0 is 1, bits 1 and 2 are 0: the stored key is "001" in Qiskit's order, "100" if the
order were flipped."""


def case(name: str, version: str) -> tuple[str | None, str | None]:
    """(text, error) as the given Qiskit version exported the case."""
    qasm, error = QASM3 / f"{name}.qiskit-{version}.qasm", QASM3 / f"{name}.qiskit-{version}.error"
    if qasm.exists():
        return qasm.read_text(encoding="utf-8"), None
    return None, error.read_text(encoding="utf-8").rstrip("\n")


def logical(name: str, version: str, num_clbits: int = 2) -> CircuitSummary:
    text, error = case(name, version)
    return CircuitSummary(
        num_qubits=2,
        num_clbits=num_clbits,
        depth=3,
        size=4,
        op_counts={"cx": 1, "h": 1, "measure": 2},
        two_qubit_gate_count=1,
        two_qubit_edges=[(0, 1)],
        qasm3=text,
        qasm3_error=error,
        exporter=Exporter(name="qiskit.qasm3", version=version),
    )


def run(
    run_id: str,
    provider: str,
    counts: dict[str, dict[str, int]] | None = None,
    *,
    circuit: CircuitSummary | None = None,
    **overrides: Any,
) -> Run:
    """A succeeded run on one provider. Unseeded, as an IQM fake run always is."""
    base = make_run(run_id)
    assert base.backend is not None and base.execution is not None and base.result is not None
    counts = BELL if counts is None else counts
    shots = sum(next(iter(counts.values())).values()) if counts else 0
    version = OLD if provider == IQM else NEW
    config = base.execution.config.model_copy(
        update={"seed_simulator": None, "shots": shots or 1000}
    )
    fields: dict[str, Any] = {
        "backend": base.backend.model_copy(update={"provider": provider, "name": DEVICE[provider]}),
        "logical_circuit": circuit or logical("bell", version),
        "execution": base.execution.model_copy(update={"config": config}),
        "result": base.result.model_copy(update={"counts": counts, "total_shots": shots}),
    }
    fields.update(overrides)
    return make_run(run_id, **fields)


def compare(
    repo: SqliteRunRepository,
    baseline: Run,
    candidate: Run,
    conventions: dict[str, CountsConvention] | None = None,
    specs: tuple[ObservableSpec, ...] = (BELL_SPEC,),
) -> Comparison:
    for r in (baseline, candidate):
        repo.save(r)
    service = CompareService(
        repo, {}, counts_conventions=CONVENTIONS if conventions is None else conventions
    )
    return service.compare(baseline.run_id, candidate.run_id, specs)


# --- declarations ----------------------------------------------------------------------------


def test_both_adapters_declare_one_convention_and_the_registry_offers_them() -> None:
    assert IBM_CONVENTION == IQM_CONVENTION
    assert IBM_CONVENTION.bit_order is BitOrder.RIGHTMOST_IS_BIT_0
    assert counts_conventions() == {IBM: IBM_CONVENTION, IQM: IQM_CONVENTION}


def test_a_declaration_renders_a_key_in_its_own_bit_order() -> None:
    assert IBM_CONVENTION.key([1, 0, 0]) == "001"
    assert FLIPPED.key([1, 0, 0]) == "100"
    assert FLIPPED != IQM_CONVENTION


# --- the Bell circuit on fake_fez and iqm_fake_garnet ----------------------------------------


def test_bell_on_two_providers_is_compared_under_v4(repo: SqliteRunRepository) -> None:
    c = compare(repo, run("IBMBELL", IBM), run("IQMBELL", IQM, BELL_IQM))
    d = c.distribution
    assert c.policy.version == "qci.compare.v4"
    assert c.policy.distribution_requires_same_provider is False
    assert c.policy.distribution_requires_equal_counts_conventions is True
    assert c.counts_conventions == [IBM_CONVENTION.identifier] * 2
    assert d.status is ComparisonStatus.CHANGED
    assert d.tvd is not None and d.tvd.value == pytest.approx(0.025)
    assert d.sampling_floor is not None and d.sampling_floor_unavailable_reason is None
    assert d.reasons[0] == (
        "the providers and devices differ (qiskit_ibm fake_fez vs qiskit_iqm iqm_fake_garnet)"
    )
    assert "attributes no difference to a provider, a device or anything else" in d.reasons[1]
    # Different exporter versions are shown, and do not block equal text.
    assert c.logical_circuit.structure.qasm3_exporter.status == "changed"
    assert c.logical_circuit.structure.qasm3_sha256.status == "unchanged"
    (o,) = c.observables
    assert o.status is ComparisonStatus.CHANGED and o.difference is not None
    assert o.difference.newcombe_lower is not None
    assert c.limitations == LIMITATIONS + CROSS_PROVIDER_LIMITATIONS
    assert any("stable device" in line for line in c.limitations)


def test_hardware_and_footprint_stay_not_comparable_across_providers(
    repo: SqliteRunRepository,
) -> None:
    c = compare(repo, run("IBMBELL", IBM), run("IQMBELL", IQM, BELL_IQM))
    assert c.hardware.status is ComparisonStatus.NOT_COMPARABLE
    assert c.hardware.reason == "cross-provider hardware comparison is not supported"
    assert c.status is ComparisonStatus.PARTIALLY_COMPARABLE


def test_swapping_baseline_and_candidate_gives_the_opposite_result(
    repo: SqliteRunRepository,
) -> None:
    ibm, iqm = run("IBMBELL", IBM), run("IQMBELL", IQM, BELL_IQM)
    forward = compare(repo, ibm, iqm)
    backward = CompareService(repo, {}, counts_conventions=CONVENTIONS).compare(
        iqm.run_id, ibm.run_id, (BELL_SPEC,)
    )
    f, b = forward.distribution, backward.distribution
    assert f.status is b.status
    assert f.tvd is not None and b.tvd is not None and f.tvd.value == b.tvd.value
    assert f.hellinger_distance is not None and b.hellinger_distance is not None
    assert f.hellinger_distance.value == b.hellinger_distance.value
    assert b.reasons[0] == (
        "the providers and devices differ (qiskit_iqm iqm_fake_garnet vs qiskit_ibm fake_fez)"
    )
    (fo,), (bo,) = forward.observables, backward.observables
    assert fo.difference is not None and bo.difference is not None
    assert bo.difference.delta.value == pytest.approx(-fo.difference.delta.value)
    assert fo.difference.newcombe_lower is not None and fo.difference.newcombe_upper is not None
    assert bo.difference.newcombe_lower is not None and bo.difference.newcombe_upper is not None
    assert bo.difference.newcombe_lower.value == pytest.approx(-fo.difference.newcombe_upper.value)
    assert bo.difference.newcombe_upper.value == pytest.approx(-fo.difference.newcombe_lower.value)
    assert (fo.baseline, fo.candidate) == (bo.candidate, bo.baseline)


# --- bit order -------------------------------------------------------------------------------


def asymmetric(run_id: str, provider: str, key: str) -> Run:
    circuit = logical("bell", NEW).model_copy(update={"qasm3": ASYMMETRIC_QASM, "num_clbits": 3})
    return run(run_id, provider, {"c": {key: 1000}}, circuit=circuit)


def test_an_asymmetric_circuit_reads_the_same_on_both_providers(
    repo: SqliteRunRepository,
) -> None:
    key = IBM_CONVENTION.key([1, 0, 0])
    spec = ObservableSpec(name="bit0", bitstrings=[key])
    c = compare(
        repo, asymmetric("IBMASYM", IBM, key), asymmetric("IQMASYM", IQM, key), specs=(spec,)
    )
    assert c.distribution.status is ComparisonStatus.UNCHANGED
    assert c.distribution.tvd is not None and c.distribution.tvd.value == 0.0
    (o,) = c.observables
    assert o.baseline is not None and o.candidate is not None
    assert (o.baseline.estimate.value, o.candidate.estimate.value) == (1.0, 1.0)


def test_a_flipped_convention_is_not_comparable_never_a_number(
    repo: SqliteRunRepository,
) -> None:
    # Were the IQM keys read with the flipped order, "001" would mean bit 2 set, and a TVD of
    # 1 would be reported for one and the same outcome.
    ibm_key, flipped_key = IBM_CONVENTION.key([1, 0, 0]), FLIPPED.key([1, 0, 0])
    spec = ObservableSpec(name="bit0", bitstrings=[ibm_key])
    c = compare(
        repo,
        asymmetric("IBMASYM", IBM, ibm_key),
        asymmetric("IQMASYM", IQM, flipped_key),
        {IBM: IBM_CONVENTION, IQM: FLIPPED},
        specs=(spec,),
    )
    d = c.distribution
    assert c.policy.version == "qci.compare.v4"
    assert d.status is ComparisonStatus.NOT_COMPARABLE
    assert (d.tvd, d.hellinger_distance, d.sampling_floor) == (None, None, None)
    assert (
        "providers differ (qiskit_ibm vs qiskit_iqm); their declared counts conventions differ "
        f"({IBM_CONVENTION.identifier} (rightmost_is_bit_0) vs "
        f"{FLIPPED.identifier} (leftmost_is_bit_0))"
    ) in d.reasons
    (o,) = c.observables
    assert o.status is ComparisonStatus.NOT_COMPARABLE
    assert (o.baseline, o.candidate, o.difference) == (None, None, None)


# --- registers -------------------------------------------------------------------------------


def test_several_registers_of_different_sizes_stay_not_comparable(
    repo: SqliteRunRepository,
) -> None:
    counts = {"a": {"001": 1000}, "b": {"10": 1000}}
    c = compare(repo, run("IBMREGS", IBM, counts), run("IQMREGS", IQM, counts), specs=())
    d = c.distribution
    assert c.policy.version == "qci.compare.v4"
    assert d.status is ComparisonStatus.NOT_COMPARABLE and d.tvd is None
    assert "multiple classical registers are not supported by this comparison policy" in d.reasons
    # v3's width check pools all registers; kept, so same-provider output stays the same.
    assert "bitstring widths differ ([2, 3])" in d.reasons


def test_the_same_circuit_with_different_registers_is_not_comparable(
    repo: SqliteRunRepository,
) -> None:
    text = case("bell", OLD)[0]
    assert text is not None
    renamed = logical("bell", OLD).model_copy(
        update={"qasm3": text.replace("bit[2] c;", "bit[2] m;").replace("c[", "m[")}
    )
    c = compare(
        repo,
        run("IBMBELL", IBM),
        run("IQMBELL", IQM, {"m": BELL_IQM["c"]}, circuit=renamed),
    )
    reasons = c.distribution.reasons
    assert c.distribution.status is ComparisonStatus.NOT_COMPARABLE
    assert "classical registers differ (['c'] vs ['m'])" in reasons
    assert any("text differs (qiskit.qasm3 2.6.3 vs qiskit.qasm3 2.1.2)" in r for r in reasons)


# --- circuit identity (ADR 0014, design item 4) ----------------------------------------------


@pytest.mark.parametrize("name", ["bell", "initialize_decomposed", "qft_block_decomposed"])
def test_text_two_qiskit_versions_write_alike_is_compared(
    repo: SqliteRunRepository, name: str
) -> None:
    c = compare(
        repo,
        run("IBMCASE", IBM, circuit=logical(name, NEW)),
        run("IQMCASE", IQM, BELL_IQM, circuit=logical(name, OLD)),
    )
    assert c.distribution.status is ComparisonStatus.CHANGED


@pytest.mark.parametrize("name", ["unitary_2q", "unitary_2q_decomposed"])
def test_a_unitary_written_differently_by_two_versions_is_not_comparable(
    repo: SqliteRunRepository, name: str
) -> None:
    c = compare(
        repo,
        run("IBMCASE", IBM, circuit=logical(name, NEW)),
        run("IQMCASE", IQM, BELL_IQM, circuit=logical(name, OLD)),
    )
    d = c.distribution
    assert d.status is ComparisonStatus.NOT_COMPARABLE and d.tvd is None
    assert (
        "logical circuit OpenQASM 3 text differs (qiskit.qasm3 2.6.3 vs qiskit.qasm3 2.1.2); "
        "this can mean different circuits, or one circuit written differently by two Qiskit "
        "versions, and Qivot cannot tell which"
    ) in d.reasons


@pytest.mark.parametrize("name", ["initialize", "qft_block"])
def test_a_missing_export_names_the_exporters_error(repo: SqliteRunRepository, name: str) -> None:
    c = compare(
        repo,
        run("IBMCASE", IBM, circuit=logical(name, NEW)),
        run("IQMCASE", IQM, BELL_IQM, circuit=logical(name, OLD)),
    )
    d = c.distribution
    assert d.status is ComparisonStatus.NOT_COMPARABLE and d.tvd is None
    error = case(name, OLD)[1]
    assert error is not None and error.startswith("QASM3ExporterError: ")
    assert f"candidate run has no logical OpenQASM 3 export (qiskit.qasm3 2.1.2: {error})" in (
        d.reasons
    )
    assert "without both exports, Qivot cannot tell whether the circuits are the same" in (
        d.reasons
    )


def test_different_circuits_are_not_comparable(repo: SqliteRunRepository) -> None:
    text = case("bell", NEW)[0]
    assert text is not None
    other = logical("bell", OLD).model_copy(update={"qasm3": text.replace("h q[0]", "x q[0]")})
    c = compare(repo, run("IBMBELL", IBM), run("IQMOTHER", IQM, BELL_IQM, circuit=other))
    assert c.distribution.status is ComparisonStatus.NOT_COMPARABLE
    assert any("text differs" in r for r in c.distribution.reasons)


# --- shots, missing results ------------------------------------------------------------------


def test_different_shot_counts_keep_the_floor_and_the_intervals(
    repo: SqliteRunRepository,
) -> None:
    c = compare(
        repo, run("IBMBELL", IBM), run("IQMBELL", IQM, {"c": {"00": 2000, "11": 1900, "01": 100}})
    )
    d = c.distribution
    assert (d.baseline_shots, d.candidate_shots) == (1000, 4000)
    assert "shot counts differ; distributions were normalized" in d.reasons
    assert d.sampling_floor is not None
    (o,) = c.observables
    assert o.difference is not None and o.difference.newcombe_lower is not None


def test_a_run_with_no_measurements_is_not_comparable(repo: SqliteRunRepository) -> None:
    c = compare(repo, run("IBMBELL", IBM), run("IQMNONE", IQM, {}), specs=())
    assert c.distribution.status is ComparisonStatus.NOT_COMPARABLE
    assert "a run has zero shots" in c.distribution.reasons
    assert c.distribution.tvd is None


def test_a_failed_run_is_unavailable(repo: SqliteRunRepository) -> None:
    failed = run(
        "IQMFAIL",
        IQM,
        status=RunStatus.FAILED,
        result=None,
        error=RunError(stage=RunStage.EXECUTE, error_type="E", message="m"),
    )
    c = compare(repo, run("IBMBELL", IBM), failed)
    assert c.distribution.status is ComparisonStatus.UNAVAILABLE
    assert c.distribution.reasons == ["candidate run has no successful result"]
    assert c.policy.version == "qci.compare.v4"


# --- v3 stays as it was ----------------------------------------------------------------------


def test_an_undeclared_provider_keeps_v3_and_its_reason(repo: SqliteRunRepository) -> None:
    c = compare(repo, run("IBMBELL", IBM), run("OTHER", "other", BELL_IQM))
    assert c.policy == ComparisonPolicy()
    assert c.counts_conventions is None
    assert c.distribution.reasons == [
        "providers differ (qiskit_ibm vs other); bit-order convention unverified"
    ]
    assert c.limitations == LIMITATIONS


@pytest.mark.parametrize(
    ("baseline", "candidate"),
    [(IBM, IBM), (IQM, IQM), (IBM, "other")],
)
def test_pairs_outside_v4_read_as_before_byte_for_byte(
    repo: SqliteRunRepository, baseline: str, candidate: str
) -> None:
    b, c = run("BASE", baseline), run("CAND", candidate, BELL_IQM)
    for r in (b, c):
        repo.save(r)
    declared = CompareService(repo, {}, counts_conventions=CONVENTIONS).compare("BASE", "CAND")
    before = CompareService(repo, {}).compare("BASE", "CAND")
    assert declared.model_dump_json(indent=2) == before.model_dump_json(indent=2)
    dumped = json.loads(declared.model_dump_json())
    assert "counts_conventions" not in dumped
    assert "distribution_requires_equal_counts_conventions" not in dumped["policy"]


def test_a_v4_policy_cannot_claim_the_same_provider_rule() -> None:
    with pytest.raises(ValueError, match="does not require the same provider"):
        ComparisonPolicy(
            version="qci.compare.v4",
            distribution_requires_same_provider=True,
            distribution_requires_equal_counts_conventions=True,
        )
    with pytest.raises(ValueError, match=r"absent in qci\.compare\.v3"):
        ComparisonPolicy(distribution_requires_equal_counts_conventions=True)


# --- stored runs of 0.3.0 --------------------------------------------------------------------

runner = CliRunner()


def test_a_stored_garnet_run_compares_with_an_ibm_run_in_the_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The committed Garnet record (written by 0.3.0.dev0, never rewritten) against an IBM
    Bell run, through ``qivot compare`` with the registry's declarations."""
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path))
    garnet = Run.model_validate(
        json.loads((IQM_FIXTURES / "garnet_bell_1.json").read_text(encoding="utf-8"))
    )
    assert garnet.qci_version == "0.3.0.dev0"
    ibm = run("01IBMBELL0000000000000000A", IBM)
    repo = SqliteRunRepository(tmp_path / "qci.db")
    try:
        repo.save(garnet)
        repo.save(ibm)
    finally:
        repo.close()
    out = runner.invoke(
        app, ["compare", ibm.run_id, garnet.run_id, "--json", "--observable", "bell=00,11"]
    )
    assert out.exit_code == 0, out.output
    c = Comparison.model_validate_json(out.stdout)
    assert c.policy.version == "qci.compare.v4"
    assert c.distribution.status is ComparisonStatus.CHANGED
    assert c.footprint.status is ComparisonStatus.NOT_COMPARABLE
    assert c.hardware.status is ComparisonStatus.NOT_COMPARABLE
    verbose = runner.invoke(app, ["compare", ibm.run_id, garnet.run_id, "--verbose"])
    assert verbose.exit_code == 0, verbose.output
    assert "policy:    qci.compare.v4" in verbose.stdout
    assert "independent shots from a stable device" in verbose.stdout
