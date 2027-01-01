"""`qivot snapshot capture --provider iqm` through iqm-client's own client (IQM-3), offline.

Only ``requests.Session.request`` is replaced: iqm-client's real ``IQMServerClient``,
executor, storage, token manager, error mapping and model parsing all run, and every HTTP
request they would send is recorded and answered from the made-up sets of
``tests/fixtures/iqm_quality_metrics/``. Nothing connects to anything; ``TOKEN`` is made up."""

import json
import os
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest
import requests
from typer.testing import CliRunner

from conftest import REAL_IQM_INITS
from qivot.adapters.qiskit_iqm.live import (
    NO_NETWORK,
    NO_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    READS,
    REJECTED_TOKEN,
    SERVER_URL,
    UNKNOWN_DEVICE,
    UNREADABLE,
)
from qivot.adapters.qiskit_iqm.observations import NOT_REAL_REASON
from qivot.adapters.qiskit_iqm.sdk import live_client
from qivot.cli.app import app

pytestmark = pytest.mark.iqm

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "iqm_quality_metrics"
TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJtYWRlLXVwIn0.c2lnbmF0dXJlLW1hZGUtdXA"
"""A made-up JWT-shaped token."""
HIDDEN_DEVICE = "made-up-other-device"
"""A device name in the made-up device list; never printed."""
API = f"{SERVER_URL}/api/v1/"
runner = CliRunner()


def load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def _body(value: Any) -> str:
    return json.dumps(value)


def default_bodies(set_name: str = "set_a.short.json") -> dict[str, Any]:
    quality_metric_set = load(set_name)
    architecture = load("garnet_architecture.json")
    del architecture["qivot_made_up"]
    return {
        "quantum-computers": _body(
            {
                "quantum_computers": [
                    {
                        "id": "00000000-0000-4000-8000-000000000001",
                        "alias": "garnet",
                        "display_name": "made-up Garnet",
                    },
                    {
                        "id": "00000000-0000-4000-8000-000000000002",
                        "alias": HIDDEN_DEVICE,
                        "display_name": "made up",
                    },
                ]
            }
        ),
        "quantum-computers/garnet/artifacts/static-quantum-architectures": _body([architecture]),
        "calibration-sets/garnet/default/dynamic-quantum-architecture": _body(
            {
                "calibration_set_id": quality_metric_set["describes_id"],
                "qubits": architecture["qubits"],
                "computational_resonators": architecture["computational_resonators"],
                "gates": {},
            }
        ),
        "calibration-sets/garnet/default/metrics": _body(quality_metric_set),
    }


