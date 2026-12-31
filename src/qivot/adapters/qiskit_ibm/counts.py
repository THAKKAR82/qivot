"""The counts convention of the IBM adapter, importable without the IBM SDK.

The adapter stores ``BackendSamplerV2``'s counts one register at a time, with Qiskit's bit
order. ``tests/test_provider_conformance.py`` proves this declaration on the IBM fakes.
"""

from qivot.domain.counts import BitOrder, CountsConvention

COUNTS_CONVENTION = CountsConvention(
    identifier="qiskit.counts.per_register.rightmost_bit_0.v1",
    bit_order=BitOrder.RIGHTMOST_IS_BIT_0,
    register_order="one_map_per_register_by_name",
    separator="none",
)
