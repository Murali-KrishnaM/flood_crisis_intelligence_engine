"""Measure retrieval, designated answer spans and controls separately against registered pages."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from policy_service import PolicyService
from scripts import policy_ollama
from scripts.asset_schema import require
from scripts.policy_answer import answer, review
from scripts.policy_corpus import catalog, digest, load_snapshot
from scripts.risk_profiles import read_object

REFERENCE = ROOT / "docs/answer-evaluation.json"
SETS = {
    "development": ROOT / "tests/fixtures/policy_answers.json",
    "challenge": ROOT / "tests/fixtures/policy_answer_challenge.json",
}


def selection_identity() -> dict:
    return {
        "prompt_sha256": hashlib.sha256(policy_ollama.PROMPT.encode()).hexdigest(),
        "options": policy_ollama.OPTIONS.copy(),
    }


def validate_targets(questions, pages):
    seen = set()
    for q in questions:
        require(q["id"] not in seen and isinstance(q["targets"], list), "Duplicate or invalid question")
        seen.add(q["id"])
        for target in q["targets"]:
            text = pages.get((target["source"], target["page"]), "")
            start, end = target["start"], target["end"]
            require(
                0 <= start < end <= len(text)
                and hashlib.sha256(text[start:end].encode()).hexdigest() == target["sha256"],
                "Target span differs from registered evidence",
            )


def _contains(rows, targets):
    return any(
        (row["source"], row["page"]) == (t["source"], t["page"])
        and row["start"] <= t["start"] < t["end"] <= row["end"]
        for row in rows
        for t in targets
    )


def measure(questions, run):
    cases = {}
    for q in questions:
        hits, result = run(q["query"])
        targets = q["targets"]
        claims = result["claims"]
        status = result["status"]
        require(
            status in ("answered", "conflict", "insufficient_evidence"), "Answer service unavailable"
        )
        require(
            bool(claims) == (status != "insufficient_evidence")
            and all(c["label"] == "Supported" for c in claims),
            "Invalid attribution",
        )
        cases[q["id"]] = {
            "target": bool(targets),
            "retrieved": _contains(hits, targets),
            "decision": status,
            "reason": result["reason"],
            "lead_hit": status == "answered" and _contains(claims[:1], targets),
            "answer_hit": status == "answered" and _contains(claims, targets),
            "claim_ids": [c["claim_id"] for c in claims],
        }
    positives = [c for c in cases.values() if c["target"]]
    negatives = [c for c in cases.values() if not c["target"]]
    require(bool(positives) and bool(negatives), "Need answer targets and abstention controls")
    return {
        "targets": len(positives),
        "controls": len(negatives),
        "retrieval_hits": sum(c["retrieved"] for c in positives),
        "answered": sum(c["decision"] == "answered" for c in positives),
        "lead_hits": sum(c["lead_hit"] for c in positives),
        "answer_hits": sum(c["answer_hit"] for c in positives),
        "claims_checked": sum(len(c["claim_ids"]) for c in cases.values()),
        "control_abstentions": sum(c["decision"] == "insufficient_evidence" for c in negatives),
        "cases": cases,
    }


def check_reference(result, expected):
    require(
        result["controls"] == result["control_abstentions"] and result["answer_hits"] > 0,
        "Answer acceptance requires positive evidence and all controls to abstain",
    )
    require(digest(result) == digest(expected), "Fixture, answer decision or attributed quote drift")


def evaluate(service, sets):
    snapshot = load_snapshot(service.root, catalog(service.root))
    generation = digest(snapshot)
    pages = {(p["source"], p["page"]): p["text"] for p in snapshot["pages"] if p["status"] == "indexed"}
    info = policy_ollama.identity()

    def run(question):
        search = service.search(question)
        require(search.get("generation") == generation, "Source drift")
        result = answer(service, question)
        require(
            result.get("generation") == generation and result.get("audit_id") is not None,
            "Answer unavailable or evidence changed",
        )
        if result["model"]:
            require(
                all(result["model"][k] == v for k, v in info.items()), "Model changed during evaluation"
            )
        require(review(service, result["audit_id"], question) == result, "Receipt replay differs")
        return search["hits"], result

    output = {"generation": generation, "ollama": info, "sets": {}}
    for name, path in sets.items():
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        questions = json.loads(raw)
        validate_targets(questions, pages)
        output["sets"][name] = {
            "fixture_lf_sha256": hashlib.sha256(raw).hexdigest(),
            **measure(questions, run),
        }
    return output


def verify_run(measured: dict, reference: dict) -> None:
    """Each validated server build has a digest binding its exact runtime and measured outcomes."""
    require(reference["selection"] == selection_identity(), "Changed selection instructions")
    expected = reference["measured"]
    version = measured["ollama"]["version"]
    verified = reference["verified_runs"].get(version)
    require(verified is not None, "Unreviewed Ollama version")
    require(
        digest(measured) == verified["measurement_sha256"]
        and expected["generation"] == measured["generation"]
        and expected["sets"].keys() == measured["sets"].keys(),
        "Changed runtime, corpus, questions or selections",
    )
    for key, data in measured["sets"].items():
        check_reference(data, expected["sets"][key])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Compare the live local run to the reviewed reference"
    )
    args = parser.parse_args(argv)
    service = PolicyService(ROOT)
    try:
        measured = evaluate(service, SETS)
        print(json.dumps(measured, indent=2, allow_nan=False))
        if args.check:
            verify_run(measured, read_object(REFERENCE))
    except (ValueError, KeyError, TypeError, OSError, RecursionError, policy_ollama.ModelError):
        print(
            "Answer check failed. Inspect the model, current sources, audit storage and measured results.",
            file=sys.stderr,
        )
        return 1
    finally:
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
