#!/usr/bin/env python3
"""Discover and validate machine gate contracts owned by atomic poster skills."""

from __future__ import annotations

import hashlib
import json
import pathlib
from typing import Any


ALLOWED_CHECKERS = {
    "preflight",
    "render-validator",
    "regression",
    "poster-validator",
    "module-validator",
    "asset-harness",
    "human-visual",
}
MACHINE_CHECKERS = ALLOWED_CHECKERS - {"human-visual"}
SUPPORTED_ASSERTS = {
    'html-hero-layout01', 'html-hero-title-count', 'html-hero-highlight-order', 'html-hero-layout02', 'html-hero-layout03', 'html-hero-layout04', 'html-hero-layout05', 'html-hero-layout06', 'html-hero-layout07', 'html-hero-layout08', 'package-a-room-fit', 'package-l-room-fit',
    "dom-count", "text-pattern", "attribute", "computed-style",
    "room-meta-order", "image-crop-budget", "hero-finished-bitmap-fit", "hero-ruled-overlay",
    "zone1-composition-recipe", "zone1-section-spacing", "zone1-module-section-binding",
    "zone1-structure-closed", "zone1-adjacent-layout-rhythm", "zone1-oriental-s1",
    "zone2-content-layout", "zone2-odd-feature", "zone2-item-semantics", "zone2-section-copy-ownership", "package-a-state", "package-oriental-style", "module-direct-children-closed",
    "notice-required-refund-tail", "oriental-panel-stroke", "oriental-notice-reference",
    "package-role-overflow",
    "package-carrier-width-alignment",
    "rooms-header-photo-align",
    "rooms-long-meta-layout",
    "rooms-name-fit",
    "rooms-computed-layout",
    "package-b-asset-fill",
    "package-price-semantics",
    "package-room-token-wrap",
    "package-multiline-breathing",
    "closed-layout-atom",
    "zone1-opener-spacing",
}


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def skill_root_from_asset(asset: pathlib.Path) -> pathlib.Path | None:
    asset = asset.expanduser().resolve()
    for parent in (asset.parent, *asset.parents):
        if parent.parent.name == "skills" and parent.name.startswith("hotel-poster-"):
            return parent
    return None


def requires_zone1_opener(plan: dict[str, Any]) -> bool:
    """Use the same opener owner for atomic Zone1 and bundled Public Area assets."""
    for module in plan.get("modules", []):
        if str(module.get("id", "")).startswith("zone1-"):
            return True
        root = skill_root_from_asset(pathlib.Path(str(module.get("asset", ""))))
        if root is not None and root.name == "hotel-poster-public-area":
            return True
    return False


def validate_contract(contract: dict[str, Any], path: pathlib.Path) -> list[str]:
    errors: list[str] = []
    version = contract.get("version")
    if version not in {1, 2}:
        errors.append(f"{path}: gate contract.version must be 1 or 2")
    if contract.get("skill") != path.parents[1].name:
        errors.append(f"{path}: gate contract.skill must match directory {path.parents[1].name!r}")
    rules = contract.get("rules")
    if not isinstance(rules, list) or not rules:
        return errors + [f"{path}: gate contract.rules must be a non-empty list"]
    ids: set[str] = set()
    for rule in rules:
        rule_id = str(rule.get("id", ""))
        if not rule_id or rule_id in ids:
            errors.append(f"{path}: rule id is missing or duplicated: {rule_id!r}")
        ids.add(rule_id)
        # Match render_rules(): retained, superseded rules are historical evidence,
        # and may move their old assertion into legacy_assert. Active replacement
        # rules remain subject to the checks below, as in the render phase.
        if rule.get("status") == "superseded":
            continue
        level = rule.get("level")
        if level not in {"hard", "visual"}:
            errors.append(f"{path}: {rule_id} level must be hard or visual")
        checkers = rule.get("checker")
        if not isinstance(checkers, list) or not checkers:
            errors.append(f"{path}: {rule_id} requires at least one checker")
            continue
        unknown = set(checkers) - ALLOWED_CHECKERS
        if unknown:
            errors.append(f"{path}: {rule_id} has unknown checkers {sorted(unknown)}")
        if level == "hard" and not (set(checkers) & MACHINE_CHECKERS):
            errors.append(f"{path}: {rule_id} is hard but has no machine checker")
        if version == 2 and "regression" in checkers:
            cases = rule.get("regression_cases")
            if not isinstance(cases, list) or not cases or not all(isinstance(case, str) and case.strip() for case in cases):
                errors.append(f"{path}: {rule_id} declares regression but has no registered regression_cases")
        assertion = rule.get("assert")
        if "render-validator" in checkers:
            if not isinstance(assertion, dict) or assertion.get("type") not in SUPPORTED_ASSERTS:
                errors.append(f"{path}: {rule_id} render-validator rule requires a supported assert block")
            elif not assertion.get("selector"):
                errors.append(f"{path}: {rule_id} assert.selector is required")
    return errors


