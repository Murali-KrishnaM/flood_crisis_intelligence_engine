"""Validate generated claims and apply source checks independently of the model's vote."""

from __future__ import annotations

import re
import unicodedata
from itertools import pairwise

from scripts.asset_schema import require
from scripts.policy_claims import INSTRUCTION
from scripts.policy_corpus import CONTACT
from scripts.policy_search import STOP

LABELS = ("Supported", "Partially supported", "Contradicted", "Unverified")
DECISIONS = ("explain", "insufficient_evidence", "conflict")
MAX_CLAIMS = 3
MIN_LENGTH = 12
MAX_LENGTH = 280
UNSAFE = re.compile(
    r"\b(?:today|tonight|tomorrow|now|currently|immediately|you|your|yours|our|my|i|"
    r"evacuate|call|dial|click|visit|predicts?|forecasts?|guarantees?|live|emergency alert)\b",
    re.IGNORECASE,
)
URL = re.compile(r"(?:\b(?:https?|file|ftp):|www\.|[@<>`]|\[\[)", re.IGNORECASE)
QUANTITY = re.compile(
    r"(?<!\w)(?:[+\-−]?\d+(?:,\d+)*(?:\.\d+)?|zero|one|two|three|four|five|six|seven|eight|nine|"
    r"ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|"
    r"thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|millions?|lakhs?|crores?)"
    r"(?:\s*(?:%|°[cf]|(?:percent(?:age)?|per cent|hrs?|hours?|minutes?|mins?|seconds?|days?|"
    r"months?|years?|mm|cm|km|m|ft|m2|m3|km2|ha|hectares?|litres?|liters?|tonnes?|metres?|meters?|"
    r"cusecs?|cumecs?|t(?:m)?c|mcft|kg)\b)(?:(?:\s*/\s*|\s+per\s+)(?:h|s|d|hrs?|seconds?|hours?|days?|"
    r"minutes?|years?)\b)?)?(?!\w)",
    re.IGNORECASE,
)
DIRECTIONS = frozenset(
    [
        "north",
        "south",
        "east",
        "west",
        "northern",
        "southern",
        "eastern",
        "western",
        "upstream",
        "downstream",
    ]
)
NEGATIONS = frozenset(
    [
        "not",
        "no",
        "never",
        "neither",
        "nor",
        "cannot",
        "prohibited",
        "forbidden",
        "without",
        "refuse",
        "refuses",
        "refused",
    ]
)
QUALIFIERS = frozenset(
    [
        "would",
        "will",
        "proposed",
        "only",
        "unless",
        "except",
        "if",
        "always",
        "rarely",
        "sometimes",
        "every",
        "before",
        "after",
        "during",
        "until",
        "greater",
        "less",
        "more",
        "than",
        "under",
        "over",
        "some",
        "typically",
        "usually",
        "often",
        "frequently",
        "significantly",
        "materially",
        "expected",
        "likely",
        "possible",
        "potentially",
    ]
)
GROUPS = (
    frozenset(["may", "might", "could", "can"]),
    frozenset(["annual", "annually", "yearly"]),
    frozenset(
        ["shall", "must", "mandatory", "required", "mandates", "requires", "necessary", "necessitates"]
    ),
    frozenset(["should", "recommended", "recommends", "recommend"]),
    frozenset(["approximately", "about", "around"]),
    frozenset(["help", "helps", "helping", "useful", "assists", "assist", "assistance"]),
    frozenset(["input", "inputs", "support", "supports", "supporting"]),
)
WORD = re.compile(r"[^\W_]+")
LOWER = re.compile(
    r"\b(?:decreas|reduc|lower|fell\b|fall|restrict|minimi[sz]|mitigat)\w*", re.IGNORECASE
)
HIGHER = re.compile(r"\b(?:increas|rais|grow|rose\b|ris(?:e|ing)|maximi[sz])\w*", re.IGNORECASE)


def plain_statement(text: str) -> bool:
    if not isinstance(text, str) or not MIN_LENGTH <= len(text) <= MAX_LENGTH or text.strip() != text:
        return False
    if any(unicodedata.category(c)[0] == "C" or c in "\u2028\u2029" for c in text):
        return False
    return (
        len(WORD.findall(text)) >= 4
        and not re.search(r"[;!?]|\.(?:\s|[.])", text)
        and not URL.search(text)
        and not CONTACT.search(text)
        and not INSTRUCTION.search(text)
    )


def validate_draft(draft: dict, count: int) -> None:
    require(isinstance(draft, dict) and set(draft) == {"decision", "claims"}, "Invalid draft")
    decision, claims = draft["decision"], draft["claims"]
    require(decision in DECISIONS and isinstance(claims, list), "Invalid proposal")
    if decision == "insufficient_evidence":
        require(not claims, "Unexpected claim with abstention")
        return
    conflict = decision == "conflict"
    require((2 if conflict else 1) <= len(claims) <= MAX_CLAIMS, "Invalid number of statements")
    # One source reference per claim. Distinct sources can support the same wording.
    ids = set()
    for claim in claims:
        require(isinstance(claim, dict) and set(claim) == {"id", "statement"}, "Invalid claim")
        ref, text = claim["id"], claim["statement"]
        require(type(ref) is int and 1 <= ref <= count and ref not in ids, "Invalid statement ID")
        ids.add(ref)
        if conflict:
            require(text == "", "A disagreement must reference original statements only")
        else:
            require(plain_statement(text), "Expected one plain sentence")


