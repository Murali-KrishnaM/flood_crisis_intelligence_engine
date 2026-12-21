"""Check the live evaluation contract with small synthetic observations."""

import hashlib
import json
from copy import deepcopy

import pytest

from scripts import policy_explanation_eval as ev
from scripts.policy_corpus import digest

QUOTE = {
    "source": "A",
    "page": 3,
    "start": 10,
    "end": 61,
    "text": "A test record describes a test channel in the city.",
    "claim_id": "a" * 64,
    "label": "Supported",
    "page_sha256": "c" * 64,
    "quote_sha256": "e" * 64,
}
CLAIM = {
    "statement": "The record describes a test channel.",
    "claim_id": "b" * 64,
    "evidence_id": QUOTE["claim_id"],
    "label": "Supported",
}
GOOD = {
    "status": "explained",
    "reason": "supported",
    "claims": [CLAIM],
    "evidence": [QUOTE],
    "checks": [
        {
            "claim_id": CLAIM["claim_id"],
            "evidence_id": QUOTE["claim_id"],
            "model_label": "Supported",
            "relevant": True,
            "opposing_evidence_id": None,
            "label": "Supported",
            "reason": "supported",
        }
    ],
}
EMPTY = {
    "status": "insufficient_evidence",
    "reason": "not_supported",
    "claims": [],
    "evidence": [],
    "checks": [],
}
DATA = [
    {"id": "P", "query": "p", "targets": [{"source": "A", "page": 3, "start": 15, "end": 35}]},
    {"id": "N", "query": "n", "targets": []},
]


def run(q):
    return [QUOTE], GOOD if q == "p" else EMPTY, "0" * 64


def test_measure_source_hits_separately_from_generation_and_text():
    out = ev.measure(DATA, run)
    assert out["targets"] == out["retrieval_hits"] == out["explained"] == out["cited_target_hits"] == 1
    assert out["control_abstentions"] == out["controls"] == 1
    assert out["generated_claims"] == out["different_wording"] == 1
    assert CLAIM["statement"] not in str(out) and QUOTE["text"] not in str(out)
    no_hit = deepcopy(DATA)
    no_hit[0]["targets"][0]["end"] = 99
    missed = ev.measure(no_hit, run)
    assert missed["explained"] == 1 and missed["cited_target_hits"] == 0
    exact = {**GOOD, "claims": [{**CLAIM, "statement": QUOTE["text"]}]}
    assert (
        ev.measure(DATA, lambda q: ([QUOTE], exact if q == "p" else EMPTY, "0" * 64))[
            "different_wording"
        ]
        == 0
    )


@pytest.mark.parametrize(
    "change",
    [
        {"status": "unavailable"},
        {"status": "insufficient_evidence"},
        {"claims": []},
        {"checks": []},
        {"evidence": []},
        {"claims": [{**CLAIM, "evidence_id": "x"}]},
        {"claims": [{**CLAIM, "label": "Unverified"}]},
    ],
)
def test_malformed_or_unavailable_answer_invalidates_the_whole_run(change):
    with pytest.raises(ValueError):
        ev.measure(DATA, lambda q: ([QUOTE], {**GOOD, **change} if q == "p" else EMPTY, "0" * 64))


def test_a_withheld_draft_does_not_count_as_an_explained_target():
    withheld = {
        **EMPTY,
        "reason": "failed_checks",
        "evidence": [QUOTE],
        "checks": [{"claim_id": CLAIM["claim_id"], "label": "Unverified", "reason": "scope"}],
    }
    report = ev.measure(DATA, lambda q: ([QUOTE], withheld if q == "p" else EMPTY, "0" * 64))
    assert report["retrieval_hits"] == 1 and report["explained"] == report["cited_target_hits"] == 0
    assert report["withheld"] == 1 and report["generated_claims"] == 0


def test_run_gate_detects_model_questions_case_and_coverage_changes():
    measured = {"model": {"version": "0.40.24"}, "sets": {"synthetic": ev.measure(DATA, run)}}
    measured["verification"] = {"false_support": 0, "positive_releases": 3, "non_supported": 12}
    ref = {"measured": measured, "measurement_sha256": digest(measured)}
    ev.verify_run(measured, ref)
    for change in ({"false_support": 1}, {"positive_releases": 0}, {"non_supported": 0}):
        bad = deepcopy(measured)
        bad["verification"].update(change)
        with pytest.raises(ValueError):
            ev.verify_run(bad, {"measured": bad, "measurement_sha256": digest(bad)})
    for field, value in [
        ("targets", 0),
        ("cited_target_hits", 0),
        ("controls", 0),
        ("control_abstentions", 0),
    ]:
        bad = deepcopy(measured)
        bad["sets"]["synthetic"][field] = value
        with pytest.raises(ValueError):
            ev.verify_run(bad, {"measured": bad, "measurement_sha256": digest(bad)})
    drift = deepcopy(measured)
    drift["sets"]["synthetic"]["cases"]["P"]["trace_sha256"] = "d" * 64
    with pytest.raises(ValueError):
        ev.verify_run(drift, ref)
    with pytest.raises(ValueError):
        ev.verify_run({**measured, "model": {"version": "0.40.25"}}, ref)
    with pytest.raises(ValueError):
        ev.verify_run(measured, {**ref, "measurement_sha256": "bad"})


