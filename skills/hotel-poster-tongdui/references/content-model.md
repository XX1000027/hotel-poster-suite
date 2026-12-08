# Tongdui Content Model

生成 HTML 前，在输出目录创建 `tongdui-manifest.json`。它是 PDF/线框与视觉模块之间的唯一编排层；不得边读源文件边直接拼 HTML。

## Required Shape

```json
{
  "version": "1.1",
  "source": {
    "wireframe": "/absolute/path/source.pdf",
    "image_packages": [],
    "placeholder_images": false
  },
  "asset_plan": "/absolute/project/asset-plan.json",
  "image_package": "/absolute/project/image-package.json",
  "content_contract": "/absolute/project/content-contract.json",
  "hero_prompt": {
    "prompt": "/absolute/project/品牌-hero-prompt.md",
    "contract": "/absolute/project/品牌-hero-prompt-contract.json",
    "report": "/absolute/project/品牌-hero-prompt-validation.json"
  },
  "visual_theme": {
    "id": "oriental",
    "module_title": "full-poster-oriental",
    "rooms_header": "rooms-oriental",
    "package_header": "package-oriental-component",
    "notice": "notice-oriental",
    "font_asset": "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/SourceHanSerifSC-VF.otf",
    "font_sha256": "<sha256>"
  },
  "package": {
    "layout": "N",
    "asset": "/absolute/path/package-N-dense-exchange-split.html",
    "omit_stay_benefits": true,
    "skus": [
      {
        "id": "sku-1",
        "source_sku_ids": ["source-sku-1"],
        "price_tiers": ["1晚499元", "2晚798元"],
        "inventory_refs": ["hotel-a:room-1"],
        "benefit_scope": "shared",
        "benefit_items": ["双人早餐"],
        "rule_items": ["周末加价100元/间夜"],
        "rules_scope": "sku"
      }
    ]
  },
  "exchange_groups": [
    {
      "id": "group-a",
      "type": "independent",
      "title": "酒店A",
      "evidence": {
        "source": "pdf",
        "text": "线框将酒店A作为独立门店展示"
      },
      "properties": [
        {"id": "hotel-a", "name": "酒店A", "address": "地址"}
      ],
      "zone1_order": ["hotel-a"],
      "rooms_order": ["hotel-a"]
    }
  ],
  "render_order": ["hero", "package", "group:group-a", "notice"],
  "module_routes": [
    {
      "module": "package",
      "skill": "hotel-poster-package",
      "asset": "/absolute/path/asset.html",
      "reason": "内容密度和阅读路径",
      "validator": "poster-module-validator.py package"
    }
  ],
  "visual_qa": {
    "status": "passed",
    "preview_path": "/absolute/path/preview.png",
    "checks": ["overflow", "module-spacing", "image-crop", "topbar", "text-wrap"]
  },
  "validation": {
    "status": "pending",
    "commands": [],
    "harness_report": "/absolute/project/tongdui-harness-report.json"
  },
  "harness": {
    "status": "pending",
    "report": "/absolute/project/tongdui-harness-report.json"
  }
}
```

## 修订与冻结同步
改Hero或其它layout时，先同步plan选中asset和manifest.module_routes，再freeze；QA状态不能冒充路由绑定。模块ID沿用规范前缀（例如package-main、zone1-门店-section），不要用package/opening这类无前缀简称绕过绑定。SKU inventory_refs须精确引用exchange_groups.properties或inventory_only_properties中声明的库存ID；不从房型显示名或未声明的内容合同ID猜测。房型背景放在独立背景资产/组，不混进参与床型文案绑定的rooms候选组。freeze失败保留具体原因，不写入虚假成功或关闭来源检查。

## Relationship Rules

## SKU merge and binding

