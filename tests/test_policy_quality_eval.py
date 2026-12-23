"""Keep retrieval, corroboration, generation and negative cases independently measurable."""

from copy import deepcopy

import pytest

from scripts import policy_quality_eval as quality
from scripts.policy_corpus import digest


def test_fixed_page_sets_disjoint_and_bound_to_questions():
    groups = quality.questions()
    assert [len(items) for items in groups.values()] == [22, 15, 20, 20, 6]
    assert len(quality.rows(quality.SCANS)) == 17
    assert len(quality.rows(quality.PROBES)) == 14
    assert len(quality.rows(quality.METHODS)) == 12
    assert len({item["id"] for cases in groups.values() for item in cases}) == 83
    assert quality.validate_sets(groups) == {"B02": "Z08"}
    unique = {q["query"].casefold() for cases in groups.values() for q in cases}
    assert len(unique) == 82


@pytest.mark.parametrize(
    "problem",
    ["query", "page", "dupe", "repeat", "unanswerable", "empty", "boolean", "duplicate_page", "control"],
)
def test_holdout_cannot_reuse_targets_or_silently_lose_controls(problem):
    sets = quality.questions()
    new = sets["new"]
    if problem == "query":
        new[0]["query"] = "  " + sets["development"][0]["query"].upper() + " "
    if problem == "page":
        new[0]["targets"] = sets["challenge"][0]["targets"]
    if problem == "dupe":
        new[0]["id"] = sets["challenge"][0]["id"]
    if problem == "repeat":
        new[0]["query"] = new[2]["query"]
    if problem == "unanswerable":
        sets["new"] = [q for q in new if not q["targets"]]
    if problem == "empty":
        sets["new"] = []
    if problem == "boolean":
        new[0]["targets"][0]["page"] = True
    if problem == "duplicate_page":
        new[1]["targets"] = new[0]["targets"]
    if problem == "control":
        sets["new"] = [q for q in new if q["targets"]]
    with pytest.raises(ValueError):
        quality.validate_sets(sets)


def test_reference_is_exact_and_may_not_accept_unknown_results():
    measured = {"version": "sentinel", "nested": [1, 2]}
    ref = {"retrieval": measured, "retrieval_sha256": digest(measured)}
    quality.check(measured, ref, "retrieval")
    actual = deepcopy(measured)
    actual["nested"][0] = True
    with pytest.raises(ValueError):
        quality.check(actual, ref, "retrieval")
    ref["retrieval"] = actual
    with pytest.raises(ValueError):
        quality.check(measured, ref, "retrieval")


def test_probe_set_distinguishes_truth_relevance_and_incompatibility():
    items = quality.rows(quality.PROBES)
    assert len(items) == len({q["id"] for q in items})
    assert any(q["label"] == "Supported" and not q["complete"] for q in items)
    assert any(q["conflict"] for q in items)
    assert any("other" in q and not q["conflict"] for q in items)
    assert all(isinstance(q["conflict"], bool) for q in items)


def test_scores_reject_unexpected_or_inconsistent_release():
    result = {"status": "explained", "claims": [], "checks": [], "model": {}, "evidence": []}
    with pytest.raises(ValueError):
        quality.measure_case([], [], result, {}, {})


def test_no_implicit_acceptance_of_failed_controls_or_unmeasured_evidence():
    reference = {"returns": {"sets": {}}}
    reference["returns_sha256"] = digest(reference["returns"])
    with pytest.raises(ValueError):
        quality.check(reference["returns"], reference, "returns")


def test_recorded_cases_are_bound_to_fixtures_and_complete_without_private_assets():
    reference = quality.read_object(quality.REF)
    for key in ("retrieval", "returns"):
        quality.check(reference[key], reference, key)
    live = reference["returns"]
    assert live["generation"] == reference["retrieval"]["summary"]["generation"]
    shown = set()
    for name, items in quality.questions().items():
        group = live["sets"][name]
        rows = group["cases"]
        assert group == quality.summary(items, rows)
        assert set(rows) == {item["id"] for item in items}
        for item in items:
            case = rows[item["id"]]
            assert case["target"] is bool(item["targets"])
            if case["released"]:
                assert case["target"] and case["status"] == "explained"
                assert len(case["released"]) == len(case["locations"]) == len(case["checks"])
                assert all(q["reader"] for q in case["locations"])
                assert all(c == ["Supported", "Supported", True, "supported"] for c in case["checks"])
                shown.add(item["id"])
    review = reference["engineering_review"]
    for key in ("supported", "responsive"):
        positives, caveats = set(review[key]), set(review["partially_" + key])
        assert positives.isdisjoint(caveats) and positives | caveats == shown


@pytest.mark.parametrize("group", ["previous", "new", "methods"])
def test_reference_rescores_raw_model_votes_against_current_rules(group):
    reference = quality.read_object(quality.REF)["returns"]["probes"][group]
    path = {"previous": quality.previous.VERIFICATION, "new": quality.PROBES, "methods": quality.METHODS}
    votes = {key: (row["first"], row["second"]) for key, row in reference["cases"].items()}
    assert reference == quality.score_probes(quality.rows(path[group]), votes)


@pytest.mark.parametrize(
    "failure", ["control", "no_success", "unsupported", "incomplete", "all_withheld"]
)
def test_even_a_matching_live_hash_cannot_waive_acceptance_requirements(failure):
    reference = quality.read_object(quality.REF)
    measurement = reference["returns"]
    targets = measurement["sets"]["new"]
    probe = measurement["probes"]["new"]
    if failure == "control":
        targets["control_abstentions"] -= 1
    elif failure == "no_success":
        targets["cited_target"] = 0
    elif failure == "unsupported":
        probe["false_support"] = 1
    elif failure == "incomplete":
        probe["false_accepts"] = 1
    else:
        probe["true_accepts"] = 0
    reference["returns_sha256"] = digest(measurement)
    with pytest.raises(ValueError):
        quality.check(measurement, reference, "returns")
