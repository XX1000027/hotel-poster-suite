# Wireframe Unified Schema

Purpose:
- give xlsx and pdf wireframes one shared intermediate structure
- keep parsing separate from layout routing and HTML rendering
- make it easy to tell whether a failure comes from parsing, asset routing, or CSS

## Command

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_wireframe_unified.py /absolute/path/to/wireframe.xlsx --pretty
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_wireframe_unified.py /absolute/path/to/wireframe.pdf --pretty
```

## Top Level

```json
{
  "schema_version": "hotel-poster-wireframe-unified/v1",
  "source": {
    "type": "xlsx | pdf",
    "path": "/absolute/path",
    "sheet_name": "Sheet1",
    "sheet_count": 1,
    "max_row": 100
  },
  "anchors": {},
  "modules": {},
  "counts": {},
  "warnings": []
}
```

## Modules

### `modules.hero`

Fields:
- `raw_text`
- `location`
- `title`
- `price_raw`
- `price_normalized`
- `highlights`
- `warnings`

Notes:
- `title` is a parsed field, not necessarily final hero short title.
- `highlights` keeps semantic highlights only; labels such as `亮点1` are removed.

### `modules.package`

Follows `package-wireframe-schema.md`:
- `room_groups[]`
- `price_tiers[]`
- `benefit_blocks[]`
- `rules[]`
- `routing_summary`

Notes:
- parser can normalize price display, but must not choose package layout.
- `套餐详情` belongs to full-poster shell, not package core.

### `modules.public_area`

Fields:
- `opener.name`
- `opener.address`
- `zone1.sections[]`
- `zone2.title`
- `zone2.items[]`
- `zone2.embedded_candidate_items[]`

Notes:
- opener is not a zone1 section.
- PDF extraction may find embedded zone2 candidates inside zone1 copy; treat these as review signals, not final facility items.

### `modules.rooms`

Fields:
- `rooms[].name`
- `rooms[].meta`
- `rooms[].photo_count`

Notes:
- `photo_count` is filled by image-package reconciliation, not by wireframe text alone.

### `modules.notice`

Fields:
- `items[].tag`
- `items[].content`

Notes:
- tag omits the full-width brackets; rendering restores `【】`.
- continuation lines may have `tag: null` and should be merged manually or by a later parser pass if needed.

## Counts

`counts` is the routing/debug surface:

```json
{
  "hero_highlight_count": 3,
  "package_room_group_count": 1,
  "package_price_group_count": 2,
  "zone1_section_count": 2,
  "zone2_item_count": 5,
  "room_count": 3,
  "notice_item_count": 5
}
```

Use these counts before selecting assets.

## Warnings

Warnings do not always block rendering, but they must be read before layout routing. Common warnings:
- missing module anchor
- PDF fallback to `pdftotext`
- embedded zone2 candidates require semantic review
- room count / image group count mismatch

