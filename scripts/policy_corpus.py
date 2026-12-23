"""Verify the local PDF register and preserve page boundaries in an immutable private snapshot."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from scripts.asset_schema import Asset, require, validate_schema
from scripts.assets import load_catalog, location
from scripts.risk_profiles import read_object, sha256

VERSION = "policy-pages-v2"
PDFIUM = "5.13.0"
DIRECTORY = Path("artifacts/generated/policy")
REASONS = ("blank", "short", "contact", "unreadable")
CONTACT = re.compile(
    r"(?<!\d)0\d{2,4}[- ]?\d{6,8}(?!\d)|"
    r"(?<!\d)(?:\+?91[- ]?)?[6-9](?:[ -]?\d){9}(?!\d)|"
    r"[\w.-]+@[\w.-]+\.\w+|(?:mobile|telephone|phone|e-?mail|contact)\s*(?:no\.?|number|:)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Source:
    identifier: str
    title: str
    path: str
    sha256: str
    pages: int
    title_page: int
    pages_sha256: str | None = None

    def __post_init__(self):
        require(
            bool(re.fullmatch("[A-Z0-9]{1,16}", self.identifier)) and bool(self.title.strip()),
            "Invalid policy identifier or title",
        )
        require(
            self.path.startswith("knowledge_base/")
            and self.path.endswith(".pdf")
            and 1 <= self.title_page <= self.pages <= 5000,
            "Invalid policy path or pagination",
        )
        Asset(self.path, self.sha256, 1, {"kind": "pdf"}, None)
        if self.pages_sha256 is not None:
            require(bool(re.fullmatch("[a-f0-9]{64}", self.pages_sha256)), "Invalid page checksum")


def catalog(root: Path) -> list[Source]:
    sources = [Source(**item) for item in json.loads((root / "manifests/policy.json").read_bytes())]
    require(all(item.pages_sha256 for item in sources), "Missing reviewed page checksum")
    recorded = {a.path: a.sha256 for a in load_catalog(root) if a.path.startswith("knowledge_base/")}
    require(
        len({s.identifier for s in sources}) == len(sources) == len(recorded)
        and {s.path: s.sha256 for s in sources} == recorded,
        "Policy register differs from asset inventory",
    )
    return sources


def check_sources(root: Path, sources: list[Source]) -> None:
    require(
        bool(sources) and len({s.identifier for s in sources}) == len(sources), "Invalid source list"
    )
    for source in sources:
        path = root / source.path
        require(
            location(root, source.path) == "file" and sha256(path) == source.sha256,
            f"Missing or changed policy source {source.identifier}",
        )
        validate_schema(
            path, Asset(source.path, source.sha256, path.stat().st_size, {"kind": "pdf"}, None)
        )


def normalize_text(raw: str) -> str:
    require(isinstance(raw, str), "PDF extractor must return text per page")
    clean = unicodedata.normalize("NFC", raw)
    clean = re.sub(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", " ", clean)
    return " ".join(clean.split())


def prepare_page(source: str, page: int, raw: str) -> dict:
    text = normalize_text(raw)
    if not text:
        status = "blank"
    elif CONTACT.search(text):
        status = "contact"
    elif text.count("\ufffd") > 0.02 * len(text) or len(text) > 100_000 or re.search(r"\S{120}", text):
        status = "unreadable"
    elif sum(c.isalpha() for c in text) < 40:
        status = "short"
    else:
        status = "indexed"
    return {
        "source": source,
        "page": page,
        "status": status,
        "text": text if status == "indexed" else "",
    }


def digest(value) -> str:
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def identity(sources: list[Source]) -> dict:
    return {"version": VERSION, "pdfium": PDFIUM, "sources": [asdict(s) for s in sources]}


def check_pages(source: Source, pages: list[dict]) -> None:
    if source.pages_sha256 is not None:
        require(
            digest(pages) == source.pages_sha256, f"Unexpected extraction digest for {source.identifier}"
        )


def cache_path(root: Path, sources: list[Source]) -> Path:
    return root / DIRECTORY / (digest(identity(sources)) + ".json")


def load_snapshot(root: Path, sources: list[Source]) -> dict:
    path = cache_path(root, sources)
    state = location(root, path.relative_to(root).as_posix())
    if state == "missing":
        raise FileNotFoundError("Build the local policy index first")
    require(state == "file" and path.stat().st_size <= 64 * 1024 * 1024, "Unsupported policy snapshot")
    check_sources(root, sources)
    snapshot = read_object(path)
    signature = snapshot.pop("sha256", None)
    require(
        digest(snapshot) == signature and snapshot["identity"] == identity(sources),
        "Policy snapshot mismatch",
    )
    rows = snapshot["pages"]
    require(
        isinstance(rows, list) and len(rows) == sum(s.pages for s in sources), "Unexpected page count"
    )
    cursor = 0
    for source in sources:
        check_pages(source, rows[cursor : cursor + source.pages])
        indexed = 0
        for page in range(1, source.pages + 1):
            row = rows[cursor]
            cursor += 1
            require(row["source"] == source.identifier and row["page"] == page, "Invalid page reference")
            if row["status"] == "indexed":
                require(
                    prepare_page(source.identifier, page, row["text"]) == row, "Invalid indexed page"
                )
                indexed += 1
            else:
                require(row["status"] in REASONS and row["text"] == "", "Invalid excluded page")
        require(indexed > 0, "Policy document has no usable pages")
    return snapshot


def coverage(snapshot: dict) -> dict:
    counts = Counter(row["status"] for row in snapshot["pages"])
    return {
        "documents": len(snapshot["identity"]["sources"]),
        "pages": len(snapshot["pages"]),
        "indexed": counts["indexed"],
        "excluded": {k: counts[k] for k in REASONS},
    }


def build(root: Path, sources: list[Source], extract) -> dict:
    """Preflight before extraction. A changed source set uses a different immutable cache key."""
    path = cache_path(root, sources)
    state = location(root, path.relative_to(root).as_posix())
    if state == "file":
        return coverage(load_snapshot(root, sources))
    require(state == "missing", "Unsupported policy destination")
    check_sources(root, sources)
    rows = []
    for source in sources:
        pages = extract(root / source.path)
        require(
            isinstance(pages, list) and len(pages) == source.pages,
            f"Unexpected extraction page count for {source.identifier}",
        )
        block = [prepare_page(source.identifier, n, t) for n, t in enumerate(pages, 1)]
        check_pages(source, block)
        require(
            any(row["status"] == "indexed" for row in block), f"No usable text in {source.identifier}"
        )
        rows.extend(block)
    snapshot = {"identity": identity(sources), "pages": rows}
    encoded = json.dumps(
        {**snapshot, "sha256": digest(snapshot)}, ensure_ascii=False, allow_nan=False
    ).encode("utf-8")
    require(len(encoded) <= 64 * 1024 * 1024, "Snapshot exceeds supported size")
    check_sources(root, sources)
    publish_snapshot(root, path, encoded)
    return coverage(load_snapshot(root, sources))


def publish_snapshot(root: Path, path: Path, encoded: bytes) -> None:
    """Publish a new private snapshot without overwriting evidence."""
    name = path.relative_to(root).as_posix()
    require(location(root, name) == "missing", "Unsafe or occupied snapshot destination")
    path.parent.mkdir(parents=True, exist_ok=True)
    require(location(root, name) == "missing", "Snapshot destination changed")
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            tmp = Path(stream.name)
            stream.write(encoded)
        require(tmp.read_bytes() == encoded, "Staged policy snapshot changed")
        os.link(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink()


def extract_pdf(python: Path, path: Path) -> list[str]:
    """Keep PDF parsing outside the Flask runtime. Do not include reader stderr or raw text in logs."""
    worker = Path(__file__).with_name("policy_extract.py")
    result = subprocess.run(
        [str(python), "-I", "-X", "utf8", str(worker), str(path), PDFIUM],
        capture_output=True,
        timeout=180,
        check=False,
    )
    require(
        result.returncode == 0,
        f"Extraction failed. Check local pypdfium2 {PDFIUM} and the registered PDF",
    )
    return json.loads(result.stdout)
