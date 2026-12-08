---
name: hotel-poster-tongdui
description: >-
  Load when user wants to generate a **通兑海报** for Chinese hospitality: one
  poster containing multiple hotels, stores, resorts, or room inventories sharing
  package tiers. Triggers include "通兑海报", "通兑套餐", "多店通兑", "多酒店一张海报",
  "多店集合", "2店通兑", "两店通兑", "双店通兑", "三店通兑", "品牌通兑". This skill is a
  `hotel-poster-full-poster` orchestration variant: use the full-poster visual
  system and atomic module assets, but change module grouping/order for
  multi-property exchange.
---

## 首次使用与执行前检查（共享版）

首次在本会话使用本套件时，先简短告知用户：“本套件已做安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。我会先检查本次所需环境、字体和素材，缺失时给出处理方法；成品仍需逐项验收。”同一会话不重复提醒，环境变化或新问题出现时再说明。

在生成前运行共享预检脚本 `../hotel-poster-full-poster/scripts/check_reuse_environment.py`（相对本 SKILL.md 所在目录解析为绝对路径）。读取 PDF 加 `--pdf`，读取 Excel 加 `--xlsx`，浏览器预览或 PNG 导出加 `--render`；每个已选源文件、HTML asset、图片及字体文件用 `--file /absolute/path` 检查。先确定任务实际依赖，不为未使用的功能要求安装环境。

把输出中的 blocked 项用用户能理解的语言说明具体影响和修复方法，暂停受影响步骤；其他独立工作可继续。预检脚本缺失或无法运行时明确说明“预检未完成”，不可视为通过。按本模块规范检查所选系统字体是否可用，不能静默替换字体。非 macOS 平台告知字体与排版待验证。预检 passed 只代表所选环境检查通过，不代表文案、字体效果、视觉或 PNG 已验收；继续执行原有模块及交付检查。提醒不要求用户额外确认才能开展已授权工作。

**权益整体展示（PACKAGE-BENEFIT-OWNERSHIP-021）**：以来源版面为准。原本位于共同权益区域的门店专属、房型专属或带晚数条件的条目，继续在同一个完整权益区域展示，保留原文的门店名称及适用条件；不得仅因出现“专属”、门店名或晚数差异，拆进单店卡、价格列或单独权益块。只有来源在单个SKU内部已明确单列权益时，才按该SKU独立承载。内容中的适用限制不等于版面需要拆分；选版必须先保持来源权益整体性。


**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

# Hotel Poster 通兑海报

## 用户默认偏好（2026-11-11）

后续通兑海报，各门店介绍优先用`overlap-two-plus-three`的2+3图文布局整合公区与酒店／民宿介绍，不再默认拆成两套重复介绍模块。店名、地址仍归opener，来源介绍正文进入2+3文案区，房型跟随所属门店。先评估图包是否有足够且合适的五张照片；素材不足或该结构无法清楚承载来源内容时，沿用实际内容选替代布局并说明原因，不凑图、重复图片或删减必要文案。用户当次指定其它布局时优先。

通兑每个房型默认从候选图中选一张最佳实景照，采用`single`；优先完整床区、空间关系、自然光及可用清晰度。多张候选不再自动触发双图／主图加辅图；保留未选图片及排除理由供追溯，在冻结前将实际使用图包、内容绑定和布局声明统一为一张。此偏好替代2026-10-26“通兑房型全量使用图包”的旧规则，不改变单店默认图数路由。用户当次明确多图时按其要求处理；明确两图而未要求左右并排时使用Rooms默认stack。选图记录必须先反映到实际使用image-package、content-contract及冻结绑定，不能仅删HTML图片或保留过期图数。

2+3逐图展示遵循[主体与裁切复核](../hotel-poster-zone1-narrative/references/two-plus-three-photo-display.md)：保护关键主体，保持已指定的分组与顺序；具体几何适配记录到项目资产计划。以上为通兑默认制作偏好，不新增导出门禁。

单图选定后可用`scripts/prepare_single_room_inventory.py --image-package 候选图包.json --choices 已审查选择.json --output 新使用图包.json`同步实际使用清单。choices以source_group为键，每项为`{"selected":"绝对路径","reviewed":true,"reason":"实际选图理由","crop_review":"取景记录"}`；工具不代替看图、不自动挑第一张、不覆盖候选图包，缺少任何房型选择会报错。将输出绑定到plan.image_package再freeze，由原Harness生成single图数合同；rooms模块的reused_classes按实际单图DOM登记，不含room__pair，ASSET-SOURCE与此一致。

## 交付流程（当前执行入口）

制作阶段：首次从PDF制作或修改海报时，核对有效文案、价格权益、图片及明显溢出，将检查融入制作过程。资产读取、内容合同与制作前冻结仍遵循制作规范。完整规范Harness仅在用户明确要求检查、审查或验收时运行；其真实结果保留为诊断，不是PNG交付门槛。

导出阶段：用户要求“导出PNG”代表认可当前版本。直接调用 `hotel-poster-full-poster/scripts/deliver_poster.cjs HTML绝对路径 新PNG绝对路径 asset-plan绝对路径`，只加载一次页面，等待图片与字体，捕获完整 `.poster`，核对790px宽度、实际高度和本次截图来源。`.delivery.json.deliveryStatus=ready` 即交付。仅资源加载失败、截图失败、空画布、截断或导出期间来源变化等技术问题阻止交付。

导出不重读PDF、不要求内容合同存在、不重新freeze、不重跑文案/版式/Harness验收，也不因旧报告失败、合同过期、旧PDF缺失或模块计数诊断阻断。计划存在时记录本次哈希，缺失时如实记为unavailable，不要求补建才能截图。无需用户额外批准跳过检查。quality/diagnostics未运行时记not-run，不能声称规范已通过。

本节优先于下文保留的旧交付、检查与Harness执行条款；旧条款仍作为制作规范或按需审查参考，不能重新增加导出前置条件。


通兑不是一套新的视觉系统。通兑是 `hotel-poster-full-poster` 的**编排变体**。