def test_unseen_question_set_uses_disjoint_target_pages_and_unique_queries():
    seen = set()
    pages = set()
    for path in ev.SETS.values():
        questions = json.loads(path.read_bytes())
        queries = {q["query"].casefold() for q in questions}
        selected = {(t["source"], t["page"]) for q in questions for t in q["targets"]}
        assert selected and not selected.intersection(pages)
        assert len(queries) == len(questions) and not seen.intersection(queries)
        seen.update(queries)
        pages.update(selected)
    assert hashlib.sha256(ev.SETS["independent"].read_bytes().replace(b"\r\n", b"\n")).hexdigest() == (
        "3ed0a27580abd56cb89d8f086fed5162ab9c6584c90028c2f17c282598ec23b0"
    )


@pytest.mark.parametrize(
    "patch",
    [
        {"evidence_id": "1" * 64},
        {"model_label": "Partially supported"},
        {"relevant": False},
        {"opposing_evidence_id": "d" * 64},
        {"reason": "irrelevant"},
    ],
)
def test_live_gate_rejects_inconsistent_check_and_citation(patch):
    result = deepcopy(GOOD)
    result["checks"][0].update(patch)
    with pytest.raises(ValueError):
        ev.measure(DATA, lambda q: ([QUOTE], result if q == "p" else EMPTY, "0" * 64))


def test_live_gate_requires_a_distinct_source_span_for_each_released_statement():
    result = deepcopy(GOOD)
    result["claims"].append({**CLAIM, "claim_id": "2" * 64})
    result["checks"].append({**result["checks"][0], "claim_id": "2" * 64})
    result["evidence"].append({**QUOTE, "claim_id": "3" * 64})
    with pytest.raises(ValueError):
        ev.measure(DATA, lambda q: ([QUOTE], result if q == "p" else EMPTY, "0" * 64))


def test_live_verification_cases_use_real_review_prompt_without_answers(monkeypatch):
    from scripts import policy_generation as gen
    from scripts import policy_ollama as client

    cases = json.loads(ev.VERIFICATION.read_bytes())
    assert len(cases) == 18 and len({q["id"] for q in cases}) == 18
    runtime = {"model": gen.MODEL, "digest": gen.MODEL_DIGEST, "version": "0.40.24"}
    calls = []

    def request(body, tag, pin):
        row = cases[len(calls) % len(cases)]
        assert tag == gen.MODEL and pin == gen.MODEL_DIGEST
        assert body["messages"][0]["content"] == gen.VERIFY
        data = json.loads(body["messages"][1]["content"])
        assert set(data) == {"question", "statement", "cited", "others"}
        assert data["cited"]["text"] == row["source"] and data["statement"] == row["statement"]
        assert [e["text"] for e in data["others"]] == ([row["other"]] if "other" in row else [])
        calls.append(body)
        return {"label": "Supported", "relevant": True, "opposing_id": 0}, {
            **runtime,
            "request_sha256": digest(body),
        }

    monkeypatch.setattr(client, "structured_chat", request)
    report = ev.verify_proposals(runtime)
    assert len(calls) == 18 and report["cases"]["V09"]["reason"] == "quantity"
    assert report["review_correct"] == 6 and report["non_supported"] == 12
    assert report["false_support"] < 12 and report["conflict_hits"] == 0
    assert cases[0]["source"] not in str(report) and cases[0]["statement"] not in str(report)
    with pytest.raises(ValueError):
        ev.verify_proposals({**runtime, "version": "9.8.7"})


def test_equal_statements_with_distinct_sources_are_not_counted_twice_as_new_text():
    result = deepcopy(GOOD)
    result["claims"].append({**CLAIM, "claim_id": "2" * 64, "evidence_id": "3" * 64})
    result["checks"].append({**result["checks"][0], "claim_id": "2" * 64, "evidence_id": "3" * 64})
    result["evidence"].append({**QUOTE, "claim_id": "3" * 64, "source": "B"})
    row = ev.measure(DATA, lambda q: ([QUOTE], result if q == "p" else EMPTY, "0" * 64))
    assert row["generated_claims"] == 2
    assert row["distinct_statements"] == row["different_wording"] == 1
    result["evidence"][1]["text"] = CLAIM["statement"]
    row = ev.measure(DATA, lambda q: ([QUOTE], result if q == "p" else EMPTY, "0" * 64))
    assert row["distinct_statements"] == 1 and row["different_wording"] == 0


