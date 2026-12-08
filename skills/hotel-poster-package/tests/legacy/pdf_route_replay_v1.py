#!/usr/bin/env python3
"""Superseded v1 PDF route replay retained for historical inspection only."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = pathlib.Path(__file__).with_name("pdf-route-golden-cases.json")
HARNESS = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/scripts/poster_asset_harness.py"


def load_harness():
    harness_dir = str(HARNESS.parent)
    if harness_dir not in sys.path:
        sys.path.insert(0, harness_dir)
    spec = importlib.util.spec_from_file_location("package_pdf_route_harness", HARNESS)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def extract_pdf_text(pdf: pathlib.Path) -> str:
    result = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "pdftotext failed")
    return result.stdout


def facts_from_pdf(text: str) -> dict[str, Any]:
    # A SKU is valid only when its row has both a price and a room field.
    rows = re.findall(
        r"套餐sku\s+\d+.*?(?=\n套餐sku\s+\d+|\n共同权益|\Z)",
        text,
        flags=re.S,
    )
    valid_rows = [row for row in rows if re.search(r"价格：.*?\d+\s*晚", row, flags=re.S)]
    if not valid_rows:
        raise ValueError("no valid package SKU rows extracted")
    price_counts = [len(re.findall(r"\d+\s*晚", row)) for row in valid_rows]
    room_counts = []
    for row in valid_rows:
        room_line = re.search(r"房型：\s*([^\n]+)", row, flags=re.S)
        if not room_line:
            room_line = re.search(r"门\s+(.*?)\s*(?:店名称|价格：)", row, flags=re.S)
        if not room_line:
            raise ValueError("valid SKU row has no room line")
        # Legacy v1 replay counts visible room options. V2 no longer uses this
        # count to choose a layout; it records one relationship group with an
        # explicit rooms[] list and price_refs instead.
        room_options = [value.strip() for value in re.split(r"[、/，,]+", room_line.group(1).strip()) if value.strip()]
        room_counts.append(len(room_options))
    benefits = re.search(r"共同权益or单店权益\s*(.*?)(?=使用政策)", text, flags=re.S)
    rules = re.search(r"使用政策\s*(.*?)(?=门店信息|\Z)", text, flags=re.S)
    return {
        "sku_count": len(valid_rows),
        "prices_per_sku": price_counts,
        "room_groups_per_sku": room_counts,
        "has_tier_or_category": bool(re.search(r"(?:tier|类别|档位)\s*[:：]", " ".join(valid_rows), flags=re.I)),
        "price_descriptions_present": bool(re.search(r"价格：[^\n]*(?:（|\()[^\n]*(?:含|赠|包含)", " ".join(valid_rows))),
        "shared_benefits": bool(benefits and benefits.group(1).strip()),
        "shared_rules": bool(rules and rules.group(1).strip()),
    }


def main() -> int:
    harness = load_harness()
    suite = json.loads(CASES.read_text(encoding="utf-8"))
    failures: list[str] = []
    cases_run = 0
    for case in suite["cases"]:
        cases_run += 1
        pdf = pathlib.Path(case["source_pdf"]).expanduser()
        if not pdf.is_file():
            failures.append(f"{case['id']}: source PDF missing: {pdf}")
            continue
        text = extract_pdf_text(pdf)
        actual_facts = facts_from_pdf(text)
        expected = case["expected"]
        for key in ("sku_count", "prices_per_sku", "room_groups_per_sku", "has_tier_or_category", "price_descriptions_present", "shared_benefits", "shared_rules"):
            if actual_facts[key] != expected[key]:
                failures.append(f"{case['id']}: {key} expected {expected[key]!r}, got {actual_facts[key]!r}")
        actual_candidates = sorted(harness.derive_package_candidates(expected["binding"], actual_facts))
        if actual_candidates != sorted(expected["eligible_layouts"]):
            failures.append(f"{case['id']}: candidates expected {expected['eligible_layouts']}, got {actual_candidates}")
        report = {
            "source_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "extracted_facts": actual_facts,
            "expected_facts": {key: expected[key] for key in actual_facts},
            "candidate_layouts": actual_candidates,
            "selected_layout": expected["selected_layout"],
        }
        case["last_run"] = report

    output = pathlib.Path(sys.argv[1]).expanduser() if len(sys.argv) > 1 else pathlib.Path.home() / "Downloads/package-pdf-route-replay-report.json"
    result = {"status": "passed" if not failures else "failed", "cases_run": cases_run, "failures": failures, "cases": suite["cases"]}
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "cases_run": cases_run, "failures": failures, "report": str(output)}, ensure_ascii=False, indent=2))
    return 0 if not failures else 2


if __name__ == "__main__":
    raise SystemExit(main())
