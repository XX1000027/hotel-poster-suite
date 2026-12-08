---
name: hotel-poster-package
description: >-
  Load when generating the 套餐详情 module of a Chinese hospitality H5 poster: price/room structure, benefits, and rules.
  Supports layouts A-N, including multi-store and destination exchange variants. Every package asset owns its matching price/room, benefits, and rules layout; never mix in a standalone shared-benefits asset.
  Triggers include "做套餐详情", "排套餐段", "套套餐模板", "做酒店套餐表", "东方套餐", "中式/东方风格套餐", and "野奢套餐". Not for hero, public area, rooms, or notice modules.
---

## 首次使用与执行前检查（共享版）

首次在本会话使用本套件时，先简短告知用户：“本套件已做安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。我会先检查本次所需环境、字体和素材，缺失时给出处理方法；成品仍需逐项验收。”同一会话不重复提醒，环境变化或新问题出现时再说明。

在生成前运行共享预检脚本 `../hotel-poster-full-poster/scripts/check_reuse_environment.py`（相对本 SKILL.md 所在目录解析为绝对路径）。读取 PDF 加 `--pdf`，读取 Excel 加 `--xlsx`，浏览器预览或 PNG 导出加 `--render`；每个已选源文件、HTML asset、图片及字体文件用 `--file /absolute/path` 检查。先确定任务实际依赖，不为未使用的功能要求安装环境。

把输出中的 blocked 项用用户能理解的语言说明具体影响和修复方法，暂停受影响步骤；其他独立工作可继续。预检脚本缺失或无法运行时明确说明“预检未完成”，不可视为通过。按本模块规范检查所选系统字体是否可用，不能静默替换字体。非 macOS 平台告知字体与排版待验证。预检 passed 只代表所选环境检查通过，不代表文案、字体效果、视觉或 PNG 已验收；继续执行原有模块及交付检查。提醒不要求用户额外确认才能开展已授权工作。

**权益整体展示（PACKAGE-BENEFIT-OWNERSHIP-021）**：以来源版面为准。原本位于共同权益区域的门店专属、房型专属或带晚数条件的条目，继续在同一个完整权益区域展示，保留原文的门店名称及适用条件；不得仅因出现“专属”、门店名或晚数差异，拆进单店卡、价格列或单独权益块。只有来源在单个SKU内部已明确单列权益时，才按该SKU独立承载。内容中的适用限制不等于版面需要拆分；选版必须先保持来源权益整体性。


**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**现代风格默认选版：** 现代风格按价房结构选版，不设置C的全局高优先级。单组价房优先紧凑布局（如J）；同一房型的多档价格不自动算多组。多组独立价房且权益共用时再考虑C完整家族（左侧分组价房、右侧共享权益、底部通栏规则），仍须比较左右信息量与容量；归属不兼容或明显失衡时另选。字体、橙红价格等v2视觉规范与layout解耦，各选中家族必须完整复用，禁止跨家族借权益。 详见 references/modern-package-style.md。

**现代风格入口：** 用户要求现代模板、现代套餐/公区/房型/须知时，读取[现代 Frame108 模块调用](../hotel-poster-full-poster/references/modern-style.md)及对应manifest。现代与东方、野奢并列；Zone1、Zone2和房型垫图使用共享独立背景层，避免重复裁切或随正文拉伸。当前只有列明组合已验证，其余按内容路由适配；套餐保持同一完整family。

# Hotel Poster 套餐详情

