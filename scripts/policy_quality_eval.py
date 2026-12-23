"""Separate search ranks, checked source spans, abstention, reviewer errors and answer coverage."""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from policy_service import PolicyService
from scripts import policy_answer_eval as answers
from scripts import policy_audit as audit
from scripts import policy_crosscheck as cross
from scripts import policy_evaluation as search_eval
from scripts import policy_explanation_eval as previous
from scripts import policy_generation as writer
from scripts import policy_ollama as ollama
from scripts import policy_second_review as second
from scripts import policy_supplement as supplement
from scripts.asset_schema import require
from scripts.explanation_checks import LABELS, assess, validate_draft, validate_vote
from scripts.policy_corpus import catalog, digest, load_snapshot
from scripts.policy_discovery import DiscoveryIndex
from scripts.policy_search import SearchIndex
from scripts.risk_profiles import read_object

REF = ROOT / "docs/policy-quality-evaluation.json"
FIXTURES = ROOT / "tests/fixtures"
NEW = FIXTURES / "policy_crosscheck_challenge.json"
SCANS = FIXTURES / "policy_scans.json"
PROBES = FIXTURES / "policy_crosscheck_probes.json"
METHODS = FIXTURES / "policy_methods.json"


def rows(path):
    return json.loads(path.read_bytes())


def questions():
    sets = {name: rows(path) for name, path in {**previous.SETS, "new": NEW}.items()}
    supplemental = read_object(previous.REFERENCE)["supplemental_controls"]["cases"]
    sets["related"] = [{"id": q["id"], "query": q["question"], "targets": []} for q in supplemental]
    return sets


def validate_sets(sets):
    seen = set()
    queries = {}
    repeated = {}
    pages = set()
    for path in [search_eval.QUESTIONS, search_eval.CHALLENGE]:
        for q in rows(path):
            pages.add((q["source"], q["page"]))
            queries[q["query"].casefold()] = q
    for file in [previous.REFERENCE, answers.REFERENCE]:
        data = read_object(file)
        locations = data.get("locations") or data["measured"]["locations"]
        for item in locations.values() if isinstance(locations, dict) else locations:
            pages.add((item["source"], item["page"]))
    for group in (*previous.SETS, "related", "new"):
        cases = sets[group]
        targets = sum(bool(q["targets"]) for q in cases)
        require(
            len(cases) > targets and (targets == 0 if group == "related" else targets > 0),
            "Missing targets or negative controls",
        )
        for q in cases:
            text = " ".join(q["query"].casefold().split())
            require(text and q["id"] not in seen, "Empty question or duplicate identifier")
            if group == "new" and text in queries:
                original = queries[text]
                require(not q["targets"] and original.get("targets") == [], "Repeated target question")
                repeated[q["id"]] = original["id"]
            seen.add(q["id"])
            queries[text] = q
            for t in q["targets"]:
                key = t["source"], t["page"]
                require(
                    type(t["page"]) is int and (group != "new" or key not in pages), "Reused target page"
                )
                pages.add(key)
    return repeated


def paired(questions, old, index):
    return {
        "questions_sha256": digest(questions),
        "original": search_eval.evaluate(questions, old.search),
        "extended": search_eval.evaluate(questions, index.search),
    }


def retrieval(root: Path):
    base = load_snapshot(root, catalog(root))
    block = supplement.load(root, base)
    sets = questions()
    repeated = validate_sets(sets)
    pages = {(p["source"], p["page"]): p["text"] for p in base["pages"] if p["status"] == "indexed"}
    for group in sets.values():
        answers.validate_targets(group, pages)
    new = [
        {"id": q["id"], "query": q["query"], "source": t["source"], "page": t["page"]}
        for q in sets["new"]
        for t in (q["targets"] or [{"source": None, "page": None}])
    ]
    scans = rows(SCANS)
    expected = {(s["source"], s["page"]) for s in block["scans"]}
    require(
        {(s["source"], s["page"]) for s in scans} == expected and len(scans) == len(expected),
        "Each reviewed scan needs a lookup",
    )
    with closing(SearchIndex(base)) as old, closing(DiscoveryIndex(base, block)) as index:
        result = {
            "base": old.generation,
            "supplement": digest(block),
            "summary": index.summary,
            "repeated_controls": repeated,
            "citations_checked": search_eval.check_citations(index, index.snapshot),
            "sets": {
                name: paired(items, old, index)
                for name, items in {
                    "development": rows(search_eval.QUESTIONS),
                    "challenge": rows(search_eval.CHALLENGE),
                    "new": new,
                    "scans": scans,
                }.items()
            },
        }
    return result


