"""The synthetic model trial scores missing evidence separately from extraction."""

import json
from copy import deepcopy

import pytest

from scripts import policy_model_trial as trial
from scripts import policy_ollama as ollama


def test_fixture_and_scoring_are_independent_of_a_live_model():
    data = json.loads(trial.FIXTURE.read_bytes())
    assert len(data["reviews"]) == 16 and len(data["generation"]) == 8
    outputs = [{"label": row["expected"]} for row in data["reviews"]]
    outputs += [
        {"id": row["reference"], "statement": " ".join(row["required"])} for row in data["generation"]
    ]
    exact = trial.score(data, outputs)
    assert exact["correct"] == 16 and exact["false_support"] == 0 and exact["writer_score"] == 8
    assert exact["control_abstentions"] == 3
    broken = deepcopy(outputs)
    broken[2]["label"] = "supported"
    broken[-1] = {"id": 0, "statement": "Made up"}
    broken[-3]["statement"] = "14 litres and 19 litres"
    result = trial.score(data, broken)
    assert result["correct"] == 15 and result["false_support"] == 1
    assert result["writer_score"] == 6 and result["control_abstentions"] == 2
    with pytest.raises(ValueError):
        trial.score(data, outputs[:-1])
    with pytest.raises(ValueError):
        trial.score(data, outputs + [{}])


@pytest.mark.parametrize("mode", ["generator", "selector", "comparison"])
def test_model_trial_only_sends_synthetic_excerpts_and_pins_identity(monkeypatch, mode):
    fixture = json.loads(trial.FIXTURE.read_bytes())
    calls = []

    def send(body, model, checksum):
        assert body["model"] == model and body["stream"] is False
        assert body["options"]["num_ctx"] == 4096 and len(checksum) == 64
        calls.append(body)
        n = len(calls) - 1
        if n < 16:
            output = {"label": fixture["reviews"][n]["expected"]}
        else:
            row = fixture["generation"][n - 16]
            output = {"id": row["reference"], "statement": " ".join(row["required"])}
        return output, {"version": "0.40.24", "model": model, "digest": checksum, "request_sha256": "x"}

    monkeypatch.setattr(ollama, "structured_chat", send)
    monkeypatch.setattr(ollama, "_request", lambda *_: {"models": []})
    report = trial.run(mode)
    assert report["scores"]["correct"] == 16 and len(calls) == 24
    assert report["residency"] is None
    assert all("expected" not in c["messages"][1]["content"] for c in calls)


def test_unknown_model_role_makes_no_requests(monkeypatch):
    monkeypatch.setattr(ollama, "_request", lambda *_: pytest.fail("model contacted"))
    with pytest.raises(ValueError):
        trial.run("other")


def test_reviewed_models_and_trial_evidence_are_consistent():
    from scripts.policy_corpus import digest

    data = json.loads(trial.FIXTURE.read_bytes())
    memo = json.loads((trial.ROOT / "docs/model-comparison.json").read_bytes())
    assert memo["selected_role"] == "generator" and set(memo["trials"]) == set(trial.ROLES)
    assert len(set(trial.ROLES.values())) == len(trial.ROLES)
    for role, pin in trial.ROLES.items():
        record = memo["trials"][role]
        assert (record["model"], record["digest"]) == pin
        assert record["fixture"] == digest(data)
        scores = record["scores"]
        expected = [r["expected"] for r in data["reviews"]]
        assert len(scores["labels"]) == len(expected)
        assert scores["correct"] == sum(a == b for a, b in zip(scores["labels"], expected))
        assert scores["writer_score"] == sum(scores["generation_pass"])
        assert scores["control_abstentions"] == sum(
            match
            for match, row in zip(scores["generation_pass"], data["generation"])
            if not row["reference"]
        )
        assert record["outputs_sha256"] == record["initial"]["outputs_sha256"]
        assert record["residency"]["context_length"] == 4096
        assert record["residency"]["size"] == record["residency"]["size_vram"]
        assert record["initial"]["max_sample_mib"] < memo["hardware"]["total_mib"]