**通兑标题行数（2026-11-11）：** 通兑不等于双行标题。Hero按完整名称、实际测宽、照片和用户要求选择单行或多行；`tongdui-two-line`仅为可选视觉变体。明确单行要求优先，详见[通兑属性与标题行数](../hotel-poster-hero/references/title-and-contrast.md#通兑属性与标题行数2026-11-11用户确认)。多店套餐编排保持不变。

核心差异只在：

1. **模块顺序/分组**：Package 共享前置，后面按门店或度假区组展示。
2. **Package 表达**：同一通兑套餐可能有多店、多房型、多价格绑定，需要从 package assets 里选最合适结构。
3. **多店标题**：独立门店标题、同度假区联合 heading、区域通兑 heading 的标题样式可能不同。

除此之外，视觉系统和模块资产都按完整海报处理：

- 视觉、字体、颜色、topbar、Package、zone1、rooms、notice 全部继承 `hotel-poster-full-poster` 和 atomic module skills。
- 本 skill 只决定**共享套餐如何放在前面**，以及**多店/多度假区如何分组展示 zone1 与房型**。
- 不要因为触发了通兑，就回退旧 tongdui asset 的字体、表格、Overlap、Package 规则或自创结构。

---

## 0. 必读与路由

生成通兑海报前必须读：

1. 本 `SKILL.md` 全文。
2. `../hotel-poster-full-poster/SKILL.md` 的 workflow、module gate、Gotchas。
3. 命中的 atomic module skill：
   - hero/topbar: `../hotel-poster-hero/SKILL.md`，AI hero prompt 仍走 `touring-hero`
   - package: `../hotel-poster-package/SKILL.md`
   - zone1: `../hotel-poster-zone1-narrative/SKILL.md`
   - rooms: `../hotel-poster-rooms/SKILL.md`
   - notice: `../hotel-poster-notice/SKILL.md`

还必须读取 `references/content-model.md`，并在输出目录先创建 `tongdui-manifest.json` v1.1、`image-package.json`、`content-contract.json` 与 `asset-plan.json`。Manifest 只负责多店关系和渲染顺序；图片、可见文案和资产合同分别由后三者约束。四者未建立并通过 preflight 时禁止开始写 HTML。

### Zone1 module/section 默认硬映射

通兑 manifest v1.1 必须声明 `zone1_sections[]`，与 `asset-plan.modules` 中所有 `zone1-*` module 按顺序一一对应。每项包含 `module_id / section_id / kind / exchange_group`；`kind` 只允许 `narrative` 或 `visual-support`。最终 HTML 必须渲染唯一、同级、非嵌套的 `data-zone1-section-id` 容器。同一 exchange group 内相邻 Zone1 section 边界间距固定 64px，Zone1 到 Rooms 等模块边界仍为 100px。这是通兑默认门禁，不得通过项目开关关闭。

### 执行优先级

发生冲突时依次服从：用户本轮明确说明 → PDF/线框业务关系与原文 → atomic module Skill → 命中 asset → 视觉适配。图包只能决定图片匹配、裁切和 Zone1 构图，不能用来推断酒店关系、套餐归属或模块数量。

### Asset routing contract

命中 Layout N 时，按 Package 的 [内容适配](../hotel-poster-package/references/layout-n-flow.md) 处理长价格摘要、右列权益逐项居中及规则独立合并；通兑不重写这些逻辑。相同规则可共享不表示权益可共享。东方S1合成时复制资产运行脚本并逐店测量英文，见 Zone1 的 `ZONE1-S1-WORD-FIT-026`；这四项诊断命令与回归入口均在上述参考中，不以通兑标签跳过。

通兑生成时必须先完成 module gate，再写 HTML：

| 模块 | 必须使用 | 允许变化 |
|---|---|---|
| Hero/topbar | `hotel-poster-hero` / `touring-hero` | 多店套餐文案、logo-only/topbar 位置 |
| Package | `hotel-poster-package/assets/*` | 把结构化套餐数据交给 Package Skill，从 A–N / I-destination 全量路由；通兑不能设置 layout 白名单或自造套餐表 |
| 使用规则/权益 | 与当前 Package 完全相同的 `package-*.html` 内置 layout | 可在同源 asset 内删除住宿权益；保留非住宿权益，禁止 standalone/shared asset |
| Zone1 | `hotel-poster-zone1-narrative/assets/*` | 每个门店/组按图数和方向选 Style 5、Overlap、1+2、mosaic 等 |
| Rooms | `hotel-poster-rooms` 规范 | 每个门店/组内跟随 zone1 展示 |
| Notice | `hotel-poster-notice/assets/notice-yuemushan.html` 或 notice skill 规定资产 | 内容字段按 PDF，样式不自造 |

每个模块必须写清：

```html
<!-- DECISION: package = {router-selected-layout} | signal: {price-room binding + benefit scope + container relationship} | cite: hotel-poster-package -->
<!-- ASSET-SOURCE: hotel-poster-package/assets/{selected-package-family}.html -->
```

没有 `ASSET-SOURCE` 的模块不能直接渲染。只写“参考 package skill”但没有具体 asset 文件，也视为没有完成 module gate。

### Fail-closed lifecycle

通兑复用 full-poster 的完整合同、原子 gate、内容溯源、Hero 产物和渲染验证，再通过本 skill 的 adapter 增加 exchange group、共享 Package 与 manifest 校验。生命周期固定为：

```text
manifest/content/image/asset plan → preflight → freeze → HTML → poster-only PNG → validate
```

写 HTML 前先运行 preflight：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/scripts/tongdui_asset_harness.py preflight \
  --plan /absolute/project/asset-plan.json \
  --manifest /absolute/project/tongdui-manifest.json \
  --images /absolute/project/image-package.json \
  --report /absolute/project/tongdui-preflight-report.json
```

通过后才允许 freeze：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/scripts/tongdui_asset_harness.py freeze \
  --plan /absolute/project/asset-plan.json \
  --manifest /absolute/project/tongdui-manifest.json
```

`asset-plan.json` 中 Package 的 price/room、benefits、rules entries 必须使用同一个 `package_group` 和同一个 asset 路径。禁止 `package-shared-benefits-rules.html`、其它 standalone shared asset 或跨 Package layout 借用权益/规则。

`tongdui-manifest.json` 的 wireframe、image package、content contract、Hero prompt/contract/report 必须与 `asset-plan.json` 精确绑定。不得用旧 manifest 搭配新 HTML，也不得用 `ASSET-SOURCE` 注释代替读取和冻结 asset。

### Adapter 职责边界（硬规则）

Tongdui 只负责解析/归并 source SKU、建立套餐组与门店组、冻结权益作用域、决定跨模块顺序并增加通兑校验。Package、Zone1、Rooms、Notice 的内部 layout 必须分别由对应原子 Skill 决定。

- Package 候选源固定为 `hotel-poster-package/assets/layout-registry.json`，必须从 A–N / I-destination 全量路由；禁止 `adapter_layout_allowlist`，禁止看到“通兑/多店”就预先缩小为 H/I/K/N。
- H 不得作为兼容性 fallback。展示 SKU 归并后，若权益与规则均为全组共享、每个展示 SKU 只指向一个库存，且单 SKU 为同库存多价格，必须优先 A；若存在多个展示 tier/SKU 且至少一个 tier 有多价格，必须优先 E。此时 H 不得进入 selected 或并列最高优先级。
- Manifest `package.routing_authority` 固定为 `hotel-poster-package`，`package.candidate_source` 固定指向上述 registry。Tongdui 只能记录原子 Skill 的选择结果，不能覆盖它。
- 门店名可以是 Package E/F 等原子 layout 的 tier/category label；“出现门店”不是 H/I/K/N 的专属信号。
- 所有可见门店 opener 文案必须来自 content contract。禁止自行添加 `EXCHANGE PROPERTY 01/02`、`PROPERTY 01/02`、`STORE 01/02`、`门店信息 01/02` 等工程编号或英文眉题；只有 source contract 明确包含时才允许。用户已批准的通用模板纯数字门店序号01/02/03例外，按下文标题资产执行，不附加工程英文标签。

---

## 1. 和 Full-poster 的核心差别

### Full-poster 标准顺序

单店完整海报：

```text
Hero → Package → 公区/zone1(+zone2) → Rooms → Notice
```

含义：一个酒店/民宿的一套叙事。Package 后介绍同一家店的公区，再统一展示同一家店的房型。

### Tongdui 标准顺序

多店通兑海报：

```text
Hero → Package(共享通兑套餐) → Exchange Group 1(zone1 → rooms) → Exchange Group 2(zone1 → rooms) → ... → Notice
```

含义：Package 只出现一次，因为它卖的是多店共享的通兑套餐；后面的内容按可通兑的店/度假区分组，每组先讲环境/公区/zone1，再展示该组可住房型。

### 结构对比

| 模块 | Full-poster | Tongdui |
|---|---|---|
| Hero | 单店 offer 首屏 | 多店/品牌通兑 offer 首屏 |
| Package | 当前酒店套餐 | 全部门店共享的通兑套餐；仍复用 package assets |
| 公区/zone1 | 一家店一次 | 每个 exchange group 一次；可单店，也可同度假区多店合并 |
| Rooms | 一组房型 | 每个 exchange group 内按门店/房型组展示 |
| Notice | 最后一次 | 最后一次 |

---

## 2. 通兑分组模型

先把线框里的门店拆成 `exchange_groups`，再渲染。不要机械按“酒店名数量”拆 block。

### 分组证据优先级

同度假区联合组必须有明确证据，不能靠品牌名相似、地名相同或地址接近自行推断。

可合并的证据：

- 用户明确说两个或多个酒店同属一个度假区/园区/综合体。
- PDF/线框明确写了共同度假区、共同园区、共同公区叙事，或把多个酒店放在同一个“度假区介绍”下面。
- 门店本身是同一度假区下的子品牌/子楼栋，并共享同一组 zone1、公区或地址体系。

不可合并的信号：

- 只是同品牌、同目的地、同湖区/景区名、同一张通兑套餐。
- 只是地址接近或都在同一个村镇。
- 只是文件夹放在同一个总图包目录。

证据不足时，默认拆成独立门店组：

```text
Hotel A zone1 → Hotel A rooms → Hotel B zone1 → Hotel B rooms
```

### Group 类型

| 类型 | 识别信号 | 展示结构 |
|---|---|---|
| 独立门店组 | 门店地址/zone1/rooms 独立，或没有明确证据证明与其它店共享度假区叙事 | `{酒店名+地址} → zone1 → rooms` |
| 同度假区联合组 | 用户或 PDF 明确说明多个酒店同属一个度假区/园区/综合体，并共同使用度假区叙事 | `{度假区总标题 + 子酒店名行 + 合并地址} → A店 zone1 → B店 zone1 → A店 rooms → B店 rooms` |
| 区域/目的地通兑组 | 线框以区域、目的地、门店列表为主，Package 已经承担门店表格 | Package 用 I/I-destination 等结构；后续仅展示线框明确要求的门店介绍/房型 |

### 多城市紧凑门店专用版式

当且仅当一个通兑项目同时满足“多个城市、每个城市多个门店、门店内容需要压缩展示”时，读取并复用：

`assets/tongdui-multi-city-compact-zone1-room/index.html`

该资产是 **Tongdui adapter 专用资产**，不得复制进通用 Zone1 或 Rooms skill，也不得用于单店完整海报。结构固定为：

```text
城市组（独立背景色）
→ 门店01：门店名+地址+本城市序号 → 外观1 → 内部1+正文 → 房型双图+房型信息
→ 门店02：同结构
→ 下一城市组（更换背景色，门店序号重新从01开始）
```

硬规则：

- 每个城市使用唯一 `data-city` wrapper；同一城市内门店按源顺序编号 `01/02/03...`，进入下一城市后从 `01` 重新开始。
- 城市底色必须彼此可辨，但保持低饱和浅色；颜色由当前海报主题映射，不改变资产 DOM、间距和文字关系。
- 单店顺序锁定为 `酒店外观×1 → 酒店内部×1+正文 → 房型图片×2 → 房型名称+meta`。
- 中间“内部图片+正文”行由正文高度驱动：内部图片最小高度 264px；正文按24px/34px与上下各13px内边距自然撑高，正文超过默认高度时让同排内部图片同步增高并保持 `cover`，不得压缩字号、裁掉文案或让正文溢出。
- 文字角色锁定：城市名 Songti SC Bold 52px；门店名 ChillDINGothic Medium 44px（500）；地址与正文 PingFang SC Light 24px；房型名 ChillDINGothic Medium 28px（500）；房型 meta PingFang SC Light 24px。
- 门店间顶部间距为 72px；外观到内部 16px；内部到房型双图 32px；房型双图内部 gap 16px；双图到房型信息 12px；整个城市容器在最后一家门店的房型信息之后保留 56px 底部间距。
- 资产中的第二城市仅用于展示多城市状态；生成最终海报时按 manifest 静态渲染真实城市与门店，不依赖 demo clone script，不保留示例地址或示例店名。

### 同度假区联合组标题规则

当两个或多个酒店同属一个度假区时，zone1 标题不要拆成两个普通酒店标题。使用联合 heading：

```html
<!-- MERGE-EVIDENCE: user/PDF explicitly says 酒店A and 酒店B belong to 同一度假区 -->
<div class="joint-heading">
  <h3>
    <span>度假区总名</span>
    <span class="heading-sub">（酒店A/酒店B）</span>
  </h3>
  <div class="joint-heading__addr">地址：同区域地址</div>
</div>
```

规范：

- 第一行是度假区/园区总名。
- 第二行括号内同一行展示子酒店名，使用 `/` 分隔；一行放不下时优先缩字号，不随意拆成多个不相关标题。
- 地址可合并为 `地址：浙江平湖新仓镇杉水路2号/7号` 这类形式。
- 后续顺序是：同组内所有 zone1 先展示，再展示同组内所有 rooms。

### 郁园案例固定记忆

郁园三店通兑这类结构必须这样编排：

```text
Hero
→ Package
→ 郁园杉水旅游度假区（郁园·水栈度假酒店/郁园·隐栖庄园）
   → 郁园·水栈度假酒店 zone1
   → 郁园·隐栖庄园 zone1（按 PDF/线框 4 个 section）
   → 郁园·水栈度假酒店 rooms
   → 郁园·隐栖庄园 rooms
→ 郁园乡野度假村
   → 乡野 zone1
   → 乡野 rooms
→ Notice
```

不要把水栈和庄园拆成两个完全独立的大酒店 block；它们属于同一个度假区联合组。

---

## 3. Package 规则

Package 仍走 `hotel-poster-package` 的 layout router 和 assets，不用 tongdui 另造 Package。

### 选择原则

1. 先拆 `price/room` 绑定关系，再选 layout。
   - 展示层强制归并：库存/房型、权益及作用域、规则及作用域、套餐/档位名完全相同，仅价格或晚数不同时，即使 PDF 分成多个 source SKU，也必须合成一个套餐组；manifest 保留全部 `source_sku_ids`、合并 `price_tiers`，并记录 `merge_basis: same_inventory_same_benefits_same_rules` 与每个 source 快照。任一非价格内容不同时不得合并。
   - 不同权益/规则不得因为房型相同而做成共享贯通。最终每个套餐组使用 `data-sku-id`，并让价格、库存、权益、规则按真实作用域闭合。
   - Manifest 必须为每个套餐组冻结 `benefit_items/rule_items`，HTML 逐条标记 `data-benefit-item/data-rule-item`；禁止只校验“节点存在”而不校验归属。相同内容合并需提交每个 source SKU 快照；源文件明确成组需提交 `merge_evidence`。
2. 通兑必须调用 Package Skill 的完整 A–N / I-destination router；任何 layout 都可命中，Tongdui 不得设置候选白名单。
3. Package H 明训别院型必须保持 `房型` 与 `价格` 同一 row：`.pkg-card__row > .pkg-card__room-col + .pkg-card__price-col`。
4. 使用规则/加价规则必须复用当前选中 Package asset 自带的 rules layout；rules-only 也只能在同源 asset 内裁剪权益内容，不能裸排、改成纯白卡或借另一个 Package 的渐变结构。
5. K 门店权益双列不是“多店通兑默认万能结构”。如果一个 block 里会同时塞进门店名、房型清单、价格、权益和规则，信息密度过高时应改选能完整承载这些内容的 H/J/L/N 等 asset；价房、权益和规则仍必须整套同源。
6. Package 选型必须先看阅读路径：用户应先读到“哪个门店/房型对应哪个价格”，还是“门店清单+共享权益”。前者不要强行用 K；K 只适合右列权益贯通且左列不需要承担复杂价格层级的场景。
7. 若找不到合适 package asset，先说明缺口并扩展 package asset/registry；不要在 tongdui HTML 中临时手写一个新 package 结构。
8. 当单个 SKU 同时包含多门店/多房型长清单与长权益清单时，优先检查 `package-N-dense-exchange-split.html`：卡外价格摘要，卡内左门店房型、右权益贯通；不要继续用 H 把长权益纵向堆在房型价格 row 下方。

### Package 权益渐变合同

- 先读取所选 Package asset 对应的原始 SVG/设计证据；不要凭观感重写 stop。
- `package-E-shanxuepan.html` 权益背景固定为：前 `72%` 同一不透明浅色填充，后 `28%` 线性渐隐，`100%` alpha 为 `0`，透明后露出 `.poster` 的 `posterGround`。
- 主题适配只改起始浅色及透明终点的 RGB；不得改变 `72/100` stop、不得把透明终点改成实色、不得用多段近似色伪造同一渐隐。
- 其它 Package asset 只有登记进 `references/tongdui-render-contract.json.package_gradient_assets` 后才启用精确比例检查；不要把 Layout E 的比例套给全部布局。

### 权益中的「住」不展示

通兑海报里，权益区默认**删除/不展示 `[住] / 【住】 / 住： / 入住权益` 这类住宿权益**，因为住宿已经由 Package 的房型/价格行和后续 rooms block 表达。

处理规则：

- 若权益类别是住宿、入住、房型、住几晚、赠欢迎果盘随入住等，默认不放入 Package benefits。
- 保留 `[食] / [享] / [游] / [娱] / [礼]` 等非住宿权益，并按 package skill 合并同类。
- 若 PDF 把“入住权益”其实写成非住宿游玩权益标题，也不要显示标题里的“入住权益”；只保留其下非住宿条目，去掉序号。
- 不要为了“文案 100% 保留”重复展示住宿。这里属于通兑信息去重规则。

---

## 4. Zone1 规则

Zone1 完全复用 `hotel-poster-zone1-narrative`。

硬规则：

- 先看线框叙事段数，再匹配图包；不要用图片文件夹数反推 section 数。
- opener（酒店名、地址、联合 heading）不算 narrative section。
- 1 竖 + 1 横时，只能在 Style 5 Group 与 Overlap 中二选一；两者都必须是嵌入式，不允许错套普通 1+2 或松散上图下文。
- Overlap 使用 `zone1-overlap-section.html` 的 2026-07-09 用户确认版：文段顶部距主图底边 18px，右图底部与文段底部同基线，短文段时右图上移并增加覆盖主图面积。
- Overlap 不是强制答案。若右侧/上层图片会覆盖建筑主体、室内核心区域、招牌、人物/活动主体等重要内容，必须改用 Style 5 Group、五图拼贴、上1下2等更适合图包的 layout。
- 每个 zone1 section 都按该 section 的真实图包数量、横竖方向、主体位置独立选 layout；不要因为上一段用了 overlap 或 1+2，就连续机械套同一种排法。
- 所有 zone1 文段如果 PDF 带序号，渲染时删除序号。
- 不给公区额外加“门店介绍 / 酒店介绍 / zone1”这类工程标题。

---

## 5. Rooms 规则

Rooms 完全复用 `hotel-poster-rooms`。

硬规则：

- 每个 exchange group 内，rooms 跟随该组 zone1 出现；不要把所有酒店房型统一塞到海报末尾。
- 同度假区联合组中，先展示组内所有 zone1，再按门店展示 rooms。
- 独立门店组中，`房型介绍` 标题下不要再加酒店名子标题；该门店的上下文已经由本组 hotel heading 提供。
- 只有同度假区联合组需要在同一个 rooms 区里同时展示多个酒店房型时，才在 `房型介绍` 下按门店加子组标题；子组标题只写酒店名，不加“房型”二字。
- 房型面积单位强制英文 `m²`：`平方米` / `平米` / `㎡` → `m²`，例如 `110平方米` → `110m²`。
- 房型 meta 不加中英/数字空格：`1张1.8米大床｜110m²`。

---

## 6. Hero / Topbar / Poster Ground

继承 `hotel-poster-full-poster`：

- AI/touring hero 不生成 logo、完整地址或 topbar；HTML 替换 hero 图片时自动叠加 `hotel-poster-hero/assets/hero-topbar-pig-logo.html`，logo 固定为白色小猪民宿标识。
- Hero prompt 必须按 `touring-hero` 落盘 prompt、contract、validation report，并在 manifest 的 `hero_prompt` 中记录三个绝对路径；独立 validator 未通过时记录诊断；涉及最终画面具体错误时修复，不以辅助prompt报告状态代替成品检查。
- 用户说“不要地址 / 只用 logo / logo 在右上角”时，使用 logo-only right 变体，只渲染 logo，不留空地址占位。
- logo 不加阴影、滤镜、描边、半透明底、胶囊底。
- 默认地址必须使用 `PingFang SC Regular 28px/1`、`color:#fff`、`opacity:1`、`text-shadow:none`、`filter:none`；禁止 `rgba`、透明度或阴影弱化地址。
- `posterGround`、hero soft fade 终点、导出 body 背景必须一致。
- Package / rules / cards 内部可用白色或半透明白保证可读性，但页面大底要跟图包气质，不无脑固定白底。

---

### Zone1的2+3优先布局（2026-11-11用户更新）

通兑每店介绍默认优先评估2+3（上方双图叠放＋文案、下方三横图），整合公区与酒店／民宿介绍；该用户更新替代2026-10-26“不作为通兑默认”的旧说明。逐section复核图片、主体与正文是否适配；素材不适配时保留其他候选，不凑图、不为套2+3强裁。详细选择与房型单图偏好见本技能开头“用户默认偏好”。

## 7. 字体与标题

通兑复用 full-poster 的标题结构、字号适配和间距；字体按本节的通兑角色选择，不能直接继承单店宋体。atomic assets 的局部文字角色仍按各自规范执行。

### 逐店 section 与东方样式复核

按每个 `exchange_group` 独立读完整文案；文段数不明确时，结合该店图包 s1/s2 的分组数量、名称、顺序及实际照片辅助判断，依 Full Poster Step 1.5 记录映射，不仅依据文本换行，也不按目录数硬凑。

东方 S1 的图片签名路由（2横或1横3竖，见 Zone1 的 references/oriental-s1-layouts.md）对每家店重新开始，不能全海报只应用一次。S2+ 的图片骨架按各自内容选版，标题与正文继续使用东方主题。每个 opener 逐店执行 `FP-ZONE1-OPENER-009`：店名无完整来源圆括号组时显示 `[]`；已有完整来源圆括号组时不套外层方括号。检查每店的 S1 资产、后续文字主题和 opener 左右装饰，不能用第一家的检查结果代替全部门店。

### 通用模板标题更新（2026-10-26用户确认）

生成 default 通兑时必须读取并复用 [header.html](assets/tongdui-header/header.html)、[header.css](assets/tongdui-header/header.css) 和 [header.js](assets/tongdui-header/header.js)。原始对照为 [reference-store-01.svg](assets/tongdui-header/reference-store-01.svg)，三店样张为 [index.html](assets/tongdui-header/index.html)。复制资产时保留相对字体路径或修正为可加载路径。

- 根容器声明 `data-tongdui-header="ruiyi-numbered"`，在原子CSS之后加载overlay。所有标准模块中文header及每家店Zone1 opener使用HYRuiYiSong；英文副标、正文、地址、房型名及套餐内部价房/权益/规则字体继续按各自角色。Hero独立选版不受此overlay影响。
- 每个真实门店Zone1开头使用一个 `.td-store-header[data-store-id]`，按照最终展示顺序全篇编号01、02、03……，跨exchange group不重置；同一店的后续叙事section不新增编号。联合度假区总标题不占门店编号，各子店在自身Zone1开头编号。
- 标题框710×200px（长地址可自然增高），数字在右上方，沿用SVG的10%透明度、渐变坐标与40.8654%透明终点。第一店保留原始01轮廓；后续由header.js填写数字并生成唯一渐变ID。编号是装饰层，不覆盖店名和地址。
- 此header专用店名46px/60px，顶部90px，左右30px；长名按可用650px实测缩小或语义换行。地址23px/30px，与店名间13px。模块标题仍44px。该用户批准资产优先于旧default opener的44px默认值。
- 冻结计划记录该header资产、字体及哈希，以及字体/编号/几何覆盖来源为本次用户批准。不得把参考SVG中的具体店名和地址当成业务数据。默认主题font_asset使用`assets/tongdui-header/HYRuiYiSong.ttf`；价格摘要仍需单独加载Fliggy字体。
- 此更新针对通兑通用模板；东方、野奢、多城市专用资产保留各自路由，除非用户要求套用本header。

### 酒店 opener 与单店的字体边界

| 场景 | 酒店名称 `.opener__name` | 适用范围 |
|---|---|---|
| 通用通兑（default） | HYRuiYiSong，400（字体文件为汉仪瑞意宋75J，禁止合成加粗） | 每个门店的 opener，不能漏掉第二家及后续门店 |
| 东方通兑（oriental） | Songti SC / STSong / SimSun，700 | 按已选东方主题执行 |
| 单店完整海报 | 宋体，700 | 由 full-poster 管理，不套到通用通兑 |

这里的 opener 是酒店名称，不是 Zone1 叙事文段小标题。Zone1 的 Songti SC Medium 32px 规则只用于叙事小标题。opener 的默认 44px、长名实测降级、语义换行与地址层级继续由 full-poster 管理，字体选择不改变这些结构规则。城市分组 editorial 等明确选定专用资产的门店名角色仍按该资产执行，不把其寒蝉字体推广到普通通兑 opener。


- 通用通兑的标准模块标题统一使用 `HYRuiYiSong` 400；东方通兑的标准模块标题统一覆盖为 `Songti SC/STSong/SimSun` 700。寒蝉德黑体不得用于模块标题。
- `visual_theme` 必须冻结对应 `font_asset + font_sha256`；浏览器必须等待字体加载并验证真实字形可用，禁止仅靠 font-family 字符串或系统回退通过。
- Package 的卡外价格条/价格摘要属于标题角色：通用风格使用 Fliggy Font 900；东方风格固定使用宋体 700（Bold）与 `--oriental-heading:#5d453e`。东方权益类别“住/食/享/游/赠”固定使用 `--oriental-ink:#25150a`，不得与规则 key 的标题棕混用。Package 内部 header、房型、权益与规则仍按所选 atomic asset 的角色字体执行，不随价格条一起替换。
- Package header 字号按 package asset 规范；用户反馈“套餐 header 小”时可在 asset 允许范围内增大，不改结构。
- 固定模块标题统一用 full-poster 结构：中文标题在上，EN 副标在下，例如 `<h2>套餐详情</h2><div class="section-title__en">PACKAGE DETAILS</div>`；不要把 EN 放到中文上方。**Package Layout N 例外：N 不显示任何 Package 模块标题，直接从卡外价格摘要开始。**
- 所有标题默认不换行；长标题缩字号，必要时对子标题单独缩，不用强行拆行。
- 中文 `·` 两侧不加空格，数字/Latin/`｜` 两侧不加空格。

---


### 多个通兑套餐之间的间距（2026-09-22用户确认）

同一张通兑海报包含多个独立套餐组时，相邻套餐默认间距为72px。测量从前一组最后一条使用规则的文字行框底边，到后一组套餐opener（如“两店通兑”）的行框顶边；没有opener时量到价格摘要顶边。此处属于Package内部套餐组间距，不套用跨模块100px，不改变门店介绍、房型或单店套餐间距。用户最新明确要求优先。

总间距包含前组规则容器底部与后组顶部已有的padding/margin，合计72px，避免叠加。优先由后一组承担；如保留同源资产规则区30px底部padding，后组顶部只补42px。实现时记录属性级覆盖，渲染后实测上述行框边界，不以单个CSS值72px代替总间距检查。这是通兑编排默认值，不新增PNG导出门禁。

## 8. 间距

继承 full-poster 的 790px 海报和 710px 内容宽。

| 过渡 | 默认 |
|---|---|
| Hero → Package | 100px |
| Package → 第一组 exchange group | 100px |
| exchange group → 下一组 exchange group | 100px |
| group 内 zone1 sections | 64px |
| group 内最后一个 zone1 → rooms 总标题 | 100px |
| rooms cards | 走 rooms skill |
| 最后一组 → Notice | 100px |
| Notice → 海报底 | 80px |

用 padding 实现跨模块间距，避免 margin collapse。

间距只能由后一个真实视觉入口承担。前一组最后一张房型图、最后一个 Zone1 文段、Package 最后一个规则块均不得再贡献外部 `padding-bottom` / `margin-bottom`。浏览器实测以下可见边界必须各为 `100px`：Package 最后视觉块到第一组标题、组内最后 Zone1 到 Rooms 标题、上一组最后房型图到下一组标题、最后一组最后房型图到 Notice 标题。

所有 exchange group 的 Zone1 布局根、房型主图及双图行必须相对 790px poster 左侧偏移 `40px`、实际宽度 `710px`。不能只锁子图宽度而让外层 article 从 `x=0` 开始；不同 Zone1 asset、Rooms 之间左右边线必须一致。

最终 `tongdui_asset_harness.py validate --run-validators` 必须执行三层检查：

1. canonical full-poster harness：资产哈希、DOM/CSS parity、内容合同；Tongdui 不执行其单店数量/边界 render 断言。
2. `tongdui_render_validator.py`：浏览器计算多组边界、710px 对齐及已登记 Package 渐变合同；东方主题额外强制执行 `TD-ORIENTAL-ROOM-ALIGN-019`、`TD-ORIENTAL-ZONE1-COVERAGE-020`、`TD-ORIENTAL-BENEFIT-ICON-021`。
3. `tongdui-validator.py` 与 atomic module validators：通兑语义、模块内部规则。

缺任一 validator result、任一 exit code 非 `0`、或 harness report 非 `passed`，均使规范诊断未通过；不得标成通过，但不再作为PNG导出门禁。东方主题的 render report 还必须在 `evaluated_rules` 中完整列出上述三条规则；harness 会复核覆盖集合，validator 漏跑规则同样判失败。preflight/render/final 报告必须分别声明对应 `stage`，不得把 preflight passed 当作最终通过。

Tongdui 不得复制或弱化单店原子规则：Package 候选比较与源图真实方向由 canonical full-poster preflight 先检，通兑 harness 只增加多门店归属、共享套餐和分组顺序。`TD-MODULE-GAP-004` 必须在无 Hero 的阶段预览也运行；该阶段只能标记 `non-hero-passed`，不得标记或交付最终 `passed` PNG。

---

## 9. Workflow

1. 解析线框/PDF，得到：
   - hero offer
   - shared package tiers
   - benefits/rules
   - store list
   - each store/resort zone1 sections
   - each store room cards
   - notice
2. 按 `references/content-model.md` 写 `tongdui-manifest.json`，建立 `exchange_groups`：
   - 先明确 `visual_theme` 为完整 `default`、`oriental` 或 `wild-luxury` profile；不得只在 CSS 中临时换字体或混搭 atomic 组件
   - 判断哪些门店是独立组
   - 判断哪些门店同属一个度假区联合组
   - 为每组写明 zone1 顺序和 rooms 顺序
3. 读取图包并生成 `image-package.json`，对账：
   - zone1 section 数以线框为准
   - rooms 数以线框为准
   - `required_image_paths` 中的图片必须全部进入最终 HTML；可选/未采用图片必须在 image package 中明确标为 optional，不能口头“忽略多余图”
   - 缺关键图再问用户
4. 生成 `content-contract.json`，锁定 PDF/线框中的可见标题、Package、权益/规则、每个 zone1 section id/title/body、房型与须知；PDF 输入还必须完成 full-poster 规定的 layout/raw 文本和页面渲染证据。
5. 在 manifest 的 `module_routes` 中完成 full-poster module gate，并创建同目录 `asset-plan.json`：
   - Package 读取命中 asset
   - Package price/room、benefits、rules 使用同一个 `package_group` 与 asset
   - Zone1 读取命中 asset
   - Rooms 读取命中 asset
   - Notice 读取 asset
   - manifest 记录 `asset_plan` 与 `hero_prompt.prompt/contract/report`
6. 写 HTML 前依次运行 `tongdui_asset_harness.py preflight` 和 `freeze`；任一失败时禁止开始渲染。
7. 只按 manifest 的 `render_order` 渲染：
   ```text
   Hero → Package → exchange_groups[] → Notice
   ```
   每个组的最外层必须写 `data-exchange-group="{manifest group id}"`，供 validator 对账。
8. 导出精确 `.poster` 元素的 790px 宽 PNG，不能截 body/fullPage；预览必须晚于 HTML。视觉检查后运行统一 fail-closed harness：
   ```bash
   python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/scripts/tongdui_asset_harness.py validate \
     --plan /absolute/project/asset-plan.json \
     --manifest /absolute/project/tongdui-manifest.json \
     --html /absolute/project/index.html \
     --preview /absolute/project/preview.png \
     --report /absolute/project/tongdui-harness-report.json \
     --run-validators
   ```
   Adapter 会执行 full-poster 的 asset parity、完整合同、内容溯源、原子 validator、poster validator 与浏览器渲染 validator，并额外执行 Hero prompt、通兑 semantic validator 与通兑侧原子模块复核。任何一项非零都使最终 report 失败。
9. 使用共享 `deliver_poster.cjs`，在 `.delivery.json.deliveryStatus=ready` 时交付；上述三份旧报告继续如实保留诊断与视觉复核状态，不再要求全部passed。

---

## 10. Gotchas

### 编排

- ❌ 把通兑当成另一套视觉系统 → 必须继承 full-poster 和 atomic module assets。
- ❌ 机械按酒店名数量拆 block → 先判断是否同度假区/同园区联合组。
- ❌ 仅因同品牌/同地名/同湖区就合并门店 → 没有明确证据时拆成独立门店组。
- ❌ 水栈和庄园拆成两个普通酒店 block → 郁园案例必须用“郁园杉水旅游度假区”联合 heading。
- ❌ 同度假区组里做成 `水栈 zone1 → 水栈 rooms → 庄园 zone1 → 庄园 rooms` → 应先组内 zone1，再组内 rooms。
- ❌ 多店共用一个 rooms section 且不分门店 → 每个组内按门店/房型组清楚展示。
- ❌ 边扫 PDF 边直接写 HTML → 必须先完成 `tongdui-manifest.json`。
- ❌ Validator 通过就算完成 → 还必须完成渲染预览和视觉 QA。
- ❌ 直接 freeze、跳过 preflight → 必须先让 full-poster 合同、图片、内容、PDF 与 Hero 证据全部通过。
- ❌ required 图片未使用却称为“多余图” → required 必须全部使用；不采用的图片只能预先标为 optional。

### Package

- ❌ 没读 package asset 就手写套餐 block → 必须从 `hotel-poster-package/assets/*` 选型。
- ❌ Package 里继续展示 `[住]` / “入住权益” → 通兑默认删除住宿权益，因为 rooms 已展示。
- ❌ 使用规则借 standalone shared asset 或另一个 Package 的 rules → 必须使用当前 Package asset 自带 layout；rules-only 也只能在同源 asset 内裁剪。
- ❌ Package H 房型和价格错位 → 房型与价格必须在同一 row。
- ❌ 因为是通兑就固定 Layout C → 按 package skill 的 price/room 绑定关系选 layout。
- ❌ 多店 package 把门店、房型、价格、权益、规则全塞进一个不匹配的 block → 阅读密度过高时改选 H/J/L/N 等能完整承载的同源 Package asset；卡外权益/规则也只能取自该 asset。

### Zone1

- ❌ 1 竖 + 1 横错套普通 1+2 → 只能 Style 5 Group 或 Overlap。
- ❌ Overlap 回退旧 flex/contain/16px gap → 用 2026-07-09 用户确认版，右图底部与文段底部同基线。
- ❌ 图包不适合 overlap 仍强行 overlap → 如果覆盖重要建筑/室内/人物主体，换 Style 5、mosaic 或其它匹配图包的 asset。
- ❌ 每个 zone1 不看图包，机械套上一段 layout → 逐 section 按图数、方向、主体位置选。
- ❌ zone1 文段保留序号 → 删除序号，保留正文。
- ❌ 给 zone1 加“门店介绍”标题 → 不加工程标题。

### Rooms

**通兑房型图片数量（2026-10-26用户最新修订）：** 撤销此前每房型固定一张大图的偏好。每个房型按用户图包实际数量选版：1张使用single，2张使用pair，3张使用main-plus-pair；用户明确指定其它已支持布局时遵循其指示。使用该房型图包的全部图片，不自行只选主图、不把其他图片标为未选用。4张及以上或不符合当前Rooms方向要求时，按Rooms技能处理，不擅自省图。此规则用于后续制作及用户要求重新排版的项目，不自动改动已交付海报。


- ❌ 房型面积保留 `平方米` / `㎡` → 必须统一 `m²`。
- ❌ 子组标题写成“郁园·隐栖庄园房型” → 如果已有“房型介绍”，子组标题只写酒店名。
- ❌ 独立门店组里在“房型介绍”下再放酒店名 → 只有同度假区联合组同时展示多店房型时才加门店子标题。

### Section Title

- ❌ EN 副标放到中文标题上方或丢失 → full-poster 标准是中文标题在上、EN 副标在下，section title 到内容 48px。

### Hero / Topbar

- ❌ 替换 hero 后忘记 topbar → 必须叠加 HTML topbar。
- ❌ logo 加阴影或底板 → 禁止。
- ❌ 用户要 logo-only right 仍留地址空占位 → 不留。

### 自检清单

- [ ] 输出目录是否有完整且通过校验的 `tongdui-manifest.json`？
- [ ] `image-package.json`、`content-contract.json`、PDF evidence 与 Hero 三件套是否齐全并和 manifest/plan 精确绑定？
- [ ] 是否在写 HTML 前先通过 tongdui preflight，再 freeze？
- [ ] HTML 生成前是否已冻结 `asset-plan.json`，且最终 `tongdui-harness-report.json.status` 为 passed？
- [ ] 每个 module route 是否写明 skill、asset、reason 和 validator？
- [ ] HTML 的 `data-exchange-group` 是否与 manifest 的 group id 和顺序一致？
- [ ] 顺序是 `Hero → Package → exchange_groups → Notice`？
- [ ] Package 是否只出现一次，并表达共享通兑套餐？
- [ ] 是否建立了 `exchange_groups`，而不是机械按酒店数拆？
- [ ] 同度假区联合组标题是否正确？
- [ ] 联合组内是否先 zone1 后 rooms？
- [ ] Package benefits 是否删除住宿/入住类权益？
- [ ] Package 的价房、权益、规则是否全部来自 manifest 指定的同一个 Package asset？是否没有 standalone/shared asset？
- [ ] 1竖+1横是否选 Style 5 或新版 Overlap？
- [ ] 房型面积是否全部 `m²`？
- [ ] topbar 是否符合 full-poster 规则？
- [ ] Hero prompt 的 prompt/contract/report 是否齐全且独立 validator passed？topbar 地址是否为不透明白色 28px/1 且无阴影/滤镜？
- [ ] 标题、间距、颜色、posterGround 是否继承 full-poster？
- [ ] 无发明文案、无多余空格、无 790px overflow？
- [ ] 是否已渲染预览并将视觉 QA 标记为 passed？

---

## 用户确认的可拆分角标（自动复用）

通兑套餐来源明确说明“可拆分”时，自动给适用套餐添加已确认橙色角标。读取 [角标资产与使用规则](assets/package-split-badge/usage.md)，复用其SVG、1.2倍尺寸与卡片右上外悬位置；不占header空间。否定拆分不触发，不从晚数推断权限，具体限制按来源保留。此为用户确认默认偏好，后续用户指示优先。 使用规则中的拆分规则标签与正文保持同字号、同颜色、同字重；默认24px，相对该海报普通正文，字重加重一档、颜色在同色系内加深一档，标签与内容同步强调；不固定色值或字重。详见上述用法文档，规则内容按各项目来源保留。

## 11. References

- Content model: `references/content-model.md`
- Parent orchestrator: `../hotel-poster-full-poster/SKILL.md`
- Hero/topbar: `../hotel-poster-hero/SKILL.md`
- Package: `../hotel-poster-package/SKILL.md`
- Zone1: `../hotel-poster-zone1-narrative/SKILL.md`
- Rooms: `../hotel-poster-rooms/SKILL.md`
- Notice: `../hotel-poster-notice/SKILL.md`
- Multi-city compact Tongdui asset: `assets/tongdui-multi-city-compact-zone1-room/index.html`
- Legacy visual reference only: `assets/tongdui-danzhu-fangche.html`


## 野奢通兑主题合同

`visual_theme.id: wild-luxury` 使用 `full-poster-wild-luxury / rooms-wild-luxury / package-wild-luxury-family / notice-wild-luxury`。font_asset 固定为 Full Poster `assets/wild-luxury/fonts/FliggyFont-Bold.ttf`，font_sha256按真实文件冻结。复用野奢共享theme.css与各原子模块已登记overlay，不能套用默认/东方字体。模块标题由Full Poster提供，不从Package asset复制。Package按全量layout路由，H/N多店从approvedFamilyBranches读取完整家族；不把多店缩成H/N白名单。逐店Zone1加载野奢overlay并标记data-zone1-style，opener默认44px/61px WildFliggy400，保留已批准的36–44px适配；Rooms保持710×76px header、WildRoomJun400，须知24/36 PingFang常规字重。

`TD-WILD-TITLE-026`、`TD-WILD-ROOM-027`、`TD-WILD-ZONE1-028`、`TD-WILD-NOTICE-029`由浏览器校验真实计算样式，harness复核覆盖集合。主题能力回归不等于某张真实海报完整验收；既有source/manifest/freeze/原子gate继续执行。

### 门店末尾分隔线（2026-10-26用户确认）

现代分隔线以[现代规范](../hotel-poster-full-poster/references/modern-style.md)为准：复用三列英文/年份＋710px细线收尾组件，房型末缘到组件顶部80px，线底到下模块80px；购买须知后不加。现代不使用通用圆点线及32px间距。

每个门店完整展示模块末尾（该店房型内容之后）复用[store-end-divider.svg](assets/store-end-divider.svg)。原尺寸731×10px，保持原圆点、线条几何和透明度；圆点fill与线条stroke统一使用currentColor，容器继承当前海报主题标题色（可用--td-header-ink），不固定黑色或#4E4646；相对790px海报水平居中。710px内容容器内使用width:731px、margin-left:-10.5px，上方内容底边到SVG顶边固定32px。每家店均显示，包括最后一家；不是每个Zone1 section或每个房型后都加。后续模块入口间距从分隔线底边计算，沿用既有间距。此用户批准的门店尾部32px留白优先于旧规则中门店末尾不留外部间距的要求。

分隔线主题适配使用内联SVG或等效可继承颜色的SVG组件；不要通过普通img引用后声称currentColor能够继承外部页面颜色。主题变化只改变颜色，731×10px尺寸、圆点位置、透明度和上方32px间距保持。

2+3已正式登记：`overlap-two-plus-three` → [Zone1正式HTML](../hotel-poster-zone1-narrative/assets/zone1-overlap-two-plus-three.html)，目录`S1 2+3`按原子路由命中。图文8px、叠图318×302最小尺寸、三横图710×247与12px间距，以资产为准。文案整理和逐图取景遵循Zone1对应条款。
