#!/usr/bin/env python3
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys

HARNESS = Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/scripts/poster_asset_harness.py"
sys.path.insert(0, str(HARNESS.parent))
SPEC = importlib.util.spec_from_file_location("poster_asset_harness", HARNESS)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


def image_paths(text: str) -> list[str]:
    return re.findall(r'<img[^>]+src=["\']([^"\']+)["\']', text, re.IGNORECASE)


def is_subsequence(values: list[str], source: list[str]) -> bool:
    cursor = iter(source)
    return all(any(candidate == value for candidate in cursor) for value in values)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    root = args.manifest.parent.parent
    errors = []
    checks = []
    for item in manifest["mappings"]:
        target = root / item["target"]
        source = root / item["source"]
        target_text = target.read_text(encoding="utf-8")
        source_text = source.read_text(encoding="utf-8")
        target_images = image_paths(target_text)
        source_images = image_paths(source_text)
        if not target_images or not is_subsequence(target_images, source_images):
            errors.append(f"{target.name}: image paths are not an ordered source subsequence")
        if target_text.count("data-zone1-section-id=") != 1:
            errors.append(f"{target.name}: target must contain exactly one section id")
        copy_source = root / item["copy_source"] if item.get("copy_source") else source
        copy_source_text = copy_source.read_text(encoding="utf-8")
        anchor = item.get("copy_anchor")
        if anchor and (anchor not in copy_source_text or anchor not in target_text):
            errors.append(f"{target.name}: source copy anchor is not preserved")
        source_css = MODULE.parse_css(source_text, source)
        target_css = MODULE.parse_css(target_text, target)
        for selector in item["selectors"]:
            if source_css.get(selector) != target_css.get(selector):
                errors.append(f"{target.name}: CSS differs for {selector}: source={source_css.get(selector)} target={target_css.get(selector)}")
        copy_source_css = MODULE.parse_css(copy_source_text, copy_source)
        for selector in item.get("copy_selectors", []):
            if copy_source_css.get(selector) != target_css.get(selector):
                errors.append(f"{target.name}: copy CSS differs for {selector}: source={copy_source_css.get(selector)} target={target_css.get(selector)}")
        checks.append({"target": str(target), "source": str(source), "status": "passed" if not any(target.name in e for e in errors) else "failed"})
    report = {"status": "passed" if not errors else "failed", "checks": checks, "errors": errors}
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if errors:
        for error in errors:
            print(f"[FAIL] {error}")
        return 2
    print(f"[PASS] zero-loss asset extraction: {len(checks)} mappings")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
