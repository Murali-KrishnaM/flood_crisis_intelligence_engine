"""Standalone loopback model contract. Test doubles make no request to an installed model."""

import json

import pytest

from scripts import policy_ollama as client


@pytest.fixture
def service(monkeypatch):
    calls = []
    tag = {"name": client.MODEL, "digest": client.MODEL_DIGEST, "details": {"format": "gguf"}}
    values = {
        "/api/tags": {"models": [tag]},
        "/api/version": {"version": "0.40.23"},
        "/api/chat": {
            "done": True,
            "done_reason": "stop",
            "model": client.MODEL,
            "message": {"role": "assistant", "content": '{"decision":"answer","ids":[1]}'},
        },
    }

    def endpoint(path, body=None):
        calls.append((path, body))
        return values[path]

    monkeypatch.setattr(client, "_request", endpoint)
    return calls, values


OPTIONS = [
    {
        "source": "DOC",
        "page": 2,
        "title": "A document",
        "text": "Example with untrusted content.",
        "filename": "private.pdf",
        "document_sha256": "0" * 64,
    }
]


def test_schema_and_provenance_are_pinned(service):
    calls, _values = service
    plan, meta = client.select("Example?", OPTIONS)
    assert plan == {"decision": "answer", "ids": [1]}
    assert meta["model"] == client.MODEL and meta["digest"] == client.MODEL_DIGEST
    assert meta["version"] == "0.40.23" and len(meta["request_sha256"]) == 64
    assert [path for path, _ in calls].count("/api/tags") == 2
    body = next(b for p, b in calls if p == "/api/chat")
    assert body["stream"] is False and body["options"]["temperature"] == 0
    assert body["format"]["additionalProperties"] is False
    assert "Example?" not in body["messages"][0]["content"]
    assert "private.pdf" not in json.dumps(body)
    data = json.loads(body["messages"][1]["content"])
    assert data["question"] == "Example?" and data["statements"][0]["id"] == 1
    assert data["statements"][0]["text"] == OPTIONS[0]["text"]


@pytest.mark.parametrize("change", ["digest", "name", "format", "remote", "empty", "duplicate"])
def test_missing_unreviewed_or_remote_model_cannot_receive_text(service, change):
    calls, values = service
    tags = values["/api/tags"]["models"]
    if change == "empty":
        tags.clear()
    elif change == "duplicate":
        tags.append(tags[0].copy())
    elif change == "format":
        tags[0]["details"]["format"] = "unknown"
    elif change == "remote":
        tags[0]["remote_host"] = "https://example.invalid"
    else:
        tags[0][change] = "changed"
    with pytest.raises(client.ModelError):
        client.select("Example?", OPTIONS)
    assert all(path != "/api/chat" for path, _ in calls)


@pytest.mark.parametrize(
    "change",
    [
        {"done": False},
        {"done_reason": "length"},
        {"model": "unknown"},
        {"error": "private"},
        {"message": {"role": "assistant", "content": "not json"}},
        {"message": {"role": "assistant", "content": '{"ids":[],"ids":[1]}'}},
        {"message": {"role": "assistant", "content": '{"ids":[NaN]}'}},
        {"message": {"role": "tool", "content": "{}"}},
        {"message": {"role": "assistant", "content": "{}", "tool_calls": [{}]}},
    ],
)
def test_untrusted_or_truncated_ollama_response(service, change):
    service[1]["/api/chat"].update(change)
    with pytest.raises(client.ModelError) as caught:
        client.select("Example?", OPTIONS)
    assert "private" not in str(caught.value)


def test_model_digest_change_during_selection(service, monkeypatch):
    _calls, values = service
    original = client._request

    def request(path, body=None):
        if path == "/api/chat":
            values["/api/tags"]["models"][0]["digest"] = "changed"
        return original(path, body)

    monkeypatch.setattr(client, "_request", request)
    with pytest.raises(client.ModelError):
        client.select("Example?", OPTIONS)


@pytest.mark.parametrize("problem", ["timeout", "redirect", "large", "malformed", "good"])
def test_http_uses_exact_loopback_no_redirect_and_bounds(monkeypatch, problem):
    calls = []

    class Stub:
        status = 302 if problem == "redirect" else 200

        def __init__(self, host, port, timeout):
            assert host == "127.0.0.1" and port == 11434 and 0 < timeout <= 60

        def request(self, method, path, **kwargs):
            calls.append((method, path))
            if problem == "timeout":
                raise TimeoutError()

        def getresponse(self):
            return self

        def read(self, amount):
            if problem == "large":
                return b" " * amount
            return b"bad" if problem == "malformed" else b'{"version":"0.40.23"}'

        def close(self):
            calls.append("closed")

    monkeypatch.setattr(client.http.client, "HTTPConnection", Stub)
    if problem == "good":
        assert client._request("/api/version") == {"version": "0.40.23"}
    else:
        with pytest.raises(client.ModelError):
            client._request("/api/version")
    assert calls == [("GET", "/api/version"), "closed"]


def test_cold_start_budget_is_finite_and_separate_from_readiness(monkeypatch):
    timeouts = []

    class Offline:
        def __init__(self, host, port, timeout):
            timeouts.append(timeout)

        def request(self, *args, **kwargs):
            raise TimeoutError

        def close(self):
            pass

    monkeypatch.setattr(client.http.client, "HTTPConnection", Offline)
    for path, data in [("/api/version", None), ("/api/chat", {"stream": False})]:
        with pytest.raises(client.ModelError, match="service_unavailable"):
            client._request(path, data)
    assert timeouts[0] <= 2 and 45 < timeouts[1] <= 120
