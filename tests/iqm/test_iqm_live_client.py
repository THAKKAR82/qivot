"""`qivot snapshot capture --provider iqm` through iqm-client's own client (IQM-3), over real
HTTP on this machine.

An HTTP server on 127.0.0.1 answers from the made-up sets of
``tests/fixtures/iqm_quality_metrics/``, and iqm-client's real ``IQMServerClient``,
executor, storage, token manager and parsing run unchanged, through requests and a socket.
Only loopback connections are allowed (``conftest.loopback_only_connect``); any other address
stays forbidden, so a redirect that were followed off this machine would fail the test. The
client is pointed at the local server through ``live_client.SERVER_URL``; the command itself
always uses the fixed server. ``TOKEN`` is made up."""

import inspect
import json
import os
import socket
import threading
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from iqm.iqm_server_client.iqm_server_client import IQMServerClient
from typer.testing import CliRunner

from conftest import REAL_IQM_INITS, loopback_only_connect
from qivot.adapters.qiskit_iqm.live import (
    NO_NETWORK,
    NO_TOKEN,
    NOT_FOUND,
    RATE_LIMITED,
    READS,
    REJECTED_TOKEN,
    SERVER_ERROR,
    UNKNOWN_DEVICE,
    UNREADABLE,
    redirect_message,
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
OUTSIDE = "made-up reply from another address"
"""What a redirect target answers; it must never be read or stored."""
runner = CliRunner()

LIST = "/api/v1/quantum-computers"
STATIC = "/api/v1/quantum-computers/garnet/artifacts/static-quantum-architectures"
DYNAMIC = "/api/v1/calibration-sets/garnet/default/dynamic-quantum-architecture"
METRICS = "/api/v1/calibration-sets/garnet/default/metrics"


def load(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))  # type: ignore[no-any-return]


@dataclass
class Reply:
    status: int = 200
    body: str = ""
    headers: dict[str, str] = field(default_factory=dict)


def _json(value: Any) -> Reply:
    return Reply(body=json.dumps(value))


def default_routes() -> dict[str, Reply]:
    quality_metric_set = load("set_a.short.json")
    architecture = load("garnet_architecture.json")
    del architecture["qivot_made_up"]
    return {
        LIST: _json(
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
        STATIC: _json([architecture]),
        DYNAMIC: _json(
            {
                "calibration_set_id": quality_metric_set["describes_id"],
                "qubits": architecture["qubits"],
                "computational_resonators": architecture["computational_resonators"],
                "gates": {},
            }
        ),
        METRICS: _json(quality_metric_set),
    }


class LocalServer:
    """An HTTP server on 127.0.0.1 that answers by path and records every request."""

    def __init__(self, routes: dict[str, Reply]) -> None:
        self.routes = routes
        self.requests: list[tuple[str, dict[str, str]]] = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                server.requests.append((self.path, dict(self.headers)))
                reply = server.routes.get(self.path, Reply(404, '{"message": "not found"}'))
                body = reply.body.encode()
                self.send_response(reply.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                for key, value in reply.headers.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format: str, *args: Any) -> None:
                return

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.closed = False

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    @property
    def paths(self) -> list[str]:
        return [path for path, _headers in self.requests]

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self.httpd.shutdown()
            self.httpd.server_close()


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Callable[..., LocalServer]]:
    home = tmp_path / "user"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("QIVOT_HOME", str(tmp_path / "live-iqm"))
    monkeypatch.delenv("QCI_HOME", raising=False)
    for name in ("IQM_SERVER_URL", "IQM_QUANTUM_COMPUTER", "IQM_TOKENS_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("IQM_TOKEN", TOKEN)
    monkeypatch.setattr(socket.socket, "connect", loopback_only_connect)
    for cls, init in REAL_IQM_INITS.items():
        monkeypatch.setattr(cls, "__init__", init)
    started: list[LocalServer] = []

    def start(routes: dict[str, Reply] | None = None, *, point: bool = True) -> LocalServer:
        server = LocalServer(default_routes() if routes is None else routes)
        started.append(server)
        if point:
            monkeypatch.setattr(live_client, "SERVER_URL", server.url)
        return server

    yield start
    for server in started:
        server.close()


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
    serve: Callable[..., LocalServer],
) -> None:
    server = serve()
    out, _ = capture(0)
    assert server.paths == [LIST, STATIC, DYNAMIC, METRICS]
    # iqm-client, not Qivot, read the token from IQM_TOKEN and sent it.
    assert all(h.get("Authorization") == f"Bearer {TOKEN}" for _path, h in server.requests)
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

    monkeypatch.setattr(live_client, "_RedirectFreeServerClient", ServerClient)
    monkeypatch.setattr(live_client, "IQMServerExecutor", Part)
    monkeypatch.setattr(live_client, "IQMServerStorage", Part)
    monkeypatch.setattr(live_client, "IQMClient", Client)
    live_client.create_client("garnet")
    assert built == [(("https://resonance.iqm.tech",), {"quantum_computer": "garnet"})]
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


