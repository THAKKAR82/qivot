"""IQM provider adapter on IQM's fake backends (IQM-1a: offline only, ADR 0014).

Compilation uses ``transpile_to_IQM``. Execution calls the fake's own ``run``, never
``qiskit.primitives.BackendSamplerV2``: the fake drops the ``memory`` option the sampler
asks for, and the sampler then reports every shot as zero (ADR 0014, section k;
``tests/iqm/test_iqm_sampler.py`` shows it).
"""

import dataclasses
import time
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Any

import iqm.qiskit_iqm
from iqm.qiskit_iqm import IQMFakeBackend, transpile_to_IQM
from qiskit import QuantumCircuit

from qivot.adapters.qiskit_common.circuits import layout_of, native_circuit
from qivot.adapters.qiskit_common.classical import writes_no_classical_bit
from qivot.adapters.qiskit_common.summarize import summarize_circuit
from qivot.adapters.qiskit_common.workload import QiskitWorkloadLoader
from qivot.adapters.qiskit_iqm.adapter_ids import PROVIDER_ID
from qivot.adapters.qiskit_iqm.backends import FAKE_CLASSES, simulator_seed_note
from qivot.adapters.qiskit_iqm.jsonable import to_jsonable
from qivot.core.errors import UnknownBackendError
from qivot.core.hashing import hash_json
from qivot.core.ports import (
    CompiledCircuit,
    ExecutionOutput,
    LoadedWorkload,
    ProviderAdapter,
    ResolvedBackend,
)
from qivot.domain.backend import Backend, BackendSnapshot, SnapshotSource
from qivot.domain.circuit import CompilationRecord, CompileConfig, CompilerInfo
from qivot.domain.execution import ExecutionConfig, ExecutionResult

PRIMITIVE_NAME = "iqm.qiskit_iqm.IQMFakeBackend.run"
COMPILER_NAME = "iqm.qiskit_iqm.transpile_to_IQM"
CLIENT_DISTRIBUTION = "iqm-client"


def _native_backend(handle: object) -> IQMFakeBackend:
    if not isinstance(handle, IQMFakeBackend):
        raise TypeError(f"expected an IQM fake backend handle, got {type(handle).__name__}")
    return handle


def component_indexes(native: IQMFakeBackend) -> dict[str, str]:
    """Qiskit index -> IQM component name, for every index of the backend object used
    (ADR 0014, section d): the qubits, then the computational resonators. A resonator has an
    index in compiled circuits (Deneb's CR1 is ``$6``) but is not counted in ``num_qubits``.
    The keys are decimal text, as JSON keys must be strings."""
    architecture = native.architecture
    count = len(architecture.qubits) + len(architecture.computational_resonators)
    return {str(index): native.index_to_qubit_name(index) for index in range(count)}


OPAQUE_GATES = ("move",)
"""IQM gates Qiskit has no definition for; exported as basis gates when used (F8)."""


def static_architecture(native: IQMFakeBackend) -> Any:
    """The static quantum architecture the fake was built from. iqm-client 37.1.1 keeps it
    only in the private attribute ``__sqa`` (``IQMFakeBackend.__init__``); a version without
    it raises here, and the run is stored as failed at the snapshot stage."""
    return native._IQMFakeBackend__sqa


class IqmFakeBackendCatalog:
    """Resolves IQM fake backends: local simulators with an error profile that ships with
    iqm-client (Apache-2.0), not data from an IQM device."""

    def resolve(self, name: str) -> ResolvedBackend:
        class_name = FAKE_CLASSES.get(name)
        if class_name is None:
            raise UnknownBackendError(
                f"unknown backend {name!r}; the IQM adapter supports {', '.join(FAKE_CLASSES)}"
            )
        native = getattr(iqm.qiskit_iqm, class_name)()
        backend = Backend(
            provider=PROVIDER_ID,
            name=name,
            version=str(native.backend_version) if native.backend_version else None,
            num_qubits=native.num_qubits,
            is_simulator=True,
        )
        return ResolvedBackend(backend=backend, native=native)

    def snapshot(self, backend: ResolvedBackend) -> BackendSnapshot:
        native = _native_backend(backend.native)
        dqa = native.architecture
        coupling = native.coupling_map
        edges = sorted((int(a), int(b)) for a, b in coupling.get_edges()) if coupling else []
        return BackendSnapshot(
            source=SnapshotSource.STATIC_FAKE,
            captured_at=datetime.now(UTC),
            # A fake's error profile has no calibration time.
            calibrated_at=None,
            basis_gates=sorted(native.target.operation_names),
            coupling_edges=edges,
            provider_raw={
                "qiskit_backend_name": native.name,
                "iqm_component_indexes": to_jsonable(component_indexes(native)),
                "calibration_set_id": to_jsonable(dqa.calibration_set_id),
                "dynamic_quantum_architecture": to_jsonable(dqa.model_dump()),
                "static_quantum_architecture": to_jsonable(
                    static_architecture(native).model_dump()
                ),
                "error_profile": to_jsonable(dataclasses.asdict(native.error_profile)),
            },
        )


