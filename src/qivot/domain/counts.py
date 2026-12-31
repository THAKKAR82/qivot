"""How a provider writes the counts Qivot stores (cross-provider results, ADR 0014).

A provider's adapter declares its convention. Results of two providers are compared only when
both declare one and the two declarations are equal, field for field. A provider without a
declaration has no convention, never a default one. A declaration counts only because the
shared conformance tests prove it on that provider's fakes (``tests/test_provider_conformance.py``).
"""

from collections.abc import Sequence
from enum import StrEnum
from typing import Literal

from qivot.domain.base import DomainModel


class BitOrder(StrEnum):
    RIGHTMOST_IS_BIT_0 = "rightmost_is_bit_0"
    """The last character of a key is the register's bit 0 (Qiskit's order)."""
    LEFTMOST_IS_BIT_0 = "leftmost_is_bit_0"


class CountsConvention(DomainModel):
    identifier: str
    """Names the convention in output and in ``comparison_id``."""
    bit_order: BitOrder
    register_order: Literal["one_map_per_register_by_name"]
    """Stored counts hold one map per classical register, keyed by the register's name, so
    the order in which a provider joins registers in its own keys plays no part."""
    separator: Literal["none"]
    """A stored key holds only the characters 0 and 1 of one register."""

    def key(self, bits: Sequence[int]) -> str:
        """The stored key of one register whose bit ``i`` holds ``bits[i]``."""
        text = "".join(str(int(b)) for b in bits)
        return text[::-1] if self.bit_order is BitOrder.RIGHTMOST_IS_BIT_0 else text

    def describe(self) -> str:
        return f"{self.identifier} ({self.bit_order.value})"
