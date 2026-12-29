"""Loads a Python workload file whose entrypoint returns a Qiskit circuit.

Shared by the Qiskit-based adapters (IBM and IQM): importing it imports Qiskit, not a
provider's runtime.
"""

import importlib.util
import sys
from pathlib import Path

from qiskit import QuantumCircuit

from qivot.adapters.qiskit_common.summarize import summarize_circuit
from qivot.core.errors import WorkloadLoadError
from qivot.core.hashing import sha256_hex
from qivot.core.ports import LoadedWorkload
from qivot.domain.provenance import WorkloadSource


class QiskitWorkloadLoader:
    """Loads a Python file and calls ``entrypoint()``, which must return a QuantumCircuit."""

    def load(self, path: Path, entrypoint: str) -> LoadedWorkload:
        path = path.resolve()
        try:
            source = path.read_bytes()
        except OSError as exc:
            raise WorkloadLoadError(f"cannot read workload file {path}: {exc}") from exc
        digest = sha256_hex(source)

        module_name = f"qivot_workload_{digest[:16]}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None or spec.loader is None:
            raise WorkloadLoadError(f"cannot import workload file {path}")
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
            build = getattr(module, entrypoint, None)
            if not callable(build):
                raise WorkloadLoadError(f"{path} has no callable {entrypoint!r}")
            circuit = build()
        except WorkloadLoadError:
            raise
        except SystemExit as exc:
            # sys.exit() in a workload, at import or in the entrypoint, is a load error, not the
            # end of Qivot. KeyboardInterrupt is not caught: Ctrl-C still stops Qivot.
            code = "" if exc.code is None else repr(exc.code)
            raise WorkloadLoadError(
                f"workload {path}:{entrypoint} called sys.exit({code}) while loading"
            ) from exc
        except Exception as exc:
            raise WorkloadLoadError(
                f"workload {path}:{entrypoint} raised {type(exc).__name__}: {exc}"
            ) from exc
        finally:
            sys.modules.pop(module_name, None)

        if not isinstance(circuit, QuantumCircuit):
            raise WorkloadLoadError(
                f"{entrypoint}() must return a qiskit QuantumCircuit, got {type(circuit).__name__}"
            )
        return LoadedWorkload(
            source=WorkloadSource(
                source_path=str(path),
                source_sha256=digest,
                entrypoint=entrypoint,
                name=circuit.name or path.stem,
            ),
            logical=summarize_circuit(circuit),
            native=circuit,
        )