def compiler_info() -> CompilerInfo:
    return CompilerInfo(name=COMPILER_NAME, version=version(CLIENT_DISTRIBUTION))


class IqmTranspiler:
    def compile(
        self, workload: LoadedWorkload, backend: ResolvedBackend, config: CompileConfig
    ) -> CompiledCircuit:
        circuit = native_circuit(workload.native)
        start = time.perf_counter()
        compiled = transpile_to_IQM(
            circuit,
            backend=_native_backend(backend.native),
            optimization_level=config.optimization_level,
            seed_transpiler=config.seed_transpiler,
        )
        duration_ms = (time.perf_counter() - start) * 1000
        record = CompilationRecord(
            compiler=compiler_info(),
            config=config,
            config_hash=hash_json(config),
            output=summarize_circuit(
                compiled,
                extra_basis_gates=tuple(g for g in OPAQUE_GATES if g in compiled.count_ops()),
            ),
            layout=layout_of(compiled),
            duration_ms=duration_ms,
        )
        return CompiledCircuit(
            record=record,
            native=compiled,
            writes_no_classical_bit=writes_no_classical_bit(compiled),
        )


def split_counts(counts: dict[str, int], circuit: QuantumCircuit) -> dict[str, dict[str, int]]:
    """Qiskit's counts keys join the registers with spaces, last register first. Split them
    into Qivot's per-register counts, in the circuit's register order."""
    names = [register.name for register in circuit.cregs]
    per_register: dict[str, dict[str, int]] = {name: {} for name in names}
    for key, n in counts.items():
        parts = key.split(" ")[::-1]
        if len(parts) != len(names):
            raise ValueError(f"counts key {key!r} does not match the registers {names}")
        for name, bits in zip(names, parts, strict=True):
            per_register[name][bits] = per_register[name].get(bits, 0) + int(n)
    return {name: dict(sorted(c.items())) for name, c in per_register.items()}


class IqmFakeRunExecutor:
    def execute(
        self, compiled: CompiledCircuit, backend: ResolvedBackend, config: ExecutionConfig
    ) -> ExecutionOutput:
        native = _native_backend(backend.native)
        if config.seed_simulator is not None:
            # The CLI never sends one (fix F9); a seed would be recorded but not applied.
            raise ValueError(f"{backend.backend.name} ignores a simulator seed")
        circuit = native_circuit(compiled.native)
        job = native.run(circuit, shots=config.shots)
        result = job.result()
        # When no operation can write a classical bit the fake has no counts, and get_counts
        # raises "No counts for experiment"; Qivot's rule for such a circuit records no counts
        # (core/measurements). When that is uncertain, the counts are read.
        counts: dict[str, dict[str, int]] = {}
        if not compiled.writes_no_classical_bit:
            raw_counts = result.get_counts()
            counts = split_counts({str(k): int(v) for k, v in raw_counts.items()}, circuit)
        for register, register_counts in counts.items():
            total = sum(register_counts.values())
            if total != config.shots:
                raise ValueError(
                    f"register {register!r} counts sum to {total}, not the {config.shots} "
                    "shots asked for"
                )
        return ExecutionOutput(
            result=ExecutionResult(
                counts=counts,
                total_shots=config.shots if counts else 0,
                provider_metadata={
                    "simulator_seed": {
                        "honored": False,
                        "note": simulator_seed_note(backend.backend.name),
                    },
                    "aer_result": to_jsonable(result.to_dict()),
                },
            ),
            primitive=PRIMITIVE_NAME,
            provider_job_id=str(job.job_id()),
        )


class IqmAdapter:
    """Bundles the IQM implementations of every port."""

    provider_id = PROVIDER_ID
    relevant_packages = ("iqm-client", "qiskit", "qiskit-aer")

    def __init__(self) -> None:
        self.loader = QiskitWorkloadLoader()
        self.catalog = IqmFakeBackendCatalog()
        self.compiler = IqmTranspiler()
        self.executor = IqmFakeRunExecutor()


# Checked by mypy in the IQM environment (mypy-iqm.ini): the adapter matches the Protocol the
# boundary casts to.
_CONFORMS: ProviderAdapter = IqmAdapter()
