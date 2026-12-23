"""In-memory page-local retrieval. Only literal terms reach the FTS5 query parser."""

from __future__ import annotations

import hashlib
import re
import sqlite3
import unicodedata
from collections.abc import Callable
from pathlib import PurePosixPath

from scripts.policy_corpus import coverage, digest

WORDS = 130
OVERLAP = 25
STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "for",
        "from",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "list",
        "lists",
        "me",
        "please",
        "should",
        "show",
        "tell",
        "that",
        "the",
        "their",
        "these",
        "this",
        "to",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
        "would",
    ]
)


def terms(query: str) -> list[str]:
    if (
        not isinstance(query, str)
        or not query.strip()
        or len(query) > 240
        or any(ord(c) < 32 for c in query)
    ):
        raise ValueError("Provide a single line of 1 to 240 characters")
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", query).casefold())
    selected = list(dict.fromkeys(w for w in words if w not in STOP))
    if len(selected) > 16 or any(len(w) > 64 for w in selected):
        raise ValueError("Use up to 16 search terms of up to 64 characters each")
    return selected


def chunks(snapshot: dict):
    documents = {s["identifier"]: s for s in snapshot["identity"]["sources"]}
    for row in snapshot["pages"]:
        if row["status"] != "indexed":
            continue
        doc = documents[row["source"]]
        text = row["text"]
        words = list(re.finditer(r"\S+", text))
        page_hash = hashlib.sha256(text.encode()).hexdigest()
        for first in range(0, len(words), WORDS - OVERLAP):
            stop = min(first + WORDS, len(words))
            start, end = words[first].start(), words[stop - 1].end()
            content = text[start:end]
            checksum = hashlib.sha256(content.encode()).hexdigest()
            identifier = digest([doc["identifier"], doc["sha256"], row["page"], start, end, checksum])
            yield {
                "source": doc["identifier"],
                "title": doc["title"],
                "filename": PurePosixPath(doc["path"]).name,
                "page": row["page"],
                "chunk_id": identifier,
                "document_sha256": doc["sha256"],
                "page_sha256": page_hash,
                "content_sha256": checksum,
                "start": start,
                "end": end,
                "excerpt": content,
            }
            if stop == len(words):
                break


class SearchIndex:
    """Rebuild FTS postings from validated plain data. No SQL database is read from disk."""

    def __init__(self, snapshot: dict):
        self.generation = digest(snapshot)
        self.entries = list(chunks(snapshot))
        self.by_id = {hit["chunk_id"]: hit for hit in self.entries}
        if not self.entries or len(self.entries) != len(self.by_id):
            raise ValueError("Empty or duplicate policy chunks")
        self.summary = {**coverage(snapshot), "chunks": len(self.entries), "generation": self.generation}
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        try:
            self.db.execute(
                "CREATE VIRTUAL TABLE passages USING fts5(content,title, tokenize='porter unicode61')"
            )
            # PDFs can join words at a font transition. Only split the searchable copy.
            self.db.executemany(
                "INSERT INTO passages (content,title) VALUES (?,?)",
                (
                    (re.sub(r"(?<=[a-z])(?=[A-Z][a-z])", " ", h["excerpt"]), h["title"])
                    for h in self.entries
                ),
            )
            self.db.commit()
            self.db.execute("PRAGMA query_only=ON")
        except sqlite3.Error:
            self.close()
            raise

    def close(self):
        self.db.close()

    def resolve(self, chunk_id: str):
        row = self.by_id.get(chunk_id)
        return row.copy() if row else None

    def search(self, query: str, limit: int = 5) -> list[dict]:
        return self._literal(query, limit)

    def _literal(
        self, query: str, limit: int, include: Callable[[dict], bool] | None = None
    ) -> list[dict]:
        selected = terms(query)
        if type(limit) is not int or not 1 <= limit <= 5:
            raise ValueError("Expected a result limit from 1 to 5")
        if not selected:
            return []
        literal = [f'"{word}"' for word in selected]
        # A title can narrow a query, but the excerpt must also contain a requested term.
        expression = " AND ".join(literal) + " AND content:(" + " OR ".join(literal) + ")"
        # FTS5 negates BM25. Lower values are more relevant. Page ties follow source order.
        rows = self.db.execute(
            "SELECT rowid FROM passages WHERE passages MATCH ? ORDER BY bm25(passages,1.0,0.25), rowid",
            (expression,),
        )
        found = []
        pages = set()
        try:
            for (rowid,) in rows:
                item = self.entries[rowid - 1]
                if include is not None and not include(item):
                    continue
                key = item["source"], item["page"]
                if key not in pages:
                    pages.add(key)
                    found.append(item.copy())
                if len(found) == limit:
                    break
        finally:
            rows.close()
        return found