# --- redirects (the outside check's first finding) ---------------------------------------------


def test_iqm_client_still_sends_the_keyword_arguments_qivot_adds() -> None:
    """The redirect guard overrides iqm-client's public ``prepare_request_kwargs``, whose
    result ``send_request`` passes to requests. This fails if iqm-client changes either."""
    source = inspect.getsource(IQMServerClient.send_request)
    assert "self.prepare_request_kwargs(" in source
    assert "**request_kwargs" in source
    parameters = inspect.signature(IQMServerClient.prepare_request_kwargs).parameters
    assert {"is_mutating", "headers", "params", "timeout"} <= set(parameters)


def _redirect(to: str, status: int = 302) -> Reply:
    return Reply(status, "", {"Location": to})


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
@pytest.mark.parametrize("path", [LIST, STATIC, DYNAMIC, METRICS])
def test_a_redirect_to_another_host_is_refused_and_never_followed(
    serve: Callable[..., LocalServer], status: int, path: str
) -> None:
    outside = {route: Reply(body=json.dumps(OUTSIDE)) for route in default_routes()}
    other = serve(outside, point=False)
    routes = default_routes()
    routes[path] = _redirect(f"http://localhost:{other.port}{path}", status)
    server = serve(routes)
    _, err = capture(1)
    assert f"error: {redirect_message(status)} (RedirectRefusedError)." in err
    assert "Nothing was stored." in err
    assert other.requests == []
    assert server.paths[-1] == path
    assert _store_bytes() == b""
    assert str(other.port) not in err


def test_a_redirect_to_the_same_host_is_refused(serve: Callable[..., LocalServer]) -> None:
    routes = default_routes()
    routes[METRICS] = _redirect(f"{METRICS}/moved")
    routes[f"{METRICS}/moved"] = routes[LIST]
    server = serve(routes)
    _, err = capture(1)
    assert f"error: {redirect_message(302)} (RedirectRefusedError)." in err
    assert f"{METRICS}/moved" not in server.paths
    assert _store_bytes() == b""


def test_a_redirect_to_plain_http_elsewhere_is_refused(
    serve: Callable[..., LocalServer],
) -> None:
    """A followed redirect to another address would hit the socket guard instead."""
    routes = default_routes()
    routes[STATIC] = _redirect("http://resonance.iqm.tech/api/v1/elsewhere", 301)
    serve(routes)
    _, err = capture(1)
    assert f"error: {redirect_message(301)} (RedirectRefusedError)." in err
    assert _store_bytes() == b""


# --- rule 8: messages by status, never by body (the outside check's third finding) -------------


