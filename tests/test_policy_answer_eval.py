"""Score answers against reviewed source spans independently from page ranking."""

from __future__ import annotations

import hashlib
import json

import pytest

from scripts.policy_answer_eval import check_reference, measure, validate_targets

SOURCE = {"source": "A", "page": 5}
TARGET = {**SOURCE, "start": 6, "end": 11, "sha256": hashlib.sha256(b"world").hexdigest()}
CLAIM = {
    **SOURCE,
    "start": 0,
    "end": 12,
    "text": "Hello world!",
    "label": "Supported",
    "claim_id": "4" * 64,
}
DATA = [
    {"id": "A", "query": "Q1", "targets": [TARGET]},
    {"id": "B", "query": "Q2", "targets": [TARGET]},
    {"id": "C", "query": "Q3", "targets": []},
]


def test_correct_page_alone_is_insufficient_for_an_answer_hit():
    other = {**CLAIM, "end": 5, "text": "Hello"}

    def run(query):
        if query == "Q3":
            return [], {"status": "insufficient_evidence", "claims": [], "reason": "no_match"}
        return [CLAIM], {
            "status": "answered",
            "claims": [other if query == "Q2" else CLAIM],
            "reason": "selected",
        }

    data = measure(DATA, run)
    assert data["targets"] == 2 and data["controls"] == 1 and data["retrieval_hits"] == 2
    assert data["answer_hits"] == 1 and data["lead_hits"] == 1 and data["claims_checked"] == 2
    assert data["control_abstentions"] == 1
    assert "Hello" not in str(data) and "Q1" not in str(data)


def test_targets_must_resolve_to_expected_source_text():
    validate_targets(DATA, {("A", 5): "Hello world!"})
    for pages in [{}, {("A", 5): "Hello there!"}]:
        with pytest.raises(ValueError):
            validate_targets(DATA, pages)
    with pytest.raises(ValueError):
        validate_targets(DATA + DATA, {("A", 5): "Hello world!"})


def test_reference_does_not_treat_an_outage_or_abstain_all_as_success():
    import copy

    def answer(query):
        if query == "Q3":
            return [], {"status": "insufficient_evidence", "claims": [], "reason": "no_match"}
        return [CLAIM], {"status": "answered", "claims": [CLAIM], "reason": "selected"}

    data = measure(DATA, answer)
    check_reference(data, data)
    changed = copy.deepcopy(data)
    changed["cases"]["A"]["claim_ids"] = ["b" * 64]
    with pytest.raises(ValueError):
        check_reference(changed, data)
    for broken in [
        {"answer_hits": 0},
        {"control_abstentions": 0},
        {"lead_hits": 0},
        {"controls": 0},
    ]:
        with pytest.raises(ValueError):
            check_reference({**data, **broken}, data)
    with pytest.raises(ValueError):
        measure(
            DATA, lambda q: ([], {"status": "unavailable", "claims": [], "reason": "model_mismatch"})
        )


def test_reference_is_bound_to_model_prompt_questions_and_attribution():
    from scripts import policy_answer_eval as evaluation
    from scripts import policy_ollama as client

    reference = json.loads(evaluation.REFERENCE.read_bytes())
    measured = reference["measured"]
    assert reference["selection"] == evaluation.selection_identity()
    assert measured["ollama"]["model"] == client.MODEL
    assert measured["ollama"]["digest"] == client.MODEL_DIGEST
    all_claims = set()
    all_answered = set()
    prior_pages = set()
    for name, path in evaluation.SETS.items():
        data = measured["sets"][name]
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        assert hashlib.sha256(raw).hexdigest() == data["fixture_lf_sha256"]
        questions = json.loads(raw)
        targets = {(t["source"], t["page"]) for q in questions for t in q["targets"]}
        assert not targets.intersection(prior_pages)
        prior_pages.update(targets)
        assert set(data["cases"]) == {q["id"] for q in questions}
        check_reference(data, data)
        for key, case in data["cases"].items():
            all_claims.update(case["claim_ids"])
            if case["decision"] == "answered":
                all_answered.add(key)
    assert all_claims == {r["claim_id"] for r in reference["locations"]}
    assert all_answered == set(reference["question_review"]["assessment_by_returned_answer"])


def test_each_verified_runtime_is_bound_to_an_exact_result():
    import copy

    from scripts import policy_answer_eval as evaluation

    reference = json.loads(evaluation.REFERENCE.read_bytes())
    run = copy.deepcopy(reference["measured"])
    assert set(reference["verified_runs"]) == {"0.40.23", "0.40.24", "0.40.25"}
    for version in reference["verified_runs"]:
        run["ollama"]["version"] = version
        evaluation.verify_run(run, reference)
    run["ollama"]["version"] = "0.40.26"
    with pytest.raises(ValueError):
        evaluation.verify_run(run, reference)
    run["ollama"]["version"] = "0.40.24"
    run["ollama"]["digest"] = "0" * 64
    with pytest.raises(ValueError):
        evaluation.verify_run(run, reference)
    run = copy.deepcopy(reference["measured"])
    run["sets"]["challenge"]["cases"]["H01"]["claim_ids"] = []
    with pytest.raises(ValueError):
        evaluation.verify_run(run, reference)