def discover(plan: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    roots: dict[str, pathlib.Path] = {}
    for module in plan.get("modules", []):
        asset = pathlib.Path(str(module.get("asset", ""))).expanduser()
        root = skill_root_from_asset(asset)
        if root is None:
            errors.append(f"{module.get('id', 'unknown')}: cannot infer hotel-poster skill from asset {asset}")
            continue
        roots[root.name] = root
    discovered: list[dict[str, Any]] = []
    all_rule_ids: set[str] = set()
    for skill_name, root in sorted(roots.items()):
        path = root / "references" / "gate-contract.json"
        if not path.is_file():
            errors.append(f"{skill_name}: required machine gate contract is missing: {path}")
            continue
        try:
            contract = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{skill_name}: cannot read gate contract: {exc}")
            continue
        errors.extend(validate_contract(contract, path))
        rule_ids = [str(rule.get("id", "")) for rule in contract.get("rules", [])]
        duplicates = sorted(set(rule_ids) & all_rule_ids)
        if duplicates:
            errors.append(f"{skill_name}: gate rule ids duplicate another selected skill: {duplicates}")
        all_rule_ids.update(rule_ids)
        discovered.append({
            "skill": skill_name,
            "path": str(path.resolve()),
            "sha256": sha256(path),
            "contract": contract,
        })
    return discovered, errors


def coverage(discovered: list[dict[str, Any]]) -> dict[str, Any]:
    skills = []
    total_hard = 0
    total_machine = 0
    total_visual = 0
    for item in discovered:
        rules = [rule for rule in item["contract"].get("rules", []) if rule.get("status") != "superseded"]
        hard = [rule for rule in rules if rule.get("level") == "hard"]
        machine = [rule for rule in hard if set(rule.get("checker", [])) & MACHINE_CHECKERS]
        visual = [rule for rule in rules if rule.get("level") == "visual"]
        total_hard += len(hard)
        total_machine += len(machine)
        total_visual += len(visual)
        skills.append({
            "skill": item["skill"],
            "hard_rules": len(hard),
            "machine_checked": len(machine),
            "visual_rules": len(visual),
            "status": "covered" if len(hard) == len(machine) else "uncovered",
            "rule_ids": [rule.get("id") for rule in rules],
        })
    return {
        "status": "covered" if total_hard == total_machine else "uncovered",
        "hard_rules": total_hard,
        "machine_checked": total_machine,
        "visual_rules": total_visual,
        "skills": skills,
    }


def frozen_entries(discovered: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "skill": item["skill"],
            "path": item["path"],
            "sha256": item["sha256"],
            "rule_ids": [rule.get("id") for rule in item["contract"].get("rules", [])],
        }
        for item in discovered
    ]


def render_rules(entries: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    rules: list[dict[str, Any]] = []
    errors: list[str] = []
    for entry in entries:
        path = pathlib.Path(str(entry.get("path", ""))).expanduser().resolve()
        if not path.is_file():
            errors.append(f"frozen skill gate contract is missing: {path}")
            continue
        if sha256(path) != entry.get("sha256"):
            errors.append(f"skill gate contract changed after freeze: {path}")
            continue
        contract = json.loads(path.read_text(encoding="utf-8"))
        for rule in contract.get("rules", []):
            # Historical rules remain in the frozen contract for traceability, not execution.
            if rule.get("status") == "superseded":
                continue
            if "render-validator" in rule.get("checker", []):
                rules.append({"skill": entry.get("skill"), **rule})
    return rules, errors
