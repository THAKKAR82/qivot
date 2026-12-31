"""The counts convention of the IQM adapter, importable without the IQM SDK.

The adapter splits the fake's joined keys (registers joined by one space, last register
first) into one map per register (``sdk/adapter.py``, ``split_counts``), with Qiskit's bit
order. ``tests/test_provider_conformance.py`` proves this declaration on every IQM fake.
"""

from qivot.domain.counts import BitOrder, CountsConvention

COUNTS_CONVENTION = CountsConvention(
    identifier="qiskit.counts.per_register.rightmost_bit_0.v1",
    bit_order=BitOrder.RIGHTMOST_IS_BIT_0,
    register_order="one_map_per_register_by_name",
    separator="none",
)