def measure_case(targets, hits, result, record, pages):
    """A reader match alone never counts as an answer or proof of applicability."""
    released = result["status"] == "explained"
    checks = result["checks"]
    claims = result["claims"]
    require(
        result["status"] in ("explained", "conflict", "insufficient_evidence")
        and bool(claims) == released
        and result.get("applicability") == "Unverified"
        and record.get("version") == audit.CROSSCHECK,
        "Invalid cross-check result",
    )
    quotes = result["evidence"]
    locators = []
    for quote in quotes:
        page = pages[quote["source"], quote["page"]]
        text = page[quote["start"] : quote["end"]]
        require(
            0 <= quote["start"] < quote["end"] <= len(page)
            and quote["text"] == text
            and supplement.checksum(text) == quote["quote_sha256"]
            and supplement.checksum(page) == quote["page_sha256"],
            "Quote has changed",
        )
        locators.append(
            {k: quote[k] for k in ("source", "page", "start", "end", "quote_sha256", "reader")}
        )
    if released:
        require(
            len(claims) == len(checks) == len(quotes) > 0
            and result["model"]["digest"]
            == writer.MODEL_DIGEST
            != second.MODEL_DIGEST
            == result["reviewer"]["digest"]
            and all(
                check["first_label"]
                == check["model_label"]
                == check["second_label"]
                == check["label"]
                == claim["label"]
                == "Supported"
                and check["complete"]
                and check["relevant"]
                and not check["opposing_evidence_id"]
                and not check["second_opposing_ids"]
                and check["reader_match"]
                and q["reader"]
                and claim["claim_id"] == check["claim_id"]
                and claim["evidence_id"] == check["evidence_id"] == q["claim_id"]
                for claim, check, q in zip(claims, checks, quotes)
            ),
            "A release did not satisfy both reviewers and readers",
        )
    return {
        "target": bool(targets),
        "retrieved": answers.contains(hits, targets),
        "cited_target": released and answers.contains(quotes, targets),
        "status": result["status"],
        "reason": result["reason"],
        "inferred": bool(result["model"]),
        "comparisons": sum(c["comparison_count"] for c in checks),
        "checks": [[c["first_label"], c["second_label"], c["complete"], c["reason"]] for c in checks],
        "locations": locators,
        "released": [c["claim_id"] for c in claims],
        "record_sha256": digest({k: v for k, v in record.items() if k != "checked_at"}),
    }


def summary(questions, cases):
    targets = [r for r in cases.values() if r["target"]]
    controls = [r for r in cases.values() if not r["target"]]
    return {
        "questions_sha256": digest(questions),
        "targets": len(targets),
        "controls": len(controls),
        "inferred_controls": sum(r["inferred"] for r in controls),
        "control_abstentions": sum(r["status"] == "insufficient_evidence" for r in controls),
        "retrieved": sum(r["retrieved"] for r in targets),
        "explained": sum(r["status"] == "explained" for r in targets),
        "cited_target": sum(r["cited_target"] for r in targets),
        "comparisons": sum(r["comparisons"] for r in cases.values()),
        "checked_claims": sum(len(r["checks"]) for r in cases.values()),
        "cases": cases,
    }


def run_sets(service, groups, runtimes):
    base = load_snapshot(service.root, catalog(service.root))
    pages = {(p["source"], p["page"]): p["text"] for p in base["pages"] if p["status"] == "indexed"}
    expected = service.status()["quality_index"]["generation"]
    validate_sets(groups)
    output = {}
    for group, questions in groups.items():
        answers.validate_targets(questions, pages)
        cases = {}
        for q in questions:
            query = q["query"]
            result = cross.ask(service, query)
            require(
                result.get("generation") == expected and result.get("audit_id"),
                "No checked result for " + q["id"],
            )
            for key, role in (("model", "writer"), ("reviewer", "reviewer")):
                if result[key]:
                    require(result[key] == runtimes[role], "Runtime drift")
            identifier = result["audit_id"]
            require(cross.review(service, identifier, query) == result, "Replay failed")
            record = audit.load(service.root, identifier, version=audit.CROSSCHECK)
            hits = service.discover(query, native_only=True)
            require(
                hits.get("generation") == expected
                and record["retrieved_ids"] == [h["chunk_id"] for h in hits["hits"]],
                "Changed retrieval",
            )
            cases[q["id"]] = measure_case(q["targets"], hits["hits"], result, record, pages)
        output[group] = summary(questions, cases)
    return output


def _items(probe):
    records = [{"source": "A", "page": 1, "title": "Test record", "text": probe["source"]}]
    if "other" in probe:
        records.append({"source": "B", "page": 1, "title": "Comparison record", "text": probe["other"]})
    return records


