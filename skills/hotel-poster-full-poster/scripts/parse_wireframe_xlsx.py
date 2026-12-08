#!/usr/bin/env python3
"""
Parse a hotel-poster wireframe Excel into a structured JSON summary.

Goal:
- separate wireframe reading from layout routing/rendering
- preserve original copy 1:1
- give full-poster / module skills a stable intermediate structure

Usage:
  python3 parse_wireframe_xlsx.py /abs/path/to/wireframe.xlsx --pretty
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import openpyxl


PACKAGE_TITLES = ("套餐详情", "套餐")
ROOM_TITLES = ("部分房型展示", "房型展示", "房型介绍")
NOTICE_TITLES = ("购买须知", "温馨提示")
PUBLIC_AREA_OPENERS = ("民宿名称", "酒店名称", "地址：", "地址:")
PACKAGE_RULE_MARKERS = ("使用日期", "可使用日期", "有效使用日期", "加价政策", "不可用日期", "不可住日期")
PACKAGE_BENEFIT_MARKERS = ("【住】", "【食】", "【享】", "【游】", "【娱】", "【礼】")
ROOM_META_MARKERS = ("床型：", "床型:", "面积：", "面积:", "m²", "㎡")
PRICE_TOKEN_RE = re.compile(r"\d+(?:\.\d+)?(?:元起|起|元/晚起|元\/晚起)")
ZONE2_TITLE_TOKENS = ("公共设施", "设施", "客房", "餐饮", "茶室", "咖啡", "酒吧", "公区")
EMBEDDED_ZONE2_CATEGORY_TOKENS = (
    "户外运动",
    "运动设施",
)
EMBEDDED_ZONE2_ITEM_TOKENS = (
    "高尔夫",
    "马术",
    "骑行",
    "水上运动",
    "篮球场",
    "足球场",
    "垂钓",
    "露营",
)


def compact_spaces(text: str) -> str:
    return re.sub(r"[ \t]+", " ", (text or "")).strip()


def row_to_record(row_num: int, values: tuple[Any, ...]) -> dict[str, Any] | None:
    cells: list[str] = []
    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            cells.append(text)
    if not cells:
        return None
    joined = "\n".join(cells)
    one_line = compact_spaces(joined.replace("\n", " | "))
    return {
        "row": row_num,
        "cells": cells,
        "cell_count": len(cells),
        "text": joined,
        "text_one_line": one_line,
    }


def contains_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(needle in text for needle in needles)


def is_package_title(row: dict[str, Any]) -> bool:
    return row["cell_count"] == 1 and row["cells"][0] in PACKAGE_TITLES


def is_notice_title(row: dict[str, Any]) -> bool:
    return any(cell in NOTICE_TITLES for cell in row["cells"])


def is_rooms_title(row: dict[str, Any]) -> bool:
    return any(cell in ROOM_TITLES for cell in row["cells"])


def is_public_area_opener(row: dict[str, Any]) -> bool:
    text = row["text"]
    return contains_any(text, PUBLIC_AREA_OPENERS)


def is_package_rules_row(row: dict[str, Any]) -> bool:
    return contains_any(row["text"], PACKAGE_RULE_MARKERS)


def is_package_benefits_row(row: dict[str, Any]) -> bool:
    return contains_any(row["text"], PACKAGE_BENEFIT_MARKERS)


def is_room_meta_text(text: str) -> bool:
    return contains_any(text, ROOM_META_MARKERS) and (
        "床" in text or "m²" in text or "㎡" in text
    )


def is_room_row(row: dict[str, Any]) -> bool:
    return any(is_room_meta_text(cell) for cell in row["cells"]) or is_room_meta_text(row["text"])


def is_facility_row(row: dict[str, Any]) -> bool:
    if row["cell_count"] < 2:
        return False
    short_cells = 0
    for cell in row["cells"]:
        if "\n" in cell:
            return False
        if len(compact_spaces(cell)) <= 18:
            short_cells += 1
    return short_cells == row["cell_count"]


def is_package_price_row(row: dict[str, Any]) -> bool:
    return any(PRICE_TOKEN_RE.search(cell.replace(" ", "")) for cell in row["cells"])


def looks_like_price_cell(text: str) -> bool:
    return bool(PRICE_TOKEN_RE.search(text.replace(" ", "")))


def find_package_anchor(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    explicit = find_first(rows, is_package_title)
    if explicit:
        return explicit
    for row in rows:
        text = row["text"]
        if row["row"] <= 3:
            continue
        if any(cell in ("房型", "价格") for cell in row["cells"]):
            return row
        if is_package_price_row(row) and not is_room_row(row) and not is_notice_title(row):
            return row
        if is_package_benefits_row(row) and "地址" not in text:
            return row
    return None


def is_zone1_narrative_row(row: dict[str, Any]) -> bool:
    text = row["text"]
    if is_facility_row(row) or is_room_row(row):
        return False
    if text.startswith("·") or text.startswith("【"):
        return True
    return len(text) >= 20


def is_zone2_title_row(row: dict[str, Any]) -> bool:
    return row["cell_count"] == 1 and row["text"] in ZONE2_TITLE_TOKENS


def is_zone2_list_row(row: dict[str, Any]) -> bool:
    text = row["text"]
    if is_room_row(row):
        return False
    return (
        row["cell_count"] == 1
        and len(text) <= 160
        and ("|" in text or "｜" in text)
    )


def embedded_zone2_candidate_items(text: str) -> list[str]:
    candidates: list[str] = []
    for token in EMBEDDED_ZONE2_ITEM_TOKENS:
        if token in text:
            candidates.append(token)
    return candidates


def embedded_zone2_category_tokens(text: str) -> list[str]:
    categories: list[str] = []
    for token in EMBEDDED_ZONE2_CATEGORY_TOKENS:
        if token in text:
            categories.append(token)
    return categories


def extract_bracket_sections(row: dict[str, Any]) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = []
    text = row["text"]
    matches = list(re.finditer(r"【([^】]+)】", text))
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        sections.append(
            {
                "row": row["row"],
                "title": match.group(1).strip(),
                "body": body,
                "text": f"【{match.group(1).strip()}】{body}".strip(),
            }
        )
    return sections


def find_first(rows: list[dict[str, Any]], predicate) -> dict[str, Any] | None:
    for row in rows:
        if predicate(row):
            return row
    return None


def find_room_start(rows: list[dict[str, Any]], public_row_num: int | None, notice_row_num: int | None) -> dict[str, Any] | None:
    for row in rows:
        if public_row_num is not None and row["row"] <= public_row_num:
            continue
        if notice_row_num is not None and row["row"] >= notice_row_num:
            continue
        if is_rooms_title(row) or is_room_row(row):
            return row
    return None


def find_public_area_anchor(
    rows: list[dict[str, Any]],
    package_row_num: int | None,
    room_row_num: int | None,
    notice_row_num: int | None,
) -> dict[str, Any] | None:
    explicit: dict[str, Any] | None = None
    fallback: dict[str, Any] | None = None
    for row in rows:
        if package_row_num is not None and row["row"] <= package_row_num:
            continue
        if room_row_num is not None and row["row"] >= room_row_num:
            continue
        if notice_row_num is not None and row["row"] >= notice_row_num:
            continue
        if is_public_area_opener(row):
            explicit = row
            break
        if fallback is None:
            text = row["text"]
            if (
                row["cell_count"] == 1
                and len(text) <= 40
                and not is_package_rules_row(row)
                and not is_package_benefits_row(row)
                and not is_package_price_row(row)
                and not is_room_row(row)
                and not is_rooms_title(row)
                and not is_notice_title(row)
                and not text.startswith("0")
                and text not in ("客房", "套餐详情")
            ):
                fallback = row
    return explicit or fallback


def slice_rows(rows: list[dict[str, Any]], start_row: int | None, end_row: int | None) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for row in rows:
        if start_row is not None and row["row"] < start_row:
            continue
        if end_row is not None and row["row"] >= end_row:
            continue
        result.append(row)
    return result


def normalize_price_text(text: str) -> str:
    clean = compact_spaces(text.replace(" ", ""))
    clean = clean.replace("连住", "")
    patterns = [
        r"(?P<num>\d+(?:\.\d+)?)元起(?P<lab>\d+[晚天][^\n]*)",
        r"(?P<num>\d+(?:\.\d+)?)起(?P<lab>\d+[晚天][^\n]*)",
    ]
    for pattern in patterns:
        match = re.search(pattern, clean)
        if match:
            lab = match.group("lab")
            num = match.group("num")
            lab = re.sub(r"[｜|].*$", "", lab)
            return f"{lab}{num}元起"
    match = re.search(r"(?P<lab>\d+[晚天][^\d\n]{0,4})(?P<num>\d+(?:\.\d+)?)(?:元起|起)", clean)
    if match:
        return f"{match.group('lab')}{match.group('num')}元起"
    return clean


def summarize_package_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    headers: list[dict[str, Any]] = []
    price_room_rows: list[dict[str, Any]] = []
    benefit_rows: list[dict[str, Any]] = []
    rule_rows: list[dict[str, Any]] = []
    other_rows: list[dict[str, Any]] = []
    normalized_price_candidates: list[dict[str, str]] = []

    for row in rows:
        if is_package_title(row):
            continue
        if any(cell in ("房型", "价格", "套餐详情") for cell in row["cells"]):
            headers.append(row)
            continue
        has_rules = is_package_rules_row(row)
        has_benefits = is_package_benefits_row(row)
        has_price = is_package_price_row(row)

        if has_rules:
            rule_rows.append(row)
            for cell in row["cells"]:
                if looks_like_price_cell(cell):
                    normalized_price_candidates.append(
                        {"raw": cell, "normalized": normalize_price_text(cell)}
                    )
        if has_benefits:
            benefit_rows.append(row)
        if has_price and not has_rules:
            price_room_rows.append(row)
            for cell in row["cells"]:
                if looks_like_price_cell(cell):
                    normalized_price_candidates.append(
                        {"raw": cell, "normalized": normalize_price_text(cell)}
                    )
        if not (has_rules or has_benefits or has_price):
            other_rows.append(row)

    return {
        "headers": headers,
        "price_room_rows": price_room_rows,
        "benefit_rows": benefit_rows,
        "rule_rows": rule_rows,
        "other_rows": other_rows,
        "normalized_price_candidates": normalized_price_candidates,
    }


def summarize_public_area_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    opener_rows: list[dict[str, Any]] = []
    zone1_rows: list[dict[str, Any]] = []
    zone1_sections: list[dict[str, Any]] = []
    zone2_rows: list[dict[str, Any]] = []
    other_rows: list[dict[str, Any]] = []
    embedded_zone2_candidate_rows: list[dict[str, Any]] = []
    in_zone2_block = False

    for row in rows:
        if is_public_area_opener(row):
            opener_rows.append(row)
            in_zone2_block = False
        elif is_zone2_title_row(row):
            zone2_rows.append(row)
            in_zone2_block = True
        elif is_facility_row(row):
            zone2_rows.append(row)
            in_zone2_block = True
        elif in_zone2_block and is_zone2_list_row(row):
            zone2_rows.append(row)
        elif is_zone1_narrative_row(row):
            zone1_rows.append(row)
            extracted_sections = extract_bracket_sections(row)
            if extracted_sections:
                zone1_sections.extend(extracted_sections)
            else:
                zone1_sections.append(row)
            embedded_items = embedded_zone2_candidate_items(row["text"])
            embedded_categories = embedded_zone2_category_tokens(row["text"])
            if embedded_items or embedded_categories:
                candidate = dict(row)
                candidate["candidate_items"] = embedded_items
                candidate["category_tokens"] = embedded_categories
                embedded_zone2_candidate_rows.append(candidate)
            in_zone2_block = False
        else:
            other_rows.append(row)

    zone2_items: list[str] = []
    for row in zone2_rows:
        if is_zone2_title_row(row):
            continue
        for cell in row["cells"]:
            parts = re.split(r"[|｜]", cell) if ("|" in cell or "｜" in cell) else [cell]
            for part in parts:
                text = compact_spaces(part)
                if text:
                    zone2_items.append(text)
    return {
        "opener_rows": opener_rows,
        "zone1_rows": zone1_rows,
        "zone1_sections": zone1_sections,
        "zone2_rows": zone2_rows,
        "zone2_items": zone2_items,
        "embedded_zone2_candidate_rows": embedded_zone2_candidate_rows,
        "embedded_zone2_candidate_items": [
            item for row in embedded_zone2_candidate_rows for item in row["candidate_items"]
        ],
        "embedded_zone2_category_tokens": [
            item for row in embedded_zone2_candidate_rows for item in row["category_tokens"]
        ],
        "other_rows": other_rows,
    }


def summarize_rooms_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    title_rows: list[dict[str, Any]] = []
    room_rows: list[dict[str, Any]] = []
    other_rows: list[dict[str, Any]] = []
    for row in rows:
        if is_rooms_title(row):
            title_rows.append(row)
        elif is_room_row(row):
            room_rows.append(row)
        else:
            other_rows.append(row)
    return {
        "title_rows": title_rows,
        "room_rows": room_rows,
        "other_rows": other_rows,
    }


def summarize_notice_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    title_rows: list[dict[str, Any]] = []
    body_rows: list[dict[str, Any]] = []
    for row in rows:
        if is_notice_title(row):
            title_rows.append(row)
        else:
            body_rows.append(row)
    return {
        "title_rows": title_rows,
        "body_rows": body_rows,
    }


def collect_rows(ws) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row_num in range(1, ws.max_row + 1):
        record = row_to_record(
            row_num,
            tuple(next(ws.iter_rows(min_row=row_num, max_row=row_num, values_only=True))),
        )
        if record:
            rows.append(record)
    return rows


def score_sheet(rows: list[dict[str, Any]], sheet_name: str) -> int:
    score = 0
    package_anchor = find_package_anchor(rows)
    notice_anchor = find_first(rows, is_notice_title)
    room_start = find_room_start(rows, package_anchor["row"] if package_anchor else None, notice_anchor["row"] if notice_anchor else None)
    public_anchor = find_public_area_anchor(
        rows,
        package_anchor["row"] if package_anchor else None,
        room_start["row"] if room_start else None,
        notice_anchor["row"] if notice_anchor else None,
    )
    if package_anchor:
        score += 3
    if public_anchor:
        score += 3
    if room_start:
        score += 3
    if notice_anchor:
        score += 3
    if rows and rows[0]["row"] <= 3:
        score += 1

    text = "\n".join(row["text"] for row in rows[:25])
    penalty_markers = ("xxxxxxxx", "eg.", "线框模板", "民宿相关图片及民宿亮点提炼", "面积床型规范")
    score -= sum(2 for marker in penalty_markers if marker in text)
    if "模板" in sheet_name:
        score -= 3
    return score


def build_payload(path: Path, sheet_name: str | None = None) -> dict[str, Any]:
    wb = openpyxl.load_workbook(path, data_only=True)
    if sheet_name:
        ws = wb[sheet_name]
        rows = collect_rows(ws)
    else:
        scored_sheets: list[tuple[int, str, Any, list[dict[str, Any]]]] = []
        for name in wb.sheetnames:
            candidate_ws = wb[name]
            candidate_rows = collect_rows(candidate_ws)
            scored_sheets.append((score_sheet(candidate_rows, name), name, candidate_ws, candidate_rows))
        scored_sheets.sort(key=lambda item: item[0], reverse=True)
        _, _, ws, rows = scored_sheets[0]

    package_anchor = find_package_anchor(rows)
    notice_anchor = find_first(rows, is_notice_title)
    room_start = find_room_start(
        rows,
        package_anchor["row"] if package_anchor else None,
        notice_anchor["row"] if notice_anchor else None,
    )
    rooms_anchor = find_first(rows, is_rooms_title)
    public_anchor = find_public_area_anchor(
        rows,
        package_anchor["row"] if package_anchor else None,
        room_start["row"] if room_start else None,
        notice_anchor["row"] if notice_anchor else None,
    )

    hero_end = package_anchor["row"] if package_anchor else None
    package_start = package_anchor["row"] if package_anchor else None
    package_end = public_anchor["row"] if public_anchor else None
    public_start = public_anchor["row"] if public_anchor else None
    public_end = room_start["row"] if room_start else (notice_anchor["row"] if notice_anchor else None)
    rooms_start = room_start["row"] if room_start else None
    rooms_end = notice_anchor["row"] if notice_anchor else None
    notice_start = notice_anchor["row"] if notice_anchor else None

    hero_rows = slice_rows(rows, 1, hero_end)
    package_rows = slice_rows(rows, package_start, package_end)
    public_rows = slice_rows(rows, public_start, public_end)
    rooms_rows = slice_rows(rows, rooms_start, rooms_end)
    notice_rows = slice_rows(rows, notice_start, None)

    hero_title_row = hero_rows[0] if hero_rows else None
    hero_highlight_rows = hero_rows[1:] if len(hero_rows) > 1 else []

    package_summary = summarize_package_rows(package_rows)
    public_summary = summarize_public_area_rows(public_rows)
    rooms_summary = summarize_rooms_rows(rooms_rows)
    notice_summary = summarize_notice_rows(notice_rows)

    warnings: list[str] = []
    if not package_anchor:
        warnings.append("missing package anchor")
    if not public_anchor:
        warnings.append("missing public-area opener anchor")
    if not room_start:
        warnings.append("missing rooms anchor / room card")
    if not notice_anchor:
        warnings.append("missing notice anchor")
    if not public_summary["zone1_rows"]:
        warnings.append("no zone1 narrative rows detected")
    if not public_summary["zone2_rows"]:
        warnings.append("no zone2 facility rows detected")

    return {
        "source": str(path),
        "sheet_name": ws.title,
        "sheet_count": len(wb.sheetnames),
        "max_row": ws.max_row,
        "anchors": {
            "package": package_anchor["row"] if package_anchor else None,
            "public_area": public_anchor["row"] if public_anchor else None,
            "rooms": room_start["row"] if room_start else None,
            "notice": notice_anchor["row"] if notice_anchor else None,
        },
        "hero": {
            "title_row": hero_title_row,
            "highlight_rows": hero_highlight_rows,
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
            "hero_highlight_group_count": len(hero_highlight_rows),
            "package_price_row_count": len(package_summary["price_room_rows"]),
            "zone1_section_count": len(public_summary["zone1_sections"]),
            "zone2_item_count": len(public_summary["zone2_items"]),
            "embedded_zone2_candidate_item_count": len(public_summary["embedded_zone2_candidate_items"]),
            "room_count": len(rooms_summary["room_rows"]),
            "notice_body_row_count": len(notice_summary["body_rows"]),
        },
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Parse hotel-poster wireframe xlsx into JSON.")
    parser.add_argument("path", help="Absolute path to wireframe .xlsx")
    parser.add_argument("--sheet", help="Specific sheet name", default=None)
    parser.add_argument("--pretty", action="store_true", help="Pretty-print JSON")
    args = parser.parse_args()

    path = Path(args.path).expanduser().resolve()
    payload = build_payload(path, sheet_name=args.sheet)
    if args.pretty:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(payload, ensure_ascii=False))


if __name__ == "__main__":
    main()
