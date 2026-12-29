"""Lossless conversion of IQM payloads to JSON-compatible values (ADR 0014, section j).

The tags of the IBM adapter's ``to_jsonable`` (``$datetime``, ``$complex``, ``$float``; tuples
become lists, numpy scalars Python scalars), and three more that IQM's payloads need:

- ``UUID`` -> ``{"$uuid": "<canonical text>"}`` (a calibration set ID)
- a mapping with a non-string key -> ``{"$items": [[key, value], ...]}``, in the mapping's
  order (the fake error profile keys couplings by ``("QB1", "QB2")``)
- ``Enum`` -> ``{"$enum": ["<module>.<qualname>", value]}`` (Aer's ``MeasLevel``)

Any other type raises ``TypeError``: unknown data is never silently dropped or stringified.
SDK-free.
"""

import math
from datetime import date, datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import JsonValue


def to_jsonable(value: Any) -> JsonValue:
    if value is None or isinstance(value, bool | str):
        return value
    if isinstance(value, Enum):
        cls = type(value)
        return {"$enum": [f"{cls.__module__}.{cls.__qualname__}", to_jsonable(value.value)]}
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isfinite(value):
            return value
        return {"$float": "nan" if math.isnan(value) else ("inf" if value > 0 else "-inf")}
    if isinstance(value, complex):
        return {"$complex": [to_jsonable(value.real), to_jsonable(value.imag)]}
    if isinstance(value, datetime | date):
        return {"$datetime": value.isoformat()}
    if isinstance(value, UUID):
        return {"$uuid": str(value)}
    if isinstance(value, dict):
        if all(isinstance(key, str) for key in value):
            return {key: to_jsonable(item) for key, item in value.items()}
        return {"$items": [[to_jsonable(key), to_jsonable(item)] for key, item in value.items()]}
    if isinstance(value, list | tuple):
        return [to_jsonable(item) for item in value]
    item_method = getattr(value, "item", None)
    if callable(item_method) and type(value).__module__ == "numpy":
        return to_jsonable(item_method())
    raise TypeError(f"cannot losslessly convert {type(value).__module__}.{type(value).__name__}")


_FLOATS = {"nan": math.nan, "inf": math.inf, "-inf": -math.inf}
_TAGS = ("$datetime", "$complex", "$float", "$uuid", "$items", "$enum")


def _tag(value: dict[str, Any]) -> str | None:
    if len(value) == 1:
        (key,) = value
        if key.startswith("$"):
            return key
    return None


def _hashable(value: Any) -> Any:
    return tuple(_hashable(item) for item in value) if isinstance(value, list) else value


def from_jsonable(value: Any) -> Any:
    """The inverse of ``to_jsonable``, except that tuples come back as lists (keys of an
    ``$items`` mapping come back as tuples, so they stay usable as keys) and an ``$enum``
    comes back as its value (the enum class is not imported). Raises ``ValueError`` on an
    unknown or malformed tag."""
    if isinstance(value, list):
        return [from_jsonable(item) for item in value]
    if not isinstance(value, dict):
        return value
    tag = _tag(value)
    if tag is None:
        return {key: from_jsonable(item) for key, item in value.items()}
    payload = value[tag]
    if tag == "$datetime" and isinstance(payload, str):
        try:
            return datetime.fromisoformat(payload)
        except ValueError as exc:
            raise ValueError(f"malformed $datetime tag: {payload!r}") from exc
    if tag == "$complex" and isinstance(payload, list) and len(payload) == 2:
        real, imag = (from_jsonable(part) for part in payload)
        if all(isinstance(p, int | float) and not isinstance(p, bool) for p in (real, imag)):
            return complex(real, imag)
    if tag == "$float" and isinstance(payload, str) and payload in _FLOATS:
        return _FLOATS[payload]
    if tag == "$uuid" and isinstance(payload, str):
        try:
            return UUID(payload)
        except ValueError as exc:
            raise ValueError(f"malformed $uuid tag: {payload!r}") from exc
    if (
        tag == "$items"
        and isinstance(payload, list)
        and all(isinstance(pair, list) and len(pair) == 2 for pair in payload)
    ):
        return {_hashable(from_jsonable(k)): from_jsonable(v) for k, v in payload}
    if (
        tag == "$enum"
        and isinstance(payload, list)
        and len(payload) == 2
        and isinstance(payload[0], str)
    ):
        return from_jsonable(payload[1])
    if tag in _TAGS:
        raise ValueError(f"malformed {tag} tag: {payload!r}")
    raise ValueError(f"unknown tag {tag!r}")
