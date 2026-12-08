#!/usr/bin/env python3
"""Relationship-first Package route model shared by the harness and validator."""
from __future__ import annotations

import json
import pathlib
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "references/layout-capability-registry-v2.json"
FAMILY_REGISTRY = ROOT / "assets/layout-registry.json"
ORIENTAL_MANIFEST = ROOT / "assets/oriental/manifest.json"


def family_registry_errors() -> list[str]:
    """Keep the machine-routable Oriental family map equal to its manifest."""
    registry = json.loads(FAMILY_REGISTRY.read_text(encoding="utf-8"))
    manifest = json.loads(ORIENTAL_MANIFEST.read_text(encoding="utf-8"))
    registered = registry.get("styleVariants", {}).get("oriental", {}).get("approvedFamilyAssets", {})
    verified = {
        str(layout).upper(): f"oriental/{filename}"
        for layout, filename in manifest.get("verified_variants", {}).items()
    }
    errors: list[str] = []
    if registered != verified:
        errors.append("Oriental approvedFamilyAssets must exactly match oriental/manifest.json verified_variants")
    for layout, relative_path in registered.items():
        asset = (ROOT / "assets" / str(relative_path)).resolve()
        if not asset.is_file():
            errors.append(f"registered Oriental family {layout} is missing: {asset}")
    for variant, config in registry.get("styleVariants", {}).items():
        if variant == "oriental":
            continue
        variant_manifest = ROOT / "assets" / variant / "manifest.json"
        if not variant_manifest.is_file():
            errors.append(f"{variant} family manifest is missing: {variant_manifest}")
            continue
        verified = {
            str(layout).upper(): f"{variant}/{filename}"
            for layout, filename in json.loads(variant_manifest.read_text(encoding="utf-8")).get("verified_variants", {}).items()
        }
        registered_variant = config.get("approvedFamilyAssets", {})
        if registered_variant != verified:
            errors.append(f"{variant} approvedFamilyAssets must exactly match its manifest verified_variants")
        for layout, relative_path in registered_variant.items():
            if not (ROOT / "assets" / relative_path).is_file():
                errors.append(f"registered {variant} family {layout} is missing: {relative_path}")
    return errors


def registered_family_asset(layout: str, style_variant: str, branch: str | None = None) -> pathlib.Path | None:
    """Resolve a registered complete style family without a base-plus-overlay fallback."""
    variant = str(style_variant or "default").strip().lower()
    restrictions = json.loads(FAMILY_REGISTRY.read_text(encoding="utf-8")).get("layoutStyleRestrictions", {})
    allowed = restrictions.get(str(layout).upper())
    if allowed and variant not in allowed:
        raise ValueError(f"layout {str(layout).upper()} is restricted to styles: {', '.join(allowed)}")
    if variant == "default":
        return None
    registry = json.loads(FAMILY_REGISTRY.read_text(encoding="utf-8"))
    if variant not in registry.get("styleVariants", {}):
        raise ValueError(f"unknown package style variant: {style_variant}")
    errors = family_registry_errors()
    if errors:
        raise ValueError("; ".join(errors))
    registry = json.loads(FAMILY_REGISTRY.read_text(encoding="utf-8"))
    profile = registry["styleVariants"][variant]
    if branch is not None:
        relative_path = profile.get("approvedFamilyBranches", {}).get(str(layout).upper(), {}).get(branch)
        if not relative_path:
            raise ValueError(f"unregistered {variant} layout {layout} family branch: {branch}")
    else:
        relative_path = profile["approvedFamilyAssets"].get(str(layout).upper())
    if not relative_path:
        raise ValueError(
            f"{variant.title()} layout {str(layout).upper()} has no registered complete family asset; "
            f"create, validate, and register the matching full {variant} asset before generation"
        )
    asset = (ROOT / "assets" / relative_path).resolve()
    if not asset.is_file():
        raise ValueError(f"registered {variant} family {layout} is missing: {asset}")
    return asset