def test_only_exact_reviewed_trace_variants_of_withheld_claims_are_permitted():
    base = {
        "sets": {"test": ev.measure(DATA, run)},
        "verification": {"false_support": 0, "positive_releases": 3, "non_supported": 12},
    }
    cases = base["sets"]["test"]["cases"]
    cases["Q"] = {
        **cases["P"],
        "status": "insufficient_evidence",
        "reason": "failed_checks",
        "released": [],
        "cited_target": False,
        "checks": [["Unverified", "model_review"]],
    }

    def register(observation, case):
        return {
            "measured": base,
            "measurement_sha256": digest(base),
            "withheld_variants": [
                {
                    "measurement_sha256": digest(observation),
                    "traces": [{"set": "test", "id": case, "trace_sha256": "1" * 64}],
                }
            ],
        }

    updated = deepcopy(base)
    updated["sets"]["test"]["cases"]["Q"]["trace_sha256"] = "1" * 64
    ref = register(updated, "Q")
    ev.verify_run(updated, ref)
    other = deepcopy(updated)
    other["sets"]["test"]["cases"]["Q"]["citations"] = ["b" * 64]
    with pytest.raises(ValueError):
        ev.verify_run(other, register(other, "Q"))
    for key in ["P", "N"]:
        bad = deepcopy(base)
        bad["sets"]["test"]["cases"][key]["trace_sha256"] = "1" * 64
        with pytest.raises(ValueError):
            ev.verify_run(bad, register(bad, key))
    with pytest.raises(ValueError):
        ev.verify_run(updated, {**ref, "withheld_variants": []})


def test_published_reference_matches_settings_sources_and_reviewed_cases():
    from scripts import policy_generation as gen

    reference = json.loads(ev.REFERENCE.read_bytes())
    data = reference["measured"]
    ev.verify_run(data, reference)
    assert data["model"]["model"] == gen.MODEL and data["model"]["digest"] == gen.MODEL_DIGEST
    assert data["settings"] == ev.settings()
    assert "0.40.25" in reference["additional_runtimes"]
    for version, record in reference["additional_runtimes"].items():
        alternate = deepcopy(data)
        alternate["model"]["version"] = version
        for name, hashes in record["trace_hashes"].items():
            for case, checksum in hashes.items():
                alternate["sets"][name]["cases"][case]["trace_sha256"] = checksum
        ev.verify_run(alternate, reference)
        assert digest(alternate) == record["measurement_sha256"]
        for variant in record["withheld_variants"]:
            changed = deepcopy(alternate)
            for patch in variant["traces"]:
                changed["sets"][patch["set"]]["cases"][patch["id"]]["trace_sha256"] = patch[
                    "trace_sha256"
                ]
            ev.verify_run(changed, reference)
            assert variant["measurement_sha256"] == digest(changed)
    assert data["verification"]["fixture_sha256"] == digest(json.loads(ev.VERIFICATION.read_bytes()))
    assert set(data["sets"]) == set(ev.SETS)
    cited = set()
    explained = set()
    for name, p in ev.SETS.items():
        raw = p.read_bytes().replace(b"\r\n", b"\n")
        score = data["sets"][name]
        assert score["fixture_lf_sha256"] == hashlib.sha256(raw).hexdigest()
        assert set(score["cases"]) == {q["id"] for q in json.loads(raw)}
        for key, row in score["cases"].items():
            if row["released"]:
                explained.add(key)
            cited.update(row["citations"])
            if not row["target"]:
                assert not row["released"] and row["status"] == "insufficient_evidence"
    assert cited == set(data["locations"])
    assert explained == set(reference["engineering_review"]["cases"])
    for variant in reference["withheld_variants"]:
        changed = deepcopy(data)
        for patch in variant["traces"]:
            changed["sets"][patch["set"]]["cases"][patch["id"]]["trace_sha256"] = patch["trace_sha256"]
        ev.verify_run(changed, reference)
        assert variant["measurement_sha256"] == digest(changed)


def test_an_extra_runtime_is_bound_to_its_recorded_traces_and_the_same_visible_results():
    base = {
        "sets": {"test": ev.measure(DATA, run)},
        "model": {"version": "0.40.24", "digest": "b" * 64},
        "verification": {"false_support": 0, "positive_releases": 3, "non_supported": 12},
    }
    changed = deepcopy(base)
    changed["model"]["version"] = "0.40.25"
    changed["sets"]["test"]["cases"]["P"]["trace_sha256"] = "c" * 64
    record = {"trace_hashes": {"test": {"P": "c" * 64}}, "measurement_sha256": digest(changed)}
    ref = {
        "measured": base,
        "measurement_sha256": digest(base),
        "additional_runtimes": {"0.40.25": record},
    }
    ev.verify_run(changed, ref)
    ev.verify_run(base, ref)
    for field in ("trace_sha256", "citations", "released"):
        bad = deepcopy(changed)
        bad["sets"]["test"]["cases"]["P"][field] = "d" * 64 if field == "trace_sha256" else ["d" * 64]
        with pytest.raises(ValueError):
            ev.verify_run(bad, ref)
        # A new whole-run hash cannot hide a changed citation, release or unregistered trace.
        modified = deepcopy(ref)
        modified["additional_runtimes"]["0.40.25"]["measurement_sha256"] = digest(bad)
        with pytest.raises(ValueError):
            ev.verify_run(bad, modified)
    with pytest.raises(ValueError):
        ev.verify_run({**changed, "model": {**base["model"], "version": "0.40.26"}}, ref)
