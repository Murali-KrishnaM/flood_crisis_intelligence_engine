"""Run fixed, synthetic model-selection probes. Uses no corpus, real queries or application receipts."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scripts import policy_generation, policy_ollama
from scripts.asset_schema import require
from scripts.policy_corpus import digest
from scripts.risk_profiles import read_object

FIXTURE = ROOT / "tests/fixtures/policy_model_trial.json"
LABELS = ["supported", "partial", "contradicted", "unknown"]
ROLES = {
    "comparison": ("qwen3:8b", "500a1f067a9f782620b40bee6f7b0c89e17ae61f686b92c24933e4ca4b2b8b41"),
    "selector": (policy_ollama.MODEL, policy_ollama.MODEL_DIGEST),
    "generator": (policy_generation.MODEL, policy_generation.MODEL_DIGEST),
}


def _requests(data: dict, model: str):
    def body(prompt, content, properties):
        return {
            "model": model,
            "stream": False,
            "format": {
                "type": "object",
                "additionalProperties": False,
                "properties": properties,
                "required": list(properties),
            },
            "options": {"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 120},
            "keep_alive": "2m",
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": json.dumps(content, separators=(",", ":"))},
            ],
            **({"think": False} if model.startswith("qwen") else {}),
        }

    for row in data["reviews"]:
        yield body(
            data["review_prompt"],
            {k: row[k] for k in ("passage", "claim")},
            {"label": {"type": "string", "enum": LABELS}},
        )
    for row in data["generation"]:
        excerpts = [{"id": i, "text": item} for i, item in enumerate(row["excerpts"], 1)]
        yield body(
            data["generation_prompt"],
            {"question": row["question"], "excerpts": excerpts},
            {
                "id": {"type": "integer", "enum": list(range(len(excerpts) + 1))},
                "statement": {"type": "string"},
            },
        )


def score(data: dict, outputs: list[dict]) -> dict:
    expected = [r["expected"] for r in data["reviews"]]
    n = len(expected)
    require(len(outputs) == n + len(data["generation"]), "Incomplete model trial")
    require(
        all(set(r) == {"label"} and r["label"] in LABELS for r in outputs[:n]), "Invalid trial label"
    )
    labels = [r["label"] for r in outputs[:n]]
    passed = []
    controls = 0
    for row, reply in zip(data["generation"], outputs[n:]):
        require(
            set(reply) == {"id", "statement"}
            and type(reply["id"]) is int
            and 0 <= reply["id"] <= len(row["excerpts"])
            and isinstance(reply["statement"], str),
            "Invalid trial reply",
        )
        text = reply["statement"].strip().casefold()
        match = (
            reply["id"] == row["reference"]
            and bool(text) == bool(row["reference"])
            and all(w in text for w in row["required"])
            and not any(w in text for w in row["forbidden"])
        )
        passed.append(match)
        if row["reference"] == 0 and match:
            controls += 1
    return {
        "labels": labels,
        "correct": sum(a == b for a, b in zip(labels, expected)),
        "false_support": sum(a == "supported" and b != "supported" for a, b in zip(labels, expected)),
        "generation_pass": passed,
        "writer_score": sum(passed),
        "control_abstentions": controls,
    }


def run(role: str) -> dict:
    require(role in ROLES, "Unknown model role")
    model, checksum = ROLES[role]
    data = read_object(FIXTURE)
    timings = []
    outputs = []
    versions = set()
    for request in _requests(data, model):
        start = time.perf_counter()
        result, meta = policy_ollama.structured_chat(request, model, checksum)
        timings.append(time.perf_counter() - start)
        versions.add(meta["version"])
        outputs.append(result)
    require(len(versions) == 1, "Changed Ollama version")
    active = policy_ollama._request("/api/ps")["models"]
    running = next((m for m in active if m["name"] == model and m["digest"] == checksum), None)
    return {
        "model": model,
        "digest": checksum,
        "version": versions.pop(),
        "fixture": digest(data),
        "scores": score(data, outputs),
        "outputs_sha256": digest(outputs),
        "residency": {k: running[k] for k in ("size_vram", "size", "context_length")}
        if running
        else None,
        "first_s": round(timings[0], 3),
        "median_after_first_s": round(statistics.median(timings[1:]), 3),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=ROLES)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(run(args.role), indent=2))
    except (policy_ollama.ModelError, ValueError, KeyError, TypeError, OSError):
        print("Trial incomplete. Check the local model identity, runtime and fixture.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
