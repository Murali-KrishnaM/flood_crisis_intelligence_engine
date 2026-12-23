"""Find archive pages by literal wording first, then explicit variants and bounded partial matches."""

from __future__ import annotations

import re
import unicodedata

from scripts.policy_claims import exclude_question
from scripts.policy_corpus import digest
from scripts.policy_search import SearchIndex, terms

# Search aids only. An expansion never rewrites a source, quotation or generated claim.
VARIANTS = (
    ("cwc", "central water commission"),
    ("imd", "india meteorological department"),
    ("ddma", "district disaster management authority"),
    ("sdma", "state disaster management authority"),
    ("ndma", "national disaster management authority"),
    ("gcc", "greater chennai corporation"),
    ("irs", "incident response system"),
    ("eoc", "emergency operations centre", "emergency operation centre"),
    ("sop", "standard operating procedure"),
    ("ews", "early warning system"),
    ("gis", "geographic information system", "geographical information system"),
    ("rainwater", "rain water"),
    ("rainfall", "rain fall"),
    ("raingauge", "rain gauge"),
    ("stormwater", "storm water"),
    ("floodplain", "flood plain"),
    ("runoff", "run off"),
    ("waterlogging", "water logging"),
    ("catchment", "drainage basin"),
    ("desilting", "de silting", "silt removal"),
    ("maintenance", "upkeep"),
    ("groundwater", "ground water"),
    ("landslide", "land slide"),
)
ALIASES = {tuple(v.split()): group for group in VARIANTS for v in group}
PROTECTED = frozenset(
    [
        "no",
        "not",
        "never",
        "without",
        "only",
        "except",
        "before",
        "after",
        "during",
        "under",
        "above",
        "over",
        "below",
        "between",
        "unless",
        "until",
        "all",
        "none",
        "more",
        "less",
        "than",
        "former",
        "prior",
        "minimum",
        "maximum",
        "next",
        "first",
        "last",
    ]
)
VERSION = "policy-discovery-v1"


def groups(query: str) -> list[tuple[str, ...]]:
    """Group contiguous search tokens. Neither caller punctuation nor operators become FTS syntax."""
    words = terms(query)
    output = []
    offset = 0
    while offset < len(words):
        for size in range(min(4, len(words) - offset), 0, -1):
            key = tuple(words[offset : offset + size])
            if key in ALIASES or size == 1:
                group = ALIASES.get(key, key)
                if group not in output:
                    output.append(group)
                offset += size
                break
    return output


def _required(query: str, group: tuple[str, ...]) -> bool:
    # Do not drop a name, abbreviation, number, negation or temporal constraint to fill a page.
    names = {
        w.casefold()
        for w in re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", query))
        if w[0].isupper()
    }
    return len(group) > 1 or group[0] in names | PROTECTED or not group[0].isalpha()


class DiscoveryIndex(SearchIndex):
    """Leave the original snapshot and locators intact. Scan snippets are for finding pages only."""

    def __init__(self, base: dict, block: dict):
        scans = {(s["source"], s["page"]): s for s in block["scans"]}
        rows = []
        for page in base["pages"]:
            scan = scans.get((page["source"], page["page"]))
            rows.append({**page, "status": "indexed", "text": scan["text"]} if scan else page)
        self.snapshot = {"identity": base["identity"], "pages": rows}
        super().__init__(self.snapshot)
        self.proofs = block["proofs"]
        self.generation = digest([VERSION, VARIANTS, digest(base), digest(block)])
        self.summary.update(
            generation=self.generation, scanned=len(scans), reader_matches=len(self.proofs)
        )
        for hit in self.entries:
            scan = scans.get((hit["source"], hit["page"]))
            hit["kind"] = scan["kind"] if scan else "native"

    def _variants(self, query, concepts, native_only):
        matches = {}
        for i, group in enumerate(concepts):
            expression = "content:(" + " OR ".join(f'"{v}"' for v in group) + ")"
            cursor = self.db.execute(
                "SELECT rowid,bm25(passages,1.0,0.25) FROM passages WHERE passages MATCH ?",
                (expression,),
            )
            seen = False
            try:
                for rowid, score in cursor:
                    if native_only and self.entries[rowid - 1]["kind"] != "native":
                        continue
                    matches.setdefault(rowid, {})[i] = score
                    seen = True
            finally:
                cursor.close()
            if not seen:
                return []
        required = {i for i, g in enumerate(concepts) if _required(query, g)}
        minimum = len(concepts) - int(len(concepts) >= 4)
        ranked = []
        for rowid, votes in matches.items():
            if len(votes) >= minimum and required <= votes.keys():
                ranked.append((-len(votes), sum(votes.values()), rowid))
        hits = []
        for _, _, rowid in sorted(ranked):
            omitted = [g[0] for i, g in enumerate(concepts) if i not in matches[rowid]]
            hits.append(
                {
                    **self.entries[rowid - 1],
                    "match": "related" if omitted else "expanded",
                    "omitted": omitted,
                }
            )
        return hits

    def search(self, query: str, limit: int = 5, *, native_only: bool = False) -> list[dict]:
        concepts = groups(query)
        query.encode("utf-8")
        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Expected a result limit from 1 to 5")
        if not concepts or exclude_question(query):
            return []
        literal = self._literal(query, limit, lambda h: not native_only or h["kind"] == "native")
        found = [{**hit, "match": "literal", "omitted": []} for hit in literal]
        if len(found) < limit and (not found or any(len(g) > 1 for g in concepts)):
            pages = {(hit["source"], hit["page"]) for hit in found}
            exact = bool(found)
            for hit in self._variants(query, concepts, native_only):
                if hit["match"] == "related" and exact:
                    break
                key = hit["source"], hit["page"]
                if key not in pages:
                    pages.add(key)
                    found.append(hit)
                    exact |= hit["match"] == "expanded"
                if len(found) == limit:
                    break
        return found[:limit]