def default_family_assets(layout: str) -> list[pathlib.Path]:
    """Return the exact registered base family for one structural layout."""
    registry = json.loads(FAMILY_REGISTRY.read_text(encoding="utf-8"))
    wanted = str(layout).upper()
    relative_path = registry.get("baseFamilyAssets", {}).get(wanted)
    return [(ROOT / "assets" / str(relative_path)).resolve()] if relative_path else []


def candidate_asset_paths(facts: dict[str, Any]) -> list[pathlib.Path]:
    """Resolve the exact base assets the harness must inspect for all v2 candidates."""
    paths: list[pathlib.Path] = []
    for layout in rank_candidates_v2(facts):
        registered = default_family_assets(layout)
        if not registered:
            raise ValueError(f"layout {layout} has no registered base family asset")
        paths.extend(registered)
    return list(dict.fromkeys(paths))


def validate_source_facts_v2(facts: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(facts, dict) or facts.get("version") != 2:
        return ["source_facts_v2.version must be 2"]
    groups = facts.get("package_groups")
    if not isinstance(groups, list) or not groups:
        return ["source_facts_v2.package_groups must be a non-empty list"]
    group_ids: set[str] = set()
    for index, group in enumerate(groups):
        label = f"package_groups[{index}]"
        if not isinstance(group, dict):
            errors.append(f"{label} must be an object")
            continue
        group_id = str(group.get("id", "")).strip()
        if not group_id or group_id in group_ids:
            errors.append(f"{label}.id must be non-empty and unique")
        group_ids.add(group_id)
        if not str(group.get("title", "")).strip():
            errors.append(f"{label}.title is required")
        if group.get("presentation") not in {"title_with_prices", "explicit_room_groups"}:
            errors.append(f"{label}.presentation is invalid")
        prices = group.get("prices")
        rooms = group.get("room_groups")
        if not isinstance(prices, list) or not prices:
            errors.append(f"{label}.prices must be non-empty")
            continue
        price_ids = [str(item.get("id", "")).strip() for item in prices if isinstance(item, dict)]
        if len(price_ids) != len(prices) or any(not value for value in price_ids) or len(set(price_ids)) != len(price_ids):
            errors.append(f"{label}.prices ids must be non-empty and unique")
        if not isinstance(rooms, list) or not rooms:
            errors.append(f"{label}.room_groups must be non-empty")
            continue
        for room_index, room_group in enumerate(rooms):
            room_label = f"{label}.room_groups[{room_index}]"
            if not isinstance(room_group, dict):
                errors.append(f"{room_label} must be an object")
                continue
            options = room_group.get("rooms")
            refs = room_group.get("price_refs")
            if not isinstance(options, list) or not options or not all(isinstance(v, str) and v.strip() for v in options):
                errors.append(f"{room_label}.rooms must contain source room names")
            if not isinstance(refs, list) or not refs or not all(ref in price_ids for ref in refs):
                errors.append(f"{room_label}.price_refs must reference prices in the same package group")
    if not isinstance(facts.get("benefits"), dict):
        errors.append("source_facts_v2.benefits must be an explicit object; use scope=none only when the source explicitly says none")
    if not isinstance(facts.get("rules"), dict):
        errors.append("source_facts_v2.rules must be an explicit object; use scope=none only when the source explicitly says none")
    benefit_scope = (facts.get("benefits") or {}).get("scope") if isinstance(facts.get("benefits"), dict) else None
    rule_scope = (facts.get("rules") or {}).get("scope") if isinstance(facts.get("rules"), dict) else None
    dimension = (facts.get("grouping") or {}).get("dimension") if isinstance(facts.get("grouping"), dict) else None
    if benefit_scope not in {"none", "shared_all", "per_package_group", "per_price", "per_room_group", "side_column", "table_column", "mixed"}:
        errors.append("source_facts_v2.benefits.scope is invalid")
    elif benefit_scope == "none" and not str((facts.get("benefits") or {}).get("evidence_quote", "")).strip():
        errors.append("source_facts_v2.benefits scope=none requires a source evidence_quote")
    benefits = facts.get("benefits") or {}
    all_price_ids = {str(price.get("id", "")).strip() for group in groups for price in group.get("prices", [])}
    all_group_ids = {str(group.get("id", "")).strip() for group in groups}
    all_room_ids = {str(room.get("id", "")).strip() for group in groups for room in group.get("room_groups", [])}
    for index, binding in enumerate(benefits.get("bindings") or []):
        label = f"benefits.bindings[{index}]"
        if not isinstance(binding, dict) or binding.get("scope") not in {"per_price", "per_package_group", "per_room_group"}:
            errors.append(f"{label}.scope is invalid")
            continue
        refs_key, valid_ids = {
            "per_price": ("price_refs", all_price_ids),
            "per_package_group": ("package_group_refs", all_group_ids),
            "per_room_group": ("room_group_refs", all_room_ids),
        }[binding["scope"]]
        refs = binding.get(refs_key)
        if not isinstance(refs, list) or not refs or any(ref not in valid_ids for ref in refs):
            errors.append(f"{label}.{refs_key} must reference existing nodes")
        items = binding.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{label}.items must be non-empty")
    if rule_scope not in {"none", "shared_all", "per_package_group", "per_price", "per_room_group", "table_column"}:
        errors.append("source_facts_v2.rules.scope is invalid")
    elif rule_scope == "none" and not str((facts.get("rules") or {}).get("evidence_quote", "")).strip():
        errors.append("source_facts_v2.rules scope=none requires a source evidence_quote")
    rules = facts.get("rules") or {}
    for index, binding in enumerate(rules.get("bindings") or []):
        label = f"rules.bindings[{index}]"
        if not isinstance(binding, dict) or binding.get("scope") not in {"per_price", "per_package_group", "per_room_group"}:
            errors.append(f"{label}.scope is invalid")
            continue
        refs_key, valid_ids = {
            "per_price": ("price_refs", all_price_ids),
            "per_package_group": ("package_group_refs", all_group_ids),
            "per_room_group": ("room_group_refs", all_room_ids),
        }[binding["scope"]]
        refs = binding.get(refs_key)
        if not isinstance(refs, list) or not refs or any(ref not in valid_ids for ref in refs):
            errors.append(f"{label}.{refs_key} must reference existing nodes")
        items = binding.get("items")
        if not isinstance(items, list) or not items:
            errors.append(f"{label}.items must be non-empty")
    if dimension not in {"none", "tier", "category", "store", "region", "destination"}:
        errors.append("source_facts_v2.grouping.dimension is invalid")
    if dimension in {"tier", "category"} and len(groups) == 1:
        only_group = groups[0]
        room_groups = only_group.get("room_groups") if isinstance(only_group, dict) else None
        prices = only_group.get("prices") if isinstance(only_group, dict) else None
        if isinstance(room_groups, list) and len(room_groups) == 1 and isinstance(prices, list):
            price_ids = {str(price.get("id")) for price in prices if isinstance(price, dict)}
            refs = set(room_groups[0].get("price_refs") or []) if isinstance(room_groups[0], dict) else set()
            if len(price_ids) > 1 and refs == price_ids:
                errors.append(
                    "source_facts_v2.grouping.dimension contradicts the relationship graph: "
                    "one room group references every price, so use dimension=none and route as "
                    "multi_prices_same_room_group"
                )
    return errors


def relation_signature(facts: dict[str, Any]) -> str:
    errors = validate_source_facts_v2(facts)
    if errors:
        raise ValueError("; ".join(errors))
    dimension = facts["grouping"]["dimension"]
    if dimension in {"tier", "category"}:
        return "tier_or_category"
    if dimension in {"store", "region", "destination"}:
        return "store_region_exchange"
    groups = facts["package_groups"]
    benefits = facts["benefits"]
    benefit_scope = benefits["scope"]
    binding_scopes = {binding.get("scope") for binding in benefits.get("bindings", []) if isinstance(binding, dict)}
    if (benefit_scope in {"per_price", "mixed"} or "per_price" in binding_scopes) and any(len(group["prices"]) > 1 for group in groups):
        return "multi_prices_same_room_group_side_benefits"
    if all(group["presentation"] == "title_with_prices" for group in groups):
        return "title_with_prices"
    all_single_room_group = all(len(group["room_groups"]) == 1 for group in groups)
    all_refs_all_prices = all(
        set(group["room_groups"][0]["price_refs"]) == {price["id"] for price in group["prices"]}
        for group in groups if len(group["room_groups"]) == 1
    ) if all_single_room_group else False
    if all_single_room_group and all_refs_all_prices:
        if any(len(group["prices"]) > 1 for group in groups):
            return "multi_prices_same_room_group"
        if len(groups) == 1 and len(groups[0]["room_groups"][0]["rooms"]) > 1:
            return "one_price_room_list"
        return "one_price_per_room_group_shared_benefits"
    if benefit_scope in {"per_package_group", "per_room_group"}:
        return "independent_group_benefits"
    one_price_each_room_group = all(
        all(len(room_group["price_refs"]) == 1 for room_group in group["room_groups"])
        for group in groups
    )
    if one_price_each_room_group and benefit_scope in {"none", "shared_all", "side_column"}:
        return "one_price_per_room_group_shared_benefits"
    return "mixed_integrated"


def derive_candidates_v2(facts: dict[str, Any]) -> set[str]:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    signature = relation_signature(facts)
    candidates = {str(value).upper() for value in registry["candidate_sets"].get(signature, [])}
    # An unnamed SKU group can use a price-header / room-list card too.
    # Preserve the source graph; do not invent category labels to reach F.
    if signature == "multi_prices_same_room_group" and facts["benefits"]["scope"] in {"shared_all", "none"} and facts["rules"]["scope"] in {"shared_all", "none"}:
        candidates.add("F")
    return candidates


def rank_candidates_v2(facts: dict[str, Any]) -> list[str]:
    """Return a deterministic structural preference; first item is the recommended layout."""
    candidates = derive_candidates_v2(facts)
    signature = relation_signature(facts)
    benefits = facts["benefits"]
    groups = facts["package_groups"]
    dimension = facts["grouping"]["dimension"]
    if signature == "title_with_prices":
        order = ["J", "D", "A"]
    elif signature == "multi_prices_same_room_group":
        has_price_notes = any(str(price.get("description", "")).strip() for group in groups for price in group["prices"])
        order = ["D", "A"] if has_price_notes else ["A", "D"]
    elif signature == "one_price_per_room_group_shared_benefits":
        order = ["C", "B"] if benefits["scope"] == "side_column" else ["B", "C"]
    elif signature == "tier_or_category":
        order = ["F", "E"] if dimension == "category" else ["E", "F"]
    elif signature == "store_region_exchange":
        if dimension == "region": order = ["I", "E", "H", "K", "N", "I-DESTINATION"]
        elif dimension == "destination" or benefits["scope"] == "table_column": order = ["I-DESTINATION", "N", "H", "K", "E", "I"]
        elif benefits["scope"] == "side_column": order = ["K", "N", "H", "E", "I", "I-DESTINATION"]
        elif benefits["scope"] == "per_package_group" and len(groups) <= 3 and all(len(group["room_groups"]) == 1 for group in groups):
            order = ["H-STORE-HEADER", "H", "N", "E", "K", "I", "I-DESTINATION"]
        elif benefits["scope"] in {"per_package_group", "per_price", "mixed"}: order = ["N", "H-STORE-HEADER", "H", "E", "K", "I", "I-DESTINATION"]
        else:
            heterogeneous_prices = len({len(group["prices"]) for group in groups}) > 1
            order = ["E", "H", "H-STORE-HEADER", "N", "K", "I", "I-DESTINATION"] if heterogeneous_prices else ["H", "H-STORE-HEADER", "E", "N", "K", "I", "I-DESTINATION"]
    else:
        order = {
            "multi_prices_same_room_group_side_benefits": ["M"],
            "one_price_room_list": ["L"],
            "independent_group_benefits": ["D", "G"],
            "mixed_integrated": ["G"],
        }.get(signature, sorted(candidates))
    return [layout for layout in order if layout in candidates] + sorted(candidates - set(order))


def candidate_assessment_v2(facts: dict[str, Any]) -> list[dict[str, str]]:
    """Explain every compatible candidate from the same facts and registry used to rank it."""
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    profiles = registry.get("layout_profiles", {})
    ranked = rank_candidates_v2(facts)
    signature = relation_signature(facts)
    scope = facts["benefits"]["scope"]
    dimension = facts["grouping"]["dimension"]
    has_price_notes = any(
        str(price.get("description", "")).strip()
        for group in facts["package_groups"]
        for price in group["prices"]
    )
    source_signal = f"来源关系为{signature}，分组维度为{dimension}，权益作用域为{scope}"
    if has_price_notes:
        source_signal += "，且价格档带独立说明"
    results: list[dict[str, str]] = []
    for index, layout in enumerate(ranked):
        fit = str(profiles.get(layout, "该结构能承载本次来源关系。"))
        room_counts = [sum(len(r.get("rooms", [])) for r in g["room_groups"]) for g in facts["package_groups"]]
        if layout == "D" and max(room_counts, default=0) > 1:
            fit += "容量复核：完整房型清单进入单行header，必须实测最小允许字号是否容纳；不可扩成多行大色块，也不可删名或省略号裁切。未满足时改选兼容候选。"
        if layout == "F":
            fit += "分组可无类别名称；房型清单位于body，三档及以上价格横排须实测宽度，不能以示例只有两档排除。"
        if index == 0:
            ranking = "它与当前来源的分组和权益归属最直接，因此作为默认推荐"
        else:
            ranking = f"它仍兼容该关系，但需要比第1候选更多的结构转换，因此列为第{index + 1}候选"
        results.append({"layout": layout, "reason": f"{fit}{source_signal}；{ranking}。"})
    return results


def selection_override_errors(
    override: Any,
    ranked: list[str],
    allowed_sources: set[str],
) -> list[str]:
    """Validate a recorded non-default choice without weakening compatibility."""
    if override in (None, {}):
        return []
    if not isinstance(override, dict):
        return ["selection_override must be an object"]
    allowed_keys = {"selected_layout", "source", "reason", "quote"}
    errors = [f"selection_override.{key} is not allowed" for key in override if key not in allowed_keys]
    selected = str(override.get("selected_layout", "")).upper()
    if not selected or selected not in ranked:
        errors.append("selection_override.selected_layout must be one of ranked_candidates")
    if ranked and selected == ranked[0]:
        errors.append("selection_override is only for choosing a non-first compatible candidate")
    if override.get("source") not in allowed_sources:
        errors.append(f"selection_override.source must be one of {sorted(allowed_sources)}")
    for key in ("reason", "quote"):
        if not str(override.get(key, "")).strip():
            errors.append(f"selection_override.{key} must be non-empty")
    return errors


def selected_layout_v2(
    facts: dict[str, Any],
    override: Any = None,
    allowed_sources: set[str] | None = None,
) -> tuple[str, list[str]]:
    ranked = rank_candidates_v2(facts)
    errors = selection_override_errors(override, ranked, allowed_sources or {"user-current-turn"})
    if errors or not override:
        return (ranked[0] if ranked else ""), errors
    return str(override["selected_layout"]).upper(), []
