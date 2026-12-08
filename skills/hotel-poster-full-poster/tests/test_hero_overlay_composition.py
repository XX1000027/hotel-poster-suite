#!/usr/bin/env python3
"""Paired regressions for FP-HERO-COMPOSITION-033."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import unittest


SCRIPTS = Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-full-poster/scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location(
    "poster_asset_harness",
    SCRIPTS / "poster_asset_harness.py",
)
HARNESS = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(HARNESS)

REGISTRY = json.loads(HARNESS.HERO_OVERLAY_REGISTRY.read_text(encoding="utf-8"))
HOOK_SPEC = importlib.util.spec_from_file_location("hero_module_hook", Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py")
HOOK = importlib.util.module_from_spec(HOOK_SPEC)
HOOK_SPEC.loader.exec_module(HOOK)

REGISTERED_HERO_COMPOSITION_PASS = "registered-hero-composition-pass"
REGISTERED_HERO_GENERIC_TOPBAR_FAIL = "registered-hero-generic-topbar-fail"
REGISTERED_HERO_REQUIRED_ELEMENT_MISSING_FAIL = "registered-hero-required-element-missing-fail"
REGISTERED_HERO_FORBIDDEN_ELEMENT_PRESENT_FAIL = "registered-hero-forbidden-element-present-fail"
REGISTERED_HERO_LOCATION_AUTHORIZATION_FAIL = "registered-hero-location-authorization-fail"


def plan_for(layout_id: str, *, authorize_location: bool | None = None) -> dict:
    layout = REGISTRY["layouts"][layout_id]
    requirement = layout["route_requirements"]["location_generation_authorization"]
    if authorize_location is None:
        authorize_location = requirement == "required"
    return {
        "preflight": {
            "hero_overlay": {
                "layout_id": layout_id,
                "composition_mode": layout["composition_mode"],
            }
        },
        "hero_prompt_contract": {
            "hero_template_route": {"layout_match": layout_id},
            "allow_location_overlay": authorize_location,
            "forbid_location_overlays": not authorize_location,
        },
    }


def html_for(layout_id: str, *, add: tuple[str, ...] = (), omit: tuple[str, ...] = ()) -> str:
    layout = REGISTRY["layouts"][layout_id]
    contract = layout["html_overlay_contract"]
    counts = dict(contract.get("exact_class_counts") or {})
    for class_name in contract.get("required_classes", []):
        counts.setdefault(class_name, 1)
    counts.pop("hero", None)
    for class_name in omit:
        counts.pop(class_name, None)
    children = []
    paired_topbar = {"hero__top", "hero__top--logo-only"}
    if paired_topbar.issubset(counts):
        children.append('<div class="hero__top hero__top--logo-only"></div>')
        counts.pop("hero__top")
        counts.pop("hero__top--logo-only")
    for class_name, count in counts.items():
        children.extend(f'<div class="{class_name}"></div>' for _ in range(count))
    children.extend(f'<div class="{class_name}"></div>' for class_name in add)
    return (
        f'<section class="hero" data-hero-layout-id="{layout_id}" '
        f'data-hero-composition-mode="{layout["composition_mode"]}">'
        + "".join(children)
        + "</section>"
    )


class HeroOverlayCompositionTests(unittest.TestCase):
    def test_final_hook_uses_each_layout_not_generic_topbar(self):
        for theme in ('default', 'oriental'):
            for layout_id in REGISTRY['layouts']:
                plan = plan_for(layout_id)
                plan['preflight']['poster_style'] = {'id': theme}
                html = html_for(layout_id).replace('</section>', '<img src="hero.png"></section>')
                errors = HOOK.validate_full_poster(Path('/tmp/hero-probe.html'), html, plan)
                self.assertFalse(any('topbar' in e or 'Hero layout' in e or 'registered Hero' in e for e in errors), (layout_id, errors))

    def test_final_hook_preserves_missing_and_forbidden_element_checks(self):
        for layout_id, layout in REGISTRY['layouts'].items():
            contract = layout['html_overlay_contract']
            for name in contract.get('required_classes', []):
                if name == 'hero':
                    continue
                errors = HOOK.validate_full_poster(Path('/tmp/hero-probe.html'), html_for(layout_id, omit=(name,)), plan_for(layout_id))
                self.assertTrue(any('requires HTML element .' + name in e for e in errors), (layout_id, name, errors))
            for name in contract.get('forbidden_classes', []):
                errors = HOOK.validate_full_poster(Path('/tmp/hero-probe.html'), html_for(layout_id, add=(name,)), plan_for(layout_id))
                self.assertTrue(any('forbids HTML element .' + name in e for e in errors), (layout_id, name, errors))

    def test_missing_plan_or_unknown_layout_does_not_pass_by_comment(self):
        layout_id = next(iter(REGISTRY['layouts']))
        html = html_for(layout_id) + '<!-- NO-HERO-TOPBAR -->'
        errors = HOOK.validate_full_poster(Path('/tmp/hero-probe.html'), html)
        self.assertTrue(any('--plan' in e for e in errors))
        plan = plan_for(layout_id)
        plan['preflight']['hero_overlay']['layout_id'] = 'unknown-layout'
        errors = HOOK.validate_full_poster(Path('/tmp/hero-probe.html'), html, plan)
        self.assertTrue(any('未登记' in e for e in errors))

    def test_unregistered_generic_hero_still_requires_topbar(self):
        errors = HOOK.validate_full_poster(Path('/tmp/hero-probe.html'), '<section class="hero"><img src="hero.png"></section>')
        self.assertTrue(any('缺 topbar' in e for e in errors))

    def test_every_registered_layout_has_a_passing_composition(self) -> None:
        for layout_id in REGISTRY["layouts"]:
            with self.subTest(layout_id=layout_id):
                errors, checks = HARNESS.hero_overlay_contract_errors(
                    plan_for(layout_id),
                    html_for(layout_id),
                )
                self.assertEqual(errors, [], errors)
                self.assertTrue(checks)

    def test_generic_topbar_is_rejected_for_registered_layout(self) -> None:
        layout_id = "fresh-resort__subject-center__split-color-window-editorial"
        errors, _ = HARNESS.hero_overlay_contract_errors(
            plan_for(layout_id),
            html_for(layout_id, add=("hero__top", "hero__addr")),
        )
        self.assertTrue(any("forbids HTML element .hero__top" in error for error in errors))

    def test_missing_required_layout_price_is_rejected(self) -> None:
        layout_id = "fresh-resort__subject-center__split-color-window-editorial"
        errors, _ = HARNESS.hero_overlay_contract_errors(
            plan_for(layout_id),
            html_for(layout_id, omit=("hero__layout-price",)),
        )
        self.assertTrue(any("requires HTML element .hero__layout-price" in error for error in errors))

    def test_forbidden_duplicate_html_address_is_rejected(self) -> None:
        layout_id = "natural-retreat__subject-bottom__aerial-cluster-edge-split-title"
        errors, _ = HARNESS.hero_overlay_contract_errors(
            plan_for(layout_id),
            html_for(layout_id, add=("hero__layout-address",)),
        )
        self.assertTrue(any("forbids HTML element .hero__layout-address" in error for error in errors))

    def test_controlled_location_layout_requires_authorization(self) -> None:
        layout_id = "natural-retreat__subject-bottom__aerial-cluster-edge-split-title"
        errors, _ = HARNESS.hero_overlay_contract_errors(
            plan_for(layout_id, authorize_location=False),
            html_for(layout_id),
        )
        self.assertTrue(any("requires an explicit controlled Touring location" in error for error in errors))

    def test_registered_route_without_hero_overlay_is_rejected(self) -> None:
        layout_id = "modern-design__subject-center__vibrant-loop-commercial"
        plan = plan_for(layout_id)
        del plan["preflight"]["hero_overlay"]
        errors, _ = HARNESS.hero_overlay_contract_errors(plan, html_for(layout_id))
        self.assertTrue(any("requires preflight.hero_overlay" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
