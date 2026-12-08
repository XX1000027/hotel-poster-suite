#!/usr/bin/env python3
"""Audit a poster rule across documentation, validators, regressions, and assets."""

from __future__ import annotations

import argparse
import glob
import json
import pathlib
import subprocess
import sys
from typing import Any


def read_text(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


def resolve_path(skill_root: pathlib.Path, value: str) -> pathlib.Path:
    path = pathlib.Path(value).expanduser()
    return path.resolve() if path.is_absolute() else (skill_root / path).resolve()


def check_tokens(
    skill_root: pathlib.Path,
    entries: list[dict[str, Any]],
    surface: str,
    rule_id: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    checks: list[dict[str, Any]] = []
    errors: list[str] = []
    if not isinstance(entries, list):
        return [], [f"{rule_id}: {surface} trace must be a list"]
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str) or not entry["path"].strip():
            errors.append(f"{rule_id}: {surface} entry requires a non-empty path")
            continue
        path = resolve_path(skill_root, str(entry.get("path", "")))
        tokens = entry.get("contains", [])
        if not isinstance(tokens, list) or any(not isinstance(token, str) or not token for token in tokens):
            errors.append(f"{rule_id}: {surface} contains must be a list of non-empty strings")
            continue
        if not path.is_file():
            errors.append(f"{rule_id}: {surface} file missing: {path}")
            continue
        text = read_text(path)
        missing = [str(token) for token in tokens if str(token) not in text]
        if missing:
            errors.append(f"{rule_id}: {surface} {path} missing tokens: {missing}")
        else:
            check = {"surface": surface, "path": str(path), "status": "passed",
                     "verification": "text-anchors" if tokens else "file-exists"}
            if entry.get("kind"):
                check["kind"] = str(entry["kind"])
            checks.append(check)
    return checks, errors


def audit_rule(
    skill_root: pathlib.Path,
    rule: dict[str, Any],
    module_validator: pathlib.Path,
) -> tuple[list[dict[str, Any]], list[str]]:
    rule_id = str(rule.get("id", "unknown"))
    trace = rule.get("consistency")
    if not isinstance(trace, dict):
        return [], [f"{rule_id}: consistency trace is missing"]
    checks: list[dict[str, Any]] = []
    errors: list[str] = []

    for surface in ("documentation", "validator"):
        surface_checks, surface_errors = check_tokens(
            skill_root, trace.get(surface, []), surface, rule_id
        )
        checks.extend(surface_checks)
        errors.extend(surface_errors)

    declared_checkers = set(rule.get("checker", []))
    validator_entries = trace.get("validator", [])
    traced_validator_kinds = {str(entry.get("kind", "")) for entry in validator_entries
                              if isinstance(entry, dict)} if isinstance(validator_entries, list) else set()
    for checker in ("module-validator", "render-validator"):
        if checker in declared_checkers and checker not in traced_validator_kinds:
            errors.append(f"{rule_id}: checker {checker} is declared but has no matching consistency validator trace")
        if checker in traced_validator_kinds and checker not in declared_checkers:
            errors.append(f"{rule_id}: consistency traces {checker} but rule.checker does not declare it")
    if "render-validator" in declared_checkers and not isinstance(rule.get("assert"), dict):
        errors.append(f"{rule_id}: render-validator requires an executable assert block")

    regression = trace.get("regression")
    if isinstance(regression, dict):
        path = resolve_path(skill_root, str(regression.get("path", "")))
        if not path.is_file():
            errors.append(f"{rule_id}: regression file missing: {path}")
        else:
            text = read_text(path)
            declared = [str(case) for case in rule.get("regression_cases", [])]
            required = [str(case) for case in regression.get("cases", declared)]
            missing = [case for case in required if case not in text]
            if missing:
                errors.append(f"{rule_id}: regression cases not found in {path}: {missing}")
            elif not any("pass" in case for case in required) or not any("fail" in case for case in required):
                errors.append(f"{rule_id}: regression trace must include both pass and fail cases")
            else:
                checks.append({"surface": "regression", "path": str(path), "status": "passed",
                               "verification": "case-registration-only"})

    assets = trace.get("assets")
    if isinstance(assets, list):
        if not assets:
            errors.append(f"{rule_id}: asset list must not be empty")
        asset_checks, asset_errors = check_tokens(skill_root, assets, "asset", rule_id)
        checks.extend(asset_checks)
        errors.extend(asset_errors)
    elif isinstance(assets, dict):
        if any(not isinstance(assets.get(key), str) or not assets[key].strip() for key in ("glob", "module")):
            return checks, errors + [f"{rule_id}: asset glob trace requires non-empty glob and module"]
        pattern = str((skill_root / str(assets.get("glob", ""))).resolve())
        paths = [pathlib.Path(value) for value in sorted(glob.glob(pattern, recursive=True))
                 if pathlib.Path(value).is_file()]
        if not paths:
            errors.append(f"{rule_id}: asset glob matched no files: {assets.get('glob')}")
        module = str(assets.get("module", ""))
        for path in paths:
            module_path = resolve_path(skill_root, module)
            command = [sys.executable, str(module_path if module_path.is_file() else module_validator), module, str(path)]
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode != 0:
                detail = (result.stdout + result.stderr).strip()
                errors.append(f"{rule_id}: asset failed {module} validator: {path}: {detail}")
            else:
                checks.append({"surface": "asset", "path": str(path), "status": "passed",
                               "verification": "module-validator"})
    elif "assets" in trace:
        errors.append(f"{rule_id}: assets must be a path list or a glob/module object")
    return checks, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill", required=True, type=pathlib.Path)
    parser.add_argument("--rule", action="append", default=[])
    parser.add_argument(
        "--module-validator",
        type=pathlib.Path,
        default=pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py"),
    )
    parser.add_argument("--report", required=True, type=pathlib.Path)
    args = parser.parse_args()

    skill_root = args.skill.expanduser().resolve()
    gate_contract = skill_root / "references" / "gate-contract.json"
    full_poster_contract = skill_root / "references" / "full-poster-contract.json"
    contract_path = gate_contract if gate_contract.is_file() else full_poster_contract
    errors: list[str] = []
    checks: list[dict[str, Any]] = []
    if not contract_path.is_file():
        errors.append(f"skill contract missing: expected {gate_contract} or {full_poster_contract}")
        contract: dict[str, Any] = {}
    else:
        contract = json.loads(read_text(contract_path))

    rules = contract.get("rules", [])
    by_id = {str(rule.get("id")): rule for rule in rules}
    selected = args.rule or list(contract.get("consistency_audit", {}).get("required_rule_ids", []))
    if not selected:
        errors.append("no consistency rules selected; use --rule or consistency_audit.required_rule_ids")
    for rule_id in selected:
        rule = by_id.get(str(rule_id))
        if rule is None:
            errors.append(f"unknown consistency rule id: {rule_id}")
            continue
        rule_checks, rule_errors = audit_rule(skill_root, rule, args.module_validator.resolve())
        checks.extend(rule_checks)
        errors.extend(rule_errors)

    report = {
        "status": "passed" if not errors else "failed",
        "skill": str(skill_root),
        "contract": str(contract_path),
        "rules": selected,
        "checks": checks,
        "errors": errors,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if errors:
        for error in errors:
            print(f"[FAIL] {error}")
        return 2
    print(f"[PASS] consistency audit: {len(selected)} rule(s), {len(checks)} checks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
