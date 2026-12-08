#!/usr/bin/env python3
"""
Normalize hotel-poster wireframes into one intermediate JSON shape.

This is the stable input layer for downstream layout routing. It accepts xlsx
and pdf sources, preserves raw copy, and reports warnings instead of guessing
layout names.

Usage:
  python3 parse_wireframe_unified.py /abs/path/to/wireframe.xlsx --pretty
  python3 parse_wireframe_unified.py /abs/path/to/wireframe.pdf --pretty
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "hotel-poster-wireframe-unified/v1"


def load_xlsx_parser():
    parser_path = Path(__file__).with_name("parse_wireframe_xlsx.py")
    spec = importlib.util.spec_from_file_location("parse_wireframe_xlsx", parser_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load xlsx parser: {parser_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


XLSX = load_xlsx_parser()


def compact_spaces(text: str) -> str:
    return re.sub(r"[ \t]+", " ", (text or "")).strip()


def strip_rule_bullet(text: str) -> str:
    return re.sub(r"^[●•]\s*", "", text.strip())


def normalize_middledot(text: str) -> str:
    return re.sub(r"\s*·\s*", "·", text)


def normalize_separator_spaces(text: str) -> str:
    text = re.sub(r"\s*｜\s*", "｜", text)
    text = re.sub(r"\s*\|\s*", "｜", text)
    return text


def text_lines(text: str) -> list[str]:
    return [line.strip() for line in re.split(r"\n+", text or "") if line.strip()]


def make_row(row_num: int, text: str) -> dict[str, Any] | None:
    text = text.strip()
    if not text:
        return None
    cells = [part.strip() for part in re.split(r"\s{2,}", text) if part.strip()]
    if not cells:
        cells = [text]
    return {
        "row": row_num,
        "cells": cells,
        "cell_count": len(cells),
        "text": "\n".join(cells),
        "text_one_line": compact_spaces(" | ".join(cells)),
    }


def extract_pdf_text(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    warnings: list[str] = []
    page_texts: list[str] = []
    try:
        import pdfplumber  # type: ignore

        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                page_texts.append(page.extract_text(layout=True) or "")
    except Exception as exc:
        warnings.append(f"pdfplumber extract failed; fallback to pdftotext: {exc}")
        try:
            proc = subprocess.run(
                ["pdftotext", "-layout", str(path), "-"],
                check=True,
                text=True,
                capture_output=True,
            )
            page_texts = [proc.stdout]
        except Exception as fallback_exc:
            warnings.append(f"pdftotext fallback failed: {fallback_exc}")
            page_texts = []

    rows: list[dict[str, Any]] = []
    row_num = 1
    for page_index, page_text in enumerate(page_texts, start=1):
        for raw_line in page_text.splitlines():
            row = make_row(row_num, raw_line)
            if row:
                row["page"] = page_index
                rows.append(row)
                row_num += 1
    if not rows:
        warnings.append("pdf text extraction produced no rows")
    return rows, warnings


def build_legacy_payload_from_rows(source: Path, rows: list[dict[str, Any]], warnings: list[str]) -> dict[str, Any]:
    package_anchor = XLSX.find_package_anchor(rows)
    notice_anchor = XLSX.find_first(rows, XLSX.is_notice_title)
    room_start = XLSX.find_room_start(
        rows,
        package_anchor["row"] if package_anchor else None,
        notice_anchor["row"] if notice_anchor else None,
    )
    rooms_anchor = XLSX.find_first(rows, XLSX.is_rooms_title)
    public_anchor = XLSX.find_public_area_anchor(
        rows,
        package_anchor["row"] if package_anchor else None,
        room_start["row"] if room_start else None,
        notice_anchor["row"] if notice_anchor else None,
    )
    if public_anchor and source.suffix.lower() == ".pdf":
        package_floor = package_anchor["row"] if package_anchor else 1
        for candidate in reversed(rows):
            if candidate["row"] >= public_anchor["row"] or candidate["row"] < package_floor:
                continue
            if re.search(r"^门店信息\s*\d+", candidate.get("text_one_line", "")):
                public_anchor = candidate
                break

    hero_end = package_anchor["row"] if package_anchor else None
    package_start = package_anchor["row"] if package_anchor else None
    package_end = public_anchor["row"] if public_anchor else room_start["row"] if room_start else notice_anchor["row"] if notice_anchor else None
    public_start = public_anchor["row"] if public_anchor else None
    public_end = room_start["row"] if room_start else notice_anchor["row"] if notice_anchor else None
    rooms_start = room_start["row"] if room_start else None
    rooms_end = notice_anchor["row"] if notice_anchor else None
    notice_start = notice_anchor["row"] if notice_anchor else None

    hero_rows = XLSX.slice_rows(rows, 1, hero_end)
    package_rows = XLSX.slice_rows(rows, package_start, package_end)
    public_rows = XLSX.slice_rows(rows, public_start, public_end)
    rooms_rows = XLSX.slice_rows(rows, rooms_start, rooms_end)
    notice_rows = XLSX.slice_rows(rows, notice_start, None)

    package_summary = XLSX.summarize_package_rows(package_rows)
    public_summary = XLSX.summarize_public_area_rows(public_rows)
    rooms_summary = XLSX.summarize_rooms_rows(rooms_rows)
    notice_summary = XLSX.summarize_notice_rows(notice_rows)

    local_warnings = list(warnings)
    if not package_anchor:
        local_warnings.append("missing package anchor")
    if not public_anchor:
        local_warnings.append("missing public-area opener anchor")
    if not room_start:
        local_warnings.append("missing rooms anchor / room card")
    if not notice_anchor:
        local_warnings.append("missing notice anchor")
    if not public_summary["zone1_rows"]:
        local_warnings.append("no zone1 narrative rows detected")
    if not public_summary["zone2_rows"]:
        local_warnings.append("no zone2 facility rows detected")

    return {
        "source": str(source),
        "sheet_name": None,
        "sheet_count": None,
        "max_row": max((row["row"] for row in rows), default=0),
        "anchors": {
            "package": package_anchor["row"] if package_anchor else None,
            "public_area": public_anchor["row"] if public_anchor else None,
            "rooms": room_start["row"] if room_start else None,
            "notice": notice_anchor["row"] if notice_anchor else None,
        },
        "hero": {
            "title_row": hero_rows[0] if hero_rows else None,
            "highlight_rows": hero_rows[1:] if len(hero_rows) > 1 else [],
            "raw_rows": hero_rows,
        },
        "package": {
            "title_row": package_anchor,
            "raw_rows": package_rows,
            **package_summary,
        },
        "public_area": {
            "opener_row": public_anchor,
            "raw_rows": public_rows,
            **public_summary,
        },
        "rooms": {
            "title_row": rooms_anchor,
            "start_row": room_start,
            "raw_rows": rooms_rows,
            **rooms_summary,
        },
        "notice": {
            "title_row": notice_anchor,
            "raw_rows": notice_rows,
            **notice_summary,
        },
        "counts": {
            "hero_highlight_group_count": max(len(hero_rows) - 1, 0),
            "package_price_row_count": len(package_summary["price_room_rows"]),
            "zone1_section_count": len(public_summary["zone1_sections"]),
            "zone2_item_count": len(public_summary["zone2_items"]),
            "embedded_zone2_candidate_item_count": len(public_summary["embedded_zone2_candidate_items"]),
            "room_count": len(rooms_summary["room_rows"]),
            "notice_body_row_count": len(notice_summary["body_rows"]),
        },
        "warnings": local_warnings,
    }


def parse_hero(legacy: dict[str, Any]) -> dict[str, Any]:
    raw_rows = legacy.get("hero", {}).get("raw_rows", [])
    raw_text = "\n".join(row.get("text", "") for row in raw_rows).strip()
    lines = text_lines(raw_text)
    location = None
    title = None
    price_raw = None
    highlights: list[str] = []

    explicit_title = None
    for line in lines:
        clean = normalize_middledot(line.strip(" 「」"))
        if "主标题" in clean:
            explicit_title = normalize_middledot(re.sub(r"^.*?主标题[:：]\s*", "", clean).strip())
        if not location and re.search(r"(省|市|县|区|浙江|四川|云南|山东|广东|福建|江苏|贵州|海南|北京|上海|重庆)", clean) and len(clean) <= 20:
            location = clean
        if not price_raw and re.search(r"\d+\s*(?:-|至|~)?\s*\d*\s*晚.*?\d+(?:\.\d+)?\s*元", clean.replace(" ", "")):
            price_raw = re.sub(r"^.*?价格[:：]\s*", "", clean).strip()
        elif not price_raw and re.search(r"\d+(?:\.\d+)?\s*元起", clean.replace(" ", "")):
            price_raw = re.sub(r"^.*?价格[:：]\s*", "", clean).strip()

    candidate_titles = [
        line.strip(" 「」")
        for line in lines
        if normalize_middledot(line.strip(" 「」")) != location
        and not re.search(r"\d+(?:\.\d+)?\s*元|晚|亮点|利益点|套餐|地址|电话|头图内容", line.replace(" ", ""))
        and 2 <= len(line.strip(" 「」")) <= 24
    ]
    if explicit_title:
        title = explicit_title
    elif candidate_titles:
        title = normalize_middledot(candidate_titles[0])

    for row in legacy.get("hero", {}).get("highlight_rows", []):
        for cell in row.get("cells", []):
            parts = re.split(r"[｜|]", cell)
            for part in parts:
                part_lines = text_lines(part)
                if len(part_lines) == 2 and re.match(r"^亮点\d+$", part_lines[0]):
                    text = part_lines[1]
                else:
                    text = part
                text = normalize_middledot(re.sub(r"^(?:亮点\d+|利益点)[:：]?", "", text.strip().strip("「」")).strip())
                if text and text != "头图内容" and not re.search(r"\d+(?:\.\d+)?\s*元", text):
                    highlights.append(text)

    return {
        "raw_text": raw_text,
        "location": location,
        "title": title,
        "price_raw": price_raw,
        "price_normalized": extract_price_tiers_from_text(price_raw, "hero", 1)[0]["normalized_display"] if price_raw else None,
        "highlights": highlights,
        "warnings": [] if title or price_raw else ["hero title/price not confidently parsed"],
    }


def parse_price_tier(raw: str, tier_id: str) -> dict[str, Any]:
    normalized = XLSX.normalize_price_text(raw)
    compact = normalized.replace(" ", "")
    duration = None
    price = None
    match = re.search(r"(?P<duration>\d+天\d+晚|\d+晚)(?P<price>\d+(?:\.\d+)?)元起", compact)
    if match:
        duration = match.group("duration")
        price_text = match.group("price")
        price = float(price_text) if "." in price_text else int(price_text)
    return {
        "tier_id": tier_id,
        "raw": raw,
        "duration": duration,
        "price": price,
        "price_unit": "元起" if "元" in compact or "起" in compact else None,
        "price_note": None,
        "normalized_display": normalized,
        "display_subnote": None,
        "benefit_block_ref": None,
    }


def extract_price_tiers_from_text(raw: str, tier_prefix: str, start_index: int = 1) -> list[dict[str, Any]]:
    compact = re.sub(r"\s+", "", raw)
    tiers: list[dict[str, Any]] = []
    pattern = re.compile(
        r"(?P<duration>\d+天\d+晚|\d+(?:-\d+)?晚)(?P<note>（[^）]+）)?(?P<price>\d+(?:\.\d+)?)(?:元起|起|元)",
    )
    for offset, match in enumerate(pattern.finditer(compact), start=start_index):
        price_text = match.group("price")
        price_value: int | float = float(price_text) if "." in price_text else int(price_text)
        display = f"{match.group('duration')}{price_text}元起"
        tier = {
            "tier_id": f"{tier_prefix}-p{offset}",
            "raw": match.group(0),
            "duration": match.group("duration"),
            "price": price_value,
            "price_unit": "元起",
            "price_note": match.group("note"),
            "normalized_display": display,
            "display_subnote": match.group("note"),
            "benefit_block_ref": None,
        }
        tiers.append(tier)
    if tiers:
        return tiers
    return [parse_price_tier(raw, f"{tier_prefix}-p{start_index}")]


def parse_package(legacy: dict[str, Any], source_type: str, source_path: str) -> dict[str, Any]:
    if source_type == "pdf":
        pdf_package = parse_package_pdf(legacy.get("package", {}), source_type, source_path)
        if pdf_package is not None:
            return pdf_package

    package = legacy.get("package", {})
    price_rows = package.get("price_room_rows", [])
    other_rows = package.get("other_rows", [])
    price_tiers: list[dict[str, Any]] = []
    room_names: list[str] = []
    for row in price_rows:
        for cell in row.get("cells", []):
            if XLSX.looks_like_price_cell(cell):
                price_tiers.extend(extract_price_tiers_from_text(cell, "rg1", len(price_tiers) + 1))
            elif cell not in ("价格", "房型", "套餐详情"):
                if "【" not in cell and not re.search(r"套餐sku|门店信息|店名称|门店名称|使用政策|加价政策|有效使用日期|可使用日期|补差", cell):
                    room_names.append(normalize_middledot(re.sub(r"^房型[:：]\s*", "", cell.strip())))
    for row in other_rows:
        for cell in row.get("cells", []):
            if (
                not XLSX.is_package_benefits_row(row)
                and not XLSX.is_package_rules_row(row)
                and "【" not in cell
                and not re.search(r"套餐sku|门店信息|店名称|门店名称|共同权益|使用政策|加价政策|有效使用日期|可使用日期|补差", cell)
                and len(cell) <= 80
            ):
                room_names.append(normalize_middledot(re.sub(r"^房型[:：]\s*", "", cell.strip())))

    benefit_blocks = []
    benefit_tags = []
    for row in package.get("benefit_rows", []):
        for section in XLSX.extract_bracket_sections(row):
            benefit_tags.append({"tag": section["title"], "items": text_lines(section["body"]) or [section["body"]]})
    if benefit_tags:
        benefit_blocks.append(
            {
                "benefit_block_id": "bb1",
                "scope": "shared_after_all_price_groups",
                "applies_to": [tier["tier_id"] for tier in price_tiers] or ["package"],
                "tags": benefit_tags,
            }
        )

    rules = []
    for row in package.get("rule_rows", []):
        lines = text_lines(row.get("text", ""))
        for line in lines:
            clean = strip_rule_bullet(line)
            bracket = re.match(r"^【([^】]+)】(.*)$", clean)
            if bracket:
                rules.append({"key": bracket.group(1).strip(), "value": bracket.group(2).strip(), "scope": "shared_after_benefits", "raw": clean})
            else:
                split = re.split(r"[:：]", clean, maxsplit=1)
                if len(split) == 2:
                    rules.append({"key": split[0].strip(), "value": split[1].strip(), "scope": "shared_after_benefits", "raw": clean})
                elif clean:
                    rules.append({"key": None, "value": clean, "scope": "shared_after_benefits", "raw": clean})

    room_names = [name for index, name in enumerate(room_names) if name and name not in room_names[:index]]
    benefit_scope = "shared_after_all_price_groups" if benefit_blocks else "none"
    rules_scope = "shared_after_benefits" if rules else "none"
    room_groups = [
        {
            "group_id": "rg1",
            "group_title": " / ".join(room_names) if room_names else None,
            "room_names": room_names,
            "price_tier_count": len(price_tiers),
            "benefit_scope": benefit_scope,
            "rules_scope": rules_scope,
            "price_tiers": price_tiers,
        }
    ] if price_tiers or room_names else []
    human_summary = f"{len(room_groups)}个房型组；共{len(price_tiers)}个价格档；权益={benefit_scope}；规则={rules_scope}"
    return {
        "source_type": source_type,
        "source_path": source_path,
        "module": "package",
        "module_title_raw": package.get("title_row", {}).get("text") if package.get("title_row") else None,
        "module_title_scope": "full_poster_shell",
        "room_group_count": len(room_groups),
        "price_group_count": len(price_tiers),
        "benefits_scope": benefit_scope,
        "rules_scope": rules_scope,
        "room_groups": room_groups,
        "benefit_blocks": benefit_blocks,
        "rules": rules,
        "raw_rows": package.get("raw_rows", []),
        "routing_summary": {
            "price_room_shape": "needs_review" if not price_tiers else ("single_group_multi_price" if len(room_groups) == 1 and len(price_tiers) > 1 else "single_group_single_price"),
            "benefit_shape": benefit_scope,
            "rules_shape": rules_scope,
            "rendering_order": ["price_groups"] + (["benefit_blocks"] if benefit_blocks else []) + (["shared_rules"] if rules else []),
            "human_summary": human_summary,
        },
        "warnings": [] if price_tiers or room_names else ["package core price/room structure not confidently parsed"],
    }


def parse_package_pdf(package: dict[str, Any], source_type: str, source_path: str) -> dict[str, Any] | None:
    raw_rows = package.get("raw_rows", [])
    groups: list[dict[str, Any]] = []
    rules: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    current_tag: dict[str, Any] | None = None
    in_rules = False

    def ensure_group() -> dict[str, Any]:
        nonlocal current
        if current is None:
            current = {"room_names": [], "price_tiers": [], "benefit_tags": [], "source_rows": []}
        return current

    def finish_group() -> None:
        nonlocal current, current_tag
        if current and (current["room_names"] or current["price_tiers"] or current["benefit_tags"]):
            group_index = len(groups) + 1
            for tier_index, tier in enumerate(current["price_tiers"], start=1):
                tier["tier_id"] = f"rg{group_index}-p{tier_index}"
            groups.append(current)
        current = None
        current_tag = None

    def add_benefit_text(text: str, source_row: int | None) -> None:
        nonlocal current_tag
        text = normalize_middledot(text.strip())
        if not text or is_pdf_public_template_text(text):
            return
        group = ensure_group()
        bracket = re.match(r"^【([^】]+)】(.*)$", text)
        if bracket:
            current_tag = {"tag": bracket.group(1).strip(), "items": []}
            body = bracket.group(2).strip()
            if body:
                current_tag["items"].append(normalize_middledot(body))
            group["benefit_tags"].append(current_tag)
        elif current_tag is not None:
            current_tag["items"].append(text)
        elif group["benefit_tags"]:
            group["benefit_tags"][-1]["items"].append(text)
        group["source_rows"].append(source_row)

    for row in raw_rows:
        source_row = row.get("row")
        cells = row.get("cells", [])
        row_text = row.get("text_one_line", "")
        if re.search(r"^(有效使用日期|可使用日期)[:：]|使用政策|加价政策", row_text):
            finish_group()
            in_rules = True
        if in_rules:
            for cell in cells:
                clean = strip_rule_bullet(cell.strip())
                if not clean or clean in {"共同权益or单店权益", "使用政策"}:
                    continue
                split = re.split(r"[:：]", clean, maxsplit=1)
                if len(split) == 2:
                    rules.append({"key": split[0].strip(), "value": split[1].strip(), "scope": "shared_after_benefits", "raw": clean})
                elif rules:
                    rules[-1]["value"] = (rules[-1]["value"] + clean).strip()
                    rules[-1]["raw"] = (rules[-1]["raw"] + clean).strip()
            continue

        for cell in cells:
            text = normalize_middledot(cell.strip())
            if not text or re.search(r"^套餐sku\s*0?4|共同权益or单店权益", text):
                continue
            if re.search(r"价格[:：]", text):
                finish_group()
                group = ensure_group()
                price_text = re.sub(r"^.*?价格[:：]\s*", "", text)
                group["price_tiers"].extend(extract_price_tiers_from_text(price_text, "rg", len(group["price_tiers"]) + 1))
                group["source_rows"].append(source_row)
                continue
            group = ensure_group()
            if re.search(r"房型[:：]", text):
                room_text = re.sub(r"^.*?房型[:：]\s*", "", text).strip()
                if room_text:
                    room_names = [normalize_middledot(name.strip()) for name in re.split(r"\s{2,}|/|、", room_text) if name.strip()]
                    group["room_names"].extend(room_names or [room_text])
                group["source_rows"].append(source_row)
                continue
            if re.search(r"权益[:：]", text):
                add_benefit_text(re.sub(r"^.*?权益[:：]\s*", "", text), source_row)
                continue
            benefit_match = re.search(r"(【[^】]+】.*)$", text)
            if benefit_match:
                add_benefit_text(benefit_match.group(1), source_row)
                continue
            if re.search(r"套餐sku|店名称\+房型介绍", text):
                continue
            add_benefit_text(text, source_row)

    finish_group()
    if not groups:
        return None

    room_groups = []
    benefit_blocks = []
    price_count = 0
    for group_index, group in enumerate(groups, start=1):
        room_names = [name for index, name in enumerate(group["room_names"]) if name and name not in group["room_names"][:index]]
        price_tiers = group["price_tiers"]
        benefit_tags = [{"tag": tag["tag"], "items": tag["items"]} for tag in group["benefit_tags"] if tag.get("items")]
        price_count += len(price_tiers)
        room_groups.append(
            {
                "group_id": f"rg{group_index}",
                "group_title": " / ".join(room_names) if room_names else None,
                "room_names": room_names,
                "price_tier_count": len(price_tiers),
                "benefit_scope": "per_price_room_group" if benefit_tags else "none",
                "rules_scope": "shared_after_benefits" if rules else "none",
                "price_tiers": price_tiers,
                "benefit_block_ref": f"bb{group_index}" if benefit_tags else None,
                "source_rows": sorted(set(row for row in group["source_rows"] if row is not None)),
            }
        )
        if benefit_tags:
            benefit_blocks.append(
                {
                    "benefit_block_id": f"bb{group_index}",
                    "scope": "per_price_room_group",
                    "applies_to": [f"rg{group_index}"],
                    "tags": benefit_tags,
                }
            )

    return {
        "source_type": source_type,
        "source_path": source_path,
        "module": "package",
        "module_title_raw": package.get("title_row", {}).get("text") if package.get("title_row") else None,
        "module_title_scope": "full_poster_shell",
        "room_group_count": len(room_groups),
        "price_group_count": price_count,
        "benefits_scope": "per_price_room_group" if benefit_blocks else "none",
        "rules_scope": "shared_after_benefits" if rules else "none",
        "room_groups": room_groups,
        "benefit_blocks": benefit_blocks,
        "rules": rules,
        "raw_rows": raw_rows,
        "routing_summary": {
            "price_room_shape": "multi_block_per_group_benefits",
            "benefit_shape": "per_price_room_group" if benefit_blocks else "none",
            "rules_shape": "shared_after_benefits" if rules else "none",
            "rendering_order": ["price_groups", "per_group_benefits"] + (["shared_rules"] if rules else []),
            "human_summary": f"{len(room_groups)}个有效套餐组；共{price_count}个价格档；权益=per_price_room_group；规则={'shared_after_benefits' if rules else 'none'}",
        },
        "warnings": [],
    }


def is_pdf_public_template_text(text: str) -> bool:
    clean = compact_spaces(text)
    if not clean:
        return True
    if clean == "公区介绍":
        return True
    if re.search(r"^门店信息\s*0?\d+", clean):
        return True
    if re.search(r"门店名称\+地址\+一句话介$", clean):
        return True
    if re.search(r"^绍\+房型信息\)", clean):
        return True
    if clean in {"本)", "(副本)", "(副"}:
        return True
    return False


def is_zone2_body_candidate(text: str) -> bool:
    """Separate sourced facility prose from short facility/item names."""
    clean = compact_spaces(text)
    return bool(clean) and (bool(re.search(r"[，。；！？,;!?]", clean)) or len(clean) > 18)


PDF_PUBLIC_MODULE_ANCHORS = {
    "公区介绍", "房型介绍", "部分房型展示", "套餐详情", "购买须知", "温馨提示",
}


def is_pdf_zone1_hard_stop(text: str, current_body: str) -> bool:
    """Return True when a PDF cell starts a new module/item after Zone1 copy.

    PDF fallback extraction loses blank rows, so an explicit state boundary is
    safer than appending every following line to the last `介绍N` section.
    """
    clean = compact_spaces(text)
    if clean in PDF_PUBLIC_MODULE_ANCHORS:
        return True
    if re.search(r"^门店信息\s*0?\d+", clean):
        return True
    if re.search(r"^[^：:]{2,24}[：:].*(?:张\s*\d(?:\.\d+)?\s*米|平方米|m²|㎡|\|)", clean, re.IGNORECASE):
        return True
    # A new labelled facility/configuration item after a completed sentence is
    # not a continuation of the current narrative paragraph.
    if current_body.rstrip().endswith(("。", "！", "？")) and re.match(r"^[^，。；：:]{2,18}[：:]", clean):
        return True
    return False


def parse_public_area_pdf(public_area: dict[str, Any]) -> dict[str, Any]:
    raw_rows = public_area.get("raw_rows", [])
    opener_title = None
    opener_title_row = None
    name = None
    address = None
    zone1_title = None
    zone1_title_row = None
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    zone1_closed = False
    unassigned_rows: list[dict[str, Any]] = []
    opener_unassigned_rows: list[dict[str, Any]] = []
    in_opener_region = False

    def append_to_current(fragment: str, source_row: int | None) -> None:
        nonlocal current
        if current is None:
            return
        fragment = normalize_middledot(fragment.strip())
        if not fragment or is_pdf_public_template_text(fragment):
            return
        current["body_parts"].append(fragment)
        current["raw_parts"].append(fragment)
        current.setdefault("source_rows", []).append(source_row)

    def start_text_section(body: str, source_row: int | None) -> None:
        nonlocal current
        current = {
            "title": None,
            "body_parts": [],
            "raw_parts": [],
            "source_rows": [source_row],
        }
        body = normalize_middledot(body.strip())
        if body:
            current["body_parts"].append(body)
            current["raw_parts"].append(body)
        sections.append(current)

    for row in raw_rows:
        source_row = row.get("row")
        cells = row.get("cells", [])
        for cell in cells:
            text = normalize_middledot(cell.strip())
            if not text:
                continue
            current_body = "".join(current.get("body_parts", [])) if current else ""
            is_numbered_intro = bool(re.match(r"^介绍\d+[:：]", text))
            if current and not is_numbered_intro and is_pdf_zone1_hard_stop(text, current_body):
                current = None
                zone1_closed = True
                unassigned_rows.append({"row": source_row, "text": text, "reason": "zone1-hard-stop"})
                continue
            if zone1_closed:
                unassigned_rows.append({"row": source_row, "text": text, "reason": "after-zone1-hard-stop"})
                continue
            if re.search(r"^门店信息\s*\d+", text):
                if opener_title is None:
                    opener_title = "门店信息"
                    opener_title_row = source_row
                in_opener_region = True
                continue
            if text == "民宿介绍":
                in_opener_region = False
                zone1_title = text
                zone1_title_row = source_row
                continue
            intro_match = re.match(r"^介绍\d+[:：]\s*(.*)$", text)
            if intro_match:
                start_text_section(intro_match.group(1), source_row)
                continue
            match = re.search(r"地址[:：]\s*(.+)$", text)
            if match:
                if address is None:
                    address = normalize_middledot(match.group(1).strip())
                continue
            if in_opener_region and name is None and re.search(r"(?:酒店|民宿|客栈|庄园|度假村)(?:[（(].+[）)])?$", text) and not re.search(r"[，。；！？]", text):
                name = text
                continue
            name_match = re.search(r"门店名称\+地址\+一句话介\s*(.+)$", text)
            if name_match and name is None:
                possible_name = normalize_middledot(name_match.group(1).strip())
                if possible_name and not is_pdf_public_template_text(possible_name):
                    name = possible_name
                continue
            if in_opener_region:
                if is_pdf_public_template_text(text) or re.search(r"门店名称\+地址\+一句话介|绍\+房型信息", text):
                    continue
                opener_unassigned_rows.append({
                    "row": source_row,
                    "text": text,
                    "reason": "opener-extra-copy-requires-user-routing",
                    "required_action": "notify-user-and-route-explicitly",
                })
                continue
            bracket = re.match(r"^【([^】]+)】(.*)$", text)
            if bracket:
                current = {
                    "title": normalize_middledot(bracket.group(1).strip()),
                    "body_parts": [],
                    "raw_parts": [text],
                    "source_rows": [source_row],
                }
                body = bracket.group(2).strip()
                if body:
                    current["body_parts"].append(normalize_middledot(body))
                sections.append(current)
                continue
            append_to_current(text, source_row)

    if name:
        name = re.sub(r"^民宿名称[:：]\s*", "", name).strip()
        for row in raw_rows:
            cells = row.get("cells", [])
            for index, cell in enumerate(cells[:-1]):
                if name in cell and cells[index + 1].strip().startswith("·"):
                    name = normalize_middledot(name + cells[index + 1].strip())
                    break

    normalized_sections = []
    for idx, section in enumerate(sections, start=1):
        body = "".join(section.get("body_parts", [])).strip()
        raw = "\n".join(section.get("raw_parts", [])).strip()
        source_rows = [row for row in section.get("source_rows", []) if row is not None]
        normalized_sections.append(
            {
                "section_id": f"z1-{idx}",
                "title": section.get("title"),
                "body": body,
                "raw": raw,
                "source_row": min(source_rows) if source_rows else None,
                "source_rows": sorted(set(source_rows)),
            }
        )

    zone2_rows = public_area.get("zone2_rows", [])
    zone2_title = None
    for row in zone2_rows:
        if XLSX.is_zone2_title_row(row):
            zone2_title = row.get("text")
            break
    zone2_body_parts: list[str] = []
    zone2_body_source_rows: list[int] = []
    for row in zone2_rows:
        if XLSX.is_zone2_title_row(row):
            continue
        for cell in row.get("cells", []):
            for part in re.split(r"[|｜]", cell) if ("|" in cell or "｜" in cell) else [cell]:
                candidate = normalize_middledot(compact_spaces(part))
                if is_zone2_body_candidate(candidate):
                    zone2_body_parts.append(candidate)
                    if row.get("row") is not None:
                        zone2_body_source_rows.append(row["row"])
    zone2_body = "".join(zone2_body_parts).strip() or None
    filtered_zone2_items = [
        item
        for item in public_area.get("zone2_items", [])
        if not is_zone2_body_candidate(item) and not re.search(r"民宿介绍|酒店介绍|房型信息|氛围", item)
    ]
    items = [{"name": item, "photo_count": None} for item in filtered_zone2_items]

    return {
        "opener": {
            "module_title_raw": opener_title,
            "module_title_source_row": opener_title_row,
            "name": name,
            "address": address,
            "raw": "\n".join(row.get("text", "") for row in raw_rows if row.get("row") in {opener_title_row, opener_title_row + 1 if opener_title_row else None, opener_title_row + 2 if opener_title_row else None}).strip() if opener_title_row else "",
            "source_row": opener_title_row,
            "unassigned_rows": opener_unassigned_rows,
        },
        "zone1": {
            "module_title_raw": zone1_title,
            "module_title_source_row": zone1_title_row,
            "sections": normalized_sections,
            "section_count": len(normalized_sections),
            "unassigned_rows": unassigned_rows,
        },
        "zone2": {
            "title": zone2_title,
            "body": zone2_body,
            "body_source_rows": sorted(set(zone2_body_source_rows)),
            "items": items,
            "item_count": len(items),
            "embedded_candidate_items": public_area.get("embedded_zone2_candidate_items", []),
            "embedded_category_tokens": public_area.get("embedded_zone2_category_tokens", []),
        },
        "raw_rows": raw_rows,
    }


def parse_public_area(legacy: dict[str, Any], source_type: str) -> dict[str, Any]:
    public_area = legacy.get("public_area", {})
    if source_type == "pdf":
        return parse_public_area_pdf(public_area)

    opener_row = public_area.get("opener_row")
    opener_text = opener_row.get("text", "") if opener_row else ""
    name = None
    address = None
    name_match = re.search(r"(?:民宿名称|酒店名称)[:：]\s*([^｜|\n]+)", opener_text)
    addr_match = re.search(r"地址[:：]\s*([^\n]+)", opener_text)
    if name_match:
        name = normalize_middledot(name_match.group(1).strip())
    elif opener_text:
        name = normalize_middledot(text_lines(opener_text)[0])
    if addr_match:
        address = normalize_middledot(addr_match.group(1).strip())

    sections = []
    for idx, section in enumerate(public_area.get("zone1_sections", []), start=1):
        raw = section.get("text", "")
        lines = text_lines(raw)
        title = section.get("title") if "title" in section else None
        body = section.get("body") if "body" in section else raw
        if not title and lines and lines[0].startswith("·"):
            title = normalize_middledot(lines[0].lstrip("·").strip())
            body = "\n".join(lines[1:]).strip()
        sections.append(
            {
                "section_id": f"z1-{idx}",
                "title": normalize_middledot(title) if title else None,
                "body": normalize_middledot(body.strip()) if isinstance(body, str) else body,
                "raw": raw,
                "source_row": section.get("row"),
            }
        )

    zone2_title = None
    zone2_rows = public_area.get("zone2_rows", [])
    for row in zone2_rows:
        if XLSX.is_zone2_title_row(row):
            zone2_title = row.get("text")
            break
    zone2_body_parts: list[str] = []
    zone2_body_source_rows: list[int] = []
    for row in zone2_rows:
        if XLSX.is_zone2_title_row(row):
            continue
        for cell in row.get("cells", []):
            for part in re.split(r"[|｜]", cell) if ("|" in cell or "｜" in cell) else [cell]:
                candidate = normalize_middledot(compact_spaces(part))
                if is_zone2_body_candidate(candidate):
                    zone2_body_parts.append(candidate)
                    if row.get("row") is not None:
                        zone2_body_source_rows.append(row["row"])
    zone2_body = "".join(zone2_body_parts).strip() or None
    filtered_zone2_items = [
        item
        for item in public_area.get("zone2_items", [])
        if not is_zone2_body_candidate(item) and not re.search(r"民宿介绍|酒店介绍|房型信息|氛围", item)
    ]
    items = [{"name": item, "photo_count": None} for item in filtered_zone2_items]
    return {
        "opener": {"module_title_raw": None, "module_title_source_row": None, "name": name, "address": address, "raw": opener_text, "source_row": opener_row.get("row") if opener_row else None},
        "zone1": {"module_title_raw": None, "module_title_source_row": None, "sections": sections, "section_count": len(sections)},
        "zone2": {
            "title": zone2_title,
            "body": zone2_body,
            "body_source_rows": sorted(set(zone2_body_source_rows)),
            "items": items,
            "item_count": len(items),
            "embedded_candidate_items": public_area.get("embedded_zone2_candidate_items", []),
            "embedded_category_tokens": public_area.get("embedded_zone2_category_tokens", []),
        },
        "raw_rows": public_area.get("raw_rows", []),
    }


def parse_rooms(legacy: dict[str, Any]) -> dict[str, Any]:
    rooms = []
    room_source_rows = list(legacy.get("rooms", {}).get("room_rows", []))
    existing_rows = {row.get("row") for row in room_source_rows}
    for row in legacy.get("rooms", {}).get("raw_rows", []):
        cells = [cell for cell in row.get("cells", []) if cell not in ("房型介绍", "部分房型展示", "房型展示")]
        for cell in cells:
            if re.match(r"^【[^】]+】", cell.strip()):
                continue
            if (XLSX.is_room_meta_text(cell) or re.search(r"床|m²|㎡|\|\s*\d|｜\s*\d", cell)) and row.get("row") not in existing_rows:
                pseudo = dict(row)
                pseudo["text"] = cell
                pseudo["cells"] = [cell]
                room_source_rows.append(pseudo)
                existing_rows.add(row.get("row"))
    for idx, row in enumerate(room_source_rows, start=1):
        cell_text = row.get("text", "")
        lines = text_lines(cell_text)
        room_match = re.match(r"^(?P<name>.+?)\s*床型[:：]\s*(?P<bed>.+?)(?:[｜|]\s*面积[:：]\s*(?P<area>.+))?$", lines[0]) if lines else None
        if room_match:
            name = normalize_middledot(room_match.group("name").strip())
            bed = normalize_middledot(room_match.group("bed").strip())
            area = normalize_middledot((room_match.group("area") or "").strip())
            meta = normalize_separator_spaces(f"{bed}｜{area}" if area else bed)
        elif len(lines) == 1 and re.search(r"[:：]", lines[0]) and re.search(r"床|m²|㎡|\|", lines[0]):
            name, meta_part = re.split(r"[:：]", lines[0], maxsplit=1)
            name = normalize_middledot(name)
            meta = normalize_separator_spaces(normalize_middledot(meta_part))
        else:
            name = normalize_middledot(lines[0]) if lines else None
            meta = normalize_separator_spaces(normalize_middledot("｜".join(line for line in lines[1:]))) if len(lines) > 1 else None
        meta = re.sub(r"(床型[:：]|面积[:：])", "", meta or "")
        rooms.append({"room_id": f"room-{idx}", "name": name, "meta": meta, "photo_count": None, "raw": cell_text, "source_row": row.get("row")})
    return {
        "module_title_raw": legacy.get("rooms", {}).get("title_row", {}).get("text") if legacy.get("rooms", {}).get("title_row") else None,
        "rooms": rooms,
        "room_count": len(rooms),
        "raw_rows": legacy.get("rooms", {}).get("raw_rows", []),
    }


_NOTICE_CONTRACT = Path(__file__).resolve().parents[2] / 'hotel-poster-notice/references/gate-contract.json'
REQUIRED_NOTICE_REFUND_TEXT = next(rule['assert']['required_content'] for rule in json.loads(_NOTICE_CONTRACT.read_text(encoding='utf-8'))['rules'] if rule['id'] == 'NOTICE-REQUIRED-REFUND-TAIL-005')
REQUIRED_NOTICE_REFUND_PREFIX = REQUIRED_NOTICE_REFUND_TEXT.split("(", 1)[0]


def ensure_required_notice_refund_tail(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    # Normalize output copy before comparing fixed text, so a source fullwidth
    # version is not mistaken for a missing sentence and appended a second time.
    # Non-refund raw fields and source rows remain unchanged as source evidence.
    for item in items:
        item['content'] = str(item.get('content') or '').replace('（', '(').replace('）', ')')
    refund_indexes = [index for index, item in enumerate(items) if item.get("tag") == "退改规则"]
    if refund_indexes:
        refund = items.pop(refund_indexes[-1])
        content = str(refund.get("content") or "").strip()
        if content.rstrip("。") == REQUIRED_NOTICE_REFUND_PREFIX:
            content = REQUIRED_NOTICE_REFUND_TEXT
        elif REQUIRED_NOTICE_REFUND_TEXT not in content:
            separator = "" if not content else ("；" if content[-1] not in "；;。！？" else "")
            content = f"{content}{separator}{REQUIRED_NOTICE_REFUND_TEXT}"
        refund["content"] = content.rstrip("。") if content.rstrip("。").endswith(REQUIRED_NOTICE_REFUND_TEXT) else content
        refund["raw"] = f"【退改规则】{refund['content']}"
        refund.setdefault("source_kind", "source")
    else:
        refund = {
            "item_id": f"notice-{len(items) + 1}",
            "tag": "退改规则",
            "content": REQUIRED_NOTICE_REFUND_TEXT,
            "raw": f"【退改规则】{REQUIRED_NOTICE_REFUND_TEXT}",
            "source_row": None,
            "source_kind": "required-default",
        }
    items.append(refund)
    return items


def parse_notice(legacy: dict[str, Any]) -> dict[str, Any]:
    items = []
    item_id = 1
    notice_rows = list(legacy.get("notice", {}).get("body_rows", []))
    room_tail_notice_rows = []
    for row in legacy.get("rooms", {}).get("raw_rows", []):
        if any(re.match(r"^【[^】]+】", cell.strip()) for cell in row.get("cells", [])):
            room_tail_notice_rows.append(row)
    notice_rows = room_tail_notice_rows + notice_rows
    title_row = legacy.get("notice", {}).get("title_row")
    if title_row:
        title_cells = [cell for cell in title_row.get("cells", []) if cell not in ("购买须知", "温馨提示")]
        if title_cells:
            pseudo = dict(title_row)
            pseudo["text"] = "\n".join(title_cells)
            pseudo["cells"] = title_cells
            notice_rows.append(pseudo)
    notice_rows = sorted(notice_rows, key=lambda row: row.get("row") or 0)
    for row in notice_rows:
        for line in text_lines(row.get("text", "")):
            clean = strip_rule_bullet(line)
            match = re.match(r"^【([^】]+)】(.*)$", clean)
            if match:
                items.append({"item_id": f"notice-{item_id}", "tag": match.group(1).strip(), "content": match.group(2).strip(), "raw": clean, "source_row": row.get("row")})
                item_id += 1
            elif clean and items:
                items[-1]["content"] = (items[-1]["content"] + clean).strip()
                items[-1]["raw"] = (items[-1]["raw"] + clean).strip()
            elif clean:
                items.append({"item_id": f"notice-{item_id}", "tag": None, "content": clean, "raw": clean, "source_row": row.get("row")})
                item_id += 1
    items = ensure_required_notice_refund_tail(items)
    return {
        "module_title_raw": legacy.get("notice", {}).get("title_row", {}).get("text") if legacy.get("notice", {}).get("title_row") else None,
        "items": items,
        "item_count": len(items),
        "raw_rows": legacy.get("notice", {}).get("raw_rows", []),
    }


def build_unified_from_legacy(source_type: str, source_path: Path, legacy: dict[str, Any]) -> dict[str, Any]:
    package = parse_package(legacy, source_type, str(source_path))
    public_area = parse_public_area(legacy, source_type)
    rooms = parse_rooms(legacy)
    notice = parse_notice(legacy)
    hero = parse_hero(legacy)

    warnings = list(legacy.get("warnings", []))
    for module_name, module_payload in [
        ("hero", hero),
        ("package", package),
    ]:
        for warning in module_payload.get("warnings", []):
            warnings.append(f"{module_name}: {warning}")
    if public_area["zone1"]["section_count"] == 0:
        warnings.append("public_area.zone1 has no parsed sections; this is not proof that the source has no narrative. Review source pages and complete copy for semantic units, then inspect image groups before deciding whether user clarification is needed.")
    if public_area["zone1"].get("unassigned_rows"):
        rows = sorted({item.get("row") for item in public_area["zone1"]["unassigned_rows"] if item.get("row") is not None})
        warnings.append(
            f"public_area.zone1 stopped before rows {rows}; review and route unassigned_rows before rendering"
        )
    if public_area["opener"].get("unassigned_rows"):
        rows = sorted({item.get("row") for item in public_area["opener"]["unassigned_rows"] if item.get("row") is not None})
        warnings.append(
            f"public_area.opener contains non-store copy at rows {rows}; notify the user and explicitly route or exclude it before rendering"
        )
    if rooms["room_count"] == 0:
        warnings.append("rooms has no room cards")
    if notice["item_count"] == 0:
        warnings.append("notice has no parsed items")

    return {
        "schema_version": SCHEMA_VERSION,
        "source": {
            "type": source_type,
            "path": str(source_path),
            "sheet_name": legacy.get("sheet_name"),
            "sheet_count": legacy.get("sheet_count"),
            "max_row": legacy.get("max_row"),
        },
        "anchors": legacy.get("anchors", {}),
        "modules": {
            "hero": hero,
            "package": package,
            "public_area": public_area,
            "rooms": rooms,
            "notice": notice,
        },
        "counts": {
            "hero_highlight_count": len(hero.get("highlights", [])),
            "package_room_group_count": package["room_group_count"],
            "package_price_group_count": package["price_group_count"],
            "zone1_section_count": public_area["zone1"]["section_count"],
            "zone2_item_count": public_area["zone2"]["item_count"],
            "room_count": rooms["room_count"],
            "notice_item_count": notice["item_count"],
        },
        "warnings": sorted(set(warnings)),
        "legacy_summary": {
            "counts": legacy.get("counts", {}),
            "warnings": legacy.get("warnings", []),
        },
    }


def build_payload(path: Path, sheet_name: str | None = None) -> dict[str, Any]:
    suffix = path.suffix.lower()
    if suffix in {".xlsx", ".xlsm"}:
        legacy = XLSX.build_payload(path, sheet_name=sheet_name)
        return build_unified_from_legacy("xlsx", path, legacy)
    if suffix == ".pdf":
        rows, warnings = extract_pdf_text(path)
        legacy = build_legacy_payload_from_rows(path, rows, warnings)
        return build_unified_from_legacy("pdf", path, legacy)
    raise ValueError(f"Unsupported source type: {path.suffix}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse hotel-poster wireframe into unified JSON.")
    parser.add_argument("path", help="Absolute path to .xlsx or .pdf wireframe")
    parser.add_argument("--sheet", help="Specific xlsx sheet name", default=None)
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    path = Path(args.path).expanduser().resolve()
    payload = build_payload(path, sheet_name=args.sheet)
    if args.pretty:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[parse_wireframe_unified:error] {exc}", file=sys.stderr)
        raise
