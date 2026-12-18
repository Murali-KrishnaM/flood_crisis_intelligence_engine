"""Build and query local policy evidence without sending documents to a service."""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scripts.policy_corpus import build, cache_path, catalog, extract_pdf, load_snapshot
from scripts.policy_evaluation import CHALLENGE, benchmark, check_citations
from scripts.policy_search import SearchIndex
from scripts.risk_profiles import read_object, sha256


def matches_reference(result: dict, path: Path) -> bool:
    """Compare the measured results with the fixed local experiment, including its inputs."""
    record = read_object(ROOT / "docs/policy-evaluation.json")
    return (
        sha256(ROOT / "manifests/policy.json") == record["policy_manifest_sha256"]
        and sha256(path) == record["page_snapshot_sha256"]
        and result == record["final"]
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("build")
    prepare.add_argument(
        "--extractor-python",
        type=Path,
        default=Path(sys.executable),
        help="Local interpreter with pypdfium2 5.13.0. Used only during extraction.",
    )
    commands.add_parser("evaluate").add_argument(
        "--check",
        action="store_true",
        help="Require the input hashes and results in docs/policy-evaluation.json.",
    )
    commands.add_parser("status")
    commands.add_parser("search").add_argument("query")
    commands.add_parser("cite").add_argument("chunk_id")
    args = parser.parse_args(argv)
    try:
        sources = catalog(ROOT)
        if args.command == "build":
            build(ROOT, sources, partial(extract_pdf, args.extractor_python))
        snapshot = load_snapshot(ROOT, sources)
        with closing(SearchIndex(snapshot)) as index:
            result = index.summary.copy()
            if args.command == "evaluate":
                result["citations_checked"] = check_citations(index, snapshot)
                result["evaluation"] = benchmark(index.search)
                result["challenge"] = benchmark(index.search, CHALLENGE)
            elif args.command == "search":
                result["hits"] = index.search(args.query)
                result["status"] = "matched" if result["hits"] else "insufficient_evidence"
            elif args.command == "cite":
                result["hit"] = index.resolve(args.chunk_id)
                if result["hit"] is None:
                    print("Unknown citation in the current policy snapshot.", file=sys.stderr)
                    return 1
            print(json.dumps(result, indent=2, allow_nan=False))
            if (
                args.command == "evaluate"
                and args.check
                and not matches_reference(result, cache_path(ROOT, sources))
            ):
                print(
                    "Policy inputs or retrieval results changed. Review docs/policy-evaluation.json.",
                    file=sys.stderr,
                )
                return 1
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ) as exc:
        print(
            f"Policy index unavailable ({type(exc).__name__}). Verify the five registered PDFs, "
            "local PDF reader and index using docs/policy_rag.md.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
