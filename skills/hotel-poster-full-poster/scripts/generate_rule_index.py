#!/usr/bin/env python3
"""Generate a zero-paraphrase index from full-poster and atomic gate contracts."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from typing import Any


ATOMIC_SKILLS = (
    "hotel-poster-hero",
    "hotel-poster-package",
    "hotel-poster-public-area",
    "hotel-poster-zone1-narrative",
    "hotel-poster-zone2-facilities",
    "hotel-poster-rooms",
    "hotel-poster-notice",
)


def load(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def contract_paths(skills_root: pathlib.Path) -> list[pathlib.Path]:
    return [
        skills_root / "hotel-poster-full-poster" / "references" / "full-poster-contract.json",
        *(skills_root / name / "references" / "gate-contract.json" for name in ATOMIC_SKILLS),
    ]


def build(skills_root: pathlib.Path) -> tuple[dict[str, Any], list[str]]:
    errors: list[str] = []
    records: list[dict[str, Any]] = []
    ids: set[str] = set()
    for path in contract_paths(skills_root):
        if not path.is_file():
            errors.append(f"missing contract: {path}")
            continue
        contract = load(path)
        skill = contract.get("skill") or path.parents[1].name
        for rule in contract.get("rules", []):
            rule_id = str(rule.get("id", ""))
            if not rule_id:
                errors.append(f"rule without id: {path}")
                continue
            if rule_id in ids:
                errors.append(f"duplicate rule id: {rule_id}")
                continue
            ids.add(rule_id)
            records.append({
                "id": rule_id,
                "skill": skill,
                "level": rule.get("level"),
                "status": rule.get("status", "current"),
                "description": rule.get("description", ""),
                "checker": rule.get("checker", []),
                "supersedes": rule.get("supersedes", []),
                "source": str(path.resolve()),
            })
    by_id = {record["id"]: record for record in records}
    for record in records:
        supersedes = record["supersedes"]
        if isinstance(supersedes, str):
            supersedes = [supersedes]
            record["supersedes"] = supersedes
        for old_id in supersedes:
            if old_id not in by_id:
                errors.append(f"{record['id']} supersedes unknown rule: {old_id}")
            elif old_id == record["id"]:
                errors.append(f"{record['id']} cannot supersede itself")
    records.sort(key=lambda item: (item["skill"], item["id"]))
    return {
        "version": 1,
        "generated_from": [str(path.resolve()) for path in contract_paths(skills_root)],
        "semantics": "Descriptions are copied verbatim from contracts; this index is non-authoritative navigation metadata.",
        "rule_count": len(records),
        "rules": records,
    }, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skills-root", type=pathlib.Path, default=pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/skills"))
    parser.add_argument("--output", required=True, type=pathlib.Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    payload, errors = build(args.skills_root.expanduser().resolve())
    if errors:
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    rendered = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not args.output.is_file() or args.output.read_text(encoding="utf-8") != rendered:
            print(f"[FAIL] rule index is missing or stale: {args.output}", file=sys.stderr)
            return 2
        print(f"[PASS] rule index current: {payload['rule_count']} rules")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"[PASS] wrote {payload['rule_count']} rules to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
