"""Whether the ``iqm`` extra is installed (ADR 0014, section a).

Checked with ``importlib.util.find_spec``, which locates a module without importing it. For
``iqm.iqm_client`` it imports the ``iqm`` namespace package only, which has no code.
"""

import importlib.util

SDK_MODULES = ("iqm.iqm_client", "iqm.qiskit_iqm", "qiskit", "qiskit_aer")
EXTRA_ONLY_MODULES = ("iqm.iqm_client", "iqm.qiskit_iqm")
"""Modules only the iqm extra brings; qiskit and qiskit_aer also come with the ibm extra."""
SDK_DISTRIBUTIONS = ("iqm-client", "qiskit", "qiskit-aer")
EXTRA = "iqm"
TOKEN_VARIABLES = ("IQM_TOKEN", "IQM_TOKENS_FILE")
"""Environment variables iqm-client reads a token from. Qivot checks only whether they are
set (``qivot doctor``), never their values."""


def _installed(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def missing_sdk_modules() -> list[str]:
    """The IQM SDK modules that cannot be found, in ``SDK_MODULES`` order."""
    return [module for module in SDK_MODULES if not _installed(module)]
