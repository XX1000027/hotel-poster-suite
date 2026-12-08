#!/usr/bin/env python3
"""
Parse a hotel-poster image package into structured JSON.

The script is intentionally conservative: it records image groups, dimensions,
orientation, and counts. It does not pick final photos or invent module content.

Usage:
  python3 parse_image_package.py /abs/path/to/image-package --pretty
  python3 parse_image_package.py /abs/path/to/image-package --wireframe /abs/path/to/wireframe.xlsx --pretty
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except Exception:  # pragma: no cover - dimensions are optional fallback data.
    Image = None


IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".tif", ".tiff", ".bmp"}
ZONE1_NAMES = {"zone1", "zone 1", "公区", "酒店", "民宿", "介绍"}
ZONE2_NAMES = {"zone2", "zone 2", "设施", "公共设施", "配套", "客房配置"}
ROOM_NAMES = {"房型", "房型介绍", "客房", "客房介绍", "rooms", "room"}
HERO_NAMES = {"hero", "头图", "首图", "主图"}


def natural_key(value: str) -> list[Any]:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", value)]


def is_hidden(path: Path) -> bool:
    return any(part.startswith(".") for part in path.parts)


def is_image(path: Path) -> bool:
    return path.suffix.lower() in IMAGE_EXTS and not is_hidden(path)


def get_dimensions(path: Path) -> tuple[int | None, int | None]:
    if Image is None:
        return None, None
    try:
        with Image.open(path) as img:
            return img.size
    except Exception:
        return None, None


def orientation(width: int | None, height: int | None) -> str:
    if not width or not height:
        return "unknown"
    if width > height:
        return "landscape"
    if width < height:
        return "portrait"
    return "square"


def classify_module(root: Path, path: Path) -> tuple[str, str]:
    rel_parts = path.relative_to(root).parts
    lower_parts = [part.lower() for part in rel_parts]

    for idx, part in enumerate(rel_parts[:-1]):
        lower = lower_parts[idx]
        if part in ZONE1_NAMES or lower in ZONE1_NAMES:
            return "zone1", rel_parts[idx + 1] if idx + 1 < len(rel_parts) - 1 else "_root"
        if part in ZONE2_NAMES or lower in ZONE2_NAMES:
            return "zone2", rel_parts[idx + 1] if idx + 1 < len(rel_parts) - 1 else "_root"
        if part in ROOM_NAMES or lower in ROOM_NAMES:
            return "rooms", rel_parts[idx + 1] if idx + 1 < len(rel_parts) - 1 else "_root"
        if part in HERO_NAMES or lower in HERO_NAMES:
            return "hero", "_root"

    filename = rel_parts[-1]
    stem = Path(filename).stem.lower()
    if any(name in filename or name in stem for name in HERO_NAMES):
        return "hero", "_root"
    return "unknown", str(Path(*rel_parts[:-1])) if len(rel_parts) > 1 else "_root"


def image_record(root: Path, path: Path) -> dict[str, Any]:
    width, height = get_dimensions(path)
    module, group = classify_module(root, path)
    return {
        "path": str(path),
        "relative_path": str(path.relative_to(root)),
        "filename": path.name,
        "module": module,
        "group": group,
        "width": width,
        "height": height,
        "orientation": orientation(width, height),
    }


def group_images(records: list[dict[str, Any]]) -> dict[str, Any]:
    modules: dict[str, Any] = {}
    for record in records:
        module = record["module"]
        group = record["group"]
        modules.setdefault(module, {"image_count": 0, "groups": {}})
        modules[module]["image_count"] += 1
        modules[module]["groups"].setdefault(group, {"image_count": 0, "images": []})
        modules[module]["groups"][group]["image_count"] += 1
        modules[module]["groups"][group]["images"].append(record)

    for module_data in modules.values():
        module_data["group_count"] = len(module_data["groups"])
    zone2 = modules.get("zone2")
    if isinstance(zone2, dict):
        ordered = sorted(
            ((name, group) for name, group in zone2["groups"].items() if re.fullmatch(r"s\d+", name, re.IGNORECASE)),
            key=lambda pair: natural_key(pair[0]),
        )
        zone2["sections"] = [
            {
                "id": f"z2-{index}",
                "section_index": index,
                "source_group": group_name,
                "image_count": group["image_count"],
                "required_image_paths": [image["relative_path"] for image in group["images"]],
            }
            for index, (group_name, group) in enumerate(ordered, 1)
        ]
    return modules


def load_wireframe_payload(path: Path) -> dict[str, Any]:
    parser_path = Path(__file__).with_name("parse_wireframe_unified.py")
    spec = importlib.util.spec_from_file_location("parse_wireframe_unified", parser_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load wireframe parser: {parser_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_payload(path)


def compare_count(label: str, wireframe_count: int, image_count: int) -> dict[str, Any]:
    if wireframe_count == image_count:
        status = "ok"
    elif wireframe_count > image_count:
        status = "wireframe_more_than_images"
    else:
        status = "images_more_than_wireframe"
    return {
        "label": label,
        "wireframe_count": wireframe_count,
        "image_count": image_count,
        "status": status,
    }


def reconcile(wireframe: dict[str, Any], modules: dict[str, Any]) -> dict[str, Any]:
    counts = wireframe.get("counts", {})
    public_area = wireframe.get("public_area", {}) or wireframe.get("modules", {}).get("public_area", {})
    zone2_payload = public_area.get("zone2", {}) if isinstance(public_area, dict) else {}
    zone1_group_count = modules.get("zone1", {}).get("group_count", 0)
    zone2_module = modules.get("zone2", {})
    zone2_image_count = zone2_module.get("image_count", 0)
    zone2_group_count = len(zone2_module.get("sections", []))
    rooms_group_count = modules.get("rooms", {}).get("group_count", 0)
    embedded_zone2_candidate_count = counts.get("embedded_zone2_candidate_item_count", 0) or len(zone2_payload.get("embedded_candidate_items", []))
    pdf_zone2_section_count = zone2_payload.get("section_count") or counts.get("zone2_section_count", 0)

    checks = [
        compare_count("zone1 sections vs zone1 image groups", counts.get("zone1_section_count", 0), zone1_group_count),
        compare_count("rooms cards vs room image groups", counts.get("room_count", 0), rooms_group_count),
    ]
    if pdf_zone2_section_count:
        checks.append(compare_count("zone2 sections vs zone2 sN groups", pdf_zone2_section_count, zone2_group_count))
    notes: list[str] = []
    for check in checks:
        if check["status"] == "wireframe_more_than_images":
            notes.append(f"{check['label']}: parsed wireframe count exceeds classified image groups. Review source pages, semantic units and actual images before treating this as missing assets; opener is not a narrative section. Record clear source-backed mappings and continue; ask only if missing assets or material ambiguity remain.")
        elif check["status"] == "images_more_than_wireframe":
            notes.append(
                f"{check['label']}: image groups exceed the parser's candidate section count. Review source pages and complete copy for missed semantic units, then inspect actual images. One cell may contain multiple units; do not split mechanically by punctuation or folder count. Record clear source-backed mappings and continue; ask only if material ambiguity remains. Keep all images and source copy; do not assume visual-support before reviewing the text."
            )
    if counts.get("zone2_item_count", 0) == 0 and embedded_zone2_candidate_count > 0 and zone2_image_count > 0:
        items = public_area.get("embedded_zone2_candidate_items", []) or zone2_payload.get("embedded_candidate_items", [])
        notes.append(
            "zone2 images exist and wireframe has embedded facility/experience candidates inside public_area.zone1_rows; treat as a semantic-review candidate before rendering: "
            + " / ".join(items)
        )
    elif counts.get("zone2_item_count", 0) == 0 and zone2_image_count > 0:
        notes.append(
            "zone2 images exist but wireframe parser found no explicit zone2 list; inspect public_area.zone1_rows for embedded facility/experience copy before rendering, and do not auto-create extra titles from images alone."
        )
    bindings = []
    source_sections = zone2_module.get("sections", [])
    pdf_sections = zone2_payload.get("sections", []) if isinstance(zone2_payload, dict) else []
    if pdf_zone2_section_count and pdf_zone2_section_count == zone2_group_count:
        for index, section in enumerate(source_sections):
            pdf_section = pdf_sections[index] if index < len(pdf_sections) else {}
            bindings.append({
                **section,
                "pdf_title": pdf_section.get("title") if isinstance(pdf_section, dict) else None,
                "mapping_status": "matched-by-order",
            })
    elif zone2_group_count and not pdf_zone2_section_count:
        notes.append("zone2 sN folders were found, but the PDF parser did not freeze zone2.sections; use the folder count as section evidence and resolve PDF section boundaries before rendering.")
    return {"checks": checks, "notes": notes, "zone2_section_bindings": bindings}


def build_payload(root: Path, wireframe_path: Path | None = None) -> dict[str, Any]:
    records = [image_record(root, path) for path in sorted(root.rglob("*")) if is_image(path)]
    modules = group_images(records)
    payload: dict[str, Any] = {
        "source": str(root),
        "image_count": len(records),
        "modules": modules,
        "unclassified_count": modules.get("unknown", {}).get("image_count", 0),
        "image_usage_policy": {
            "mode": "all_images_required",
            "required_image_count": len(records),
            "required_image_paths": [record["relative_path"] for record in records],
            "rule": "Every supplied image must be used in its classified module unless the user explicitly excludes it. Review source copy, pages and actual images first; record clear mappings and ask before layout only if material ambiguity remains.",
        },
    }
    if payload["unclassified_count"]:
        payload["image_usage_policy"]["warning"] = (
            "Unclassified images are still required assets. Review source copy, directory names and actual images to resolve parser classification gaps; record clear source-backed mappings. Ask only if module ownership remains ambiguous after review; do not ignore these images."
        )
    if wireframe_path:
        wireframe = load_wireframe_payload(wireframe_path)
        source = wireframe.get("source", {})
        payload["wireframe"] = {
            "source": source.get("path", wireframe.get("source")),
            "source_type": source.get("type"),
            "sheet_name": source.get("sheet_name", wireframe.get("sheet_name")),
            "counts": wireframe["counts"],
            "warnings": wireframe["warnings"],
        }
        payload["reconciliation"] = reconcile(wireframe, modules)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse hotel-poster image package into JSON.")
    parser.add_argument("path", help="Absolute path to image package folder")
    parser.add_argument("--wireframe", help="Optional wireframe .xlsx for count reconciliation")
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    root = Path(args.path).expanduser().resolve()
    wireframe_path = Path(args.wireframe).expanduser().resolve() if args.wireframe else None
    payload = build_payload(root, wireframe_path=wireframe_path)
    if args.pretty:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
