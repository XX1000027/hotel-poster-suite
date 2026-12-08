#!/usr/bin/env python3
"""Freeze and validate hotel-poster asset contracts.

The harness is deliberately fail-closed. A plan is frozen before rendering, then
the final HTML is checked against the selected asset DOM/CSS contracts. Theme
colors are adaptable; geometry, typography, spacing and information structure
are protected unless a property-level override is declared in the frozen plan.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import importlib.util
from html.parser import HTMLParser
import json
import pathlib
import re
import subprocess
import struct
import sys
import tempfile
import time
from typing import Any
from urllib.parse import unquote, urlparse

from PIL import Image

from skill_gate_contract import coverage as gate_coverage
from skill_gate_contract import discover as discover_gate_contracts
from skill_gate_contract import frozen_entries as frozen_gate_entries
from skill_gate_contract import sha256 as gate_sha256
from skill_gate_contract import requires_zone1_opener
from poster_render_validator import expected_oriental_modules, oriental_coverage_errors
from verify_pdf_content import plan_evidence_errors
from export_provenance import export_provenance_errors
from source_sync import synchronize_sources, package_price_rows


ASSET_COMMENT_RE = re.compile(
    r"ASSET-SOURCE:\s*(?P<asset>.*?)\s*\|\s*reused:\s*(?P<reused>.*?)\s*\|\s*adapted:\s*(?P<adapted>.*?)\s*-->",
    re.IGNORECASE | re.DOTALL,
)
COMMENT_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
CLASS_RE = re.compile(r"\.([A-Za-z_][\w-]*)")
COLOR_VALUE_RE = re.compile(
    r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)|var\([^)]*\)",
    re.IGNORECASE,
)
GRADIENT_FUNCTION_RE = re.compile(
    r"\b((?:repeating-)?(?:linear|radial|conic)-gradient)\s*\(",
    re.IGNORECASE,
)

DEFAULT_POLICY = pathlib.Path(__file__).resolve().parents[1] / "references/asset-contract-policy.json"
DEFAULT_FULL_POSTER_CONTRACT = pathlib.Path(__file__).resolve().parents[1] / "references/full-poster-contract.json"
ORIENTAL_PACKAGE_STYLE = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/references/oriental-package-style.md"
ORIENTAL_PACKAGE_HEADER = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/oriental-package-header-component.css"
ORIENTAL_PACKAGE_FONT = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/SkyHeartClearSerifSC-Regular.ttf"
ORIENTAL_TITLE_ACCENT = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/assets/oriental-module-title-accent.css"
ORIENTAL_THEME = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/assets/oriental-theme.css"
ORIENTAL_HERO_STYLE = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/references/oriental-hero-style.md"
ORIENTAL_ROOMS_REFERENCE = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-rooms/assets/oriental/rooms-reference.html"
STANDARD_ROOMS_MANIFEST = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-rooms/assets/standard/manifest.json"
ORIENTAL_NOTICE_REFERENCE = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-notice/assets/oriental/notice-reference.html"
PACKAGE_ROUTE_MODEL = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/scripts/package_route_model.py"
ORIENTAL_ZONE1_S1_ASSET = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-zone1-narrative/assets/zone1-oriental-s1-double-landscape.html"
ORIENTAL_ZONE1_MIXED_ASSET = ORIENTAL_ZONE1_S1_ASSET.with_name("zone1-oriental-s1-landscape-triple-portrait.html")
ORIENTAL_ZONE1_RECIPES = {"oriental-s1-double-landscape": (ORIENTAL_ZONE1_S1_ASSET, {"landscape": 2, "portrait": 0}), "oriental-s1-landscape-triple-portrait": (ORIENTAL_ZONE1_MIXED_ASSET, {"landscape": 1, "portrait": 3})}
ORIENTAL_ZONE1_S1_CLASSES = {
    "oriental-s1", "zone1-opener", "zone1-opener__title", "opener__name",
    "visual", "photo-stack", "photo", "photo--top", "photo--bottom", "spring",
    "side", "side--left", "side--right", "side__title", "side__rule", "side__dot",
    "section-copy", "section-copy__body",
}
ORIENTAL_ZONE1_S1_SELECTORS = {
    ".oriental-s1", ".zone1-opener", ".zone1-opener__title", ".opener__name",
    ".oriental-s1 [data-oriental-title]::before", ".oriental-s1 [data-oriental-title]::after",
    ".visual", ".photo-stack", ".photo", ".photo--top", ".photo--bottom", ".spring",
    ".side", ".side--left", ".side--right", ".side__title", ".side__rule", ".side__dot",
    ".section-copy", ".section-copy__body",
}
ORIENTAL_ZONE1_S1_CHAINS = {
    "oriental-s1>zone1-opener>opener__name",
    "oriental-s1>visual>photo-stack>photo--top",
    "oriental-s1>visual>photo-stack>spring",
    "oriental-s1>visual>photo-stack>photo--bottom",
    "oriental-s1>visual>side--left>side__title",
    "oriental-s1>visual>side--left>side__rule",
    "oriental-s1>visual>side--left>side__dot",
    "oriental-s1>visual>side--right>side__title",
    "oriental-s1>visual>side--right>side__rule",
    "oriental-s1>visual>side--right>side__dot",
    "oriental-s1>section-copy>section-copy__body",
}
VALIDATOR = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
POSTER_VALIDATOR = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-validator.py"
RENDER_VALIDATOR = pathlib.Path(__file__).resolve().parent / "poster_render_validator.py"
PACKAGE_ROUTE_VALIDATOR = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/scripts/validate_package_route_v2.py"
INTEGRITY_VALIDATOR = pathlib.Path(__file__).resolve().parent / "validate_integrity_contract.py"
TOURING_RUN_VALIDATOR = (
    pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/touring-hero/scripts/validate_touring_run.py"
)
HERO_BITMAP_OCR_VALIDATOR = (
    pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/touring-hero/scripts/validate_hero_bitmap_ocr.py"
)
HERO_OVERLAY_REGISTRY = (
    pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/touring-hero/prompts/overlay-slots.json"
)


def load_json(path: pathlib.Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def dump_json(path: pathlib.Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolved_file_reference(raw: str, html_path: pathlib.Path) -> pathlib.Path | None:
    """Resolve an HTML/CSS local file reference without accepting remote URLs."""
    value = unquote(raw.strip().strip("\"'"))
    parsed = urlparse(value)
    if parsed.scheme in {"http", "https", "data"}:
        return None
    if parsed.scheme == "file":
        value = parsed.path
    else:
        value = value.split("#", 1)[0].split("?", 1)[0]
    if not value:
        return None
    path = pathlib.Path(value).expanduser()
    if not path.is_absolute():
        path = html_path.parent / path
    return path.resolve()


def html_local_file_references(html: str, html_path: pathlib.Path) -> set[pathlib.Path]:
    """Collect local src/href and CSS url(...) targets from final poster HTML."""
    raw_values = re.findall(
        r"\b(?:src|href)\s*=\s*[\"']([^\"']+)[\"']|url\(\s*[\"']?([^\"')]+)",
        html,
        re.IGNORECASE,
    )
    paths: set[pathlib.Path] = set()
    for attribute_value, css_value in raw_values:
        resolved = resolved_file_reference(attribute_value or css_value, html_path)
        if resolved is not None:
            paths.add(resolved)
    return paths


def inline_background_image_reference(style: str) -> str | None:
    """Return the first inline background-image url, if present."""
    match = re.search(
        r"background-image\s*:\s*url\(\s*(?:[\"']([^\"']+)[\"']|([^\s)]+))\s*\)",
        style,
        re.IGNORECASE,
    )
    return (match.group(1) or match.group(2)).strip() if match else None


def validate_hero_touring_run(
    plan: dict[str, Any],
    *,
    require_frozen_hashes: bool = False,
) -> tuple[list[str], dict[str, pathlib.Path | str]]:
    """Verify that the selected Hero belongs to one passed Touring run."""
    errors: list[str] = []
    evidence = plan.get("hero_touring_run")
    if not isinstance(evidence, dict):
        return ["hero_touring_run must be an object for a Touring-generated Hero"], {}

    paths: dict[str, pathlib.Path] = {}
    for key in ("run_file", "validation_report", "selected_output"):
        raw = evidence.get(key)
        declared = pathlib.Path(str(raw)).expanduser() if raw else pathlib.Path()
        path = declared.resolve() if raw else pathlib.Path()
        if not raw or not declared.is_absolute() or not path.is_file():
            errors.append(f"hero_touring_run.{key} must be an existing absolute file")
        else:
            paths[key] = path
    selected_id = evidence.get("selected_result_id")
    if not isinstance(selected_id, str) or not selected_id:
        errors.append("hero_touring_run.selected_result_id is required")
    if not evidence.get("output_sha256"):
        errors.append("hero_touring_run.output_sha256 is required")
    if errors:
        return errors, {**paths, "selected_result_id": str(selected_id or "")}

    run = load_json(paths["run_file"])
    report = load_json(paths["validation_report"])
    contract_path = pathlib.Path(str(run.get("contract_file", ""))).expanduser().resolve()
    contract = load_json(contract_path) if contract_path.is_file() else {}
    route = contract.get("hero_template_route")
    route = route if isinstance(route, dict) else {}
    layout_selected = (
        route.get("layout_match") not in (None, "", "none", False)
        or bool(contract.get("layout_asset_manifest"))
        or bool(contract.get("layout_asset_bundle"))
        or bool(route.get("layout_asset_manifest"))
        or bool(route.get("layout_asset_bundle"))
    )
    if layout_selected:
        raw_layout_report = evidence.get("layout_validation_report")
        declared_layout_report = (
            pathlib.Path(str(raw_layout_report)).expanduser()
            if raw_layout_report
            else pathlib.Path()
        )
        layout_report_path = (
            declared_layout_report.resolve() if raw_layout_report else pathlib.Path()
        )
        if (
            not raw_layout_report
            or not declared_layout_report.is_absolute()
            or not layout_report_path.is_file()
        ):
            errors.append(
                "hero_touring_run.layout_validation_report must be an existing absolute file; "
                "layout validator was not run"
            )
        else:
            paths["layout_validation_report"] = layout_report_path
            layout_report = load_json(layout_report_path)
            if run.get("layout_validation_report") != str(layout_report_path):
                errors.append(
                    "hero_touring_run.layout_validation_report differs from Touring run"
                )
            if layout_report.get("status") != "passed":
                errors.append("Hero layout validation report status must be passed")
            if layout_report.get("image_sha256") != sha256(paths["selected_output"]):
                errors.append(
                    "Hero layout validation report is stale for the selected output"
                )
    if not TOURING_RUN_VALIDATOR.is_file():
        errors.append(f"Touring run validator is missing: {TOURING_RUN_VALIDATOR}")
    else:
        with tempfile.TemporaryDirectory(prefix="full-poster-touring-run-") as temp_dir:
            fresh_report = pathlib.Path(temp_dir) / "touring-run-validation.json"
            code, output = run_command([
                sys.executable,
                str(TOURING_RUN_VALIDATOR),
                "--run",
                str(paths["run_file"]),
                "--report",
                str(fresh_report),
            ])
            if code != 0:
                errors.append(f"Touring run validator failed independently: {output}")
    if run.get("version") != 2:
        errors.append("hero_touring_run run.version must equal 2")
    if report.get("status") != "passed":
        errors.append("hero_touring_run validation report status must be passed")
    if report.get("run_file") != str(paths["run_file"]):
        errors.append("hero_touring_run validation report points to a different run file")
    if report.get("run_sha256") != sha256(paths["run_file"]):
        errors.append("hero_touring_run validation report is stale for the current run")
    if report.get("selected_result_id") != selected_id:
        errors.append("hero_touring_run selected_result_id differs from validation report")

    selected_result = next(
        (
            item
            for item in run.get("results", [])
            if isinstance(item, dict) and item.get("id") == selected_id
        ),
        None,
    )
    if selected_result is None:
        errors.append("hero_touring_run selected_result_id is absent from run.results")
    else:
        run_output = pathlib.Path(str(selected_result.get("output_file", ""))).expanduser().resolve()
        if run_output != paths["selected_output"]:
            errors.append("hero_touring_run selected_output differs from the selected run result")
        actual_output_hash = sha256(paths["selected_output"])
        if selected_result.get("sha256") != actual_output_hash:
            errors.append("hero_touring_run selected result hash is stale")
        if evidence.get("output_sha256") != actual_output_hash:
            errors.append("hero_touring_run output_sha256 differs from selected output")

    prompt_contract = plan.get("hero_prompt_contract")
    if isinstance(prompt_contract, dict):
        bindings = (
            ("file", "prompt_file"),
            ("contract_file", "contract_file"),
            ("validation_report", "prompt_validation_report"),
        )
        for plan_key, run_key in bindings:
            left = pathlib.Path(str(prompt_contract.get(plan_key, ""))).expanduser().resolve()
            right = pathlib.Path(str(run.get(run_key, ""))).expanduser().resolve()
            if left != right:
                errors.append(
                    f"hero_touring_run {run_key} differs from hero_prompt_contract.{plan_key}"
                )

    hero_image = plan.get("preflight", {}).get("hero_image", {})
    source_file = hero_image.get("source_file") if isinstance(hero_image, dict) else None
    if not source_file:
        errors.append("preflight.hero_image.source_file is required for a Touring-generated Hero")
    else:
        declared_source = pathlib.Path(str(source_file)).expanduser()
        if not declared_source.is_absolute():
            errors.append(
                "preflight.hero_image.source_file must be an absolute file for a Touring-generated Hero"
            )
        elif declared_source.resolve() != paths["selected_output"]:
            errors.append("preflight.hero_image.source_file differs from hero_touring_run.selected_output")
    if isinstance(hero_image, dict) and hero_image.get("source_sha256") != sha256(paths["selected_output"]):
        errors.append("preflight.hero_image.source_sha256 differs from selected Touring output")

    if require_frozen_hashes:
        frozen_bindings = [
            ("run_file", "run_file_sha256"),
            ("validation_report", "validation_report_sha256"),
            ("selected_output", "selected_output_sha256"),
        ]
        if layout_selected:
            frozen_bindings.append(
                ("layout_validation_report", "layout_validation_report_sha256")
            )
        for key, frozen_key in frozen_bindings:
            if key not in paths:
                continue
            if evidence.get(frozen_key) != sha256(paths[key]):
                errors.append(f"hero_touring_run.{key} changed after asset-plan freeze")

    return errors, {**paths, "selected_result_id": selected_id}


def png_dimensions(path: pathlib.Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        raise ValueError(f"preview is not a valid PNG with an IHDR header: {path}")
    return struct.unpack(">II", header[16:24])


def normalize_selector(selector: str) -> str:
    selector = re.sub(r"\s+", " ", selector.strip())
    selector = re.sub(r"\s*([>+~])\s*", r"\1", selector)
    return selector


def normalize_value(prop: str, value: str) -> str:
    value = re.sub(r"\s+", " ", value.strip()).lower()
    value = re.sub(r"\s*([,:/])\s*", r"\1", value)
    value = re.sub(r"(?<![0-9])\.(?=[0-9])", "0.", value)
    if prop.startswith("border") and prop not in {"border-color", "border-radius"}:
        value = COLOR_VALUE_RE.sub("<theme-color>", value)
    return value


def gradient_signature(value: str) -> tuple[str, ...]:
    """Preserve gradient geometry while ignoring only literal theme colors.

    Angles, layer count, stop count/positions, sizing and functions remain in
    the signature.  This prevents a two-stop substitute from passing for a
    three-stop source gradient merely because both use linear-gradient().
    """
    normalized = normalize_value("background", value)
    without_colors = COLOR_VALUE_RE.sub("<theme-color>", normalized)
    return tuple([without_colors]) if GRADIENT_FUNCTION_RE.search(value) else tuple()


def asset_selector_closure(
    css: dict[str, dict[str, str]],
    reused_classes: list[str],
    required_selectors: list[str],
) -> list[str]:
    """Return every source selector that participates in reused asset classes.

    Required selectors alone proved too lossy: descendant rules and pseudo
    elements such as ``.layout-split3 .split::before`` could disappear while
    the harness still passed.  The closure freezes those relationships too.
    """
    reused = set(reused_classes)
    selected = {normalize_selector(selector) for selector in required_selectors}
    for selector in css:
        ordered_classes = CLASS_RE.findall(selector)
        if reused.intersection(ordered_classes):
            selected.add(selector)
    return sorted(selected)


def linked_stylesheet_paths(text: str, source_path: pathlib.Path | None) -> list[pathlib.Path]:
    """Resolve local stylesheets linked by an HTML asset.

    Hotel-poster atomic assets such as zone2/f8.html intentionally keep their
    geometry in a sibling CSS file.  The asset contract must include that file
    rather than treating the HTML shell as style-free.
    """
    if source_path is None:
        return []
    paths: list[pathlib.Path] = []
    for tag in re.findall(r"<link\b[^>]*>", text, re.IGNORECASE):
        rel = re.search(r"\brel\s*=\s*([\"'])(.*?)\1", tag, re.IGNORECASE | re.DOTALL)
        href = re.search(r"\bhref\s*=\s*([\"'])(.*?)\1", tag, re.IGNORECASE | re.DOTALL)
        if not rel or not href or "stylesheet" not in rel.group(2).lower().split():
            continue
        raw_href = href.group(2).strip()
        if not raw_href or re.match(r"^(?:https?:|data:|//)", raw_href, re.IGNORECASE):
            continue
        candidate = pathlib.Path(raw_href).expanduser()
        if not candidate.is_absolute():
            candidate = source_path.parent / candidate
        paths.append(candidate.resolve())
    return paths


def parse_css(text: str, source_path: pathlib.Path | None = None) -> dict[str, dict[str, str]]:
    css_parts: list[str] = []
    # Preserve document order: some families put their theme <link> AFTER
    # inline base styles. Loading every link first reverses that cascade.
    for match in re.finditer(r"<style\b[^>]*>(.*?)</style\s*>|<link\b[^>]*>", text, re.DOTALL | re.IGNORECASE):
        if match.group(1) is not None:
            css_parts.append(match.group(1))
        else:
            for stylesheet in linked_stylesheet_paths(match.group(0), source_path):
                if stylesheet.is_file():
                    css_parts.append(stylesheet.read_text(encoding="utf-8"))
    css = "\n".join(css_parts)
    css = COMMENT_RE.sub("", css)
    rules: dict[str, dict[str, str]] = {}
    for match in re.finditer(r"([^{}]+)\{([^{}]*)\}", css, re.DOTALL):
        selectors, body = match.groups()
        declarations: dict[str, str] = {}
        for chunk in body.split(";"):
            if ":" not in chunk:
                continue
            prop, value = chunk.split(":", 1)
            prop = prop.strip().lower()
            if prop:
                declarations[prop] = value.strip()
        for selector in selectors.split(","):
            normalized = normalize_selector(selector)
            if normalized:
                rules.setdefault(normalized, {}).update(declarations)
    return rules


class Node:
    def __init__(
        self,
        classes: set[str],
        parent: "Node | None",
        attrs: dict[str, str | None] | None = None,
    ) -> None:
        self.classes = classes
        self.parent = parent
        self.attrs = attrs or {}
        self.children: list[Node] = []


class DOMParser(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node(set(), None)
        self.stack = [self.root]

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        node = Node(classes, self.stack[-1], attrs_dict)
        self.stack[-1].children.append(node)
        if tag.lower() not in self.VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.stack.pop()

    def handle_endtag(self, tag: str) -> None:
        if len(self.stack) > 1:
            self.stack.pop()


class TextCarrierParser(DOMParser):
    """Read actual text-bearing asset nodes; never scan output HTML for permissions."""
    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1]
        super().handle_starttag(tag, attrs)
        parent.children[-1].tag = tag.lower()

    def handle_data(self, data):
        if data.strip() and not any(getattr(n, 'tag', '') in {'head','style','script','template'} for n in self.stack):
            self.stack[-1].has_text = True


def zone1_text_carriers(plan, contract, body_only=False):
    """Derive section-scoped paths from selected assets; Full Poster owns opener."""
    selectors, errors = set(), []
    selected = [m for m in plan.get('modules', []) if str(m.get('id','')).startswith('zone1-')]
    for module in selected:
        label = module.get('id')
        path = pathlib.Path(str(module.get('asset','')))
        sid = module.get('section_id')
        if not sid or not path.is_file():
            errors.append(f'{label}: text carriers require a section_id and readable selected asset'); continue
        if module.get('asset_sha256') and module['asset_sha256'] != sha256(path):
            errors.append(f'{label}: selected text-carrier asset changed; freeze the reviewed plan again'); continue
        parser = TextCarrierParser(); parser.feed(path.read_text(encoding='utf-8'))
        roots = [n for n in walk(parser.root) if 'data-zone1-section-id' in n.attrs]
        if not roots:
            roots = [n for n in walk(parser.root) if getattr(n, 'tag', '') in {'section', 'article'} and 'data-zone1-layout' in n.attrs]
        if not roots:
            reused = set(module.get('reused_classes', []))
            roots = [n for n in walk(parser.root) if n.classes & reused and not any(p.classes & reused for p in node_ancestors(n))]
        if len(roots) != 1:
            errors.append(f'{label}: cannot derive one selected asset text root, found {len(roots)}'); continue
        root = roots[0]
        prefix = '[data-zone1-section-id=' + json.dumps(str(sid), ensure_ascii=False) + ']'
        for node in walk(root):
            if body_only and not (node.attrs.get('data-copy-slot') == 'body' or 'data-zone1-body' in node.attrs or node.classes & {'section-copy__body', 'body-center-540'}):
                continue
            if not getattr(node,'has_text',False) and 'data-copy-slot' not in node.attrs:
                continue
            lineage = [node, *node_ancestors(node)]
            if any(n.classes & {'zone1-opener','opener','heading'} for n in lineage):
                continue
            chain=[]; current=node
            while current is not root:
                classes=sorted(c for c in current.classes if re.fullmatch(r'[A-Za-z_][\w-]*',c))
                chain.append(''.join('.'+c for c in classes) or current.tag)
                current=current.parent
            # A text-bearing section root would authorize arbitrary descendants.
            if not chain:
                errors.append(f'{label}: text must have its own asset carrier, not the section root'); continue
            selectors.add(prefix + ' > ' + ' > '.join(reversed(chain)))
    if selected and not body_only:
        opener = contract.get('zone1_opener', {})
        selectors.update(str(opener[k]) for k in ('selector','address_selector') if opener.get(k))
        if plan.get('preflight', {}).get('poster_style', {}).get('id') == 'modern':
            selectors.update(['.modern-opener > .opener__address', '.modern-section-footer__labels > span'])
    return sorted(selectors), errors


def node_ancestors(node):
    parent=node.parent
    while parent is not None:
        yield parent
        parent=parent.parent


class ContentContractParser(HTMLParser):
    """Collect exact rendered text for project-frozen Zone1 section wrappers."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.active: dict[str, Any] | None = None
        self.sections: list[dict[str, str | None]] = []
        self.element_classes: list[set[str]] = []
        self.opener_name_seen = False
        self.text_roles: list[int | None] = []

    VOID = DOMParser.VOID

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        # Full Poster owns the single canonical opener, not the narrative subtitle.
        # Do not exempt its entire subtree, aliases alone, or explicitly marked copy.
        is_opener_name = (
            not self.opener_name_seen
            and not self.sections
            and "opener__name" in classes
            and bool(self.element_classes and self.element_classes[-1] & {"zone1-opener", "opener", "heading"})
            and "data-zone1-copy-title" not in attrs_dict
            and not classes & {"section-copy__title", "story-title", "copy-title"}
        )
        if is_opener_name:
            self.opener_name_seen = True
        section_id = attrs_dict.get("data-zone1-section-id")
        if section_id:
            if self.active is not None:
                raise ValueError("nested data-zone1-section-id wrappers are forbidden")
            self.active = {
                "id": section_id,
                "title": attrs_dict.get("data-zone1-section-title"),
                "depth": self.depth,
                "parts": [],
                "title_nodes": 0,
                "role_nodes": [],
            }
        role_index = self.text_roles[-1] if self.text_roles else None
        if self.active is not None:
            role = "opener_name" if is_opener_name else None
            if classes & {"opener__address", "heading__addr"} and not self.sections and self.element_classes and self.element_classes[-1] & {"zone1-opener", "opener", "heading"}:
                role = "opener_address"
            if "data-style-word" in attrs_dict:
                role = "style_word"
            if "side__title" in classes:
                side = next(("left" if "side--left" in c else "right" for c in reversed(self.element_classes) if c & {"side--left", "side--right"}), None)
                if side:
                    role = "side_" + side
            if role and role_index is None:
                role_index = len(self.active["role_nodes"])
                self.active["role_nodes"].append({"role": role, "parts": []})
        if self.active is not None:
            if not is_opener_name and (
                tag.lower() in {"h1", "h2", "h3", "h4", "h5", "h6"}
                or "data-zone1-copy-title" in attrs_dict
                or bool(classes & {"section-copy__title", "story-title", "copy-title"})
            ):
                self.active["title_nodes"] += 1
        if tag.lower() not in self.VOID:
            self.depth += 1
            self.element_classes.append(classes)
            self.text_roles.append(role_index)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        self.depth -= 1
        if self.element_classes:
            self.element_classes.pop()
            self.text_roles.pop()
        if self.active is not None and self.depth == self.active["depth"]:
            self.sections.append({
                "id": self.active["id"],
                "title": self.active["title"],
                "text": "".join(text for _, text in self.active["parts"]),
                "text_parts": self.active["parts"],
                "title_nodes": self.active["title_nodes"],
                "role_nodes": self.active["role_nodes"],
            })
            self.active = None

    def handle_data(self, data: str) -> None:
        if self.active is not None:
            role = self.text_roles[-1] if self.text_roles else None
            self.active["parts"].append((role, data))
            if role is not None:
                self.active["role_nodes"][role]["parts"].append(data)


