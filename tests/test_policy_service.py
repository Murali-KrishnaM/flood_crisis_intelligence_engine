"""Flask policy search is optional, local, bounded and independent of trigger state."""

from __future__ import annotations

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor

import pytest

import app
import policy_service
from scripts.policy_corpus import Source, build, cache_path

CONTENT = "The neighbourhood rain gardens capture runoff. <script>window.injected=true</script>"


@pytest.fixture
def document(tmp_path, monkeypatch):
    pdf = tmp_path / "knowledge_base/local/example.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF-1.6\nsample\n%%EOF\n")
    entry = Source(
        "EG",
        "Local example",
        pdf.relative_to(tmp_path).as_posix(),
        hashlib.sha256(pdf.read_bytes()).hexdigest(),
        2,
        1,
    )
    monkeypatch.setattr(policy_service, "catalog", lambda _: [entry])
    service = policy_service.PolicyService(tmp_path)
    monkeypatch.setattr(app, "policy", service)
    yield tmp_path, service, entry
    service.close()


def ready(document):
    root, service, entry = document
    build(root, [entry], lambda _: [CONTENT, ""])
    return service


def test_startup_then_build_then_stale(document):
    root, service, entry = document
    client = app.app.test_client()
    original = client.get("/api/current-risk").get_json()
    assert service.status()["retrieval_state"] == "PENDING"
    response = client.post("/api/policy-search", json={"query": "rain gardens"})
    assert response.status_code == 503 and response.json["hits"] == []
    ready(document)
    summary = client.get("/api/policy-status").get_json()
    assert summary["retrieval_state"] == "READY"
    assert summary["index"]["indexed"] == 1 and summary["index"]["excluded"]["blank"] == 1
    response = client.post("/api/policy-search", json={"query": "rain gardens"})
    assert response.status_code == 200 and response.json["hits"][0]["excerpt"] == CONTENT
    assert response.headers["Cache-Control"] == "no-store"
    assert str(root) not in response.get_data(as_text=True)
    assert client.get("/api/system-status").json["stages"][4]["state"] == "READY"
    pdf = root / entry.path
    before = pdf.stat()
    pdf.write_bytes(pdf.read_bytes().replace(b"sample", b"broken"))
    os.utime(pdf, ns=(before.st_atime_ns, before.st_mtime_ns))
    response = client.post("/api/policy-search", json={"query": "rain gardens"})
    assert response.status_code == 503 and response.json["hits"] == []
    assert client.get("/api/system-status").json["stages"][4]["state"] == "DEGRADED"
    assert client.get("/api/current-risk").json == original


def test_malformed_snapshot_never_leaks_text(document):
    root, _, entry = document
    service = ready(document)
    assert service.search("runoff")["hits"]
    cache_path(root, [entry]).write_text('{"broken":"do not show this"}')
    assert service.status()["retrieval_state"] == "DEGRADED"
    answer = service.search("runoff")
    assert not answer["hits"] and "do not show" not in str(answer)


def test_excessive_json_nesting_is_rejected(document):
    root, _, entry = document
    service = ready(document)
    client = app.app.test_client()
    nested = b"[" * 1024 + b"]" * 1024
    response = client.post("/api/policy-search", data=nested, content_type="application/json")
    assert response.status_code == 400 and response.json["status"] == "invalid_request"
    before = client.get("/api/current-risk").json
    cache_path(root, [entry]).write_bytes(nested)
    assert service.status()["retrieval_state"] == "DEGRADED"
    assert client.post("/api/policy-search", json={"query": "rain"}).status_code == 503
    assert client.get("/api/current-risk").json == before


def test_concurrent_queries_and_absence(document):
    service = ready(document)
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(service.search, ["rain gardens", "astronauts"] * 6))
    assert all(result["status"] == "matched" for result in results[::2])
    assert all(
        result["status"] == "insufficient_evidence" and result["hits"] == [] for result in results[1::2]
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"query": False},
        {"query": ""},
        {"query": "x" * 241},
        {"query": "water", "path": "outside.pdf"},
        ["water"],
    ],
)
def test_query_schema(document, payload):
    ready(document)
    response = app.app.test_client().post("/api/policy-search", json=payload)
    assert response.status_code == 400 and response.json["status"] == "invalid_request"


def test_only_bounded_json_post(document):
    ready(document)
    client = app.app.test_client()
    assert client.get("/api/policy-search?query=x").status_code == 405
    assert client.post("/api/policy-search", data=b"abc", content_type="text/plain").status_code == 400
    assert (
        client.post("/api/policy-search", data=b"{", content_type="application/json").status_code == 400
    )
    assert client.post("/api/policy-search", json={"query": "x" * 2049}).status_code == 413


def test_untrusted_markup_stays_text_on_a_narrow_screen(document):
    import threading

    from playwright.sync_api import expect, sync_playwright
    from werkzeug.serving import make_server

    ready(document)
    server = make_server("127.0.0.1", 0, app.app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}/"
    errors = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=["--disable-background-networking", "--no-proxy-server"])
            page = browser.new_page(viewport={"width": 390, "height": 844}, service_workers="block")

            def route_local(route):
                if route.request.url.startswith(base):
                    route.continue_()
                else:
                    errors.append("External request")
                    route.abort()

            page.route("**/*", route_local)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(base, wait_until="networkidle")
            page.locator(".policy-examples button").first.click()
            expect(page.locator("#policy-results blockquote")).to_have_text(CONTENT)
            expect(page.locator("#policy-results script")).to_have_count(0)
            assert page.evaluate("window.injected") is None
            page.locator(".policy-citation summary").click()
            expect(page.locator(".policy-citation")).to_contain_text("PDF SHA-256")
            assert page.locator(".policy-panel").evaluate(
                "(panel)=>panel.scrollWidth <= panel.clientWidth"
            )
            page.locator("#policy-query").fill("new query")
            expect(page.locator(".policy-hit")).to_have_count(0)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    assert not errors