class Server:
    """Stands in for the network: answers by path, records every request."""

    def __init__(self, bodies: dict[str, Any]) -> None:
        self.bodies = bodies
        self.requests: list[tuple[str, str, dict[str, str]]] = []

    def request(self, session: Any, method: str, url: str, **kwargs: Any) -> requests.Response:
        self.requests.append((method, url, dict(kwargs.get("headers") or {})))
        path = url.removeprefix(API)
        answer = self.bodies.get(path, (404, _body({"message": "not found"})))
        if isinstance(answer, BaseException):
            raise answer
        status, text = answer if isinstance(answer, tuple) else (200, answer)
        response = requests.Response()
        response.status_code = status
        response._content = text.encode()
        response.headers["Content-Type"] = "application/json"
        response.url = url
        return response

    @property
    def paths(self) -> list[str]:
        return [url.removeprefix(API) for _method, url, _headers in self.requests]


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Callable[..., Server]]:
    home = tmp_path / "user"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path / "live-iqm"))
    monkeypatch.delenv("QCI_HOME", raising=False)
    for name in ("IQM_SERVER_URL", "IQM_QUANTUM_COMPUTER", "IQM_TOKENS_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("IQM_TOKEN", TOKEN)

    def start(bodies: dict[str, Any] | None = None) -> Server:
        fake = Server(default_bodies() if bodies is None else bodies)
        for cls, init in REAL_IQM_INITS.items():
            monkeypatch.setattr(cls, "__init__", init)

        def request(session: Any, method: str, url: str, **kwargs: Any) -> requests.Response:
            return fake.request(session, method, url, **kwargs)

        monkeypatch.setattr(requests.Session, "request", request)
        return fake

    yield start


def capture(code: int) -> tuple[str, str]:
    result = runner.invoke(app, ["snapshot", "capture", "--provider", "iqm", "--backend", "garnet"])
    assert result.exit_code == code, (result.exit_code, result.output, result.exception)
    assert TOKEN not in result.output
    assert HIDDEN_DEVICE not in result.output
    return result.stdout, result.stderr


def _store_bytes() -> bytes:
    db = Path(os.environ["QIVOT_HOME"]) / "qci.db"
    return db.read_bytes() if db.exists() else b""


# --- rule 4: the requests ----------------------------------------------------------------------


def test_a_capture_sends_the_device_list_and_three_reads_once_each(
    server: Callable[..., Server],
) -> None:
    fake = server()
    out, _ = capture(0)
    assert fake.paths == [
        "quantum-computers",
        "quantum-computers/garnet/artifacts/static-quantum-architectures",
        "calibration-sets/garnet/default/dynamic-quantum-architecture",
        "calibration-sets/garnet/default/metrics",
    ]
    assert {method for method, _url, _headers in fake.requests} == {"GET"}
    assert all(url.startswith(SERVER_URL + "/") for _m, url, _h in fake.requests)
    # iqm-client, not Qivot, read the token from IQM_TOKEN and sent it, to the fixed server only.
    assert all(h.get("Authorization") == f"Bearer {TOKEN}" for _m, _u, h in fake.requests)
    assert out.strip()
    assert TOKEN.encode() not in _store_bytes()
    assert HIDDEN_DEVICE.encode() not in _store_bytes()


def test_the_client_is_built_once_with_no_authentication_argument(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    built: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    shared: list[object] = []

    class ServerClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            built.append((args, kwargs))

    class Part:
        def __init__(self, client: object) -> None:
            shared.append(client)

    class Client:
        def __init__(self, *, executor: object, storage: object) -> None:
            self.executor, self.storage = executor, storage

    monkeypatch.setattr(live_client, "IQMServerClient", ServerClient)
    monkeypatch.setattr(live_client, "IQMServerExecutor", Part)
    monkeypatch.setattr(live_client, "IQMServerStorage", Part)
    monkeypatch.setattr(live_client, "IQMClient", Client)
    live_client.create_client("garnet")
    assert built == [((SERVER_URL,), {"quantum_computer": "garnet"})]
    assert len(shared) == 2 and shared[0] is shared[1]


def test_only_the_three_reads_and_close_are_called_on_the_client() -> None:
    calls: list[tuple[str, tuple[Any, ...]]] = []

    class Recorder:
        def __getattr__(self, name: str) -> Callable[..., Any]:
            def method(*args: Any) -> None:
                calls.append((name, args))

            return method

    wrapped = live_client._IqmReadClient(Recorder())  # type: ignore[arg-type]
    for name in (*READS, "close"):
        getattr(wrapped, name)()
    assert calls == [
        ("get_static_quantum_architecture", ()),
        ("get_dynamic_quantum_architecture", (None,)),
        ("get_quality_metric_set", (None,)),
        ("close", ()),
    ]


# --- rule 8: messages, with the type kept and no body printed ----------------------------------


def _error_body(status: int) -> tuple[int, str]:
    return status, _body({"message": f"made-up body with Bearer {TOKEN}", "error_code": "x"})


@pytest.mark.parametrize(
    ("path", "answer", "message", "kind"),
    [
        ("quantum-computers", _error_body(401), REJECTED_TOKEN, "AuthenticationError"),
        ("quantum-computers", _error_body(403), REJECTED_TOKEN, "ForbiddenError"),
        (
            "calibration-sets/garnet/default/metrics",
            _error_body(429),
            RATE_LIMITED,
            "RateLimitError",
        ),
        (
            "quantum-computers/garnet/artifacts/static-quantum-architectures",
            _error_body(404),
            NOT_FOUND,
            "NotFoundError",
        ),
        (
            "calibration-sets/garnet/default/metrics",
            (200, f"<html>made-up page {TOKEN}</html>"),
            UNREADABLE,
            "JSONDecodeError",
        ),
        (
            "calibration-sets/garnet/default/dynamic-quantum-architecture",
            (200, _body({"unexpected": TOKEN})),
            UNREADABLE,
            "ValidationError",
        ),
        (
            "quantum-computers",
            requests.ConnectionError(f"made-up failure {TOKEN}"),
            NO_NETWORK,
            "ConnectionError",
        ),
    ],
)
def test_each_failure_has_its_message_and_type_and_stores_nothing(
    server: Callable[..., Server], path: str, answer: Any, message: str, kind: str
) -> None:
    bodies = default_bodies()
    bodies[path] = answer
    server(bodies)
    _, err = capture(1)
    assert f"error: {message} ({kind}). Nothing was stored." in err
    assert "made-up" not in err and "html" not in err
    assert _store_bytes() == b""


def test_an_unknown_device_never_prints_the_device_list(server: Callable[..., Server]) -> None:
    bodies = default_bodies()
    devices = json.loads(bodies["quantum-computers"])
    devices["quantum_computers"] = devices["quantum_computers"][1:]
    bodies["quantum-computers"] = _body(devices)
    fake = server(bodies)
    _, err = capture(1)
    assert f"error: {UNKNOWN_DEVICE} (ClientConfigurationError)." in err
    assert fake.paths == ["quantum-computers"]


def test_an_expired_tokens_file_says_no_usable_token(
    server: Callable[..., Server], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    tokens = tmp_path / "made-up-tokens.json"
    tokens.write_text(_body({"access_token": TOKEN}))
    monkeypatch.delenv("IQM_TOKEN")
    monkeypatch.setenv("IQM_TOKENS_FILE", str(tokens))
    fake = server()
    _, err = capture(1)
    assert f"error: {NO_TOKEN} (ClientAuthenticationError)." in err
    assert str(tokens) not in err
    assert fake.requests == []


# --- rule 13: a non-finite value ---------------------------------------------------------------


def test_a_non_finite_value_is_kept_as_a_tag_and_stays_unavailable(
    server: Callable[..., Server],
) -> None:
    bodies = default_bodies()
    text = bodies["calibration-sets/garnet/default/metrics"]
    document = json.loads(text)
    first = document["observations"][0]
    name, value = first["dut_field"], first["value"]
    # A server body with a bare NaN token, which Python's json (and so requests) accepts.
    bodies["calibration-sets/garnet/default/metrics"] = text.replace(
        f'"value": {json.dumps(value)}', '"value": NaN', 1
    )
    server(bodies)
    out, _ = capture(0)
    shown = json.loads(runner.invoke(app, ["snapshot", "show", out.strip(), "--json"]).stdout)
    (stored,) = [
        o
        for o in shown["provider_raw"]["quality_metric_set"]["observations"]
        if o["dut_field"] == name
    ]
    assert stored["value"] == {"$float": "nan"}
    text_output = runner.invoke(app, ["snapshot", "show", out.strip()]).stdout
    assert f"unavailable, {NOT_REAL_REASON}: 1" in text_output
