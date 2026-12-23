"""Run dashboard, policy, live model or full regression checks under a local socket guard."""

from __future__ import annotations

import argparse
import ipaddress
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NetworkGuard:
    """Keep failed attempts visible even if the application handles a connection error."""

    def __init__(self):
        self.blocked: list[str] = []

    def __call__(self, event: str, args: tuple) -> None:
        if event in {
            "socket.getaddrinfo",
            "socket.gethostbyname",
            "socket.gethostbyaddr",
            "socket.getnameinfo",
        }:
            address = args[0]
        elif event in {"socket.bind", "socket.connect", "socket.sendto", "socket.sendmsg"}:
            address = args[1]
        else:
            return
        host = address[0] if isinstance(address, tuple) else address
        if host in {"localhost", b"localhost"}:
            return
        try:
            local = ipaddress.ip_address(host).is_loopback
        except ValueError:
            local = False
        if not local:
            self.blocked.append(event)
            raise PermissionError("Only loopback sockets are allowed during offline acceptance")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--scope",
        choices=["dashboard", "policy", "answers", "explanations", "quality", "crosscheck", "full"],
        default="dashboard",
    )
    args = parser.parse_args(argv)
    guard = NetworkGuard()
    sys.addaudithook(guard)
    sys.path.insert(0, str(ROOT))
    os.environ.pop("CIE_TRIGGER_PROFILE", None)
    os.environ.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PROJ_NETWORK="OFF", PIP_NO_INDEX="1")
    from scripts import assets

    status = assets.main(["verify", "--scope", "full" if args.scope == "full" else "dashboard"])
    if status:
        return status
    enhanced = args.scope in {"quality", "crosscheck"}
    policy_scope = enhanced or args.scope in {"policy", "answers", "explanations"}
    if policy_scope:
        from scripts import policy_index

        if policy_index.main(["evaluate", "--check"]):
            return 1
    if enhanced:
        from scripts import policy_quality_eval

        options = ["--live", "--check"] if args.scope == "crosscheck" else ["--check"]
        if policy_quality_eval.main(options):
            return 1
    if args.scope == "answers":
        from scripts import policy_answer_eval

        if policy_answer_eval.main(["--check"]):
            return 1
    if args.scope == "explanations":
        from scripts import policy_explanation_eval

        if policy_explanation_eval.main(["--check"]):
            return 1
    import pytest

    targets = (
        ["tests"]
        if args.scope == "full"
        else ["tests/test_dashboard.py", "tests/test_dashboard_profiles.py", "tests/test_offline.py"]
    )
    if policy_scope:
        targets += ["tests/test_policy_search.py", "tests/test_policy_service.py"]
    if enhanced:
        targets += [
            "tests/test_policy_supplement.py",
            "tests/test_policy_discovery.py",
            "tests/test_policy_crosscheck.py",
            "tests/test_policy_quality_eval.py",
        ]
    if args.scope in {"answers", "explanations", "crosscheck"}:
        targets += [
            "tests/test_policy_answers.py",
            "tests/test_policy_claims.py",
            "tests/test_policy_ollama.py",
            "tests/test_policy_answer_eval.py",
        ]
    if args.scope in {"explanations", "crosscheck"}:
        targets += [
            "tests/test_explanation_checks.py",
            "tests/test_policy_generation.py",
            "tests/test_policy_explain.py",
            "tests/test_policy_explanation_eval.py",
            "tests/test_policy_model_trial.py",
        ]
    result = pytest.main(["-q", "-W", "error", "--tb=short", *(str(ROOT / t) for t in targets)])
    print(f"Blocked non-loopback Python socket attempts: {len(guard.blocked)}")
    if guard.blocked:
        print("Disallowed events: " + ", ".join(sorted(set(guard.blocked))), file=sys.stderr)
        return 1
    return int(result)


if __name__ == "__main__":
    raise SystemExit(main())