- `package.skus` 表示最终展示 offer，不等于强制“一原始 SKU 一卡”。若多个原始 SKU 的房型/库存、权益及作用域、规则及作用域、套餐/档位名完全相同，仅价格或晚数不同，则必须合并为一个展示 SKU；将价格并入同一 `price_tiers`，保留全部 `source_sku_ids`，并把 `merge_basis` 设为 `same_inventory_same_benefits_same_rules`。任一非价格内容不同时保持分开。
- 房型相同但权益或规则不同，不得作为共享权益贯通；可使用支持多个 `price+benefits` pair 的 layout，或拆成多个闭合 block。
- 最终每个 offer block 必须使用 `data-sku-id`；价格用 `data-price-tier`，门店/库存用 `data-inventory-ref`。`benefits` 与 `rules` 必须位于对应 SKU block 内。
- 每个 offer 必须冻结 `benefit_items` 与 `rule_items`；HTML 中逐条使用 `data-benefit-item` 与 `data-rule-item`。Validator 按 SKU 逐项比较，禁止把另一 SKU 的权益或规则挪入当前 block。源文件明确无规则时才允许 `rules_scope:"none"` 与 `rule_items:[]`。
- `same_inventory_same_benefits_same_rules` 合并必须提供 `source_skus` 快照，逐 source SKU 列出相同的 `inventory_refs/benefit_items/rule_items`；`source_explicit_group` 必须提供 `merge_evidence:{source:"user|pdf",text:"原文或忠实摘录"}`。

- `independent`: 默认类型；一个 exchange group 只含一家门店。
- `joint-resort`: 仅在用户或 PDF 明确证明多家酒店同属一个度假区时使用；必须保留证据原文或忠实摘要。
- `destination`: 仅在线框以目的地/区域为主体，且不要求逐店完整叙事时使用。
- 同品牌、同地名、地址接近、共享套餐都不是 `joint-resort` 证据。

## Precedence

冲突时按以下顺序处理：

1. 用户本轮明确说明。
2. PDF/线框的业务关系与文案。
3. Atomic module Skill 的结构规则。
4. 命中 asset 的 DOM/CSS。
5. 视觉适配；只能改数量、内容、主题色和明确允许的尺寸，不能改 asset 的信息架构。

图包只负责图片匹配和构图判断，不能用于推断酒店关系、套餐归属或新增模块。

## Contract Binding

`visual_theme` 必填且随 routing contract 冻结。只允许完整 profile，禁止混搭：

- `default`: `full-poster-default` / `rooms-default` / `package-asset-default` / `notice-default`
- `oriental`: `full-poster-oriental` / `rooms-oriental` / `package-oriental-component` / `notice-oriental`
- `modern`: `full-poster-modern` / `rooms-modern` / `package-modern-family` / `notice-modern`；font_asset使用Full Poster `assets/modern/fonts/ChillDINGothicVF.ttf`及真实SHA256。
- `wild-luxury`: `full-poster-wild-luxury` / `rooms-wild-luxury` / `package-wild-luxury-family` / `notice-wild-luxury`

同时冻结 `font_asset + font_sha256`：默认主题使用当前登记的`assets/tongdui-header/HYRuiYiSong.ttf`，价格摘要另用FliggyFont；东方使用登记的宋体资产，Modern使用寒蝉德黑体。仅声明CSS字体名而未加载真实字形不得通过。

东方 profile 必须在 `.poster` 写 `data-style-variant="oriental"`；野奢 profile 写 `data-style-variant="wild-luxury"`；默认 profile 不写该值。最终浏览器校验读取 computed style，而不是只认 class 名。

`tongdui-manifest.json` 不是 full-poster 合同的替代品，而是其多店编排扩展。以下路径必须与 `asset-plan.json` 精确一致：

| Manifest | Asset plan |
|---|---|
| `source.wireframe` | `source_wireframe` |
| `image_package` | `image_package` |
| `content_contract` | `content_contract` |
| `hero_prompt.prompt` | `hero_prompt_contract.file` |
| `hero_prompt.contract` | `hero_prompt_contract.contract_file` |
| `hero_prompt.report` | `hero_prompt_contract.validation_report` |

