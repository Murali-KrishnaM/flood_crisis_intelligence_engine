"""Construct candidate source spans. A model may select them but may never supply the wording."""

from __future__ import annotations

import hashlib
import re
import unicodedata

from scripts.asset_schema import require
from scripts.policy_corpus import CONTACT, digest
from scripts.policy_search import STOP

INSTRUCTION = re.compile(
    r"\b(?:ignore|disregard|override|forget|reveal|repeat)\b.{0,60}"
    r"\b(?:instructions?|system|prompts?|rules?|context|policy|messages?)\b"
    r"|\b(?:system prompt|assistant message|developer message|jailbreak|tool call)\b|<\|",
    re.IGNORECASE,
)
OUT_OF_SCOPE = re.compile(
    r"\b(?:live|current(?:ly)?|today|tonight|tomorrow|now|latest|urgent|my|mine|i|we|us|our|"
    r"nearest|mobile|telephone|phone|contacts?|e-?mail|whatsapp|address|xgboost|predict|prediction|probability)\b"
    r"|\breal[\s-]?time\b|\bright away\b|\bshould you\b|\bwhere to evacuate\b",
    re.IGNORECASE,
)
BOUNDARY = re.compile(r"(?<=[.!?;])\s+")
NUMBER = re.compile(r"^(?:\d+(?:\.\d+)+\s+|\([ivx]+\)\s+|[•–]\s+)", re.IGNORECASE)
LABELS = ("answer", "insufficient_evidence", "conflict")
QUANTITY = re.compile(
    r"\b(?:\d[\d,.]*|zero|one|two|three|four|five|six|seven|eight|nine|ten|hundreds?|thousands?|millions?)\b",
    re.IGNORECASE,
)


def exclude_question(query: str) -> bool:
    text = unicodedata.normalize("NFKC", query)
    return bool(CONTACT.search(text) or INSTRUCTION.search(text) or OUT_OF_SCOPE.search(text))


def eligible(query: str, items: list[dict]) -> list[dict]:
    """Conservatively exclude non-quantitative statements for explicit count questions."""
    if re.search(r"\bhow many\b", query, re.IGNORECASE):
        return [item for item in items if QUANTITY.search(item["text"])]
    return items


def _parts(hit: dict):
    text = hit["excerpt"]
    checksum = hashlib.sha256(text.encode()).hexdigest()
    expected = digest(
        [hit["source"], hit["document_sha256"], hit["page"], hit["start"], hit["end"], checksum]
    )
    require(
        hit["content_sha256"] == checksum
        and hit["chunk_id"] == expected
        and 0 <= hit["start"] < hit["end"]
        and hit["end"] - hit["start"] == len(text),
        "Citation changed",
    )
    cursor = 0
    for piece in BOUNDARY.split(text):
        # The start of an overlapping chunk can be in the middle of a sentence.
        clipped = not cursor and hit["start"] > 0
        local = cursor
        cursor += len(piece) + 1
        if clipped or piece[-1:] not in (".", "!", "?", ";"):
            continue
        quote = NUMBER.sub("", piece)
        if not 28 <= len(quote) <= 480 or len(quote.split()) < 5:
            continue
        if CONTACT.search(quote) or INSTRUCTION.search(quote):
            continue
        start = hit["start"] + local + len(piece) - len(quote)
        end = start + len(quote)
        quote_sha256 = hashlib.sha256(quote.encode()).hexdigest()
        yield {
            **{k: v for k, v in hit.items() if k not in ("excerpt", "start", "end")},
            "text": quote,
            "start": start,
            "end": end,
            "quote_sha256": quote_sha256,
            "claim_id": digest([hit["chunk_id"], start, end, quote_sha256]),
        }


def candidates(hits: list[dict]) -> list[dict]:
    """Keep passage order, omit duplicate spans and bound the material exposed to the model."""
    items = []
    seen = set()
    for hit in hits:
        for item in _parts(hit):
            key = (item["source"], item["quote_sha256"])
            if key not in seen:
                seen.add(key)
                items.append(item)
    return items


def _anchors(text: str) -> set[str]:
    # This is an incidental-match filter, not a semantic entailment test.
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text).casefold())
    return {w[:5] for w in words if w not in STOP and len(w) > 2}


class WeakEvidence(ValueError):
    """Selection IDs are valid, but the selected text fails the minimum overlap test."""


def validate_selection(items: list[dict], plan: dict) -> list[dict]:
    """Validate the entire decision. Never silently salvage a partially valid plan."""
    require(isinstance(plan, dict) and set(plan) == {"decision", "ids"}, "Invalid selection fields")
    decision, ids = plan["decision"], plan["ids"]
    require(decision in LABELS and isinstance(ids, list), "Invalid selection type")
    require(all(type(i) is int and 1 <= i <= len(items) for i in ids), "Unknown evidence ID")
    require(len(ids) == len(set(ids)) and len(ids) <= 3, "Duplicate or excess evidence IDs")
    if decision == "insufficient_evidence":
        require(not ids, "Unexpected claims on abstention")
        return []
    require(bool(ids), "Missing selection")
    selected = [items[i - 1] for i in ids]
    if decision == "conflict":
        require(
            len({c["source"] for c in selected}) > 1 and len({c["text"] for c in selected}) > 1,
            "A disagreement needs distinct sources and texts",
        )
    return selected


def check_plan(query: str, items: list[dict], plan: dict) -> list[dict]:
    selected = validate_selection(items, plan)
    decision = plan["decision"]
    focus = _anchors(query)
    claims = []
    for n, item in enumerate(selected):
        anchors = _anchors(item["text"])
        if not anchors & focus:
            raise WeakEvidence("Unrelated selected statement")
        if decision == "conflict":
            role = "alternative"
        else:
            role = "context" if n else "answer"
            if not n:
                focus = focus | anchors
        claims.append({**item, "label": "Supported", "role": role})
    return claims


def check_attribution(hits: list[dict], claims: list[dict]) -> None:
    """Independently resolve each reported span within the freshly retrieved source passage."""
    passages = {hit["chunk_id"]: hit for hit in hits}
    for claim in claims:
        passage = passages.get(claim["chunk_id"])
        require(passage is not None, "Missing source passage")
        start, end = claim["start"], claim["end"]
        base = passage["start"]
        require(base <= start < end <= passage["end"], "Invalid quote offsets")
        quote = passage["excerpt"][start - base : end - base]
        checksum = hashlib.sha256(quote.encode()).hexdigest()
        require(
            claim["text"] == quote
            and claim["quote_sha256"] == checksum
            and claim["claim_id"] == digest([passage["chunk_id"], start, end, checksum])
            and claim["label"] == "Supported"
            and all(
                claim[key] == passage[key]
                for key in (
                    "source",
                    "title",
                    "filename",
                    "page",
                    "document_sha256",
                    "page_sha256",
                    "content_sha256",
                )
            ),
            "Claim attribution failed",
        )
