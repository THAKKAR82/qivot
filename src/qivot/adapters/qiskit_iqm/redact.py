"""Credential redaction for IQM payloads before storage (ADR 0014, section h). SDK-free.

The contract of ``qivot.adapters.qiskit_ibm.redact``, whose rules it reuses: a replaced value
becomes ``{"$redacted": "<rule>"}``, its JSON path is reported, and the value itself is never
kept; redaction is idempotent. Added for IQM:

- the keys ``tokens_file`` and ``server_url`` (iqm-client's names) are sensitive too;
- a mapping key that matches a string rule (a token-like key) is replaced as well: the entry
  becomes ``"$redacted_key_<n>": {"$redacted": "key_<rule>"}``, where ``n`` is its position,
  and the reported path never contains the key.
"""

from pydantic import JsonValue

from qivot.adapters.qiskit_ibm.redact import (
    KEY_RULE,
    REDACTION_TAG,
    SENSITIVE_KEYS,
    child_path,
    is_redaction_tag,
    string_rule,
)

IQM_SENSITIVE_KEYS = SENSITIVE_KEYS | {"tokens_file", "server_url"}
REDACTED_KEY_PREFIX = "$redacted_key_"


def _redact(value: JsonValue, path: str, found: list[str]) -> JsonValue:
    if is_redaction_tag(value):
        return value
    if isinstance(value, dict):
        out: dict[str, JsonValue] = {}
        for position, (key, item) in enumerate(value.items()):
            key_rule = string_rule(key)
            if key_rule is not None:
                item_path = f"{path}[key {position}]"
                out[f"{REDACTED_KEY_PREFIX}{position}"] = {REDACTION_TAG: f"key_{key_rule}"}
                found.append(item_path)
                continue
            item_path = child_path(path, key)
            if key.lower() in IQM_SENSITIVE_KEYS and not is_redaction_tag(item):
                out[key] = {REDACTION_TAG: KEY_RULE}
                found.append(item_path)
            else:
                out[key] = _redact(item, item_path, found)
        return out
    if isinstance(value, list):
        return [_redact(item, child_path(path, i), found) for i, item in enumerate(value)]
    if isinstance(value, str) and (rule := string_rule(value)) is not None:
        found.append(path)
        return {REDACTION_TAG: rule}
    return value


def redact_iqm_payload(value: JsonValue, path: str = "$") -> tuple[JsonValue, list[str]]:
    """The redacted copy of ``value`` and the JSON paths that were replaced."""
    found: list[str] = []
    return _redact(value, path, found), found