class PosterThemeTitleParser(HTMLParser):
    """Collect the global poster theme owner and canonical module-title DOM."""

    VOID = DOMParser.VOID

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, dict[str, str | None]]] = []
        self.oriental_poster_roots = 0
        self.package_global_theme_roots = 0
        self.ad_hoc_module_titles = 0
        self.titles: list[dict[str, Any]] = []
        self.active_title: dict[str, Any] | None = None
        self.room_groups: list[str | None] = []
        self.room_root_groups: list[str | None] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if "poster" in classes and attrs_dict.get("data-style-variant") == "oriental":
            self.oriental_poster_roots += 1
        if attrs_dict.get("data-package-group") and attrs_dict.get("data-style-variant") == "oriental":
            self.package_global_theme_roots += 1
        if "module-title" in classes:
            self.ad_hoc_module_titles += 1

        group = next((a.get("data-exchange-group") for _, a in reversed(self.stack)
                      if a.get("data-exchange-group")), None)
        group = attrs_dict.get("data-exchange-group") or group
        if "rooms" in classes:
            self.room_root_groups.append(group)
        if attrs_dict.get("data-copy-module") == "rooms":
            self.room_groups.append(group)
        depth = len(self.stack)
        module = attrs_dict.get("data-module-title")
        if module is not None:
            self.active_title = {
                "module": module,
                "exchange_group": group,
                "tag": tag.lower(),
                "classes": classes,
                "depth": depth,
                "direct_children": [],
                "forced_breaks": 0,
            }
        elif self.active_title is not None and depth == self.active_title["depth"] + 1:
            if "oriental-title-accent" in classes:
                self.active_title["direct_children"].append("accent")
            elif tag.lower() == "h2":
                self.active_title["direct_children"].append("h2")
            elif "section-title__en" in classes:
                self.active_title["direct_children"].append("en")
            else:
                self.active_title["direct_children"].append(f"other:{tag.lower()}")

        if self.active_title is not None and tag.lower() == "br":
            self.active_title["forced_breaks"] += 1

        if tag.lower() not in self.VOID:
            self.stack.append((tag.lower(), attrs_dict))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if not self.stack:
            return
        if (
            self.active_title is not None
            and self.active_title["depth"] == len(self.stack) - 1
            and self.active_title["tag"] == tag.lower()
        ):
            self.titles.append(self.active_title)
            self.active_title = None
        self.stack.pop()


def validate_poster_theme_and_titles(plan: dict[str, Any], html: str, validation_profile: str = "single") -> list[str]:
    """Fail before browser rendering when theme ownership or title DOM is wrong."""

    parser = PosterThemeTitleParser()
    parser.feed(html)
    errors: list[str] = []
    preflight = plan.get("preflight") or {}
    oriental = (preflight.get("poster_style") or {}).get("id") == "oriental"
    if oriental and parser.oriental_poster_roots != 1:
        errors.append(
            "Oriental poster requires exactly one .poster[data-style-variant=oriental] global theme root; "
            f"found {parser.oriental_poster_roots}"
        )
    if not oriental and parser.oriental_poster_roots:
        errors.append("Non-Oriental poster must not declare .poster[data-style-variant=oriental]")
    if parser.package_global_theme_roots:
        errors.append(
            "Package roots must use data-package-style=oriental; data-style-variant=oriental belongs only to .poster"
        )
    if parser.ad_hoc_module_titles:
        errors.append("Ad-hoc .module-title nodes are forbidden; use the canonical .section-title component")

    title_states = preflight.get("module_titles") or {}
    for module, state in title_states.items():
        matches = [item for item in parser.titles if item["module"] == module]
        if state == "none":
            if matches:
                errors.append(f"{module} title state is none but a data-module-title node exists")
            continue
        if state != "standard":
            continue
        if validation_profile == "tongdui" and module == "rooms":
            groups = parser.room_groups
            if not groups or None in groups or len(set(groups)) != len(groups):
                errors.append("Tongdui rooms require one module per distinct exchange group")
            if len(matches) != len(groups) or any(
                sum(t["exchange_group"] == g for t in matches) != 1 for g in groups
            ):
                errors.append("Tongdui rooms require exactly one canonical title per room exchange group")
        elif len(matches) != 1:
            errors.append(f"{module} requires exactly one canonical data-module-title node; found {len(matches)}")
            continue
        for title in matches:
            if title["forced_breaks"]:
                errors.append(f"{module} standard module title must not contain forced br line breaks")
            expected_children = ["accent", "h2", "en"] if oriental and module != "zone1" else ["h2", "en"]
            if title["tag"] != "header" or "section-title" not in title["classes"]:
                errors.append(f"{module} title must be a header.section-title root")
            if title["direct_children"] != expected_children:
                errors.append(
                    f"{module} title direct children must be {expected_children}; found {title['direct_children']}"
                )
    return errors


