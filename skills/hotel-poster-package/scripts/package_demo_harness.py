#!/usr/bin/env python3
"""Fail-closed route and asset-fidelity harness for standalone Package demos."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import time
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ROUTE_MODEL = ROOT / "scripts/package_route_model.py"
HTML_VALIDATOR = ROOT / "scripts/validate_package_html.py"
ROUTE_VALIDATOR = ROOT / "scripts/validate_package_route_v2.py"

LAYOUT_ASSETS = {
    "A": "package-A-yuemushan.html", "B": "package-B-qiuye.html", "C": "package-C-feizhu.html",
    "D": "package-D-changxing.html", "E": "package-E-shanxuepan.html", "F": "package-F-wangshanxue.html",
    "G": "package-G-conglaiman.html", "H": "package-H-heikuang.html",
    "H-STORE-HEADER": "package-H-store-header.html", "I": "package-I-region.html",
    "I-DESTINATION": "package-I-destination.html", "J": "package-J-compact-price.html",
    "K": "package-K-store-benefits-split.html", "L": "package-L-p10-single-price-roomlist.html",
    "M": "package-M-p11-side-benefits.html", "N": "package-N-dense-exchange-split.html"
}

PROTECTED_PROPERTIES = {
    "width", "max-width", "min-width", "height", "max-height", "min-height", "display",
    "grid-template-columns", "grid-template-rows", "flex", "flex-direction", "align-items",
    "justify-content", "gap", "row-gap", "column-gap", "padding", "padding-top", "padding-right",
    "padding-bottom", "padding-left", "margin", "margin-top", "margin-right", "margin-bottom",
    "margin-left", "font", "font-size", "font-weight", "line-height", "letter-spacing", "white-space",
    "overflow", "border-radius"
}


class AssetRoleCoreParser(__import__("html.parser").parser.HTMLParser):
    """Build a small DOM tree for role-scoped class and relationship discovery."""

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.nodes: list[dict[str, Any]] = []
        self.stack: list[int] = []
        self.role_roots: dict[str, list[int]] = {"price-room": [], "benefits": [], "rules": []}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        parent = self.stack[-1] if self.stack else None
        node = {
            "parent": parent,
            "children": [],
            "classes": tuple(str(values.get("class") or "").split()),
            "role": values.get("data-package-role"),
        }
        index = len(self.nodes)
        self.nodes.append(node)
        if parent is not None:
            self.nodes[parent]["children"].append(index)
        role = values.get("data-package-role")
        if role in self.role_roots:
            self.role_roots[role].append(index)
        if tag.lower() not in self.VOID:
            self.stack.append(index)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        if self.stack:
            self.stack.pop()

    def subtree(self, root: int) -> list[int]:
        found: list[int] = []
        pending = [root]
        while pending:
            current = pending.pop()
            found.append(current)
            pending.extend(reversed(self.nodes[current]["children"]))
        return found

    def role_classes(self, role: str) -> set[str]:
        return {
            name
            for root in self.role_roots.get(role, [])
            for index in self.subtree(root)
            for name in self.nodes[index]["classes"]
        }

    def structural_signatures(self, roles: set[str]) -> list[dict[str, Any]]:
        signatures: set[tuple[str, tuple[str, ...], tuple[tuple[str, ...], ...]]] = set()
        for role in roles:
            for root in self.role_roots.get(role, []):
                for index in self.subtree(root):
                    parent_classes = tuple(sorted(self.nodes[index]["classes"]))
                    if not parent_classes:
                        continue
                    child_classes = sorted({
                        tuple(sorted(self.nodes[child]["classes"]))
                        for child in self.nodes[index]["children"]
                        if self.nodes[child]["classes"]
                    })
                    if child_classes:
                        signatures.add((role, parent_classes, tuple(child_classes)))
        return [
            {"role": role, "parent_classes": list(parent), "child_class_sets": [list(child) for child in children]}
            for role, parent, children in sorted(signatures)
        ]


def selected_asset_core_classes(asset_html: str, layout: str, style_variant: str, facts: dict[str, Any]) -> tuple[list[str], str]:
    parser = AssetRoleCoreParser()
    parser.feed(asset_html)
    required_roles = {"price-room"}
    if (facts.get("benefits") or {}).get("scope") != "none":
        required_roles.add("benefits")
    if (facts.get("rules") or {}).get("scope") != "none":
        required_roles.add("rules")
    missing = sorted(role for role in required_roles if not parser.role_classes(role))
    if missing:
        raise ValueError(f"selected asset lacks self-declared core role classes: {missing}")
    classes = sorted({name for role in required_roles for name in parser.role_classes(role)})
    return classes, "selected-asset-role-roots"


def selected_asset_structure(asset_html: str, facts: dict[str, Any]) -> list[dict[str, Any]]:
    parser = AssetRoleCoreParser(); parser.feed(asset_html)
    required_roles = {"price-room"}
    if (facts.get("benefits") or {}).get("scope") != "none": required_roles.add("benefits")
    if (facts.get("rules") or {}).get("scope") != "none": required_roles.add("rules")
    return parser.structural_signatures(required_roles)


def structure_errors(html: str, signatures: list[dict[str, Any]]) -> list[str]:
    parser = AssetRoleCoreParser(); parser.feed(html)
    errors: list[str] = []
    for signature in signatures:
        role = signature["role"]
        parent_required = set(signature["parent_classes"])
        children_required = [set(value) for value in signature["child_class_sets"]]
        matched = False
        for root in parser.role_roots.get(role, []):
            for index in parser.subtree(root):
                node = parser.nodes[index]
                if not parent_required.issubset(node["classes"]):
                    continue
                actual_children = [set(parser.nodes[child]["classes"]) for child in node["children"]]
                if all(any(required.issubset(actual) for actual in actual_children) for required in children_required):
                    matched = True
                    break
            if matched: break
        if not matched:
            parent_label = "." + ".".join(signature["parent_classes"])
            child_label = ", ".join("." + ".".join(value) for value in signature["child_class_sets"])
            errors.append(f"asset structure: {role} requires {parent_label} to directly contain {child_label}")
    return errors


def load_module(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if not spec or not spec.loader:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ROUTE = load_module(ROUTE_MODEL, "package_route_model_for_demo_harness")
HTML_CHECK = load_module(HTML_VALIDATOR, "package_html_validator_for_demo_harness")

STRUCTURAL_COPY = {
    "套餐详情", "价格", "房型", "门店&房型", "权益", "规则",
    "[住]", "[食]", "[享]", "住", "食", "享", "元起"
}


class VisibleCopyParser(__import__("html.parser").parser.HTMLParser):
    """Collect rendered text while ignoring head/script/style and hidden example DOM."""
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True); self.skip_depth = 0; self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        void = tag.lower() in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
        values = dict(attrs)
        if (self.skip_depth or tag.lower() in {"head", "script", "style", "template"} or "hidden" in values or values.get("aria-hidden") == "true") and not void:
            self.skip_depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        return

    def handle_endtag(self, tag: str) -> None:
        if self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if not self.skip_depth and data.strip(): self.text.append(data.strip())


def compact_copy(value: str) -> str:
    return re.sub(r"[\s\u200b\ufeff]+", "", value).replace("（", "(").replace("）", ")")


def source_copy_errors(html: str, source_pdf: pathlib.Path) -> list[str]:
    completed = subprocess.run(["pdftotext", "-layout", str(source_pdf), "-"], capture_output=True, text=True, check=False)
    if completed.returncode:
        return ["cannot extract source PDF text for copy-fidelity validation"]
    source = compact_copy(completed.stdout)
    parser = VisibleCopyParser(); parser.feed(html)
    errors: list[str] = []
    for fragment in parser.text:
        normalized = compact_copy(fragment)
        if not normalized or normalized in STRUCTURAL_COPY or normalized in source:
            continue
        errors.append(f"invented or rewritten visible copy not found in source PDF: {fragment!r}")
    return errors


def source_completeness_errors(html: str, facts: dict[str, Any]) -> list[str]:
    """Reject source-backed benefit/rule items that disappeared from final HTML."""
    parser = VisibleCopyParser(); parser.feed(html)
    rendered = compact_copy("".join(parser.text))
    errors: list[str] = []
    for kind in ("benefits", "rules"):
        block = facts.get(kind) or {}
        items = list(block.get("shared_items") or block.get("items") or [])
        for binding in block.get("bindings") or []:
            if isinstance(binding, dict):
                items.extend(binding.get("items") or [])
        for item in items:
            label = str(item.get("label", "")).strip() if isinstance(item, dict) else ""
            if label and compact_copy(label) not in rendered:
                errors.append(f"final HTML is missing source-backed {kind} item: {label!r}")
    return errors


def independent_route_errors(plan_path: pathlib.Path, html_path: pathlib.Path) -> list[str]:
    """Run the existing independent PDF route/ownership validator for a standalone plan."""
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    route = dict(plan.get("route") or {})
    facts = plan.get("source_facts_v2") or {}
    route["source_facts_v2"] = facts
    if not ROUTE.validate_source_facts_v2(facts):
        route["relation_signature"] = ROUTE.relation_signature(facts)
    wrapper = {"modules": [{"id": "package-main", "package_route": route}]}
    with tempfile.TemporaryDirectory() as raw:
        root = pathlib.Path(raw)
        adapter = root / "asset-plan.json"
        report = root / "route-report.json"
        adapter.write_text(json.dumps(wrapper, ensure_ascii=False), encoding="utf-8")
        completed = subprocess.run([
            sys.executable, str(ROUTE_VALIDATOR), "--pdf", str(pathlib.Path(plan["source_pdf"]).expanduser().resolve()),
            "--plan", str(adapter), "--module-id", "package-main", "--html", str(html_path), "--report", str(report),
        ], capture_output=True, text=True, check=False)
        if completed.returncode == 0:
            return []
        if report.is_file():
            payload = json.loads(report.read_text(encoding="utf-8"))
            return [f"independent PDF route check: {error}" for error in payload.get("errors", [])]
        return ["independent PDF route check could not run"]


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_html_with_css(path: pathlib.Path) -> tuple[str, str]:
    html = path.read_text(encoding="utf-8")
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.I | re.S))
    for href in re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']([^"\']+)', html, re.I):
        linked = (path.parent / href).resolve()
        if linked.is_file():
            css += "\n" + linked.read_text(encoding="utf-8")
    return html, css


def declarations(css: str, class_name: str) -> dict[str, str]:
    result: dict[str, str] = {}
    token = re.compile(rf"(?<![\w-])\.{re.escape(class_name)}(?![\w-])")
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css, re.S):
        if not token.search(match.group(1)):
            continue
        for item in match.group(2).split(";"):
            if ":" not in item:
                continue
            prop, value = item.split(":", 1)
            prop = prop.strip().lower()
            if prop in PROTECTED_PROPERTIES:
                result[prop] = re.sub(r"\s+", " ", value.strip())
    return result


def materialize_route(plan: dict[str, Any]) -> list[str]:
    """Populate deterministic route evidence before freeze; reject retired inputs."""
    errors: list[str] = []
    if "source_facts" in plan:
        errors.append("source_facts is retired; use source_facts_v2 only")
    facts = plan.get("source_facts_v2")
    facts_errors = ROUTE.validate_source_facts_v2(facts)
    if facts_errors:
        return facts_errors
    route = plan.setdefault("route", {})
    if not isinstance(route, dict):
        return ["route must be an object"]
    for key in ("eligible_layouts", "recommended_layout", "price_room_binding", "benefit_scope", "container_relationship"):
        if key in route:
            errors.append(f"{key} is retired; source_facts_v2 and the Package registry are authoritative")
    assessment = route.get("candidate_assessment")
    if isinstance(assessment, list):
        for index, item in enumerate(assessment):
            if isinstance(item, dict) and "priority" in item:
                errors.append(f"candidate_assessment[{index}].priority is retired; ranked_candidates owns order")
            if isinstance(item, dict) and "status" in item:
                errors.append(f"candidate_assessment[{index}].status is retired; selection comes from ranked_candidates plus an optional recorded override")
    relation = ROUTE.relation_signature(facts)
    ranked = ROUTE.rank_candidates_v2(facts)
    generated_assessment = ROUTE.candidate_assessment_v2(facts)
    selected_layout, override_errors = ROUTE.selected_layout_v2(
        facts,
        route.get("selection_override"),
        {"user-current-turn"},
    )
    errors.extend(override_errors)
    generated = {
        "relation_signature": relation,
        "ranked_candidates": ranked,
        "candidate_assessment": generated_assessment,
        "selected_layout": selected_layout,
    }
    for key, expected in generated.items():
        if key in route and route[key] != expected:
            errors.append(f"{key} is derived and differs from the v2 route model; remove the manual value and freeze again")
        route[key] = expected
    try:
        candidate_assets = [str(path) for path in ROUTE.candidate_asset_paths(facts)]
    except ValueError as exc:
        errors.append(str(exc))
        candidate_assets = []
    if "candidate_assets_read" in plan and plan["candidate_assets_read"] != candidate_assets:
        errors.append("candidate_assets_read is generated by the harness; remove the manual value and freeze again")
    plan["candidate_assets_read"] = candidate_assets
    style_variant = str(plan.get("style_variant", "default")).strip().lower()
    selected_layout = generated["selected_layout"]
    if selected_layout:
        try:
            selected = ROUTE.registered_family_asset(selected_layout, style_variant)
        except ValueError as exc:
            errors.append(str(exc))
            selected = None
        if style_variant == "default":
            choices = ROUTE.default_family_assets(selected_layout)
            if len(choices) == 1:
                selected = choices[0]
            elif not plan.get("selected_asset"):
                errors.append(
                    f"layout {selected_layout} has multiple complete base assets; selected_asset must choose one of "
                    f"{[str(path) for path in choices]}"
                )
        if selected is not None:
            expected_selected = str(selected)
            if "selected_asset" in plan and str(pathlib.Path(plan["selected_asset"]).expanduser().resolve()) != expected_selected:
                errors.append("selected_asset differs from the registered complete family selected by the route")
            plan["selected_asset"] = expected_selected
    return errors


def route_errors(plan: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if plan.get("version") != 2:
        errors.append("package demo plan version must be 2")
    for key in ("style_variant", "source_pdf", "source_facts_v2", "route", "target_html"):
        if key not in plan:
            errors.append(f"missing required plan field: {key}")
    allowed_theme = {"color", "background", "background-color", "border-color", "box-shadow"}
    invalid_theme = set(plan.get("theme_adaptable_properties") or []) - allowed_theme
    if invalid_theme:
        errors.append(f"theme_adaptable_properties contains protected/non-theme properties: {sorted(invalid_theme)}")
    for index, item in enumerate(plan.get("property_overrides") or []):
        if not isinstance(item, dict) or not all(item.get(k) for k in ("selector", "property", "reason", "source", "quote")):
            errors.append(f"property_overrides[{index}] must include selector/property/reason/source/quote")
        elif item.get("source") != "user-current-turn":
            errors.append(f"property_overrides[{index}].source must be user-current-turn")
    errors.extend(materialize_route(plan))
    facts = plan.get("source_facts_v2") or {}
    rules = facts.get("rules") or {}
    if rules.get("scope") != "none" and not (rules.get("items") or rules.get("bindings")):
        errors.append("source_facts_v2.rules must list source-backed items or bindings when rules are present")
    errors.extend(ROUTE.family_registry_errors())
    if errors:
        return errors
    route = plan.get("route") or {}
    derived = ROUTE.derive_candidates_v2(plan["source_facts_v2"])
    ranked = ROUTE.rank_candidates_v2(plan["source_facts_v2"])
    if [str(v).upper() for v in route.get("ranked_candidates", [])] != ranked:
        errors.append(f"ranked_candidates differs from route model: expected {ranked}")
    assessments = route.get("candidate_assessment") or []
    assessed = {str(item.get("layout", "")).upper() for item in assessments if isinstance(item, dict)}
    if assessed != derived:
        errors.append("candidate_assessment must cover every ranked candidate exactly once")
    for item in assessments:
        if not isinstance(item, dict) or not str(item.get("layout", "")).strip() or not str(item.get("reason", "")).strip():
            errors.append("every candidate assessment needs layout and a non-empty reason")
    selected_layout = str(route.get("selected_layout", "")).upper()
    style_variant = str(plan.get("style_variant", "default")).strip().lower()
    if style_variant not in {"default", "oriental", "wild-luxury"}:
        errors.append("style_variant must be default, oriental or wild-luxury")
    resolved_layout, override_errors = ROUTE.selected_layout_v2(
        plan["source_facts_v2"], route.get("selection_override"), {"user-current-turn"}
    )
    errors.extend(override_errors)
    if not ranked or selected_layout != resolved_layout:
        errors.append("selected_layout must equal the default first candidate or the valid recorded selection_override")
    expected_reads = set(ROUTE.candidate_asset_paths(plan["source_facts_v2"]))
    actual_reads = {pathlib.Path(value).expanduser().resolve() for value in plan.get("candidate_assets_read", [])}
    if actual_reads != expected_reads:
        errors.append("candidate_assets_read must contain the exact HTML asset for every eligible layout")
    selected_asset = pathlib.Path(plan.get("selected_asset", "")).expanduser().resolve()
    registered = None
    if style_variant in {"default", "oriental", "wild-luxury"}:
        try:
            registered = ROUTE.registered_family_asset(selected_layout, style_variant)
        except ValueError as exc:
            errors.append(str(exc))
    default_choices = ROUTE.default_family_assets(selected_layout) if style_variant == "default" else []
    expected_choices = [registered] if registered is not None else default_choices
    if style_variant == "default" or registered is not None:
        if selected_asset not in expected_choices:
            errors.append(f"selected_asset must be one of {[str(path) for path in expected_choices]}")
        elif selected_asset.is_file():
            try:
                selected_asset_core_classes(
                    selected_asset.read_text(encoding="utf-8"),
                    selected_layout,
                    style_variant,
                    plan["source_facts_v2"],
                )
            except ValueError as exc:
                errors.append(str(exc))
    return errors


def freeze(plan_path: pathlib.Path) -> int:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    errors = route_errors(plan)
    source_pdf = pathlib.Path(plan.get("source_pdf", "")).expanduser().resolve()
    target_html = pathlib.Path(plan.get("target_html", "")).expanduser().resolve()
    if not source_pdf.is_file(): errors.append("source_pdf does not exist")
    if target_html.exists(): errors.append("target_html already exists; freeze must run before HTML is written")
    if errors:
        print("\n".join(f"[FAIL] {error}" for error in errors)); return 2
    selected_layout = str(plan["route"]["selected_layout"]).upper()
    selected_asset = pathlib.Path(plan["selected_asset"]).expanduser().resolve()
    selected_asset_html, asset_css = read_html_with_css(selected_asset)
    style_variant = str(plan.get("style_variant", "default")).strip().lower()
    try:
        core, core_source = selected_asset_core_classes(
            selected_asset_html, selected_layout, style_variant, plan["source_facts_v2"]
        )
    except ValueError as exc:
        print(f"[FAIL] {exc}"); return 2
    missing_core = [name for name in core if not re.search(rf'class=["\'][^"\']*\b{re.escape(name)}\b', selected_asset.read_text(encoding="utf-8"), re.I)]
    if missing_core:
        print(f"[FAIL] selected asset lacks registered core classes: {missing_core}"); return 2
    plan["frozen"] = {
        "frozen_at_ns": time.time_ns(), "source_pdf_sha256": sha256(source_pdf),
        "candidate_asset_sha256": {str(pathlib.Path(p).expanduser().resolve()): sha256(pathlib.Path(p).expanduser().resolve()) for p in plan["candidate_assets_read"]},
        "selected_asset_sha256": sha256(selected_asset), "core_classes": core, "core_classes_source": core_source,
        "protected_css": {name: declarations(asset_css, name) for name in core},
        "structural_signatures": selected_asset_structure(selected_asset_html, plan["source_facts_v2"])
    }
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[ok] package demo plan frozen: {plan_path}")
    return 0


def validate(plan_path: pathlib.Path, html_path: pathlib.Path, report_path: pathlib.Path | None) -> int:
    plan = json.loads(plan_path.read_text(encoding="utf-8")); errors = route_errors(plan); checks: list[str] = []
    frozen = plan.get("frozen") or {}
    if not frozen: errors.append("plan is not frozen")
    if html_path.resolve() != pathlib.Path(plan.get("target_html", "")).expanduser().resolve(): errors.append("html path differs from frozen target_html")
    if html_path.exists() and frozen and html_path.stat().st_mtime_ns <= int(frozen.get("frozen_at_ns", 0)): errors.append("HTML must be written after plan freeze")
    selected_asset = pathlib.Path(plan.get("selected_asset", "")).expanduser().resolve()
    if selected_asset.is_file() and frozen.get("selected_asset_sha256") != sha256(selected_asset): errors.append("selected asset changed after freeze")
    if not html_path.is_file(): errors.append("target HTML does not exist")
    else:
        html, css = read_html_with_css(html_path)
        if str(selected_asset) not in html: errors.append("HTML must cite the exact selected asset path in ASSET-SOURCE")
        for name in frozen.get("core_classes", []):
            if not re.search(rf'class=["\'][^"\']*\b{re.escape(name)}\b', html, re.I): errors.append(f"missing selected asset core class: {name}")
        errors.extend(structure_errors(html, frozen.get("structural_signatures") or []))
        overrides = {(item.get("selector"), item.get("property")) for item in plan.get("property_overrides", []) if isinstance(item, dict)}
        for name, expected in (frozen.get("protected_css") or {}).items():
            actual = declarations(css, name)
            for prop, value in expected.items():
                if (f".{name}", prop) in overrides: continue
                if actual.get(prop) != value: errors.append(f"asset fidelity: .{name} {prop} expected {value!r}, got {actual.get(prop)!r}")
        errors.extend(HTML_CHECK.validate(html_path))
        source_pdf = pathlib.Path(plan.get("source_pdf", "")).expanduser().resolve()
        if source_pdf.is_file(): errors.extend(source_copy_errors(html, source_pdf))
        errors.extend(source_completeness_errors(html, plan.get("source_facts_v2") or {}))
        if not errors:
            errors.extend(independent_route_errors(plan_path, html_path))
        if not errors: checks.extend(["route candidates fully assessed", "selected asset hash locked", "core DOM classes preserved", "protected geometry/typography/spacing preserved", "package HTML validator passed"])
    report = {"status": "passed" if not errors else "failed", "errors": errors, "checks": checks, "plan": str(plan_path), "html": str(html_path)}
    if report_path: report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("[ok] package demo harness passed" if not errors else "\n".join(f"[FAIL] {error}" for error in errors))
    return 0 if not errors else 2


def main() -> int:
    parser = argparse.ArgumentParser(); sub = parser.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("freeze"); f.add_argument("--plan", required=True)
    v = sub.add_parser("validate"); v.add_argument("--plan", required=True); v.add_argument("--html", required=True); v.add_argument("--report")
    args = parser.parse_args()
    if args.cmd == "freeze": return freeze(pathlib.Path(args.plan).expanduser().resolve())
    return validate(pathlib.Path(args.plan).expanduser().resolve(), pathlib.Path(args.html).expanduser().resolve(), pathlib.Path(args.report).expanduser().resolve() if args.report else None)


if __name__ == "__main__": raise SystemExit(main())
