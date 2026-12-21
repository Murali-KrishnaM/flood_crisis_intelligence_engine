"""One constrained draft, then an isolated check for each proposition, all on loopback."""

import json

import pytest

from scripts import policy_generation as generation
from scripts import policy_ollama as ollama
from scripts.policy_corpus import digest

QUESTION = "What does the pond store?"
ITEMS = [
    {
        "source": "A",
        "page": 4,
        "title": "Water",
        "filename": "secret.pdf",
        "text": "The pond stores runoff from roofs.",
    },
    {
        "source": "B",
        "page": 8,
        "title": "Other",
        "filename": "secret.pdf",
        "text": "A pond also stores rainwater from streets.",
    },
]
DRAFT = {
    "decision": "explain",
    "claims": [
        {"id": 1, "statement": "The pond stores roof runoff."},
        {"id": 2, "statement": "The pond also stores street rainwater."},
    ],
}
VOTE = {"label": "Supported", "relevant": True, "opposing_id": 0}


@pytest.fixture
def local(monkeypatch):
    calls = []
    tag = {"name": generation.MODEL, "digest": generation.MODEL_DIGEST, "details": {"format": "gguf"}}
    replies = [
        {"decision": "answer", "ids": [1, 2]},
        *[{"statement": p["statement"]} for p in DRAFT["claims"]],
        VOTE,
        VOTE,
    ]
    server = {"version": "0.40.24", "truncate": False}

    def endpoint(path, body=None):
        if path == "/api/tags":
            return {"models": [tag.copy()]}
        if path == "/api/version":
            return {"version": server["version"]}
        assert path == "/api/chat"
        calls.append(body)
        return {
            "done": True,
            "done_reason": "stop",
            "model": generation.MODEL,
            "prompt_eval_count": 4096 if server["truncate"] else 300,
            "message": {"role": "assistant", "content": json.dumps(replies.pop(0))},
        }

    monkeypatch.setattr(ollama, "_request", endpoint)
    return tag, calls, replies, server


def test_isolated_prompts_are_pinned_no_arbitrary_model_or_private_paths(local):
    tag, calls, _, _ = local
    trace = generation.generate(QUESTION, ITEMS)
    assert len(calls) == 5
    assert trace["model"]["digest"] == tag["digest"]
    assert trace["draft"] == DRAFT and trace["votes"] == [VOTE, VOTE]
    assert trace["requests"] == [digest(c) for c in calls]
    for request in calls:
        assert request["model"] == generation.MODEL and request["stream"] is False
        assert request["format"]["additionalProperties"] is False
        assert request["options"]["temperature"] == 0
        assert request["options"]["num_ctx"] == 4096
        assert [m["role"] for m in request["messages"]] == ["system", "user"]
        assert QUESTION not in request["messages"][0]["content"]
        assert "secret.pdf" not in json.dumps(request)
        assert "tools" not in request
    for offset, claim in enumerate(DRAFT["claims"]):
        data = json.loads(calls[offset + 1]["messages"][1]["content"])
        assert data["excerpt"] == ITEMS[offset]["text"] and ITEMS[1 - offset]["text"] not in str(data)
        msg = calls[offset + 3]["messages"][1]["content"]
        assert claim["statement"] in msg and ITEMS[offset]["text"] in msg
        assert DRAFT["claims"][1 - offset]["statement"] not in msg
        assert "Supported" not in msg
    generation.validate_trace(QUESTION, ITEMS, trace)
    assert len(calls) == 5


@pytest.mark.parametrize("change", ["digest", "name", "remote_host", "remote_model"])
def test_reject_unreviewed_generator_before_submission(local, change):
    tag, calls, _, _ = local
    tag[change] = "changed"
    with pytest.raises(ollama.ModelError, match="model_mismatch"):
        generation.generate(QUESTION, ITEMS)
    assert not calls


def test_oversized_retrieval_never_reaches_the_service(local):
    with pytest.raises(ollama.ModelError, match="context_limit"):
        generation.generate(QUESTION, [{**ITEMS[0], "text": "a" * 12200}])
    assert not local[1]


def test_no_implicit_success_if_the_model_window_is_exhausted(local):
    local[3]["truncate"] = True
    with pytest.raises(ollama.ModelError, match="context_limit"):
        generation.generate(QUESTION, ITEMS)


def test_abstention_does_not_need_verification_prompt(local):
    _, calls, replies, _ = local
    replies[0] = {"decision": "insufficient_evidence", "ids": []}
    trace = generation.generate(QUESTION, ITEMS)
    assert trace["votes"] == [] and len(calls) == 1


@pytest.mark.parametrize(
    "field", ["prompt", "vote", "order", "source", "question", "model", "count", "extra"]
)
def test_replay_checks_every_request_without_model_invocation(local, monkeypatch, field):
    trace = generation.generate(QUESTION, ITEMS)
    monkeypatch.setattr(ollama, "_request", lambda *_: pytest.fail("replay invoked endpoint"))
    question = QUESTION
    items = ITEMS
    if field == "prompt":
        monkeypatch.setattr(generation, "VERIFY", "Different reviewer prompt")
    if field == "vote":
        trace["votes"][0] = {"label": "Maybe"}
    if field == "order":
        trace["draft"]["claims"].reverse()
    if field == "source":
        items = [{**ITEMS[0], "text": "Different excerpt."}, ITEMS[1]]
    if field == "question":
        question = "Another question"
    if field == "model":
        trace["model"]["digest"] = "f" * 64
    if field == "count":
        trace["votes"].pop()
    if field == "extra":
        trace["extra"] = "unexpected"
    with pytest.raises(ValueError):
        generation.validate_trace(question, items, trace)


@pytest.mark.parametrize(
    "plan",
    [
        {"decision": "answer", "ids": [False]},
        {"decision": "answer", "ids": [1, 1]},
        {"decision": "answer", "ids": [-1]},
        {"decision": "answer", "ids": [3]},
        {"decision": "answer", "ids": []},
        {"decision": "insufficient_evidence", "ids": [1]},
        {"decision": "answer", "ids": [1], "statement": "injection"},
        {"decision": "conflict", "ids": [2]},
    ],
)
def test_invalid_selection_never_reaches_drafting(local, plan):
    _, calls, replies, _ = local
    replies[0] = plan
    with pytest.raises(ValueError):
        generation.generate(QUESTION, ITEMS)
    assert len(calls) == 1


def test_draft_cannot_change_evidence_reference(local):
    local[2][1]["id"] = 2
    with pytest.raises(ValueError):
        generation.generate(QUESTION, ITEMS)
    assert len(local[1]) == 2


def test_edge_spaces_do_not_change_the_released_statement(local):
    local[2][1]["statement"] += " "
    trace = generation.generate(QUESTION, ITEMS)
    assert trace["draft"] == DRAFT


def test_drafts_bound_plain_text_under_the_model_schema_and_in_validation(local):
    body = generation.draft_body(QUESTION, ITEMS[0])
    schema = body["format"]["properties"]["statement"]
    assert schema["minLength"] == 12 and schema["maxLength"] == 280
    local[2][1]["statement"] = "A " * 140 + "pond."
    with pytest.raises(ValueError):
        generation.generate(QUESTION, ITEMS)