首次交付与修改后执行[逐模块reference对照](../hotel-poster-full-poster/references/final-visual-review.md#逐模块reference对照的执行方式)：查看所选完整family的有效ref和本店实排，核对价房绑定、共享/独立权益归属、规则位置、内容块对齐及容量；不能把换颜色当成换layout，不跨family拼接权益。

**整段先选版（2026-11-05）：** 先比较一个完整family能否承载全部SKU及差异权益，再决定是否分版；不因“有权益/无权益”直接混搭两个layout。见[整体选版与规则作用范围](references/selection-and-copy.md)。C-modern内容块整体居中、块内左对齐，结合全部内容共同选宽度上限，超宽换行；见[现代套餐规范](references/modern-package-style.md)。

生成或修改前读取[套餐分组、选版与括号](references/selection-and-copy.md)：无名称的价房分组也可使用兼容的F；推荐排序不等于唯一合法模板。有效业务文案生成前统一半角()，最终由套餐检查器复核，避免模板重建带回全角括号。

**野奢风格入口：** 用户要求野奢风格时，读取[野奢单店模块调用](../hotel-poster-full-poster/references/wild-luxury-style.md)及其 manifest 中当前模块来源。野奢与东方并列，按模块调用；Package 先按文案选 layout，缺少对应野奢 family 时在实际任务中适配、验证并沉淀，不强行套用 H 示例。参考可调用与已验证资产分开记录。

东方 Package B 必须保留完整 family asset 的填充关系；`.oriental-benefit__content` 内同类别权益项目保持 `gap:12px`，内容增加时扩展 carrier，不压缩项目间距。

**PACKAGE-B-ASSET-FILL-029 · 填充不是画布底色：** 东方 B 三行固定保留浅／深／浅关系（默认 `#f5f1ed / #e9e1dc / #f5f1ed`）；权益区保留 `180deg`、`#f4efea 0% → 同 RGB 透明 100%` 渐变。行填充变量在 `.oriental-package` 内声明，提取 asset 时连同局部变量一起复用，不能只复制 `background:var(...)` 再继承海报的 `--oriental-paper`。全局换主题不等于授权把 block 变成画布同色或删除渐变；改色须逐个 selector/background 在 asset plan 写明原因，并在最终主题合成后检查实际填充。回归必须覆盖真实 asset 嵌入主题、遗漏局部变量、行底色被覆盖、权益渐变丢失或透明终点丢失。


**Package B 价格短语语义：** 晚数、价格数字、单位必须分别使用 `.oriental-price__stay`、`.oriental-price__number`、`.oriental-price__unit`。出现 `2晚 1798元起` 等结构时，禁止把晚数写成无 class 的裸 `<span>`。东方 B 中 stay 与 unit 固定为 PingFang SC 30px/1、300，价格数字固定为 Sky Heart 40px/.9；三者共同位于 `.oriental-price` 并保持 8px gap。

**机器门禁：** 生成或修改本模块前读取 `references/gate-contract.json`。Harness 会从命中的 asset 路径自动发现并冻结该 contract。新增任何“必须/禁止”硬规则时，必须同步增加唯一 rule id、机器 checker、可执行 assert（如适用）和负例回归；缺一项则本 Skill 未完成。

海报中段（hero 之后、公区之前 OR 公区之后）。结构：**价格/房型表格 + 共享权益 + 使用规则**。

**术语边界：** 本 skill 中“权益模块”默认指 **权益内容 + 使用规则** 的完整组合；asset 不能只示范食/享项而丢掉使用日期、加价规则等 policy。

**Package 三类状态完整性（强制）：** 每个 `data-package-group` 都必须确认 `price-room / benefits / rules` 三类信息。`price-room` 是始终存在的“销售关系根”，内部允许按 `区域/门店/套餐组 → 房型 → 价格` 组织；门店是实体或分组维度，不是第四个 role，也不属于房型。权益和规则分别声明 `data-benefits-state`、`data-rules-state`：来源有内容用 `present` 并渲染对应 role；来源明确写“无”用 `explicit-none`，可以不输出空白可见区块。缺字段、解析不到或未知状态一律视为 `unresolved` 并阻断。权益和规则可整组共享，也可按门店、套餐组、价格或房型绑定；不得补造门店、权益或规则。

**规则正文中的门店实体（通用）：** 当使用日期、加价规则、预约规则等正文按不同门店分别说明时，逐字保留来源中的门店名称，并用 `<span class="pkg-rule-hotel" data-rule-entity="hotel">原门店名</span>` 标记。`.pkg-rule-hotel` 至少 `font-weight:600`，颜色与规则 key 共同引用 `var(--pkg-rule-key-color)`；不得只加粗不统一颜色，也不得为了形成分店结构补造 PDF/线框中不存在的门店名。普通风格把该 token 映射到当前 package heading 色，东方风格映射到 `--oriental-heading`。

**模块边界（2026-06-29）：`套餐详情` 标题不属于 package 结构本身。**
- package skill 只负责 `price/room + benefits + rules` 的内部结构。
- `套餐详情` 这个模块标题，以及标题字号/上下间距/是否出现，归 `hotel-poster-full-poster` 统一编排。
- 当前 `assets/package-*.html` 中若自带 `套餐详情` 标题，只把它视为**独立 demo shell**，方便单独预览；拼完整海报时必须优先复用其中的 **content core**，不要把 asset 里的标题直接当成结构一部分硬带进去。
- 东方 Package 根只声明 `data-package-style="oriental"`；完整海报的全局 `data-style-variant="oriental"` 只归 Full Poster 的 `.poster` 根节点管理。

**核心原则（2026-06-22）：Layout 不按视觉变体分类。** A-N / I-destination 只表示**文案结构 + 信息承载方式**，不表示最终海报的字体、颜色、品牌气质。渲染时字体和颜色必须由所属完整海报风格统一决定；asset 里的品牌色、字体、米色/蓝色/黑色等只作参考。可以借鉴 layout 的设计手法（如渐变色块、描边卡、圆括号 tag、capsule 表头、zebra 行、左右双列结构），但不能把原 asset 的视觉风格当作分类依据。 颜色映射保留填充层级与渐变手法；东方 B 的具体填充及变量作用域按 `PACKAGE-B-ASSET-FILL-029` 执行。

**东方风格覆盖（用户说“东方套餐 / 中式东方风格套餐”时强制读取）：** 读取 `assets/oriental/manifest.json` 与 `references/oriental-package-style.md`。先按数据关系选择 A–N layout，再由 `registered_family_asset()` 解析其已注册的完整东方 family；不得把东方误当成 Layout B 的同义词。当前通过的 5 个完整家族为 `A / B / E / L / N`，对应 `assets/oriental/package-{layout}-oriental.html`；命中其中任一 layout 时必须直接读取其完整东方变体，不再从另一 layout 近似迁移。其他 layout 尚未注册完整东方 family 时停止生成，先新增、验证并注册完整 asset；共享 components 仅作制作新 asset 的素材，不是“基础 asset + components”的交付 fallback。制作新变体须保留本家族 price/room、benefits、rules DOM 与信息关系，只覆盖东方规范锁定的 header 轮廓、价房主体非价格字体、权益类别字体与 icon、规则标题字体；权益正文和规则正文继续使用 PingFang。除 Layout N 明示例外外，每个可见权益类别 tag 必须内含且仅含一个匹配类别的 `data-benefit-icon` 语义图标；通兑渲染由 `TD-ORIENTAL-BENEFIT-ICON-021` fail-closed。禁止将任一东方资产的权益片段作为 standalone asset 拼入别的家族。

Layout N 东方覆盖中，卡外价格摘要是标题角色，使用 `Songti SC/STSong/serif` 与东方 heading 色；不得继承 Sky Heart。header 汉字 copy 与其他东方 Package family 一致使用 PingFang SC 26px/1、500；header 中的价格数字仍使用 Sky Heart。门店名保留 Sky Heart，只有具体房型清单使用 PingFang。权益类别与规则 key 保留 Sky Heart，权益正文与规则正文使用 PingFang。N 的右侧权益列空间有限，权益类别只显示文字，不添加东方 icon；该例外只适用于 N，A/B 等已登记东方家族仍保留 icon。价房 body 必须有 `2px solid var(--oriental-ink)` 左、右、下外描边，左右列内部使用同规格竖描边；异形 header 后方不得残留矩形底色。权益与规则不增加外描边，规则区背景为透明，不使用默认 Layout N 渐变填充。所有墨色、标题色和纸色必须引用当前完整海报的东方 theme tokens，不在 N 内另建色板。标准 790px 画布保持 30px 边距和 730px card；窄画布使用有上下限的自适应边距与字号，但双列保持 370:360 比例，不改成上下堆叠。

东方完整海报的 Package 大标题还必须执行 full-poster `FP-ORIENTAL-TITLE-ACCENT-020/021/022`，通过共享 Theme 显示 `[套餐详情]` 并复用 canonical `.oriental-title-accent`；Layout N 标题为 `none`，不渲染括号或色块。

完整海报中把东方状态写入并冻结在 `asset-plan.json.preflight.package_style`，不得只依赖提示词或最终 HTML 自报风格。所有 layout 使用 `data-oriental-role` 语义角色接受同一门禁，禁止写 Layout B 专属 class 才能通过的校验。

**Section 粒度原则（2026-06-22）：样例数量不是使用门槛。** 每个 layout 都由可独立复用的 section/card/block/row 组成，按线框实际内容渲染 **1-N 个**。asset 里出现 3 个 tier、4 个 card、多个区域，只是样例容量，不代表线框必须有对应数量才能使用该 layout。A/L/M 可重复多张单价共享卡，B 可按实际价格房型生成任意行，C/K 可生成 1-N 个双列 section，D/H 可生成 1-N 个 block/card，E/F 可生成 1-N 个 tier section，I/I-destination 可生成 1-N 个区域/门店行，J 可生成 1-N 个短卡。同一套餐模块里也可以按不同套餐组/section 交替使用不同 layout 结构，只要价格-房型-权益关系清晰且 DECISION LOG 写明。

**权益输出原则（2026-06-22，2026-08-31 收紧）：权益不依附于某个价格/房型 layout。** Layout 先解决价格/房型/门店/区域等主体结构；权益和规则按线框中的**作用范围**单独判断。状态为 `present` 时，选择 J、I 或其他只承担价房主体的 section 也必须使用同一 family 自带的卡外、右侧、表格或 per-card carrier。状态为 `explicit-none` 时可省略空白可见区块；来源未提供该类信息时在生成前阻断，不得靠省略 role 掩盖漏解析。

**Asset fidelity hard gate（2026-07-09）：命中 asset 后先复刻结构，再适配内容。**
- 渲染前必须打开命中的 `assets/package-*.html`，复制其核心 DOM/CSS 骨架；先替换文案和主题色，再做数量/高度适配。
- `ASSET-SOURCE` 里的 `reused:` 必须列出真实保留的核心 class。只写“参考 H / 参考权益”但 DOM/CSS 是新写的，视为未使用 asset。
- 价格、房型、权益、规则必须来自**同一个已选 package asset** 的对应片段；禁止跨 package asset 混搭权益，也禁止用 standalone shared asset 覆盖所选 package 的权益结构。
- 适配只允许改数量、主题色、字号阶梯、文案和必要高度；不得改变核心信息关系。例如选中 B 就必须同时使用 B 的 `combined-block/benefits/rules`，选中 J 就使用 J asset 自带的卡外权益结构。

### 独立 Package demo 的冻结与验证（强制）

独立生成 Package HTML 时，不得直接从一个“看起来能用”的 layout 开始写。先建立 `package-demo-plan.json`（schema：`references/package-demo-plan.schema.json`），再按以下顺序执行：

1. 用 `package-source-facts-v2` 冻结 PDF 中价格、房型、权益、规则的绑定关系。
   - `rules.scope != none` 时必须逐条写入 `rules.items`，或按价格/套餐组/房型组写入 `rules.bindings`；每条包含源文 `label + evidence_quote`。最终验证会检查这些规则既存在于 PDF 的使用政策区，也实际出现在 HTML 中，防止“没有乱写但漏写”。
2. 由 `package_route_model.py` 生成完整小候选池和固定排序；不得停在第一个兼容 layout，也不得人工删减候选。
3. 打开并比较候选池中每一份准确的 `assets/package-*.html`，由同一 v2 模型生成统一的 `candidate_assessment:[{layout,reason}]` 列表；每条理由必须说明该 asset 如何承载来源关系以及排序原因，Full Poster 直接复用。`ranked_candidates[0]` 是默认推荐；只有 `selection_override` 记录兼容候选、授权来源、具体原因与原话时，才可正式改选非第一候选。assessment 不生成 `status` 或 `priority`。
   - `package-demo-plan.json.style_variant` 明确写 `default` 或 `oriental`。结构候选仍比较对应基础 layout；选定 layout 后，`package_route_model.registered_family_asset()` 必须从 `layout-registry.json.approvedFamilyAssets` 解析同 layout 的完整东方 family。未注册 layout 立即停止生成：先用共享 components 作为制作素材新增完整东方 asset，验证并注册后才能使用；禁止把“基础 asset + components”当作可交付 fallback。
4. **HTML 尚不存在时**运行 `python3 scripts/package_demo_harness.py freeze --plan /absolute/project/package-demo-plan.json`。
5. 只用 selected asset 的完整 family 写 HTML。`ASSET-SOURCE` 只是溯源证据，不能替代核心 DOM/CSS；价房、权益、规则仍必须来自同一 asset。
   - 所有完整 family 的 freeze 清单必须由所选 asset 自身的 `data-package-role` 根节点自动提取，覆盖完整 role 子树，并冻结关键父节点直接包含哪些子结构；不得只检查 class 名是否出现，也不得复用 layout 级人工 class 清单。内容数量可以增减，但关键父子关系不能拆散。只冻结当前来源状态为 `present` 的 role subtree，`explicit-none` 不要求不存在的空区块。旧 `I-region` 缺 benefits/rules、旧 `K` 缺 rules；当来源要求这些内容时必须 fail closed，补成完整 family 后才能重新通过。
6. 完成后运行 `python3 scripts/package_demo_harness.py validate --plan /absolute/project/package-demo-plan.json --html /absolute/project/index.html --report /absolute/project/package-demo-harness-report.json`。
7. report 不是 `passed` 就不得交付 demo。

所有可见业务文案必须可回溯到源 PDF 原文。仅固定结构标签（如 `套餐详情/价格/房型/[住]/[食]/[享]`）可以由 layout 提供；酒店简称、套餐摘要、房型总结、权益总结、规则摘要均不得自行生成。房型在权益区表达时，`[住]` 后只能逐字列出源 PDF 的房型名称；不得改成“六房型任选”“指定房型任选”等总结句。`package_demo_harness.py validate` 会逐段将最终可见文案与源 PDF 文本对照，找不到原文即 fail closed。

**渐变结构与主题色分开维护：** 所选asset负责渐变方向、色阶位置、透明度、载体与内部留白；项目主题负责颜色token。已经确认的主题色不会因“恢复asset样式”回退到示例配色。Layout L价格卡沿用56deg与0%/100%色阶，颜色来自`--p10-slab-start/end`；权益区保留白色35.99%到白色12%透明度101.72%的渐变。检查最终computed背景，避免后续CSS覆盖渐变或透明端下方另铺不透明白底。

主题映射只允许 `color/background/background-color/border-color/box-shadow`；几何、布局、字体、字号、行高、间距、换行、圆角与信息关系默认受保护。确需改变受保护属性时，必须在 `property_overrides` 逐属性记录 `selector/property/reason/source/quote`，其中 `source` 固定为 `user-current-turn`、`quote` 保存用户当轮原话；不能用笼统的“适配内容”放行。

---

## § 0. Layout 路由（按价格-房型-权益数据结构选）

| 数据特征 | 选 Layout |
|---|---|
| **只有房型/套餐标题 + 1-N 个价格**，该 section 本身不承载权益/规则，整体很短；若线框另有共享权益/规则，则在 J 后另起权益/规则块 | **J 短价格卡** |
| **N 个价格 ↔ 同一组房型**，1 套共享权益（如 2天1晚798 / 3天2晚1498，房型都是 苔痕绿/水天色 任选）| **A 单行卡** |
| **1 个价格 ↔ 1 组较长房型清单**，房型需多行展开，价格要独立色块突出；权益/规则共享下挂 | **L 左价右房型卡** |
| **N 个价格 ↔ 同一组房型**，该组权益与价格同 card 并列展示：header=房型组，body 左价右益 | **M 左价右益同卡** |
| **N 个价格 ↔ 各自不同房型**，1 套共享权益（如 2天1晚→田园景观，3天2晚→庭院榻榻米）| **B 多行表** |
| **多房型，每房型有自己的价格档**，权益**所有房型共享**（左房型右权益视觉分工）| **C 双列纵分** |
| **多房型，每房型有自己的价格 + 自己的权益**（每房型完全独立成段，不共享权益）| **D 多 block 堆叠** |
| **1-N 个 tier/section**，每 section 有 N 个价格列（如 2晚/3晚 双价）+ 多房型 list + 共享权益；单 tier 也可用（Figma p6） | **E 山雪畔式** |
| **1-N 个 tier/section**，每 section 有 1-2 价格 + 类别｜房型 list（多类别可叠）+ 共享权益 + 规则 | **F 望山雪式** |
| **混合绑定单卡**（一组房型对应一价，或一房型对应多价；圆括号 (食)/(享) tag + 集成规则） | **G 从来漫式** |
| **1-N 个独立描边卡**，header 居中显示"套餐A + 价格"或多价格列，body 每行 = 门店 \| 房型；卡外共享权益 + 加价政策；Figma p9 归这里 | **H 黑框卡片式** |
| **门店/套餐名必须进 header**，第二层固定为左房型 + 右价格，每卡可有专属权益，卡组外再接共享规则 | **H-STORE-HEADER 门店标题卡式** |
| **区域通兑三列表**，capsule 圆角表头 + body 内 区域\|门店\|房型 三列，区域 block 高跨所有房型行，门店 block 高跨该店所有房型行 | **I 区域通兑三列表** |
| **目的地通兑三列表**，表头 bar + body 内 门店\|套餐内容\|加价规则 三列，zebra 斑马纹行，权益 grouped by 住/食/享 类别 | **I-destination 目的地通兑** |
| **左侧门店/地址/房型，右侧套餐权益**，多门店但权益不是规则列（Figma p1） | **K 门店权益双列** |
| **单个 SKU 同时包含多门店/多房型长清单 + 长权益清单**，价格摘要在卡外，卡内左门店房型、右权益贯通；多个 SKU 各自闭合 | **N 高密度通兑双列式** |

**关键信号判断（防选错 — 决策流程）：**

1. **先只看价格和房型怎么挂**：是一组房型挂多个价格，还是一组房型挂一个价格，还是多个房型共用一个价格，还是门店/区域在中间做了一层。
2. **再看权益怎么挂**：是整组共享、右侧贯通、每个大 block 自己一套，还是直接做进同一个 card。
3. **最后看承载方式**：是 table、左右双列、独立 block、还是单卡闭合。
   - 单一 package group、单一价格对应多个房型名称时，必须先判为 `one_price_room_list → L`；即使权益 scope 写作 `per_package_group`，也不能先判成 D。权益归属只决定 L 主体之后的权益块，不得把价房中的房型搬入权益区或制造 `[住]`。
4. **section/tier 数量不是门槛**：E/F/H/D 等都可以按线框实际内容渲染 1-N 个 section/card/block。
5. **只在前 3 步还不够时**，再用表格感、双列感、stack 感这些外观特征做最后分流。

### 0.0 自动路由优先级（避免 A/D/E/F 混淆）

当多个 layout 在第一层结构上都“能讲得通”时，不要停在第一个命中项，继续按下面顺序收紧：

1. **先看线框希望用户先读到什么**
   - 先读到 `价格 / 房型` 表头关系：优先 `A/B/C`
   - 先读到 **房型 / 套餐 block 标题**，再看到其下多个售卖档：优先 `D`
   - 先读到 **tier / 类别名**（如山景房型、双人度假套餐）：优先 `E/F`

2. **同一房型 + 多价格档时，不要机械落 A**
   - `同一房型组 + 多价格档 + 共享权益` 只是 `A` 的基础命中条件，不是最后结论
   - 如果线框更像“一个房型/套餐 block 下挂多个售卖档”，或某个价格档旁边还带**紧贴价格的短说明**（如 `（含西式下午茶+宋韵点茶）`），优先改走 `D` 的承载形态
   - 这类情况下，`D` 可以只复用 **header + price bar** 主体，权益继续放共享外挂区；不要求每个 block 都内嵌独立权益

3. **出现档位比较感时，优先 D/E/F，不优先 A**
   - 如果多个价格档之间不只是“晚数不同”，而是带有**套餐内容差异 / 售卖档位差异 / 价格下短说明**，先在 `D/E/F` 里找
   - `A` 更适合“同一房型组 + 普通多价档”的表头表格感，不擅长承载“档位说明”

4. **E 和 F 的分界**
   - 有明确 `tier/类别名 + 多价格列`，且价格列本身是视觉主角：优先 `E`
   - 有明确 `类别｜房型` 文案结构，或需要在 body 中持续看到类别名：优先 `F`

5. **D 和 E/F 的分界**
   - 没有 tier/类别名，只是一个房型或一个套餐 block 下有多个售卖档：优先 `D`
   - 一旦出现稳定的 tier / category 层级，再转 `E/F`

6. **D 和 M 的分界**
   - 如果线框里出现**同一房型组/同一 header 重复出现**，只是不同价格组对应不同权益，优先 `M`：合并成一张 card，下面追加多个 `price+benefits pair block`
   - `D` 只用于不同房型/套餐 block 本身独立、header 不应合并的情况；不要因为每个价格组有自己的权益，就把相同房型组拆成重复 header 的多张 D 卡

**机器可读分类索引：** `assets/layout-registry.json` 只用于路由和约束；HTML asset 是结构与设计手法参考，不是最终视觉依据。先读 registry 判断类别，再读对应 HTML 资产复刻结构细节。

### P0：完整 Package family（强制）

- 每个 `package_group` 只能选择一份完整 family asset；价房、权益、规则不得跨 layout 拼接。
- 东方风格只能使用与所选 layout 同 id 的已登记完整变体。当前 A/B/E/L/N 必须读取并选择匹配的 `assets/oriental/package-{layout}-oriental.html`；其他 layout 若尚未登记，必须停止并先新增完整东方 asset。禁止用基础 layout + 东方 CSS/components 临时交付，也禁止借用另一 layout 的东方权益或 standalone shared-benefits 补齐。
- 完整 family 的复用是“复制完整 DOM/CSS 后替换来源数据”，不是保留类名后重新设计。内容适配只走该 family 已登记的字号阶梯、语义换行点与属性级例外；默认保持 header、行高、列宽、padding、gap、分隔线和填充关系。内容增加时优先让行或 carrier 自然增高，不先缩权益/规则字号或压缩间距。
- `asset-plan.json` 的 Package module 必须声明 `package_family:{layout,variant,provided_roles}`。`provided_roles` 必须恰好覆盖 family 可提供的 `price-room / benefits / rules` 三类能力；最终 HTML 用一个 `data-package-group` root 包裹，声明权益/规则状态，并只对 `present` 内容强制输出对应 `data-package-role`。
- `class` 只负责各 layout 的视觉实现；`data-package-group` / `data-package-role` 是 validator 的统一语义接口。Full-poster 合成最终 `.package-section` 时必须实际输出这些属性，不能只把要求写在计划、注释或说明文字里。最终 Package 每个 group 必须至少包含一个 `price-room`、`benefits`、`rules` role，所有 role 必须位于对应 group 内；缺失、未知、游离或重复 group 一律 fail closed。生成后必须运行 `scripts/validate_package_html.py`，并执行删除 group/逐项删除 role 的反向回归，确认均被拒绝。
- 内容合同必须明确给出权益与规则的来源状态；有内容则逐字渲染并输出 role，来源明确为“无”则记录 `explicit-none` 且可省略空 carrier。缺字段或解析不到时 fail closed，不得把 `unresolved` 冒充 `explicit-none`，也不得编造文案。
- P1 路由只输入 `source_facts_v2`：逐 package group 冻结价格节点、房型组节点及 `price_refs`，并分别声明 benefits/rules scope 与 tier/category/store/region/destination grouping。`source_facts`、`price_room_binding`、`benefit_scope`、`container_relationship` 均已退役，新冻结出现即失败。
- P1 freeze 自动生成 `relation_signature`、`ranked_candidates`、`candidate_assessment` 与 `selected_layout`。无覆盖时 `selected_layout=ranked_candidates[0]`；改选必须通过 `selection_override:{selected_layout,source,reason,quote}`，且目标仍在候选池内。最终选择必须与 family layout 相同，不得手抄或维护第二份路由结果。
- P1 `references/package-source-facts-v2.schema.json` 是唯一事实模型，候选池由 `scripts/package_route_model.py` 读取 `references/layout-capability-registry-v2.json` 推导；Package layout 首先按价房、权益、规则关系选择，不按 SKU 数量选择。
- 东方 `minimum_role_counts` 不允许人工写死为 1。Harness 从最终选中的完整东方 Package family asset 派生不可重复的结构角色；`benefit-tag / benefit-body` 数量必须来自同一作用范围归并后的来源类别数，`rule-key / rule-body` 数量必须来自把无标题补充条款并回上一规则后的具名规则数。Asset 示例里重复了几块权益或规则只展示 DOM/CSS 写法，不得成为成品内容数量下限。最终 HTML 各角色不得少于冻结基线；`expected_role_counts` 已退役，新冻结不得写入。
- P1 权益归属必须允许混合表达：`benefits.shared_items` 保存所有套餐共同享有的权益，`benefits.bindings` 以 `per_price / per_package_group / per_room_group` 绑定专属权益。PDF 同时存在共同权益和某个 SKU 专享权益时使用 `scope:mixed`，不得压成单一 `shared_all`。独立 route validator 必须重新定位 PDF 的 SKU 区域与共同权益区域，确认每条 `evidence_quote` 出现在正确归属区域；“引用句在 PDF 某处存在”不足以通过。
- P1 独立 route validator 还必须从 PDF SKU block 重新提取价格数字、晚数和房型名称，并与每个 package group 的价格节点、房型节点及 `price_refs` 对照。它校验 freeze 已自动生成的路由快照，不接受手填排序、选择或旧分类字段。
- P1 route validator 的复放是“选择边界门禁”，不是每次导出门禁。首次选择或更换 Package family asset 时，给对应 module 写 `package_route.replay_required:true` 并在 `plan.validators` 启用 `package-route`；仅改主题色、文案排版或重新导出且选中 asset 未变时写/保留 `replay_required:false`，Harness 记录 `skipped-unchanged`，不得强制重读 PDF。任何真正的 asset 变更都必须重新置为 `true`。
- P1 有 `per_price` 权益时，最终 HTML 必须在对应 pair/block 根节点声明 `data-benefit-binding-id` 与 `data-price-refs`，并在同一绑定块内渲染该权益文案。选择 M 但把专享权益挂到错误价格、挂到所有价格或只在别处出现，均视为失败。
- P1 不全量浏览 A–N HTML。Harness 先用 registry 与 `source_facts_v2` 得到小候选池，再自动打开候选 layout 对应的全部基础 family asset 并冻结 hash；`candidate_assets_read` 是执行证据，不是 Agent 自报字段。`eligible_layouts`、`recommended_layout`、assessment `status/priority` 已停用并直接拒绝。Full Poster 在 freeze 时调用同一模型。
- 无 tier/category、每个 SKU 只有一个房型组且至少一个 SKU 有多个价格时，`title + 1-N prices`、双列表格和独立 block 三种承载均需进入结构候选池，即 `J/A/D`；再按源图阅读顺序与视觉容器关系排序。J 不限制“一组只能有一个价格”。
- P2 所有 `data-package-role` 在浏览器渲染后不得产生水平/垂直溢出。长文案只能使用 family 已声明的字号降级或换行策略，禁止临时缩整个模块、扩大容器或遮切文字。
- P2 每个 `data-package-group` 内，分别承载 `price-room`、`benefits`、`rules` 的顶层可见 carrier 在浏览器最终布局中必须共享左右边界与宽度（误差不超过 1px）；若多个 role 本来位于同一 carrier，只测量一次。禁止只凭 CSS 声明推断同宽，最终由 `PACKAGE-CARRIER-WIDTH-ALIGNMENT-027` 读取 `getBoundingClientRect()` fail closed。

**常见 bias：** 看到 "多房型" 就默认 B → 实际可能是 A/L/G/C/D。先看房型-价格绑定关系，再用权益归属决定同一绑定关系下的具体 layout。

### 0.1 三维分类法（先分类，再选具体 Layout）

不要直接从 A-N 里凭直觉选一个。先把线框放进下面 3 个维度，再落到具体 layout。

| 维度 | 问题 | 可能值 | 直接影响 |
|---|---|---|---|
| 房型-价格绑定 | 先不要看权益，只看房型和价格怎么挂 | `只有标题和价格` / `一组房型多个价格` / `一组房型一个价格` / `一组房型多个价格+独立 block` / `多个房型一个价格` / `类别/tier 下再挂价格` / `混合型` / `门店/区域/通兑型` | 决定先在 `J/A/B-C/D/L/E-F/G/H-I-K` 里选哪一支 |
| 权益归属 | 权益挂在谁身上？ | `显式 none` / `整组共享` / `每 card 共享` / `每房型独立` / `右列贯通` / `表格列内容` | 决定 none-state carrier / `combined-block` / 卡外权益 / 右侧权益列 / per-block 权益 / 表格列 |
| 承载关系 | 价格、权益、规则是在同一个块里吗？ | `price 独立 block` / `price+benefits 同卡` / `price+benefits+rules 同卡` / `price 卡外接权益规则` | 决定 divider 策略、间距策略、是否需要统一承载背景 |

**判断顺序（强制）**

1. 先看 **房型-价格绑定**：是一组房型多个价格，一组房型一个价格，一组房型多个价格但每组独立成块，还是多个房型共用一个价格，还是类别/tier/门店在中间做了一层。
2. 再看 **权益归属**：共享下挂、右列贯通、每个 block 独立，还是来源明确的 `none`；字段缺失不是 `none`。
3. 最后看 **承载关系**：同卡闭合、独立 block、还是左右分列。

只要这三个维度先判清，layout 基本不会选歪。

### 0.2 一级分类与落位规律

| 一级类 | 布局 | 规律 |
|---|---|---|
| `只有标题和价格` | `J` | 只表达套餐名/房型名 + 1-N 个价格；权益/规则如存在，一律外挂 |
| `一组房型多个价格` | `A` | 同一组房型不变，下面挂多个价格档；权益通常共享下挂 |
| `一组房型一个价格` | `B/C` | 一行或一块里先看到一组房型，再看到它对应的一个价格；B 是共享权益下挂，C 是右侧共享权益列 |
| `一组房型多个价格 + 房型/套餐 block 承载` | `D` | 价格关系接近 A，但线框更像“房型/套餐标题在上，多个售卖档在下”；可配独立权益，也可只复用 header+price 主体后外挂共享权益。若同一房型组/header 重复出现，只是不同价格组挂不同权益，则转 `M` 合并 |
| `多个房型一个价格` | `L` | 一个共享价格档对应右侧长房型清单；不加表头，不做普通表格 |
| `一组房型多个价格 + 左价右益同卡` | `M` | 房型组在 header；左侧纵向价格档，右侧是该组权益；价格与权益在同一卡片内并列，用分隔线区分区域；同一房型组重复出现且各价格组有不同权益时，也用 M 的多 pair 合并 |
| `类别/tier 下再挂价格` | `E/F` | 先有类别/tier，再在类别下面挂房型和价格 |
| `混合型` | `G` | 同一卡里既可能是一组房型一价，也可能是一房型多价；价格、权益、规则都闭合在 card 内 |
| `门店/区域/通兑型` | `H/I/I-destination/K/N` | 价格房型关系要通过门店、区域、目的地或通兑规则来读；内容高密度且价格适合外置摘要时用 N |

---

## § 1. 各 Layout 详细规格

每个 Layout = 信息结构描述 + 可参考设计手法 + asset path。**字体、颜色、明暗、品牌气质一律由完整海报风格决定**；asset 中的 design token / 默认色 / 默认字体只用于说明层级关系和结构，不作为最终视觉分类依据。可复用的是：列宽、层级、间距、tag 形态、括号、描边、渐变色块位置、zebra 行、capsule 表头等。

### A. 悦慕山式 — 单行卡

asset: `assets/package-A-yuemushan.html`

**形态：** white bg 单卡 + 1px 边框 + **直角 0 圆角**；价格列固定 42% / 房型列固定 58%，表头和正文使用同一分栏比例；价格列内 N 价堆叠；房型列内多房型用 wireframe 原分隔符 (`、` / `/` 等)。

**房型 stack 对齐 ⭐ 2026-05-25**: 当房型列多房型 stack (e.g. `采薇大床房、<br>白露大床房、<br>谷风大床房`), 末行没 trailing 分隔符导致 `text-align:center` 各行中心点偏移 → **必须 `.room-text{display:inline-block; text-align:left}`** 整块居中 + 内部左对齐, 所有行左边线 + 房字对齐。

**Layout A 连续房型清单 · PACKAGE-A-ROOM-FLOW-045：** 同组房型优先同行，宽度不足时在完整名称之间自然换行；每名独立一个`.room-text > span`，使用`display:inline-block;white-space:nowrap`，独立span不等于独占一行。保留来源分隔符并跟随前一项，不在名称或括号限定内部断开。清单整块居中、内部左对齐，保留原42/58列宽及18px左右内边距。行数按实际字体和可用宽度决定，不固定每行数量，不以br或block强制逐名换行。28→26→24px阶梯仅在单个完整名称超出可用宽度时触发，不为把整组房型挤进一行而缩字。通用A和东方A均适用；单名仍超宽时标记待处理，不裁切或省略文字。此规则替代PACKAGE-A-ROOM-ATOMIC-016的逐名block要求，完整名称的原子性继续保留。

Layout A 房型字号遵循 PACKAGE-A-ROOM-FIT-030 的28→26→24px，不使用下述其他价房结构的32px起始阶梯。

东方覆盖不得改写通用价房几何合同：数据单元左右可见内边距各不少于20px，完整房型名先以32px测量；只有测量溢出时才依次使用30px、28px整名降级，禁止直接换行、拆字或把内边距压到20px以下。东方只是字体/色彩/装饰覆盖，不是独立的间距系统。

| 元素 | spec |
|---|---|
| 价格/房型 表头 | `Songti SC Bold 32px` 白 on `{heading}` 暗底 (asset 默认 ChillDINGothic → 替 Songti per § 跨 layout § 字体) |
| 价格 num (798/1498) | `DIN Alternate Bold 40px` `{accent}` (e.g. #c8965a 暖金) |
| 价格 lab (晚/元起) | `PingFang SC Regular 28px` `{heading}` |
| 房型文字 | `PingFang SC Regular 28px` `{heading}` |
| 卡片 | `1px solid rgba(168,146,121,0.5)` 边框 + `#fff` bg + **0 圆角** |
| 联合模块底色 | `linear-gradient(180deg, #fff 35.99%, rgba(255,255,255,0.1) 101.72%)` |
| **规则起头** | **不加** `●` (用户偏好) |

### J. 短价格卡 — room/package title + 1-N prices

asset: `assets/package-J-compact-price.html`

**形态：** 710px 短卡；上方单行房型/套餐标题，下方 1-N 个价格等分列。J card 本身不内嵌权益/规则，但 asset 已附带卡外 `shared-benefit-block`，完整示范权益内容 + 使用规则；来源状态为 `explicit-none` 时标记状态并可省略对应空白区块。Figma p2 / p8 归此类。

| 元素 | spec |
|---|---|
| card | `width:710px` + `border:1px solid {stroke}` + `border-radius:12px` + `overflow:hidden` |
| header | `height:86px` + 纯色 `{heading}` bg + 居中单行标题 |
| title | `Songti SC Bold 32px` 白，`white-space:nowrap`，超长用缩字号优先，不换行 |
| prices row | `min-height:100px` + flex 等分 + `padding-block:16px`；单价格时只有 1 列居中 |
| 价格 lab/unit | `PingFang SC Regular 30px` `{heading}` |
| 价格 num | `DIN Alternate Bold 44px` `{accent}` |
| 多价格区分 | 不加中间隔断线；用 `gap` / padding / 等分留白区分价格档 |

**关键约束：**
- J 的价格列遵循通用价格规范：`lab/num/unit` **组内贴底对齐**，但整组价格在白色 prices row 中仍需**垂直居中**；不要为了贴底把整组价格压向上缘或下缘。
- 推荐：外层 prices row `align-items:center`；内层 `.compact-price{align-items:flex-end}`；lab/unit `line-height:1`，num 用紧 line-height，并允许数字 `translateY(1px)` 微调。
- 多价格列之间禁止加竖线/隔断线，用间距和留白区分。
- 来源明确为无权益/规则时，**不要补造**业务内容；记录 `explicit-none` 并可省略对应空白区块。若来源没有给出状态，生成前阻断。
- 若线框另有共享权益/规则，**不要塞进 J card**，复用 J asset 已附带的卡外 `shared-benefit-block`；权益内容与 `shared-rules` 同属该完整模块。
- p2 型：一组房型 + 2 个价格列；p8 型：单房型 + 单价格，仍用同一个 J。
- 与 A 的区别：A 有"价格/房型"双列表头，J 没有表头，标题就是房型/套餐名。

### L. p10 左价右房型卡 — single shared price + adaptive room list

asset: `assets/package-L-p10-single-price-roomlist.html`

**形态：** 一个横向主体 row，**左侧独立价格块 + 右侧自适应房型清单**。没有 `价格/房型` 表头，没有中线表格感，也不把房型塞进 card header。适用：**只有 1 个共享价格**，但右侧房型很多、文案较长，A 的双列表头显得过重时。Figma `p10` 归此类。共享权益和规则在主体 row 下方独立承载。

| 元素 | spec |
|---|---|
| 主体宽度 | `width:710px;height:155px` 居中，与完整海报其它 710px 内容区同宽；外层整块 `#fff` 白色填充 + 圆角 20；内部用 `202px + 22px + 486px` |
| price slab | `width:202px;height:155px;border-radius:20px;z-index:1`；p10 原型为青色渐变 `#6AFBF6 → #C9FFFD` + 白色渐变描边；最终可换主题色，但几何不能改；外层白底不能盖住 slab |
| price slab 内布局 | **按 p10 绝对几何放置，不用 flex 居中代替**：晚数字 top≈32 居中，价格组 top≈78 且水平居中；两组之间必须留出明显间距 |
| 价格 lab/unit | `PingFang SC Medium 29px/1`；p10 原型色 `#091819`；`元起` 与数字底部贴齐 |
| 价格 num | `DIN Alternate Bold 46px/.86`；p10 原型色 `#091819`；与 `元起` 组成一组居中，底部贴齐 |
| room list 区 | `width:486px;height:155px;display:flex;align-items:center`；右侧和中间 gap 都来自外层整块白色底板；主体是多行房型文案，不加表头、不加边框 |
| room text | `PingFang SC Medium` 自适应阶梯 `28px/42px → 26px/40px → 24px/38px`，正文宽度收在 `464px`；优先满足来源房型名不拆分，并按目标信息密度选择每行完整房型数；运行时标记 `data-room-fit-size="28|26|24"`；p10 原型色 `#091819` |
| 对齐方式 | 右侧房型清单按 p10 文本框 y=31.5、行距≈49 放置，文字左对齐；不要用普通垂直居中造成位置漂移 |
| 权益/规则 | 与 L 主体分离，按同源共享 `combined-block` / `rules` 输出；`combined-block` 固定 `padding:32px 40px 34px` 并保留白→透明渐变；长规则使用 `.rule--stack` 将 key 与 value 垂直排列 |

**关键约束：**
- `L` 只在**单个共享价格**时使用；如果有 2 个以上价格档，优先回到 `A/J/E/F`。
- `L` 的主体**没有表头**，也**没有中间竖线**；它是“价块 + 房型清单”，不是 table。
- 右侧房型很多时，优先保留成一组连续清单；不要为了套 A 强行补出“价格/房型”表头。
- **PACKAGE-L-ROOM-FIT-035（替代 PACKAGE-L-ROOM-FIT-026 的最大填宽策略）：** 以28px为常规上限，字体加载后按28/42→26/40→24/38px逐档测量实际行宽与总高度；在464px文本框及155px容器内，选择保留上下各至少12px留白的最大可容纳字号。短文案不放大到30/32px，不用正字距追求填满。每个完整房型用`[data-room-name]`原子包裹，保留来源标点和有语义的分组；PDF单元格的视觉折行不直接转成`<br>`。禁止拆名、删字或压缩行高。24px仍不满足宽高时标记`needs-review`并调整承载方案，不裁切。
- **房型先测量、再换行：** 同一共享价格下的并列房型，先按28px与实际464px可用宽度测量完整清单；能单行容纳时保持单行，沿用来源或用户指定分隔符，无指定标点时可用顿号“、”并登记为结构标点。放不下时只在完整房型之间换行，再按035字号阶梯检查总高度；不能因为模板或PDF中换了行就强制逐房型换行，也不为塞进一行擅自缩小整块或扩大列宽。来源明确表达不同价格/权益分组时仍保留分组，不能用此规则合并。
- 通用与东方 L 都复用 `assets/package-l-room-fit.js`；组合完整海报时保留完整脚本及房型原子样式，字体加载、文案或宽度变化后重测。仅房型文字使用自适应，价格、710px卡宽和202/22/486px列关系保持不变。旧026的464px/22px来源属性保留作为兼容元数据，32px起步与填宽策略已由035替代。
- 与 `A` 的区别：A 强调双列表头和表格关系；L 强调左侧价格视觉锚点，右侧是房型文本面。
- 与 `J` 的区别：J 上方是标题、下方是价格列；L 是左 price slab、右 room list，同一个横向主体里完成映射。

### M. p11 左价右益同卡 — room group header + side benefits

asset: `assets/package-M-p11-side-benefits.html`

**形态：** 一个完整 card，顶部 header 放**同一组房型名**；header 下方可有 1-N 个 `price+benefits pair block`。每个 pair block 左侧为 1-N 个价格档纵向排列，右侧为与该价格组绑定的权益。适用：**同一组房型多个价格 + 该组权益需要和价格在同一个 card 内并列承载**。Figma `p11` 归此类。

| 元素 | spec |
|---|---|
| card | `width:712px; min-height:424px; border:1px solid {stroke}; border-radius:12px; overflow:hidden`；header 之外的 body/block 填充必须为 `#FFFFFF` |
| header | `height:92px; display:flex; align-items:center; justify-content:center; padding:0 36px; border-bottom:1px solid {inner-stroke}` |
| room group title | `PingFang SC Semibold 36px/1.2`，单行，长标题缩字号，不换行 |
| body wrapper | `display:flex; flex-direction:column; background:#FFFFFF`；可承载 1-N 个 `.pkg-side-card__pair` |
| pair block | `.pkg-side-card__pair{display:grid; grid-template-columns:278px 1fr; min-height:330px; background:#FFFFFF}`；同一卡内多个 pair 之间用 `border-top:1px solid {inner-stroke}` 分区 |
| left price column | `border-right:1px solid {inner-stroke}; display:flex; justify-content:center; align-items:center`；内部加 `.pkg-price-stack{display:flex; flex-direction:column; align-items:flex-start; gap:34px}`，让多价格档按同一左边线对齐 |
| price lab/unit | `PingFang SC Regular 28px/1` |
| price num | `DIN Alternate Bold 43px/.88`，用主题 accent 色，数字与两侧文字底部贴齐 |
| right benefits column | `padding:34px 8px 34px 32px; display:flex; flex-direction:column; gap:28px`，优先收右侧 padding 释放文本宽度，避免中短权益句在仍有视觉空白时提前换行 |
| benefit tag | `PingFang SC Semibold 26px/1`，单字或短类别，如 `食` / `享` |
| benefit items | `PingFang SC Regular 26px/1.35`，纵向排列 |
| benefit paren | 同色同字号，字重粗一档 |

**关键约束：**
- `M` 的 body 内有**纵向分隔线**，因为价格区和权益区在同一个 card 内，需要做区域划分。
- `M` 的 header 之外主体区必须是纯白 `#FFFFFF`；不要沿用 header 色或灰米底。
- 同一房型组下如果出现多个价格组、且权益有差异，优先在同一 card 内追加 `price+benefits pair block`，不要重复一个相同 header 拆成多张卡。
- pair block 是“价格组 + 对应权益”的绑定单位；pair 之间可以有横向 `solid` 分隔线，因为它分的是不同 price-benefits block，不是价格档内部中线。
- pair block 只负责结构绑定，**不负责重写权益文案**；右侧权益必须按 PDF/线框原文完整展示，不主动提炼、合并成“差异权益”，也不补写“仅某价格享”等说明，除非原文已经这样写。
- 左侧价格列的**整组价格**仍在左列中垂直/水平居中，但各价格档必须在组内按同一左边线排列，不能每行按自身宽度分别居中。
- 多个价格档之间**不加中线**，只能用纵向 gap / 留白区分。
- `M` 不含规则区；若线框有使用政策/加价政策，仍在 card 外下挂 rules。
- 与 `D` 的区别：D 是 `header → price bar → benefits` 纵向三层；M 是 `header + 左价右益` 横向 body。
- 与 `C/K` 的区别：C/K 的右侧权益列通常贯通多个左侧房型/门店信息；M 的权益只属于当前 header 房型组 card。
- 与 `G` 的区别：G 是 price/benefits/rules 全部闭合在一个轻量混合卡里；M 是明确的 header 房型组 + 左价右益 card，通常不集成 rules。

### B. 楸野田园式 — 多行表

asset: `assets/package-B-qiuye.html`

**形态：** 多个独立 rounded-10 cells；价格列 50% / 房型列 50% (cell 等宽)；每行 = 1 价 ↔ 1 房 (1:1 对应)；N 行按价格档数渲染。色彩跟随完整海报风格，不能因 asset 原型偏暖而固定暖色。

| 元素 | spec |
|---|---|
| 共享权益 sub-header | `Songti SC Bold 32px` `{heading}` 居中 |
| 价格/房型 表头 | `Songti SC Bold 32px` `{heading}` (替 asset 默认 ChillDINGothic) |
| **价格 lab** (1晚/元起) | `PingFang SC Regular 24px` `{heading}` (跟房型 cell 同字号同色) |
| **价格 num** (688) | `DIN Alternate Bold 35px` `{accent}` letter-spacing 0.7 |
| 价格 row 结构 | `<p><span class="lab">1晚</span><span class="num">688</span><span class="lab">元起</span></p>` + p `display:inline-flex; align-items:flex-end; gap:6px; text-align:center`；span `display:block`，lab/num 都收紧 line-height |
| 房型文字 | `PingFang SC Regular 24px` `{heading}` 居中 (取消旧 min-width 左对齐 trick) |
| 表头 cell bg | `rgba(255,208,139,0.3)` 暖黄半透 |
| 数据 cell bg | `#fff8ed` 暖米 |
| 圆角 | `10px` |
| 联合模块底色 | `linear-gradient(180deg, rgba(252,235,210,0.2) 0%, rgba(255,241,220,0) 100%)` |
| **rules card 宽度** | 与 `.table`/`.combined-block` 同宽 720 (`margin-top:36px` 无横向 margin)；内 `padding:26px 50px` 与 .benefits 横向 padding 50 对齐 |
| 规则内嵌 card 底色 | `#fff8ed` |

⭐ **Cell 内容居中** (2026-05-22 用户改, 替代旧 "内容居左 + cell 居中" min-width trick):
```css
.cell--price p { display:inline-flex; align-items:flex-end; gap:6px; font:400 24px/1 "PingFang SC",sans-serif; text-align:center; }
.cell--price .lab { display:block; line-height:1; }
.cell--price .num { display:block; font:700 35px/.88 "DIN Alternate",sans-serif; color:{accent}; letter-spacing:0.7px; transform:translateY(1px); }
.cell--room  p { font:400 24px/1.4 "PingFang SC",sans-serif; text-align:center; }
```

### C. 飞猪民宿式 — 双列纵分

Modern C复用前读取[文案块位置与长权益适配](references/modern-c-content-fit.md)：权益内容按自然宽度扩展、整块在cell内居中、块内左对齐；不以width:100%把原居中内容推向左侧。最终检查换行和重心，适用FP-FINAL-VISUAL-REVIEW-035。

asset: `assets/package-C-feizhu.html`

**形态：** 单卡米黄底，**纵向**两列：左房型&价格 / 右权益。左列再纵向分多段房型；右列权益**整列贯通** ([住][食][享] 共享，对所有房型适用)。

| 元素 | spec |
|---|---|
| 章节标题 | 按 § 2.1 统一；asset 原型的 PingFang/#000 不作为最终规范 |
| 表头 (房型&价格 / 权益) | `PingFang Semibold 30px` 白 on `#a8d8e5` teal |
| 房型名 | `PingFang Semibold 30px` on 渐变/色块 bg；字体和颜色跟随完整海报风格 |
| 房型名 bg | 可借鉴 asset 的左实右虚渐变手法；实际色来自完整海报主色系 |
| 价格 lab | `PingFang Regular 26px` `#151515` |
| 价格 num | `Fliggy Sans Bold 42px` `#f78c34` (asset 默认; 跨 module 字体统一时换 DIN Alternate) |
| 权益 tag/内容 | tag Semibold + content Regular 26px `#151515` |
| 卡片底色 | `#fdfaef` 浅米黄 |
| 表头 divider | `1px solid rgba(255,255,255,0.6)` 与 body col 同位 |
| body col 分割 | `1px solid rgba(0,0,0,0.1)` |
| 规则 key | `opacity:0.7` (仅 opacity 弱化，不靠 weight) |
| **卡外 rules 宽度** ⭐ 2026-05-22 | **两侧 56px 对称 indent** — `margin:32px 56px 0` (无 width，auto fit 790-112=678); 不要跟 card 同宽 (不好看), 不要单边 margin-left:56 (asset 默认 单边 indent 不对称) |

**关键约束：**
- header 列宽必须与 body col **同步** (295/flex), 才能 divider 对齐
- 权益块与说明 note 居中包裹在 cell 内 (`right__content` 包裹层)
- 房型名渐变 bg 长度统一 = 最长价格行宽度

### D. 长兴仟那式 — 多 block 堆叠

asset: `assets/package-D-changxing.html`

**形态：** N 个**独立 pkg-block** 纵向 stack，每 block = 1 房型完整段。每 block 三层：**深蓝 gradient header (房型) → 半透白 price bar (多档价) → 权益区**。适用：每房型权益结构相似但内容不同。

**描边范围 (cite 2026-05-25 用户规定 强化 per-房型 对应关系)：**
- **每 block 有独立 per-房型 权益时** → **card 描边包 header + price + 权益 全部三层** (整 block 同框, 视觉强调"这套权益专属此房型")
  - 权益区放进 `.pkg-block__card` 内, padding `24px 28px 28px`, card bg 略浅米色 (e.g. `#fdf8e8`)
  - price bar 与 benefits 之间只用 spacing，不加 border / divider
- **block 只有 header + price (权益另集中处理)** → 描边只包 header + price (figma 原 D 长兴仟那), 权益在 card 之外

| 元素 | spec |
|---|---|
| 章节标题 | 按 § 2.1 统一；asset 原型的 PingFang/#000 不作为最终规范 |
| 房型 header bar | `linear-gradient(to right, rgb(49,144,201) 0%, rgb(14,171,217) 100%)` 深蓝 (图包暖色时改暖棕系) |
| 房型名 | `PingFang Medium 500 30px` 白 (⚠️ 不是 Semibold) |
| 房型名 长标题 | 缩到 `26px` 用 `--long` 修饰类 + `white-space:nowrap` |
| 价格 bar bg | `rgba(255,255,255,0.6)` 半透白 |
| 价格 lab | `PingFang Regular 26px` `#151515` |
| 价格 num | `Fliggy Sans 400 42px` `#ff9d00` (⚠️ 不是 #f78c34) |
| 价格分隔 `/` | **同 num 字体同字号** (42px Fliggy Sans), `align-items:flex-end` 底对齐 |
| 权益 tag `[食][享]` | `PingFang Semibold 26px` `#2d94cb` 蓝；来源中的玩/游/娱/礼/赠/行统一并入享 |
| 权益 content | `PingFang Regular 26px` `#151515` |
| 规则 key | `PingFang Regular 26px` `#151515` |
| 规则 value | `PingFang Medium 26px` `#151515` |
| **card 圆角** | `12px` (视觉增强，figma 实为 0) |
| **card 描边** | `1px solid rgb(49,144,201)` 主色 (figma 实为无) |
| **描边范围** | 只包 header + price bar (card wrapper) — 权益区在 card 之外 |

### E. 山雪畔式 — multi-tier 卡 + 多价列

asset: `assets/package-E-shanxuepan.html`

**形态：** 1-N 个 tier section/card 纵向 stack (gap 24)。每个 section 两层：**header bar (多价列) + body (tier 名带横线装饰 + 房型清单)**。共享权益区在 cards 之外 (gap 32 above)，**类别 vertical 排 (tag 上 / items 下) + 类别间隔断线**。

**数量规则：** asset 示例可以有 3 个 tier，但渲染时按线框实际 tier 数生成，1 个也成立。不要为了匹配 asset 数量发明"山景/雪景/亲子"等类别。

**门店作为 tier（通兑同样适用）：** 当 1-N 个门店/套餐组各自拥有 1-N 个价格档和一组固定房型，而权益与规则在所有组之后共享时，门店原名可以直接作为 `tier__name`，并优先评估 E。此时路由仍是 `tier_or_category_price_room + shared_group + price_block_with_external_benefits_rules`；不得因为出现“门店/通兑”就把候选预先缩小为 H/I/K/N。

| 元素 | spec |
|---|---|
| 章节标题 | `Songti SC Bold 44px` `{heading}` 居中 |
| tier header bar | 78px 色块，可借鉴 asset 的渐变方向；实际颜色来自完整海报主色系 |
| 价格 lab (2晚/3晚/元) | `ChillDINGothic Medium 32px` 白 (asset 默认; 跨 module 统一时换 PingFang) |
| 价格 num (798/1086) | `DIN Alternate Bold 40px` `#f6cca1` cream |
| tier body bg | 白色调填充，默认 `#f8faf7`；禁止米色、浅绿、浅蓝等明显带色底 |
| tier 名 (山景房型) | `PingFang Medium 26px` `{heading}` |
| tier 名横线 | 40×2 SVG 渐变 (左 `transparent→#1688BF`，右 `#1688BF→transparent`，靠 name 端实色) |
| 房型 list | `PingFang Regular 26px` `#2e6890` dark teal，多房型 `/` 分隔，长 list 用 `<br>` 软换行 |
| 食/享 tag | `ChillDINGothic SemiBold 32px` `#0c3f53` |
| 权益 items | `PingFang Regular 26px` `#264e5f`；所有类别均为单列纵向 list，不使用双列 grid |
| 权益特殊备注 | `PingFang Medium 26px` `{heading}` (强化) |
| 权益区 | 无外边框；使用与 Package block 同色起点的渐变填充；最重色 = `--tier-body-bg`，实色至少保持到50%（建议52%）后分段缓慢淡出；只保留类别之间的淡分隔线 |
| 使用规则 | 透明无填充；权益→规则可保留1px淡分隔线，hanging indent；该线与类别隔断线同为左右各缩进24px的662px内容宽度 |

**关键约束：**
- header 内 N 价格列 flex 等分 (e.g. `2晚/3晚` 双价)，每列 `lab num lab` 居中
- 括号内容 `（14:00-22:00...）` 必须 `<span class="benefit__paren">` 包裹 + `display:inline-block; white-space:nowrap` (超出整体换行，不在括号内断)
- **历史E背景规则（已由PACKAGE-E-CONFIRMED-044替代，见references/selection-and-copy.md）**：tier cards → 权益只留间距，中间不加隔断线；使用规则保持 `background:transparent`，不加白底或渐变填充。权益→规则可保留 `1px solid rgba({border-color}, 0.25)` 淡分隔。
- **Layout E 的权益隔断线必须等长**：710px 外容器内统一左右各缩进24px，类别间隔断与权益→规则隔断的可见长度都为662px；禁止一条贴外容器、一条贴内容区。
- **Layout E 渐变停点沿用原始 SVG，承载范围由PACKAGE-E-CONFIRMED-044更新为权益＋规则整体**：710×760 SVG 的渐变向量从 y=548.353 到 y=759.741；`--tier-body-bg` 在 `0-72%` 保持同一不透明浅色，`72-100%` 线性渐隐，终点 alpha 为 `0`。主题适配只改 RGB，不改 stop、透明终点或渐变函数。
- **Layout E 填充统一使用白色调**：价格 header 可使用海报主题色，但 `.tier__body` 与 `.benefits` 的最重渐变色必须来自同一个白色调 `--tier-body-bg`；不要把海报主题绿/蓝/棕直接铺进内容区。
- **Layout E 权益内容统一单列**：tag 在上、items 在下；同类别多项按一列逐条堆叠，不得使用 `grid-template-columns` 拆成左右两列。

### F. 望山雪式 — multi-tier 卡 + 类别｜房型 list

asset: `assets/package-F-wangshanxue.html`

**形态：** 1-N 个 tier section/card 纵向 stack (gap 30)，每个 section 整卡描边 + `border-radius:12px`。**Header bar 78px** + Body + 每行 `类别名｜房型 list`。共享权益区 (cards 之外) 上下 1px 边框 + **类别 + 内容水平放置** (tag 左 / items 右，跟 Layout E vertical 相反)。规则集成卡外。

**数量规则：** asset 示例可以有多个 tier，但渲染时按线框实际 section 数生成，1 个 section 也可以使用 F 的结构。

| 元素 | spec |
|---|---|
| 章节标题 | `Songti SC Bold 44px` `{heading}` 居中 |
| tier card 描边 | `border:1px solid {heading/accent}` + `border-radius:12px` 整卡 |
| tier header bar | 78px 色块，可借鉴 asset 的渐变方向；实际颜色来自完整海报主色系 |
| 价格 lab (1晚/元起) | `Inter Regular 29px` 白 |
| 价格 num | `DIN Alternate Bold 43px` `#ffa41e` 橙 |
| tier body bg | `#fdfbf8` 米色, padding `28px 28px` |
| 类别名 | `PingFang Regular 26px` `#333` (flex-shrink:0) |
| 房型名 | `PingFang Semibold 26px` `#333` (区分 vs 类别) |
| 食/享 tag | `PingFang SemiBold 26px` 黑 + 中字 `#ec8d00` 橙强调 |
| 权益 items | `PingFang Light 22px` 黑 |
| 规则 key | `PingFang Regular 22px` `#736961` muted |
| 规则 value | `PingFang Regular 22px` 黑 |

**关键约束：**
- header `align-items:center` 对齐 (不用 flex-end + translateY 偏移)
- header 高度用 **78px** (figma 105 过头重)
- body 行内容**水平居中** (`justify-content:center` + rooms 自然宽度不加 flex)，让 "类别+房型" 作为 group 居中
- 多类别可叠多 row (如 `雪山浴缸房型｜...` + `雪山私汤房型｜...`)
- 房型list按同组连续清单呈现，先尝试完整名称同行，容不下再在房型边界换行；不因每名使用独立span就设置逐名block，也不按房型数量预先插入br。保留来源分隔关系，分隔符跟随前一项，不单独出现在行首。类别存在时续行对齐`｜`后的清单区域；无类别时省略类别槽，同组清单居中。现代F的具体适配见references/modern-package-style.md。
- sub-title `1-2晚休闲游` 在章节标题下 — **默认不渲染**

### G. 从来漫式 — 单卡集成

asset: `assets/package-G-conglaiman.html`

**形态：** 单 card 包所有内容 (价房 + 权益 + 规则集成在一个卡内)。`8px` 圆角 + padding `36 44`。1:1 价房 row + 圆括号 tag (食)/(享) + 集成规则。全部信息集中一卡。适用：单档套餐 + 1-3 个 1:1 价房映射 + 共享权益 + 规则。米色底只是 asset 原型，最终底色跟随完整海报风格。

| 元素 | spec |
|---|---|
| 章节标题 | `Songti SC Bold 44px` `{heading}` 居中 |
| 单 card bg | `#fdf6e8` 米色 + `8px` 圆角 + padding `36 44` |
| 房名 | `Inter Regular 30px` `{heading}` (跨 module 统一时换 Songti SC Bold) |
| 价格 lab | `Inter Regular 30px` `#2f241c` (跨 module 统一时换 PingFang Regular) |
| 价格 num | `Inter Bold 44px` `{accent}` 橙 (跨 module 统一时换 DIN Alternate Bold) |
| 圆括号 tag (食)/(享) | `Inter Regular 30px` 黑 + 中字 28px `{accent}` 橙 |
| 权益 items | `PingFang Regular 24px` `{heading}` |
| 分隔线 | `1px solid rgba(25,9,10,0.15)` |
| 规则 key | `PingFang Regular 24px` `#736961` muted |
| 规则 value | `PingFang Regular 24px` 黑 |
| sub-title "1晚休闲游" | **不渲染** (用户偏好移除) |

**关键约束：**
- `Layout G` 因为价格、权益、规则都在**同一个 card** 里，所以需要用隔断线做区域划分。
- 价格区 → 权益区之间需要 `1px` 隔断线；权益区 → 规则区之间也需要 `1px` 隔断线。
- 这条只适用于同卡集成型的 `G`。A/B/J/H 等价格主体已经有独立 block 的 layout，不因此追加“价格→权益”隔断线。
- 价房 row 必须采用两层结构：外层 `.room-row{align-items:center;min-height:48px}` 保证整行在 card 内垂直居中；内层 `.room-row__line{align-items:flex-end;width:100%}` 只负责房型名、天数、价格数字、单位的视觉底线对齐。不要为了修底线移动整条 row。

### H / H-STORE-HEADER. 两种不同的门店卡关系

assets: `assets/package-H-heikuang.html` / `assets/package-H-store-header.html`

**形态：** 两者都使用 1-N 个独立描边卡，但不是同一个 layout：
- `package-H-heikuang.html`：**79px header（居中显示"套餐A + 价格"或多价格列）+ N 行门店|房型**（每行 89px，左 297px 门店名 + 2px 内分隔 | 右 flex 房型名）。权益 + 加价政策在卡下方独立块。
- `package-H-store-header.html`（`H-STORE-HEADER`）：**header 放完整门店/套餐名**，第二层拆成 **左房型名 | 右价格组** 两栏，随后接卡内专属权益；多个卡之后还可追加一层共享权益/规则。适用门店/套餐组本身是首要分组的结构。

**数量规则：** asset 示例可以有多个套餐卡，但渲染时按线框实际套餐/价格组数量生成，1 个 card 也可以使用 H 的结构。

**⚠️ 双色描边系统：** 外描边（卡片外框）和内分隔线（行间 + 门店列右侧）使用**不同颜色**。CSS 变量占位：
- `--pkg-stroke`: 外描边色（卡片 border）
- `--pkg-inner-stroke`: 内分隔线色（row border-top + store border-right）
- `--pkg-head-bg`: header 填充
- `--pkg-head-text`: header 文字色（套餐名+"元"）
- `--pkg-head-price`: header 价格数字色（可与 head-text 不同，如黄色强调）
- `--pkg-body-bg`: 门店列填充（**仅左列**，房型列透明）
- `--pkg-body-text`: body 行文字色

| 元素 | spec |
|---|---|
| 卡描边 | `1px solid var(--pkg-stroke, {heading})` + `border-radius:12px` |
| header bar | `height:79px` + `background:var(--pkg-head-bg, {heading})` + `align-items:center` |
| header 文字容器 | `.pkg-card__head-texts{display:inline-flex; align-items:flex-end}` — 外层居中，内层视觉底边对齐（见 § 2.2.1） |
| header "套餐A" | `ChillDINGothic Medium 36px` `var(--pkg-head-text, #fff)` |
| header 价格数字 | `ChillDINGothic Medium 48px` `var(--pkg-head-price, #FFFC57)` + `margin:0 4px` |
| header "元" | `ChillDINGothic Medium 36px` `var(--pkg-head-text, #fff)` |
| header↔首行 | **无描边** (`.pkg-card__head+.pkg-card__row{border-top:none}`) |
| 行 border-top | `2px solid var(--pkg-inner-stroke, #C5D8D2)` — 内分隔线色 |
| 门店列 | `width:297px` + `border-right:2px solid var(--pkg-inner-stroke, #C5D8D2)` + 居中 flex |
| 门店列填充 | `background:var(--pkg-body-bg, #EBF3F1)` — **仅左列有填充** |
| 门店名 | `PingFang Medium 30px` `var(--pkg-body-text, #333)` |
| 房型列 | `flex:1` + 居中 flex + **无背景填充**（透明） |
| 房型名 | `PingFang Regular 26px` `var(--pkg-body-text, #333)` |
| 行高 | `height:89px` |
| 多卡间距 | `margin-top:24px` (`.pkg-card+.pkg-card`) |
| 权益区 | `margin-top:24px`，卡下方独立块，hanging indent |
| 隔断线 | `margin:24px 0 0` + `border-top:1px solid rgba(0,0,0,0.15)` — 权益↔隔断 与 隔断↔规则 等距 24px |
| 加价政策 | `margin:24px 0 0`，hanging indent 多行 |

**关键约束：**
- header 双层 flex：外层 `align-items:center`（垂直居中）+ 内层 `.pkg-card__head-texts` `align-items:flex-end`（不同字号视觉底边对齐，见 § 2.2.1）
- header 三 span 包在 `.pkg-card__head-texts` 内：`<span class="label">套餐A</span><span class="price">2070</span><span class="unit">元</span>`
- 每行 = 1 门店 + 1 房型（1:1 对应），多门店多行
- **单门店时**（标题已含店名）：行内只保留 `.pkg-card__room`，**不渲染** `.pkg-card__store` 左列
- 权益 + 加价政策 **不在卡内**，在卡外独立块（多卡共享）
- 权益↔隔断线↔加价政策 **等距 24px**
- H-STORE-HEADER：**不要补造线框没有的标签文字**。header 只放线框现有门店/套餐名；第二层左栏直接是房型名，右栏直接是价格组，中间只保留结构分隔线
- H-STORE-HEADER：第二层必须保持 **左房型名 / 右价格组** 二栏，不拆成上下两层；规则（可使用日期/加价政策）放在**通用权益 block 外部**，不与通用权益共用同一个 block
- H-STORE-HEADER：价格位置固定在 `.pkg-card__row` 右侧 `.pkg-card__price-col`，与左侧 `.pkg-card__room-col` 同一行、同一高度；禁止放进 header、房型下方、权益区或另起 price block
- H-STORE-HEADER：核心 DOM 必须保留 `.pkg-card__row > .pkg-card__room-col + .pkg-card__price-col`，`.pkg-card__row` 横向 flex；当前 row 基准 `min-height/height:112px`，`.pkg-card__room-col` 约 371px 并保留右侧分隔线，`.pkg-card__price-col` flex 居中承载价格组
- H-STORE-HEADER：通用权益 block 外描边必须与上方套餐卡**同主题色、同线宽（当前统一 1px）**；只允许内部 row/divider 使用较淡的 `--pkg-inner-stroke`
- H-STORE-HEADER：房型名与价格天数字号都用 **28px**；若房型一行放不下，优先在 `/` 后换行，且 `/` 保留在上一行
- H-STORE-HEADER：价格组主结构仍保持 `.pkg-card__price-text{display:inline-flex;align-items:flex-end}`，内部 lab/num/unit 都 `display:block` 并收紧 `line-height`；若视觉上中文标签未处于 cell 中线，只微调 `3天2晚` 这类中文 label（当前校准值约 `translateY(-7px)`），不要移动整条 row
- H-STORE-HEADER：房型名/价格条所在的第二层 row 高度统一按**最长那一行**收齐；当前基准值为 `112px`，不要让前两行比双行房型那一行更矮

### K. 门店权益双列 — store/address/room + benefits split

asset: `assets/package-K-store-benefits-split.html`

**形态：** 730px 双列卡；左列 = 门店/地址/房型多 block，右列 = 套餐权益。适用多门店线框，但右侧不是"加价规则"或"套餐内容三列表"，而是 `[食][享]` 等权益说明。Figma p1 归此类。

| 元素 | spec |
|---|---|
| card | `width:730px` + `margin:0 30px` + `border:1px solid {stroke}` + `border-radius:12px` |
| header | 2 列 grid，左 `330px` / 右 flex，`height:76px`，纯色 `{heading}` bg |
| header text | `Songti SC Bold 30px` 白 |
| left column | `width:330px`，门店 block 纵向 stack，block 间 `1px solid {stroke}` |
| store name | `PingFang SC Semibold 28px` 居中 |
| address | `PingFang SC Regular 22px`，opacity `.78`，居中 |
| room | `PingFang SC Regular 26px`，居中，保留线框 `/` / `、` 分隔 |
| right benefits | padding `34px 34px 34px 38px`，垂直居中 |
| benefit tag | `PingFang SC Semibold 24px` `{accent}` |
| benefit item | `PingFang SC Regular 24px/1.5` `{heading}`，hanging indent |

**关键约束：**
- 与 H 的区别：K 左列可包含地址，右列是权益；H 是 header 价格 + body 门店|房型 rows，权益在卡外。
- 与 I-destination 的区别：K 没有"加价规则"列，也没有 zebra 三列表。
- 右侧权益如果是所有门店共享，保持贯通；如果某条权益只适用某门店，用短 note 标明，不能拆成 D。

### N. 高密度通兑双列式 — external price summary + stores/rooms | benefits

通用与东方 N 生成前读取[Layout N 内容适配](references/layout-n-flow.md)。`PACKAGE-N-FLOW-041` 明确豁免下文历史“任何标题不换行”对 N 卡外价格摘要的限制：价格档保持完整，来源适用范围放不下则整组换行，仍超宽再自然折行；不缩改卡内字体。`PACKAGE-N-RULE-SCOPE-042` 允许相同条件的规则跨SKU集中展示，不要求权益也相同；下文“每SKU闭合/footer”表示归属完整，不要求重复同一规则正文。

**右侧权益整体垂直居中：** 本 Layout N（含东方版本）右侧贯通权益应作为一个完整内容组，在 `.pkg-dense-body` 右列的可用高度内上下居中；组内标签、正文及多行清单继续左对齐，不改成逐行水平居中。保留所选资产的列宽、padding 和权益内部间距，以正确的布局轴设置居中，禁止用固定上边距或额外空白行模拟。左侧门店较多导致卡片变高时，不能让右侧权益停留顶部；若权益自身更高，应由内容自然撑开卡片，不裁切。检查整组权益与右侧可用内容区的垂直中心是否一致，而不是只检查 header 居中。此约定针对 N 的左右贯通结构，不扩散到其他套餐资产或独立房型卡。


base asset: `assets/package-N-dense-exchange-split.html`（唯一 canonical N 入口）  
registered Oriental family: `assets/oriental/package-N-oriental.html`

**形态：** 单个 SKU 由“卡外价格摘要 + 730px 双列卡”组成。卡内左列按门店分组列出房型，右列贯通展示该 SKU 权益；多个 SKU 各自重复一组，组间固定64px。来源结构为 `hotel-poster-tongdui/assets/tongdui-danzhu-fangche.html` 的高密度 package 区。

| 元素 | spec |
|---|---|
| SKU group | `.pkg-dense-group`，多组间 `64px` |
| 卡外价格摘要 | `.pkg-dense-price-title`，价格档用 `.pkg-dense-price-tiers` 成组；价格档内部维持 `gap:18px`，价格组与门店数/包栋等亮点之间扩大为 `gap:24px`；距 card `24px` |
| card | 标准画布 `730px`，名义分栏 `370px + 360px`；东方 N 窄画布按已登记自适应规则收缩，不改成上下堆叠 |
| header | `.pkg-dense-head` 高68px，左“门店&房型”、右“权益”，列宽与 body 完全一致 |
| body | `.pkg-dense-body` 与 head 同一分栏：通用基准 `370px 360px`；东方使用 `370:360` 弹性比例并将外描边计入可用宽度 |
| 左列 | `.pkg-dense-left` 内 1-N 个 `.pkg-dense-store`；每店由店名渐变条 + 1-N 房型组成 |
| 右列 | `.pkg-dense-right` 贯通该 SKU 的 `[食]/[享]` 等权益，不按门店重复 |
| rules | `.pkg-dense-rules` 是该 SKU 完整权益模块的 footer；来源明确“使用政策：无”时声明 `data-rules-state="explicit-none"`，可省略空 footer |

**关键约束：**
- **Layout N 整个 package 模块不显示任何模块标题**：禁止输出 `套餐详情`、`PACKAGE DETAILS` 或 `.section-title`；首个可见内容直接是 `.pkg-dense-price-title`。这是 N 的布局语义，不是独立 demo shell 偏好。
- Layout N 必须区分“价格档”和“后续亮点”：相邻价格档维持 `18px`；价格组与 `2店可选`、`包栋` 等 summary 扩大到 `24px`，不可用一个统一 gap 同时控制两类关系。
- N 只用于信息密度高的通兑 SKU；短内容优先 H/K/C，不能看到“多店”就默认 N。
- 价格摘要必须在 card 外，不能再塞回 header 或右侧权益列。
- head/body 必须共用标准名义 `370:360` 分栏；东方 N 的窄画布实现见 `references/oriental-package-style.md`，不要用固定像素覆盖其弹性列宽；通用基准保持原资产。右列用一条贯通竖线与左列分区。
- 左列每家门店只出现一次，房型在对应门店下纵向排列；禁止把每个房型重复成独立门店行。
- 右列权益属于当前 SKU，不是全海报共享权益；多个 SKU 权益不同就分别闭合成多组 N。
- “权益模块”仍包括权益内容与使用规则。asset 必须示范 `.pkg-dense-rules`；实际 PDF 明确无使用政策时清除示例业务文案，记录 `data-rules-state="explicit-none"`，可省略空 footer。

### I. 区域通兑三列表 — capsule 表头 + 区域|门店|房型

asset: `assets/package-I-region.html`

**形态：** 区域通兑专用三列表。**独立 capsule 圆角表头**（区域/门店/房型 三个独立 rx=12 胶囊，gap 8px）+ body frame（710px 描边圆角框，bg `#F6EEE6`）内 三列：区域 block（高跨该区域所有房型行）| 门店 block（高跨该店所有房型行，店名垂直居中）| 房型行（每行一个房型）。

**⚠️ 列宽与 capsule 对齐规则（Figma 精确提取）：**
- 区域列 = 区域 capsule + 4px = **158px**
- 门店列 = 门店 capsule + 8px = **342px**
- 房型列 = 房型 capsule + 4px = **209px** (flex:1)
- 三列总宽 + 分隔线 = 158+1+342+1+208 = 710px

**⚠️ 行高自适应（非固定 60px）：**
- 每个 room 行 `padding:12px 8px`，高度由内容撑开
- 每个 store 行 `padding:12px 16px`，高度随该店房型数撑开
- store 与 rooms 同 flex row，`align-items:stretch` 保证两侧等高
- 当 rooms 行数 < store 行数时，rooms 用 `flex:1` 均分高度

| 元素 | spec |
|---|---|
| capsule 表头 | `height:62px` + `background:rgba(108,52,31,0.1)` + `border-radius:12px` + `gap:8px` |
| capsule 文字 | `PingFang SC Medium 30px` `{heading}` |
| body frame | `width:710px` + `border:1px solid {body-stroke}` + `border-radius:12px` + `background:{body-bg}` |
| body stroke | 由图包气质决定（asset 默认 `#715E57` 暖棕） |
| body bg | 由图包气质决定（asset 默认 `#F6EEE6` 暖米） |
| 区域列 | `width:158px` + `font-weight:600` + 垂直居中 + `border-right:1px` |
| 门店列 | `width:342px` + 垂直居中 + `border-right:1px` + `padding:12px 16px` |
| 房型列 | `flex:1` + 垂直居中 + `padding:12px 8px` |
| 分隔线色 | `rgba(101,101,101,0.2)` (asset 默认，按图包调) |
| 区域间分隔 | 全宽 `border-top`（跨三列） |
| 门店间分隔 | 仅 store+room 区域 `border-top` |
| 房型间分隔 | 仅 room 列内 `border-top` |
| body 文字 | `PingFang SC Regular 26px` `{body-text}` |
| 区域文字 | `PingFang SC Semibold 26px` `{body-text}` |

**关键约束：**
- capsule 表头是三个**独立圆角矩形**（不是表格 header row），用 flex + gap 排列
- capsule 到 body 间距 = **12px**（`margin-bottom:12px`）
- 区域 block 高度 = 该区域所有房型行数 × 单行高度，区域名垂直居中
- 门店 block 高度 = 该门店所有房型行数 × 单行高度，店名垂直居中
- **门店名含括号时**（如"非梵海景酒店(大理洱海店)"），括号内容用 `<br>` 换行
- 所有文案居中展示（`align-items:center; justify-content:center; text-align:center`）
- **线框没有的内容不发明**（如权益、加价政策 — 线框无则不渲染）

---

### I-destination. 目的地通兑变体 — 表头 bar + 门店|套餐内容|加价规则

asset: `assets/package-I-destination.html`

**形态：** 目的地通兑专用三列表（Layout I 变体）。**750px 全宽**（无侧边距、无圆角）+ **表头 bar**（72px，高对比色，跟随海报 heading 色）+ body 内三列：门店（240px，加粗，主题色，· 换行）| 套餐内容（350px，grouped by 住/食/享/游/赠 类别）| 加价规则（flex:1，左对齐）。zebra 斑马纹行（奇数白 / 偶主题色 20%）。

**与 Layout I 区域通兑的核心差异：**

| 特征 | Layout I 区域通兑 | I-destination 目的地通兑 |
|---|---|---|
| **列结构** | 区域\|门店\|房型 | 门店\|套餐内容\|加价规则 |
| **表头** | capsule 圆角（半透明 bg） | bar 表头 72px |
| **宽度** | 710px（有侧边距） | **750px**（全宽，无侧边距） |
| **圆角** | 12px | **0**（直角） |
| **行底色** | 统一 #F6EEE6 | zebra 奇白 / 偶主题色 20% |
| **分隔** | border 描边 | **列间竖线**（主题色），无外描边 |
| **权益结构** | 无权益列 | grouped by 类别（住/食/享） |
| **加价规则** | 无 | flex:1 左对齐文字 |

| 元素 | spec |
|---|---|
| 卡宽 | `width:750px` + `border-radius:0` + 无侧边距 |
| 表头 bar | `height:72px` + `background:{heading}` + 高对比文字色 |
| 表头文字 | `PingFang SC Medium 28px` 白 居中 |
| 列宽 | 门店 `240px` / 套餐内容 `350px` / 加价规则 `flex:1` |
| 列分隔 | `border-right:2px solid var(--pkg-divider, #6C341F)`（主题色） |
| 行底色 | 奇数 `#fff` / 偶数 `rgba(108,52,31,0.2)` |
| 门店 | `600 26px/1.4` `{heading}` + 左对齐 + `padding:12px 16px` |
| 套餐内容 | grouped by 类别（`.benefit-group`） |
| 加价规则 | `400 22px/1.5` `#333` + 左对齐 + `padding:12px 12px` |
| 空规则 | **不渲染** `/` 或占位，留空 |

**门店列约束：**
- 店名在 `·` 处换行（`·` 留在第一行）：`云上草原·<br>安吉故渊居民宿`
- 括号内容换行：`归莳慢居民宿<br>(安吉余村两山景区店)`
- 加粗 600 + 主题色（`var(--pkg-heading, #6C341F)`）

**套餐内容 grouped by 类别：**
```html
<div class="benefit-group">
  <span class="benefit-tag">住：</span>
  <div class="benefit-items">
    <div class="benefit-item">轩遇大床房</div>
  </div>
</div>
<div class="benefit-group">
  <span class="benefit-tag">食：</span>
  <div class="benefit-items">
    <div class="benefit-item">两份早餐</div>
  </div>
</div>
<div class="benefit-group">
  <span class="benefit-tag">享：</span>
  <div class="benefit-items">
    <div class="benefit-item">免费停车</div>
    <div class="benefit-item">全屋地暖</div>  <!-- 同类别多项 -->
  </div>
</div>
```

| 子元素 | spec |
|---|---|
| `.benefit-tag` | `600 24px/1.5` + `width:48px` + `flex-shrink:0` + `#333` |
| `.benefit-items` | `flex:1` + `min-width:0` + flex column |
| `.benefit-item` | `400 24px/1.5` + `#333` |
| 类别 tag 格式 | **冒号**：`住：` `食：` `享：`（不用【】）；来源中的游/娱/礼/赠/玩/行归并到 `享：` |
| 同类别多项 | 一个 `.benefit-tag` + 多个 `.benefit-item`（不重复 tag） |

**zebra 实现：** `.pkg-body` 包裹所有 `.pkg-row`，用 `.pkg-body .pkg-row:nth-child(even)` 确保计数正确（col-head 不参与计数）。

---

## § 2. 跨 Layout 共通约定

**所有 layout 都必须遵守**（不重复写在各 Layout token 表里）：

### 2.1 章节标题 (cite full-poster § 5)
- 通用风格 CN: `FliggyFont Black 900 44px` `{heading}` 居中
- 东方风格 CN: `Songti SC Bold 700 44px` `{heading}` 居中
- EN 副标: `PACKAGE DETAILS` 22px Helvetica Caps `#DAD3D1`, `margin-top:12px`
- → content gap: `margin-bottom:48px` (cite full-poster § 5)
- HTML 由 Full Poster 输出；Package 不复制标题 DOM。Canonical 结构见 `hotel-poster-full-poster` 的 `full-poster-contract.json`。

### 2.2 字体跨 module 统一 (cite full-poster § 2)
- **标准模块标题与卡外价格条/价格摘要标题角色**：通用风格使用 `FliggyFont/Fliggy` 900；东方风格使用 `Songti SC/STSong` 700（Bold）并固定为 `--oriental-heading:#5d453e`。东方权益类别固定为 `--oriental-ink:#25150a`，不得引用规则 key 的 `--pkg-rule-key-color`。
- **正文 / body**: `PingFang SC Regular`
- **价格 num**: `DIN Alternate Bold` (替代 asset 中的 Fliggy Sans / Inter Bold)
- Package 内部 header、门店名、房型、权益类别、规则 key 等角色继续服从所选 asset；不得把模块标题字体规则扩散到全部内部 label。

### 2.2.1 价格数字 + 中文标签视觉贴底（跨所有 Layout）
- 所有 `价格 lab/unit + num` 组合都必须按**视觉底边**对齐，不按 baseline 对齐，也不做几何居中。
- 标准 CSS：外层 `display:inline-flex|flex; align-items:flex-end;`；lab/unit/num 均 `display:block`；lab/unit `line-height:1`；num 用紧 line-height（DIN 通常 `.86`，Fliggy/Inter 可 `.86~.88`）并允许 `transform:translateY(1px)` 微调。
- 适用范围：A/B/C/D/E/F/G/H/J 以及未来任何 package 价格行。H 的 header 价格组也适用。
- 原因：DIN Alternate / Fliggy / Inter 数字与 PingFang / Songti / ChillDINGothic 中文的 font metrics 不同，单靠 `align-items:baseline` 或裸 `flex-end` 对齐的是 line box，不是字形墨迹底边。
- 同时区分两个层级：`lab/num/unit` 这组内部要**贴底**，但整组价格在所属白色 block / price row 里要**垂直居中**。不要为了贴底把整个价格组压到 block 上缘或下缘。
- 若同一行同时包含房型名 + 价格组（如 Layout G / H 的价房 row），必须把**外层 row 居中**和**内层文字底线对齐**拆开处理：外层 row / cell 负责 `align-items:center` 和固定行高，内层 `.price-line` / `.pkg-row__line` 才用 `align-items:flex-end` 处理房名、天数、数字、单位的视觉底边。禁止为了修底线把整条“房型+价格”row 一起向下或向上偏移。

### 2.3 模块内间距
- 表格 → 共享权益+规则模块: **24px** gap (同 module 子部分, 非 80)
- 表头 → 数据行: 10px (B) / 0px (A 表头紧贴)
- 数据行之间: 10px gap (B 独立 cells)
- 价格/房型/table/card → 权益: **默认只留 24px 空间，不加隔断线**
- 但当**价格区和权益区共处同一个 block/card**（如某些 D/G 集成式变体）时，二者之间必须加 `1px solid` divider 做区域划分；不要只靠 padding 让它们糊在一起
- 共享权益 → 使用政策/规则: 32px + 1px 隔断线 (隔断线只在二者之间，**不在 combined-block 顶部**)
- 若使用日期/加价政策等文段位于 **block 外部且紧跟 block**，则只保留模块间距，**不加额外隔断线**；因为 block 外框本身已经完成分区

### 2.4 模块间距 (cite full-poster § 1)
- 价格/房型主体 → 同 package asset 的权益区: **24px**，由该 asset 自己的 `margin-top` 或外层拼接控制。
- 所选 package asset 的权益/规则内部 padding 必须原样保留；不要为了控制 Package→下一模块间距清掉底部留白。
- Package→下一模块的 100px 由 full-poster 模块入口 `padding-top` 控制，不通过删共享权益块内部 padding 解决。
- 旧 `combined-block padding-bottom:0` 只适用于历史 asset 中“rules 卡贴末缘”的特殊写法；新共享权益 asset 使用 `padding:32px 40px 34px`。

### 2.5 联合模块结构（共享权益 + 规则）

#### 2.5.0 渐变与底部呼吸感状态

- 默认沿用所选 package asset 的联合模块承载关系；不得为了模块间距删除其内部 padding 或渐变。
- Package A 新项目默认使用同源 asset 的 `.combined-block--breathing` 状态：`padding-bottom:34px` 属于 combined block 本身，固定 240px 渐变尾部锚定在容器底端；不需要用户另外提出才保留。
- 渐变尾部下面必须能透出完整海报的 `posterGround`。白色支撑层只能覆盖 `top/100% calc(100% - 240px) no-repeat` 的上部区域；禁止在 `background` 最后一层追加覆盖整个容器的 `#fff`、`white`、CSS 变量或其它不透明纯色 fallback，否则透明渐变会在视觉上退化成纯白。
- 判断标准是“实际合成后可见”，不是源码里出现了 `linear-gradient` 就算完成。完整海报允许按主题映射白色与 `posterGround`，但不能改变“上部实底、下部透明渐变直接透出 posterGround”的层级关系。
- 禁止把这段底部 padding 添加到 `.rules`；这会破坏联合模块的承载边界，并令渐变和留白脱节。
- 对 `package-A-yuemushan.html` 的共享权益结构，HTML 必须在 `.combined-block` 写 `data-package-state="breathing|edge"`。新项目默认 `breathing`；只有用户在当前轮明确要求取消权益区底部留白/贴边时才允许 `edge`。`asset-plan.json.preflight.package_states[]` 必须记录 `edge_authorization:{"source":"user-current-turn","quote":"用户原话"}`；普通 `reason`、内容密度或实现者判断都不能授权 edge。

```
┌─────────────────────── combined-block (white bg) ────────────┐
│  共享权益 sub-header (仅 Layout B 有, 32px Songti Bold 居中)│
│  [住] xxx              ← hanging indent: flex baseline       │
│  [食] xxxx             ← 同类别多项合并到同一个 tag 下        │
│       xxxxxx                                                  │
│ ─────────────────────  ← 1px 隔断线 (benefits → rules 之间) │
│  ● 有效使用日期: xxx   ← rules hanging indent               │
│  ● 加价政策: xxxx      ⚠️ Layout A/G 用户偏好去掉 ●         │
└──────────────────────────────────────────────────────────────┘
```

### 2.5.1 权益输出策略（独立于 price/room layout）

**先判断权益作用范围，再决定落位。** price/room layout 只负责主体信息结构；权益/规则的状态始终必须明确，`present` 内容的 role 与落位由线框语义决定。

| 权益作用范围 | 输出方式 |
|---|---|
| 来源明确无权益 | 声明 `data-benefits-state="explicit-none"`，可省略空白权益区块；禁止补造 `[住][食][享]`。若只是字段缺失则生成前阻断 |
| 全组共享权益 | 使用当前已选 package asset 自带的共享权益片段；如选 B 用 B 的 `combined-block`，选 J 用 J 自带的卡外权益结构，禁止跨 asset 借用 |
| 某个 card/package 共享 | 紧跟该 card/package 后方渲染卡外权益块；多 card 时只挂在对应 card 后，不提升成全局共享 |
| 每房型/每 tier 独立权益 | 用 D 式 per-block 内嵌权益，或在每个 room/tier section 后紧跟独立权益块；不能只用一个无权益 layout 把权益丢掉 |
| 权益与门店/房型并列表达 | 选择 C/K 这类右侧权益列，或在原 price/room 结构旁追加 side-column；权益贯通时保持一列贯通 |
| 权益本身是表格列内容 | 选择 I-destination 这类 `套餐内容` 列，按住/食/享 grouped benefits 渲染；不要再额外重复一个共享权益块 |
| 来源明确只有规则、无权益 | 使用当前 package asset 自带结构；rules 正常渲染，benefits 声明 `explicit-none` 并可省略空白区块，禁止借用其他 package 的规则布局 |

**顺序：** price/room section → benefits（状态为 present 时）→ divider（两者都有可见内容时）→ rules（状态为 present 时）。  
**文案：** 只搬运线框已有权益并保留作用范围；只归并类别，不改写权益项目正文，也不新增线框没有的项目。
**类别归并（所有 asset 强制）：** 同一作用范围内先把来源标签归并到展示大类：`住→住`、`食→食`、`游/娱/礼/赠/玩/行→享`；再把同类项目汇总到一个类别 carrier。不同价格、房型、门店或套餐组的专属权益仍保留各自绑定，不得为了合并类别跨作用范围混在一起。需要保留原标签证据时可写 `data-benefit-source-tag`，但可见类别必须使用归并后的展示大类。

**Package 成套权益规则（2026-07-14）：**
- 不再维护 standalone shared-benefits asset。
- 选择哪个 package layout，就从同一个 `assets/package-{Layout}-*.html` 中提取对应权益与规则 DOM/CSS；价格、权益、规则必须同源。
- 来源明确只有权益或只有规则时，可清除并省略另一类的示例业务区块，但必须在 group root 记录该类 `explicit-none` 状态；不能换成另一个 package 的承载结构。
- 各 package 使用自己 asset 的权益间距；当前 Package B 的 `[住]/[食]/[享]` 标签与正文为 `20px`，同类别正文多项为 `12px`，规则 key/value 为 `8px`。

### 2.6 Hanging indent 统一（benefits / rules 通用）

```css
.benefit, .rule { display:flex; align-items:flex-start; }
.benefit__tag, .rule__key { font-weight:600; flex-shrink:0; }
.benefit__content, .rule__value { flex:1; min-width:0; }   /* 续行不缩到 tag 下 */
```

跨 layout 适用: notice / hero side tags / package 类别 │ 房型 / package rules / package benefits horizontal — 任何 "tag/key + 多行 content" 都必须 hanging indent。

**Package B 权益间距硬规则：** `.benefit` 中 `[住]/[食]/[享]` 小标题与右侧正文固定 `gap:20px`；同类别正文多项之间固定 `12px`。规则区 key/value 仍按 § 2.6.0 使用 `8px`。其他 package layout 保持各自 asset 的权益间距，不跨 asset 强行统一。

#### 2.6.0 规则区 key/value 紧随（硬规则）

- `.shared-rules` 每一行仍使用 `key + value` 的 hanging indent，但**禁止统一固定 key 列宽**。正文必须紧跟本行标题，避免短标题后出现大块空档。
- `.shared-rule` 固定使用 `gap:8px`；`.shared-rule__key` 按内容自然宽度 `flex:0 0 auto`，不得声明 `width:144px`、`--rule-key-width` 或任何固定 flex-basis。
- key 左边缘保持对齐；value 不要求跨行统一起点。每条 value 的首行距本条 key 末尾固定 8px，长 value 换行后仍从本条 value 起点续行。
- 属于某条规则的无标题补充说明，不另起空 key 行；放进同一个 `.shared-rule__value` 内作为第二个 block，从该规则 value 起点续排。真正独立且无线索标题的说明，使用 `.shared-rule--note` 单独左对齐。
- CSS 最低要求：

```css
.shared-rule{ display:flex; align-items:flex-start; gap:8px; }
.shared-rule__key{ flex:0 0 auto; font-weight:600; white-space:nowrap; }
.shared-rule__value{ flex:1; min-width:0; }
```

- 交付前检查每条规则：`value.left - key.right = 8px`（允许浏览器小数误差 ±1px）；不得用统一 value left 坐标作为验收标准。

#### 2.6.0.1 长使用规则 / 加价规则自然排版

- 一条规则的全部子句必须连续放在**同一个** `.shared-rule__value` 内，例如“暑期…；中秋…、国庆…”。禁止拆成第二个 `.shared-rule`、空 key 行或手动 `<br>`。
- 保留命中 asset 的横向 padding；不得为了塞下长句清掉或缩窄 rules block 的左右 padding，也不得把 key 改成固定列宽。
- 默认让浏览器按既定 value 宽度自然换行；不要给整条规则、节日组或括号组加 `white-space:nowrap`，否则会把整组硬推到下一行，形成伪“莫名换行”。
- 日期区间中的普通 `-` 是浏览器合法断点。仅当用户要求日期区间内部不得断开时，将该连字符改成不可断行连字符 `‑`；不要用整段 nowrap 代替。
- 若保留 asset padding 后自然折行仍明显破碎，只能在 `asset-plan.json` 记录 property-level reason 后微调**规则正文**字号并重新渲染检查；先调正文，不能改 padding、key 宽度或 DOM 关系。

### 2.6.1 括号补充说明（跨 Layout 通用）
- 权益或规则里的括号补充说明（如 `（西式brunch或者闽南特色早餐三选一，价值108元）`）默认视为**正文补充信息**，不是脚注。
- 默认做法：**与正文同色、同字号，字重只比正文粗一号**。例如正文 `PingFang SC Regular 24px` 时，括号说明用 `PingFang SC Medium 24px`。
- 不要把括号内容做成灰色弱化注释，也不要缩小字号；层级区分主要靠**字重微抬**，不是靠降存在感。
- 若括号内容过长，优先保持它与前文同一阅读层级；必要时可独立换行，但不要改成说明脚注样式。
- **不适用于价格档绑定短说明**：价格区里的 `（含双早）`、`（含四早）`、`（含下午茶）` 这类紧贴某个价格档的 note，属于 `.price-note`，应与价格说明层级一致，保持 Regular，不套 `.paren-note` / `.benefit__paren` / `.rule__paren`，也不额外加粗。

### 2.7 色彩约定
- `{heading}` `{accent}` 占位按图包气质替换 (cite [[feedback-color-consistency]])
- 禁 `#000` 纯黑 (cite [[feedback-color-consistency]] § 4.3)
- price/room 主体 block（如 J `.compact-card`）默认填充 **纯白 `#fff`**；权益/规则联合模块可保留 asset 的白→透明渐变承载手法，颜色必须来自完整海报主色系，不要扩散成米色底或新色
- 各 Layout 的 figma 默认蓝/teal/黑/米色都只是 asset 原型色；渲染时必须替换为完整海报统一色系（cite [[feedback-color-consistency]]）
- ⭐ **不引入新色** (2026-05-25 用户规定): 模块内任何装饰元素 (隔断线 / 卡 bg / dashed border 等) 必须用**模块已有的主色 hue** (e.g. card border 色 / heading 色) + 低 alpha 弱化 (`rgba({main-color}, 0.15~0.3)`), **禁止**引入新 hex (如随手填 `#fdf8e8` / `rgba(0,0,0,0.18)` 等不属于模块色调的色)

### 2.9 隔断线 / 分隔符 (2026-05-25 用户规定)
- **隔断线一律 `solid` 不用 `dashed` / `dotted`** (跨所有模块所有 layout)
- 隔断线色用模块主色 hue 低 alpha (e.g. card border 是 `#4a5a3a` → 隔断 `rgba(74,90,58,0.25)`); 不引入新色
- 例: benefits 与 rules/使用政策隔断 → solid 低 alpha 同 card/heading 色; 多 room section 间隔 → solid 低 alpha 同 heading 色
- **价格 block 内部不加中间隔断线** (2026-06-24 用户规定): 多个价格档之间不要用 `border-left` / `border-right` / 中间竖线或横线切开；用 `gap`、padding、等分列、留白来表达区分。适用 J 的 compact prices、A 的价格 stack、D/E/F/H header 多价格列，以及未来所有 price block。价格/房型结构分栏或表格行列本身需要的结构线不在此列，但同一个价格 block 里的多个价格档不画线。

### 2.8 文案约定 (cite [[feedback-wireframe-fidelity]] + 相关)
- 套餐权益在所有 asset 中统一归并展示大类：`住→住`、`食→食`、`游/娱/礼/赠/玩/行→享`；同一作用范围内每个大类只保留一个类别 carrier，项目正文保持源文。
- `·` 间隔号两侧无空格 (cite [[feedback-middledot-no-spaces]])
- 数字/Latin/｜ 两侧无空格 (cite [[feedback-no-added-cjk-digit-spaces]])
- 价格展示语法统一规范为 `N天M晚1234元起` / DOM 拆分为 `lab + num + unit`（如 `2天1晚` + `1588` + `元起`）。**线框有“天数+晚数”时必须保留天数，禁止把 `2天1晚` 压缩成 `1晚`**；只有线框本身只写 `1晚/2晚` 时才用 `N晚1234元起`。若线框原文写成 `1588元起2天1晚`、`2888元起3天2晚连住`、`2天1晚 799起` 等顺序/后缀不一致，渲染时只整理顺序、空格和 `元起` 后缀，不删除天数；不要机械照抄错误顺序，也不要过度归一导致与 hero 价格混淆
- 标题按所属family的单行与字号阶梯规则适配 (cite [[feedback-title-no-wrap]])；F正文中的多房型清单不是单个标题，沿用F的完整名称边界换行策略。

---

## § 3. Excel 字段映射 + Layout 路由判断

**典型套餐段** (悦慕山行 19-28):

```
Row 19: 套餐详情                   ← section header
Row 21: 价格 / 房型 / 套餐详情     ← 表头 (C/E/G 三列)
Row 22: C: 2天1晚 798元起\n3天2晚 1498元起   ← 价格 cell (多价用 \n 分)
        E: 苔痕绿私汤双床房/水天色私汤大床房   ← 房型 cell (用 / 分)
        G: 【住】温泉私汤双床/大床1间\n【食】高营养定制双人早餐\n...
Row 25: ● 有效使用日期: ...\n● 加价政策: ...    ← 规则
```

**Layout 路由判断顺序** (从最特殊到最通用):

0. **只有房型/套餐标题 + 1-N 个价格，price/room section 本身不承载权益/规则** → **J** (短价格卡)
   - 信号: 卡片高度很短，只有"房型名/套餐名"和"2天1晚/3天2晚/价格"
   - 若线框另有共享权益/规则: J 只承载短价格卡，权益/规则按 § 2.5.1 在后方独立输出
   - 例: Figma p2 / p8
1. **左侧门店/地址/房型，右侧套餐权益** → **K** (门店权益双列)
   - 信号: 多门店信息需要集中在左列，右列是 [食][享] 等权益，不是规则列
   - 例: Figma p1
2. **房型 cell 包含 N 个独立段，每段都有自己的权益条目** → **D** (多 block 堆叠)
   - 信号: 每房型独立列 [食][玩][享]，权益不共享
   - 例: 长兴仟那 (双床房权益 vs 独栋别墅权益不同)
3. **房型 cell 多房型 + 每房型自带价格档 + 1 套共享权益** → **C** (双列纵分)
   - 信号: 左列分段列房型，右列权益对所有房型适用
   - 例: 飞猪民宿 (漪然/观源 各自价格，[住][食][享] 共享)
4. **价格 N 行 + 房型 N 行 (`\n` 分隔，1:1)** → **B** (多行表)
   - 信号: 1 价档对应 1 房型选项
   - 例: 丽江山雪畔 (山景 798 → 雪坞/望云 ｜ 雪景 1280 → 雪野/山语)
5. **价格 N 行 + 房型单段 (`/` 分隔) + 1 套共享权益** → **A** (M-to-N collapsed)
   - 信号: N 价档共享同一组房型 (任选)
   - 例: 悦慕山 (2天1晚 798 / 3天2晚 1498，房型都是 苔痕绿/水天色)
6. **价格 N 行 + 房型单段 + 权益在同 card 右侧并列** → **M**
   - 信号: header 是同一组房型名；body 左列纵向价格档，右列是该组权益；price 与 benefits 同卡，需要纵向分隔线
   - 例: Figma p11
7. **1 个共享价格 + 1 组较长房型清单 + 共享权益下挂** → **L**
   - Figma p10 归 L；典型场景是单价挂 3-6 个房型，A 的表头会显重
8. **1-N 个 tier/section（如山景/雪景）+ 多价格列 + 房型 list + 共享权益** → **E**
   - 单 tier/section 但有"山景房型"等类别名 + 多价格列也归 E (Figma p6)
9. **1-N 个 tier/section + 类别｜房型 list + 横向共享权益 + 集成规则** → **F**
10. **单档套餐 + 1-3 个 1:1 价房 + 集成全部** → **G**
11. **1-N 个独立描边卡 + header 居中显示套餐名+价格/多价格列 + 每行门店|房型 + 卡外权益/规则** → **H**
   - Figma p9 归 H，不另开新 layout
12. **区域通兑 + 三列表(区域|门店|房型) + 区域 block 跨行** → **I**
13. **目的地通兑 + 三列表(门店|套餐内容|加价规则) + grouped benefits + zebra** → **I-destination**

⚠️ **先读权益再选 Layout**: 权益结构 (共享 vs 各自独立) 是 C/D 分水岭, 不能只看价格-房型。

---

## § 4. 工作流

路由规则修改后运行 `python3 tests/test_package_route_v2.py` 与 `python3 tests/test_package_demo_harness.py`，分别覆盖关系图/registry 路由和 freeze 自动派生、退役字段拒绝。

同时运行 `python3 tests/test_pdf_html_benchmark.py`。它把 `Desktop/线框图包` 的真实 PDF 与 `Desktop/套餐` 的已完成 HTML 作为外部金标准，检查正确 layout 没有被 registry 排除；禁止用同一份 route fixture 既生成答案又验证答案。

真实 PDF + HTML 联合回放运行 `python3 tests/test_pdf_html_benchmark.py`；它从 PDF 核对 v2 关系证据，并检查选中 layout 与最终 HTML 的绑定结构。v1 计数路由回放仅保存在 `tests/legacy/`，不得作为当前门禁运行。

选择或更换 Package asset 时，独立路由门禁运行 `python3 scripts/validate_package_route_v2.py --pdf /绝对路径/source.pdf --plan /绝对路径/asset-plan.json --report /绝对路径/route-validator-report.json`。它重新读取 PDF 并核对关系证据、自动派生路由快照与最终 HTML；不信任手填 route 字段。`validate_package_route.py` 仅为旧命令别名，不承载逻辑。

1. 解析 Excel 套餐段: 定位价格/房型/套餐内容/规则 cells (§ 3 字段映射)
2. 先写 **生成前决策单**，只允许 4 句：
   - 有几个房型组
   - 每个房型组下有几个价格档
   - 权益是共享 / 右列贯通 / 每个 block 独立 / 同卡闭合
   - 规则是共享 / 每个 block 独立 / 来源明确的显式 none
   - 这一步不要先写 layout 名；先把线框结构说清楚
   - 若输入已被 full-poster 解析成标准结构，字段口径以 `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/references/package-wireframe-schema.md` 为准
3. 走 `assets/layout-registry.json` + § 0 决策表 + § 3 路由判断, 选 Layout A-N / I-destination
   - 若线框包含多个套餐组 / section / card block，**逐组独立路由**；同一套餐模块内可以交替使用不同 layout 结构
   - 每个 layout 内部的 section/card/block 数量按线框生成 1-N 个，不按 asset 示例数量补齐
4. 把 package 强制拆成 3 层分别判断：
   - `price/room`：只回答“房型和价格怎么挂”
   - `benefits`：只回答“权益挂在谁身上”
   - `rules`：只回答“规则挂在谁身上”
   - **禁止** 因为 price section 长得像某个 layout，就顺手把 benefits/rules 也一起并进去
5. 判断权益/规则作用范围 (§ 2.5.1)，决定是内嵌、右列、卡外、共享 `combined-block`，还是记录 `explicit-none` 后省略空区块
   - **不要因为选了 J/I 等不内嵌权益的 price/room layout，就丢弃线框权益**
   - 来源明确无权益/规则时不要补造，记录 `explicit-none`；字段缺失时阻断
6. 读 registry 指向的 `assets/package-*.html` 1:1 模板
   - 若是**独立 package demo**，可以保留 asset 自带的 `套餐详情` 标题 shell
   - 若是**完整海报中的 package 模块**，优先抽取 asset 的 content core；标题由 full-poster 统一注入
7. 复制 asset CSS + HTML, 替换:
   - color token `{heading}` `{accent}` per 图包气质，所有原 asset 品牌色只作为层级参考
   - 装饰字体 → 跨 module 统一 (§ 2.2)，所有原 asset 字体只作为层级参考
   - 设计手法可保留：渐变色块位置、括号 tag、描边关系、capsule 表头、zebra 行等
   - 内容文案 per wireframe (no 加空格 § 2.8)
   - **复刻检查**：生成后对照同一个 package asset 的核心 class 和层级；H-STORE-HEADER 至少保留 `.pkg-card__row > .pkg-card__room-col + .pkg-card__price-col`，其他 layout 的权益/规则必须保留各自 asset 中对应关系。
8. 拼接到 full poster, 用 DECISION LOG 注释证明走过决策表 (cite full-poster § 0 Step 4)
9. 跑 package validator（Codex 侧 manual-hook 等价层）
   - 优先统一入口：`python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py package /absolute/path/to/output.html`
   - package 独立脚本仍可用：`python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/scripts/validate_package_html.py /absolute/path/to/output.html`
   - 适用对象：`package-demo.html`、skills 下的 `assets/package-*.html`、以及任何单独 package 模块产物
   - 若 validator 报错，必须先修再交付；不要把“我记得规则”当作校验
10. 浏览器打开（只在用户需要预览时；**不要默认转 png**）

### 4.1 Codex 里的 hook 对应物

Codex 当前这套 package skill **没有 Claude Code 那种会在 Write/Edit 后自动触发的 hook**。  
因此这里的约束落地方式是：

- `SKILL.md`：规则源头 / gotcha / 决策表
- `assets/layout-registry.json`：layout 索引
- `assets/package-*.html`：视觉实现样板
- `/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py package ...`：统一 manual-hook 入口
- `scripts/validate_package_html.py`：package 独立校验脚本（与统一入口口径保持同步）

执行要求：凡是新生成或明显改动过的 package html，在交付前都要主动跑一次 validator。

### 4.2 每个 Layout 的硬约束清单

生成新 demo 时，不要只“参考 asset”。命中 layout 后，至少逐条自查以下 checklist。

| Layout | 生成前必须确认 |
|---|---|
| `所有 layout` | 先写 4 句决策单：房型组数量 / 每组价格档数量 / 权益归属 / 规则归属。先拆 `price/room`、再拆 `benefits`、最后拆 `rules`，不要一步到位先猜 layout |
| `A` | 是不是 `同组房型共享多价`；线框是否更强调“表头关系”而不是“房型 block”；房型 stack 是否整块居中+内部左对齐；price block 是否独立白底；权益是否下挂而非塞进卡内 |
| `B` | 是不是 `一组房型一个价格`；是不是独立 cells 而不是单卡；cell 内容是否居中；共享权益是不是统一下挂 |
| `C` | 左列是不是 `一组房型一个价格`；右列是不是共享权益贯通；header/body 列宽是否严格同步；不要误拆成卡外共享权益 |
| `D` | price/room 关系是不是更接近 `A`（一组房型多个价格）；线框是否更像“房型/套餐标题在上 + 多个售卖档在下”；是否存在紧贴价格档的短说明；权益是每 block 独立还是共享外挂；描边范围是 `header+price` 还是三层全包；price bar 与权益之间只用 spacing |
| `E` | 有没有 tier/类别名；权益是不是 vertical 排；价格 header 多列之间不用中线；共享权益是否放 cards 外 |
| `F` | 有没有 `类别｜房型` 结构；body 行是不是 group 居中；权益是不是 horizontal 排；header 高度是不是 78px |
| `G` | 是不是混合型单卡；price / benefits / rules 是不是都闭合在同一张 card 内；price→benefits 和 benefits→rules 两道 divider 是否都在；房型名和价格是否做视觉中线对齐 |
| `H` | header 是不是价格主导；单门店时是不是去掉左门店列；权益/规则是不是卡外；header 价格组是否按 H 的方式对齐 |
| `H-STORE-HEADER` | header 是不是来源中的门店/套餐名；第二层是不是同 row 左房型右价格；专属权益是不是留在对应 card；共享规则是不是卡组外下挂 |
| `I` | 是不是 `区域｜门店｜房型` 三列表；区域和门店是否跨行；列宽是否和 capsule 对齐 |
| `I-destination` | 是不是 `门店｜套餐内容｜加价规则` 三列表；权益是不是 grouped benefits 列；是不是 zebra；是不是无圆角无外描边 |
| `J` | 是不是只有标题+1-N 个价格；价格列是否垂直居中；价格档之间是否只靠间距不靠中线；上下 padding 是否 16px；权益/规则如存在是否外挂 |
| `K` | 左边是不是门店/地址/房型，右边是不是权益；不是 H，也不是 I-destination；右侧权益是否贯通 |
| `L` | 是不是单个共享价格；右侧是不是较长房型清单；主体是否无表头无中线；权益/规则是否外挂 |
| `M` | header 是否为同一组房型；body 是否由 1-N 个左价右益 pair block 组成；同房型差异权益是否优先追加 pair 而非拆卡；权益文案是否按 PDF/线框原文展示、未额外改写；header 外主体是否 `#FFFFFF`；左价格列是否整组居中但组内左对齐；price/benefits 是否同 card 且有纵向 divider；价格档之间是否只用 gap、不加中线；rules 是否仍在 card 外 |

### 4.3 Validator 待补项

下面这些规则已经被用户确认。已自动化的规则由 `scripts/validate_package_html.py` 和统一入口 `/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py package ...` 同步执行；剩余待补项继续优先补进 validator，而不是只靠人工目测。

| 状态 | 检查 |
|---|---|
| `done` | `J`：禁止 `border-left/right` 分隔价格档；`padding-block` 必须是 16px；价格列必须 `align-items:center` |
| `done` | `G`：必须存在 `price→benefits` divider 和 `benefits→rules` divider |
| `done` | `G`：room row 必须有统一 `min-height`，房型名必须使用中线对齐策略 |
| `done` | `H`：结构 token 检查：外描边 1px、12px 圆角、header 居中、价格组 flex-end、标准多门店行 297px/89px/内分隔线 |
| `done` | `H`：单门店语义判断：header 已含店名时禁止再渲染左侧门店列 |
| `done` | `A`：`.room-text` 必须 `display:inline-block; text-align:left` |
| `done` | `I`：区域 / 门店 / 房型列宽与内边距必须命中 `158/342/209` 结构 |
| `done` | `I-destination`：必须有 `.pkg-body` 包裹 body rows，zebra 必须挂在 `.pkg-body .pkg-row:nth-child(even)` |
| `done` | `E/F`：共享权益方向必须按 layout 校验，避免 vertical / horizontal 串用 |
| `done` | `L`：p10 硬几何、整块白底、slab 层级、绝对定位价格、底部贴齐、禁止表头/竖线 |
| `done` | `M`：p11 左价右益同卡，header/body 分隔线与 price/benefits 纵向分隔线必须存在，价格档之间禁止中线 |
| `done` | `package spacing`：日期区间 / 补差金额 / `6店通用` 等合法短语不再触发 CJK-digit spacing 误报 |
| `done` | 价格 block 内部禁止用中线区分价格档；多个价格档只能用等分、gap、padding、留白区分 |
| `done` | `L`：单个共享价格语义校验；出现多个价格档时禁止继续命中 `L` |
| `done` | 多个房型价格组 + 共享权益结构下，权益必须统一出现在 price groups 之后，不能一部分塞进 block、一部分再外挂 |
| `done` | 权益/规则括号补充说明必须有 `.paren-note` / `.benefit__paren` / `.rule__paren` 包裹，并保持同色同字号、字重粗一档 |

| 优先级 | 仍待补检查 |
|---|---|
| `P1` | `H`：权益和规则作用范围是否卡外/卡内仍需语义校验 |
| `P2` | `G/J`：价格与房型视觉对齐可考虑通过样式 presence 做近似审计，而不是只看 DOM 文案 |
| `P2` | price group 解析和 Excel 字段映射还可以继续自动化，减少复杂线框时的人工判断成本 |

---

## § 5. Gotchas (currently effective)

### 跨 Layout 通用
- ❌ **把 layout 当视觉风格分类** → layout 只表示信息结构/承载方式。最终字体、颜色、明暗、品牌气质由完整海报统一决定；只能复用设计手法（如 header bar、圆括号、描边、渐变块、capsule），不能因为选了 E 就沿用蓝色，或因为选了 H 就沿用黑色
- ❌ **把 asset 示例数量当使用门槛** → 每个 layout 的 section/card/block/row 都可独立复用，按线框实际内容渲染 1-N 个。A/B/C/D/E/F/G/H/I/I-destination/J/K/L/M 全部适用。禁止为了凑数量发明内容，也禁止因为数量少就不用合适结构
- ❌ **选了无权益 price/room layout 就不渲染权益** → 错。J/I 等只表示该结构不内嵌权益；线框有权益时必须按作用范围另起共享权益块、卡外权益块、右侧权益列或 per-block 权益
- ❌ **决策表当硬约束，数据不完全匹配就不用某 layout** → 决策表是**推荐参考**，结构形态和设计手法可独立于数据结构复用（如单房型也能用 D 的 header bar 卡片结构，只填 1 个 block）。没有用户指定时按决策表推荐，但可主动提供其它结构形态作备选
- ❌ **照搬 asset 的 header/tier 渐变色** → 渐变色块可以作为设计手法参考，但颜色必须来自完整海报主色系；不要沿用原 asset 的蓝/黑/米色，也不要随手发明新渐变。若完整海报风格更克制，可改为纯色块。cite [[feedback-no-gradients]] + 当前 layout 原则
- ❌ **把单行标题随意换行** → "套餐详情" (44px)、承担标题角色的房型名、价格label按所属family保持单行并使用对应字号阶梯；section title 44→36→30、D房型标题30→26→22、价格lab28→24→20仅在对应载体适用。F的body多房型清单不是单个标题，先同行、再在完整名称边界分行，不套标题缩字规则。(cite [[feedback-title-no-wrap]])
- ❌ **选 Layout 时先看权益样式或 block 外观** → **必须先看房型-价格绑定**：同组多价(A)、多组一价(L)、逐条价房(B/C/D)、混合单卡(G)、tier/类别(E/F)、门店/通兑(H/I/K)。之后再用权益归属决定 B/C/D 等分支
- ❌ **把所选 package 权益块的内部 padding 清掉** → 错。权益联合模块内部呼吸必须按同源 asset 保留；Package→下一模块的 100px 由 full-poster 模块入口控制。
- ❌ **用“信息较多”“视觉更紧凑”或任意 reason 把 Package A 设为 edge** → 错。默认 breathing；edge 只接受当前轮用户明确要求取消底部留白/贴边的原话授权，并冻结 `edge_authorization`。
- ❌ **给共享权益外挂块加外描边/圆角** → 错。该 asset 对齐 Layout A 的 `combined-block`，没有外框和圆角；只允许 benefits→rules 内部分隔线。
- ❌ **只有使用规则/加价规则时借用其他 package 的 rules block** → 错。rules-only 也必须从当前已选 package asset 内裁剪，保留其原有承载关系。
- ❌ **价格使用 A/B/J，权益却引用另一个 package 或 standalone shared asset** → 禁止。价格、权益、规则必须同源于本次选择的 package asset。
- ❌ 共享权益+规则 与 价格表 用 80px gap → **24px 才对** (同 module 子部分, § 2.3)
- ❌ 因为用户说"block 白色"就把权益/规则联合模块的渐变删掉 → 通常只改 price/room 主体 block 的填充；权益/规则承载区可继续用白→透明渐变，除非用户明确要求权益区也纯白
- ❌ `.combined-block--breathing` 写了白→透明渐变，却在最后追加整块不透明白色 fallback → 透明端仍然只会透出白色，视觉上等于没有渐变。白色支撑层必须限高到 `calc(100% - 240px)`，固定 240px 尾部直接透出 `posterGround`
- ❌ 价格套餐和权益之间加隔断线 / 把隔断线放在 combined-block 顶部 → 实际只有 **benefits → rules/使用政策 之间**需要隔断线；price/table/card → benefits 只留 24px 空间
- ❌ 把这条绝对化到“同一个 block 内也不加线” → 如果**价格区和权益区在同一个 card/block 里**，两者之间必须补一条 divider，先做区域切分，再谈 24px 的呼吸感
- ❌ block 外紧跟的使用日期/加价政策也再补一条线 → 不需要。block 已经把内部内容和外部文段分开了；只有 **权益模块与使用政策模块同属一个外部文段承载区** 时，才需要它们之间的隔断线
- ❌ 把这条泛化到所有 layout → 只有 `Layout G` 这类**价格、权益、规则同处一个 card** 的集成型结构，才需要“价格→权益”隔断线；独立 price block 的 layout 仍然不加
- ❌ **价格 block 内部用中间线分隔价格档** → 不需要。多个价格档用间距/留白/等分列区分，禁止在价格与价格之间画竖线或横线
- ❌ **价格字组在白色 block 里没有垂直居中** → 价格内部可以贴底，但整组价格仍要在所属 block 中垂直居中；不要只靠不对称 padding 造成视觉上偏上/偏下
- ❌ **为了让房型名和价格底线对齐，把整条价房 row 往下/往上推** → 外层 row 必须保持垂直居中；只在内层文字组合里做 `flex-end` / `line-height` / 小幅 `translateY` 微调，不能改变整行在 block 中的重心
- ❌ **为了做 J 的组内贴底，把整组价格压向上缘/下缘** → J 同样遵循“组内贴底、整组居中”；白色 prices row 负责垂直居中，`.compact-price` 只负责内部对齐
- ❌ **每行重复同一个权益类别 tag**（如多条【享】逐行重复）→ 同类别合并：一个 `.benefit__tag` + 多个 `.benefit__item`。这条适用于 J 后独立权益块、combined-block、H/K 卡外共享权益等所有共享权益结构
- ❌ 信息模块 key/value 不用 flex hanging indent → 必须 § 2.6 统一; wrap 后内容对齐 key 末字之后, 不回到 key 下
- ❌ **为了让所有 value 左边缘对齐，给规则 key 固定 144/150/168px 宽度** → 错。短标题后会形成明显空档；按 § 2.6.0 取消固定列宽，每行只留 8px。
- ❌ **规则 key/value 没有显式 gap** → 错。必须 `.shared-rule{gap:8px}`，不能靠空格字符、padding 或固定 key 宽度制造间距。
- ❌ **属于上一条规则的无标题补充说明另起空 key 行** → 错。把补充说明放入上一条 `.shared-rule__value` 内，保持该条 hanging indent。
- ❌ **为长加价规则拆第二行、缩 rules padding、固定 key 宽度或给节日短语整段 `nowrap`** → 都会制造人为换行或破坏 asset 几何。整句放在一个 value 中；保留 asset padding；日期内部如需防断仅用不可断行连字符 `‑`；必要时经记录后微调 rules 正文字号并重渲染。
- ❌ 价格只用 `align-items:baseline` 或只用 `align-items:flex-end` 就认为贴底 → 混合字体/字号时会受 font metrics 影响。必须 `flex-end` + 子 span `display:block` + `line-height` 收紧，必要时数字 `translateY(1px)` 微调，让中文和数字的**视觉底边**贴齐
- ❌ **把 `N天M晚` 压缩成 `M晚`** → package 价格必须保留线框里的天数。`2天1晚 799起` 应渲染为 `2天1晚799元起`，不是 `1晚799元起`；否则容易与 hero 上的最低价 `1晚799元起` 混淆
- ❌ **线框价格文案顺序异常也原样照搬** → package 价格展示一律规范成 `N天M晚1234元起`（线框只写晚数时才用 `N晚1234元起`）；像 `1588元起2天1晚` / `2588元起3天2晚连住` 这种写法，渲染时必须整理成统一语法后再排版
- ❌ **规则起头加 `●`** → 渲染时去掉 wireframe 原文的 `●` 前缀，跨所有 Layout 通用 (2026-06-09 用户规定, cite [[feedback-drop-rule-bullet]])
- ❌ **`.rules` 用 body/muted 色** → rules 文字色必须 = heading 色，与 `.benefit` 权益区一致，保持同模块色调统一 (2026-06-09 用户规定, cite [[feedback-pkg-rules-heading-color]])
- ❌ **生成完 package html 不做审计** → Codex 侧没有自动 hook；必须手动运行 `scripts/validate_package_html.py` 作为交付前审计

### Layout A 特有
- ❌ 用圆角 → 应该是**直角 0** (figma 真实)
- ❌ **`.room-text{text-align:center}`** 让多房型 stack 时每行独立居中 → 末行无 trailing 分隔符 (e.g. 第 3 行 `谷风大床房` 5 字 vs 前两行 `白露大床房、` 6 字) 中心点偏移, 房字不对齐。**必须** `display:inline-block; text-align:left` 整块居中 + 内部左对齐
- **默认列宽：价格 42% / 房型 58%。** `.card__head` 与 `.card__row` 必须同步使用 `42/58`，中间 divider 严格对位；禁止退回 50/50 后再靠缩字补救。
- **PACKAGE-A-ROOM-FIT-030（替代旧固定24px约定）：** 通用与东方 A 从28px开始（上限28px），加载实际字体后按28→26→24px实测，选择同一 `data-package-group` 内所有房型能放下的最大统一字号；行高1.5、左右padding18px、inline-block和内部左对齐不变。24px仍放不下必须报告，不裁切、不拆开房型名。
- 两份 A asset 都引用 `assets/package-a-room-fit.js`。拼接时必须复制该脚本并修正src或原样内联，不能只提取DOM/CSS。共享函数处理字体加载、窗口/列宽变化和文案更新；每个独立套餐组分别计算。静态校验检查脚本完整性，浏览器门禁独立复测最大字号和溢出。
- 多房型先同行，空间不足时在完整名称边界自然分行，不固定1-2行，使用 `.room-text > span{display:inline-block;white-space:nowrap}`；禁止在房型名或括号内部断行，禁止随手插入 `<br>`。
- 房型序号/楼栋括号默认统一使用半角 `()`；只有用户当前轮明确要求或原始品牌规范锁定全角时才使用 `（）`。
- A 仅用于“同一房型组共享多个价格档 + 共享权益/规则下挂”。价格/房型卡与共享权益块间距固定 24px；权益与规则必须来自同一 `package-A-yuemushan.html` asset family。

### Layout B 特有
- B 专用检查按冻结清单中每个 `package_group` 的 `package_family.layout` 启用；价格东方字体检查还要求 `variant:oriental`。未选 B 不要求 B 元素，选了 B 则逐组检查，缺根节点或子结构仍失败，不能靠删除布局标记跳过。
- ❌ 用 Layout A 的 50/50 单卡直接套 → B 也是 50/50 等宽**但每行独立 rounded cell**, 不是单卡
- ❌ 用 `<table>` HTML 标签 → 用 `<div>` flex/grid 更可控
- ❌ 房型字号 28 在 356 等宽 cell 中超长折行 → 缩到 **24px**
- **长房型的语义换行与呼吸间距：** 多房型时，每个完整房型名必须包成独立 `.room-token` 并保持 `white-space:nowrap`，只允许在房型边界换行，禁止从房型名内部断开。东方 B asset 原有的单房型 `.oriental-room` 可保留纯文本，但实测必须单行且不溢出。检查按冻结 family 找通用 `.cell--room p` 或东方 `.oriental-cell .oriental-room`，不得互相替代；多行房型 cell 必须保留至少 **12px 的实测上下呼吸间距**。通用 B 优先增高数据行，不得先缩小 24px 标准房型字号；东方 B 保留对应 asset 的字号与适配规则。

### Layout C 特有
- ❌ header 列宽用 50/50, body col 用 295/flex → **header 列宽必须与 body col 同步** (divider 对位)
- ❌ 房型名渐变 bg 长度不一致 → 渐变长度统一 = **最长价格行宽度**
- ❌ 卡外 rules 用 width = card 同宽 / 单边 margin-left:56 → **两侧 56px 对称 indent** `margin:32px 56px 0`

### Layout D 特有
- ❌ 价格分隔 `/` 用 26px PingFang → 应与 num 同字体同字号 (Fliggy Sans 42px) 视觉对齐
- ❌ 房型标题分行换行 → `white-space:nowrap` + 长标题 `--long` 修饰类缩字号 (30→26)
- ❌ 描边色用浅灰/黑透明或照搬 asset 原型色 → 用完整海报主色/heading 色低 alpha
- ⭐ **描边范围条件判断** (2026-05-25 用户规定): 当每 block 有独立 per-房型 权益时 → **描边包全部三层** (header + price + 权益, 框住对应关系); 当 block 只有 header + price (权益另集中) → 描边只包 header + price (figma 原)

### Layout E 特有
- ❌ tier name 横线用纯色 `rgba(0,0,0,0.4)` → 必须 figma SVG **渐变** (`#1688BF`→transparent), 靠近 name 端实色
- ❌ 权益用 horizontal flex (tag 左/items 右) → E 用 **vertical 排** (tag 上/items 下) + 类别间隔断线
- ❌ 括号内容 `（14:00-22:00...）` 让浏览器自然断行 → 必须 `<span class="benefit__paren">` + `display:inline-block; white-space:nowrap`
- ❌ 括号补充说明做成灰色脚注感注释 → 括号内容默认与正文**同色同字号**，但字重只比正文**提高一档**，用轻微粗细区分而不是缩小成脚注
- ❌ header 照搬 figma 蓝渐变 → 只借鉴"tier header 色块 / 可渐变"这个设计手法；实际颜色必须来自完整海报主色系
- ❌ header / tier border / 内部分隔色跟海报断层 → 同步使用完整海报 heading/accent 色及其低 alpha 变体 (色彩跟海报不跟模版, cite [[feedback-color-consistency]])
- ❌ tier card `border-radius:8` + 无描边 → 部分需求要**去圆角+加描边** (`border:1px solid {同 header bg 色}`), 描边色必须**与 tier header bg 严格同色**
- ❌ tier header bg 过深 (`#3a2818`/`#1d0d07`) → 1px 描边视觉显**黑**而非 brown。选 `#5d453e ~ #7a5a3e` 中等暖棕
- E 的 rules 自身保持透明，外层tier-benefits-module统一承载权益＋规则渐变，见PACKAGE-E-CONFIRMED-044。
- E 的完整权益模块使用外层渐变；最重色复用`--tier-body-bg`，`.benefits`和`.tier-rules`自身透明。旧benefits-only范围由PACKAGE-E-CONFIRMED-044替代。
- ❌ 把“权益”理解为只有食/享项，不包含使用规则 → E 必须使用 `.tier-benefits-module`统一包含 `.benefits` + 透明 `.tier-rules`。
- ❌ Layout E 权益类别隔断线与权益→规则隔断线长短不一 → 两者必须统一为710px容器左右各缩进24px后的662px内容宽度。
- ❌ Layout E 权益渐变比例凭观感调整 → 固定 `0-72%` 同一不透明 `--tier-body-bg`，`72-100%` 渐隐到 alpha `0`；通兑成品由 `tongdui_render_validator.py` 实测。
- ❌ Layout E 类别名仍用30px/Regular → `.benefit__tag` 统一为32px/SemiBold，比权益正文高一档且粗一档。
- ❌ Layout E 的 tier body / 权益承载区使用米色、浅绿或浅蓝等明显带色填充 → 内容区统一用白色调，默认 `--tier-body-bg:#f8faf7`；仅价格 header 保留主题色。
- ❌ Layout E 同一权益类别使用两列 grid → 所有 `.benefit__items` 必须单列纵向排列；长说明独占整行，不与另一条权益并排。
- ❌ tier block → 权益之间加显式横线 → 删除；价格/房型到权益之间只用 24-32px 空间。

### Layout F 特有
- ❌ tier row 房型 list 用 `flex:1` 占满 → row 失去"居中"性。改 row `justify-content:center` + rooms 不加 flex (自然宽度)
- ❌ header 用 `align-items:flex-end` + lab `translateY(-3px)` → `align-items:center` 简洁
- ❌ header 105px (figma 真实) → 整卡过高头重，**缩到 78px**
- ❌ 权益 vertical 排 (tag 上/items 下) → F 用 **horizontal 排** (tag 左/items 右), 与 E 相反
- ❌ sub-title `1-2晚休闲游` → 默认不渲染 (用户偏好)。如线框有则按需启用

### Layout G 特有
- ❌ sub-title "1晚休闲游" → **不渲染** (用户偏好移除)
- ❌ 价格区和权益区不做区域划分 → `G` 必须在 price rows 后加一道 divider，再进入权益区；权益区和规则区之间保留第二道 divider

### Layout H 特有
- ❌ **描边/填充色固定 `#000`** → 必须用海报风格主色，通过 CSS 变量 `var(--pkg-stroke)` / `var(--pkg-head-bg)` 等替换
- ❌ **内外描边同色** → 外描边 `--pkg-stroke` 和内分隔线 `--pkg-inner-stroke` 是**两个独立变量**，颜色不同（如外黑 + 内 #C5D8D2）
- ❌ **房型列也有背景填充** → `--pkg-body-bg` 填充**仅门店列**，房型列透明无填充
- ❌ **权益放在卡内** → 权益 + 加价政策在卡外独立块，多卡共享
- ❌ **header 用 `card__head` 双列结构** → H 的 header 是居中单行三 span（套餐名 + 价格数字 + "元"），不是"门店&房型"双列
- ❌ **header 文字用 `center` / `baseline` 对齐** → 外层 `align-items:center`（垂直居中）+ 内层 `.pkg-card__head-texts` `align-items:flex-end`，并按 § 2.2.1 收紧 `line-height` / 微调数字，确保视觉底边贴齐
- ❌ **header↔首行有描边** → `.pkg-card__head+.pkg-card__row{border-top:none}` 无描边
- ❌ **价格数字用 44px** → Figma 确认是 **48px**
- ❌ **行高 90px** → Figma 确认是 **89px**
- ❌ **门店列用 `flex:1`** → 必须固定 `width:297px`，右列 `flex:1`
- ❌ **单门店时仍渲染左侧门店列** → 标题已含店名（如"既下山·重庆2晚 可拆分套餐"）时，行内只保留 `.pkg-card__room`，**不渲染** `.pkg-card__store`
- ❌ **权益↔隔断线↔规则间距不等** → 三段**等距 24px**（卡→权益 24px / 权益→隔断 24px / 隔断→规则 24px）
- ❌ **为了凑结构补“门店房型 / 门店简称 / 标签字”** → H-STORE-HEADER 禁止补造线框外文字；房型列和价格列直接承载原文
- ❌ **把 H-STORE-HEADER 的房型和价格拆成上下两层** → 必须保留同一 row 内左右二栏，房型在左、价格在右
- ❌ **H-STORE-HEADER 价格错位/另起价格块** → 价格只能在 `.pkg-card__row` 右侧 `.pkg-card__price-col`；与 `.pkg-card__room-col` 同 row、同高、垂直居中，不进 header、不放房型下方、不放权益区。
- ❌ **H-STORE-HEADER 只借颜色不借结构** → 必须复刻 `package-H-store-header.html` 核心层级：`.pkg-card__row > .pkg-card__room-col + .pkg-card__price-col` 和 `.pkg-card__price-text` 内部 lab/num/unit 贴底关系。
- ❌ **把可使用日期/加价政策继续包进 H 专属通用权益描边 block** → rules 必须离开 H 的专属权益 block；若需要规则承载区，用 shared rules-only 渐变结构，不要改成纯白卡或裸段落
- ❌ **通用权益 block 外描边比套餐卡更细或换成淡描边** → 通用权益 block 外描边必须与套餐卡保持同主题色、同线宽
- ❌ **H-STORE-HEADER 把 `/` 放到下一行开头** → 优先把 `/` 保留在上一行，换行从 `/` 后开始

### Layout J 特有
- ❌ 来源明确没有权益/规则时，为了“完整”补一段共享业务文案 → **禁止补造**。J 的价房主体仍是标题 + 价格，但 family 外挂的 benefits/rules role 必须以显式 none carrier 保留。
- ❌ 线框有共享权益/规则时，因为 J card 本身无权益位就丢掉 → **禁止丢弃**。直接复用 `package-J-compact-price.html` 自己附带的卡外权益/规则结构，不从外部 asset 借用。
- ❌ 套用 A 的"价格/房型"双列表头 → J 没有表头；上方标题就是房型/套餐名。
- ❌ 单价格时仍强行拆左右两列 → 单价格只保留一个 `.compact-price`，居中展示。
- ❌ 多价格列之间保留 `border-left` → 删除；J 的价格 row 用 `column-gap` / padding / flex 等分形成呼吸感。
- ❌ 只调 `.compact-price` 上下 padding 来找位置 → 容易失去垂直居中。应优先让 `.compact-card__prices` 负责垂直居中，`.compact-price` 负责列内与水平居中。

### Layout L 特有
- ❌ **明明是单个共享价格 + 长房型清单，还硬套 A 的表头表格** → L 就是为这种情况准备的；不要额外补 `价格/房型` 表头
- ❌ **在左 price slab 和右 room list 中间加竖线** → L 用 gap 分区，不用 divider
- ❌ **把右侧房型文案做成居中散排** → 默认应作为一组清单左对齐，保持阅读路径稳定
- ❌ **把权益塞回 L 主体 row** → 共享权益和规则仍应下挂，别把它做成 G
- ❌ **沿用旧 p10 的 638px 窄主体** → 完整海报 Layout L 固定为 710px，与公区、房型和权益区内容宽度一致；列宽固定 `202px + 22px + 486px`
- ❌ **把 L 的 room list 保持 Semibold 600** → 多行房型清单固定 Medium 500，避免右侧文本面过重
- ❌ **把 L 的 `.combined-block` 底部 padding 清成 0** → 固定保留 34px；白→透明渐变必须在规则后继续可见，不能让规则文字贴住渐变尾部或模块边缘。默认版与东方版均适用；这是卡片内部留白，不计入模块外部 100px。完整海报不得用全局 `.combined-block` 覆盖清零，也不能以 `.rules` 的 margin/padding 替代。按最终 computed style 校验，覆盖规则出现在后面同样必须报错。
- ❌ **超长规则仍横排 key/value** → 使用 `.rule--stack`，key 在上、value 在下并留 4px 紧凑间距；短规则继续使用普通 hanging-indent 横排
- ❌ **Layout L 保留赠/游/玩等分散类别，或把不同来源类别各渲染一遍** → L 与其他 asset 使用同一全局归并规则：住→住、食→食、游/娱/礼/赠/玩/行→享；只合并类别和 carrier，权益项目原文及作用范围不得改写。
- ❌ **分号分隔的长房券规则只靠容器自然换行** → 使用 `.rule__value--semicolon-lines`，每个以 `；` 结束的原文分句独立一个子行；保留每个分号，不合并、不改写

### Layout M 特有
- ❌ 把 p11 当 D → D 是纵向 `header → price → benefits`；M 是 `header + 左价右益`，body 必须左右分栏
- ❌ 把 p11 当 C/K → C/K 的右侧权益通常贯通多个左侧房型/门店；M 的右侧权益只属于当前 header 房型组
- ❌ price/benefits 同 card 却没有纵向分隔线 → M 必须用 solid 低 alpha 分隔线划分左价右益区域
- ❌ 多价格档之间加横线 → 价格档之间仍然只用 gap / 留白，不加中线
- ❌ 多个价格档每行各自居中 → M 左价格列应把所有价格档作为一组居中，然后组内按同一左边线对齐
- ❌ body 使用灰米底或 header 延续色 → M 只有 header 可以用主题色/浅色块，header 外 section block 必须 `#FFFFFF`
- ❌ 同一房型组因为某一档多了权益就拆成重复 header 的多张卡 → 应在同一 M card 下新增一个 `price+benefits pair block`，让差异权益跟对应价格组绑定
- ❌ 为了凸显不同价格档的权益差异，主动改写/缩略/补充权益文案（如自己加“仅某价格享”）→ M 的右列权益必须按 PDF/线框原文搬运；pair 只负责绑定关系，不负责文案加工
- ❌ 把 pair 间横线误认为价格档中线 → pair 间横线用于区分不同“价格组+权益组”；单个价格列内部仍禁止价格档之间加线
- ❌ 把 rules 塞进 M card 右列 → M 右列只承载权益；使用日期 / 加价政策按共享规则在 card 外下挂

### Layout K 特有
- ❌ 把 p1 当 H → H 的 body 是门店|房型 rows，权益在卡外；K 是左门店地址房型、右权益同卡双列。
- ❌ 把 p1 当 I-destination → I-destination 右列是加价规则，K 右列是套餐权益。
- ❌ 左列门店 block 重复权益 → 权益在右列贯通；仅用 note 标明特定门店适用项。

### Layout I 特有
- ❌ **列宽随意设定** → 列宽必须对齐 capsule 表头：区域=capsule+4px(158) / 门店=capsule+8px(342) / 房型=capsule+4px(209)
- ❌ **行高固定 60px** → 行高自适应，用 `padding:12px` 上下间距，高度由内容撑开
- ❌ **区域/门店用每行 cell** → 区域 block 高跨该区域所有房型行，门店 block 高跨该店所有房型行，名称垂直居中
- ❌ **门店对应多房型时，门店名重复显示** → 门店名只显示一次，居中在 store block 内，rooms 在右侧列
- ❌ **room 行数 < store 行数时 room 不撑高** → `.pkg-store-group` 用 `align-items:stretch` + `.pkg-room` 用 `flex:1`，rooms 均分高度与 store 等高
- ❌ **门店名含括号时单行显示** → 线框中括号内容在下一行时，用 `<br>` 换行
- ❌ **store 没有上下间距** → store 必须有 `padding:12px 16px`（左右 16px），即使只有 1 个房型
- ❌ **区域间没有分隔线** → 区域间用全宽 `border-top`（跨三列 710px）
- ❌ **线框没有的内容自己发明** → 权益/加价政策等线框无则不渲染，只渲染线框有的内容
- ❌ **用 HTML `<table>` 或 `rowspan`** → 用 flex div 结构：`.pkg-region-row` > `.pkg-region` + `.pkg-region-content` > `.pkg-store-group` > `.pkg-store` + `.pkg-rooms`
- ❌ **用 `position:absolute` 定位区域 block** → 纯 flex 结构，区域 block 和 store+room 区域是 flex row 的并列元素

### Layout I-destination 特有
- ❌ **用 790px 或 710px 宽度** → 必须 **750px** 全宽，无侧边距，无圆角
- ❌ **用 capsule 圆角表头** → I-destination 必须用 **bar 表头 72px**，直角；颜色跟随完整海报 heading 色，不固定黑色
- ❌ **每行重复类别 tag**（住/食/享） → 同类别合并：一个 `.benefit-tag` + 多个 `.benefit-item`
- ❌ **类别 tag 用【】** → 必须用**冒号**：`住：` `食：` `享：` `游：` `赠：`
- ❌ **zebra 用 :nth-child 直接挂 .pkg-card** → col-head 会参与计数导致错位；必须用 `.pkg-body` 包裹所有 `.pkg-row`
- ❌ **偶数行主题色 40% 可见度** → 必须 **20%**（`rgba(108,52,31,0.2)`）
- ❌ **门店名 `·` 换行时 `·` 跟着第二行** → `·` 留在第一行：`云上草原·<br>安吉故渊居民宿`
- ❌ **门店列用普通字重** → 必须 **600 bold** + 主题色（与普通正文区分）
- ❌ **空加价规则渲染 `/`** → 留空（`<div class="pkg-rules-cell"></div>`）
- ❌ **行分隔用水平描边** → 用**列间竖线**（`border-right:2px solid` 主题色），无水平行分隔线
- ❌ **加外描边/圆角** → 无外描边，无圆角（`border-radius:0`）

---

## § 6. Archive (deprecated, 不再生效, 保留备查)

- ⏸ **Layout B Cell 用 `min-width: {最长内容宽度}` + `text-align:left`** 让短内容左对齐最长内容左边线 → **2026-05-22 用户偏好改纯居中** (`text-align:center`, 各行各自居中, 跨行视觉重心对齐)。详 § 1 Layout B "Cell 内容居中" snippet
- ⏸ **Layout B 价格全用 FliggyFont Bold Italic / DIN Alternate 35px + 全字 accent 色** 突出 → **2026-05-22 拆 lab + num**: lab 24px PingFang Regular `{heading}` 同房型色 + num 35px DIN Alternate Bold `{accent}` 保留 accent 突出

---

比较权益外观、查找“共同权益/共享权益”或调整规则排版时，读取[权益样式索引与规则排版](references/benefits-style-selection.md)。其中MOMOO偏好仅用于相似野奢通兑候选排序，正式family路由保持由内容关系决定。

## § 7. 已验证模板

| asset | Layout |
|---|---|
| `package-A-yuemushan.html` | A 悦慕山式 (M-to-N collapsed) |
| `package-B-qiuye.html` | B 楸野田园式 (1:1 multi-row) |
| `package-C-feizhu.html` | C 飞猪民宿式 (双列纵分, 权益共享) |
| `package-D-changxing.html` | D 长兴仟那式 (多 block 堆叠, 权益独立) |
| `package-E-shanxuepan.html` | E tier 卡 (multi-tier + 多价列 + 类别 vertical 共享权益 + 透明规则) |
| `package-F-wangshanxue.html` | F 类别房型卡 (multi-tier + 类别｜房型 + 横向共享权益 + 规则) |
| `package-G-conglaiman.html` | G 混合绑定单卡 (一组房型对应一价 / 一房型对应多价 + 圆括号 tag + 集成规则) |
| `package-H-heikuang.html` | H 描边卡片式 (710px 描边卡 + header 居中价格 + 每行门店\|房型 + 卡外权益/规则) |
| `package-H-store-header.html` | H-STORE-HEADER 门店标题卡式 (header=完整门店/套餐名 + 第二层房型\|价格 + 卡内专属权益 + 末尾共享权益/规则) |
| `package-I-region.html` | I 区域通兑三列表 (capsule 表头 + 区域\|门店\|房型 三列 + 区域/门店 block 跨行) |
| `package-I-destination.html` | I-destination 目的地通兑 (bar 表头 + 门店\|套餐内容\|加价规则 三列 + zebra + grouped benefits) |
| `package-J-compact-price.html` | J 短价格卡 (房型/套餐标题 + 1-N 个价格 + 卡外权益内容/使用规则完整示例) |
| `package-K-store-benefits-split.html` | K 门店权益双列 (门店/地址/房型 left + 套餐权益 right) |
| `package-L-p10-single-price-roomlist.html` | L p10 左价右房型卡 (single shared price + multiline room list + external benefits/rules) |
| `package-M-p11-side-benefits.html` | M p11 左价右益同卡 (room group header + left price column + right benefits column) |
| `package-O-room-benefits-table.html` | O 房型权益双列表，仅用于现代风格 (左房型/价格、右专属权益、底部共享权益、表外规则；用户SVG适配) |
| `layout-registry.json` | 机器可读分类索引 (文案结构信号 → layout/asset) |

---

## § 8. 范围外

- 3 层定价 (如悦慕山 1晚/2晚/3晚连住) 超过 2 行视觉验证: 等真实样本
- 价格金色定制 (非 #c8965a / #fed671): 按品牌色调整
- 表格内 hover/交互状态: 当前为静态海报, 无需

已有完整海报新增/删除 SKU 或改变绑定关系时，重新生成 source_facts_v2 并运行 full-poster 的 `scripts/prepare_package_revision.py`；不得复制旧单价卡代替重选。L 单价长房型清单新增同房型价格后，应由模型重新选择 A，并继承已确认字号和留白偏好。

### 权益类别组间距只由一处承担（PACKAGE-BENEFIT-GROUP-SPACING-043）

区分类别之间（食→享）、同类别正文条目之间、标签到正文的横向距离。三者分别沿用所选完整family，不相互替代，不全局统一为24px。类别容器已用纵向gap时，直接类别项的相邻上下margin为0；采用margin布局的family不再叠加gap。换family或主题后清理历史`.benefit + .benefit`覆盖，以最终计算样式为准，不仅检查新CSS。不要清除`.benefit__content > div + div`等同类别项目间距。

字体加载后在完整海报测量前一类别行盒底部到后一类别行盒顶部，允许1px误差。记录选中asset或批准覆盖的目标值与唯一承担者。将`scripts/check_benefit_group_spacing.cjs`导出的浏览器函数`inspectBenefitGroupSpacing(root,expectedPx)`并入现有模块复核，传入所选family的目标值；支持直接纵向flex权益carrier，其余结构返回needs-review并按本family实测，不能标记通过。该规范诊断不新增PNG导出阻断条件。