def score_probes(probes, observations):
    cases = {}
    for p in probes:
        key = p["id"]
        require(key not in cases and p["label"] in LABELS, "Invalid synthetic case")
        first, independent = observations[key]
        label, reason = assess(p["question"], p["source"], p["statement"], first, title="Test record")
        disputed = bool(first["opposing_id"] or "contradiction" in independent["relations"].values())
        supported = p["label"] == "Supported"
        correct = supported and p.get("complete", True) and not p.get("conflict", False)
        final = cross.adjudicate(p["question"], p["statement"], (label, reason), independent)
        passed = final[0] == "Supported" and not disputed
        cases[key] = {
            "first": first,
            "second": independent,
            "rules": [label, reason],
            "after_second_review": list(final),
            "first_correct": first["label"] == p["label"],
            "second_correct": independent["label"] == p["label"],
            "should_pass": correct,
            "passed": passed,
            "conflict": disputed,
            "unsupported": not supported,
            "expected_conflict": p.get("conflict", False),
        }
    values = cases.values()
    return {
        "fixture_sha256": digest(probes),
        "total": len(cases),
        "first_correct": sum(r["first_correct"] for r in values),
        "second_correct": sum(r["second_correct"] for r in values),
        "unsupported": sum(r["unsupported"] for r in values),
        "false_support": sum(r["unsupported"] and r["passed"] for r in values),
        "rejections_expected": sum(not r["should_pass"] for r in values),
        "false_accepts": sum(not r["should_pass"] and r["passed"] for r in values),
        "true_accepts": sum(r["should_pass"] and r["passed"] for r in values),
        "expected_conflicts": sum(r["expected_conflict"] for r in values),
        "correct_conflicts": sum(r["expected_conflict"] and r["conflict"] for r in values),
        "false_conflicts": sum(not r["expected_conflict"] and r["conflict"] for r in values),
        "cases": cases,
    }


def evaluate_probes(runtimes):
    """Synthetic proposals have supplied text, not PDF evidence. Batch by model for the 8 GB GPU."""
    sets = {"previous": rows(previous.VERIFICATION), "new": rows(PROBES), "methods": rows(METHODS)}
    work = {}
    for probes in sets.values():
        for probe in probes:
            question = probe["question"]
            items = _items(probe)
            claim = {"id": 1, "statement": probe["statement"]}
            validate_draft({"decision": "explain", "claims": [claim]}, len(items))
            request = writer.review_body(question, items, claim)
            vote, meta = ollama.structured_chat(request, writer.MODEL, writer.MODEL_DIGEST)
            require(
                meta == {**runtimes["writer"], "request_sha256": digest(request)},
                "Changed writer review",
            )
            validate_vote(vote, 1, len(items))
            require(probe["id"] not in work, "Duplicate probe")
            work[probe["id"]] = (vote, second.body(question, items, claim))
    observations = {}
    for key, (vote, request) in work.items():
        metadata = second.submit([request], runtimes["reviewer"]["version"])
        independent = second.validate(metadata, [request], runtimes["reviewer"]["version"])[0]
        observations[key] = (vote, independent)
    return {name: score_probes(group, observations) for name, group in sets.items()}


def configuration():
    writer_info = writer.identity()
    reviewer = second.identity()
    require(writer_info["version"] == reviewer["version"], "Inconsistent Ollama versions")
    return {
        "writer": writer_info,
        "reviewer": reviewer,
        "settings": previous.settings(),
        "assessment_prompt": digest(second.PROMPT),
        "comparison_prompt": digest(second.COMPARE),
    }


def live(root):
    config = configuration()
    with closing(PolicyService(root)) as service:
        groups = run_sets(service, questions(), config)
        generation = service.status()["quality_index"]["generation"]
    return {
        "generation": generation,
        "configuration": config,
        "sets": groups,
        "probes": evaluate_probes(config),
    }


def check(result, ref, key):
    require(
        digest(result) == ref[key + "_sha256"] == digest(ref[key]),
        "Changed reference or observed results",
    )
    if key == "returns":
        require(
            set(result["sets"]) == set(questions())
            and set(result["probes"]) == {"previous", "new", "methods"},
            "Incomplete live evaluation",
        )
        for name, group in result["sets"].items():
            require(
                group["controls"] > 0
                and group["control_abstentions"] == group["controls"]
                and (name == "related" or group["cited_target"] > 0),
                "Missing control or target hit",
            )
        for kind, probe in result["probes"].items():
            require(
                (probe["unsupported"] > 0 if kind != "methods" else probe["rejections_expected"] == 6)
                and probe["false_accepts"] == probe["false_support"] == 0
                and probe["true_accepts"] > 0,
                "Reviewer checks failed",
            )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live", action="store_true", help="Run both models, archive replay and synthetic assessments."
    )
    parser.add_argument(
        "--check", action="store_true", help="Require recorded inputs, outcomes and trace hashes."
    )
    args = parser.parse_args(argv)
    try:
        ref = read_object(REF) if args.check else None
        measured = retrieval(ROOT)
        output = {"retrieval": measured, "retrieval_sha256": digest(measured)}
        if args.check:
            check(measured, ref, "retrieval")
        if args.live:
            observed = live(ROOT)
            output.update(returns=observed, returns_sha256=digest(observed))
        print(json.dumps(output, indent=2, allow_nan=False), flush=True)
        if args.check and args.live:
            check(observed, ref, "returns")
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        OSError,
        sqlite3.Error,
        ollama.ModelError,
    ) as exc:
        print(
            f"Quality evaluation failed ({type(exc).__name__}). Check the frozen inputs and reference measurements.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
