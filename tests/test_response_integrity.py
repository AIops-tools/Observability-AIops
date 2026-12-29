"""Exercise the public read path with real HTTPX response decoding."""

import httpx
import pytest

from observability_aiops.config import TargetConfig
from observability_aiops.connection import ObservabilityApiError, ObservabilityConnection

PATH = "/api/v1/query"


def _connection(monkeypatch, response, method="GET", path=PATH):
    def handler(request):
        assert request.method == method and request.url.path.endswith(path)
        return response

    monkeypatch.setattr(TargetConfig, "secret", property(lambda self: "fixture"))
    target = TargetConfig(name="lab", platform="prometheus", host="api.test")
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://api.test")
    return ObservabilityConnection(target, client=client)


@pytest.mark.parametrize(
    "status, body",
    [
        (200, b""),
        (204, b""),
        (200, b"   "),
        (200, b"null"),
        (200, b"<html>private-marker</html>"),
        (200, b'{"items":['),
        (200, b"\xff"),
    ],
)
def test_invalid_read_is_not_an_empty_inventory(monkeypatch, status, body):
    conn = _connection(monkeypatch, httpx.Response(status, content=body))
    with pytest.raises(ObservabilityApiError) as raised:
        conn.prom_get(PATH)
    assert raised.value.status_code == status
    assert raised.value.path == PATH
    assert "private-marker" not in str(raised.value)


def test_valid_json_still_passes_through(monkeypatch):
    payload = {"status": "success", "data": {"result": []}}
    conn = _connection(monkeypatch, httpx.Response(200, json=payload))
    assert conn.prom_get(PATH) == payload


def test_empty_write_ack_and_unreadable_write_response(monkeypatch):
    from observability_aiops.mcp_server._shared import tool_errors

    conn = _connection(monkeypatch, httpx.Response(204), "POST", "/-/reload")
    assert conn.prom_reload() == {}

    # The write was sent. Losing the response is not confirmation either way.
    conn = _connection(
        monkeypatch, httpx.Response(200, text="<html>private-marker</html>"), "POST", "/-/reload"
    )

    @tool_errors()
    def perform():
        return conn.prom_reload()

    outcome = perform()
    assert outcome["outcomeUnknown"] is True
    assert "private-marker" not in str(outcome)


@pytest.mark.parametrize("body", ["ready\n", ""])
def test_loki_ready_is_a_status_probe(monkeypatch, body):
    conn = _connection(monkeypatch, httpx.Response(200, text=body), path="/ready")
    conn._target = TargetConfig(name="lab", platform="loki", host="api.test")
    assert conn.loki_get("/ready") == {}
