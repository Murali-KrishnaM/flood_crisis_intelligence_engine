"""Build a separately pinned local archive of second-reader matches and checked scan fragments."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from scripts.asset_schema import require
from scripts.assets import location
from scripts.policy_claims import INSTRUCTION, candidates
from scripts.policy_corpus import (
    CONTACT,
    PDFIUM,
    catalog,
    check_sources,
    digest,
    load_snapshot,
    normalize_text,
    publish_snapshot,
)
from scripts.policy_search import chunks
from scripts.risk_profiles import read_object

VERSION = "policy-supplement-v1"
PACKAGES = {"pypdf": "6.21.4", "pypdfium2": PDFIUM, "pillow": "13.0.0"}
DPI = 200
MANIFEST = Path("manifests/policy-quality.json")
DIRECTORY = Path("artifacts/generated/policy-quality")
MAX_BYTES = 32 * 1024 * 1024
KINDS = ("cover", "preface", "map heading", "table", "contents")
SENSITIVE = re.compile(
    r"\b(?:mobile|helplines?|hotlines?|telephone|phone|e-?mail|whatsapp|fax|dial|call)\b"
    r"|@|https?://|www\.|(?:\d[\s().+-]*){9}",
    re.IGNORECASE,
)


def checksum(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def _hex(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value)


def _bounds(values, size):
    return (
        isinstance(values, list)
        and len(values) == size
        and all(type(x) is int and 0 <= x <= 4096 for x in values)
    )


def validate_plan(base: dict, spec: dict) -> None:
    require(
        set(spec) == {"version", "generation", "scans"}
        and spec["version"] == VERSION
        and spec["generation"] == digest(base),
        "Different base snapshot or procedure",
    )
    permitted = {
        (r["source"], r["page"])
        for r in base["pages"]
        if r["status"] in {"short", "unreadable", "blank"}
    }
    require(isinstance(spec["scans"], list) and 1 <= len(spec["scans"]) <= 64, "Invalid scan count")
    count = 0
    for scan in spec["scans"]:
        key = scan["source"], scan["page"]
        require(
            set(scan) == {"source", "page", "kind", "rows", "text_sha256"}
            and type(scan["page"]) is int
            and key in permitted
            and _hex(scan["text_sha256"])
            and scan["kind"] in KINDS,
            "Unexpected or ineligible OCR page",
        )
        permitted.remove(key)
        require(isinstance(scan["rows"], list) and scan["rows"], "No reviewed areas")
        for row in scan["rows"]:
            require(isinstance(row, list) and row, "Missing cell")
            for cell in row:
                count += 1
                box, lines = cell["box"], cell["lines"]
                require(
                    count <= 128
                    and set(cell) == {"box", "lines", "pixels_sha256"}
                    and _bounds(box, 4)
                    and box[0] < box[2]
                    and box[1] < box[3]
                    and _bounds(lines, 2)
                    and lines[0] < lines[1]
                    and _hex(cell["pixels_sha256"]),
                    "Invalid reviewed region",
                )


def _safe_ocr(text):
    return (
        text
        and not CONTACT.search(text)
        and not SENSITIVE.search(text)
        and not INSTRUCTION.search(text)
        and "\ufffd" not in text
    )


def _scans(spec, readings):
    output = []
    expected = sum(len(row) for page in spec["scans"] for row in page["rows"])
    require(isinstance(readings, list) and len(readings) == expected, "OCR region count changed")
    cursor = iter(readings)
    for page in spec["scans"]:
        lines = []
        for row in page["rows"]:
            cells = []
            for cell in row:
                pixels, words = next(cursor)
                start, stop = cell["lines"]
                require(
                    pixels == cell["pixels_sha256"]
                    and isinstance(words, list)
                    and stop <= len(words)
                    and all(isinstance(x, str) for x in words),
                    "Scan rendering changed",
                )
                content = normalize_text(" ".join(words[start:stop]))
                require(_safe_ocr(content), "Withheld OCR cell")
                cells.append(content)
            lines.append(" | ".join(cells))
        text = "\n".join(lines)
        require(
            _safe_ocr(text) and len(text.split()) <= 130 and checksum(text) == page["text_sha256"],
            "Scan differs from reviewed transcription",
        )
        output.append(
            {"source": page["source"], "page": page["page"], "kind": page["kind"], "text": text}
        )
    return output


def assemble(base: dict, spec: dict, readings: dict) -> dict:
    """Keep only offsets and digests for second-reader evidence. No inferred word joins."""
    validate_plan(base, spec)
    scans = _scans(spec, readings["ocr"])
    pages = [r for r in base["pages"] if r["status"] == "indexed"]
    require(
        isinstance(readings["native"], list) and len(readings["native"]) == len(pages),
        "Missing second-reader pages",
    )
    corroboration = {}
    for page, (source, number, raw) in zip(pages, readings["native"]):
        require(
            type(number) is int and (source, number) == (page["source"], page["page"]),
            "Second-reader pagination changed",
        )
        text = normalize_text(raw)
        if not CONTACT.search(text) and len(text) <= 100_000:
            corroboration[source, number] = text, checksum(text)
    proofs = {}
    for hit in chunks(base):
        second = corroboration.get((hit["source"], hit["page"]))
        if not second:
            continue
        text, page_hash = second
        for quote in candidates([hit]):
            fragment = quote["text"]
            start = text.find(fragment)
            inside_word = start > 0 and text[start - 1].isalnum() and fragment[0].isalnum()
            if start >= 0 and not inside_word and text.find(fragment, start + 1) == -1:
                proofs[quote["claim_id"]] = {
                    "start": start,
                    "end": start + len(fragment),
                    "reader_page_sha256": page_hash,
                }
    return {
        "version": VERSION,
        "plan_sha256": digest(spec),
        "packages": PACKAGES,
        "dpi": DPI,
        "scans": scans,
        "proofs": proofs,
    }


def read_pages(root: Path, base: dict, spec: dict, python: Path) -> dict:
    validate_plan(base, spec)
    sources = [
        {
            "source": s["identifier"],
            "path": str(root / s["path"]),
            "count": s["pages"],
            "indexed": [
                r["page"]
                for r in base["pages"]
                if r["source"] == s["identifier"] and r["status"] == "indexed"
            ],
        }
        for s in base["identity"]["sources"]
    ]
    scans = [
        {
            "source": scan["source"],
            "page": scan["page"],
            "boxes": [c["box"] for row in scan["rows"] for c in row],
        }
        for scan in spec["scans"]
    ]
    request = {"sources": sources, "scans": scans, "packages": PACKAGES, "dpi": DPI}
    worker = Path(__file__).with_name("policy_readers.py")
    result = subprocess.run(
        [str(python), "-I", "-X", "utf8", str(worker)],
        input=json.dumps(request).encode(),
        capture_output=True,
        timeout=480,
        check=False,
    )
    require(result.returncode == 0, "Check the isolated reader and Windows English OCR")
    return json.loads(result.stdout)


def register(root: Path) -> tuple[dict, str, Path]:
    require(
        location(root, MANIFEST.as_posix()) == "file" and (root / MANIFEST).stat().st_size <= 256 * 1024,
        "Missing or invalid registration",
    )
    record = read_object(root / MANIFEST)
    signature = record.pop("snapshot_sha256")
    require(_hex(signature), "Invalid supplement identity")
    return record, signature, root / DIRECTORY / (signature + ".json")


def validate_content(base: dict, spec: dict, block: dict) -> None:
    """Check evidence structure even if someone regenerates a consistent outer digest."""
    require(
        set(block) == {"version", "plan_sha256", "packages", "dpi", "scans", "proofs"}
        and isinstance(block["proofs"], dict)
        and isinstance(block["scans"], list)
        and len(block["scans"]) == len(spec["scans"]),
        "Invalid supplement schema",
    )
    for row, region in zip(block["scans"], spec["scans"]):
        require(
            set(row) == {"source", "page", "kind", "text"}
            and type(row["page"]) is int
            and all(row[k] == region[k] for k in ("source", "page", "kind"))
            and isinstance(row["text"], str)
            and _safe_ocr(row["text"])
            and checksum(row["text"]) == region["text_sha256"],
            "Unapproved scan transcription",
        )
    remaining = block["proofs"].copy()
    hashes = {}
    for hit in chunks(base):
        page = hit["source"], hit["page"]
        for quote in candidates([hit]):
            key = quote["claim_id"]
            if key not in remaining:
                continue
            proof = remaining.pop(key)
            require(
                isinstance(proof, dict)
                and set(proof) == {"start", "end", "reader_page_sha256"}
                and type(proof["start"]) is int
                and type(proof["end"]) is int
                and 0 <= proof["start"] < proof["end"] <= 100_000
                and proof["end"] - proof["start"] == len(quote["text"])
                and _hex(proof["reader_page_sha256"])
                and hashes.setdefault(page, proof["reader_page_sha256"]) == proof["reader_page_sha256"],
                "Invalid second-reader locator",
            )
    require(not remaining, "Unknown quote reference")


def load(root: Path, base: dict) -> dict:
    spec, expected, path = register(root)
    validate_plan(base, spec)
    require(
        location(root, path.relative_to(root).as_posix()) == "file" and path.stat().st_size <= MAX_BYTES,
        "Missing or invalid supplement",
    )
    block = read_object(path)
    require(
        digest(block) == expected
        and block["plan_sha256"] == digest(spec)
        and block["version"] == VERSION
        and block["packages"] == PACKAGES
        and block["dpi"] == DPI
        and block["proofs"],
        "Supplement mismatch",
    )
    validate_content(base, spec, block)
    return block


def build(root: Path, python: Path, *, recheck: bool = False) -> dict:
    sources = catalog(root)
    base = load_snapshot(root, sources)
    spec, expected, path = register(root)
    state = location(root, path.relative_to(root).as_posix())
    if state == "file" and not recheck:
        return load(root, base)
    require(state in {"file", "missing"}, "Unsafe supplement path")
    block = assemble(base, spec, read_pages(root, base, spec, python))
    require(digest(block) == expected and block["proofs"], "Independent extraction changed")
    encoded = json.dumps(block, ensure_ascii=False, separators=(",", ":")).encode()
    require(len(encoded) <= MAX_BYTES, "Oversized supplement")
    check_sources(root, sources)
    require(
        register(root) == (spec, expected, path) and load_snapshot(root, sources) == base,
        "Archive changed during build",
    )
    if state == "missing":
        publish_snapshot(root, path, encoded)
    return load(root, base)
