# Package Wireframe Schema

Purpose:
- define one shared intermediate structure for `package`
- allow both `xlsx` and `pdf` wireframes to feed the same downstream skills
- separate `wireframe semantics` from `layout rendering`

## Core rule

The parser must answer these questions before any layout routing:

1. How many `room groups` are there?
2. How many `price tiers` belong to each room group?
3. Are `benefits` shared, layered-shared, right-column-shared, or independent?
4. Are `rules` shared or independent?

Do not encode rendering decisions such as:
- whether there is a header
- whether the module is double-column
- whether it should be a card
- whether benefits go right or below

Those belong to layout routing, not wireframe parsing.

## Required top-level fields

```json
{
  "source_type": "xlsx | pdf | manual",
  "source_path": "/absolute/path/to/source",
  "module": "package",
  "module_title_raw": "套餐详情",
  "module_title_scope": "full_poster_shell",
  "room_group_count": 0,
  "price_group_count": 0,
  "benefits_scope": "shared_after_all_price_groups | layered_shared | per_group | per_tier | right_column_shared | integrated_in_card | none",
  "rules_scope": "shared_after_benefits | per_group | integrated_in_card | none",
  "room_groups": [],
  "benefit_blocks": [],
  "rules": [],
  "routing_summary": {}
}
```

## `room_groups[]`

Each room group is one semantic price-bearing group from the wireframe, not one rendered card by default.

```json
{
  "group_id": "rg1",
  "group_title": "仕居观山·庭院双床房 / 竹溪·观山庭院套房",
  "room_names": [
    "仕居观山·庭院双床房",
    "竹溪·观山庭院套房"
  ],
  "price_tier_count": 3,
  "benefit_scope": "layered_shared",
  "rules_scope": "shared_after_benefits",
  "price_tiers": []
}
```

### `price_tiers[]`

```json
{
  "tier_id": "rg1-p1",
  "raw": "1晚399元起",
  "duration": "1晚",
  "price": 399,
  "price_unit": "元起",
  "price_note": null,
  "normalized_display": "1晚399元起",
  "display_subnote": null,
  "benefit_block_ref": "bb1"
}
```

Notes:
- `price_note` is for things like `含双早` / `含四早`
- `benefit_block_ref` links one price tier to the benefit block that actually belongs to it
- if multiple tiers share one benefit block, they can point to the same `benefit_block_ref`

## `benefit_blocks[]`

Benefits are parsed by ownership, not by visual placement.

```json
{
  "benefit_block_id": "bb1",
  "scope": "shared_after_all_price_groups | layered_shared | per_group | per_tier | right_column_shared | integrated_in_card",
  "applies_to": ["rg1-p1", "rg1-p2"],
  "tags": [
    {
      "tag": "食",
      "items": ["精选双人早餐", "首日欢迎水果"]
    },
    {
      "tag": "玩",
      "items": ["双人大唐贡茶院门票"]
    }
  ]
}
```

Meaning of `scope`:
- `shared_after_all_price_groups`: one benefit block for the whole package
- `layered_shared`: one benefit block shared by some tiers, but not all tiers in the whole package
- `per_group`: one benefit block per room group
- `per_tier`: one benefit block per price tier
- `right_column_shared`: shared benefits expressed as a right column
- `integrated_in_card`: benefits are part of one closed card structure

## `rules[]`

Rules should be stored as semantic entries, not as one raw paragraph only.

```json
{
  "key": "可使用日期",
  "value": "即日起-2026/9/30",
  "scope": "shared_after_benefits"
}
```

## `routing_summary`

This is the bridge between parsing and layout routing.

```json
{
  "price_room_shape": "two_room_groups_with_3_plus_2_tiers",
  "benefit_shape": "layered_shared",
  "rules_shape": "shared_rules_block",
  "rendering_order": [
    "price_groups",
    "benefit_blocks",
    "shared_rules"
  ],
  "human_summary": "2个房型组；第1组3个价格档，第2组2个价格档；权益按价格组分层共享；规则统一挂在最后"
}
```

## Parsing constraints

- preserve original copy in `raw`
- provide normalized display text separately
- do not infer layout name during parsing
- do not infer title rendering during parsing
- `套餐详情` title belongs to `full-poster shell`, not package core
- if the source is a `pdf`, parser may rely on rendered layout + extracted text, but output schema must stay identical
