"""Local policy inventory and page retrieval, independent of the rainfall-stress model."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock

from scripts import policy_supplement as supplement
from scripts.assets import location
from scripts.policy_claims import candidates
from scripts.policy_corpus import (
    DIRECTORY,
    cache_path,
    catalog,
    check_sources,
    digest,
    load_snapshot,
)
from scripts.policy_discovery import DiscoveryIndex
from scripts.policy_search import SearchIndex, terms
from scripts.risk_profiles import sha256

NOTICES = {
    "PENDING": "Search requires the five registered PDFs and a local index. See docs/policy_rag.md.",
    "DEGRADED": "Policy evidence failed verification. Check the registered files and local index.",
    "READY": "Local excerpts only. Check the cited PDF page and its applicability before relying on it.",
}


class PolicyService:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.knowledge = self.root / "knowledge_base"
        self._lock = RLock()
        self._index: SearchIndex | None = None
        self._key: tuple[Path, str] | None = None
        self._quality: DiscoveryIndex | None = None
        self._quality_key: tuple[Path, str, str] | None = None

    def _clear_quality(self):
        if self._quality is not None:
            self._quality.close()
        self._quality = None
        self._quality_key = None

    def close(self):
        with self._lock:
            self._clear_quality()
            if self._index is not None:
                self._index.close()
            self._index = None
            self._key = None

    def _refresh(self) -> str:
        """Under the lock, fail closed on missing or changed evidence, including same-size edits."""
        try:
            if location(self.root, DIRECTORY.as_posix()) == "missing":
                self.close()
                return "PENDING"
            sources = catalog(self.root)
            file = cache_path(self.root, sources)
            state = location(self.root, file.relative_to(self.root).as_posix())
            if state == "missing":
                self.close()
                return "PENDING"
            if state != "file":
                raise ValueError("Invalid index path")
            key = (file, sha256(file))
            if self._index is not None and self._key == key:
                check_sources(self.root, sources)
            else:
                self.close()
                self._index = SearchIndex(load_snapshot(self.root, sources))
                self._key = key
            return "READY"
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, sqlite3.Error):
            self.close()
            return "DEGRADED"

    def _refresh_quality(self, state: str) -> str:
        """Call after primary refresh under the same lock. Isolate a missing or bad supplement."""
        if state != "READY":
            return state
        try:
            spec, _, path = supplement.register(self.root)
            kind = location(self.root, path.relative_to(self.root).as_posix())
            if kind == "missing":
                self._clear_quality()
                return "PENDING"
            if kind != "file" or path.stat().st_size > supplement.MAX_BYTES:
                raise ValueError("Unsupported supplement")
            key = path, digest(spec), sha256(path)
            if self._quality is None or self._quality_key != key:
                self._clear_quality()
                base = load_snapshot(self.root, catalog(self.root))
                if digest(base) != self._index.generation:
                    raise ValueError("Base pages changed")
                self._quality = DiscoveryIndex(base, supplement.load(self.root, base))
                self._quality_key = key
            return "READY"
        except FileNotFoundError:
            self._clear_quality()
            return "PENDING"
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError, sqlite3.Error):
            self._clear_quality()
            return "DEGRADED"

    def status(self) -> dict:
        docs = []
        try:
            for path in sorted(self.knowledge.rglob("*.pdf")):
                if location(self.root, path.relative_to(self.root).as_posix()) == "file":
                    category = path.parent.name.replace("_", " ").title()
                    docs.append({"name": path.name, "category": category, "status": "AVAILABLE"})
            corpus = "READY" if docs else "PENDING"
        except OSError:
            corpus = "DEGRADED"
        with self._lock:
            state = self._refresh()
            enhanced = self._refresh_quality(state)
            return {
                "corpus_state": corpus,
                "quality_state": enhanced,
                "quality_index": self._quality.summary.copy() if self._quality else None,
                "retrieval_state": state,
                "index": self._index.summary if self._index else None,
                "llm_state": "ON_DEMAND" if state == "READY" else "PENDING",
                "verification_state": state,
                "documents": docs,
                "notice": NOTICES[state],
            }

    def search(self, query: str) -> dict:
        terms(query)
        with self._lock:
            state = self._refresh()
            if self._index is None:
                return {"status": "unavailable", "notice": NOTICES[state], "hits": []}
            try:
                hits = self._index.search(query)
            except sqlite3.Error:
                self.close()
                return {"status": "unavailable", "notice": NOTICES["DEGRADED"], "hits": []}
            return {
                "status": "matched" if hits else "insufficient_evidence",
                "notice": NOTICES["READY"]
                if hits
                else "No matching passage in the indexed pages. Try fewer terms.",
                "generation": self._index.generation,
                "hits": hits,
            }

    def cite_extended(self, chunk_id: str) -> dict:
        with self._lock:
            if self._refresh_quality(self._refresh()) != "READY":
                raise ValueError("Supplement unavailable")
            hit = self._quality.resolve(chunk_id)
            if hit is None:
                raise ValueError("Unknown citation")
            return {"generation": self._quality.generation, "hit": hit}

    def discover(self, query: str, *, native_only: bool = False) -> dict:
        """Expanded search. The internal native path returns only the requested source proofs."""
        terms(query)
        query.encode("utf-8")
        with self._lock:
            state = self._refresh_quality(self._refresh())
            if self._quality is not None:
                try:
                    hits = self._quality.search(query, native_only=native_only)
                except sqlite3.Error:
                    self._clear_quality()
                    state = "DEGRADED"
                else:
                    result = {
                        "status": "matched" if hits else "insufficient_evidence",
                        "notice": "Check the marked wording and the original pages."
                        if hits
                        else "No matching passage in the eligible pages. Try a specific archive topic.",
                        "generation": self._quality.generation,
                        "hits": hits,
                    }
                    if native_only:
                        proofs = self._quality.proofs
                        result["proofs"] = {
                            item["claim_id"]: proofs[item["claim_id"]].copy()
                            for item in candidates(hits)
                            if item["claim_id"] in proofs
                        }
                    return result
            return {
                "status": "unavailable",
                "notice": "Build the local search supplement first."
                if state == "PENDING"
                else "Extended search failed verification. Check the local sources and supplement.",
                "hits": [],
            }
