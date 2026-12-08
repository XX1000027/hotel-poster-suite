# 东方套餐风格覆盖规范

将本规范作为 package layout 之上的视觉覆盖层。先按价房绑定、权益归属和承载关系选择 A–N layout，再应用东方风格；不得因东方风格强制改选 Layout B。

## 基准资产

- 完整可执行家族：`assets/oriental/package-A-oriental.html`、`assets/oriental/package-B-oriental.html`、`assets/oriental/package-E-oriental.html`、`assets/oriental/package-L-oriental.html`、`assets/oriental/package-N-oriental.html`
- Canonical header component：`assets/oriental-package-header-component.css`（内置 data SVG mask，避免 `file://` 外链 mask 失效）
- Portable font asset：`assets/SkyHeartClearSerifSC-Regular.ttf`
- Figma：`FVeGQSPiEWcSaenaawgsuq` / Page 2 / `东方 套餐` (`352:76`)
- 东方权益视觉参考来自同一完整资产；不得把它作为 standalone shared-benefits asset 跨家族替换 DOM。

## 强制覆盖

东方套餐按冻结清单的 `package_group` 逐组检查，每组必须恰好有一个对应根节点；不限制整张海报只能有一个分组。缺失、重复、额外或嵌套分组仍失败。`minimum_role_counts` 保持整张海报的汇总最低数量，不作为每组配额；各组的家族、内容角色归属和样式继续分别检查，不能用别组内容补足缺失的完整套餐组成。

0. 东方套餐的外框和内部分隔线以所选完整 asset 为准，不把 B 的描边结构套给其他 layout。A/B/E/N 价房正文的左右与下边为 `2px solid var(--oriental-ink)`；L 的独立价房框保留四边。A/B 的价房竖线与外框同规格；E/L 没有该竖线，不新增。N 保留右侧权益列左边的 2px 竖线，以及 asset 中的门店/规则内部分隔线；这些不是额外权益外框。权益/规则不另加包围外框，曲线 header 顶部不加穿过肩部的矩形横线。现有 `PACKAGE-ORIENTAL-STROKE-012` 在最终渲染检查中读取所选 asset 的 CSS，按实际行数对照四边与普通元素阴影；不检查伪元素装饰，不要求人工维护 class 对照表。通用家族不套用这条东方规则，仍遵循各自 asset 和现有检查。

1. 套餐 section 中每一个承担 header 语义的区域都采用基准资产的顶部轮廓。使用同一 SVG path，并横向拉伸到当前 header 宽度：

   `M14 12C14 5.3726 19.3726 0 26 0H680C687.732 0 694 6.268 694 14C702.837 14 710 21.1634 710 30V74H0V26C0 18.268 6.268 12 14 12Z`

   默认使用 canonical SVG mask 组件，通过 header 背景色映射主题；保留“左侧双曲线起肩 + 右侧双曲线落肩”的关系。不得用普通 `border-radius` 近似。多个 card/tier/block 各自有 header 时，每个 header 都应用该组件。

   最终检查保留所选 asset 的组件标记位置：A/B/E 在形状子元素上标记；已登记的东方 N 在 header 上标记，实际 mask 位于其直接子元素 `.oriental-header-shape`。两种写法都检查真实形状元素的 mask、可见性和铺满 header 的尺寸，不为了通过检查移动 asset 标记；N 写法仅按冻结清单所选完整东方 N 启用。

2. 价房主体 section 的 header 汉字 label 统一使用 `--oriental-header-font:"PingFang SC",sans-serif`，禁止使用 Sky Heart 或 Songti。header 中的价格数字继续使用 `Sky Heart Clear Serif SC`；晚数、价格单位等汉字使用 PingFang。header 之外的门店/套餐组名仍使用 `Sky Heart Clear Serif SC`；具体房型清单使用 `PingFang SC`。价格对齐和强调方式继续遵循所选 layout。

   使用 bundled `SkyHeartClearSerifSC-Regular.ttf` 声明 `@font-face`，同时声明 `--oriental-header-font:"PingFang SC",sans-serif` 和 `--oriental-content-font:"Sky Heart Clear Serif SC","Songti SC",serif`。header 非价格文案必须显式引用 header token；package 根节点可继承 content token，但价格子树、权益正文和规则正文必须按本规范显式覆盖，避免误继承。

