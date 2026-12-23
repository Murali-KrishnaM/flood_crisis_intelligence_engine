"""Extended policy retrieval, scan citations, dual-model checks and private offline review."""

from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from policy_service import PolicyService
from scripts import (
    policy_crosscheck,
    policy_generation,
    policy_panels,
    policy_second_review,
    policy_supplement,
)
from scripts.asset_schema import require
from scripts.policy_ollama import ModelError
from scripts.risk_profiles import read_object


def read_sheet(path: Path) -> dict:
    require(path.is_file() and path.stat().st_size <= 32768, "Invalid assessment sheet")
    return read_object(path)


def command(service: PolicyService, args) -> dict:
    if args.action == "build":
        policy_supplement.build(service.root, args.extractor_python, recheck=args.recheck)
    if args.action in {"status", "build"}:
        state = service.status()
        require(state["quality_state"] == "READY", "Check both snapshots")
        result = dict(state["quality_index"])
        if args.action == "status" and args.models:
            result["writer"] = policy_generation.identity()
            result["reviewer"] = policy_second_review.identity()
            require(result["writer"]["version"] == result["reviewer"]["version"], "Runtime changed")
        return result
    if args.action == "search":
        return service.discover(args.query)
    if args.action == "cite":
        return service.cite_extended(args.chunk_id)
    if args.action == "ask":
        return policy_crosscheck.ask(service, args.question)
    if args.action == "review":
        return policy_crosscheck.review(service, args.audit_id, args.question)
    if args.action == "packet":
        return policy_panels.export(service, args.audit_id, args.question)
    return policy_panels.compare(
        service, args.audit_id, args.question, read_sheet(args.first), read_sheet(args.second)
    )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    build = sub.add_parser("build")
    build.add_argument("--extractor-python", type=Path, default=Path(sys.executable))
    build.add_argument(
        "--recheck", action="store_true", help="Repeat both readings without overwriting a snapshot."
    )
    sub.add_parser("status").add_argument("--models", action="store_true")
    sub.add_parser("search").add_argument("query")
    sub.add_parser("cite").add_argument("chunk_id")
    sub.add_parser("ask").add_argument("question")
    for name in ["review", "packet", "compare"]:
        replay = sub.add_parser(name)
        replay.add_argument("audit_id")
        replay.add_argument("question")
        if name == "compare":
            replay.add_argument("first", type=Path)
            replay.add_argument("second", type=Path)
    args = parser.parse_args(argv)
    try:
        with closing(PolicyService(ROOT)) as service:
            result = command(service, args)
        print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
        return int(result.get("status") == "unavailable")
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RecursionError,
        OSError,
        sqlite3.Error,
        subprocess.SubprocessError,
        ModelError,
    ) as exc:
        if args.action in ("review", "packet", "compare"):
            message = "Check the receipt, exact question, sources and any required independent assessment sheets."
        elif args.action == "build":
            message = (
                "Check the base index, pinned PDF readers, English Windows OCR and reviewed manifest."
            )
        elif isinstance(exc, ModelError):
            message = "Check the local Ollama service and both pinned model identities."
        else:
            message = "Verify your input, registered originals and both local indexes."
        print(f"{args.action} failed. {message} See docs/policy_quality.md.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
