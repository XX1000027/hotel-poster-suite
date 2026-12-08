#!/usr/bin/env python3
"""Execute owner-scoped regression commands and emit auditable evidence."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import time
from typing import Optional, Set


ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_MATRIX = ROOT / "references" / "regression-test-matrix.json"


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def command_file_hashes(argv: list[str]) -> list[dict]:
    evidence = []
    for token in argv:
        path = pathlib.Path(token).expanduser()
        if path.is_absolute() and path.is_file():
            evidence.append({"path": str(path.resolve()), "sha256": sha256(path.resolve())})
    return evidence


def execute_command(spec: dict, timeout_seconds: int) -> dict:
    argv = [str(value) for value in spec.get("argv", [])]
    if argv and argv[0] == "python3":
        argv[0] = sys.executable
    env = os.environ.copy()
    chrome = pathlib.Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    runtime = pathlib.Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
    if chrome.is_file():
        env.setdefault('CHROME_PATH', str(chrome))
    if (runtime / 'playwright').is_dir():
        env.setdefault('NODE_PATH', str(runtime))
        env.setdefault('POSTER_RENDER_DRIVER', 'playwright')
    started = time.time()
    result = {
        "id": str(spec.get("id", "")),
        "argv": argv,
        "runner_files": command_file_hashes(argv),
        "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    if not argv:
        result.update(status="missing", exit_code=None, duration_seconds=0, error="command argv is empty")
        return result
    try:
        completed = subprocess.run(
            argv,
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        result.update(
            status="failed",
            exit_code=None,
            duration_seconds=round(time.time() - started, 3),
            error=str(exc),
        )
        return result
    output = completed.stdout + completed.stderr
    proof_regex = str(spec.get("proof_regex", ""))
    match = re.search(proof_regex, output, flags=re.MULTILINE | re.DOTALL) if proof_regex else None
    minimum = int(spec.get("minimum_tests", 1))
    observed = None
    proof_ok = bool(match)
    if match and match.lastindex:
        observed = int(match.group(1))
        proof_ok = observed >= minimum
    status = "passed" if completed.returncode == 0 and proof_ok else "failed"
    result.update(
        status=status,
        exit_code=completed.returncode,
        duration_seconds=round(time.time() - started, 3),
        proof_regex=proof_regex,
        minimum_tests=minimum,
        observed_tests=observed,
        proof_matched=bool(match),
        stdout=completed.stdout[-12000:],
        stderr=completed.stderr[-12000:],
    )
    if completed.returncode == 0 and not proof_ok:
        result["error"] = "command exited 0 without sufficient execution proof"
    return result


def execute_matrix(matrix: dict, timeout_seconds: int, selected: Optional[Set[str]] = None) -> dict:
    owner_results = []
    for owner in matrix.get("owners", []):
        owner_id = str(owner.get("id", ""))
        if selected is not None and owner_id not in selected:
            continue
        contract = pathlib.Path(str(owner.get("contract", ""))).expanduser()
        commands = owner.get("commands")
        result = {
            "id": owner_id,
            "contract": str(contract),
            "contract_sha256": sha256(contract) if contract.is_file() else None,
            "commands": [],
        }
        if not contract.is_file():
            result.update(status="failed", error="owner contract is missing")
        elif not isinstance(commands, list) or not commands:
            result.update(status="missing", error="owner has no executable regression command")
        else:
            result["commands"] = [execute_command(command, timeout_seconds) for command in commands]
            result["status"] = "passed" if all(item["status"] == "passed" for item in result["commands"]) else "failed"
        owner_results.append(result)
    statuses = {item["id"]: item["status"] for item in owner_results}
    passed = sum(value == "passed" for value in statuses.values())
    failed = sum(value == "failed" for value in statuses.values())
    missing = sum(value == "missing" for value in statuses.values())
    return {
        "status": "passed" if owner_results and failed == 0 and missing == 0 else "failed",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "owners": owner_results,
        "summary": {"total": len(owner_results), "passed": passed, "failed": failed, "missing": missing},
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--matrix", type=pathlib.Path, default=DEFAULT_MATRIX)
    parser.add_argument("--report", type=pathlib.Path, required=True)
    parser.add_argument("--owner", action="append", default=[])
    parser.add_argument("--timeout-seconds", type=int, default=900)
    args = parser.parse_args()
    matrix_path = args.matrix.expanduser().resolve()
    if not matrix_path.is_file():
        print(f"[FAIL] matrix does not exist: {matrix_path}", file=sys.stderr)
        return 2
    matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    selected = set(args.owner) if args.owner else None
    known = {str(owner.get("id", "")) for owner in matrix.get("owners", [])}
    unknown = sorted((selected or set()) - known)
    if unknown:
        report = {"status": "failed", "error": f"unknown owners: {unknown}"}
    else:
        report = execute_matrix(matrix, args.timeout_seconds, selected)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if report.get("status") != "passed":
        print(f"[FAIL] regression matrix: {report.get('summary', report.get('error'))}")
        return 2
    print(f"[PASS] regression matrix: {report['summary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
