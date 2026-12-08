# Package Regression

This file is the repeatable validation checklist for `hotel-poster-package`.
Use it after any meaningful update to:

- `SKILL.md`
- `assets/layout-registry.json`
- `assets/package-*.html`
- `scripts/validate_package_html.py`
- `/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py`

The goal is not just "validator passes", but "old correct samples stay correct, and known bad patterns get blocked".

## 1. Validation Layers

Run both validators for every regression sample:

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/scripts/validate_package_html.py /absolute/path/to/file.html
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py package /absolute/path/to/file.html
```

Run the Package A breathing-gradient contract test after changes to its asset,
specification, or validator:

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/tests/test_breathing_gradient_contract.py
```

Success means:

- all positive fixtures pass both validators
- all negative fixtures fail for the expected reason
- visual review does not show previously fixed regressions

## 2. Positive Fixtures

These are the baseline samples we expect to remain valid after future package-skill changes.

| Fixture | Layout | Why it matters |
|---|---|---|
| `/__HOTEL_POSTER_SUITE__/home/Desktop/poster/package-demos/puyuyeshe-package-demo.html` | `L` | p10 single shared price + long room list; validates white baseplate, slab layering, no table header |
| `/__HOTEL_POSTER_SUITE__/home/Desktop/poster/package-demos/conglaiman-package-demo.html` | `G` | integrated single-card package; validates divider structure |
| `/__HOTEL_POSTER_SUITE__/home/Desktop/poster/package-demos/mingxunbieyuan-package-demo.html` | `H` variant | long store name in header + room/price two-column row |
| `/__HOTEL_POSTER_SUITE__/home/Desktop/poster/package-demos/yuyuanxiangye-package-demo.html` | `J` | compact price card; validates no divider lines inside price block |
| `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-H-heikuang.html` | `H` | multi-store standard H structure |
| `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-J-compact-price.html` | `J` | canonical compact-price asset |
| `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-G-conglaiman.html` | `G` | canonical integrated-card asset |
| `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-L-p10-single-price-roomlist.html` | `L` | canonical p10 asset |

## 3. Manual Visual Checks

After validators pass, visually inspect at least one representative sample per changed layout.

### Layout J

- prices are vertically centered in the white price row
- no `border-left` / `border-right` between price columns
- title stays single-line unless explicit fallback sizing is needed

### Layout G

- one divider between price area and benefits
- one divider between benefits and rules
- room name and price read on one visual centerline

### Layout H

- header price group is visually bottom-aligned
- store column width and room row height feel consistent
- single-store variant does not keep a fake left store column
- benefits/rules scope still matches the intended structure

### Layout L

- whole module is one white baseplate
- slab color remains visible and is not covered by the white base
- no `价格/房型` table header appears
- price group is absolute-positioned, not generic flex centering
- nights and price group have visible separation
- digits and `元起` are bottom-aligned

## 4. Negative Fixtures

Keep at least one deliberate bad sample for each high-value rule.

Current recommended negative cases:

| Negative case | Expected failure |
|---|---|
| Layout L with inserted `价格` / `房型` header inside `.single-price-roomlist` | `Layout L 主体不应补 价格/房型 表头` |
| Layout J with `border-left` between price columns | J price divider line failure |
| Layout G with one divider removed | G missing divider failure |
| Layout H single-store sample with `.pkg-card__store` kept | H single-store semantic failure once automated |
| Package A breathing gradient followed by a full-size opaque `#fff` fallback | fixed 240px tail cannot reveal `posterGround` |

Temporary negative files can be created in `/private/tmp` and should not be committed into assets unless we intentionally build a formal test set.

## 5. Pass Criteria

A package-skill optimization counts as successful when all three are true:

1. old positive fixtures still pass validators
2. new negative fixtures fail for the right reason
3. first-pass output on at least one new wireframe requires fewer manual corrections than before

## 6. Next Gaps

The highest-value remaining validator work is:

- `A`: enforce synchronized 42/58 header/body columns, 24px/1.5 room copy, half-width parentheses, and semantic span line breaks
- `I`: `158 / 342 / 209` column contract
- `I-destination`: `.pkg-body` zebra wrapper
- `E/F`: benefits direction audit
- `H`: semantic single-store detection, not just structure-token checks
