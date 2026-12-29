"""IQM provider adapter (ADR 0014).

Only the ``sdk`` package imports the IQM SDK (``iqm-client[qiskit]``). The modules here are
SDK-free and import in every environment: the provider ID, the extra check, the backend-name
list and the run-option declaration, and ``boundary``, the one module that reaches ``sdk``.
"""
