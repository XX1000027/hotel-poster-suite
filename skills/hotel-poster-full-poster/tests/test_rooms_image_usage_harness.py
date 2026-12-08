#!/usr/bin/env python3
"""Browser-free tests for exact per-room image usage in the full-poster harness."""

from __future__ import annotations

import importlib.util
import copy
import pathlib
import sys
import tempfile
import unittest


HARNESS_PATH = pathlib.Path(__file__).parents[1] / "scripts/poster_asset_harness.py"
sys.path.insert(0, str(HARNESS_PATH.parent))
SPEC = importlib.util.spec_from_file_location("poster_asset_harness", HARNESS_PATH)
HARNESS = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HARNESS)


class RoomsImageUsageHarnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tempdir.name)
        self.images = [self.root / name for name in ("a1.jpg", "a2.jpg", "b1.jpg")]
        for image in self.images:
            image.touch()
        self.package = {
            "source": str(self.root),
            "modules": {
                "rooms": {
                    "groups": {
                        "room-a": {"images": [{"path": str(self.images[0]), "orientation": "landscape"}, {"path": str(self.images[1]), "orientation": "landscape"}]},
                        "room-b": {"images": [{"path": str(self.images[2]), "orientation": "landscape"}]},
                    }
                }
            },
        }
        image_bindings = HARNESS.rooms_image_bindings_from_package(self.package)
        self.content_contract = {"rooms": [
            {"source_group": "room-a", "name": "山景双床房", "meta": "2张1.2米单人床｜40m²", "presentation_request": {"source":"user","intent":"pair","message_ref":"fixture/pair","user_quote":"两张左右并排"}},
            {"source_group": "room-b", "name": "庭院大床房", "meta": "1张1.8米大床｜35m²"},
        ]}
        self.bindings, binding_errors = HARNESS.bind_rooms_content(image_bindings, self.content_contract)
        self.assertEqual(binding_errors, [])
        self.html_path = self.root / "poster.html"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def room(
        self,
        group: str,
        paths: list[pathlib.Path],
        omit_source: bool = False,
        rendered_paths: list[pathlib.Path] | None = None,
        name: str | None = None,
        meta: str | None = None,
    ) -> str:
        slots = []
        rendered_paths = rendered_paths or paths
        for path, rendered in zip(paths, rendered_paths):
            source = "" if omit_source else f' data-source-image="{path}"'
            slots.append(f'<div data-bg{source} style="background-image:url(\'{rendered}\')"></div>')
        count = len(paths)
        layout = {1: "single", 2: "pair", 3: "main-plus-pair"}[count]
        if count == 1:
            photos = slots[0].replace("<div ", '<div class="room__main" ', 1)
        elif count == 2:
            photos = f'<div class="room__pair" data-photo-orientation="landscape">{"".join(slots)}</div>'
        else:
            main = slots[0].replace("<div ", '<div class="room__main" ', 1)
            photos = main + f'<div class="room__pair" data-photo-orientation="landscape">{"".join(slots[1:])}</div>'
        defaults = {
            "room-a": ("山景双床房", "2张1.2米单人床｜40m²"),
            "room-b": ("庭院大床房", "1张1.8米大床｜35m²"),
        }
        default_name, default_meta = defaults.get(group, (group, "1张1.8米大床｜35m²"))
        return (
            f'<article class="room" data-room-layout="{layout}" data-photo-count="{count}" '
            f'data-room-source-group="{group}"><header class="room__header">'
            f'<h3 class="room__name">{name or default_name}</h3><p class="room__meta">{meta or default_meta}</p>'
            f'</header><div class="room__photos">{photos}</div></article>'
        )

    def test_exact_paths_per_group_pass(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2]) + self.room("room-b", self.images[2:]) + '</div>'
        self.assertEqual(HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path), [])

    def test_missing_image_fails(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:1]) + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("missing source images" in error for error in errors), errors)

    def test_authorized_stack_and_default_pair(self):
        pair = '<div class="rooms">' + self.room('room-a',self.images[:2]) + self.room('room-b',self.images[2:]) + '</div>'
        stack = pair.replace('data-room-layout="pair"','data-room-layout="stack"').replace('class="room__pair"','class="room__stack"')
        self.assertTrue(HARNESS.validate_rooms_image_usage(self.bindings,stack,self.html_path))
        default_content=copy.deepcopy(self.content_contract)
        default_content['rooms'][0].pop('presentation_request')
        default_bindings,errors=HARNESS.bind_rooms_content(HARNESS.rooms_image_bindings_from_package(self.package),default_content)
        self.assertEqual(errors,[])
        self.assertEqual(HARNESS.validate_rooms_image_usage(default_bindings,stack,self.html_path),[])
        self.assertTrue(HARNESS.validate_rooms_image_usage(default_bindings,pair,self.html_path))
        for intent in ['emphasis','stack','pair']:
            self.content_contract['rooms'][0]['presentation_request']={'source':'user','intent':intent,'message_ref':'test-task/message-1','user_quote':'这个双图房型重点展示' if intent!='pair' else '改回并排'}
            bindings, errors=HARNESS.bind_rooms_content(HARNESS.rooms_image_bindings_from_package(self.package),self.content_contract)
            self.assertEqual(errors,[])
            self.assertEqual(HARNESS.validate_rooms_image_usage(bindings,pair if intent=='pair' else stack,self.html_path),[])
            if intent!='pair':
                self.assertTrue(HARNESS.validate_rooms_image_usage(bindings,stack.replace('class="room__stack"','class="unapproved-wrapper"'),self.html_path))
        self.content_contract['rooms'][0]['presentation_request']['intent']='stack'
        del self.content_contract['rooms'][0]['presentation_request']['message_ref']
        _, errors=HARNESS.bind_rooms_content(HARNESS.rooms_image_bindings_from_package(self.package),self.content_contract)
        self.assertTrue(errors)

    def test_single_request_requires_selected_inventory(self):
        self.content_contract['rooms'][0]['presentation_request']={'source':'user','intent':'single','message_ref':'fixture/single','user_quote':'只展示一张图'}
        _,errors=HARNESS.bind_rooms_content(HARNESS.rooms_image_bindings_from_package(self.package),self.content_contract)
        self.assertTrue(any('requires 1 selected photos' in e for e in errors))
        self.package['modules']['rooms']['groups']['room-a']['images']=self.package['modules']['rooms']['groups']['room-a']['images'][:1]
        bindings,errors=HARNESS.bind_rooms_content(HARNESS.rooms_image_bindings_from_package(self.package),self.content_contract)
        self.assertEqual(errors,[])
        self.assertEqual(bindings[0]['expected_layout'],'single')

    def test_duplicate_image_fails(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", [self.images[0], self.images[0]]) + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("duplicate, extra, or cross-room" in error for error in errors), errors)

    def test_cross_room_image_fails(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", [self.images[0], self.images[2]]) + self.room("room-b", [self.images[1]]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("cross-room" in error for error in errors), errors)

    def test_missing_provenance_attribute_fails(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2], omit_source=True) + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("every [data-bg] requires data-source-image" in error for error in errors), errors)

    def test_provenance_cannot_hide_a_different_rendered_image(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2], rendered_paths=[self.images[0], self.images[2]]) + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("does not match its rendered background-image" in error for error in errors), errors)

    def test_layout_declaration_must_match_source_count(self) -> None:
        html = self.room("room-a", self.images[:2]).replace('data-room-layout="pair"', 'data-room-layout="single"', 1)
        html = '<div class="rooms">' + html + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("data-room-layout" in error for error in errors), errors)

    def test_dom_structure_must_match_layout(self) -> None:
        html = self.room("room-a", self.images[:2]).replace('class="room__pair"', 'class="wrong-pair"', 1)
        html = '<div class="rooms">' + html + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("DOM does not match" in error for error in errors), errors)

    def test_source_image_order_is_locked(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", [self.images[1], self.images[0]]) + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("source image order differs" in error for error in errors), errors)

    def test_four_images_block_preflight_before_freeze(self) -> None:
        fourth = self.root / "a3.jpg"
        fifth = self.root / "a4.jpg"
        fourth.touch()
        fifth.touch()
        package = {
            "source": str(self.root),
            "modules": {"rooms": {"groups": {"room-four": {"images": [
                {"path": str(self.images[0]), "orientation": "landscape"},
                {"path": str(self.images[1]), "orientation": "landscape"},
                {"path": str(fourth), "orientation": "landscape"},
                {"path": str(fifth), "orientation": "landscape"},
            ]}}}},
        }
        bindings = HARNESS.rooms_image_bindings_from_package(package)
        errors = HARNESS.rooms_preflight_binding_errors(bindings)
        self.assertTrue(any("no approved route" in error and "only 1 to 3 images" in error for error in errors), errors)

    def test_pair_orientation_must_match_verified_source(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2]).replace(
            'data-photo-orientation="landscape"', 'data-photo-orientation="portrait"', 1
        ) + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("pair orientation" in error for error in errors), errors)

    def test_any_portrait_room_image_blocks_preflight(self) -> None:
        package = {
            "source": str(self.root),
            "modules": {"rooms": {"groups": {"room-mixed": {"images": [
                {"path": str(self.images[0]), "orientation": "landscape"},
                {"path": str(self.images[1]), "orientation": "portrait"},
            ]}}}},
        }
        bindings = HARNESS.rooms_image_bindings_from_package(package)
        errors = HARNESS.rooms_preflight_binding_errors(bindings)
        self.assertTrue(any("accepts landscape images only" in error for error in errors), errors)

    def test_non_landscape_single_image_blocks_preflight(self) -> None:
        for orientation in ("portrait", "square", ""):
            with self.subTest(orientation=orientation or "unknown"):
                package = {
                    "source": str(self.root),
                    "modules": {"rooms": {"groups": {"room-single": {"images": [
                        {"path": str(self.images[2]), "orientation": orientation},
                    ]}}}},
                }
                bindings = HARNESS.rooms_image_bindings_from_package(package)
                errors = HARNESS.rooms_preflight_binding_errors(bindings)
                self.assertTrue(any("accepts landscape images only" in error for error in errors), errors)

    def test_room_copy_is_bound_to_its_image_group(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2], name="庭院大床房", meta="1张1.8米大床｜35m²")
        html += self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("room name differs" in error for error in errors), errors)
        self.assertTrue(any("room meta differs" in error for error in errors), errors)

    def test_room_order_is_bound_to_effective_contract_order(self) -> None:
        html = '<div class="rooms">' + self.room("room-b", self.images[2:]) + self.room("room-a", self.images[:2]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("content order differs" in error for error in errors), errors)

    def test_reconciled_sources_refresh_order_photos_and_layout_then_revoke(self) -> None:
        for theme in ("default", "oriental"):
            with self.subTest(theme=theme):
                contract = copy.deepcopy(self.content_contract)
                contract["theme"] = theme
                contract["rooms"].reverse()
                room = contract["rooms"][1]
                room["presentation_request"] = {
                    "source": "user", "intent": "stack", "message_ref": "task:message-2",
                    "user_quote": "山景双床房两张图上下排列",
                }
                package = copy.deepcopy(self.package)
                package["modules"]["rooms"]["groups"]["room-a"]["images"].reverse()
                def rebuild():
                    return HARNESS.bind_rooms_content(
                        HARNESS.rooms_image_bindings_from_package(package), contract)
                updated, errors = rebuild()
                self.assertEqual(errors, [])
                self.assertEqual([x["source_group"] for x in updated], ["room-b", "room-a"])
                self.assertEqual(updated[1]["required_image_paths"], [str(x.resolve()) for x in reversed(self.images[:2])])
                self.assertEqual(updated[1]["expected_layout"], "stack")
                self.assertEqual(updated[0]["required_image_paths"], self.bindings[1]["required_image_paths"])
                self.assertEqual(self.bindings[0]["expected_layout"], "pair")
                room["presentation_request"].update(intent="pair", message_ref="task:message-3",
                                                    user_quote="改回左右并排")
                reverted, errors = rebuild()
                self.assertEqual(errors, [])
                self.assertEqual(reverted[1]["expected_layout"], "pair")
                self.assertEqual(reverted[1]["required_image_paths"], updated[1]["required_image_paths"])
                html = '<div class="rooms">' + self.room("room-b", self.images[2:])
                html += self.room("room-a", list(reversed(self.images[:2]))) + '</div>'
                self.assertEqual(HARNESS.validate_rooms_image_usage(reverted, html, self.html_path), [])
                self.assertTrue(HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path))

    def test_nonmatching_group_name_requires_explicit_binding(self) -> None:
        image_bindings = HARNESS.rooms_image_bindings_from_package(self.package)
        _, errors = HARNESS.bind_rooms_content(image_bindings, {"rooms": [
            {"name": "山景房", "meta": "2张1.2米单人床｜40m²"},
            {"source_group": "room-b", "name": "庭院大床房", "meta": "1张1.8米大床｜35m²"},
        ]})
        self.assertTrue(any("set source_group explicitly" in error for error in errors), errors)

    def test_pair_images_must_be_direct_children(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2]).replace(
            '<div class="room__pair" data-photo-orientation="landscape">',
            '<div class="room__pair" data-photo-orientation="landscape"><div class="unexpected-wrapper">',
            1,
        ).replace('</div></div></article>', '</div></div></div></article>', 1)
        html += self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("image_roles" in error and "other" in error for error in errors), errors)

    def test_room_requires_single_header_then_photos(self) -> None:
        html = '<div class="rooms">' + self.room("room-a", self.images[:2]).replace(
            '<header class="room__header">',
            '<div class="room__photos"></div><header class="room__header">',
            1,
        )
        html += self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("one direct header followed by one direct photos" in error for error in errors), errors)

    def test_tongdui_roots_are_scoped_without_skipping_image_checks(self):
        html = '<section data-exchange-group="a"><div class="rooms">' + self.room("room-a", self.images[:2]) + '</div></section>'
        html += '<section data-exchange-group="b"><div class="rooms">' + self.room("room-b", self.images[2:]) + '</div></section>'
        self.assertEqual(HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path, "tongdui"), [])
        self.assertTrue(HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path))
        duplicate = html.replace('data-exchange-group="b"', 'data-exchange-group="a"')
        self.assertTrue(HARNESS.validate_rooms_image_usage(self.bindings, duplicate, self.html_path, "tongdui"))
        missing = html.replace(str(self.images[2]), str(self.root / "missing.jpg"))
        self.assertTrue(HARNESS.validate_rooms_image_usage(self.bindings, missing, self.html_path, "tongdui"))

    def test_five_store_titles_use_tongdui_scope(self):
        plan = {"preflight": {"module_titles": {"rooms": "standard"}}}
        html = ''.join('<section data-exchange-group="%s"><div class="rooms" data-copy-module="rooms"><header class="section-title" data-module-title="rooms"><h2>房型介绍</h2><div class="section-title__en">ROOMS</div></header></div></section>' % i for i in range(5))
        self.assertEqual(HARNESS.validate_poster_theme_and_titles(plan, html, "tongdui"), [])
        self.assertTrue(HARNESS.validate_poster_theme_and_titles(plan, html))
        self.assertTrue(HARNESS.validate_poster_theme_and_titles(plan, html.replace('data-exchange-group="4"', 'data-exchange-group="3"'), "tongdui"))

    def test_room_must_be_direct_child_of_single_rooms_root(self) -> None:
        html = '<div class="rooms"><div class="unexpected-wrapper">' + self.room("room-a", self.images[:2])
        html += '</div></div><div class="rooms">' + self.room("room-b", self.images[2:]) + '</div>'
        errors = HARNESS.validate_rooms_image_usage(self.bindings, html, self.html_path)
        self.assertTrue(any("direct child of the single .rooms root" in error for error in errors), errors)
        self.assertTrue(any("expected exactly one .rooms root" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
