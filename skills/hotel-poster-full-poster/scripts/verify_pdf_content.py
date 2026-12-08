#!/usr/bin/env python3
"""Create fail-closed PDF text and visual evidence for poster content contracts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text).replace("•", "·").replace("⸺", "——")


def run(command: list[str]) -> str:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(f"{' '.join(command)} failed: {result.stderr.strip()}")
    return result.stdout


def collect_claims(contract: dict) -> list[dict]:
    claims = contract.get("pdf_claims")
    if not isinstance(claims, list) or not claims:
        raise ValueError("content contract must contain a non-empty pdf_claims list")
    result = []
    for index, claim in enumerate(claims):
        if not isinstance(claim, dict):
            raise ValueError(f"pdf_claims[{index}] must be an object")
        text = str(claim.get("text", "")).strip()
        page = claim.get("page")
        bbox = claim.get("bbox")
        if not text or not isinstance(page, int) or page < 1:
            raise ValueError(f"pdf_claims[{index}] requires exact text and a positive page")
        if not isinstance(bbox, list) or len(bbox) != 4 or not all(isinstance(x, (int, float)) for x in bbox):
            raise ValueError(f"pdf_claims[{index}] requires bbox [x0,y0,x1,y1]")
        result.append({"id": claim.get("id", f"claim-{index + 1}"), "text": text, "page": page, "bbox": bbox})
    return result


def evidence_binding_errors(report: dict, pdf: Path, contract: dict) -> list[str]:
    """Bind reusable source evidence to bytes and claims, not project locations.

    Effective user revisions remain protected by the harness's separate whole
    content-contract freeze. Existing reports already contain the proven claims;
    no new report format or manually refreshed hash is required.
    """
    errors = []
    if not pdf.is_file():
        errors.append(f"PDF source does not exist: {pdf}")
    elif report.get("source_pdf_sha256") != sha256(pdf):
        errors.append("PDF source content changed; rerun verify_pdf_content.py")
    try:
        expected = collect_claims(contract)
        proven = collect_claims({"pdf_claims": report.get("claims")})
        if expected != proven:
            errors.append("PDF claims changed; rerun verify_pdf_content.py")
        for claim in report["claims"]:
            if not all(claim.get(key) is True for key in
                       ("layout_match", "raw_match", "rendered_page_exists")):
                errors.append("PDF evidence contains an unproven claim; rerun verify_pdf_content.py")
                break
    except (ValueError, TypeError, KeyError) as exc:
        errors.append(f"PDF claim evidence is invalid: {exc}")
    return errors


def plan_evidence_errors(plan: dict) -> list[str]:
    source = str(plan.get("source_wireframe", "")).strip()
    if not source.lower().endswith(".pdf"):
        return []
    try:
        evidence = plan.get("pdf_content_evidence") or {}
        path = Path(str(evidence.get("report", ""))).expanduser().resolve()
        report = json.loads(path.read_text(encoding="utf-8"))
        errors = []
        if report.get("status") != "passed" or evidence.get("status") != "passed":
            errors.append("PDF evidence report must be passed")
        if evidence.get("report_sha256") != sha256(path):
            errors.append("PDF evidence report hash is stale")
        contract_path = Path(str(plan.get("content_contract", ""))).expanduser().resolve()
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        binding = evidence_binding_errors(report, Path(source).expanduser().resolve(), contract)
        revision = plan.get("existing_project_revision") or {}
        missing = f"PDF source does not exist: {Path(source).expanduser().resolve()}"
        # Only reuse proven claims for an explicitly authorized existing-project edit.
        # Changed claims, stale report hashes, or changed present PDF bytes still fail.
        if (revision.get("mode") == "effective-contract-edit" and
            revision.get("source") == "user-current-turn" and
            str(revision.get("quote", "")).strip() and
            contract.get("revisions") and missing in binding):
            binding.remove(missing)
            plan["source_review"] = {"status": "needs-review", "reason": missing,
                "scope": "Historical PDF evidence reused; PDF bytes were not reverified. Effective content and user amendments still require freeze."}
        errors.extend(binding)
        return errors
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        return [f"PDF evidence cannot be verified: {exc}"]


def validate_zone2_semantics(contract: dict) -> list[str]:
    zone2 = contract.get("zone2")
    if not isinstance(zone2, dict):
        return []
    errors: list[str] = []
    if "body" in zone2 and (not isinstance(zone2.get("body"), str) or not zone2.get("body", "").strip()):
        errors.append("zone2.body must be absent or a non-empty sourced string")
    if zone2.get("title_semantic_role") != "module_title":
        errors.append("zone2 title must be explicitly frozen with title_semantic_role=module_title")
    items = zone2.get("items")
    if not isinstance(items, list) or not items:
        return errors + ["zone2.items must be a non-empty semantic item list"]
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"zone2.items[{index}] must be an object")
            continue
        role = item.get("semantic_role")
        count = item.get("photo_count")
        render_label = item.get("render_label")
        if role == "facility_item":
            if count != 1 or render_label is not True or not str(item.get("name", "")).strip():
                errors.append(f"zone2.items[{index}] facility_item requires exact name, photo_count=1 and render_label=true")
        elif role == "section_group":
            if not isinstance(count, int) or isinstance(count, bool) or count < 1 or render_label is not False:
                errors.append(f"zone2.items[{index}] section_group requires positive photo_count and render_label=false")
        else:
            errors.append(f"zone2.items[{index}] has invalid semantic_role")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True, type=Path)
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--render-dir", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--reviewed-by", required=True)
    args = parser.parse_args()

    errors: list[str] = []
    args.render_dir.mkdir(parents=True, exist_ok=True)
    try:
        contract = json.loads(args.contract.read_text(encoding="utf-8"))
        errors.extend(validate_zone2_semantics(contract))
        claims = collect_claims(contract)
        layout_text = run(["pdftotext", "-layout", str(args.pdf), "-"])
        raw_text = run(["pdftotext", "-raw", str(args.pdf), "-"])
        run(["pdftoppm", "-png", "-r", "160", str(args.pdf), str(args.render_dir / "page")])
    except (OSError, json.JSONDecodeError, ValueError, RuntimeError) as exc:
        claims, layout_text, raw_text = [], "", ""
        errors.append(str(exc))

    page_images = sorted(args.render_dir.glob("page-*.png"))
    if not page_images:
        errors.append("PDF rendering produced no page images")

    normalized_layout = normalize(layout_text)
    normalized_raw = normalize(raw_text)
    claim_results = []
    for claim in claims:
        needle = normalize(claim["text"])
        in_layout = bool(needle) and needle in normalized_layout
        in_raw = bool(needle) and needle in normalized_raw
        page_exists = claim["page"] <= len(page_images)
        if not (in_layout and in_raw and page_exists):
            errors.append(f"{claim['id']}: claim not proven by both text channels and rendered page")
        claim_results.append({**claim, "layout_match": in_layout, "raw_match": in_raw, "rendered_page_exists": page_exists})

    report = {
        "status": "passed" if not errors else "failed",
        "source_pdf": str(args.pdf.resolve()),
        "source_pdf_sha256": sha256(args.pdf) if args.pdf.is_file() else None,
        "content_contract": str(args.contract.resolve()),
        "content_contract_sha256": sha256(args.contract) if args.contract.is_file() else None,
        "review": {"status": "passed" if not errors else "failed", "reviewed_by": args.reviewed_by},
        "page_images": [{"path": str(path.resolve()), "sha256": sha256(path)} for path in page_images],
        "claims": claim_results,
        "errors": errors,
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