3. 权益类别名称（如住、食、享、游、赠）必须使用 `Sky Heart Clear Serif SC`，通用颜色固定为深墨色 `--oriental-ink:#25150a`；它与规则 key 的标题棕 `--oriental-heading:#5d453e` 分工不同。除非当前项目明确要求同色，否则不得把两者合并为一个共享颜色 token。非 N 布局在类别名称后紧跟语义匹配的 icon，icon 与类别名称作为一个不可拆散的 tag group；Layout N 因高密度空间不足只保留文字类别，不加 icon；不得恢复类别后的短横线。

   `食` 使用 `oriental-benefit-food.svg`，节点必须标记 `data-benefit-icon="food"`，并固定 `transform:rotate(-45deg)`（逆时针 45°）。不得依赖临时页面覆盖调整方向。

   `玩` 使用用户确认的 `oriental-benefit-play.svg`，节点必须标记 `data-benefit-icon="play"`。东方权益类别之间的浅色隔断线固定为 `630px`，在 710px 权益承载区内水平居中；禁止继续使用旧的 550px 短线。

   `饮` 使用用户确认的 `oriental-benefit-drink.svg`，节点必须标记 `data-benefit-icon="drink"`；禁止用临时 CSS 杯形或其它近似图标代替。

   所有东方权益 icon 的最终渲染色必须为资产线棕 `#946D59`，不得继承 `--oriental-ink:#25150a`。权益→规则的深色分隔线固定为 710px 点线结构：左右各一个 5px 圆点，中间 1px `#946D59` 横线，横线距圆点 11px、opacity `.78`。禁止退化为无圆点的普通横线。

   权益正文保持所选 asset 的 PingFang 字体系统；东方覆盖不把权益正文改成 Sky Heart。当前基准使用 `PingFang SC Light 300`。

   **Layout N 空间例外：** N 的右侧高密度权益列只显示类别文字，不添加 icon；不得为了容纳 icon 压缩正文或改变 370:360 双列。此例外不影响 A/B 等其他东方家族。最终检查按冻结清单中所选的完整东方 N asset 启用例外，不能仅凭产物的布局标签跳过；其他东方家族的类别文字可为直接文本或独立标签，均检查文字后是否有同组 icon，不强制为了校验改写合法 DOM。

4. 使用规则的标题/key（如可使用日期、加价政策）必须使用 `Sky Heart Clear Serif SC`。规则正文保持 PingFang；当前基准使用 `PingFang SC Light 300`。

5. 规则正文出现按门店区分的政策时，门店名称沿用通用 `.pkg-rule-hotel[data-rule-entity="hotel"]` 语义标记，至少 600 字重，并与规则 key 同用 `--pkg-rule-key-color:var(--oriental-heading)`。门店名仍属于项目数据，不进入东方资产的固定文案；没有来源门店名时不得新增。

## 保留所选 layout

- 保留所选 package asset 的 DOM、价房关系、权益作用范围、规则归属、列宽、间距、渐变、描边和信息承载关系。
- 东方覆盖只替换本规范明确锁定的 header 轮廓、字体角色、权益类别 tag 与 icon。
- 使用其他 layout 时，读取该 layout 的完整 `package-*.html` 家族并在家族内部实施覆盖；禁止从 `assets/oriental/package-B-oriental.html` 单独抽走权益 DOM 与其他家族拼接。
- 若所选 layout 没有显式 header，不凭空增加 header；若存在 header、tier head、card head 或 column head，则应用东方顶部轮廓。

## Layout N 已登记覆盖

内容换行与规则合并继承 [Layout N 内容适配](layout-n-flow.md)，不另建东方逻辑。下文逐SKU闭合不要求重复相同规则；价房与权益的合并条件不限制规则的独立去重。价格摘要先语义换行，不把长适用范围强制单行；其余角色字体不联动改变。

