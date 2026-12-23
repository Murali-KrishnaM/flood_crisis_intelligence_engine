from __future__ import annotations

import json
from functools import partial
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from data_service import DataService
from policy_service import PolicyService
from risk_engine import RiskEngine
from scripts.policy_answer import answer
from scripts.policy_crosscheck import ask as crosscheck
from scripts.policy_explain import explain
from scripts.reservoir_quality import parse_cutoff

ROOT = Path(__file__).resolve().parent
app = Flask(__name__, template_folder=str(ROOT / "templates"), static_folder=str(ROOT / "static"))

service = DataService(ROOT)
risk = RiskEngine(service)
policy = PolicyService(ROOT)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/summary")
def summary():
    return jsonify(service.summary())


@app.get("/api/risk-config")
def risk_config():
    return jsonify(risk.configuration(request.args.get("profile")))


@app.get("/api/current-risk")
def current_risk():
    return jsonify(risk.current_risk(request.args.get("profile")))


@app.get("/api/rainfall")
def rainfall():
    days = request.args.get("days", default=30, type=int)
    days = max(1, min(days, 366))
    return jsonify(service.rainfall_series(days))


@app.get("/api/risk-history")
def risk_history():
    days = request.args.get("days", default=90, type=int)
    days = max(1, min(days, 2000))
    return jsonify(risk.history(days, request.args.get("profile")))


@app.get("/api/reservoirs")
def reservoirs():
    date = request.args.get("date")
    try:
        return jsonify(service.reservoirs(date=date, cutoff=request.args.get("cutoff")))
    except (ValueError, OverflowError):
        return jsonify(error="Invalid reservoir date or cutoff. Use YYYY-MM-DD or YYYY-MM-DDTHH:MM[:SS]"), 400


@app.get("/api/replay")
def replay():
    date = request.args.get("date")
    cutoff = request.args.get("cutoff")
    if cutoff is not None:
        try:
            parse_cutoff(cutoff)
        except ValueError:
            return jsonify(error="Invalid source-clock cutoff"), 400
        if date is None:
            return jsonify(error="Reservoir cutoff requires a replay date"), 400
    return jsonify(risk.replay(date=date, profile=request.args.get("profile"), cutoff=cutoff))


@app.get("/api/policy-status")
def policy_status():
    return jsonify(policy.status())


def _single_field(pairs):
    if len(pairs) != 1:
        raise ValueError("Expected one field")
    return dict(pairs)


def _policy_response(field, operation):
    if request.content_length is None or request.content_length > 2048:
        return jsonify(status="invalid_request", error="Use a JSON request of at most 2048 bytes."), 413
    try:
        data = json.loads(request.get_data(), object_pairs_hook=_single_field) if request.is_json else None
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict) or not isinstance(data.get(field), str):
        return jsonify(status="invalid_request", error=f"Provide one {field} in a JSON object."), 400
    try:
        result = operation(data[field])
    except ValueError as exc:
        return jsonify(status="invalid_request", error=str(exc)), 400
    response = jsonify(result)
    response.headers["Cache-Control"] = "no-store"
    return response, 503 if result["status"] == "unavailable" else 200


@app.post("/api/policy-search")
def policy_search():
    return _policy_response("query", policy.search)


@app.post("/api/policy-answer")
def policy_answer():
    return _policy_response("question", partial(answer, policy))


@app.post("/api/policy-explain")
def policy_explain():
    return _policy_response("question", partial(explain, policy))


@app.post("/api/policy-discover")
def policy_discover():
    return _policy_response("query", policy.discover)


@app.post("/api/policy-crosscheck")
def policy_crosscheck():
    return _policy_response("question", partial(crosscheck, policy))


@app.get("/api/system-status")
def system_status():
    status = risk.configuration(request.args.get("profile"))
    stages = service.system_status(trigger_available=status["status"] == "ok", policy=policy.status())
    return jsonify(stages)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
