"""Local policy inventory and page retrieval, independent of the rainfall-stress model."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from threading import RLock

from scripts.assets import location
from scripts.policy_corpus import (
    DIRECTORY,
    cache_path,
    catalog,
    check_sources,
    load_snapshot,
)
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

    def close(self):
        with self._lock:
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
            return {
                "corpus_state": corpus,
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
