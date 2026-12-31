"""Export the logical OpenQASM 3 of a few circuits with the installed Qiskit, for the
cross-provider tests (ADR 0014, "Cross-provider results").

The ``ibm`` and ``iqm`` extras pin different Qiskit versions and cannot share an environment,
so the tests compare text that this script wrote in each environment and that is committed in
``tests/fixtures/qasm3/``. Run it once per environment from the checkout:

    .venv/bin/python scripts/export_qasm3_cases.py tests/fixtures/qasm3
    .venv-iqm/bin/python scripts/export_qasm3_cases.py tests/fixtures/qasm3

Each case is written to ``<case>.qiskit-<version>.qasm``, or, when the exporter refuses the
circuit, to ``<case>.qiskit-<version>.error`` with the exporter's message. Offline; no
provider SDK is imported.
"""

import argparse
import math
from collections.abc import Callable
from pathlib import Path

import qiskit
from qiskit import QuantumCircuit, qasm3
from qiskit.circuit.library import QFTGate


def bell() -> QuantumCircuit:
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    return qc


def initialize() -> QuantumCircuit:
    qc = QuantumCircuit(2, 2)
    qc.initialize([1 / math.sqrt(2), 0, 0, 1 / math.sqrt(2)], [0, 1])
    qc.measure([0, 1], [0, 1])
    return qc


def initialize_decomposed() -> QuantumCircuit:
    return initialize().decompose()


def qft_block() -> QuantumCircuit:
    """A QFT appended as a circuit instruction, which the exporter treats as non-unitary."""
    block = QuantumCircuit(3, name="qft")
    block.append(QFTGate(3), [0, 1, 2])
    qc = QuantumCircuit(3, 3)
    qc.x(0)
    qc.append(block.to_instruction(), [0, 1, 2])
    qc.measure([0, 1, 2], [0, 1, 2])
    return qc


def qft_block_decomposed() -> QuantumCircuit:
    return qft_block().decompose()


def unitary_2q() -> QuantumCircuit:
    """A raw two-qubit unitary matrix, which each Qiskit version decomposes in its own way."""
    qc = QuantumCircuit(2, 2)
    matrix = [[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1j]]
    qc.unitary(matrix, [0, 1])
    qc.measure([0, 1], [0, 1])
    return qc


def unitary_2q_decomposed() -> QuantumCircuit:
    return unitary_2q().decompose()


CASES: dict[str, Callable[[], QuantumCircuit]] = {
    "bell": bell,
    "initialize": initialize,
    "initialize_decomposed": initialize_decomposed,
    "qft_block": qft_block,
    "qft_block_decomposed": qft_block_decomposed,
    "unitary_2q": unitary_2q,
    "unitary_2q_decomposed": unitary_2q_decomposed,
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("directory", type=Path)
    directory: Path = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)
    version = qiskit.__version__
    for name, build in CASES.items():
        stem = f"{name}.qiskit-{version}"
        try:
            text = qasm3.dumps(build())
        except qasm3.QASM3ExporterError as exc:
            (directory / f"{stem}.error").write_text(
                f"{type(exc).__name__}: {exc}\n", encoding="utf-8"
            )
            print(f"{name}: exporter error")
            continue
        (directory / f"{stem}.qasm").write_text(text, encoding="utf-8")
        print(f"{name}: exported")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
