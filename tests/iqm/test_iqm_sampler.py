"""Why the IQM executor does not use ``BackendSamplerV2`` (ADR 0014, section k).

``IQMFakeBackend.run`` reads only ``shots`` and drops ``memory=True``, which
``BackendSamplerV2`` asks for; the sampler then fills every shot with 0x0. On the pinned
iqm-client a Bell circuit, which should give 00 and 11 about equally, comes back as all zeros.
"""

from importlib.metadata import version

import pytest
from iqm.qiskit_iqm import IQMFakeGarnet, transpile_to_IQM
from qiskit import QuantumCircuit
from qiskit.primitives import BackendSamplerV2

pytestmark = pytest.mark.iqm

SHOTS = 500


def bell() -> QuantumCircuit:
    circuit = QuantumCircuit(2, 2)
    circuit.h(0)
    circuit.cx(0, 1)
    circuit.measure([0, 1], [0, 1])
    return circuit


@pytest.mark.parametrize("seed", [7, None])
def test_backend_sampler_returns_only_zeros_for_a_bell_circuit(seed: int | None) -> None:
    backend = IQMFakeGarnet()
    compiled = transpile_to_IQM(bell(), backend=backend, optimization_level=1, seed_transpiler=7)
    sampler = BackendSamplerV2(
        backend=backend, options={"default_shots": SHOTS, "seed_simulator": seed}
    )
    counts = next(iter(sampler.run([compiled]).result()[0].data.values())).get_counts()
    assert counts == {"00": SHOTS}, (
        f"BackendSamplerV2 no longer returns only zeros on iqm-client {version('iqm-client')} "
        f"(got {counts}). The reason the IQM executor calls the fake's run instead "
        "(ADR 0014, section k; CLAUDE.md) may be gone: review it in a reviewed step."
    )


def test_the_fakes_own_run_gives_both_bell_outcomes() -> None:
    backend = IQMFakeGarnet()
    compiled = transpile_to_IQM(bell(), backend=backend, optimization_level=1, seed_transpiler=7)
    counts = backend.run(compiled, shots=SHOTS).result().get_counts()
    assert sum(counts.values()) == SHOTS
    assert counts.get("00", 0) > SHOTS // 4 and counts.get("11", 0) > SHOTS // 4