class PackageFamilyParser(HTMLParser):
    """Collect package family roots and the semantic roles rendered inside each root."""

    VOID = DOMParser.VOID

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.active: dict[str, Any] | None = None
        self.groups: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self.oriental_roots: list[dict[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        if attrs_dict.get('data-package-style') == 'oriental':
            self.oriental_roots.append(attrs_dict)
        group = attrs_dict.get("data-package-group")
        if group:
            if self.active is not None:
                self.errors.append("nested data-package-group roots are forbidden")
            else:
                self.active = {
                    "group": group,
                    "family": attrs_dict.get("data-package-family"),
                    "layout": attrs_dict.get("data-layout"),
                    "variant": attrs_dict.get("data-package-style") or (
                        "oriental" if str(attrs_dict.get("data-package-family", "")).endswith("-oriental") else "default"
                    ),
                    "depth": self.depth,
                    "roles": set(),
                    "oriental_roles": {},
                    "benefits_state": attrs_dict.get("data-benefits-state"),
                    "rules_state": attrs_dict.get("data-rules-state"),
                }
        role = attrs_dict.get("data-package-role")
        if role and self.active is not None:
            self.active["roles"].add(role)
        oriental_role = attrs_dict.get('data-oriental-role')
        if oriental_role and self.active is not None:
            counts = self.active['oriental_roles']
            counts[oriental_role] = counts.get(oriental_role, 0) + 1
        if tag.lower() not in self.VOID:
            self.depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        self.depth -= 1
        if self.active is not None and self.depth == self.active["depth"]:
            self.groups.append(self.active)
            self.active = None


class RoomImageUsageParser(HTMLParser):
    """Collect displayed room-image provenance from final poster HTML."""

    VOID = DOMParser.VOID

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.depth = 0
        self.active: dict[str, Any] | None = None
        self.rooms: list[dict[str, Any]] = []
        self.errors: list[str] = []
        self.rooms_root_depth: int | None = None
        self.rooms_root_count = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        classes = set((attrs_dict.get("class") or "").split())
        if "rooms" in classes:
            self.rooms_root_count += 1
            if self.rooms_root_depth is not None:
                self.errors.append("nested .rooms roots are forbidden")
            self.rooms_root_depth = self.depth
        if "room" in classes:
            if self.rooms_root_depth is None or self.depth != self.rooms_root_depth + 1:
                self.errors.append("every .room must be a direct child of the single .rooms root")
            if self.active is not None:
                self.errors.append("nested .room roots are forbidden")
            else:
                group = str(attrs_dict.get("data-room-source-group") or "").strip()
                if not group:
                    self.errors.append("every .room requires data-room-source-group")
                self.active = {
                    "group": group,
                    "layout": str(attrs_dict.get("data-room-layout") or "").strip(),
                    "photo_count": str(attrs_dict.get("data-photo-count") or "").strip(),
                    "depth": self.depth,
                    "images": [],
                    "main_count": 0,
                    "pair_count": 0,
                    "stack_count": 0,
                    "active_stack_depth": None,
                    "pair_orientations": [],
                    "active_pair_depth": None,
                    "header_count": 0,
                    "photos_count": 0,
                    "name_count": 0,
                    "meta_count": 0,
                    "header_depth": None,
                    "photos_depth": None,
                    "direct_order": [],
                    "name_parts": [],
                    "meta_parts": [],
                    "text_role": None,
                    "text_depth": None,
                }
        if self.active is not None and "room__header" in classes:
            self.active["header_count"] += 1
            if self.depth != self.active["depth"] + 1:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: .room__header must be a direct child")
            else:
                self.active["direct_order"].append("header")
            self.active["header_depth"] = self.depth
        if self.active is not None and "room__photos" in classes:
            self.active["photos_count"] += 1
            if self.depth != self.active["depth"] + 1:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: .room__photos must be a direct child")
            else:
                self.active["direct_order"].append("photos")
            self.active["photos_depth"] = self.depth
        if self.active is not None and "room__name" in classes:
            self.active["name_count"] += 1
            if self.active["header_depth"] is None or self.depth != self.active["header_depth"] + 1:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: .room__name must be a direct header child")
            self.active["text_role"] = "name"
            self.active["text_depth"] = self.depth
        if self.active is not None and "room__meta" in classes:
            self.active["meta_count"] += 1
            if self.active["header_depth"] is None or self.depth != self.active["header_depth"] + 1:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: .room__meta must be a direct header child")
            self.active["text_role"] = "meta"
            self.active["text_depth"] = self.depth
        if self.active is not None and "room__main" in classes:
            self.active["main_count"] += 1
            if self.active["photos_depth"] is None or self.depth != self.active["photos_depth"] + 1:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: .room__main must be a direct photos child")
        if self.active is not None and "room__pair" in classes:
            self.active["pair_count"] += 1
            if self.active["photos_depth"] is None or self.depth != self.active["photos_depth"] + 1:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: .room__pair must be a direct photos child")
            self.active["pair_orientations"].append(
                str(attrs_dict.get("data-photo-orientation") or "").strip()
            )
            if self.active["active_pair_depth"] is not None:
                self.errors.append(f"room {self.active['group'] or '<missing-group>'}: nested .room__pair is forbidden")
            self.active["active_pair_depth"] = self.depth
        if self.active is not None and "room__stack" in classes:
            self.active["stack_count"] += 1
            if self.active["photos_depth"] is None or self.depth != self.active["photos_depth"] + 1:
                self.errors.append(".room__stack must be a direct photos child")
            if self.active["active_stack_depth"] is not None:
                self.errors.append("nested .room__stack is forbidden")
            self.active["active_stack_depth"] = self.depth
        if self.active is not None and "data-bg" in attrs_dict:
            source = str(attrs_dict.get("data-source-image") or "").strip()
            rendered = inline_background_image_reference(str(attrs_dict.get("style") or ""))
            if not source:
                self.errors.append(
                    f"room {self.active['group'] or '<missing-group>'}: every [data-bg] requires data-source-image"
                )
            if not rendered:
                self.errors.append(
                    f"room {self.active['group'] or '<missing-group>'}: every [data-bg] requires an inline background-image url"
                )
            role = "main" if (
                "room__main" in classes
                and self.active["photos_depth"] is not None
                and self.depth == self.active["photos_depth"] + 1
            ) else (
                "pair" if self.active["active_pair_depth"] is not None
                and self.depth == self.active["active_pair_depth"] + 1 else "other"
            )
            if self.active["active_stack_depth"] is not None and self.depth == self.active["active_stack_depth"] + 1:
                role = "stack"
            self.active["images"].append({"source": source, "rendered": rendered, "role": role})
        if tag.lower() not in self.VOID:
            self.depth += 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag.lower() not in self.VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in self.VOID:
            return
        self.depth -= 1
        if (
            self.active is not None
            and self.active["text_depth"] is not None
            and self.depth == self.active["text_depth"]
        ):
            self.active["text_role"] = None
            self.active["text_depth"] = None
        if self.active is not None and self.active["header_depth"] is not None and self.depth == self.active["header_depth"]:
            self.active["header_depth"] = None
        if self.active is not None and self.active["photos_depth"] is not None and self.depth == self.active["photos_depth"]:
            self.active["photos_depth"] = None
        if (
            self.active is not None
            and self.active["active_pair_depth"] is not None
            and self.depth == self.active["active_pair_depth"]
        ):
            self.active["active_pair_depth"] = None
        if self.active is not None and self.active["active_stack_depth"] == self.depth:
            self.active["active_stack_depth"] = None
        if self.active is not None and self.depth == self.active["depth"]:
            self.rooms.append(self.active)
            self.active = None
        if self.rooms_root_depth is not None and self.depth == self.rooms_root_depth:
            self.rooms_root_depth = None

    def handle_data(self, data: str) -> None:
        if self.active is not None and self.active.get("text_role") in {"name", "meta"}:
            self.active[f"{self.active['text_role']}_parts"].append(data)


def package_asset_roles(asset_html: str, layout: str | None = None) -> set[str]:
    """Read family capabilities only from the asset's semantic role declarations."""
    del layout  # Kept only for call-site compatibility; layout names never imply capabilities.
    allowed = {"price-room", "benefits", "rules"}
    return {
        role for role in re.findall(r'data-package-role=["\']([^"\']+)["\']', asset_html, re.IGNORECASE)
        if role in allowed
    }


def derive_oriental_role_counts(plan: dict[str, Any]) -> dict[str, int] | None:
    """Derive structural roles from the asset and repeatable roles from source content.

    An asset demonstrates how a repeated benefit/rule carrier is built; its demo
    item count is not a content requirement.  Freezing that example count can
    force a composer to split one source category merely to satisfy the asset.
    """
    preflight = plan.get("preflight")
    if not isinstance(preflight, dict):
        return None
    package_style = preflight.get("package_style")
    if not isinstance(package_style, dict) or package_style.get("id") != "oriental":
        return None
    roles = ("header", "price-room-copy", "benefit-tag", "benefit-body", "rule-key", "rule-body")
    counts = {role: 0 for role in roles}
    found = False
    for module in plan.get("modules", []):
        if not str(module.get("id", "")).startswith("package-"):
            continue
        asset = pathlib.Path(str(module.get("asset", ""))).expanduser().resolve()
        if not asset.is_file():
            continue
        family = module.get("package_family") or {}
        if family.get("variant") != "oriental" and asset.parent.name != "oriental":
            continue
        found = True
        source = asset.read_text(encoding="utf-8")
        for role in roles:
            counts[role] += len(re.findall(rf'data-oriental-role=["\']{re.escape(role)}["\']', source, re.IGNORECASE))
    if found:
        content_contract_value = plan.get("content_contract")
        if content_contract_value:
            content_path = pathlib.Path(str(content_contract_value)).expanduser().resolve()
            if content_path.is_file():
                package = (load_json(content_path).get("package") or {})
                benefit_groups = package.get("benefits")
                if isinstance(benefit_groups, list):
                    normalized_categories = {
                        str(item.get("category", "")).strip()
                        for item in benefit_groups
                        if isinstance(item, dict)
                        and str(item.get("category", "")).strip()
                        and isinstance(item.get("items"), list)
                        and item.get("items")
                    }
                    counts["benefit-tag"] = len(normalized_categories)
                    counts["benefit-body"] = len(normalized_categories)
                rule_rows = package.get("rules")
                if isinstance(rule_rows, list):
                    named_rule_count = sum(
                        1 for item in rule_rows
                        if isinstance(item, dict) and str(item.get("key", "")).strip()
                    )
                    counts["rule-key"] = named_rule_count
                    counts["rule-body"] = named_rule_count
        package_style["minimum_role_counts"] = counts
        package_style.pop("expected_role_counts", None)
        package_style.pop("expected_role_counts_source", None)
        return counts
    return None


def package_expected_content_states(module: dict[str, Any]) -> dict[str, str] | None:
    route = module.get("package_route") if isinstance(module, dict) else None
    facts = route.get("source_facts_v2") if isinstance(route, dict) else None
    if not isinstance(facts, dict):
        return None
    benefits = facts.get("benefits") if isinstance(facts.get("benefits"), dict) else {}
    rules = facts.get("rules") if isinstance(facts.get("rules"), dict) else {}
    return {
        "benefits": "explicit-none" if benefits.get("scope") == "none" else "present",
        "rules": "explicit-none" if rules.get("scope") == "none" else "present",
    }


def validate_oriental_package_groups(plan: dict[str, Any], html: str) -> list[str]:
    """Check planned Oriental roots and poster-wide counts without a one-root cap."""
    style = (plan.get('preflight') or {}).get('package_style') or {}
    if style.get('id') != 'oriental':
        return []
    modules = [m for m in plan.get('modules', []) if (m.get('package_family') or {}).get('variant') == 'oriental' and m.get('package_group')]
    expected = {str(m['package_group']) for m in modules}
    parser = PackageFamilyParser()
    parser.feed(html)
    errors = list(parser.errors)
    if not expected:
        errors.append('Oriental package style requires frozen package groups')
    actual = [str(root.get('data-package-group', '')) for root in parser.oriental_roots]
    for group in expected:
        if actual.count(group) != 1:
            errors.append(f'Oriental package group {group!r} requires exactly one root, found {actual.count(group)}')
    if set(actual) - expected:
        errors.append('unplanned Oriental package roots')
    for role, minimum in style.get('minimum_role_counts', {}).items():
        count = sum(group['oriental_roles'].get(role, 0) for group in parser.groups if group['group'] in expected and group['variant'] == 'oriental')
        if count < minimum:
            errors.append(f'oriental package role {role!r} is below the frozen minimum: requires at least {minimum}, found {count}')
    return errors


def validate_package_family_output(plan: dict[str, Any], html: str, content_contract: dict[str, Any] | None) -> list[str]:
    errors: list[str] = []
    modules = [module for module in plan.get("modules", []) if str(module.get("id", "")).startswith("package-")]
    if not modules:
        return errors
    parser = PackageFamilyParser()
    parser.feed(html)
    errors.extend(parser.errors)
    rendered = {str(item["group"]): item for item in parser.groups}
    if len(rendered) != len(parser.groups):
        errors.append("data-package-group values must be unique")
    for module in modules:
        group = str(module.get("package_group", ""))
        family = module.get("package_family") or {}
        actual = rendered.get(group)
        if actual is None:
            errors.append(f"package_group {group!r} must have exactly one data-package-group root")
            continue
        expected_family = f"{family.get('layout')}-{family.get('variant')}"
        if actual.get("family") != expected_family:
            errors.append(f"package_group {group!r} rendered family {actual.get('family')!r}; expected {expected_family!r}")
        if actual.get("layout") != family.get("layout") or actual.get("variant") != family.get("variant"):
            errors.append(f"package_group {group!r} rendered layout/variant differs from its frozen family")
        states = {
            "benefits": actual.get("benefits_state"),
            "rules": actual.get("rules_state"),
        }
        for role, state in states.items():
            if state not in {"present", "explicit-none"}:
                errors.append(
                    f"package_group {group!r} {role} state must be present or explicit-none; "
                    "missing/unknown means unresolved"
                )
        expected_states = package_expected_content_states(module)
        if expected_states is not None:
            for role, expected_state in expected_states.items():
                if states.get(role) != expected_state:
                    errors.append(
                        f"package_group {group!r} {role} state {states.get(role)!r} "
                        f"does not match frozen source_facts_v2 state {expected_state!r}"
                    )
        required = {"price-room"} | {
            role for role, state in states.items() if state == "present"
        }
        missing = required - set(actual.get("roles", set()))
        if missing:
            errors.append(f"package_group {group!r} is missing in-root package roles: {sorted(missing)}")
    return errors


def normalize_contract_text(text: str | None) -> str:
    return re.sub(r"\s+", "", str(text or "")).replace("·", "•")


def resolve_contract_ref(contract: dict[str, Any], reference: str) -> Any:
    """Resolve simple dotted/list references such as zone2.items[0].body."""
    current: Any = contract
    tokens = re.findall(r"[^.\[\]]+", reference)
    for key in tokens:
        if key.isdigit():
            if not isinstance(current, list) or int(key) >= len(current):
                raise KeyError(reference)
            current = current[int(key)]
        else:
            if not isinstance(current, dict) or key not in current:
                raise KeyError(reference)
            current = current[key]
    return current


def zone2_sections_from_image_package(image_package: dict[str, Any]) -> list[dict[str, Any]]:
    """Return parser sections, or derive them from legacy/stale sN groups."""
    zone2 = ((image_package.get("modules") or {}).get("zone2") or {})
    sections = zone2.get("sections")
    if isinstance(sections, list) and sections:
        return sections
    groups = zone2.get("groups")
    if not isinstance(groups, dict):
        return []
    ordered = []
    for name, group in groups.items():
        match = re.fullmatch(r"s(\d+)", str(name), re.IGNORECASE)
        if match and isinstance(group, dict):
            ordered.append((int(match.group(1)), str(name).lower(), group))
    ordered.sort(key=lambda item: item[0])
    return [
        {
            "id": f"z2-{index + 1}",
            "section_index": index + 1,
            "source_group": name,
            "image_count": int(group.get("image_count", len(group.get("images") or []))),
        }
        for index, (_, name, group) in enumerate(ordered)
    ]


def validate_content_contract(contract: dict[str, Any], html: str | None = None, plan: dict[str, Any] | None = None) -> list[str]:
    errors: list[str] = []
    if contract.get("version") != 1:
        errors.append("content contract.version must be 1")
    zone1 = contract.get("zone1")
    store = contract.get("store")
    store_lead = store.get("lead") if isinstance(store, dict) else None
    if str(store_lead or "").strip():
        errors.append("content contract.store.lead is forbidden: store information may contain only name and address; route narrative copy through an explicit user-approved Zone1 section")
    routing_issues = contract.get("source_routing_issues", [])
    if routing_issues:
        unresolved = [item for item in routing_issues if not isinstance(item, dict) or item.get("resolution_status") != "user-confirmed"]
        if unresolved:
            errors.append("content contract has unresolved source_routing_issues; notify the user and record a user-confirmed route/exclusion before rendering")
    if isinstance(zone1, dict) and zone1.get("unassigned_rows"):
        errors.append("content contract.zone1.unassigned_rows must be resolved with the user before rendering")
    zone2 = contract.get("zone2")
    if isinstance(zone2, dict):
        if "body" in zone2 and (not isinstance(zone2.get("body"), str) or not zone2.get("body", "").strip()):
            errors.append("content contract.zone2.body must be absent or a non-empty sourced string")
        if zone2.get("title_semantic_role") != "module_title":
            errors.append("content contract.zone2.title_semantic_role must be module_title")
        zone2_items = zone2.get("items")
        if not isinstance(zone2_items, list) or not zone2_items:
            errors.append("content contract.zone2.items must be a non-empty semantic item list")
        else:
            for index, item in enumerate(zone2_items):
                if not isinstance(item, dict):
                    errors.append(f"content contract.zone2.items[{index}] must be an object")
                    continue
                role = item.get("semantic_role")
                count = item.get("photo_count")
                render_label = item.get("render_label")
                if role not in {"facility_item", "section_group"}:
                    errors.append(f"content contract.zone2.items[{index}].semantic_role must be facility_item or section_group")
                if not isinstance(count, int) or isinstance(count, bool) or count < 1:
                    errors.append(f"content contract.zone2.items[{index}].photo_count must be a positive integer")
                if not isinstance(render_label, bool):
                    errors.append(f"content contract.zone2.items[{index}].render_label must be boolean")
                if role == "facility_item" and (count != 1 or render_label is not True or not str(item.get("name", "")).strip()):
                    errors.append(f"content contract.zone2.items[{index}] facility_item requires an exact name, photo_count=1 and render_label=true")
                if role == "section_group" and render_label is not False:
                    errors.append(f"content contract.zone2.items[{index}] section_group requires render_label=false")
        zone2_sections = zone2.get("sections")
        if zone2_sections is not None:
            if not isinstance(zone2_sections, list) or not zone2_sections:
                errors.append("content contract.zone2.sections must be a non-empty list when sN folders are used")
            else:
                for index, section in enumerate(zone2_sections):
                    if not isinstance(section, dict):
                        errors.append(f"content contract.zone2.sections[{index}] must be an object")
                        continue
                    if section.get("id") != f"z2-{index + 1}" or section.get("section_index") != index + 1 or str(section.get("source_group", "")).lower() != f"s{index + 1}":
                        errors.append(f"content contract.zone2.sections[{index}] must bind z2-{index + 1} to s{index + 1} in PDF order")
                    if not isinstance(section.get("photo_count"), int) or section.get("photo_count") < 1:
                        errors.append(f"content contract.zone2.sections[{index}].photo_count must be a positive integer")
                    paths = section.get("required_image_paths")
                    if not isinstance(paths, list) or len(paths) != section.get("photo_count"):
                        errors.append(f"content contract.zone2.sections[{index}].required_image_paths must match photo_count")
                item_index_by_id = {
                    str(item.get("id")): item_index
                    for item_index, item in enumerate(zone2_items or [])
                    if isinstance(item, dict) and str(item.get("id", "")).strip()
                }
                expected_body_refs = {
                    f"zone2.items[{item_index}].body"
                    for item_index, item in enumerate(zone2_items or [])
                    if isinstance(item, dict) and str(item.get("body", "")).strip()
                }
                claimed_body_refs: list[str] = []
                for index, section in enumerate(zone2_sections):
                    if not isinstance(section, dict):
                        continue
                    item_refs = section.get("item_refs")
                    if not isinstance(item_refs, list) or not item_refs:
                        errors.append(f"content contract.zone2.sections[{index}].item_refs must identify the items owned by this section")
                        continue
                    unknown = [ref for ref in item_refs if str(ref) not in item_index_by_id]
                    if unknown:
                        errors.append(f"content contract.zone2.sections[{index}].item_refs contains unknown ids: {unknown}")
                    body_ref = str(section.get("body_ref", "")).strip()
                    owned_body_refs = {
                        f"zone2.items[{item_index_by_id[str(ref)]}].body"
                        for ref in item_refs if str(ref) in item_index_by_id
                        if str((zone2_items or [])[item_index_by_id[str(ref)]].get("body", "")).strip()
                    }
                    if owned_body_refs and not body_ref:
                        errors.append(f"content contract.zone2.sections[{index}].body_ref is required for its sourced body")
                    if body_ref:
                        try:
                            resolved_body = resolve_contract_ref(contract, body_ref)
                        except (KeyError, IndexError, TypeError):
                            errors.append(f"content contract.zone2.sections[{index}].body_ref cannot be resolved: {body_ref}")
                        else:
                            if not isinstance(resolved_body, str) or not resolved_body.strip():
                                errors.append(f"content contract.zone2.sections[{index}].body_ref must resolve to non-empty sourced text")
                        if body_ref not in owned_body_refs:
                            errors.append(f"content contract.zone2.sections[{index}].body_ref must reference a body owned by the same section")
                        claimed_body_refs.append(body_ref)
                if set(claimed_body_refs) != expected_body_refs or len(claimed_body_refs) != len(set(claimed_body_refs)):
                    errors.append("each sourced Zone2 item body must be referenced exactly once by its owning zone2.sections entry")
    sections = zone1.get("sections") if isinstance(zone1, dict) else None
    if not isinstance(sections, list) or not sections:
        errors.append("content contract.zone1.sections must be a non-empty list")
        return errors
    ids: set[str] = set()
    zone1_section_ids: set[str] = set()
    for index, section in enumerate(sections):
        section_id = str(section.get("id", ""))
        if not section_id or section_id in ids:
            errors.append(f"content contract Zone1 section id is missing or duplicated: {section_id!r}")
        ids.add(section_id)
        section_kind = str(section.get("kind", "narrative"))
        if section_kind not in {"narrative", "visual-support"}:
            errors.append(f"content contract Zone1 {section_id or index} kind must be narrative or visual-support")
        if section_kind == "narrative" and not str(section.get("body", "")).strip():
            errors.append(f"content contract Zone1 {section_id or index} narrative body is required")
        if section_kind == "visual-support" and (section.get("title") is not None or str(section.get("body") or "").strip()):
            errors.append(f"content contract Zone1 {section_id or index} visual-support must not invent title/body copy")
        if section.get("title") is not None and not str(section.get("title", "")).strip():
            errors.append(f"content contract Zone1 {section_id or index} title must be null or non-empty")
    if html is None:
        return errors

    parser = ContentContractParser()
    parser.feed(html)
    actual = parser.sections
    if len(actual) != len(sections):
        errors.append(f"Zone1 content contract expected {len(sections)} sections, HTML has {len(actual)}")
        return errors
    for expected, rendered in zip(sections, actual):
        section_id = str(expected.get("id", ""))
        if rendered["id"] != section_id:
            errors.append(f"Zone1 section order/id mismatch: expected {section_id!r}, got {rendered['id']!r}")
        expected_title = expected.get("title")
        rendered_title = rendered.get("title")
        if expected_title is None and rendered_title not in (None, ""):
            errors.append(f"Zone1 {section_id} forbids a section subtitle")
        if expected_title is None and rendered.get("title_nodes", 0):
            errors.append(f"Zone1 {section_id} title:null forbids any heading/title node")
        elif expected_title is not None and normalize_contract_text(rendered_title) != normalize_contract_text(expected_title):
            errors.append(f"Zone1 {section_id} subtitle differs from the frozen content contract")
        # Only exact, separately authorized non-narrative nodes may be removed.
        # Unrecognized or unapproved text stays in the comparison (fail closed).
        excluded: set[int] = set()
        store_copy = contract.get("store") or {}
        spec = ((plan or {}).get("integrity_contract", {}).get("module_copy_contract", {}).get("zone1") or {})
        asset_roles: Counter = Counter()
        selected = [m for m in (plan or {}).get("modules", []) if str(m.get("id", "")).startswith("zone1-") and m.get("section_id") == section_id]
        if len(selected) == 1:
            asset_path = pathlib.Path(str(selected[0].get("asset", "")))
            if asset_path.is_file():
                asset_parser = ContentContractParser()
                asset_parser.feed(asset_path.read_text(encoding="utf-8"))
                for asset_section in asset_parser.sections:
                    asset_roles.update(n["role"] for n in asset_section["role_nodes"])
        from validate_integrity_contract import zone1_side_copy_plan_errors
        side_errors = zone1_side_copy_plan_errors(plan or {}, contract)
        used_roles: Counter = Counter()
        for index, node in enumerate(rendered.get("role_nodes", [])):
            role = node["role"]
            value = normalize_contract_text("".join(node["parts"]))
            approved = False
            if role in {"opener_name", "opener_address"}:
                key = "name" if role == "opener_name" else "address"
                approved = bool(value) and value == normalize_contract_text(store_copy.get(key)) and used_roles[role] == 0
            elif used_roles[role] < asset_roles[role]:
                if role == "style_word":
                    approved = bool(value) and value in {normalize_contract_text(t) for t in spec.get("structural_literals", [])}
                elif role.startswith("side_") and not side_errors:
                    sources = [expected_title, expected.get("body"), store_copy.get("name"), store_copy.get("address")]
                    approved = any(e.get("section_id") == section_id and e.get("side") == role[5:] and normalize_contract_text(e.get("text")) == value and normalize_contract_text(e.get("source_quote")) and any(normalize_contract_text(e.get("source_quote")) in normalize_contract_text(source) for source in sources if source) and str(e.get("reason", "")).strip() for e in spec.get("semantic_side_labels", []))
            used_roles[role] += 1
            if approved:
                excluded.add(index)
            elif role in {"style_word", "side_left", "side_right"}:
                errors.append(f"Zone1 {section_id} {role} is not authorized by its selected asset and frozen copy record")
        for role in ("style_word", "side_left", "side_right"):
            if asset_roles[role] != used_roles[role]:
                errors.append(f"Zone1 {section_id} {role} count differs from the selected asset: expected {asset_roles[role]}, got {used_roles[role]}")
        narrative = "".join(text for role, text in rendered["text_parts"] if role not in excluded)
        expected_text = normalize_contract_text(f"{expected_title or ''}{expected.get('body') or ''}")
        if normalize_contract_text(narrative) != expected_text:
            errors.append(f"Zone1 {section_id} rendered text differs from the frozen content contract")

    package = contract.get("package")
    if isinstance(package, dict):
        required_package_copy: list[tuple[str, str]] = []
        package_groups = package.get("package_groups", [])
        if package.get("package_groups_source") == "source_facts_v2":
            try:
                package_groups = [{"prices": [row["label"]]} for row in package_price_rows(package["source_facts_v2"])]
            except (KeyError, TypeError, ValueError) as exc:
                errors.append(f"canonical Package price source is invalid: {exc}")
                package_groups = []
        for group_index, group in enumerate(package_groups, start=1):
            if not isinstance(group, dict):
                errors.append(f"content contract.package.package_groups[{group_index - 1}] must be an object")
                continue
            for value in group.get("prices", []):
                required_package_copy.append((f"package group {group_index} price", str(value)))
            if group.get("room_group"):
                required_package_copy.append((f"package group {group_index} room_group", str(group["room_group"])))
            for item_index, benefit in enumerate(group.get("benefits", []), start=1):
                if isinstance(benefit, dict):
                    required_package_copy.append((f"package group {group_index} benefit {item_index} text", str(benefit.get("text", ""))))
            for rule_index, rule in enumerate(group.get("rules", []), start=1):
                if isinstance(rule, dict):
                    required_package_copy.append((f"package group {group_index} rule {rule_index} key", str(rule.get("key", ""))))
                    required_package_copy.append((f"package group {group_index} rule {rule_index} value", str(rule.get("value", ""))))
        package_match_space = normalize_contract_text(re.sub(r"<[^>]+>", "", html))
        for label, value in required_package_copy:
            needle = normalize_contract_text(value)
            if needle and needle not in package_match_space:
                errors.append(f"{label} is missing from rendered HTML: {value}")

    return errors


def parse_dom(text: str) -> Node:
    parser = DOMParser()
    parser.feed(text)
    return parser.root


def walk(node: Node):
    yield node
    for child in node.children:
        yield from walk(child)


def has_class(root: Node, class_name: str) -> bool:
    return any(class_name in node.classes for node in walk(root))


def _merge_contract(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge_contract(merged[key], value)
        else:
            merged[key] = value
    return merged


def _hero_prompt_contract_data(plan: dict[str, Any]) -> dict[str, Any]:
    wrapper = plan.get("hero_prompt_contract")
    if not isinstance(wrapper, dict):
        return {}
    contract_file = wrapper.get("contract_file")
    if contract_file:
        path = pathlib.Path(str(contract_file)).expanduser().resolve()
        if path.is_file():
            try:
                return load_json(path)
            except (OSError, ValueError):
                return {}
    return wrapper


def hero_overlay_contract_errors(
    plan: dict[str, Any],
    html: str | None = None,
) -> tuple[list[str], list[str]]:
    """Resolve one registered Touring layout and validate its HTML-owned elements.

    The registry owns element presence. This checker intentionally does not infer
    a generic logo/address topbar for a registered layout.
    """
    errors: list[str] = []
    checks: list[str] = []
    if not HERO_OVERLAY_REGISTRY.is_file():
        return [f"Touring Hero overlay registry is missing: {HERO_OVERLAY_REGISTRY}"], checks
    try:
        registry = load_json(HERO_OVERLAY_REGISTRY)
    except (OSError, ValueError) as exc:
        return [f"Touring Hero overlay registry cannot be read: {exc}"], checks
    layouts = registry.get("layouts") or {}
    if not isinstance(layouts, dict):
        return ["Touring Hero overlay registry.layouts must be an object"], checks

    preflight = plan.get("preflight") or {}
    # The documented prompt-only workflow validates its prompt artifacts but
    # postpones bitmap composition until the user supplies a generated Hero.
    content_path = pathlib.Path(str(plan.get("content_contract", "")))
    try:
        content = load_json(content_path) if content_path.is_file() else {}
    except (OSError, ValueError):
        content = {}
    prompt_only = (content.get("hero") or {}).get("render_mode") == "prompt-only"
    if prompt_only:
        hero_modules = [m for m in plan.get("modules", [])
                        if str(m.get("id", "")).startswith("hero-")]
        hero_roots = [n for n in walk(parse_dom(html)) if "hero" in n.classes] if html is not None else []
        if hero_modules or hero_roots or preflight.get("hero_image") or any(k not in {"registry_file", "registry_sha256"} for k in (preflight.get("hero_overlay") or {})):
            return ["prompt-only Hero must not declare or render bitmap/overlay components"], checks
        return [], ["Hero prompt-only: bitmap composition deferred; prompt artifact gate remains active"]
    overlay = preflight.get("hero_overlay")
    prompt_contract = _hero_prompt_contract_data(plan)
    route = prompt_contract.get("hero_template_route") or {}
    routed_layout_id = str(route.get("layout_match", "")).strip()
    declared_layout_id = str(overlay.get("layout_id", "")).strip() if isinstance(overlay, dict) else ""
    layout_id = declared_layout_id or routed_layout_id
    if layout_id not in layouts:
        return errors, checks
    if not isinstance(overlay, dict):
        return [
            f"registered Touring Hero layout {layout_id!r} requires preflight.hero_overlay; "
            "a generic hero_topbar decision is not a layout composition contract"
        ], checks
    if routed_layout_id and declared_layout_id != routed_layout_id:
        errors.append(
            "preflight.hero_overlay.layout_id must equal "
            "hero_prompt_contract.hero_template_route.layout_match"
        )

    resolved = layouts[layout_id]
    variant = str(
        overlay.get("variant")
        or route.get("layout_variant")
        or prompt_contract.get("title_variant")
        or ""
    ).strip()
    variants = resolved.get("variant_overrides") or {}
    if variant:
        if variant not in variants:
            errors.append(f"Hero layout {layout_id!r} has no registered variant {variant!r}")
        else:
            resolved = _merge_contract(resolved, variants[variant])

    expected_mode = str(resolved.get("composition_mode", ""))
    if overlay.get("composition_mode") != expected_mode:
        errors.append(
            f"preflight.hero_overlay.composition_mode must be {expected_mode!r} "
            f"for registered layout {layout_id!r}"
        )

    location_requirement = str(
        (resolved.get("route_requirements") or {}).get(
            "location_generation_authorization", "not-required"
        )
    )
    allow_location = prompt_contract.get("allow_location_overlay") is True
    forbid_location = prompt_contract.get("forbid_location_overlays") is True
    if location_requirement == "required" and not (allow_location and not forbid_location):
        errors.append(
            f"Hero layout {layout_id!r} requires an explicit controlled Touring location authorization"
        )
    elif location_requirement == "forbidden" and (allow_location or not forbid_location):
        errors.append(
            f"Hero layout variant {variant!r} forbids Touring location generation"
        )

    if html is not None:
        dom = parse_dom(html)
        hero_roots = [node for node in walk(dom) if "hero" in node.classes]
        if len(hero_roots) != 1:
            errors.append(f"registered Hero layout requires exactly one .hero root, found {len(hero_roots)}")
        else:
            hero = hero_roots[0]
            actual_layout_id = str(hero.attrs.get("data-hero-layout-id") or "")
            actual_mode = str(hero.attrs.get("data-hero-composition-mode") or "")
            if actual_layout_id != layout_id:
                errors.append(
                    f".hero data-hero-layout-id must be {layout_id!r}, found {actual_layout_id!r}"
                )
            if actual_mode != expected_mode:
                errors.append(
                    f".hero data-hero-composition-mode must be {expected_mode!r}, found {actual_mode!r}"
                )
            class_counts: Counter[str] = Counter(
                class_name
                for node in walk(hero)
                for class_name in node.classes
            )
            html_contract = resolved.get("html_overlay_contract") or {}
            for class_name in html_contract.get("required_classes", []):
                if class_counts[class_name] < 1:
                    errors.append(
                        f"Hero layout {layout_id!r} requires HTML element .{class_name}"
                    )
            for class_name in html_contract.get("forbidden_classes", []):
                if class_counts[class_name] > 0:
                    errors.append(
                        f"Hero layout {layout_id!r} forbids HTML element .{class_name}"
                    )
            for class_name, expected in (html_contract.get("exact_class_counts") or {}).items():
                actual = class_counts[class_name]
                if actual != expected:
                    errors.append(
                        f"Hero layout {layout_id!r} requires exactly {expected} .{class_name}, found {actual}"
                    )
    if not errors:
        checks.append(f"Hero registered layout composition: {layout_id}")
    return errors, checks


def registered_hero_layout_id(plan: dict[str, Any]) -> str:
    if not HERO_OVERLAY_REGISTRY.is_file():
        return ""
    try:
        layouts = (load_json(HERO_OVERLAY_REGISTRY).get("layouts") or {})
    except (OSError, ValueError):
        return ""
    overlay = ((plan.get("preflight") or {}).get("hero_overlay") or {})
    prompt_contract = _hero_prompt_contract_data(plan)
    route = prompt_contract.get("hero_template_route") or {}
    layout_id = str(overlay.get("layout_id") or route.get("layout_match") or "").strip()
    return layout_id if layout_id in layouts else ""


def chain_exists(root: Node, chain: str) -> bool:
    parts = [part.strip().lstrip(".") for part in chain.split(">") if part.strip()]
    if not parts:
        return False
    candidates = [node for node in walk(root) if parts[0] in node.classes]
    for part in parts[1:]:
        candidates = [child for node in candidates for child in node.children if part in child.classes]
        if not candidates:
            return False
    return bool(candidates)


def parse_asset_comments(html: str) -> list[dict[str, Any]]:
    comments = []
    for match in ASSET_COMMENT_RE.finditer(html):
        comments.append(
            {
                "asset": str(pathlib.Path(match.group("asset").strip()).expanduser().resolve()),
                "reused_classes": [item.strip() for item in match.group("reused").split(",") if item.strip()],
                "adapted": match.group("adapted").strip(),
            }
        )
    return comments


def override_pairs(module: dict[str, Any]) -> set[tuple[str, str]]:
    return {
        (normalize_selector(item["selector"]), item["property"].strip().lower())
        for item in module.get("allowed_css_overrides", [])
    }


def locked_pairs(module: dict[str, Any]) -> set[tuple[str, str]]:
    """Theme-like properties that this asset declares non-adaptable."""
    return {
        (normalize_selector(item["selector"]), item["property"].strip().lower())
        for item in module.get("locked_css_properties", [])
    }


def package_route_model():
    spec = importlib.util.spec_from_file_location("hotel_poster_package_route_model", PACKAGE_ROUTE_MODEL)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load Package v2 route model: {PACKAGE_ROUTE_MODEL}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def materialize_package_routes(plan: dict[str, Any]) -> list[str]:
    """Make Package v2 the sole route authority and freeze its deterministic output."""
    errors: list[str] = []
    route_model = package_route_model()
    for module in plan.get("modules", []):
        if not str(module.get("id", "")).startswith("package-"):
            continue
        label = str(module.get("id"))
        route = module.get("package_route")
        if not isinstance(route, dict):
            continue
        for key in ("source_facts", "eligible_layouts", "recommended_layout", "price_room_binding", "benefit_scope", "container_relationship"):
            if key in route:
                errors.append(f"{label}: package_route.{key} is retired; source_facts_v2 and the Package registry are authoritative")
        facts = route.get("source_facts_v2")
        facts_errors = route_model.validate_source_facts_v2(facts)
        if facts_errors:
            continue
        relation = route_model.relation_signature(facts)
        ranked = route_model.rank_candidates_v2(facts)
        assessment = route_model.candidate_assessment_v2(facts)
        selected_layout, override_errors = route_model.selected_layout_v2(
            facts,
            route.get("selection_override"),
            {"user-current-turn", "full-poster-contract"},
        )
        errors.extend(f"{label}: {error}" for error in override_errors)
        generated = {
            "relation_signature": relation,
            "ranked_candidates": ranked,
            "candidate_assessment": assessment,
            "selected_layout": selected_layout,
        }
        old_assessment = route.get("candidate_assessment")
        if isinstance(old_assessment, list):
            for index, item in enumerate(old_assessment):
                if isinstance(item, dict) and "priority" in item:
                    errors.append(f"{label}: candidate_assessment[{index}].priority is retired")
                if isinstance(item, dict) and "status" in item:
                    errors.append(f"{label}: candidate_assessment[{index}].status is retired")
        for key, expected in generated.items():
            if key in route and route[key] != expected:
                errors.append(f"{label}: package_route.{key} is derived; remove the manual value and freeze again")
            route[key] = expected
    return errors


def validate_html_hero_selection(plan: dict[str, Any]) -> list[str]:
    from hero_subject_review import validate_review
    root = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-hero"
    registry = load_json(root / "assets/layout-registry.json")
    selected = {str(pathlib.Path(str(m.get("asset", ""))).resolve()) for m in plan.get("modules", []) if isinstance(m, dict)}
    active = {str((root / item["asset"]).resolve()): item for item in registry["active"]}
    for item in registry["active"]:
        for variant in item.get("variants", {}).values():
            if variant.get("asset"):
                active[str((root / variant["asset"]).resolve())] = item
    historical = {str((root / item["asset"]).resolve()) for item in registry["historical"]}
    config = (plan.get("preflight") or {}).get("hero_html") or {}
    errors = validate_review(plan)
    for path in selected & active.keys():
        if config.get("layout_id") != active[path]["id"] or config.get("mode") != "html-photo":
            errors.append(f"HTML Hero requires registered layout_id={active[path]['id']} and mode=html-photo")
        if plan.get("hero_touring_run") or plan.get("hero_prompt_contract"):
            errors.append("HTML-photo Hero does not use AI prompt/run contracts; choose one generation mode")
        title = str(config.get("visible_title", ""))
        variant_config = active[path].get("variants", {}).get(config.get("variant"), {})
        title_pattern = variant_config.get("title_match", active[path]["title_match"])["pattern"]
        if not re.fullmatch(title_pattern, title):
            errors.append({"html-hero-01": "HERO-HTML-TITLE-COUNT-008", "html-hero-02": "HERO-HTML-LAYOUT02-010", "html-hero-03": "HERO-HTML-LAYOUT03-011", "html-hero-04": "HERO-HTML-LAYOUT04-012", "html-hero-05": "HERO-HTML-LAYOUT05-013", "html-hero-06": "HERO-HTML-LAYOUT06-014", "html-hero-07": "HERO-HTML-LAYOUT07-016"}.get(active[path]["id"], "HTML Hero title pattern") + ": title does not match selected layout pattern")
        if active[path]["id"] == "html-hero-08":
            lines = config.get("title_lines")
            if not isinstance(lines, list) or not 1 <= len(lines) <= 2 or any(not isinstance(x, str) or not x.strip() for x in lines) or "".join(lines) != title:
                errors.append("HERO-HTML-LAYOUT08-019: authored title_lines must reconstruct the complete visible_title")
            if config.get("bottom_fade") not in {"on", "off"}:
                errors.append("HERO-HTML-LAYOUT08-019: bottom_fade must declare on or off")
        if active[path]["id"] == "html-hero-05":
            expected_asset = str((root / variant_config.get("asset", active[path]["asset"])).resolve())
            if path != expected_asset or config.get("variant") not in (None, "mixed-single-line", "tongdui-two-line", "long-name-two-line"):
                errors.append("HERO-HTML-LAYOUT05-013: variant must select its exact registered asset")
            if config.get("variant") == "mixed-single-line":
                if config.get("scope_title") or config.get("title_lines", [title]) != [title]:
                    errors.append("HERO-HTML-LAYOUT05-013: single-line title must stay complete without a scope subtitle")
            if config.get("variant") == "long-name-two-line":
                lines = config.get("title_lines")
                if not isinstance(lines, list) or len(lines) != 2 or any(not isinstance(x, str) or not x.strip() for x in lines) or "".join(lines) != title:
                    errors.append("HERO-HTML-LAYOUT05-013: two semantic title_lines must exactly reconstruct visible_title")
            if config.get("variant") == "tongdui-two-line":
                scope = str(config.get("scope_title", ""))
                if not re.fullmatch(title_pattern, scope):
                    errors.append("HERO-HTML-LAYOUT05-013: exchange scope title is required")
                cp = pathlib.Path(str(plan.get("content_contract", "")))
                if cp.is_file() and (load_json(cp).get("hero") or {}).get("scope_title") != scope:
                    errors.append("HERO-HTML-LAYOUT05-013: scope title must match content contract")
        if active[path]["id"] == "html-hero-02":
            expected = {2: "two-character", 3: "three-character"}.get(len(title))
            if config.get("variant") != expected:
                errors.append("HERO-HTML-LAYOUT02-010: variant must match visible title count")
        if active[path]["id"] == "html-hero-03":
            expected = {4: "four-character", 5: "five-character"}.get(len(title))
            variant = active[path].get("variants", {}).get(expected, {})
            expected_path = str((root / variant.get("asset", active[path]["asset"])).resolve())
            if config.get("variant") != expected or path != expected_path:
                errors.append("HERO-HTML-LAYOUT03-011: variant and selected asset must match visible title count")
        content_path = pathlib.Path(str(plan.get("content_contract", "")))
        if content_path.is_file():
            source_title = (load_json(content_path).get("hero") or {}).get("title")
            if source_title is not None and source_title != title:
                errors.append("HTML Hero visible_title must match content-contract.hero.title")
            if active[path]["id"] == "html-hero-02":
                source_middle = (load_json(content_path).get("hero") or {}).get("middle_text", "")
                if config.get("middle_text", "") != source_middle:
                    errors.append("Layout02 middle_text must match content-contract.hero.middle_text")
    if config.get("layout_id") in {x["id"] for x in registry["active"]} and not any(active[p]["id"] == config["layout_id"] for p in selected & active.keys()):
        errors.append("HTML Hero must select its exact registered asset")
    if selected & historical and not plan.get("hero_prompt_contract"):
        auth = config.get("historical_authorization") or {}
        if not isinstance(auth, dict) or auth.get("source") != "user-current-turn" or not str(auth.get("quote", "")).strip():
            errors.append("historical HTML Hero assets are not automatic candidates; explicit user reproduction authorization required")
    return errors


def validate_plan_shape(plan: dict[str, Any]) -> list[str]:
    errors: list[str] = validate_html_hero_selection(plan)
    import importlib.util
    fidelity_path = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-hero/scripts/layout_fidelity.py"
    fidelity_spec = importlib.util.spec_from_file_location("hero_layout_fidelity", fidelity_path)
    fidelity = importlib.util.module_from_spec(fidelity_spec)
    fidelity_spec.loader.exec_module(fidelity)
    errors.extend(fidelity.validate(plan))
    errors.extend(materialize_package_routes(plan))
    modules = plan.get("modules")
    if plan.get("version") not in (1, 2):
        errors.append("plan.version must be 1 or 2")
    if plan.get("version") == 2 and not isinstance(plan.get("integrity_contract"), dict):
        errors.append("plan.version 2 requires integrity_contract")
    if not isinstance(modules, list) or not modules:
        errors.append("plan.modules must be a non-empty list")
        return errors
    ids: set[str] = set()
    zone1_section_ids: set[str] = set()
    require_zone1_binding = bool((plan.get("preflight", {}).get("zone1", {}) or {}).get("module_section_binding_required"))
    package_group_assets: dict[str, set[str]] = {}
    for index, module in enumerate(modules):
        label = module.get("id") or f"modules[{index}]"
        if not module.get("id") or module["id"] in ids:
            errors.append(f"{label}: id is missing or duplicated")
        ids.add(module.get("id", ""))
        if require_zone1_binding and str(module.get("id", "")).startswith("zone1-"):
            section_id = str(module.get("section_id", "")).strip()
            if not section_id:
                errors.append(f"{label}: section_id is required for every Zone1 module")
            elif section_id in zone1_section_ids:
                errors.append(f"{label}: Zone1 section_id {section_id!r} is duplicated")
            zone1_section_ids.add(section_id)
        if not module.get("asset"):
            errors.append(f"{label}: asset is required")
        if not module.get("reused_classes"):
            errors.append(f"{label}: reused_classes is required")
        if not module.get("required_selectors"):
            errors.append(f"{label}: required_selectors is required")
        if not module.get("required_dom_chains"):
            errors.append(f"{label}: required_dom_chains is required")
        if str(module.get("id", "")).startswith("package-"):
            group = module.get("package_group")
            if not group:
                errors.append(f"{label}: package_group is required so price/benefits/rules asset pairing can be verified")
            else:
                package_group_assets.setdefault(str(group), set()).add(str(module.get("asset", "")))
            family = module.get("package_family")
            if not isinstance(family, dict):
                errors.append(f"{label}: package_family is required")
            else:
                layout = str(family.get("layout", "")).strip().upper()
                variant = str(family.get("variant", "")).strip().lower()
                roles = family.get("provided_roles")
                if not layout or variant not in {"default", "oriental", "wild-luxury", "modern"}:
                    errors.append(f"{label}: package_family requires layout and variant=default|oriental|wild-luxury|modern")
                if layout == "O" and variant != "modern":
                    errors.append(f"{label}: layout O is restricted to modern style")
                declared_roles = set(roles or [])
                required_package_roles = {"price-room", "benefits", "rules"}
                if declared_roles != required_package_roles:
                    errors.append(f"{label}: package_family.provided_roles must declare exactly price-room, benefits, and rules")
                asset_path = pathlib.Path(str(module.get("asset", ""))).expanduser().resolve()
                if variant in {"oriental", "wild-luxury", "modern"}:
                    registry_failed = False
                    try:
                        complete_oriental_asset = package_route_model().registered_family_asset(layout, variant, family.get("branch"))
                    except Exception as exc:
                        complete_oriental_asset = None
                        registry_failed = True
                        errors.append(f"{label}: {variant.title()} package family registry is invalid: {exc}")
                    if complete_oriental_asset is not None:
                        if asset_path != complete_oriental_asset:
                            errors.append(f"{label}: {variant.title()} package family {layout} must use registered asset {complete_oriental_asset}")
                    elif not registry_failed:
                        errors.append(f"{label}: {variant.title()} package family {layout} has no registered complete asset")
                else:
                    base_assets = package_route_model().default_family_assets(layout)
                    if asset_path not in base_assets:
                        errors.append(
                            f"{label}: default package family {layout} must use its exact registered base asset "
                            f"{[str(path) for path in base_assets]}"
                        )
                if asset_path.is_file():
                    asset_html = asset_path.read_text(encoding="utf-8")
                    detected_roles = package_asset_roles(asset_html, layout)
                    missing_declared = declared_roles - detected_roles
                    if missing_declared:
                        errors.append(
                            f"{label}: selected family asset does not provide declared roles {sorted(missing_declared)} "
                            "through explicit data-package-role markers"
                        )
            route = module.get("package_route")
            if not isinstance(route, dict):
                errors.append(f"{label}: package_route is required")
            else:
                facts_v2 = route.get("source_facts_v2")
                derived_eligible: set[str] | None = None
                expected_ranked: list[str] | None = None
                if facts_v2 is None:
                    errors.append(
                        f"{label}: package_route.source_facts_v2 is required; "
                        "legacy source_facts is historical metadata only and cannot route or validate a Package"
                    )
                else:
                    try:
                        route_model = package_route_model()
                        v2_errors = route_model.validate_source_facts_v2(facts_v2)
                        errors.extend(f"{label}: {error}" for error in v2_errors)
                        if not v2_errors:
                            relation = route_model.relation_signature(facts_v2)
                            derived_eligible = route_model.derive_candidates_v2(facts_v2)
                            expected_ranked = route_model.rank_candidates_v2(facts_v2)
                            if route.get("relation_signature") != relation:
                                errors.append(
                                    f"{label}: package_route.relation_signature disagrees with source_facts_v2; expected {relation}"
                                )
                    except Exception as exc:
                        errors.append(f"{label}: Package v2 route model failed: {exc}")
                if isinstance(family, dict) and str(route.get("selected_layout", "")).upper() != str(family.get("layout", "")).upper():
                    errors.append(f"{label}: package_route.selected_layout must equal package_family.layout")
                ranked = route.get("ranked_candidates")
                assessment = route.get("candidate_assessment")
                selected = str(route.get("selected_layout", "")).upper()
                if "eligible_layouts" in route:
                    errors.append(f"{label}: package_route.eligible_layouts is retired; ranked_candidates is authoritative")
                if "recommended_layout" in route:
                    errors.append(f"{label}: package_route.recommended_layout is retired; ranked_candidates plus selection_override are authoritative")
                normalized_ranked = [str(value).upper() for value in ranked] if isinstance(ranked, list) else []
                if not normalized_ranked or len(normalized_ranked) != len(set(normalized_ranked)):
                    errors.append(f"{label}: package_route.ranked_candidates must be a non-empty unique ordered list")
                elif derived_eligible is not None and set(normalized_ranked) != derived_eligible:
                    errors.append(f"{label}: ranked_candidates must contain every structurally compatible Package layout exactly once")
                elif expected_ranked is not None and normalized_ranked != expected_ranked:
                    errors.append(f"{label}: ranked_candidates disagrees with Package route model; expected {expected_ranked}")
                else:
                    resolved_selected = normalized_ranked[0] if normalized_ranked else ""
                    override_errors = []
                    if expected_ranked is not None:
                        resolved_selected, override_errors = route_model.selected_layout_v2(
                            facts_v2,
                            route.get("selection_override"),
                            {"user-current-turn", "full-poster-contract"},
                        )
                    errors.extend(f"{label}: {error}" for error in override_errors)
                    if selected != resolved_selected:
                        errors.append(f"{label}: selected_layout must equal the default first candidate or the valid recorded selection_override")
                if not isinstance(assessment, list) or not assessment:
                    errors.append(f"{label}: package_route.candidate_assessment must be the canonical non-empty Package assessment list")
                else:
                    normalized = set(normalized_ranked)
                    assessed_ids = [str(value.get("layout", "")).upper() for value in assessment if isinstance(value, dict)]
                    assessed = set(assessed_ids)
                    if len(assessed_ids) != len(assessment) or len(assessed_ids) != len(assessed):
                        errors.append(f"{label}: candidate_assessment requires one unique layout per list item")
                    if assessed != normalized:
                        errors.append(f"{label}: candidate_assessment must cover exactly every ranked Package candidate")
                    for index, evidence in enumerate(assessment):
                        candidate_id = str(evidence.get("layout", "")).upper() if isinstance(evidence, dict) else ""
                        if not isinstance(evidence, dict) or not isinstance(evidence.get("reason"), str) or not evidence["reason"].strip():
                            errors.append(f"{label}: candidate_assessment[{index}] needs layout and a non-empty reason")
                            continue
                        if "status" in evidence:
                            errors.append(f"{label}: candidate_assessment[{index}].status is retired; selection comes from ranked_candidates plus an optional recorded override")
        for override in module.get("allowed_css_overrides", []):
            if not override.get("selector") or not override.get("property") or not override.get("reason"):
                errors.append(f"{label}: every CSS override needs selector, property and reason")
            elif override.get("source") not in {"user-current-turn", "full-poster-contract"}:
                errors.append(f"{label}: every CSS override source must be user-current-turn or full-poster-contract")
            elif plan.get("version") == 2 and (("," in str(override["selector"]) and not override.get("legacy_group")) or str(override["selector"]).strip() in {"*", "* *"}):
                errors.append(f"{label}: v2 CSS override must name exactly one non-wildcard selector")
        for locked in module.get("locked_css_properties", []):
            if not locked.get("selector") or not locked.get("property") or not locked.get("reason"):
                errors.append(f"{label}: every locked CSS property needs selector, property and reason")
    for group, assets in package_group_assets.items():
        if len(assets) > 1:
            errors.append(
                f"package_group {group!r} mixes assets: {sorted(assets)}; price, benefits and rules must come from the same package asset"
            )
    has_package = any(str(module.get("id", "")).startswith("package-") for module in modules)
    if has_package:
        package_style = (plan.get("preflight") or {}).get("package_style")
        if not isinstance(package_style, dict) or not str(package_style.get("id", "")).strip():
            errors.append("preflight.package_style.id is required whenever package assets are selected; use `default` or an explicit style such as `oriental`")
        elif package_style.get("id") == "oriental":
            if not package_style.get("reference"):
                errors.append("preflight.package_style.reference is required for oriental package style")
            if not package_style.get("header_component"):
                errors.append("preflight.package_style.header_component is required for oriental package style")
            if not package_style.get("font_asset"):
                errors.append("preflight.package_style.font_asset is required for oriental package style")
            if "expected_role_counts" in package_style or "expected_role_counts_source" in package_style:
                errors.append("preflight.package_style.expected_role_counts is retired; freeze derives minimum_role_counts")
            counts = package_style.get("minimum_role_counts")
            required_roles = ("header", "price-room-copy", "benefit-tag", "benefit-body", "rule-key", "rule-body")
            if not isinstance(counts, dict):
                errors.append("preflight.package_style.minimum_role_counts is required for oriental package style")
            else:
                for role in required_roles:
                    if not isinstance(counts.get(role), int) or counts.get(role) < 0:
                        errors.append(f"preflight.package_style.minimum_role_counts.{role} must be a non-negative integer")
    poster_style = (plan.get("preflight") or {}).get("poster_style")
    oriental_requested = (
        isinstance(poster_style, dict) and poster_style.get("id") == "oriental"
    ) or (
        isinstance((plan.get("preflight") or {}).get("package_style"), dict)
        and (plan.get("preflight") or {}).get("package_style", {}).get("id") == "oriental"
    ) or (
        isinstance((plan.get("preflight") or {}).get("zone1"), dict)
        and (plan.get("preflight") or {}).get("zone1", {}).get("style_variant") == "oriental"
    )
    if oriental_requested:
        if not isinstance(poster_style, dict) or poster_style.get("id") != "oriental":
            errors.append("preflight.poster_style.id must be oriental whenever any Oriental module style is selected")
        elif pathlib.Path(str(poster_style.get("title_accent_component", ""))).expanduser().resolve() != ORIENTAL_TITLE_ACCENT.resolve():
            errors.append(f"preflight.poster_style.title_accent_component must use {ORIENTAL_TITLE_ACCENT}")
        else:
            if pathlib.Path(str(poster_style.get("theme_component", ""))).expanduser().resolve() != ORIENTAL_THEME.resolve():
                errors.append(f"preflight.poster_style.theme_component must use {ORIENTAL_THEME}")
            if pathlib.Path(str(poster_style.get("hero_style_reference", ""))).expanduser().resolve() != ORIENTAL_HERO_STYLE.resolve():
                errors.append(f"preflight.poster_style.hero_style_reference must use {ORIENTAL_HERO_STYLE}")
            module_references = poster_style.get("module_references")
            if not isinstance(module_references, dict):
                errors.append("preflight.poster_style.module_references is required for Oriental rooms and notice")
            else:
                for key, expected in (("rooms", ORIENTAL_ROOMS_REFERENCE), ("notice", ORIENTAL_NOTICE_REFERENCE)):
                    if pathlib.Path(str(module_references.get(key, ""))).expanduser().resolve() != expected.resolve():
                        errors.append(f"preflight.poster_style.module_references.{key} must use {expected}")
    prompt_contract = plan.get("hero_prompt_contract")
    if prompt_contract is not None:
        for key in ("file", "contract_file", "validation_report", "visible_title", "visible_price", "required_phrases"):
            if not prompt_contract.get(key):
                errors.append(f"hero_prompt_contract.{key} is required")
        if (
            prompt_contract.get("single_highlight")
            and not registered_hero_layout_id(plan)
            and not prompt_contract.get("require_title_highlight_price_order")
        ):
            errors.append("hero_prompt_contract must require title-highlight-price order for a single highlight")
    touring_run = plan.get("hero_touring_run")
    if touring_run is not None:
        if not isinstance(touring_run, dict):
            errors.append("hero_touring_run must be an object")
        else:
            for key in (
                "run_file",
                "validation_report",
                "selected_output",
                "selected_result_id",
                "output_sha256",
            ):
                if not touring_run.get(key):
                    errors.append(f"hero_touring_run.{key} is required")
    has_zone1 = any(str(module.get("id", "")).startswith("zone1-") for module in modules)
    if has_zone1 and not plan.get("content_contract"):
        errors.append("content_contract is required whenever Zone1 assets are selected")
    source_wireframe = str(plan.get("source_wireframe", "")).strip()
    if source_wireframe.lower().endswith(".pdf"):
        evidence = plan.get("pdf_content_evidence")
        if not isinstance(evidence, dict):
            errors.append("pdf_content_evidence is required for PDF wireframes")
        else:
            for key in ("report", "status", "report_sha256"):
                if not evidence.get(key):
                    errors.append(f"pdf_content_evidence.{key} is required")
    return errors


def validate_layout_decisions(zone1: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    decisions = zone1.get("layout_decisions")
    if not isinstance(decisions, list) or not decisions:
        return ["zone1.layout_decisions must be a non-empty list"]
    seen: set[str] = set()
    for index, item in enumerate(decisions):
        label = f"zone1.layout_decisions[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        section_id = str(item.get("section_id", "")).strip()
        eligible = item.get("eligible_layouts")
        selected = str(item.get("selected", "")).strip()
        reasons = item.get("reasons")
        if not section_id or section_id in seen:
            errors.append(f"{label}.section_id is missing or duplicated")
        seen.add(section_id)
        if not isinstance(eligible, list) or not eligible or not all(isinstance(x, str) and x.strip() for x in eligible):
            errors.append(f"{label}.eligible_layouts must contain at least one layout")
        elif selected not in eligible:
            errors.append(f"{label}.selected must be one of eligible_layouts")
        if not isinstance(reasons, list) or not reasons or not all(isinstance(x, str) and x.strip() for x in reasons):
            errors.append(f"{label}.reasons must explain the selection")
        signature = item.get("image_signature")
        if not isinstance(signature, dict) or any(
            not isinstance(signature.get(key, 0), int) or signature.get(key, 0) < 0
            for key in ("landscape", "portrait")
        ):
            errors.append(f"{label}.image_signature must declare non-negative landscape/portrait counts")
        # mixed_five_mosaic: exact five-photo mixed signatures carry a strong
        # user-intent signal and default to their orientation-safe mosaic.
        if isinstance(signature, dict):
            mixed_five_defaults = {
                (2, 3): "layout-5mosaic-3p2l",
            }
            if selected == "layout-5mosaic-3l2p" or (
                isinstance(eligible, list) and "layout-5mosaic-3l2p" in eligible
            ):
                errors.append(f"{label}: layout-5mosaic-3l2p has been removed and is not eligible")
            expected_mosaic = mixed_five_defaults.get((signature.get("landscape"), signature.get("portrait")))
            if expected_mosaic:
                if not isinstance(eligible, list) or expected_mosaic not in eligible:
                    errors.append(f"{label}: exact mixed five-photo signature must include {expected_mosaic} in eligible_layouts")
                if selected != expected_mosaic:
                    override = item.get("mixed_five_mosaic_override")
                    authorized = isinstance(override, dict) and override.get("authorized_by") == "current-user"
                    reason = str(override.get("reason", "")).strip() if isinstance(override, dict) else ""
                    if not authorized or not reason:
                        errors.append(
                            f"{label}: exact mixed five-photo signature defaults to {expected_mosaic}; "
                            "a different recipe requires mixed_five_mosaic_override authorized_by=current-user with a reason"
                        )
        if selected == "layout-split3":
            if not isinstance(signature, dict) or signature.get("landscape") != 2 or signature.get("portrait") != 0:
                errors.append(f"{label}: layout-split3 requires exactly two landscape images and no portrait images")
            eligibility = item.get("split3_eligibility")
            required_flags = (
                "second_image_continuous_panorama",
                "critical_subjects_clear_of_dividers",
                "adjacent_rhythm_requires_variation",
            )
            if not isinstance(eligibility, dict) or any(eligibility.get(flag) is not True for flag in required_flags):
                errors.append(f"{label}: layout-split3 requires all split3_eligibility flags to be true")
            if item.get("fallback_layout") != "double-stack" or "double-stack" not in (eligible or []):
                errors.append(f"{label}: layout-split3 must retain double-stack as its eligible fallback_layout")
        if isinstance(signature, dict) and signature.get("landscape") == 4 and signature.get("portrait") == 0:
            if selected not in {"layout-landscape-stack", "layout-1l2s1l"}:
                errors.append(f"{label}: four landscape images must use layout-landscape-stack or layout-1l2s1l")
            if selected == "layout-1l2s1l":
                roles = item.get("layout_1l2s1l_roles")
                if not isinstance(roles, dict) or roles.get("large_indices") != [0, 3] or roles.get("support_pair_indices") != [1, 2]:
                    errors.append(f"{label}: layout-1l2s1l must render large indices [0,3] with support pair indices [1,2]")
    return errors


def validate_opener_title(zone1: Any, contract: dict[str, Any]) -> list[str]:
    """Shared Full Poster opener preflight; independent of the image-layout route."""
    if not isinstance(zone1, dict):
        return ["zone1: preflight decision block is required"]
    errors: list[str] = []
    title_mode = zone1.get("opener_title_mode")
    opener_title = zone1.get("opener_title")
    if title_mode not in {"single", "semantic-two-line"}:
        errors.append("zone1: opener_title_mode must be single or semantic-two-line")
    if not isinstance(opener_title, dict) or not opener_title.get("source"):
        errors.append("zone1: opener_title.source and normalized display_lines are required")
    else:
        source = str(opener_title["source"])
        delimiter = opener_title.get("delimiter")
        display_lines = opener_title.get("display_lines")
        font_size = opener_title.get("font_size_px")
        normalized_chars = len(re.sub(r"\s", "", source))
        opener_contract = contract.get("zone1_opener", {})
        if zone1.get("style_variant") == "modern":
            opener_contract = {**opener_contract, **contract.get("modern_style", {}).get("zone1_opener", {})}
        default_size = opener_contract.get("default_font_size_px")
        step_down_min = opener_contract.get("step_down_min_chars")
        allowed_step_down = set(opener_contract.get("allowed_step_down_px", []))
        if font_size == default_size:
            pass
        elif font_size in allowed_step_down:
            measurement = opener_title.get("font_measurement")
            if not opener_title.get("font_step_down_reason"):
                errors.append("zone1: font step-down requires font_step_down_reason")
            if not isinstance(measurement, dict):
                errors.append("zone1: font step-down requires font_measurement evidence")
            else:
                available = measurement.get("available_width_px")
                default_width = measurement.get("default_width_px")
                selected_width = measurement.get("selected_width_px")
                if not all(isinstance(value, (int, float)) for value in (available, default_width, selected_width)):
                    errors.append("zone1: font_measurement widths must be numeric")
                elif default_width <= available or selected_width > available:
                    errors.append("zone1: font step-down requires default_width_px > available_width_px and selected_width_px <= available_width_px")
        else:
            errors.append(f"zone1: opener font_size_px must be {default_size} or one of {sorted(allowed_step_down)}")
        parenthetical = re.match(r"^(.*?)([（(][^）)]*[）)])\s*$", source)
        if parenthetical:
            expected_lines = [parenthetical.group(1), parenthetical.group(2)]
            if not expected_lines[0] or display_lines != expected_lines:
                errors.append("zone1: a trailing parenthetical suffix must be preserved intact as the second line; all preceding symbols including ｜/| remain on line one")
            elif title_mode != "semantic-two-line":
                errors.append("zone1: a trailing parenthetical suffix requires semantic-two-line mode")
        elif delimiter in {"｜", "|"} and display_lines != [source]:
            errors.append("zone1: ｜/| is visible title copy, not an automatic breakpoint or removable delimiter")
        elif title_mode == "semantic-two-line" and not opener_title.get("manual_break_reason"):
            errors.append("zone1: a delimiter-free semantic two-line opener requires manual_break_reason")
    return errors


def validate_zone2_layout_decisions(zone2: dict[str, Any]) -> list[str]:
    """Fail closed on generic three-photo routing that ignores hierarchy/crop."""
    errors: list[str] = []
    decisions = zone2.get("layout_decisions")
    if not isinstance(decisions, list) or not decisions:
        return ["zone2.layout_decisions must be a non-empty list"]

    aliases = {
        "3-A": "3-A", "3A": "3-A", "F4": "3-A", "F7": "3-A",
        "3-B": "3-B", "3B": "3-B", "F2": "3-B", "F3": "3-B",
        "3-C": "3-C", "3C": "3-C", "F5": "3-C", "F9": "3-C", "F5-TALL": "3-C",
    }
    primary_tokens = ("主图", "大图", "首图")

    for index, item in enumerate(decisions):
        label = f"zone2.layout_decisions[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{label} must be an object")
            continue
        eligible = item.get("eligible_layouts")
        if not isinstance(eligible, list) or not eligible or not all(isinstance(value, str) and value.strip() for value in eligible):
            errors.append(f"{label}.eligible_layouts must contain at least one layout")
            continue
        if item.get("selected") not in eligible:
            errors.append(f"{label}.selected must be one of eligible_layouts")
        if item.get("image_signature") == {"landscape": 2, "portrait": 3}:
            eligible = item.get("eligible_layouts")
            expected = "layout-5mosaic-3p2l"
            if not isinstance(eligible, list) or expected not in eligible or item.get("selected") != expected:
                errors.append(
                    f"{label}: exact 2-landscape plus 3-portrait Zone2 signature requires {expected}"
                )
            continue
        signature = item.get("image_signature")
        preferred = "double-stack" if signature == {"landscape": 2, "portrait": 0} else "3-C" if signature == {"landscape": 3, "portrait": 0} else None
        if preferred:
            picked = aliases.get(str(item.get("selected", "")).upper(), str(item.get("selected", "")))
            override = item.get("selection_override") or {}
            user_override = isinstance(override, dict) and override.get("source") == "user-current-turn" and all(str(override.get(k, "")).strip() for k in ("quote", "reason"))
            evidence = item.get("vertical_layout_conflict") or {}
            images = item.get("source_images") or []
            paths = {im.get("path") for im in images if isinstance(im, dict)}
            content_exception = (isinstance(evidence, dict) and evidence.get("kind") in {"crop-budget", "subject-obscured"}
                and evidence.get("image_path") in paths and bool(str(evidence.get("reason", "")).strip())
                and evidence.get("preferred_layout") == preferred
                and bool(str(evidence.get("alternative_preserves_content", "")).strip()))
            if picked != preferred and not (user_override or content_exception):
                errors.append(f"{label}: vertical-first requires {preferred}; horizontal alternatives need explicit user selection or image-specific content conflict evidence")
            if preferred == "double-stack":
                if preferred not in eligible:
                    errors.append(f"{label}: two landscape photos must evaluate double-stack")
                continue
        if signature != {"landscape": 3, "portrait": 0}:
            continue
        eligible_raw = item.get("eligible_layouts")
        eligible = {
            aliases.get(str(value).strip().upper(), str(value).strip().upper())
            for value in eligible_raw or []
        }
        if not {"3-A", "3-B", "3-C"}.issubset(eligible):
            errors.append(f"{label}: three landscape photos must compare 3-A, 3-B and 3-C")
        selected_raw = str(item.get("selected", "")).strip().upper()
        selected = aliases.get(selected_raw, selected_raw)
        source_images = item.get("source_images")
        if not isinstance(source_images, list) or len(source_images) != 3:
            errors.append(f"{label}.source_images must freeze exactly three paths and dimensions")
            continue
        primary_paths: list[str] = []
        for image in source_images:
            if not isinstance(image, dict) or not image.get("path") or not all(
                isinstance(image.get(key), int) and image.get(key) > 0 for key in ("width", "height")
            ):
                errors.append(f"{label}.source_images entries require path and positive integer width/height")
                continue
            stem = pathlib.Path(str(image["path"])).stem
            if stem == "大" or any(token in stem for token in primary_tokens) or image.get("role") == "primary":
                primary_paths.append(str(image["path"]))
        declared_primary = str(item.get("primary_image", "")).strip()
        if primary_paths:
            if selected not in {"3-B", "3-C"}:
                errors.append(f"{label}: primary-image signal requires a large slot in 3-B or 3-C")
            if declared_primary not in primary_paths:
                errors.append(f"{label}.primary_image must identify the signaled image used in the large slot")

        assessment = item.get("candidate_assessment")
        if not isinstance(assessment, dict):
            errors.append(f"{label}.candidate_assessment is required for three-photo routing")
            continue
        assessed = {aliases.get(str(key).strip().upper(), str(key).strip().upper()): value for key, value in assessment.items()}
        if not eligible.issubset(assessed):
            errors.append(f"{label}.candidate_assessment must cover every eligible layout")
        selected_entries = [key for key, value in assessed.items() if isinstance(value, dict) and value.get("status") == "selected"]
        if selected_entries != [selected]:
            errors.append(f"{label}: exactly the selected layout must have candidate status=selected")
        for candidate, evidence in assessed.items():
            if candidate not in eligible:
                continue
            if not isinstance(evidence, dict) or evidence.get("status") not in {"selected", "rejected"} or not str(evidence.get("reason", "")).strip():
                errors.append(f"{label}.candidate_assessment.{candidate} requires status and reason")
        if selected == "3-A":
            crop = assessed.get("3-A", {}).get("horizontal_crop_by_image") if isinstance(assessed.get("3-A"), dict) else None
            if not isinstance(crop, list) or len(crop) != 3 or not all(isinstance(value, (int, float)) for value in crop):
                errors.append(f"{label}: selected 3-A requires three horizontal_crop_by_image values")
            elif any(value > 0.25 or value < 0 for value in crop):
                errors.append(f"{label}: 3-A horizontal crop must be between 0 and 0.25 for every image")
            if not isinstance(assessed.get("3-B"), dict) or assessed["3-B"].get("status") != "rejected":
                errors.append(f"{label}: selected 3-A must explicitly reject 3-B with evidence")
    return errors


def validate_full_poster_contract(contract: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if contract.get("version") != 1:
        errors.append("full-poster contract.version must be 1")
    titles = contract.get("module_titles")
    if not isinstance(titles, dict):
        errors.append("full-poster contract.module_titles is required")
    else:
        for key in ("allowed_states", "defaults", "standard_content", "standard_style"):
            if not titles.get(key):
                errors.append(f"full-poster contract.module_titles.{key} is required")
    for section in (
        "hero_topbar",
        "hero_composition",
        "zone1_opener",
        "hero_soft_fade",
        "export_preview",
    ):
        if not isinstance(contract.get(section), dict):
            errors.append(f"full-poster contract.{section} is required")
    allowed_checkers = {
        "preflight", "render-validator", "regression", "poster-validator",
        "module-validator", "asset-harness", "human-visual"
    }
    rules = contract.get("rules")
    if not isinstance(rules, list) or not rules:
        errors.append("full-poster contract.rules must be a non-empty list")
    else:
        ids: set[str] = set()
        for rule in rules:
            rule_id = str(rule.get("id", ""))
            if not rule_id or rule_id in ids:
                errors.append(f"full-poster contract rule id is missing or duplicated: {rule_id!r}")
            ids.add(rule_id)
            checkers = rule.get("checker")
            if not isinstance(checkers, list) or not checkers:
                errors.append(f"{rule_id}: every contract rule requires at least one checker")
            elif unknown := set(checkers) - allowed_checkers:
                errors.append(f"{rule_id}: unknown checkers: {sorted(unknown)}")
            if rule.get("level") == "hard" and checkers == ["human-visual"]:
                errors.append(f"{rule_id}: hard rules cannot rely only on human visual review")
    return errors


def source_image_path(image_package: dict[str, Any], image: dict[str, Any]) -> pathlib.Path:
    """Resolve an image entry against the package source directory."""
    value = image.get("path") or image.get("relative_path")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("image entry requires path or relative_path")
    path = pathlib.Path(value).expanduser()
    if not path.is_absolute():
        source = pathlib.Path(str(image_package.get("source", ""))).expanduser()
        path = source / path
    return path.resolve()


def rooms_photo_selection_errors(image_package: dict[str, Any]) -> list[str]:
    """Check review evidence and freshness, not the visual truth of the judgement."""
    errors = []
    groups = ((image_package.get("modules") or {}).get("rooms") or {}).get("groups") or {}
    for name, group in groups.items():
        images = group.get("images") or []
        if not images:
            continue
        prefix = f"ROOMS-PHOTO-SELECTION-016: {name!r}: "
        review = group.get("selection") or {}
        if not isinstance(review, dict) or review.get("visually_reviewed") is not True:
            errors.append(prefix + "missing visual selection review before freeze")
            continue
        paths = [str(source_image_path(image_package, item)) for item in images]
        ordered = review.get("ordered_images")
        if not isinstance(ordered, list) or any(not isinstance(item, dict) for item in ordered):
            errors.append(prefix + "ordered_images must record every reviewed image")
            continue
        reviewed_paths = [str(pathlib.Path(str(item.get("path", ""))).expanduser().resolve()) for item in ordered]
        if reviewed_paths != paths:
            errors.append(prefix + "reviewed order differs from image-package order")
        for item in ordered:
            path = pathlib.Path(str(item.get("path", "")))
            if not path.is_file() or item.get("sha256") != sha256(path):
                errors.append(prefix + f"review source changed or missing: {path}")
            if not str(item.get("role") or "").strip() or not str(item.get("reason") or "").strip():
                errors.append(prefix + "each image needs its visual role and selection reason")
        reviewed_main = str(pathlib.Path(str(review.get("main_photo_path", ""))).expanduser().resolve())
        if len(paths) in (1, 3) and reviewed_main != paths[0]:
            errors.append(prefix + "reviewed main photo must match the main slot")
        if not str(review.get("crop_review") or "").strip():
            errors.append(prefix + "missing observation of the selected layout's actual crop")
    return errors


def rooms_image_bindings_from_package(image_package: dict[str, Any]) -> list[dict[str, Any]]:
    """Create stable per-room exact-path bindings from image-package.json."""
    manifest = load_json(STANDARD_ROOMS_MANIFEST)
    layout_routes = manifest.get("layout_routes") or {}
    dom_contracts = manifest.get("layout_dom_contracts") or {}
    allowed_orientation = str((manifest.get("pair_policy") or {}).get("allowed_orientation") or "landscape")
    groups = ((image_package.get("modules") or {}).get("rooms") or {}).get("groups") or {}
    if not isinstance(groups, dict):
        return []
    bindings: list[dict[str, Any]] = []
    for group_name, group in groups.items():
        images = group.get("images") if isinstance(group, dict) else None
        if not isinstance(images, list) or not images:
            continue
        paths = [str(source_image_path(image_package, image)) for image in images]
        orientations = [str(image.get("orientation") or "").lower() for image in images]
        layout = layout_routes.get(str(len(paths)))
        dom_contract = dom_contracts.get(str(layout), {})
        pair_indices = dom_contract.get("pair_image_indices") or []
        pair_orientations = [orientations[index] for index in pair_indices if index < len(orientations)]
        expected_pair_orientation = (
            pair_orientations[0]
            if pair_orientations
            and len(pair_orientations) == len(pair_indices)
            and len(set(pair_orientations)) == 1
            and pair_orientations[0] == allowed_orientation
            else None
        )
        bindings.append({
            "source_group": str(group_name),
            "required_image_count": len(paths),
            "required_image_paths": paths,
            "expected_layout": layout,
            "required_image_orientations": orientations,
            "allowed_image_orientation": allowed_orientation,
            "expected_dom": dom_contract,
            "expected_pair_orientation": expected_pair_orientation,
        })
    return bindings


def rooms_preflight_binding_errors(bindings: list[dict[str, Any]]) -> list[str]:
    """Block Rooms freeze until every source count has a canonical approved route."""
    if not bindings:
        return ["Rooms is selected but image-package.json has no non-empty rooms groups"]
    errors: list[str] = []
    for binding in bindings:
        group = str(binding.get("source_group", ""))
        count = int(binding.get("required_image_count", 0))
        layout = binding.get("expected_layout")
        dom = binding.get("expected_dom")
        if not layout or not isinstance(dom, dict) or not dom:
            errors.append(
                f"Rooms preflight: source group {group!r} has {count} images but no approved route in "
                f"{STANDARD_ROOMS_MANIFEST}; Rooms supports only 1 to 3 images per room"
            )
            continue
        orientations = binding.get("required_image_orientations") or []
        allowed_orientation = str(binding.get("allowed_image_orientation") or "landscape")
        invalid_orientations = [value for value in orientations if value != allowed_orientation]
        if invalid_orientations:
            errors.append(
                f"Rooms preflight: source group {group!r} accepts landscape images only; "
                f"got orientations {orientations}"
            )
            continue
        pair_indices = dom.get("pair_image_indices") or []
        if pair_indices and not binding.get("expected_pair_orientation"):
            pair_values = [orientations[index] for index in pair_indices if index < len(orientations)]
            errors.append(
                f"Rooms preflight: source group {group!r} pair images must all be landscape; got {pair_values}"
            )
    return errors


def normalize_room_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.replace("（", "(").replace("）", ")")).strip()


def normalize_room_meta(value: str) -> str:
    normalized = value.replace("平方米", "m²").replace("平米", "m²").replace("㎡", "m²")
    normalized = re.sub(r"\s*｜\s*", "｜", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def bind_rooms_content(
    bindings: list[dict[str, Any]], content_contract: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[str]]:
    """Bind PDF room copy to exact image groups without fuzzy name guessing."""
    rooms = content_contract.get("rooms")
    if not isinstance(rooms, list) or not rooms:
        return [], ["Rooms is selected but content-contract.json rooms is missing or empty"]
    by_group = {str(binding.get("source_group", "")): binding for binding in bindings}
    bound: list[dict[str, Any]] = []
    errors: list[str] = []
    used_groups: set[str] = set()
    for index, room in enumerate(rooms):
        if not isinstance(room, dict):
            errors.append(f"content-contract.json rooms[{index}] must be an object")
            continue
        name = str(room.get("name") or "").strip()
        meta = str(room.get("meta") or "").strip()
        explicit_group = str(room.get("source_group") or "").strip()
        group = explicit_group or (name if name in by_group else "")
        if not name or not meta:
            errors.append(f"content-contract.json rooms[{index}] requires non-empty name and meta")
        if not group:
            errors.append(
                f"content-contract.json rooms[{index}] {name!r} does not exactly match an image group; "
                "set source_group explicitly after user confirmation"
            )
            continue
        if group not in by_group:
            errors.append(f"content-contract.json rooms[{index}] source_group {group!r} is absent from image-package.json")
            continue
        if group in used_groups:
            errors.append(f"content-contract.json Rooms source_group {group!r} is bound more than once")
            continue
        used_groups.add(group)
        item = dict(by_group[group])
        request = room.get("presentation_request")
        if request is not None:
            if (not isinstance(request, dict) or request.get("source") != "user"
                    or request.get("intent") not in {"single", "emphasis", "stack", "pair"}
                    or not all(isinstance(request.get(k), str) and request[k].strip()
                               for k in ("message_ref", "user_quote"))):
                errors.append(f"Rooms {group!r}: presentation_request requires explicit user intent and message evidence")
            elif request["intent"] in {"single", "pair"}:
                layout = request["intent"]
                count = 1 if layout == "single" else 2
                if item["required_image_count"] != count:
                    errors.append(f"Rooms {group!r}: {layout} request requires {count} selected photos; update image inventory before freeze")
                else:
                    item.update(expected_layout=layout,
                                expected_pair_orientation="landscape" if layout == "pair" else None,
                                expected_dom=load_json(STANDARD_ROOMS_MANIFEST)["layout_dom_contracts"][layout],
                                presentation_request=request)
            elif request["intent"] in {"emphasis", "stack"}:
                if item["required_image_count"] != 2:
                    errors.append(f"Rooms {group!r}: emphasized stack route only supports two photos")
                else:
                    item.update(expected_layout="stack", expected_pair_orientation=None,
                                expected_dom=load_json(STANDARD_ROOMS_MANIFEST)["layout_dom_contracts"]["stack"],
                                presentation_request=request)
        item.update({
            "content_index": index,
            "expected_name": normalize_room_name(name),
            "expected_meta": normalize_room_meta(meta),
        })
        bound.append(item)
    unused = sorted(by_group.keys() - used_groups)
    if unused:
        errors.append(f"image-package.json Rooms groups are not bound to PDF room copy: {unused}")
    return bound, errors


def validate_rooms_image_usage(
    bindings: list[dict[str, Any]], html: str, html_path: pathlib.Path,
    validation_profile: str = "single",
) -> list[str]:
    """Require each frozen room source image exactly once in its own room card."""
    if not bindings:
        return []
    parser = RoomImageUsageParser()
    parser.feed(html)
    errors = list(parser.errors)
    if validation_profile == "tongdui":
        scope = PosterThemeTitleParser()
        scope.feed(html)
        groups = scope.room_root_groups
        if not groups or None in groups or len(set(groups)) != len(groups):
            errors.append("Tongdui Rooms image usage: require exactly one .rooms root per distinct exchange group")
    elif parser.rooms_root_count != 1:
        errors.append(f"Rooms image usage: expected exactly one .rooms root, found {parser.rooms_root_count}")
    expected = {str(item.get("source_group", "")): item for item in bindings}
    rendered: dict[str, list[dict[str, Any]]] = {}
    for room in parser.rooms:
        group = str(room.get("group", ""))
        if group:
            rendered.setdefault(group, []).append(room)
    expected_order = [str(item.get("source_group", "")) for item in bindings]
    rendered_order = [str(room.get("group", "")) for room in parser.rooms if str(room.get("group", ""))]
    if rendered_order != expected_order:
        errors.append(
            f"Rooms content order differs from content-contract.json: expected {expected_order}, rendered {rendered_order}"
        )
    for group in sorted(rendered.keys() - expected.keys()):
        errors.append(f"Rooms image usage: unknown rendered source group {group!r}")
    for group, binding in expected.items():
        matches = rendered.get(group, [])
        if not matches:
            errors.append(f"Rooms image usage: missing rendered room for source group {group!r}")
            continue
        if len(matches) != 1:
            errors.append(f"Rooms image usage: source group {group!r} is rendered {len(matches)} times; expected once")
            continue
        room = matches[0]
        if (
            room.get("header_count") != 1
            or room.get("photos_count") != 1
            or room.get("name_count") != 1
            or room.get("meta_count") != 1
            or room.get("direct_order") != ["header", "photos"]
        ):
            errors.append(
                f"Rooms content: {group!r} requires one direct header followed by one direct photos carrier, "
                f"with one name and one meta; got header={room.get('header_count')}, photos={room.get('photos_count')}, "
                f"name={room.get('name_count')}, meta={room.get('meta_count')}, order={room.get('direct_order')}"
            )
        actual_name = normalize_room_name("".join(room.get("name_parts") or []))
        actual_meta = normalize_room_meta("".join(room.get("meta_parts") or []))
        if "expected_name" in binding and actual_name != binding.get("expected_name"):
            errors.append(
                f"Rooms content: {group!r} room name differs from content-contract.json: "
                f"expected {binding.get('expected_name')!r}, rendered {actual_name!r}"
            )
        if "expected_meta" in binding and actual_meta != binding.get("expected_meta"):
            errors.append(
                f"Rooms content: {group!r} room meta differs from content-contract.json: "
                f"expected {binding.get('expected_meta')!r}, rendered {actual_meta!r}"
            )
        expected_paths = [str(pathlib.Path(value).expanduser().resolve()) for value in binding.get("required_image_paths", [])]
        expected_count = len(expected_paths)
        expected_layout = binding.get("expected_layout")
        if expected_layout is None:
            errors.append(f"Rooms image usage: {group!r} has unsupported frozen image count {expected_count}")
        elif room.get("layout") != expected_layout:
            errors.append(
                f"Rooms image usage: {group!r} data-room-layout is {room.get('layout')!r}; "
                f"expected {expected_layout!r} for {expected_count} images"
            )
        try:
            declared_count = int(str(room.get("photo_count", "")))
        except ValueError:
            declared_count = -1
        if declared_count != expected_count:
            errors.append(
                f"Rooms image usage: {group!r} data-photo-count is {room.get('photo_count')!r}; "
                f"expected {expected_count}"
            )
        expected_dom = binding.get("expected_dom") or {}
        expected_roles = expected_dom.get("image_roles") or []
        expected_main_count = expected_dom.get("main_count")
        expected_pair_count = expected_dom.get("pair_count")
        actual_roles = [str(image.get("role")) for image in room["images"]]
        if (
            room.get("main_count") != expected_main_count
            or room.get("pair_count") != expected_pair_count
            or room.get("stack_count", 0) != expected_dom.get("stack_count", 0)
            or actual_roles != expected_roles
        ):
            errors.append(
                f"Rooms image usage: {group!r} DOM does not match {expected_layout!r}; "
                f"main={room.get('main_count')}, pair={room.get('pair_count')}, image_roles={actual_roles}"
            )
        expected_pair_orientation = binding.get("expected_pair_orientation")
        expected_pair_orientations = [expected_pair_orientation] if expected_pair_count else []
        if room.get("pair_orientations") != expected_pair_orientations:
            errors.append(
                f"Rooms image usage: {group!r} pair orientation is {room.get('pair_orientations')}; "
                f"expected {expected_pair_orientations} from verified source pixels"
            )
        actual_paths: list[str] = []
        for image in room["images"]:
            source_raw = str(image.get("source") or "")
            rendered_raw = str(image.get("rendered") or "")
            source_resolved = resolved_file_reference(source_raw, html_path) if source_raw else None
            rendered_resolved = resolved_file_reference(rendered_raw, html_path) if rendered_raw else None
            if source_raw and source_resolved is None:
                errors.append(f"Rooms image usage: {group!r} has non-local data-source-image {source_raw!r}")
            if rendered_raw and rendered_resolved is None:
                errors.append(f"Rooms image usage: {group!r} has non-local background-image {rendered_raw!r}")
            if source_resolved is not None and rendered_resolved is not None and source_resolved != rendered_resolved:
                errors.append(
                    f"Rooms image usage: {group!r} data-source-image does not match its rendered background-image: "
                    f"{source_resolved} != {rendered_resolved}"
                )
            if rendered_resolved is not None:
                actual_paths.append(str(rendered_resolved))
        expected_counter = Counter(expected_paths)
        actual_counter = Counter(actual_paths)
        missing = list((expected_counter - actual_counter).elements())
        extra = list((actual_counter - expected_counter).elements())
        if missing:
            errors.append(f"Rooms image usage: {group!r} is missing source images: {missing}")
        if extra:
            errors.append(f"Rooms image usage: {group!r} has duplicate, extra, or cross-room images: {extra}")
        if not missing and not extra and actual_paths != expected_paths:
            errors.append(
                f"Rooms image usage: {group!r} source image order differs from image-package.json; "
                f"expected {expected_paths}, rendered {actual_paths}"
            )
    return errors


def actual_image_orientation(image_package: dict[str, Any], image: dict[str, Any]) -> tuple[str, int, int, pathlib.Path]:
    """Read the source bitmap; never trust a hand-written orientation label."""
    path = source_image_path(image_package, image)
    if not path.is_file():
        raise ValueError(f"source image does not exist: {path}")
    with Image.open(path) as bitmap:
        width, height = bitmap.size
    orientation = "landscape" if width > height else "portrait" if height > width else "square"
    return orientation, width, height, path


def validate_image_source_truth(image_package: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for module_id, module in image_package.get("modules", {}).items():
        for group_id, group in module.get("groups", {}).items():
            for index, image in enumerate(group.get("images", [])):
                label = f"image-package {module_id}.{group_id}[{index}]"
                try:
                    actual, width, height, path = actual_image_orientation(image_package, image)
                except (OSError, ValueError) as exc:
                    errors.append(f"{label}: {exc}")
                    continue
                declared = str(image.get("orientation", "")).lower()
                if declared != actual:
                    errors.append(
                        f"{label}: declared orientation {declared!r} differs from source pixels "
                        f"{width}x{height} ({actual}) at {path}"
                    )
                if image.get("width") is not None and image.get("width") != width:
                    errors.append(f"{label}: declared width {image.get('width')} differs from source width {width}")
                if image.get("height") is not None and image.get("height") != height:
                    errors.append(f"{label}: declared height {image.get('height')} differs from source height {height}")
    return errors


def image_orientation_counts(image_package: dict[str, Any], module_id: str) -> dict[str, int]:
    """Return the source-pixel image-orientation signature for one poster module."""
    module = image_package.get("modules", {}).get(module_id, {})
    counts: dict[str, int] = {}
    for group in module.get("groups", {}).values():
        for image in group.get("images", []):
            orientation, _, _, _ = actual_image_orientation(image_package, image)
            counts[orientation] = counts.get(orientation, 0) + 1
    return counts


def image_group_orientation_counts(image_package: dict[str, Any], module_id: str, group_id: str) -> dict[str, int] | None:
    """Return one named image group signature, or None when the group is absent."""
    group = image_package.get("modules", {}).get(module_id, {}).get("groups", {}).get(group_id)
    if not isinstance(group, dict):
        return None
    counts: dict[str, int] = {}
    for image in group.get("images", []):
        orientation, _, _, _ = actual_image_orientation(image_package, image)
        counts[orientation] = counts.get(orientation, 0) + 1
    return counts


def bind_section_image_facts(block: dict[str, Any], image_package: dict[str, Any],
                             module_id: str, content: dict[str, Any]) -> list[str]:
    """Bind routing facts to source groups before either Zone's layout rules run.

    Reuse explicit content bindings or an unambiguous single-group input. Never
    guess a group by photo count, and never silently overwrite conflicting facts.
    """
    errors: list[str] = []
    decisions = block.get("layout_decisions")
    if not isinstance(decisions, list):
        return errors  # The existing layout validator reports this shape error.
    groups = image_package.get("modules", {}).get(module_id, {}).get("groups", {})
    source_sections = (content.get(module_id) or {}).get("sections") or []
    nonempty = {key for key, value in groups.items() if value.get("images")}
    photographic = [d for d in decisions if isinstance(d, dict) and d.get("selected") != "text-only"]
    used: set[str] = set()
    seen: set[str] = set()
    for index, decision in enumerate(decisions):
        label = f"{module_id}.layout_decisions[{index}]"
        if not isinstance(decision, dict):
            continue
        sid = str(decision.get("section_id", "")).strip()
        if not sid or sid in seen:
            errors.append(f"{label}: section_id is missing or duplicated")
        seen.add(sid)
        section = next((s for s in source_sections if s.get("id") == sid), {})
        if source_sections and not section:
            errors.append(f"{label}: section_id {sid!r} is absent from the content contract")
        content_group = section.get("source_group")
        group = decision.get("image_group") or decision.get("source_group")
        if group and content_group and group != content_group:
            errors.append(f"{label}: image_group {group!r} conflicts with content source_group {content_group!r}")
        if decision.get("image_group") and decision.get("source_group") and decision["image_group"] != decision["source_group"]:
            errors.append(f"{label}: image_group and source_group disagree")
        group = group or content_group
        text_only = decision.get("selected") == "text-only"
        if not group and sid in groups:
            group = sid
        if not group and not text_only and len(nonempty) == 1 and len(photographic) == 1:
            group = next(iter(nonempty))
        if group is None and text_only:
            entries = []
        elif not isinstance(group, str) or group not in groups:
            errors.append(f"{label}: image_group must identify an existing source group; ambiguous groups cannot be guessed")
            continue
        else:
            if group in used:
                errors.append(f"{label}: source group {group!r} is assigned to more than one section")
            used.add(group)
            decision["image_group"] = group
            entries = groups[group].get("images", [])
        actual = {"landscape": 0, "portrait": 0}
        source_facts: dict[str, tuple[int, int]] = {}
        unreadable = False
        for image in entries:
            try:
                orientation, width, height, path = actual_image_orientation(image_package, image)
            except (OSError, ValueError) as exc:
                errors.append(f"{label}: cannot read source image: {exc}")
                unreadable = True
                continue
            actual[orientation] = actual.get(orientation, 0) + 1
            source_facts[str(path)] = (width, height)
        if unreadable:
            continue
        if text_only and entries:
            errors.append(f"{label}: text-only cannot consume a source group containing images")
        declared = decision.get("image_signature")
        if declared is None:
            decision["image_signature"] = actual
        elif not isinstance(declared, dict) or any(
            key not in {"landscape", "portrait", "square"} or type(value) is not int or value < 0
            for key, value in declared.items()
        ):
            errors.append(f"{label}: image_signature requires non-negative integer orientation counts")
        elif any(declared.get(key, 0) != actual.get(key, 0) for key in set(declared) | set(actual)):
            errors.append(f"{label}: image_signature {declared} differs from source group {group!r} pixels {actual}")
        else:
            # Equivalent zero-count spellings must not bypass exact-signature routes.
            decision["image_signature"] = actual
        if "source_images" in decision:
            source_images = decision["source_images"]
            if not isinstance(source_images, list):
                errors.append(f"{label}: source_images must be a list")
                continue
            declared_paths = []
            for image in source_images:
                try:
                    path = str(source_image_path(image_package, image))
                except (AttributeError, TypeError, ValueError) as exc:
                    errors.append(f"{label}: invalid source_images entry: {exc}")
                    continue
                declared_paths.append(path)
                dimensions = source_facts.get(path)
                if dimensions and (image.get("width"), image.get("height")) != dimensions:
                    errors.append(f"{label}: source_images dimensions differ from source pixels for {path}")
            expected_paths = [str(source_image_path(image_package, image)) for image in entries]
            if Counter(declared_paths) != Counter(expected_paths):
                errors.append(f"{label}: source_images must contain exactly this group's images, without omissions or duplicates")
    missing = nonempty - used
    if missing:
        errors.append(f"{module_id}: source groups have no section layout decision: {sorted(missing)}")
    return errors


def oriental_s1_section_ids(plan, decisions):
    """Single poster has one S1; Tongdui has one first narrative per manifest group."""
    manifest_path = plan.get("tongdui_manifest")
    if not manifest_path:
        return [decisions[0].get("section_id")] if decisions else []
    manifest = load_json(pathlib.Path(manifest_path))
    groups = manifest.get("exchange_groups", [])
    sections = manifest.get("zone1_sections", [])
    ids = []
    for group in groups:
        first = next((x for x in sections if x.get("exchange_group") == group.get("id") and x.get("kind") == "narrative"), None)
        if first is None:
            raise ValueError("Tongdui group has no first narrative section: " + str(group.get("id")))
        ids.append(first["section_id"])
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Tongdui S1 sections must be nonempty and unique")
    return ids


def preflight_errors(plan: dict[str, Any], image_path: pathlib.Path) -> tuple[list[str], list[dict[str, str]]]:
    derive_oriental_role_counts(plan)
    """Check decisions that must be explicit before an asset plan can freeze.

    This deliberately checks the source assets again.  A valid plan comment is
    not proof that the selected atom actually contains the requested contract.
    """
    errors = validate_plan_shape(plan)
    checks: list[dict[str, str]] = []
    # Diagnostic only: do not confuse evidence completeness with semantic correctness.
    from zone1_mapping_audit import audit_mapping
    if plan.get("content_contract") and image_path.is_file():
        mapping_audit = audit_mapping(load_json(pathlib.Path(plan["content_contract"])), load_json(image_path))
        checks.append({"check": "zone1-mapping-evidence", "status": mapping_audit["status"],
                       "detail": json.dumps(mapping_audit, ensure_ascii=False)})
        for item in mapping_audit["issues"]:
            print(f"[needs-review] Zone1 {item['code']}: {item['message']}", file=sys.stderr)
    preflight = plan.get("preflight")
    if not isinstance(preflight, dict) or preflight.get("version") != 1:
        return errors + ["preflight.version must be 1"], checks
    package_style = preflight.get("package_style") or {}
    if package_style.get("id") == "oriental":
        reference = pathlib.Path(str(package_style.get("reference", ""))).expanduser().resolve()
        header_component = pathlib.Path(str(package_style.get("header_component", ""))).expanduser().resolve()
        font_asset = pathlib.Path(str(package_style.get("font_asset", ""))).expanduser().resolve()
        if reference != ORIENTAL_PACKAGE_STYLE.resolve():
            errors.append(f"oriental package style must reference the canonical file: {ORIENTAL_PACKAGE_STYLE}")
        elif not reference.is_file():
            errors.append(f"oriental package style reference does not exist: {reference}")
        else:
            checks.append({"name": "package style: oriental canonical reference selected", "status": "passed"})
        if header_component != ORIENTAL_PACKAGE_HEADER.resolve():
            errors.append(f"oriental package header must use the canonical component: {ORIENTAL_PACKAGE_HEADER}")
        elif not header_component.is_file():
            errors.append(f"oriental package header component does not exist: {header_component}")
        else:
            checks.append({"name": "package style: oriental canonical header selected", "status": "passed"})
        if font_asset != ORIENTAL_PACKAGE_FONT.resolve():
            errors.append(f"oriental package font must use the canonical bundled asset: {ORIENTAL_PACKAGE_FONT}")
        elif not font_asset.is_file():
            errors.append(f"oriental package font asset does not exist: {font_asset}")
        else:
            checks.append({"name": "package style: oriental bundled font selected", "status": "passed"})
    contract_path = pathlib.Path(str(plan.get("full_poster_contract", DEFAULT_FULL_POSTER_CONTRACT))).expanduser().resolve()
    if not contract_path.is_file():
        return errors + [f"full-poster contract does not exist: {contract_path}"], checks
    contract = load_json(contract_path)
    errors.extend(validate_full_poster_contract(contract))
    discovered_gates, gate_errors = discover_gate_contracts(plan)
    errors.extend(gate_errors)
    coverage = gate_coverage(discovered_gates)
    if coverage["status"] != "covered":
        errors.append("selected skill gate coverage is incomplete")
    for skill in coverage["skills"]:
        checks.append({
            "name": f"skill gate {skill['skill']}: {skill['machine_checked']}/{skill['hard_rules']} hard rules",
            "status": "passed" if skill["status"] == "covered" else "failed",
        })
    if not image_path.is_file():
        return errors + [f"image_package does not exist: {image_path}"], checks
    image_package = load_json(image_path)
    errors.extend(rooms_photo_selection_errors(image_package))
    source_truth_errors = validate_image_source_truth(image_package)
    errors.extend(source_truth_errors)
    if not source_truth_errors:
        checks.append({"name": "image orientations and optional dimensions verified from source pixels", "status": "passed"})
    rooms_selected = any(str(module.get("id", "")) == "rooms" or str(module.get("id", "")).startswith("rooms-") for module in plan.get("modules", []))
    room_bindings: list[dict[str, Any]] = []
    if rooms_selected:
        room_bindings = rooms_image_bindings_from_package(image_package)
        room_binding_errors = rooms_preflight_binding_errors(room_bindings)
        errors.extend(room_binding_errors)
        if not room_binding_errors:
            checks.append({
                "name": "Rooms image counts have approved manifest routes before freeze",
                "status": "passed",
            })
    content_contract: dict[str, Any] = {}
    content_contract_value = plan.get("content_contract")
    if rooms_selected and not content_contract_value:
        errors.append("content_contract is required whenever Rooms assets are selected")
    if content_contract_value:
        content_contract_path = pathlib.Path(str(content_contract_value)).expanduser().resolve()
        if not content_contract_path.is_file():
            errors.append(f"content contract does not exist: {content_contract_path}")
        else:
            content_contract = load_json(content_contract_path)
            errors.extend(validate_content_contract(content_contract))
            from validate_integrity_contract import zone1_side_copy_plan_errors
            errors.extend(zone1_side_copy_plan_errors(plan, content_contract))
            if rooms_selected:
                _, room_content_errors = bind_rooms_content(room_bindings, content_contract)
                errors.extend(room_content_errors)
                if not room_content_errors:
                    checks.append({
                        "name": "Rooms PDF name/meta are bound to exact image groups",
                        "status": "passed",
                    })
            zone2_sections = zone2_sections_from_image_package(image_package)
            zone2_contract_sections = ((content_contract.get("zone2") or {}).get("sections") or [])
            if zone2_sections:
                if not zone2_contract_sections:
                    errors.append("Zone2 sN folders require content-contract.json zone2.sections; facility items alone do not define section boundaries")
                if len(zone2_sections) != len(zone2_contract_sections):
                    errors.append(f"Zone2 section count mismatch: image package has {len(zone2_sections)} sN folders, PDF contract has {len(zone2_contract_sections)} sections")
                for source, section in zip(zone2_sections, zone2_contract_sections):
                    if source.get("source_group") != section.get("source_group") or source.get("section_index") != section.get("section_index"):
                        errors.append(f"Zone2 section binding mismatch: expected {source.get('source_group')} at position {source.get('section_index')}")
                    if source.get("image_count") != section.get("photo_count"):
                        errors.append(f"Zone2 {source.get('source_group')} image count {source.get('image_count')} differs from content contract photo_count {section.get('photo_count')}")
            checks.append({"name": "project content contract shape checked", "status": "passed"})

    source_wireframe = str(plan.get("source_wireframe", "")).strip()
    if source_wireframe.lower().endswith(".pdf"):
        pdf_errors = plan_evidence_errors(plan)
        errors.extend(pdf_errors)
        if not pdf_errors:
            checks.append({"name": "PDF dual extraction, render evidence and content claims checked", "status": "passed"})

    title_contract = contract.get("module_titles", {})
    title_states = preflight.get("module_titles")
    if not isinstance(title_states, dict):
        errors.append("preflight.module_titles state matrix is required")
    else:
        present: set[str] = set()
        for module in plan.get("modules", []):
            module_id = str(module.get("id", ""))
            if module_id in {"hero-topbar", "hero-overlay"}:
                present.add("hero")
            elif module_id.startswith("package-"):
                present.add("package")
            elif module_id.startswith("zone1-"):
                present.add("zone1")
            elif module_id.startswith("zone2-"):
                present.add("zone2")
            elif module_id.startswith("rooms-"):
                present.add("rooms")
            elif module_id.startswith("notice-"):
                present.add("notice")
        defaults = title_contract.get("defaults", {})
        allowed_states = set(title_contract.get("allowed_states", []))
        is_package_n = any(
            pathlib.Path(str(module.get("asset", ""))).name
            in {"package-N-dense-exchange-split.html", "package-N-oriental.html"}
            for module in plan.get("modules", [])
        )
        for module_name in sorted(present):
            state = title_states.get(module_name)
            expected_state = "none" if module_name == "package" and is_package_n else defaults.get(module_name)
            if state not in allowed_states:
                errors.append(f"module title {module_name}: state must be one of {sorted(allowed_states)}")
            elif state != expected_state:
                errors.append(f"module title {module_name}: state {state!r} conflicts with contract {expected_state!r}")
            else:
                checks.append({"name": f"module title {module_name}: {state}", "status": "passed"})

    rendered_module_ids = {str(module.get("id", "")) for module in plan.get("modules", [])}
    is_complete_poster = (
        any(value.startswith("package-") for value in rendered_module_ids)
        and any(value.startswith("zone1-") for value in rendered_module_ids)
        and any(value.startswith("rooms-") for value in rendered_module_ids)
        and any(value.startswith("notice-") for value in rendered_module_ids)
    )
    if is_complete_poster:
        boundary_plan = preflight.get("module_boundary_validation")
        boundary_contract = contract.get("module_boundaries", {})
        if not isinstance(boundary_plan, dict) or boundary_plan.get("enabled") is not True:
            errors.append("preflight.module_boundary_validation.enabled=true is required for a complete poster")
        elif boundary_plan.get("target_gap_px") != (80 if preflight.get("poster_style", {}).get("id") == "modern" else boundary_contract.get("target_gap_px")):
            errors.append(
                "preflight.module_boundary_validation.target_gap_px must match the full-poster contract"
            )
        else:
            checks.append({
                "name": "all adjacent module boundaries use one 100px spacing owner",
                "status": "passed",
            })

    for module in plan.get("modules", []):
        label = str(module.get("id", "unknown"))
        asset = pathlib.Path(str(module.get("asset", ""))).expanduser().resolve()
        if not asset.is_file():
            continue
        text = asset.read_text(encoding="utf-8")
        dom = parse_dom(text)
        css = parse_css(text, asset)
        missing: list[str] = []
        for cls in module.get("reused_classes", []):
            if not has_class(dom, cls):
                missing.append(f".{cls}")
        for chain in module.get("required_dom_chains", []):
            if not chain_exists(dom, chain):
                missing.append(chain)
        for selector in module.get("required_selectors", []):
            if normalize_selector(selector) not in css:
                missing.append(selector)
        if missing:
            errors.append(f"{label}: source asset contract is incomplete: {', '.join(missing)}")
        else:
            checks.append({"name": f"{label}: source asset contract", "status": "passed"})

    package_states = preflight.get("package_states", [])
    state_by_group = {
        str(item.get("package_group")): item
        for item in package_states
        if isinstance(item, dict) and item.get("package_group")
    }
    checked_package_groups: set[str] = set()
    for module in plan.get("modules", []):
        asset_name = pathlib.Path(str(module.get("asset", ""))).name
        group = module.get("package_group")
        if asset_name == "package-A-yuemushan.html" and group and str(group) not in checked_package_groups:
            checked_package_groups.add(str(group))
            item = state_by_group.get(str(group))
            state = item.get("state") if item else None
            if state not in {"breathing", "edge"}:
                errors.append(f"package_group {group!r}: preflight requires explicit package-A state breathing or edge")
            elif state == "edge":
                authorization = item.get("edge_authorization")
                if not isinstance(authorization, dict):
                    errors.append(f"package_group {group!r}: edge state requires edge_authorization from the current user turn")
                elif authorization.get("source") != "user-current-turn" or not str(authorization.get("quote", "")).strip():
                    errors.append(f"package_group {group!r}: edge_authorization requires source=user-current-turn and a non-empty exact quote")
                else:
                    checks.append({"name": f"package_group {group}: {state}", "status": "passed"})
            else:
                checks.append({"name": f"package_group {group}: {state}", "status": "passed"})

    overlay_errors, overlay_checks = hero_overlay_contract_errors(plan)
    errors.extend(overlay_errors)
    checks.extend({"name": value, "status": "passed"} for value in overlay_checks)
    registered_hero = registered_hero_layout_id(plan)
    module_ids = {str(module.get("id", "")) for module in plan.get("modules", [])}
    if registered_hero and "hero-topbar" in module_ids:
        errors.append(
            "registered Touring Hero layouts must use module id hero-overlay; "
            "hero-topbar is reserved for the unregistered generic fallback"
        )
    if "hero-overlay" in module_ids and not registered_hero:
        errors.append("module id hero-overlay requires a registered Touring Hero layout")

    if "hero-topbar" in module_ids and not registered_hero:
        topbar = preflight.get("hero_topbar")
        contrast = topbar.get("contrast") if isinstance(topbar, dict) else None
        address = topbar.get("address") if isinstance(topbar, dict) else None
        topbar_contract = contract.get("hero_topbar", {})
        layout_id = str(topbar.get("layout_id", "")) if isinstance(topbar, dict) else ""
        layout_patterns = topbar_contract.get("address_patterns_by_layout", {})
        address_pattern = str(
            layout_patterns.get(layout_id, topbar_contract.get("address_pattern", ""))
        )
        if preflight.get("hero_html", {}).get("layout_id") == "html-hero-05":
            address_pattern = r"^[^「」()]+·[^「」()]+$"
        logo_only = (preflight.get("hero_html", {}).get("layout_id") in {"html-hero-06", "html-hero-08"}
                     and isinstance(topbar, dict) and topbar.get("mode") == "logo-only"
                     and address in (None, ""))
        if contrast not in {"pass", "needs-scrim"}:
            errors.append("hero_topbar: preflight contrast must be pass or needs-scrim")
        elif contrast == "needs-scrim" and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(topbar.get("title_color", ""))):
            errors.append("hero_topbar: needs-scrim requires a six-digit title_color")
        elif not logo_only and (not isinstance(address, str) or not address_pattern or not re.fullmatch(address_pattern, address)):
            errors.append(
                "hero_topbar: address must match the format selected by its declared layout"
            )
        else:
            checks.append({"name": f"hero topbar contrast: {contrast}", "status": "passed"})

        hero_groups = image_package.get("modules", {}).get("hero", {}).get("groups", {})
        declared_finished_bitmap = any(
            image.get("render_mode") == "finished-bitmap"
            for group in hero_groups.values()
            for image in group.get("images", [])
            if isinstance(image, dict)
        )
        hero_image = preflight.get("hero_image")
        if declared_finished_bitmap and hero_image is None:
            errors.append(
                "hero_image: preflight block is required when image-package marks render_mode=finished-bitmap"
            )
        if hero_image is not None:
            if not isinstance(hero_image, dict) or hero_image.get("mode") != "finished-bitmap":
                errors.append("hero_image: mode must be finished-bitmap when the block is present")
            else:
                source_kind = hero_image.get("source_kind")
                if source_kind not in {"touring-generated", "user-supplied"}:
                    errors.append(
                        "hero_image: source_kind must be touring-generated or user-supplied"
                    )
                elif source_kind == "touring-generated":
                    touring_errors, _ = validate_hero_touring_run(plan)
                    errors.extend(touring_errors)
                    if not touring_errors:
                        checks.append({
                            "name": "Touring Hero run, selected result and output hash bound",
                            "status": "passed",
                        })
                elif plan.get("hero_touring_run") is not None:
                    errors.append(
                        "hero_image: source_kind=user-supplied cannot include hero_touring_run"
                    )
                dimensions = [
                    hero_image.get("source_width"), hero_image.get("source_height"),
                    hero_image.get("render_width"), hero_image.get("render_height"),
                ]
                if not all(isinstance(value, (int, float)) and value > 0 for value in dimensions):
                    errors.append("hero_image: positive source_width/source_height/render_width/render_height are required")
                elif hero_image.get("fit_mode") == "exact":
                    source_ratio = dimensions[0] / dimensions[1]
                    render_ratio = dimensions[2] / dimensions[3]
                    if abs(source_ratio - render_ratio) > 0.001:
                        errors.append(
                            f"hero_image: exact fit aspect mismatch source={source_ratio:.6f} render={render_ratio:.6f}"
                        )
                    else:
                        checks.append({"name": "finished Hero bitmap: exact aspect fit", "status": "passed"})
                elif not hero_image.get("crop_authorized") or not hero_image.get("crop_reason"):
                    errors.append("hero_image: crop requires crop_authorized=true and a recorded crop_reason")
                else:
                    checks.append({"name": "finished Hero bitmap: user-authorized crop", "status": "passed"})

        fade_contract = contract.get("hero_soft_fade", {})
        fade = preflight.get("hero_fade")
        if not isinstance(fade, dict):
            errors.append("hero_fade: preflight decision block is required when a hero is rendered")
        else:
            state = fade.get("state")
            allowed_states = set(fade_contract.get("allowed_states", []))
            if state not in allowed_states:
                errors.append(f"hero_fade: state must be one of {sorted(allowed_states)}")
            elif state == "disabled":
                if not fade.get("reason"):
                    errors.append("hero_fade: disabled state requires a reason")
                else:
                    checks.append({"name": "hero fade: disabled with reason", "status": "passed"})
            else:
                height = fade.get("height_px")
                minimum = fade_contract.get("height_min_px")
                maximum = fade_contract.get("height_max_px")
                if fade.get("curve") != fade_contract.get("curve"):
                    errors.append(f"hero_fade: curve must be {fade_contract.get('curve')}")
                if not isinstance(height, (int, float)) or not isinstance(minimum, (int, float)) or not isinstance(maximum, (int, float)) or not minimum <= height <= maximum:
                    errors.append(f"hero_fade: height_px must be between {minimum} and {maximum}")
                if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(fade.get("poster_ground", ""))):
                    errors.append("hero_fade: poster_ground must be a six-digit hex color")
                if not any(message.startswith("hero_fade:") for message in errors):
                    checks.append({"name": f"hero fade: {height}px {fade.get('curve')}", "status": "passed"})

    zone1 = preflight.get("zone1")
    if any(str(module.get("id", "")).startswith("zone1-") for module in plan.get("modules", [])):
        if not isinstance(zone1, dict):
            errors.append("zone1: preflight decision block is required")
        else:
            errors.extend(bind_section_image_facts(zone1, image_package, "zone1", content_contract))
            decision_errors = validate_layout_decisions(zone1)
            errors.extend(decision_errors)
            actual = image_orientation_counts(image_package, "zone1") if not source_truth_errors else None
            expected = zone1.get("photo_signature")
            if actual is not None and actual != expected:
                errors.append(f"zone1: image signature {actual} does not match preflight {expected}")
            if zone1.get("style_variant") == "oriental":
                oriental_modules = [
                    module for module in plan.get("modules", [])
                    if pathlib.Path(str(module.get("asset", ""))).expanduser().resolve() in {p.resolve() for p, _ in ORIENTAL_ZONE1_RECIPES.values()}
                ]
                decisions = zone1.get("layout_decisions") or []
                expected_s1_ids = oriental_s1_section_ids(plan, decisions)
                if sorted(m.get("section_id", "") for m in oriental_modules) != sorted(expected_s1_ids):
                    errors.append(f"zone1 oriental S1: canonical modules must match every group first narrative exactly: {expected_s1_ids}")
                for oriental_module in oriental_modules:
                    missing_classes = ORIENTAL_ZONE1_S1_CLASSES - set(oriental_module.get("reused_classes", []))
                    missing_selectors = ORIENTAL_ZONE1_S1_SELECTORS - {normalize_selector(value) for value in oriental_module.get("required_selectors", [])}
                    missing_chains = ORIENTAL_ZONE1_S1_CHAINS - {value.replace(" ", "") for value in oriental_module.get("required_dom_chains", [])}
                    if missing_classes:
                        errors.append(f"zone1 oriental S1: asset plan omits protected reused_classes {sorted(missing_classes)}")
                    if missing_selectors:
                        errors.append(f"zone1 oriental S1: asset plan omits protected required_selectors {sorted(missing_selectors)}")
                    if missing_chains:
                        errors.append(f"zone1 oriental S1: asset plan omits protected required_dom_chains {sorted(missing_chains)}")
                decisions = zone1.get("layout_decisions") or []
                for section_id in expected_s1_ids:
                    s1 = next((x for x in decisions if x.get("section_id") == section_id), None)
                    if not s1:
                        errors.append("zone1 oriental S1: first layout decision is required: " + str(section_id))
                        continue
                    canonical = s1.get("selected")
                    recipe = ORIENTAL_ZONE1_RECIPES.get(canonical)
                    if recipe is None:
                        errors.append("zone1 oriental S1: unsupported layout " + str(canonical))
                        continue
                    expected_asset, expected_signature = recipe
                    matching_modules = [m for m in oriental_modules if m.get("section_id") == section_id]
                    if len(matching_modules) != 1 or pathlib.Path(str(matching_modules[0].get("asset", ""))).resolve() != expected_asset.resolve():
                        errors.append("zone1 oriental S1: asset does not match selected recipe " + str(section_id))
                    if s1.get("selected") != canonical or s1.get("eligible_layouts") != [canonical]:
                        errors.append(f"zone1 oriental S1: selected and sole eligible layout must be {canonical}")
                    if s1.get("image_signature") != expected_signature:
                        errors.append(f"zone1 oriental S1: {canonical} requires image signature {expected_signature}")
                    image_group = str(s1.get("image_group", "")).strip()
                    if not image_group:
                        errors.append("zone1 oriental S1: layout decision.image_group is required for fail-closed image matching")
                    elif not source_truth_errors:
                        group_signature = image_group_orientation_counts(image_package, "zone1", image_group)
                        if group_signature is None:
                            errors.append(f"zone1 oriental S1: image group {image_group!r} is missing; ask the user to assign the S1 images")
                        elif group_signature != {k: v for k, v in expected_signature.items() if v}:
                            errors.append(f"zone1 oriental S1: image group {image_group!r} must match {canonical} signature {expected_signature}, got {group_signature}; stop and ask the user to replace or reassign images")
            # Layout choices belong to individual sections (validated above).
            # Module-wide totals verify source inventory, not a forced recipe:
            # the same total can describe one mosaic or several independent sections.
            if not decision_errors:
                checks.append({"name": f"zone1 layout decisions: {len(zone1.get('layout_decisions', []))} sections", "status": "passed"})
    if requires_zone1_opener(plan):
        errors.extend(validate_opener_title(zone1, contract))
    zone2 = preflight.get("zone2")
    if any(str(module.get("id", "")).startswith("zone2-") for module in plan.get("modules", [])):
        if not isinstance(zone2, dict):
            errors.append("zone2: preflight decision block is required")
        else:
            errors.extend(bind_section_image_facts(zone2, image_package, "zone2", content_contract))
            zone2_decision_errors = validate_zone2_layout_decisions(zone2)
            errors.extend(zone2_decision_errors)
            if not zone2_decision_errors:
                checks.append({"name": f"zone2 layout decisions: {len(zone2.get('layout_decisions', []))} sections", "status": "passed"})
    return errors, checks


def preflight(plan_path: pathlib.Path, image_path: pathlib.Path, report_path: pathlib.Path | None) -> int:
    plan = load_json(plan_path)
    errors, checks = preflight_errors(plan, image_path)
    discovered_gates, _ = discover_gate_contracts(plan)
    report = {
        "status": "passed" if not errors else "failed",
        "plan": str(plan_path),
        "image_package": str(image_path),
        "checks": checks,
        "gate_coverage": gate_coverage(discovered_gates),
        "errors": errors,
        "validated_at_ns": time.time_ns(),
    }
    if report_path:
        dump_json(report_path, report)
    if errors:
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    print(f"[ok] poster preflight passed: {plan_path}")
    return 0


def freeze(plan_path: pathlib.Path, policy_path: pathlib.Path) -> int:
    plan = load_json(plan_path)
    from validate_integrity_contract import bind_required_notice_default
    bind_required_notice_default(plan)
    policy = load_json(policy_path)
    contract_path = pathlib.Path(str(plan.get("full_poster_contract", DEFAULT_FULL_POSTER_CONTRACT))).expanduser().resolve()
    image_package = pathlib.Path(str(plan.get("image_package", ""))).expanduser().resolve()
    sync_errors = synchronize_sources(plan, load_json(image_package))
    if sync_errors:
        for error in sync_errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    if (plan.get("integrity_contract") or {}).get("image_assignments_source") == "image-package":
        plan["source_sync_image_package_sha256"] = sha256(image_package)
    errors, _ = preflight_errors(plan, image_package)
    discovered_gates, gate_errors = discover_gate_contracts(plan)
    errors.extend(gate_errors)
    for module in plan.get("modules", []):
        asset = pathlib.Path(module.get("asset", "")).expanduser().resolve()
        label = module.get("id", "unknown")
        if "/assets/" not in str(asset) or "hotel-poster-" not in str(asset):
            errors.append(f"{label}: asset must be inside a hotel-poster skill assets directory: {asset}")
            continue
        if not asset.is_file():
            errors.append(f"{label}: asset does not exist: {asset}")
            continue
        text = asset.read_text(encoding="utf-8")
        if "catalog" in asset.parts or re.search(r'<meta[^>]+name=["\']asset-role["\'][^>]+content=["\']catalog-only["\']', text, re.IGNORECASE):
            errors.append(f"{label}: catalog-only asset cannot be selected or frozen: {asset}")
            continue
        dom = parse_dom(text)
        css = parse_css(text, asset)
        for cls in module.get("reused_classes", []):
            if not has_class(dom, cls):
                errors.append(f"{label}: reused class .{cls} is absent from asset")
        for chain in module.get("required_dom_chains", []):
            if not chain_exists(dom, chain):
                errors.append(f"{label}: DOM chain is absent from asset: {chain}")
        snapshot: dict[str, dict[str, str]] = {}
        closure = asset_selector_closure(
            css,
            module.get("reused_classes", []),
            module.get("required_selectors", []),
        )
        for selector in closure:
            normalized = normalize_selector(selector)
            if normalized not in css:
                errors.append(f"{label}: selector is absent from asset: {selector}")
            else:
                snapshot[normalized] = css[normalized]
        module["asset"] = str(asset)
        module["asset_sha256"] = sha256(asset)
        module["linked_asset_sha256"] = {
            str(path): sha256(path)
            for path in linked_stylesheet_paths(text, asset)
            if path.is_file()
        }
        module["frozen_css"] = snapshot
    rooms_selected = any(str(module.get("id", "")) == "rooms" or str(module.get("id", "")).startswith("rooms-") for module in plan.get("modules", []))
    if rooms_selected:
        bindings = rooms_image_bindings_from_package(load_json(image_package))
        binding_errors = rooms_preflight_binding_errors(bindings)
        errors.extend(error for error in binding_errors if error not in errors)
        content_binding_errors: list[str] = []
        if plan.get("content_contract"):
            content_path = pathlib.Path(str(plan["content_contract"])).expanduser().resolve()
            if content_path.is_file():
                bindings, content_binding_errors = bind_rooms_content(bindings, load_json(content_path))
                errors.extend(error for error in content_binding_errors if error not in errors)
        else:
            content_binding_errors.append("content_contract is required whenever Rooms assets are selected")
        if not binding_errors and not content_binding_errors:
            plan.setdefault("preflight", {})["rooms_image_usage"] = {
                "mode": "exact-paths-layout-content-per-group",
                "groups": bindings,
            }
    if errors:
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    carriers, carrier_errors = zone1_text_carriers(plan, load_json(contract_path))
    if carrier_errors:
        for error in carrier_errors:
            print(f'[FAIL] {error}', file=sys.stderr)
        return 2
    if any(str(m.get('id','')).startswith('zone1-') for m in plan.get('modules', [])):
        plan.setdefault('preflight', {}).setdefault('zone1', {})['text_carrier_selectors'] = carriers
    plan["policy"] = str(policy_path.resolve())
    plan["policy_sha256"] = sha256(policy_path)
    plan["full_poster_contract"] = str(contract_path)
    plan["full_poster_contract_sha256"] = sha256(contract_path)
    if registered_hero_layout_id(plan):
        hero_overlay = plan.setdefault("preflight", {}).setdefault("hero_overlay", {})
        hero_overlay["registry_file"] = str(HERO_OVERLAY_REGISTRY.resolve())
        hero_overlay["registry_sha256"] = sha256(HERO_OVERLAY_REGISTRY)
    package_style = (plan.get("preflight") or {}).get("package_style") or {}
    if package_style.get("id") == "oriental":
        style_reference = pathlib.Path(str(package_style["reference"])).expanduser().resolve()
        header_component = pathlib.Path(str(package_style["header_component"])).expanduser().resolve()
        font_asset = pathlib.Path(str(package_style["font_asset"])).expanduser().resolve()
        package_style["reference"] = str(style_reference)
        package_style["reference_sha256"] = sha256(style_reference)
        package_style["header_component"] = str(header_component)
        package_style["header_component_sha256"] = sha256(header_component)
        package_style["font_asset"] = str(font_asset)
        package_style["font_asset_sha256"] = sha256(font_asset)
    poster_style = (plan.get("preflight") or {}).get("poster_style") or {}
    if poster_style.get("id") == "oriental":
        title_accent_component = pathlib.Path(str(poster_style["title_accent_component"])).expanduser().resolve()
        poster_style["title_accent_component"] = str(title_accent_component)
        poster_style["title_accent_component_sha256"] = sha256(title_accent_component)
        for key in ("theme_component", "hero_style_reference"):
            path = pathlib.Path(str(poster_style[key])).expanduser().resolve()
            poster_style[key] = str(path)
            poster_style[f"{key}_sha256"] = sha256(path)
        module_references = poster_style.get("module_references") or {}
        for key, value in module_references.items():
            path = pathlib.Path(str(value)).expanduser().resolve()
            module_references[key] = str(path)
            poster_style.setdefault("module_reference_sha256", {})[key] = sha256(path)
    if plan.get("content_contract"):
        content_contract_path = pathlib.Path(str(plan["content_contract"])).expanduser().resolve()
        plan["content_contract"] = str(content_contract_path)
        plan["content_contract_sha256"] = sha256(content_contract_path)
    if isinstance(plan.get("hero_touring_run"), dict):
        evidence = plan["hero_touring_run"]
        frozen_bindings = [
            ("run_file", "run_file_sha256"),
            ("validation_report", "validation_report_sha256"),
            ("selected_output", "selected_output_sha256"),
        ]
        if evidence.get("layout_validation_report"):
            frozen_bindings.append(
                ("layout_validation_report", "layout_validation_report_sha256")
            )
        for key, frozen_key in frozen_bindings:
            path = pathlib.Path(str(evidence[key])).expanduser().resolve()
            evidence[key] = str(path)
            evidence[frozen_key] = sha256(path)
    plan["skill_gate_contracts"] = frozen_gate_entries(discovered_gates)
    plan["gate_coverage"] = gate_coverage(discovered_gates)
    plan["preflight_result"] = {"status": "passed", "image_package": str(image_package), "validated_at_ns": time.time_ns()}
    plan["frozen_at_ns"] = time.time_ns()
    from render_revision import freeze_render_revision
    freeze_render_revision(plan, plan["frozen_at_ns"])
    plan["status"] = "frozen-before-render"
    dump_json(plan_path, plan)
    print(f"[ok] asset plan frozen: {plan_path}")
    return 0


def run_command(command: list[str]) -> tuple[int, str]:
    result = subprocess.run(command, text=True, capture_output=True)
    output = (result.stdout + result.stderr).strip()
    return result.returncode, output


def legacy_poster_validator_command(html_path: pathlib.Path, results: list[dict[str, Any]],
                                    plan: dict[str, Any] | None = None, *,
                                    plan_and_output_validated: bool = False) -> list[str]:
    """Pass only the validated Package N no-title exception to the legacy check."""
    command = [sys.executable, str(POSTER_VALIDATOR), str(html_path), "--full-poster"]
    # Internal handoff of the already-validated title state, not an HTML opt-out.
    # Do not infer permission from data-layout, comments, or an arbitrary filename.
    package_modules = [m for m in (plan or {}).get("modules", [])
                       if str(m.get("id", "")).startswith("package-")]
    package_root = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets"
    no_title_assets = {package_root / "package-N-dense-exchange-split.html",
                       package_root / "oriental/package-N-oriental.html"}
    if (plan_and_output_validated and package_modules
            and ((plan or {}).get("preflight") or {}).get("module_titles", {}).get("package") == "none"
            and all(pathlib.Path(str(m.get("asset", ""))).resolve() in no_title_assets
                    for m in package_modules)):
        command.append("--package-title-none")
    return command


def legacy_poster_validator_passed(code: int, output: str) -> bool:
    return code == 0 and "[POSTER-CHECK] passed" in output.splitlines()


def effective_validators(plan: dict[str, Any]) -> list[str]:
    """Preserve requested checks and derive mandatory atomic checks from modules."""
    names = list(plan.get("validators", ["package", "zone1", "rooms", "notice", "full-poster"]))
    for module in plan.get("modules", []):
        prefix = str(module.get("id", "")).split("-", 1)[0]
        if prefix in {"package", "zone1", "zone2", "rooms", "notice"}:
            names.append(prefix)
    names.append("full-poster")
    return list(dict.fromkeys(names))


def validation_outcome(errors, preview_path):
    if errors:
        return "failed"
    return "passed" if preview_path is not None else "html-validated"


def validator_execution_errors(plan: dict[str, Any], run_validators: bool) -> list[str]:
    errors: list[str] = []
    if not run_validators:
        return ["harness validate requires --run-validators; module and browser render validators may not be skipped"]
    modules = plan.get("validators", ["package", "zone1", "rooms", "notice", "full-poster"])
    has_package = any(str(module.get("id", "")).startswith("package-") for module in plan.get("modules", []))
    has_package_route_replay = "package-route" in modules
    if has_package and "package" not in modules:
        errors.append("package assets are selected but the package validator is missing from plan.validators")
    replay_modules = [
        module for module in plan.get("modules", [])
        if str(module.get("id", "")).startswith("package-")
        and (module.get("package_route") or {}).get("replay_required") is True
    ]
    if replay_modules and not has_package_route_replay:
        errors.append("a package asset was selected or replaced but package-route is missing from plan.validators")
    if has_package_route_replay:
        for module in replay_modules:
            source_pdf = pathlib.Path(str((module.get("package_route") or {}).get("source_pdf", ""))).expanduser()
            if not source_pdf.is_file():
                errors.append(f"{module.get('id')}: package_route.source_pdf is required for independent route validation")
    oriental = ((plan.get("preflight") or {}).get("poster_style") or {}).get("id") == "oriental"
    if oriental and "oriental-semantic" not in modules:
        errors.append("Oriental full posters require oriental-semantic in plan.validators")
    return errors


def validate(
    plan_path: pathlib.Path,
    html_path: pathlib.Path,
    preview_path: pathlib.Path | None,
    report_path: pathlib.Path | None,
    run_validators: bool,
    validation_profile: str = "single",
) -> int:
    errors: list[str] = []
    checks: list[str] = []
    plan = load_json(plan_path)
    if plan.get("tongdui_manifest"):
        validation_profile = "tongdui"
    policy_path = pathlib.Path(plan.get("policy", DEFAULT_POLICY)).expanduser().resolve()
    policy = load_json(policy_path)
    contract_path = pathlib.Path(plan.get("full_poster_contract", DEFAULT_FULL_POSTER_CONTRACT)).expanduser().resolve()
    contract = load_json(contract_path)
    errors.extend(validate_plan_shape(plan))
    from final_visual_review import validate_final
    errors.extend(validate_final(plan, html_path))
    errors.extend(validate_full_poster_contract(contract))
    errors.extend(plan_evidence_errors(plan))
    if (plan.get("integrity_contract") or {}).get("image_assignments_source") == "image-package":
        source_images = pathlib.Path(str(plan.get("image_package", ""))).expanduser().resolve()
        if not source_images.is_file() or plan.get("source_sync_image_package_sha256") != sha256(source_images):
            errors.append("image package changed or source sync is not frozen; freeze again before validation")
    if not plan.get("frozen_at_ns") or plan.get("status") != "frozen-before-render":
        errors.append("asset plan is not frozen; run the freeze command before writing HTML")
    if plan.get("policy_sha256") != sha256(policy_path):
        errors.append("asset policy changed after the plan was frozen; freeze the plan again before rendering")
    if plan.get("full_poster_contract_sha256") != sha256(contract_path):
        errors.append("full-poster contract changed after the plan was frozen; freeze the plan again before rendering")
    if registered_hero_layout_id(plan):
        hero_overlay = ((plan.get("preflight") or {}).get("hero_overlay") or {})
        if pathlib.Path(str(hero_overlay.get("registry_file", ""))).expanduser().resolve() != HERO_OVERLAY_REGISTRY.resolve():
            errors.append("registered Hero layout does not reference the canonical frozen overlay registry")
        elif hero_overlay.get("registry_sha256") != sha256(HERO_OVERLAY_REGISTRY):
            errors.append("Touring Hero overlay registry changed after freeze; freeze the plan again")
    package_style = (plan.get("preflight") or {}).get("package_style") or {}
    if package_style.get("id") == "oriental":
        style_reference = pathlib.Path(str(package_style.get("reference", ""))).expanduser().resolve()
        if not style_reference.is_file():
            errors.append(f"frozen oriental package style reference is missing: {style_reference}")
        elif package_style.get("reference_sha256") != sha256(style_reference):
            errors.append("oriental package style reference changed after freeze; freeze the plan again")
        header_component = pathlib.Path(str(package_style.get("header_component", ""))).expanduser().resolve()
        if not header_component.is_file():
            errors.append(f"frozen oriental package header component is missing: {header_component}")
        elif package_style.get("header_component_sha256") != sha256(header_component):
            errors.append("oriental package header component changed after freeze; freeze the plan again")
        font_asset = pathlib.Path(str(package_style.get("font_asset", ""))).expanduser().resolve()
        if not font_asset.is_file():
            errors.append(f"frozen oriental package font asset is missing: {font_asset}")
        elif package_style.get("font_asset_sha256") != sha256(font_asset):
            errors.append("oriental package font asset changed after freeze; freeze the plan again")
    poster_style = (plan.get("preflight") or {}).get("poster_style") or {}
    if poster_style.get("id") == "oriental":
        title_accent_component = pathlib.Path(str(poster_style.get("title_accent_component", ""))).expanduser().resolve()
        if not title_accent_component.is_file():
            errors.append(f"frozen oriental title accent component is missing: {title_accent_component}")
        elif poster_style.get("title_accent_component_sha256") != sha256(title_accent_component):
            errors.append("oriental title accent component changed after freeze; freeze the plan again")
        for key, label in (("theme_component", "theme component"), ("hero_style_reference", "Hero style reference")):
            path = pathlib.Path(str(poster_style.get(key, ""))).expanduser().resolve()
            if not path.is_file():
                errors.append(f"frozen oriental {label} is missing: {path}")
            elif poster_style.get(f"{key}_sha256") != sha256(path):
                errors.append(f"oriental {label} changed after freeze; freeze the plan again")
        module_references = poster_style.get("module_references") or {}
        module_hashes = poster_style.get("module_reference_sha256") or {}
        for key, value in module_references.items():
            path = pathlib.Path(str(value)).expanduser().resolve()
            if not path.is_file():
                errors.append(f"frozen oriental {key} reference is missing: {path}")
            elif module_hashes.get(key) != sha256(path):
                errors.append(f"oriental {key} reference changed after freeze; freeze the plan again")
    content_contract_value = plan.get("content_contract")
    if content_contract_value:
        content_contract_path = pathlib.Path(str(content_contract_value)).expanduser().resolve()
        if not content_contract_path.is_file():
            errors.append(f"frozen content contract is missing: {content_contract_path}")
        elif plan.get("content_contract_sha256") != sha256(content_contract_path):
            errors.append("content contract changed after the plan was frozen; freeze the plan again before rendering")
    frozen_gates = plan.get("skill_gate_contracts")
    if not isinstance(frozen_gates, list) or not frozen_gates:
        errors.append("skill gate contracts are not frozen; freeze the plan again")
    else:
        for entry in frozen_gates:
            path = pathlib.Path(str(entry.get("path", ""))).expanduser().resolve()
            if not path.is_file():
                errors.append(f"frozen skill gate contract is missing: {path}")
            elif gate_sha256(path) != entry.get("sha256"):
                errors.append(f"skill gate contract changed after freeze: {path}")
    discovered_gates, gate_errors = discover_gate_contracts(plan)
    errors.extend(gate_errors)
    current_skills = {item["skill"] for item in discovered_gates}
    frozen_skills = {str(item.get("skill")) for item in frozen_gates or []}
    if current_skills != frozen_skills:
        errors.append(f"selected skill gate set changed after freeze: frozen={sorted(frozen_skills)} current={sorted(current_skills)}")
    current_coverage = gate_coverage(discovered_gates)
    if current_coverage["status"] != "covered":
        errors.append("selected skill gate coverage is incomplete")
    # Configuration/source evidence is a prerequisite, not a visual verdict.
    # Never compare today's HTML against a known stale frozen contract.
    if errors:
        report = {
            "status": "failed", "failure_kind": "configuration",
            "stage": "validation-prerequisites",
            "plan": str(plan_path.resolve()), "html": str(html_path.resolve()),
            "preview": str(preview_path.resolve()) if preview_path else None,
            "checks": checks, "errors": errors,
            "validator_results": [],
            "deferred_checks": {
                "status": "not-run",
                "checks": ["output-structure", "module-validators", "browser-render", "ocr", "preview"],
                "reason": "Resolve source/configuration errors and refreeze where required, then rerun validation.",
            },
            "gate_coverage": current_coverage, "validated_at_ns": time.time_ns(),
        }
        if report_path:
            dump_json(report_path, report)
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    if not html_path.is_file():
        errors.append(f"HTML does not exist: {html_path}")
        html = ""
    else:
        html = html_path.read_text(encoding="utf-8")
        from render_revision import render_order_errors
        errors.extend(render_order_errors(plan, html_path.stat().st_mtime_ns))
    if html:
        structure_errors = validate_poster_theme_and_titles(plan, html, validation_profile)
        errors.extend(structure_errors)
        if not structure_errors:
            checks.append("poster theme ownership and canonical module-title DOM checked statically")
        hero_composition_errors, hero_composition_checks = hero_overlay_contract_errors(
            plan,
            html,
        )
        errors.extend(hero_composition_errors)
        checks.extend(hero_composition_checks)
    rooms_selected = any(str(module.get("id", "")) == "rooms" or str(module.get("id", "")).startswith("rooms-") for module in plan.get("modules", []))
    review_package = pathlib.Path(str(plan.get("image_package", ""))).expanduser()
    if review_package.is_file():
        errors.extend(rooms_photo_selection_errors(load_json(review_package)))
    rooms_usage = (plan.get("preflight") or {}).get("rooms_image_usage")
    if rooms_selected:
        if not isinstance(rooms_usage, dict) or rooms_usage.get("mode") != "exact-paths-layout-content-per-group":
            errors.append("Rooms exact image bindings are not frozen; freeze the plan again")
        elif not isinstance(rooms_usage.get("groups"), list) or not rooms_usage["groups"]:
            errors.append("Rooms exact image bindings contain no source groups")
        elif html:
            room_image_errors = validate_rooms_image_usage(rooms_usage["groups"], html, html_path, validation_profile)
            errors.extend(room_image_errors)
            if not room_image_errors:
                checks.append("Rooms image usage: every frozen source path used exactly once in its room group")
    if package_style.get("id") == "oriental" and html:
        errors.extend(validate_oriental_package_groups(plan, html))
    loaded_content_contract = load_json(content_contract_path) if content_contract_value and content_contract_path.is_file() else None
    if loaded_content_contract is not None:
        content_errors = validate_content_contract(loaded_content_contract, html, plan)
        errors.extend(content_errors)
        if not content_errors:
            checks.append("project content contract: exact Zone1 ids, titles and copy checked")
    family_errors = validate_package_family_output(plan, html, loaded_content_contract)
    errors.extend(family_errors)
    if any(str(module.get("id", "")).startswith("package-") for module in plan.get("modules", [])) and not family_errors:
        checks.append("package family: price-room, benefits and rules remain inside one frozen family root")
    output_dom = parse_dom(html)
    output_css = parse_css(html, html_path)
    comments = parse_asset_comments(html)
    comment_keys = {(item["asset"], tuple(item["reused_classes"])) for item in comments}
    plan_keys: set[tuple[str, tuple[str, ...]]] = set()
    theme_props = set(policy.get("theme_adaptable_properties", []))

    prompt_contract = plan.get("hero_prompt_contract")
    if prompt_contract:
        prompt_path = pathlib.Path(prompt_contract["file"]).expanduser().resolve()
        if not prompt_path.is_file():
            errors.append(f"hero prompt is missing: {prompt_path}")
        else:
            prompt_text = prompt_path.read_text(encoding="utf-8")
            prompt_body = prompt_text.split("Prompt：", 1)[-1]
            for phrase in prompt_contract.get("required_phrases", []):
                if phrase not in prompt_body:
                    errors.append(f"hero prompt is missing required contract phrase: {phrase}")
            positive_location_patterns = [
                r"地点\s*为\s*[\"“]",
                r"地址\s*为\s*[\"“]",
                r"地点[\"“][^\"”]+[\"”][^。\n]{0,80}(?:位于|放在|置于|显示)",
            ]
            if prompt_contract.get("forbid_location_overlays", False):
                for pattern in positive_location_patterns:
                    if re.search(pattern, prompt_body):
                        errors.append(f"hero prompt contains a positive location/address overlay instruction: {pattern}")
            title = prompt_contract["visible_title"]
            highlight = prompt_contract.get("single_highlight")
            price = prompt_contract["visible_price"]
            if (
                highlight
                and not registered_hero_layout_id(plan)
                and prompt_contract.get("require_title_highlight_price_order")
            ):
                positions = [prompt_body.find(title), prompt_body.find(highlight), prompt_body.find(price)]
                if -1 in positions or positions != sorted(positions) or len(set(positions)) != 3:
                    errors.append("hero prompt does not begin with title -> single highlight -> price content order")
            checks.append("hero prompt: no positive address overlay and single-highlight order checked")
            validation_report_path = pathlib.Path(str(prompt_contract.get("validation_report", ""))).expanduser().resolve()
            contract_file_path = pathlib.Path(str(prompt_contract.get("contract_file", ""))).expanduser().resolve()
            if not validation_report_path.is_file():
                errors.append(f"touring-hero validation report is missing: {validation_report_path}")
            elif not contract_file_path.is_file():
                errors.append(f"touring-hero contract file is missing: {contract_file_path}")
            else:
                validation_report = load_json(validation_report_path)
                if validation_report.get("status") != "passed":
                    errors.append("touring-hero validation report status is not passed")
                if validation_report.get("prompt_sha256") != sha256(prompt_path):
                    errors.append("touring-hero validation report is stale for the current prompt")
                if validation_report.get("contract_sha256") != sha256(contract_file_path):
                    errors.append("touring-hero validation report is stale for the current prompt contract")
                checks.append("touring-hero passed report and prompt/contract hashes checked")

    hero_image = plan.get("preflight", {}).get("hero_image", {})
    hero_ocr = plan.get("hero_bitmap_ocr")
    if isinstance(hero_image, dict) and hero_image.get("mode") == "finished-bitmap":
        if not isinstance(hero_ocr, dict):
            errors.append("finished Hero bitmap requires hero_bitmap_ocr; hidden HTML text cannot validate visible bitmap copy")
        elif not hero_ocr.get("validation_report"):
            errors.append("hero_bitmap_ocr.validation_report is required")
    if isinstance(hero_image, dict) and hero_image.get("source_kind") == "touring-generated":
        touring_errors, touring_paths = validate_hero_touring_run(
            plan,
            require_frozen_hashes=True,
        )
        errors.extend(touring_errors)
        selected_output = touring_paths.get("selected_output")
        if isinstance(selected_output, pathlib.Path) and html_path.is_file():
            local_references = html_local_file_references(html, html_path)
            if selected_output not in local_references:
                errors.append(
                    "final HTML does not reference hero_touring_run.selected_output; "
                    "the validated Touring result was not used as the Hero"
                )
            else:
                checks.append(
                    "Touring Hero: run/report/output frozen hashes and final HTML file binding checked"
                )

    for module in plan.get("modules", []):
        label = module["id"]
        asset = pathlib.Path(module["asset"])
        if not asset.is_file():
            errors.append(f"{label}: frozen asset is missing: {asset}")
            continue
        if sha256(asset) != module.get("asset_sha256"):
            errors.append(f"{label}: asset changed after freeze: {asset}")
        for linked_path, expected_sha in module.get("linked_asset_sha256", {}).items():
            linked_asset = pathlib.Path(linked_path)
            if not linked_asset.is_file():
                errors.append(f"{label}: frozen linked stylesheet is missing: {linked_asset}")
            elif sha256(linked_asset) != expected_sha:
                errors.append(f"{label}: linked stylesheet changed after freeze: {linked_asset}")
        key = (str(asset.resolve()), tuple(module["reused_classes"]))
        plan_keys.add(key)
        if key not in comment_keys:
            errors.append(f"{label}: matching ASSET-SOURCE comment is missing or reused classes differ")
        for cls in module["reused_classes"]:
            if not has_class(output_dom, cls):
                errors.append(f"{label}: output is missing reused class .{cls}")
        for chain in module["required_dom_chains"]:
            if not chain_exists(output_dom, chain):
                errors.append(f"{label}: output is missing DOM chain {chain}")
        allowed = override_pairs(module)
        locked = locked_pairs(module)
        frozen_selectors = set(module.get("frozen_css", {}))
        reused = set(module.get("reused_classes", []))
        for selector in output_css:
            if not (set(CLASS_RE.findall(selector)) & reused):
                continue
            if selector not in frozen_selectors and not any(allowed_selector == selector for allowed_selector, _ in allowed):
                errors.append(
                    f"{label}: output adds unplanned selector {selector} for reused asset classes; "
                    "declare an exact property-level override or restore the asset selector closure"
                )
        for selector, frozen_declarations in module.get("frozen_css", {}).items():
            output_declarations = output_css.get(selector)
            if output_declarations is None:
                errors.append(f"{label}: output is missing protected selector {selector}")
                continue
            for prop, expected in frozen_declarations.items():
                prop = prop.lower()
                if (selector, prop) in allowed:
                    continue
                if prop not in output_declarations:
                    errors.append(f"{label}: {selector} is missing protected property {prop}")
                    continue
                actual = output_declarations[prop]
                if prop in theme_props and (selector, prop) not in locked:
                    expected_gradient = gradient_signature(expected)
                    actual_gradient = gradient_signature(actual)
                    if expected_gradient != actual_gradient:
                        errors.append(
                            f"{label}: {selector} {prop} gradient structure differs from asset "
                            f"(asset={expected_gradient or 'flat'}, output={actual_gradient or 'flat'}); "
                            "theme adaptation may change gradient colors, not its layer/type structure; "
                            "declare a reasoned property-level override or restore the asset gradient"
                        )
                    continue
                if normalize_value(prop, actual) != normalize_value(prop, expected):
                    errors.append(
                        f"{label}: {selector} {prop} differs from asset "
                        f"(asset={expected!r}, output={actual!r}); declare a reasoned override or restore the asset value"
                    )
            for prop in set(output_declarations) - set(frozen_declarations):
                if (selector, prop.lower()) not in allowed:
                    errors.append(
                        f"{label}: {selector} adds unplanned property {prop}; "
                        "declare an exact property-level override or remove it"
                    )
        checks.append(f"{label}: asset, classes, DOM and CSS checked")

    for key in comment_keys - plan_keys:
        errors.append(f"unplanned ASSET-SOURCE comment found: {key[0]} reused={','.join(key[1])}")
    if not comments:
        errors.append("no ASSET-SOURCE comments found; ad-hoc poster output is blocked")

    validator_results: list[dict[str, Any]] = []
    errors.extend(validator_execution_errors(plan, run_validators))
    if run_validators and html_path.is_file():
        has_package = any(str(module.get("id", "")).startswith("package-") for module in plan.get("modules", []))
        modules = effective_validators(plan)
        for module_name in modules:
            if module_name in {"oriental-semantic", "package-route"}:
                continue
            command = [sys.executable, str(VALIDATOR), module_name, str(html_path)]
            if module_name == "full-poster":
                command.extend(["--plan", str(plan_path)])
            code, output = run_command(command)
            validator_results.append({"validator": module_name, "exit_code": code, "output": output})
            if code != 0:
                errors.append(f"module validator failed: {module_name}: {output}")
            elif module_name == "package":
                checks.append("package validator: atomic layout + oriental source rules checked")
        if has_package and "package-route" in modules and PACKAGE_ROUTE_VALIDATOR.is_file():
            for module in plan.get("modules", []):
                if not str(module.get("id", "")).startswith("package-"):
                    continue
                route = module.get("package_route") or {}
                if route.get("replay_required") is not True:
                    validator_results.append({"validator": "package-route", "module": module.get("id"), "exit_code": 0, "status": "skipped-unchanged"})
                    checks.append(f"package route validator: skipped unchanged selection for {module.get('id')}")
                    continue
                source_pdf = pathlib.Path(str(route.get("source_pdf", ""))).expanduser().resolve()
                route_report = plan_path.with_name(f"{module.get('id')}-route-validator-report.json")
                code, output = run_command([
                    sys.executable, str(PACKAGE_ROUTE_VALIDATOR),
                    "--pdf", str(source_pdf), "--plan", str(plan_path),
                    "--module-id", str(module.get("id")), "--html", str(html_path), "--report", str(route_report),
                ])
                validator_results.append({"validator": "package-route", "module": module.get("id"), "exit_code": code, "output": output})
                if code != 0:
                    errors.append(f"package route validator failed: {output}")
                else:
                    checks.append(f"package route validator: independent PDF facts and layout candidates checked for {module.get('id')}")
        code, output = run_command(legacy_poster_validator_command(
            html_path, validator_results, plan, plan_and_output_validated=not errors))
        completed = legacy_poster_validator_passed(code, output)
        validator_results.append({"validator": "poster-validator", "exit_code": code,
                                  "status": "passed" if completed else "failed", "output": output})
        if not completed:
            errors.append(f"poster validator failed or did not complete: {output}")
        if validation_profile == "single":
            render_report = plan_path.with_name("oriental-semantic-render-report.json")
            code, output = run_command([
                sys.executable,
                str(RENDER_VALIDATOR),
                "--html", str(html_path),
                "--plan", str(plan_path),
                "--contract", str(contract_path),
                "--report", str(render_report),
            ])
            validator_results.append({"validator": "render-validator", "exit_code": code, "output": output})
            if code != 0:
                errors.append(f"render validator failed: {output}")
            else:
                checks.append("render validator: computed style and oriental semantic roles checked")
            oriental = ((plan.get("preflight") or {}).get("poster_style") or {}).get("id") == "oriental"
            if oriental:
                expected_modules = expected_oriental_modules(plan)
                semantic_result: dict[str, Any] = {
                    "validator": "oriental-semantic",
                    "executed": True,
                    "exit_code": 2,
                    "report": str(render_report),
                    "coverage": {},
                    "expected_modules": expected_modules,
                }
                try:
                    rendered = load_json(render_report)
                    coverage = rendered.get("oriental_coverage") or {}
                    coverage_errors = oriental_coverage_errors(plan, coverage)
                    semantic_result["coverage"] = coverage
                    semantic_result["exit_code"] = 0 if code == 0 and rendered.get("status") == "passed" and not coverage_errors else 2
                    semantic_result["output"] = (
                        "Oriental semantic coverage executed and passed"
                        if semantic_result["exit_code"] == 0
                        else f"render_exit={code}, render_status={rendered.get('status')}, coverage_errors={coverage_errors}"
                    )
                    if semantic_result["exit_code"] != 0:
                        errors.append(f"Oriental semantic validator failed: {semantic_result['output']}")
                    else:
                        checks.append(f"oriental semantic validator: executed with complete planned coverage {expected_modules}")
                except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
                    semantic_result["output"] = f"render report unavailable or invalid: {exc}"
                    errors.append(f"Oriental semantic validator did not produce a valid execution report: {exc}")
                validator_results.append(semantic_result)
        else:
            validator_results.append({
                "validator": "render-validator",
                "exit_code": 0,
                "output": "delegated to the mandatory Tongdui computed-layout validator",
            })
            checks.append("render validator: delegated to Tongdui fail-closed adapter")
        if plan.get("version") == 2:
            integrity_report = plan_path.with_name("integrity-contract-report.json")
            code, output = run_command([sys.executable, str(INTEGRITY_VALIDATOR), "--plan", str(plan_path), "--html", str(html_path), "--report", str(integrity_report)])
            validator_results.append({"validator": "integrity-contract", "exit_code": code, "output": output})
            if code != 0:
                errors.append(f"integrity contract validator failed: {output}")
            else:
                checks.append("v2 integrity contract: sources, titles, Zone2, numeric fields, images and overrides checked")
        if isinstance(hero_ocr, dict):
            ocr_report = pathlib.Path(str(hero_ocr.get("validation_report", ""))).expanduser().resolve()
            code, output = run_command([
                sys.executable, str(HERO_BITMAP_OCR_VALIDATOR),
                "--plan", str(plan_path), "--report", str(ocr_report),
            ])
            validator_results.append({"validator": "hero-bitmap-ocr", "exit_code": code, "output": output})
            if code != 0:
                errors.append(f"Hero bitmap OCR validator failed: {output}")
            else:
                checks.append("Hero bitmap OCR: visible title, price and highlights checked")

    if preview_path is not None:
        errors.extend(export_provenance_errors(html_path, preview_path, plan_path))
        if not preview_path.is_file():
            errors.append(f"final preview is missing: {preview_path}")
        else:
            try:
                preview_width, preview_height = png_dimensions(preview_path)
                expected_width = int(contract.get("export_preview", {}).get("width_px", 790))
                if preview_width != expected_width:
                    errors.append(
                        f"final preview width is {preview_width}px, expected {expected_width}px; "
                        "export the .poster element, not the browser page/fullPage viewport"
                    )
                elif preview_height <= 0:
                    errors.append("final preview height must be positive")
                else:
                    checks.append(f"final preview: {preview_width}×{preview_height}px poster-only PNG checked")
            except ValueError as exc:
                errors.append(str(exc))
            if html_path.is_file() and preview_path.stat().st_mtime_ns < html_path.stat().st_mtime_ns:
                errors.append("final preview is older than HTML; re-render before delivery")

    status = validation_outcome(errors, preview_path)
    report = {
        "status": status,
        "validation_scope": "final-png" if preview_path is not None else "html-only",
        "delivery_ready": status == "passed",
        "plan": str(plan_path.resolve()),
        "html": str(html_path.resolve()),
        "preview": str(preview_path.resolve()) if preview_path else None,
        "checks": checks,
        "errors": errors,
        "validator_results": validator_results,
        "gate_coverage": current_coverage,
        "validated_at_ns": time.time_ns(),
    }
    if report_path:
        dump_json(report_path, report)
    if errors:
        for error in errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 2
    print(f"[ok] poster asset harness {status}: {html_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Freeze and validate hotel-poster asset contracts.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    freeze_parser = subparsers.add_parser("freeze", help="Freeze selected assets before rendering HTML.")
    freeze_parser.add_argument("--plan", required=True, type=pathlib.Path)
    freeze_parser.add_argument("--policy", type=pathlib.Path, default=DEFAULT_POLICY)
    preflight_parser = subparsers.add_parser("preflight", help="Audit selected assets, image signatures and required decisions before freezing.")
    preflight_parser.add_argument("--plan", required=True, type=pathlib.Path)
    preflight_parser.add_argument("--images", required=True, type=pathlib.Path)
    preflight_parser.add_argument("--report", type=pathlib.Path)
    validate_parser = subparsers.add_parser("validate", help="Fail closed when output diverges from frozen assets.")
    validate_parser.add_argument("--plan", required=True, type=pathlib.Path)
    validate_parser.add_argument("--html", required=True, type=pathlib.Path)
    validate_parser.add_argument("--preview", type=pathlib.Path)
    validate_parser.add_argument("--report", type=pathlib.Path)
    validate_parser.add_argument("--run-validators", action="store_true")
    validate_parser.add_argument(
        "--validation-profile",
        choices=("single", "tongdui"),
        default="single",
        help="Use canonical single-property rendering checks or delegate them to the Tongdui adapter.",
    )
    args = parser.parse_args()
    try:
        if args.command == "freeze":
            return freeze(args.plan.resolve(), args.policy.resolve())
        if args.command == "preflight":
            return preflight(
                args.plan.resolve(),
                args.images.resolve(),
                args.report.resolve() if args.report else None,
            )
        return validate(
            args.plan.resolve(),
            args.html.resolve(),
            args.preview.resolve() if args.preview else None,
            args.report.resolve() if args.report else None,
            args.run_validators,
            args.validation_profile,
        )
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
        print(f"[FAIL] harness input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