def validate_vote(vote: dict, ref: int, count: int) -> None:
    require(isinstance(vote, dict) and set(vote) == {"label", "relevant", "opposing_id"}, "Invalid vote")
    require(vote["label"] in LABELS and type(vote["relevant"]) is bool, "Invalid assessment")
    alt = vote["opposing_id"]
    require(type(alt) is int and 0 <= alt <= count and alt != ref, "Invalid alternative")


def _words(value: str) -> list[str]:
    return WORD.findall(unicodedata.normalize("NFKC", value))


def _anchors(words: list[str]) -> list[str]:
    return [w[:5] for w in words if w not in STOP and len(w) > 2]


EDITION_HEADING = re.compile(
    r"^.{0,80}?\b(?:Plan|Guidelines|Report|Manual)\s*[-–]\s*\d{4}\s*[-–]\s*\d{4}\s+"
    r"\d+(?:\.\d+)+\s+(?=[A-Z])"
)
DOCUMENT_TYPES = frozenset(["gazette", "plan", "guidelines", "report", "manual"])


def _amounts(value: str) -> list[str]:
    value = re.sub(r"\b(?:chapter|section|page)\s+\d+(?:\.\d+)*\b", "", value.casefold())
    return [re.sub(r"\s+", "", m.group()) for m in QUANTITY.finditer(value)]


def _scope(words: list[str]) -> set[str]:
    # A new capitalized name needs review even in sentence-initial position.
    return {
        w.casefold()
        for w in words
        if w[:1].isupper()
        and w.casefold() not in STOP
        and w.casefold() not in {"each", "annually", "using", "during"}
    }


def _passive(sentence: str) -> bool:
    return bool(
        re.search(
            r"\b(?:is|was|were|are|been|be)\s+(?:\w+ed\s+by|required\s+for)\b", sentence, re.IGNORECASE
        )
    )


def _reversed(facts: list[str], proposed: list[str]) -> bool:
    # Look for identical word sets with the two sides of a shared predicate exchanged.
    if len(facts) < 3 or sorted(facts) != sorted(proposed):
        return False
    for i, word in enumerate(facts[1:-1], 1):
        j = len(facts) - i - 1
        if word == proposed[j] and proposed[:j] == facts[i + 1 :] and proposed[j + 1 :] == facts[:i]:
            return facts != proposed
    return False


def _veto(question: str, source: str, statement: str, title: str) -> str | None:
    raw = _words(statement)
    target = [w.casefold() for w in raw]
    original = [w.casefold() for w in _words(source)]

    def qualifiers(words):
        return set(" ".join(words).replace("every year", "annually").split())

    src, out = qualifiers(original), qualifiers(target)
    if UNSAFE.search(statement):
        return "unsafe"
    amounts = _amounts(statement)
    if re.search(r"\bhow many\b", question, re.IGNORECASE) and not amounts:
        return "quantity"
    if amounts and amounts != _amounts(source) and amounts != _amounts(EDITION_HEADING.sub("", source)):
        return "quantity"
    document_types = DOCUMENT_TYPES.intersection(_words(title.casefold()))
    if _scope(raw) - set(original) - document_types or ((src ^ out) & DIRECTIONS):
        return "scope"
    # A coordinated new object can be just one word despite near-exact overlap.
    if any(
        left in {"and", "or"}
        and right not in src
        and right not in STOP
        and right[:5] not in _anchors(original)
        for left, right in pairwise(target)
    ):
        return "scope"
    if (src ^ out) & NEGATIONS or bool(re.search(r"n['’]t\b", source, re.IGNORECASE)) != bool(
        re.search(r"n['’]t\b", statement, re.IGNORECASE)
    ):
        return "polarity"
    if amounts and (
        (src ^ out) & {"minimum", "maximum", "average", "median", "mean", "least", "most"}
        or bool(re.search(r"\bup\s+to\b", source, re.IGNORECASE))
        != bool(re.search(r"\bup\s+to\b", statement, re.IGNORECASE))
    ):
        return "qualification"
    if (
        (src ^ out) & QUALIFIERS
        or ("all" in out and "all" not in src)
        or any(bool(src & words) != bool(out & words) for words in GROUPS)
    ):
        return "qualification"
    if any(regex.search(statement) and not regex.search(source) for regex in (LOWER, HIGHER)):
        return "direction"
    facts, proposed = _anchors(original), _anchors(target)
    switched_voice = _passive(source) != _passive(statement)
    if (_reversed(facts, proposed) and not switched_voice) or (facts == proposed and switched_voice):
        return "roles"
    focus = set(_anchors([w.casefold() for w in _words(question)]))
    if not focus.intersection(facts) or not focus.intersection(proposed):
        return "irrelevant"
    shared = set(proposed).intersection(facts)
    if len(shared) < 2 or len(shared) * 2 < len(set(proposed)):
        return "overlap"
    return None


def assess(
    question: str, source: str, statement: str, vote: dict, *, title: str = ""
) -> tuple[str, str]:
    """Return a support label and a fixed reason. Only fully supported claims can be released."""
    reason = _veto(question, source, statement, title)
    if reason:
        return ("Partially supported" if reason == "qualification" else "Unverified"), reason
    if vote["label"] != "Supported":
        return vote["label"], "model_review"
    if not vote["relevant"]:
        return "Unverified", "irrelevant"
    return "Supported", "supported"
