"""Offline dashboard contract, including the optional policy PDF inventory."""

import json
from pathlib import Path

import pytest

from scripts.offline_acceptance import NetworkGuard


@pytest.mark.parametrize(
    "event,args",
    [
        ("socket.getaddrinfo", ("external.invalid", 443)),
        ("socket.gethostbyname", ("example.invalid",)),
        ("socket.gethostbyaddr", ("192.0.2.8",)),
        ("socket.connect", (object(), ("203.0.113.3", 443))),
        ("socket.connect", (object(), ("::ffff:192.0.2.8", 443, 0, 0))),
        ("socket.bind", (object(), ("0.0.0.0", 5000))),
        ("socket.sendto", (object(), ("192.0.2.8", 53))),
        ("socket.sendmsg", (object(), ("192.0.2.8", 53))),
    ],
)
def test_nonlocal_socket_attempts_are_blocked_and_counted(event, args):
    guard = NetworkGuard()
    with pytest.raises(PermissionError):
        guard(event, args)
    assert guard.blocked == [event]


def test_localhost_traffic_and_nonnetwork_events():
    guard = NetworkGuard()
    guard("open", ("app.py",))
    guard("socket.getaddrinfo", ("localhost", 5000))
    guard("socket.connect", (object(), ("127.0.0.1", 5000)))
    guard("socket.connect", (object(), ("::1", 5000, 0, 0)))
    assert not guard.blocked


def test_all_flask_routes_on_frozen_data(monkeypatch):
    monkeypatch.delenv("CIE_TRIGGER_PROFILE", raising=False)
    from app import app

    client = app.test_client()
    expected = json.loads(
        (Path(__file__).resolve().parents[1] / "docs/baseline-03515bd.json").read_bytes()
    )
    digest = expected["artifacts"]["Datasets/processed/model_predictions.csv"]["sha256"]
    paths = {r.rule for r in app.url_map.iter_rules() if r.rule.startswith("/api/")}
    api = {}
    for route in sorted(paths):
        with client.get(route) as response:
            assert response.status_code == 200 and response.is_json, route
            api[route.removeprefix("/api/")] = response.get_json()
    assert len(api) == 9
    assert api["summary"]["rainfall_rows"] == 6067
    assert api["rainfall"]["station_count"] == 4 and len(api["rainfall"]["values"]) == 30
    assert isinstance(api["reservoirs"], list) and len(api["reservoirs"]) == 5
    for name in ("risk-config", "current-risk", "risk-history", "replay"):
        assert api[name]["status"] == "ok"
        assert api[name]["dataset_sha256"] == digest
        assert api[name]["config"]["profile_id"] == "phase1_demo_v1"
    assert api["current-risk"]["date"] == "2025-05-09"
    assert len(api["replay"]["dates"]) == 1135 and api["replay"]["trigger_active_days"] == 25
    assert api["system-status"]["stages"][2]["state"] == "ONLINE"
    policy = api["policy-status"]
    folder = Path(__file__).resolve().parents[1] / "knowledge_base"
    assert sorted(doc["name"] for doc in policy["documents"]) == sorted(
        p.name for p in folder.rglob("*.pdf")
    )
    assert policy["corpus_state"] == ("READY" if policy["documents"] else "PENDING")
    assert all(
        policy[name] == "PENDING" for name in ("retrieval_state", "llm_state", "verification_state")
    )
    assert client.get("/api/replay?cutoff=12:00").status_code == 400
    assert client.get("/api/reservoirs?date=bad").status_code == 400
    assert client.get("/api/current-risk?profile=bad").json["status"] == "degraded"