`content-contract.json` 继承 full-poster 的 schema 与验证：所有可见文案必须来自用户、PDF/线框或明确允许的规范化；每个 Zone1 section 必须有稳定 id，HTML 用 `data-zone1-section-id` 对账。PDF 输入还必须建立 full-poster 要求的双文本提取、页面渲染与内容验证证据。

`image-package.json` 继承 full-poster 规则：`required_image_paths` 必须全部用于最终 HTML。未采用图片只能在清单阶段明确标为 optional，不能在渲染阶段临时忽略。

## Completion Gate

先创建 manifest、`image-package.json`、`content-contract.json` 与 `asset-plan.json`，再依次运行：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/scripts/tongdui_asset_harness.py preflight \
  --plan /absolute/project/asset-plan.json \
  --manifest /absolute/project/tongdui-manifest.json \
  --images /absolute/project/image-package.json \
  --report /absolute/project/tongdui-preflight-report.json

python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/scripts/tongdui_asset_harness.py freeze \
  --plan /absolute/project/asset-plan.json \
  --manifest /absolute/project/tongdui-manifest.json
```

两步成功后才能写 HTML。最终只有 `visual_qa.status`、`validation.status`、`harness.status` 和 harness report 全部为 `passed` 才能交付。最终 validate 必须带 `--run-validators`，由 full-poster 执行资产、合同、内容与浏览器渲染验证，通兑 adapter 再执行多店语义复核。Validator 通过但未渲染精确 `.poster` 的 790px PNG 不算完成。

Package 的 `asset` 是该通兑套餐唯一结构来源。`asset-plan.json` 中所有 `package-*` entries 必须使用相同 `package_group` 与相同 asset；价房、权益、规则不得引用 standalone shared asset 或其它 Package layout。

浏览器计算规则由 `references/tongdui-render-contract.json` 管理。当前 Layout E 权益渐变登记为 `0-72%` 同一不透明填充、`72-100%` 渐隐、终点 alpha `0`；Zone1 与 Rooms 可见图片框统一检查为相对 poster 左侧 `40px`、宽 `710px`。通兑 harness 必须把 `tongdui-render` 的独立 report 和 exit code 写入最终报告，不能以人工 `visual_qa.status` 代替机器检查。

每个最终 exchange group wrapper 必须标记 manifest id：

```html
<section class="exchange-section" data-exchange-group="group-a">...</section>
```

HTML 中 `data-exchange-group` 的顺序必须与 `render_order` 完全一致。预览文件修改时间必须不早于 HTML，旧预览不能作为本轮视觉 QA 证据。


## 野奢通兑主题合同

`visual_theme.id: wild-luxury` 使用 `full-poster-wild-luxury / rooms-wild-luxury / package-wild-luxury-family / notice-wild-luxury`。font_asset 固定为 Full Poster `assets/wild-luxury/fonts/FliggyFont-Bold.ttf`，font_sha256按真实文件冻结。复用野奢共享theme.css与各原子模块已登记overlay，不能套用默认/东方字体。模块标题由Full Poster提供，不从Package asset复制。Package按全量layout路由，H/N多店从approvedFamilyBranches读取完整家族；不把多店缩成H/N白名单。逐店Zone1加载野奢overlay并标记data-zone1-style，opener默认44px/61px WildFliggy400，保留已批准的36–44px适配；Rooms保持710×76px header、WildRoomJun400，须知24/36 PingFang常规字重。

`TD-WILD-TITLE-026`、`TD-WILD-ROOM-027`、`TD-WILD-ZONE1-028`、`TD-WILD-NOTICE-029`由浏览器校验真实计算样式，harness复核覆盖集合。主题能力回归不等于某张真实海报完整验收；既有source/manifest/freeze/原子gate继续执行。