@pytest.mark.parametrize(
    "body",
    [
        json.dumps({"message": f"made-up Bearer {TOKEN}", "error_code": "x"}),
        json.dumps({"error": "made-up shape iqm-client cannot read"}),
        json.dumps(["made-up", "list"]),
        f"<html>made-up page {TOKEN}</html>",
        "",
    ],
    ids=["iqm-shape", "other-json", "json-list", "html", "empty"],
)
@pytest.mark.parametrize(
    ("status", "message"),
    [(401, REJECTED_TOKEN), (403, REJECTED_TOKEN), (404, NOT_FOUND), (429, RATE_LIMITED)],
)
def test_an_error_status_is_reported_by_its_status_whatever_the_body(
    serve: Callable[..., LocalServer], status: int, message: str, body: str
) -> None:
    routes = default_routes()
    routes[METRICS] = Reply(status, body)
    serve(routes)
    _, err = capture(1)
    assert f"error: {message} (HttpStatusError, HTTP {status}). Nothing was stored." in err
    assert "made-up" not in err and "html" not in err
    assert _store_bytes() == b""


@pytest.mark.parametrize("status", [500, 502, 503])
def test_a_server_error_status_is_reported_by_its_status(
    serve: Callable[..., LocalServer], status: int
) -> None:
    routes = default_routes()
    routes[LIST] = Reply(status, "made-up")
    serve(routes)
    _, err = capture(1)
    assert f"error: {SERVER_ERROR} (HttpStatusError, HTTP {status})." in err


@pytest.mark.parametrize(
    ("path", "body", "kind"),
    [
        (METRICS, "<html>made-up page</html>", "JSONDecodeError"),
        (DYNAMIC, json.dumps({"unexpected": TOKEN}), "ValidationError"),
    ],
)
def test_a_reply_qivot_cannot_read_says_so(
    serve: Callable[..., LocalServer], path: str, body: str, kind: str
) -> None:
    routes = default_routes()
    routes[path] = Reply(200, body)
    serve(routes)
    _, err = capture(1)
    assert f"error: {UNREADABLE} ({kind}). Nothing was stored." in err
    assert "made-up" not in err


def test_no_network_says_so(serve: Callable[..., LocalServer]) -> None:
    server = serve()
    server.close()
    _, err = capture(1)
    assert f"error: {NO_NETWORK} (ConnectionError). Nothing was stored." in err


def test_an_unknown_device_never_prints_the_device_list(
    serve: Callable[..., LocalServer],
) -> None:
    routes = default_routes()
    devices = json.loads(routes[LIST].body)
    devices["quantum_computers"] = devices["quantum_computers"][1:]
    routes[LIST] = _json(devices)
    server = serve(routes)
    _, err = capture(1)
    assert f"error: {UNKNOWN_DEVICE} (ClientConfigurationError)." in err
    assert server.paths == [LIST]


def test_an_expired_tokens_file_says_no_usable_token(
    serve: Callable[..., LocalServer], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    tokens = tmp_path / "made-up-tokens.json"
    tokens.write_text(json.dumps({"access_token": TOKEN}))
    monkeypatch.delenv("IQM_TOKEN")
    monkeypatch.setenv("IQM_TOKENS_FILE", str(tokens))
    server = serve()
    _, err = capture(1)
    assert f"error: {NO_TOKEN} (ClientAuthenticationError)." in err
    assert str(tokens) not in err
    assert server.requests == []


# --- rule 13: a non-finite value ---------------------------------------------------------------


def test_a_non_finite_value_is_kept_as_a_tag_and_stays_unavailable(
    serve: Callable[..., LocalServer],
) -> None:
    routes = default_routes()
    text = routes[METRICS].body
    document = json.loads(text)
    first = document["observations"][0]
    name, value = first["dut_field"], first["value"]
    # A server body with a bare NaN token, which Python's json (and so requests) accepts.
    routes[METRICS] = Reply(body=text.replace(f'"value": {json.dumps(value)}', '"value": NaN', 1))
    serve(routes)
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