- 使用完整家族 `assets/oriental/package-N-oriental.html`，不得继续从基础 N 文件与东方 B 片段拼装。
- 卡外价格摘要承担本 layout 的标题层级，固定使用 `--oriental-title-font:"Songti SC","STSong",serif` 与 `--oriental-heading`，不使用 Sky Heart；具体价格、晚数与摘要内容只从当前项目来源替换，不进入资产规范。
- Layout N 门店名允许使用由 `--oriental-heading:#5d453e` 派生的低透明棕色渐变；禁止继承基础 N 的绿色 `rgb(49,88,69)` 或其他非东方主题填充。
- 790px 标准画布保持 section 两侧 30px、card 730px；窄于标准画布时，外层宽度、上下 padding、section 左右边距、标题字号和双列内容 padding 使用有上下限的 `min()/clamp()` 自适应。双列仍保持 `370:360` 比例，不得因窄画布改成上下堆叠。
- `370px / 360px` 是标准画布的名义分栏，不是所有宽度下固定不变的像素值。东方 N 的 card 使用 `width:min(730px,100%)`；head/body 同用 `minmax(0,370fr) minmax(0,360fr)`，正文描边计入外框后在剩余宽度内按比例分配。价格摘要字号和双列内边距按 section 实际可用宽度 `cqw` 配合 `clamp()` 收缩；价格档保持完整，放不下时只在价格档之间折行，双列始终不堆叠。header 两列之间不出现白色分隔线；真正的结构分隔线位于正文 `.pkg-dense-right` 左侧。
- 每个 SKU 独立闭合价格摘要、门店房型、权益与规则；只有来源明确证明房型及权益完全相同时才允许合并。
- 资产只使用“示例甲店/示例乙店”等中性占位。真实门店名、房型、价格、权益、日期和加价说明均属项目数据，禁止登记为东方 N 固有内容。

## HTML 记录

在 package 根节点写 `data-package-style="oriental"`。`data-style-variant="oriental"` 是完整海报根节点的全局主题开关，只能由 Full Poster 写入 `.poster`，Package 不得占用。在 `ASSET-SOURCE` 的 `adapted:` 中记录：选用的 layout asset、应用东方覆盖规范、任何用户授权的属性级例外。

为跨 A–N layout 校验，必须给实际节点写统一语义角色，不依赖某个 layout 的 class 名：

- 每个现有 header：`data-oriental-role="header"`，内部包含核准 SVG path。该角色只锁定 header 几何；若 header 仅承载价格，不强制其字体。header 内存在非价格标签时，给标签另加 `price-room-copy`。
- 价房主体的非价格文字：`data-oriental-role="price-room-copy"`。
- 每个权益类别 tag：`data-oriental-role="benefit-tag"`。
- 每组权益正文容器：`data-oriental-role="benefit-body"`。
- 每个规则标题：`data-oriental-role="rule-key"`。
- 每个规则正文：`data-oriental-role="rule-body"`。

完整海报的 `asset-plan.json.preflight.package_style` 必须冻结 `id:"oriental"`、本规范文件、canonical header component、bundled font asset 及以上角色的预期数量。未声明风格、声明东方但缺根属性、角色数量不符、字体角色错误或任一 header 组件错误都必须阻止交付。


## Layout A 列宽与价格留白复核（2026-10-28案例）

素隐伴山首次出现价格贴边，是合成时为长房名把资产42%/58%擅自适配为30%/70%，只检查房型能否放下，未同时复核最长价格。710px表格中价格列由约298px减至213px；资产价格列左右padding为0，依赖列宽与居中布局提供留白，四位数价格于是几乎贴到分隔线。11px的两行gap又使窄列更显拥挤。这是适配失误，不是42%/58%原模板自带相同问题。

复用默认先保留资产列宽。确需改列宽时，在字体加载后同时测量所有完整价格短语（晚数＋数字＋单位＋内部gap）和最长房型，检查左右边界的实际留白、两行价格间距及表头分隔线对齐。“没有overflow”不代表视觉留白足够。不能只让房型通过就压缩价格列；任何调整仍逐属性登记原因。

本项目后来使用35%/65%、两行价格gap24px、价格短语内部gap8px，获得用户继续审阅的版本。这些是本项目适配值，不将35%当作所有A布局默认。新价格位数、房名长度或字体变化时重新测量；两个列区无法兼顾时重新评估兼容的完整package family，不单独挪用其他family的价格或权益。

本节是现有内容适配的复核说明，不新增固定像素门禁或宣称已有机器检查能自动判断视觉舒适度。
