"""The IQM adapter's lossless JSON conversion (SDK-free; runs in both environments)."""

import math
from datetime import UTC, datetime
from enum import Enum
from uuid import UUID

import pytest

from qivot.adapters.qiskit_iqm.jsonable import from_jsonable, to_jsonable


class Level(Enum):
    CLASSIFIED = 2


def test_round_trip_of_iqm_shapes() -> None:
    value = {
        "calibration_set_id": UUID(int=0),
        "cz": {("QB1", "QB2"): 0.00578, ("QB8", "QB3"): 0.00599},
        "loci": (("QB1",), ("QB2",)),
        "t": datetime(2026, 1, 1, tzinfo=UTC),
        "nan": math.nan,
        "c": 1 + 2j,
    }
    encoded = to_jsonable(value)
    assert encoded["calibration_set_id"] == {"$uuid": "00000000-0000-0000-0000-000000000000"}  # type: ignore[index,call-overload]
    assert encoded["cz"] == {"$items": [[["QB1", "QB2"], 0.00578], [["QB8", "QB3"], 0.00599]]}  # type: ignore[index,call-overload]
    decoded = from_jsonable(encoded)
    assert decoded["calibration_set_id"] == UUID(int=0)
    assert decoded["cz"] == {("QB1", "QB2"): 0.00578, ("QB8", "QB3"): 0.00599}
    assert decoded["loci"] == [["QB1"], ["QB2"]]
    assert decoded["t"] == datetime(2026, 1, 1, tzinfo=UTC)
    assert math.isnan(decoded["nan"])
    assert decoded["c"] == 1 + 2j


def test_an_enum_keeps_its_type_name_and_value() -> None:
    encoded = to_jsonable({"meas_level": Level.CLASSIFIED})
    assert encoded == {"meas_level": {"$enum": [f"{__name__}.Level", 2]}}
    assert from_jsonable(encoded) == {"meas_level": 2}


def test_unknown_types_and_tags_raise() -> None:
    with pytest.raises(TypeError, match="cannot losslessly convert"):
        to_jsonable({"x": object()})
    with pytest.raises(ValueError, match="unknown tag"):
        from_jsonable({"$other": 1})
    with pytest.raises(ValueError, match="malformed \\$uuid"):
        from_jsonable({"$uuid": "not-a-uuid"})
