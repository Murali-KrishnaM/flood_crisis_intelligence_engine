"""Check preserved Git objects, offline installation media or the installed Windows runtime."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import platform
import re
import subprocess
import sys
import sysconfig
from importlib import metadata
from pathlib import Path

if __package__:
    from .asset_schema import require
    from .risk_profiles import read_object, sha256
else:
    from asset_schema import require
    from risk_profiles import read_object, sha256

ROOT = Path(__file__).resolve().parents[1]
LOCK = "requirements-win-py310.lock"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def baseline(root: Path, *, manifest_root: Path | None = None) -> dict:
    """Use only locally present Git objects. Worktree source edits must not change this result."""
    folder = manifest_root or root
    record = read_object(folder / "manifests/baseline.json")
    old = read_object(folder / "docs/baseline-03515bd.json")
    commit = old["head"]
    require(
        commit == record["commit"] and re.fullmatch("[a-f0-9]{40}", commit), "Baseline commit mismatch"
    )

    def git(*args, data=None):
        return subprocess.run(
            ["git", "--no-replace-objects", *args],
            cwd=root,
            input=data,
            capture_output=True,
            check=True,
            env=dict(os.environ, GIT_NO_LAZY_FETCH="1"),
        ).stdout

    issues = []
    if git("rev-parse", commit + "^{tree}").decode().strip() != record["tree"]:
        issues.append("changed Git tree")
    blobs = {}
    for line in git("ls-tree", "-rz", commit).split(b"\0"):
        if line:
            fields, name = line.decode("utf-8").split("\t", 1)
            mode, kind, oid = fields.split()
            require(kind == "blob", "Unsupported Git object")
            blobs[name] = mode, oid
    for name in record["blobs"].keys() - blobs.keys():
        issues.append(f"missing Git path {name}")
    request = "".join(f"{oid}\n" for mode, oid in blobs.values()).encode("ascii")
    stream = io.BytesIO(git("cat-file", "--batch", data=request))
    checkout_matches = crlf = 0
    sources = old["baseline_sources"]
    require(len(sources) == 32 and sources.keys() <= blobs.keys(), "Incomplete historical source list")
    for name, (mode, oid) in blobs.items():
        actual, kind, size = stream.readline().decode().split()
        data = stream.read(int(size))
        require(
            actual == oid and kind == "blob" and stream.read(1) == b"\n", "Unexpected Git batch output"
        )
        info = {"mode": mode, "git_blob": oid, "bytes": len(data), "sha256": digest(data)}
        if info != record["blobs"].get(name):
            issues.append(f"Git blob mismatch {name}")
        if name in sources:
            prior = sources[name]
            for index, content in enumerate((data, data.replace(b"\n", b"\r\n"))):
                if digest(content) == prior["sha256"] and len(content) == prior["bytes"]:
                    checkout_matches += 1
                    crlf += index
                    break
            else:
                issues.append(f"workstation source mismatch {name}")
    return {
        "commit": commit,
        "git_blobs": len(blobs),
        "source_checkout_matches": checkout_matches,
        "checkout_crlf": crlf,
        "issues": issues,
    }


def specification(root: Path) -> tuple[dict, dict]:
    env = read_object(root / "manifests/environment.json")
    source = (root / "requirements.txt").read_bytes().replace(b"\r\n", b"\n")
    require(
        env["version"] == 1
        and env["requirements_lf_sha256"] == digest(source)
        and env["lock_sha256"] == sha256(root / LOCK),
        "Dependency record mismatch",
    )
    packages = {}
    hashes = set()
    for line in (root / LOCK).read_text(encoding="ascii").splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([a-z0-9-]+)==([^\s]+) --hash=sha256:([a-f0-9]{64})", line)
        require(match is not None, "Expected a single hashed wheel per package")
        name, version, checksum = match.groups()
        require(name not in packages, "Duplicate package")
        packages[name] = version
        hashes.add(checksum)
    require(
        len(packages) == len(hashes) == len(env["wheels"]) and hashes == set(env["wheels"].values()),
        "Wheel set differs from dependency lock",
    )
    return env, packages


def environment(root: Path) -> dict:
    env, packages = specification(root)
    actual = {
        "implementation": platform.python_implementation(),
        "python": platform.python_version(),
        "platform": sysconfig.get_platform(),
    }
    issues = [f"expected {key} {env[key]}" for key, value in actual.items() if value != env[key]]
    if sys.prefix == sys.base_prefix:
        issues.append("activate an isolated virtual environment")
    for name, expected in {**packages, **env["bootstrap"]}.items():
        try:
            if metadata.version(name) != expected:
                issues.append(f"expected {name}=={expected}")
        except metadata.PackageNotFoundError:
            issues.append(f"missing {name}")
    return dict(**actual, packages=len(packages), bootstrap=len(env["bootstrap"]), issues=issues)


def wheel_issues(folder: Path, expected: dict) -> list[str]:
    issues = []
    for name, checksum in expected.items():
        require(Path(name).name == name and name.endswith(".whl"), "Unsafe wheel filename")
        file = folder / name
        if not file.is_file():
            issues.append(f"missing {name}")
        elif sha256(file) != checksum:
            issues.append(f"corrupt {name}")
    if any(p.name not in expected for p in folder.glob("*.whl")):
        issues.append("unexpected wheels in the offline directory")
    return issues


def browser_issues(folder: Path, browser: dict) -> list[str]:
    base = folder / browser["directory"]
    if not (base / browser["executable"]).is_file():
        return ["missing Chromium headless shell revision " + browser["revision"]]
    tree = hashlib.sha256()
    files = sorted((p.relative_to(base).as_posix(), p) for p in base.rglob("*") if p.is_file())
    for name, path in files:
        tree.update(f"{sha256(path)}  {name}\n".encode())
    if len(files) != browser["files"] or tree.hexdigest() != browser["tree_sha256"]:
        return ["corrupt or changed Chromium headless shell tree"]
    return []


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("baseline")
    commands.add_parser("environment")
    media = commands.add_parser("media")
    media.add_argument("--wheels", type=Path, required=True)
    media.add_argument("--browsers", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "baseline":
            result = baseline(ROOT)
        elif args.command == "environment":
            result = environment(ROOT)
        else:
            env, _ = specification(ROOT)
            errors = wheel_issues(args.wheels, env["wheels"]) + browser_issues(
                args.browsers, env["browser"]
            )
            result = {
                "wheels": len(env["wheels"]),
                "browser_revision": env["browser"]["revision"],
                "issues": errors,
            }
        print(json.dumps(dict(command=args.command, **result)))
        if result["issues"]:
            print(
                "See docs/reproducibility.md for the expected history, media and environment.",
                file=sys.stderr,
            )
            return 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(
            f"Cannot check {args.command} ({type(exc).__name__}). Check file access, local Git history "
            "and the reviewed inventory in docs/reproducibility.md.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
