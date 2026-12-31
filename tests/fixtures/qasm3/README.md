# Logical OpenQASM 3 written by two Qiskit versions

These files are the logical OpenQASM 3 of a few small circuits, exported by
`scripts/export_qasm3_cases.py` with Qiskit 2.6.3 (the `ibm` environment) and Qiskit 2.1.2
(the `iqm` environment) on 2026-12-31. The two extras cannot share an environment, so the
cross-provider tests (`tests/test_cross_provider.py`) compare this committed text instead of
exporting with both versions at once. Each file is `<case>.qiskit-<version>.qasm`, or `.error`
with the exporter's message when it refused the circuit, in the form Qivot stores it
(`qasm3_error`). Nothing here comes from a device or a service.

| Case | 2.6.3 against 2.1.2 |
|---|---|
| `bell` | identical text |
| `initialize` | both refuse it: non-unitary subroutine calls are not yet supported |
| `initialize_decomposed` (`decompose()` before export) | identical text |
| `qft_block` (a QFT appended as a circuit instruction) | both refuse it, as for `initialize` |
| `qft_block_decomposed` | identical text |
| `unitary_2q` (a raw two-qubit unitary matrix) | different text: each version decomposes the matrix in its own way |
| `unitary_2q_decomposed` | different text, for the same reason |

To regenerate, from the checkout:

    .venv/bin/python scripts/export_qasm3_cases.py tests/fixtures/qasm3
    .venv-iqm/bin/python scripts/export_qasm3_cases.py tests/fixtures/qasm3
