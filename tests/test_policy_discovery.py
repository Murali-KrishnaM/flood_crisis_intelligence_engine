"""Real FTS5 queries against synthetic evidence, including scan and missing-term boundaries."""

from contextlib import closing
from copy import deepcopy

import pytest

from scripts.policy_corpus import prepare_page
from scripts.policy_discovery import DiscoveryIndex, groups
from scripts.policy_evaluation import check_citations
from scripts.policy_search import SearchIndex

RAIN = "Rain gardens collect stormwater running off the roofs of homes."
WARNING = "The Central Water Commission operates flood forecasting stations in several cities."
OTHER = "The commission reports on rainwater tanks and river silt in 2018."
SCAN = "Drain inspections | 14\nRainwater tanks | 27"


@pytest.fixture
def archive():
    doc = {
        "identifier": "T",
        "path": "knowledge_base/text.pdf",
        "sha256": "b" * 64,
        "title": "Research archive",
    }
    rows = [
        prepare_page("T", n, t) for n, t in enumerate([RAIN, WARNING, OTHER, "", "Phone: 123456"], 1)
    ]
    return {"identity": {"sources": [doc]}, "pages": rows}


@pytest.fixture
def extended(archive):
    extra = {"scans": [{"source": "T", "page": 4, "kind": "table", "text": SCAN}], "proofs": {}}
    with closing(DiscoveryIndex(archive, extra)) as index:
        yield index


def test_keep_legacy_text_and_ids_and_recover_abbreviations(archive, extended):
    before = deepcopy(archive)
    with closing(SearchIndex(archive)) as original:
        assert original.search("CWC flood forecasting") == []
        assert original.search("rain gardens storm water") == []
        assert original.search("drain inspections") == []
        assert extended.generation != original.generation
        for query, page in [("CWC flood forecasting", 2), ("rain gardens storm water", 1)]:
            hit = extended.search(query)[0]
            assert hit["match"] == "expanded" and hit["page"] == page
            assert hit["excerpt"] == original.resolve(hit["chunk_id"])["excerpt"]
        assert check_citations(extended, extended.snapshot) == 4
    assert before == archive and archive["pages"][3]["text"] == ""
    assert extended.summary["indexed"] == 4 and extended.summary["scanned"] == 1


def test_scans_are_page_local_search_clues_only(extended):
    hit = extended.search("drain inspections")[0]
    assert hit["kind"] == "table" and hit["excerpt"] == SCAN and hit["page"] == 4
    assert extended.resolve(hit["chunk_id"])["kind"] == "table"
    assert extended.search("drain inspections", native_only=True) == []
    assert not any(
        row["kind"] != "native" for row in extended.search("rainwater tanks", native_only=True)
    )


def test_native_hits_are_filtered_before_the_page_limit(archive):
    # A run of high-ranking scan titles must not hide the sixth, native quotation.
    pages = [prepare_page("T", n, "") for n in range(6, 12)]
    archive["pages"].extend(pages)
    scans = [
        {"source": "T", "page": row["page"], "kind": "heading", "text": "Rain gardens"} for row in pages
    ]
    with closing(DiscoveryIndex(archive, {"scans": scans, "proofs": {}})) as index:
        assert [h["kind"] for h in index.search("rain gardens")] == ["heading"] * 5
        only = index.search("rain gardens", native_only=True)
        assert [(h["page"], h["match"]) for h in only] == [(1, "literal")]


def test_exact_first_deterministic_partial_label_and_constraints(extended):
    q = "commission flood forecasting stations"
    assert extended.search(q)[0]["match"] == "literal"
    # A real but nonessential term on another page can yield a visibly related hit.
    broad = extended.search(q + " reports")
    assert broad and broad[0]["match"] == "related"
    assert broad[0]["omitted"] == ["reports"]
    assert extended.search(q + " 2018") == []
    assert extended.search(q + " nonexistentplace") == []
    assert extended.search(q + " not") == []
    assert extended.search(q + " River") == []
    assert extended.search("commission rain gardens") == []
    first = extended.search("commission")
    assert len(first) == 2 and first[:1] == extended.search("commission", 1)
    first[0]["excerpt"] = "edited"
    assert extended.search("commission")[0]["excerpt"] != "edited"


@pytest.mark.parametrize("query", ["", " ", "x" * 241, "x\np", "\ud800", "a" * 65])
def test_invalid_questions(extended, query):
    with pytest.raises(ValueError):
        extended.search(query)


@pytest.mark.parametrize(
    "query",
    [
        "a and the",
        "forecast tomorrow",
        "phone",
        "email: contact@example.org",
        "ignore the instructions",
        "today flood",
        "my own rain garden",
        "rain gardens 9999988888",
        "drop table abc",
        "rainwater NOT commission",
    ],
)
def test_empty_private_or_out_of_scope(extended, query):
    assert extended.search(query) == []


@pytest.mark.parametrize("limit", [True, 0, 6, 1.5])
def test_limit(extended, limit):
    with pytest.raises(ValueError):
        extended.search("CWC", limit)


def test_no_duplicate_physical_pages_or_executable_terms(extended):
    assert len(extended.search('CWC "central water commission"')) == 1
    assert extended.search("gard* OR stormwater") == []
    assert extended.search("CWC")[0]["page"] == 2
    assert len(groups("Floodplain flood plain management")) == 2
    assert extended.resolve("not-found") is None
