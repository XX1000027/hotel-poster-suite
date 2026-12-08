#!/usr/bin/env python3
"""Fail-closed Tongdui adapter around the canonical full-poster asset harness."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import re
from typing import Any


BASE_HARNESS = Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/poster_asset_harness.py")
DEFAULT_POLICY = Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/references/asset-contract-policy.json")
TONGDUI_VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent/hooks/tongdui-validator.py")
MODULE_VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py")
HERO_VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent/skills/touring-hero/scripts/validate_hero_prompt.py")
TONGDUI_RENDER_VALIDATOR = Path(__file__).with_name("tongdui_render_validator.py")
TONGDUI_RENDER_CONTRACT = Path(__file__).parents[1] / "references" / "tongdui-render-contract.json"
PACKAGE_LAYOUT_REGISTRY = Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/layout-registry.json")
STANDALONE_PACKAGE_ASSET_NAMES = {"package-shared-benefits-rules.html", "shared-benefits-rules.html"}
THEME_FONT_ASSETS = {
    "modern": Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/modern/fonts/ChillDINGothicVF.ttf"),
    "wild-luxury": Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/wild-luxury/fonts/FliggyFont-Bold.ttf"),
    "default": Path(__file__).parents[1] / "assets/tongdui-header/HYRuiYiSong.ttf",
    "oriental": Path("/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/SourceHanSerifSC-VF.otf"),
}


def load_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"JSON root must be an object: {path}")
    return data


def dump_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def canonical_hash(data: Any) -> str:
    payload = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def routing_contract(manifest: dict[str, Any]) -> dict[str, Any]:
    """Freeze routing fields while allowing QA/validation status to update later."""
    return {
        key: manifest.get(key)
        for key in (
            "version",
            "source",
            "asset_plan",
            "image_package",
            "content_contract",
            "hero_prompt",
            "hero_mode",
            "visual_theme",
            "package",
            "zone1_sections",
            "exchange_groups",
            "inventory_only_properties",
            "render_order",
            "module_routes",
        )
    }


def path_equal(left: str | None, right: Path) -> bool:
    return bool(left) and Path(left).expanduser().resolve() == right.resolve()


def normalized_strings(value: Any) -> list[str] | None:
    if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
        return None
    return ["".join(item.split()) for item in value]


def all_strings(value: Any) -> set[str]:
    if isinstance(value, str):
        return {value.strip()} if value.strip() else set()
    if isinstance(value, dict):
        result: set[str] = set()
        for item in value.values():
            result.update(all_strings(item))
        return result
    if isinstance(value, list):
        result: set[str] = set()
        for item in value:
            result.update(all_strings(item))
        return result
    return set()


def invented_exchange_labels(html: str, contract: dict[str, Any]) -> list[str]:
    source_text = "\n".join(all_strings(contract)).upper()
    patterns = (
        r"EXCHANGE\s+PROPERTY\s*0*\d+",
        r"(?:PROPERTY|STORE)\s*0*\d+",
        r"门店信息\s*0*\d+",
    )
    found = {match.group(0).strip() for pattern in patterns for match in re.finditer(pattern, html, re.I)}
    maximal = {label for label in found if not any(label != other and label.upper() in other.upper() for other in found)}
    return sorted(label for label in maximal if label.upper() not in source_text)


def deterministic_package_preference(manifest: dict[str, Any]) -> tuple[str, str] | None:
    """Return only high-confidence A/E preferences; leave ambiguous structures to the full router."""
    skus = (manifest.get("package") or {}).get("skus")
    if not isinstance(skus, list) or not skus or not all(isinstance(sku, dict) for sku in skus):
        return None
    if not all(sku.get("benefit_scope") == "shared" for sku in skus):
        return None
    if not all((sku.get("rules_scope") or "shared") == "shared" for sku in skus):
        return None
    if not all(isinstance(sku.get("inventory_refs"), list) and len(sku["inventory_refs"]) == 1 for sku in skus):
        return None
    price_counts = [len(sku.get("price_tiers", [])) if isinstance(sku.get("price_tiers"), list) else 0 for sku in skus]
    if len(skus) == 1 and price_counts[0] > 1:
        return ("A", "one merged display SKU has one inventory, multiple prices, and group-shared benefits/rules")
    if len(skus) > 1 and any(count > 1 for count in price_counts):
        return ("E", "multiple display tiers each have one inventory, at least one tier has multiple prices, and benefits/rules are group-shared")
    return None


def selected_package_route(plan: dict[str, Any]) -> tuple[str | None, dict[str, Any]]:
    for module in plan.get("modules", []):
        if isinstance(module, dict) and str(module.get("id", "")).startswith("package-"):
            route = module.get("package_route") if isinstance(module.get("package_route"), dict) else {}
            family = module.get("package_family") if isinstance(module.get("package_family"), dict) else {}
            return (route.get("selected_layout") or family.get("layout"), route)
    return (None, {})


def preflight_errors(manifest: dict[str, Any], plan: dict[str, Any], plan_path: Path) -> list[str]:
    errors: list[str] = []
    if manifest.get("version") != "1.1":
        errors.append("manifest.version must be 1.1 for the Tongdui asset harness")
    if not path_equal(manifest.get("asset_plan"), plan_path):
        errors.append("manifest.asset_plan must exactly match --plan")

    package_contract = manifest.get("package")
    if not isinstance(package_contract, dict):
        errors.append("manifest.package must be an object")
    else:
        if package_contract.get("routing_authority") != "hotel-poster-package":
            errors.append("manifest.package.routing_authority must be hotel-poster-package; Tongdui cannot choose atomic Package layout")
        if not path_equal(package_contract.get("candidate_source"), PACKAGE_LAYOUT_REGISTRY):
            errors.append(f"manifest.package.candidate_source must be {PACKAGE_LAYOUT_REGISTRY}")
        if package_contract.get("adapter_layout_allowlist") is not None:
            errors.append("manifest.package.adapter_layout_allowlist is forbidden; Package must route across the full registry")

    theme = manifest.get("visual_theme")
    theme_profiles = {
        "modern": {"module_title": "full-poster-modern", "rooms_header": "rooms-modern", "package_header": "package-modern-family", "notice": "notice-modern"},
        "wild-luxury": {"module_title": "full-poster-wild-luxury", "rooms_header": "rooms-wild-luxury", "package_header": "package-wild-luxury-family", "notice": "notice-wild-luxury"},
        "default": {
            "module_title": "full-poster-default",
            "rooms_header": "rooms-default",
            "package_header": "package-asset-default",
            "notice": "notice-default",
        },
        "oriental": {
            "module_title": "full-poster-oriental",
            "rooms_header": "rooms-oriental",
            "package_header": "package-oriental-component",
            "notice": "notice-oriental",
        },
    }
    if not isinstance(theme, dict) or theme.get("id") not in theme_profiles:
        errors.append("manifest.visual_theme.id must be exactly default, oriental, wild-luxury or modern")
    else:
        expected = theme_profiles[theme["id"]]
        for key, value in expected.items():
            if theme.get(key) != value:
                errors.append(f"manifest.visual_theme.{key} must be {value} for {theme['id']} theme")
        expected_font = THEME_FONT_ASSETS[theme["id"]].resolve()
        if not path_equal(theme.get("font_asset"), expected_font):
            errors.append(f"manifest.visual_theme.font_asset must be {expected_font} for {theme['id']} theme")
        elif not expected_font.is_file():
            errors.append(f"required theme font asset is missing: {expected_font}")
        elif theme.get("font_sha256") != file_sha256(expected_font):
            errors.append("manifest.visual_theme.font_sha256 must match the selected theme font asset")

    source = manifest.get("source")
    if not isinstance(source, dict) or not isinstance(source.get("wireframe"), str):
        errors.append("manifest.source.wireframe is required")
    elif not path_equal(plan.get("source_wireframe"), Path(source["wireframe"])):
        errors.append("asset plan source_wireframe must match manifest.source.wireframe")

    for manifest_key, plan_key in (("image_package", "image_package"), ("content_contract", "content_contract")):
        value = manifest.get(manifest_key)
        if not isinstance(value, str) or not value.strip() or not Path(value).expanduser().is_absolute():
            errors.append(f"manifest.{manifest_key} must be an absolute path")
        elif not path_equal(plan.get(plan_key), Path(value)):
            errors.append(f"asset plan {plan_key} must match manifest.{manifest_key}")

    plan_zone1 = [
        module for module in plan.get("modules", [])
        if isinstance(module, dict) and str(module.get("id", "")).startswith("zone1-")
    ]
    manifest_zone1 = manifest.get("zone1_sections")
    if plan_zone1:
        if not isinstance(manifest_zone1, list) or not manifest_zone1:
            errors.append("manifest.zone1_sections must be a non-empty array when the plan contains Zone1 modules")
        else:
            expected = []
            seen: set[str] = set()
            for index, item in enumerate(manifest_zone1):
                if not isinstance(item, dict):
                    errors.append(f"manifest.zone1_sections[{index}] must be an object")
                    continue
                section_id = str(item.get("section_id", "")).strip()
                module_id = str(item.get("module_id", "")).strip()
                kind = str(item.get("kind", "")).strip()
                if not section_id or section_id in seen:
                    errors.append(f"manifest.zone1_sections[{index}].section_id must be non-empty and unique")
                seen.add(section_id)
                if kind not in {"narrative", "visual-support"}:
                    errors.append(f"manifest.zone1_sections[{index}].kind must be narrative or visual-support")
                expected.append((module_id, section_id))
            actual = [(str(module.get("id", "")), str(module.get("section_id", ""))) for module in plan_zone1]
            if expected != actual:
                errors.append(f"manifest.zone1_sections must exactly match ordered Zone1 plan modules: expected {actual}, got {expected}")

    hero = manifest.get("hero_prompt")
    if not isinstance(hero, dict):
        errors.append("manifest.hero_prompt is required")
    else:
        for key in ("prompt", "contract", "report"):
            value = hero.get(key)
            if not isinstance(value, str) or not value.strip() or not Path(value).expanduser().is_absolute():
                errors.append(f"manifest.hero_prompt.{key} must be an absolute path")

    package = manifest.get("package")
    package_asset = ""
    if not isinstance(package, dict) or not isinstance(package.get("asset"), str):
        errors.append("manifest.package.asset is required")
    else:
        package_asset = str(Path(package["asset"]).expanduser().resolve())
        if Path(package_asset).name in STANDALONE_PACKAGE_ASSET_NAMES:
            errors.append("standalone/shared benefits package assets are forbidden")
        if "/hotel-poster-package/assets/" not in package_asset:
            errors.append("manifest.package.asset must come from hotel-poster-package/assets")
        skus = package.get("skus")
        if not isinstance(skus, list) or not skus:
            errors.append("manifest.package.skus must be a non-empty array")
        else:
            ids: list[str] = []
            property_ids = {
                str(prop.get("id"))
                for group in manifest.get("exchange_groups", []) if isinstance(group, dict)
                for prop in group.get("properties", []) if isinstance(prop, dict) and prop.get("id")
            }
            inventory_only = manifest.get("inventory_only_properties", [])
            if not isinstance(inventory_only, list):
                errors.append("inventory_only_properties must be an array")
            else:
                for prop in inventory_only:
                    if (not isinstance(prop, dict) or not str(prop.get("id", "")).strip()
                            or not str(prop.get("name", "")).strip()
                            or prop["id"] in property_ids):
                        errors.append("inventory-only property requires a unique id and exact source name")
                    else:
                        property_ids.add(prop["id"])
            shared_benefits: list[list[str]] = []
            shared_rules: list[list[str]] = []
            display_fingerprints: dict[tuple, str] = {}
            for sku in skus:
                if not isinstance(sku, dict) or not isinstance(sku.get("id"), str) or not sku["id"].strip():
                    errors.append("every manifest.package.skus entry needs a non-empty id")
                    continue
                ids.append(sku["id"])
                for key in ("price_tiers", "inventory_refs"):
                    if not isinstance(sku.get(key), list) or not sku[key] or not all(isinstance(v, str) and v.strip() for v in sku[key]):
                        errors.append(f"manifest.package.skus[{sku['id']}].{key} must be a non-empty string array")
                unknown = set(sku.get("inventory_refs", [])) - property_ids
                if unknown:
                    errors.append(f"manifest.package.skus[{sku['id']}] has unknown inventory_refs: {sorted(unknown)}")
                if sku.get("benefit_scope") not in {"sku", "shared"}:
                    errors.append(f"manifest.package.skus[{sku['id']}].benefit_scope must be sku or shared")
                benefits = normalized_strings(sku.get("benefit_items"))
                rules = normalized_strings(sku.get("rule_items"))
                rules_scope = sku.get("rules_scope") or ("shared" if sku.get("benefit_scope") == "shared" else "sku")
                if rules_scope not in {"sku", "shared", "none"}:
                    errors.append(f"manifest.package.skus[{sku['id']}].rules_scope must be sku, shared or none")
                if benefits is None:
                    errors.append(f"manifest.package.skus[{sku['id']}].benefit_items must be a non-empty string array")
                if rules is None and not (sku.get("rules_scope") == "none" and sku.get("rule_items") == []):
                    errors.append(f"manifest.package.skus[{sku['id']}].rule_items must be a string array; use [] with rules_scope=none only when the source explicitly has no rules")
                if sku.get("benefit_scope") == "shared" and benefits is not None:
                    shared_benefits.append(benefits)
                if rules_scope == "shared" and rules is not None:
                    shared_rules.append(rules)
                source_ids = sku.get("source_sku_ids", [])
                if source_ids and (not isinstance(source_ids, list) or not all(isinstance(v, str) and v.strip() for v in source_ids)):
                    errors.append(f"manifest.package.skus[{sku['id']}].source_sku_ids must be a string array")
                if isinstance(source_ids, list) and len(source_ids) > 1 and sku.get("merge_basis") not in {
                    "same_inventory_same_benefits_same_rules", "source_explicit_group"
                }:
                    errors.append(f"manifest.package.skus[{sku['id']}] merges source SKUs without an allowed merge_basis")
                if isinstance(source_ids, list) and len(source_ids) > 1:
                    if sku.get("merge_basis") == "same_inventory_same_benefits_same_rules":
                        snapshots = sku.get("source_skus")
                        if not isinstance(snapshots, list) or {s.get("id") for s in snapshots if isinstance(s, dict)} != set(source_ids):
                            errors.append(f"manifest.package.skus[{sku['id']}].source_skus must provide one snapshot for every merged source SKU")
                        else:
                            expected = (sku.get("inventory_refs"), benefits, rules or [])
                            for snapshot in snapshots:
                                actual = (snapshot.get("inventory_refs"), normalized_strings(snapshot.get("benefit_items")), normalized_strings(snapshot.get("rule_items")) or [])
                                if actual != expected:
                                    errors.append(f"manifest.package.skus[{sku['id']}] source SKU {snapshot.get('id')} is not identical in inventory, benefits and rules")
                    elif sku.get("merge_basis") == "source_explicit_group":
                        evidence = sku.get("merge_evidence")
                        if not isinstance(evidence, dict) or evidence.get("source") not in {"user", "pdf"} or not isinstance(evidence.get("text"), str) or not evidence["text"].strip():
                            errors.append(f"manifest.package.skus[{sku['id']}].merge_evidence must contain user/pdf source and non-empty source text")
                if benefits is not None and rules is not None:
                    fingerprint = (
                        tuple(sku.get("inventory_refs", [])),
                        sku.get("benefit_scope"),
                        tuple(benefits),
                        rules_scope,
                        tuple(rules),
                        str(sku.get("display_name", "")).strip(),
                        str(sku.get("package_name", "")).strip(),
                        str(sku.get("tier_name", "")).strip(),
                    )
                    previous_id = display_fingerprints.get(fingerprint)
                    if previous_id:
                        errors.append(
                            f"manifest.package.skus[{previous_id}] and [{sku['id']}] have identical non-price display content; "
                            "merge them into one display SKU with combined price_tiers, source_sku_ids, merge_basis and source_skus snapshots"
                        )
                    else:
                        display_fingerprints[fingerprint] = sku["id"]
            if len(ids) != len(set(ids)):
                errors.append("manifest.package.skus ids must be unique")
            if shared_benefits and any(items != shared_benefits[0] for items in shared_benefits[1:]):
                errors.append("manifest shared benefit_items must be identical across every SKU in the shared Package group")
            if shared_rules and any(items != shared_rules[0] for items in shared_rules[1:]):
                errors.append("manifest shared rule_items must be identical across every SKU in the shared Package group")

    preferred = deterministic_package_preference(manifest)
    selected_layout, package_route = selected_package_route(plan)
    if preferred:
        expected_layout, reason = preferred
        eligible = package_route.get("eligible_layouts", [])
        assessment = package_route.get("candidate_assessment", {})
        if selected_layout != expected_layout:
            errors.append(
                f"deterministic package routing prefers {expected_layout} ({reason}); "
                f"selected {selected_layout or 'none'}, so H or another generic fallback cannot pass"
            )
        if expected_layout not in eligible:
            errors.append(f"package_route.eligible_layouts must include deterministic preference {expected_layout}")
        expected_entry = assessment.get(expected_layout) if isinstance(assessment, dict) else None
        if not isinstance(expected_entry, dict) or expected_entry.get("status") != "selected":
            errors.append(f"package_route.candidate_assessment.{expected_layout} must be the selected candidate")
        h_entry = assessment.get("H") if isinstance(assessment, dict) else None
        if isinstance(h_entry, dict) and (
            h_entry.get("status") == "selected"
            or h_entry.get("priority") == (expected_entry or {}).get("priority")
        ):
            errors.append("Layout H is disqualified for this normalized A/E data shape and cannot tie the preferred candidate")

    plan_assets = {
        str(Path(module.get("asset", "")).expanduser().resolve())
        for module in plan.get("modules", [])
        if isinstance(module, dict) and module.get("asset")
    }
    package_modules = [
        module for module in plan.get("modules", [])
        if isinstance(module, dict) and str(module.get("id", "")).startswith("package-")
    ]
    if not package_modules:
        errors.append("asset plan needs package-* modules")
    for module in package_modules:
        asset = str(Path(module.get("asset", "")).expanduser().resolve())
        if package_asset and asset != package_asset:
            errors.append("every package price/benefits/rules module must use manifest.package.asset")
        if Path(asset).name in STANDALONE_PACKAGE_ASSET_NAMES:
            errors.append("asset plan contains a forbidden standalone/shared benefits asset")
        if not module.get("package_group"):
            errors.append(f"{module.get('id', 'package module')}: package_group is required")

    routes = manifest.get("module_routes")
    if not isinstance(routes, list):
        errors.append("manifest.module_routes must be an array")
    else:
        for route in routes:
            if not isinstance(route, dict) or not route.get("asset"):
                continue
            route_asset = str(Path(route["asset"]).expanduser().resolve())
            if route_asset not in plan_assets:
                errors.append(f"module route asset is absent from asset plan: {route_asset}")
            if route.get("module") == "package" and package_asset and route_asset != package_asset:
                errors.append("package module route must use the same asset as manifest.package.asset")

    # HTML-photo mode keeps required prompt artifacts as auxiliary evidence;
    # the canonical HTML Hero renderer must not receive an AI render contract.
    hero_html = (plan.get("preflight") or {}).get("hero_html") or {}
    is_html_photo = hero_html.get("mode") == "html-photo"
    if is_html_photo:
        if manifest.get("hero_mode") != "html-photo":
            errors.append("HTML Hero requires manifest.hero_mode=html-photo")
        if plan.get("hero_prompt_contract") or plan.get("hero_touring_run"):
            errors.append("HTML Hero cannot declare AI rendering contracts")
        prompt_key = "auxiliary_hero_prompt_contract"
    else:
        if manifest.get("hero_mode") == "html-photo":
            errors.append("manifest HTML mode requires a canonical HTML Hero selection")
        prompt_key = "hero_prompt_contract"
    plan_prompt = plan.get(prompt_key)
    if not isinstance(plan_prompt, dict) or not plan_prompt.get("file"):
        errors.append(f"asset plan must include {prompt_key}")
    elif isinstance(hero, dict):
        bindings = (
            ("file", "prompt"),
            ("contract_file", "contract"),
            ("validation_report", "report"),
        )
        for plan_key, manifest_key in bindings:
            if hero.get(manifest_key) and not path_equal(plan_prompt.get(plan_key), Path(hero[manifest_key])):
                errors.append(
                    f"asset plan hero_prompt_contract.{plan_key} must match manifest.hero_prompt.{manifest_key}"
                )
    return errors


def preflight(
    plan_path: Path,
    manifest_path: Path,
    images_path: Path,
    report_path: Path,
) -> int:
    manifest = load_json(manifest_path)
    plan = load_json(plan_path)
    errors = preflight_errors(manifest, plan, plan_path)
    if not path_equal(manifest.get("image_package"), images_path):
        errors.append("--images must exactly match manifest.image_package")
    if errors:
        report = {
            "stage": "preflight",
            "status": "failed",
            "plan": str(plan_path.resolve()),
            "manifest": str(manifest_path.resolve()),
            "images": str(images_path.resolve()),
            "errors": errors,
            "validated_at_ns": time.time_ns(),
        }
        dump_json(report_path, report)
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2

    with tempfile.TemporaryDirectory(prefix="tongdui-preflight-") as folder:
        base_report_path = Path(folder) / "base-preflight-report.json"
        code, output = run([
            sys.executable, str(BASE_HARNESS), "preflight",
            "--plan", str(plan_path),
            "--images", str(images_path),
            "--report", str(base_report_path),
        ])
        base_report = load_json(base_report_path) if base_report_path.exists() else {
            "status": "failed", "errors": [output]
        }
    if code != 0:
        errors.append("canonical full-poster preflight failed")
    report = {
        "stage": "preflight",
        "status": "passed" if not errors else "failed",
        "plan": str(plan_path.resolve()),
        "manifest": str(manifest_path.resolve()),
        "images": str(images_path.resolve()),
        "errors": errors,
        "full_poster_preflight": base_report,
        "validated_at_ns": time.time_ns(),
    }
    dump_json(report_path, report)
    if errors:
        if output:
            print(output, file=sys.stderr)
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    print(f"[ok] Tongdui preflight passed: {plan_path}")
    return 0


def run(command: list[str], env: dict[str, str] | None = None) -> tuple[int, str]:
    result = subprocess.run(command, capture_output=True, text=True, check=False, env=env)
    return result.returncode, (result.stdout + result.stderr).strip()


def freeze(plan_path: Path, manifest_path: Path, policy_path: Path) -> int:
    manifest = load_json(manifest_path)
    plan = load_json(plan_path)
    errors = preflight_errors(manifest, plan, plan_path)
    if errors:
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    # Bind all render inputs before the base harness computes its revision digest.
    plan["tongdui_manifest"] = str(manifest_path.resolve())
    plan["tongdui_routing_contract_sha256"] = canonical_hash(routing_contract(manifest))
    plan["tongdui_frozen_at_ns"] = time.time_ns()
    dump_json(plan_path, plan)
    code, output = run([
        sys.executable, str(BASE_HARNESS), "freeze",
        "--plan", str(plan_path), "--policy", str(policy_path),
    ])
    if code != 0:
        print(output, file=sys.stderr)
        return 2
    print(f"[ok] Tongdui plan + manifest frozen before render: {plan_path}")
    return 0


def validate(
    plan_path: Path,
    manifest_path: Path,
    html_path: Path,
    preview_path: Path,
    report_path: Path,
    run_validators: bool,
) -> int:
    errors: list[str] = []
    results: list[dict[str, Any]] = []
    manifest = load_json(manifest_path)
    plan = load_json(plan_path)
    errors.extend(preflight_errors(manifest, plan, plan_path))
    if plan.get("tongdui_manifest") != str(manifest_path.resolve()):
        errors.append("asset plan is not bound to this tongdui manifest; run freeze")
    expected_hash = plan.get("tongdui_routing_contract_sha256")
    if not expected_hash or expected_hash != canonical_hash(routing_contract(manifest)):
        errors.append("Tongdui routing contract changed after freeze")
    if html_path.parent.resolve() != manifest_path.parent.resolve() or manifest_path.name != "tongdui-manifest.json":
        errors.append("tongdui-manifest.json must be next to index.html")
    if html_path.is_file():
        contract_path = Path(str(manifest.get("content_contract", ""))).expanduser()
        contract = load_json(contract_path) if contract_path.is_file() else {}
        labels = invented_exchange_labels(html_path.read_text(encoding="utf-8"), contract)
        if labels:
            errors.append("visible exchange labels lack source provenance: " + ", ".join(labels))

    with tempfile.TemporaryDirectory(prefix="tongdui-harness-") as folder:
        base_report_path = Path(folder) / "base-report.json"
        code, output = run([
            sys.executable, str(BASE_HARNESS), "validate",
            "--plan", str(plan_path),
            "--html", str(html_path),
            "--preview", str(preview_path),
            "--report", str(base_report_path),
            "--run-validators",
            "--validation-profile", "tongdui",
        ])
        base_report = load_json(base_report_path) if base_report_path.exists() else {"status": "failed", "errors": [output]}
        results.append({"validator": "full-poster-asset-parity", "exit_code": code, "report": base_report})
        if code != 0:
            errors.append("canonical full-poster asset parity failed")

    hero = manifest.get("hero_prompt", {})
    if isinstance(hero, dict) and all(hero.get(key) for key in ("prompt", "contract", "report")):
        code, output = run([
            sys.executable, str(HERO_VALIDATOR),
            "--prompt", str(Path(hero["prompt"]).expanduser().resolve()),
            "--contract", str(Path(hero["contract"]).expanduser().resolve()),
            "--report", str(Path(hero["report"]).expanduser().resolve()),
        ])
        results.append({"validator": "hero-prompt", "exit_code": code, "output": output})
        if code != 0:
            errors.append("hero prompt validator failed")

    commands: list[str] = []
    if run_validators and html_path.is_file():
        render_report_path = report_path.with_name(f"{report_path.stem}-render.json")
        command = [
            sys.executable, str(TONGDUI_RENDER_VALIDATOR),
            "--html", str(html_path),
            "--plan", str(plan_path),
            "--manifest", str(manifest_path),
            "--contract", str(TONGDUI_RENDER_CONTRACT),
            "--report", str(render_report_path),
        ]
        code, output = run(command)
        commands.append(" ".join(command))
        render_report = load_json(render_report_path) if render_report_path.exists() else {
            "status": "failed", "errors": [output]
        }
        results.append({
            "validator": "tongdui-render", "exit_code": code,
            "report": render_report, "output": output,
        })
        if code != 0:
            errors.append("tongdui computed-layout validator failed")
        if manifest.get("visual_theme", {}).get("id") in ("oriental", "wild-luxury"):
            profile_rules = "wild_luxury_fail_closed_rules" if manifest["visual_theme"]["id"] == "wild-luxury" else "oriental_fail_closed_rules"
            required_rules = {
                rule["id"] for rule in load_json(TONGDUI_RENDER_CONTRACT).get(profile_rules, [])
            }
            evaluated_rules = set(render_report.get("evaluated_rules", []))
            missing_rules = sorted(required_rules - evaluated_rules)
            if missing_rules:
                errors.append(
                    ("Wild visual gate coverage incomplete: " if manifest["visual_theme"]["id"] == "wild-luxury" else "Oriental visual gate coverage incomplete: ") + ", ".join(missing_rules)
                )

        env = dict(os.environ)
        env["TONGDUI_HARNESS"] = "1"
        command = [sys.executable, str(TONGDUI_VALIDATOR), str(html_path)]
        code, output = run(command, env=env)
        commands.append(" ".join(command))
        results.append({"validator": "tongdui", "exit_code": code, "output": output})
        if code != 0:
            errors.append("tongdui semantic validator failed")
        for module in plan.get("validators", ["package", "zone1", "rooms", "notice"]):
            if module == "full-poster":
                continue
            command = [sys.executable, str(MODULE_VALIDATOR), str(module), str(html_path)]
            code, output = run(command)
            commands.append(" ".join(command))
            results.append({"validator": str(module), "exit_code": code, "output": output})
            if code != 0:
                errors.append(f"atomic module validator failed: {module}")

    validation = manifest.setdefault("validation", {})
    validation["status"] = "passed" if not errors else "failed"
    validation["commands"] = commands
    validation["harness_report"] = str(report_path.resolve())
    manifest["harness"] = {"status": validation["status"], "report": str(report_path.resolve())}
    dump_json(manifest_path, manifest)

    report = {
        "stage": "final",
        "status": "passed" if not errors else "failed",
        "plan": str(plan_path.resolve()),
        "manifest": str(manifest_path.resolve()),
        "html": str(html_path.resolve()),
        "preview": str(preview_path.resolve()),
        "errors": errors,
        "validator_results": results,
        "validated_at_ns": time.time_ns(),
    }
    dump_json(report_path, report)
    if errors:
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    print(f"[ok] Tongdui fail-closed harness passed: {html_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Tongdui adapter for the canonical full-poster asset harness")
    sub = parser.add_subparsers(dest="command", required=True)
    preflight_parser = sub.add_parser("preflight")
    preflight_parser.add_argument("--plan", required=True, type=Path)
    preflight_parser.add_argument("--manifest", required=True, type=Path)
    preflight_parser.add_argument("--images", required=True, type=Path)
    preflight_parser.add_argument("--report", required=True, type=Path)
    freeze_parser = sub.add_parser("freeze")
    freeze_parser.add_argument("--plan", required=True, type=Path)
    freeze_parser.add_argument("--manifest", required=True, type=Path)
    freeze_parser.add_argument("--policy", type=Path, default=DEFAULT_POLICY)
    validate_parser = sub.add_parser("validate")
    validate_parser.add_argument("--plan", required=True, type=Path)
    validate_parser.add_argument("--manifest", required=True, type=Path)
    validate_parser.add_argument("--html", required=True, type=Path)
    validate_parser.add_argument("--preview", required=True, type=Path)
    validate_parser.add_argument("--report", required=True, type=Path)
    validate_parser.add_argument("--run-validators", action="store_true")
    args = parser.parse_args()
    try:
        if args.command == "preflight":
            return preflight(
                args.plan.resolve(), args.manifest.resolve(), args.images.resolve(), args.report.resolve()
            )
        if args.command == "freeze":
            return freeze(args.plan.resolve(), args.manifest.resolve(), args.policy.resolve())
        return validate(
            args.plan.resolve(), args.manifest.resolve(), args.html.resolve(),
            args.preview.resolve(), args.report.resolve(), args.run_validators,
        )
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"[FAIL] Tongdui harness input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
