---

历史资产仅在用户明确复刻时启用；新照片适配同样执行[标题避让建筑与参考对照](../photo-aware-spacing.md#参考对照与标题避让建筑2026-11-05)。旧照片、蒙层或构图例外不能授权新项目标题压建筑。历史文件不自动改为active。
name: hotel-poster-hero
description: >-
  Load when user wants to generate the 头图 (hero) of a Chinese hospitality promotional H5 poster from an Excel wireframe and image package. Supports the validated A/B/C/E/F/G/H/I/J HTML hero layouts, generated-hero topbar composition, and legacy template reproduction. Triggers include "做悦慕山样式的头图", "套头图模板", "排海报头图", and "出 hero". Not for non-hospitality or full-poster orchestration.
---

# Hotel Poster Hero（酒店/民宿海报头图）

照片底图长度或构图空间不足时，执行[共用扩图规范](../photo-aware-spacing.md#底图比例与主动扩图)：用户已授权直接 AI 扩图，先补足底图再排版，不用镜像、非等比拉伸或重复图片拼接替代。所有布局及变体沿用；纯裁切可满足需求时无需扩图。

**机器门禁：** 生成或修改本模块前读取 `references/gate-contract.json`。Harness 会从命中的 asset 路径自动发现并冻结该 contract。新增任何“必须/禁止”硬规则时，必须同步增加唯一 rule id、机器 checker、可执行 assert（如适用）和负例回归；缺一项则本 Skill 未完成。

只生成头图（hero）这一段。其余 4 个模块（套餐详情 / 公区 / 房型 / 购买须知）走对应 module skill。

**当前职责分层（2026-07-07）：**
- 若用户要 **AI / touring 头图 prompt**，优先使用 `touring-hero` skill；本 skill 只提供 hero 结构边界、topbar 叠加边界和历史 HTML asset 参考。
- 若用户要 **HTML hero asset / 老模板复刻**，才使用下方 A-J layout token。
- 不要把 HTML asset 的像素级规则直接写进 touring prompt。尤其是：HTML 模板里的 gradient price bar、标题单行硬约束、旧 tags 坐标，不等于 AI prompt 必须这样做。
- touring prompt 的当前有效规则见本文件 § 5「Touring prompt 当前有效约束」以及 `touring-hero/SKILL.md`；两者冲突时，prompt-only 链路以 `touring-hero` 为准。

---

## § 0. Layout 路由（按内容 / 品牌气质选）

**优先级：用户明确指定的 layout / reference > 已注册 layout 的内容匹配 > 自动风格路由 > 通用回退。** 用户说“有刻线的那个”“用某个 style”或指向 reference / golden example 时，必须先解析为对应的注册 layout id，并完整读取其 asset、contract 与 reference；不得再由图片气质或主体位置改选其他 layout。`hero-A-yuemushan.html` 等 HTML 文件只是可复用的底层 DOM scaffold，不等于最终视觉 layout，二者必须在 asset plan 中分栏记录。没有明确指定时，才完整检查本节A-J和 `touring-hero/references/hero-template-routing.md` 中已注册候选；只有候选全部存在明确冲突时才回退通用方案，并记录逐项拒绝原因。

`natural-retreat__subject-center__ruled-title-editorial` 不允许使用历史 SVG 坐标。每次替换 Hero 或标题后，先把当前可见标题 bbox 写入 `preflight.hero_ruled_overlay.title_bbox_px=[x0,y0,x1,y1]`，再让闭合框四边直接贴合 bbox，间距为0，不保留可见留白。地址右边与下边分别从本次框的右边和上边推导；不得复制上一个项目的 `top/right`。详细数值以该注册 layout 的 `layout-contract.json` 为准。

| 数据 / 气质特征 | 选 Layout |
|---|---|
| 自然主题、大背景沉浸、3 个中英 tag | **A 悦慕山式** |
| 古风/雪山/中式品牌、`「」` brackets 标题、需"价格强调色块" | **B 从来漫式** |
| 双语文化品牌、巨字蓝标题、价格条 figma 真实 SVG 渐变 | **C 未迟·山下四时式** |
| 单字分置标题（如"弗居"2 字、"无邪居"3 字）+ 中央 location/price 框 | **E 弗居式** |
| 3-4 字标题左上铺开+左竖列地点（中文逐字纵排）+ 右侧 vertical tags | **F 山雪畔式** |
| 主标为 SVG 美术字 (含中英文+副标层叠)、海岛/野奢自然图包、需顶左品牌 logo | **G 三亚神秘岛式** |
| 大号草书英文叠中文品牌名、英文/中文均可变、海岛/野奢自然图包 | **H hidden草书叠中文式** |
| 中文网格 (2字/行) + 英文居中叠加 + 整体斜体变形 | **I 斜体网格式** |
| 极简线框 (4条不对称渐隐线围标题) + 仅顶部 overlay + 无价格/tags | **J 自适应线框式** |

`D` 望山雪式（双行巨字描边）暂未沉淀（需求出现时再补）。

---

## § 1. 各 Layout 详细规格

每个 Layout = 形态描述 + 完整 token + 关键约束。**asset 1:1 cite figma**，渲染时按图包气质替换 color token。

### A. 悦慕山式 (Frame 66)

asset: `assets/hero-A-yuemushan.html` (cite figma `FVeGQSPiEWcSaenaawgsuq` node `83:2`)

**形态：** 全幅 bg 沉浸 + 巨字白标题居中 + figma 真实暗 gradient 价格条 + 3 横向居中 tags。

| 元素 | spec |
|---|---|
| 容器 | 790×1086, bg fallback `#1a1410`, 全幅 bg image cover |
| 顶右地点 | 28px PingFang Medium 白, top:36 right:56 |
| 主标题 | `Songti SC Regular` 白居中, top:150 + text-shadow `0 4px 4px rgba(0,0,0,0.3)`; **字号按字数分档 3字 180 / 4字 140 / 5字 110** |
| 价格条 | figma 真实**暗 gradient bar** 345×60, top:380 居中, `linear-gradient(90deg, rgba(58,58,58,0) 3.7%, rgb(33,33,33) 22.2%, rgb(33,33,33) 72.9%, rgba(58,58,58,0) 96.7%)` + box-shadow |
| 价格 lab | 27px Songti 白 |
| 价格 num | **43px DIN Alternate Bold `#fed671`** gold |
| 3 tags | top:1000, **`justify-content:center + gap:32 + padding:0 20`** (横向 group 整体居中, 不 spread to edges) ⭐ 2026-05-22 改 |
| Tag CN | 32px Songti SC Bold 白 (**按总字数阶梯缩** 32→28→26→24 防溢出) |
| Tag EN | 14px Helvetica opacity 0.7 |

**关键约束：**
- ❌ tags 用 `justify-content:space-between` spread 到边缘 → 改 `center + gap:32` (长 CN tag 18+ 字会推到 poster 边外溢出)
- ❌ tag CN 固定 32px 不缩字号 → 总字数 > 14 字时 32×N + gap + padding 会超 790, **必须按总字数阶梯缩** + 配 `.poster overflow:hidden` 兜底
- ❌ 标题用 wireframe 全名 (e.g. 「泉州也宋·悦源行邸酒店」) → 用 § 3 取名规则 3-5 字 brand short; 标题处英文副名 (Maison Fontainejoie 等) 不渲染

### B. 从来漫式

asset: `assets/hero-B-conglaiman.html`

**形态：** 居中 `「」` brackets 标题 + **红橙数字色块覆盖价格**（无圆角、四边一致超出）+ 顶右地点装饰 + 底部圆括号 tag。

| 元素 | spec |
|---|---|
| 容器 | 790×1064, bg image cover, `linear-gradient(180deg,rgba(0,0,0,.2)→.45)` overlay |
| 顶右地点 | `丽江·白沙古镇` 28px PingFang Medium `#fffadc` + 菱形装饰 (`linear-gradient(135deg,#ff9d4d,#ff7736)` clip-path 菱形) |
| 主标题 | 110px Songti `#fffadc` 居中 `「」` 包裹, top:130 + text-shadow |
| 价格 lab | 34px PingFang 白 |
| 价格 num | 40px DIN Alternate Bold 白 |
| **价格数字色块** | 红橙渐变 `linear-gradient(90deg,#ff7a3a 0%,#ff4800 100%)` 矩形 `inset:-4px` 四边一致超出, **无圆角** |
| 底部 3 tags | `justify-content:space-between` (3 tag spread; B 与 A 不同), top:814 padding:0 50 |
| Tag EN | 32px PilGi 手写 `#ff7736` 居右 |
| Tag CN | 28px PingFang `#fffadc` 包圆括号 `( )` 32px `#fff9d8` |

**关键约束：**
- ❌ 圆括号 `( )` 用 absolute `top:24px` 单独定位 → CN inline-flex baseline `gap:4` (同 line-box)
- ❌ EN 居中/左对齐 → **右对齐**, CN 行宽决定 EN 对齐边
- ❌ EN 与 CN `margin-bottom: 6/8/12` → 收紧到 `0` (EN 紧贴 CN 上)
- ❌ 顶右地点 `transform:rotate(18deg)` 复刻 figma → 水平放置 (旋转散漫)
- ❌ 价格 lab 与 num `gap:4px` → **14px** 才喘气

### C. 未迟·山下四时式

asset: `assets/hero-C-weichi.html`

**形态：** 双语文化品牌, 居中巨字蓝标题 + figma SVG 黑渐变价格条 + 无 icon tag。

| 元素 | spec |
|---|---|
| 主标题 | 100px FliggyFont Bold `#4a60b2` 居中 **无 text-shadow 描边** |
| 价格背景 | figma SVG 真实渐变 (**精确 cite SVG, 不臆造**): `width:394; height:52; bg:linear-gradient(to right, rgba(9,25,11,0) 0%, rgba(9,25,11,0.9) 29.18%, rgba(9,25,11,0.9) 69.30%, rgba(9,25,11,0) 100%); mix-blend-mode:multiply` |
| 价格层级 | **背景层 + 文字层必须分离** (不同 z-index), 否则 mix-blend 把文字也乘暗看不清 |
| 价格 lab | 30px ChillDINGothic Medium `#fffde8` cream |
| 价格 num | 44px ChillDINGothic Bold `#6bfff9` cyan |
| 顶右地点 | 30px ChillDINGothic SemiBold `#fffde8` + pin 图标 |
| Tag | 仅 `（中文）` 30px ChillDINGothic SemiBold `#fffde8`, **无 `*` icon** (figma 真实有 `*` 80px cyan 但默认舍弃, 按需启用) |

**关键约束：**
- ❌ 看到 figma 同位多层文本就臆造 text-shadow 描边/stroke → C 标题 figma 是 3 层"蓝/黑/蓝" 同位叠加但 rendered 为单层蓝 (figma 内部冗余或微偏移)。**默认无描边**, 看视觉再加
- ❌ 价格背景自己估渐变值 → 必须 cite figma SVG `<linearGradient>` 真实 stops 抄成 CSS (SVG `stop-opacity` 落到 CSS rgba alpha)
- ❌ 价格 `mix-blend-mode:multiply` 直接套含文字容器 → 文字被乘暗看不清, **背景与文字拆 2 个 absolute layer 不同 z-index**
- ❌ Tag 带 `*` / icon / 装饰 → 默认不加, 用户主动要求才启用

### E. 弗居式

asset: `assets/hero-E-fuju.html`

**形态：** 单字分置 (弗 ... 居) + 中央 location/price 框 (vertical center 对齐大字) + 左侧 vertical 3 tags。

| 元素 | spec |
|---|---|
| 容器 | 790×960, bg fallback `#1a1410`, bg image cover + 顶部 280px 渐变蒙版 `linear-gradient(180deg,rgba(0,0,0,0.45) 0%, rgba(0,0,0,0) 100%)` 暗化让白字可读 |
| 单字 | 150px Songti SC (fallback SimSong) 白 + drop-shadow `0 4px 8px rgba(0,0,0,0.4)`, 2 字 (弗/居) 分置 align-items:center |
| 中央块 | `width:194; height:150; flex column justify-content:center align-items:center` 强制内容垂直居中与大字对齐 |
| 中央 location CN | 22px PingFang 白 |
| 中央 location EN | 12px PingFang Medium 60% opacity |
| 中央 divider | 1px × 180, 颜色与 price num 一致 (同色强调), 上下 margin 14 |
| 中央 price lab | 24px PingFang 白 (translateY -2) |
| 中央 price num | 28px DIN Alternate Bold `#f56513` 橙 |
| 左侧 3 tags | top:443 left:66 flex column gap:69 |
| Tag CN | 28px Songti SC 白 包圆括号 `（）`, margin-bottom:10px |
| Tag EN | 14px Helvetica 50% opacity, `margin-left:28` (= `（`全宽 at 28px, EN 左边线对齐 CN 首字) |

**关键约束：**
- ❌ 中央块 `margin-top:24` 硬偏移让其与大字"看起来居中" → `align-items:center` + 中央块 `height:150` 内部 `flex justify-content:center` 强制几何居中
- ❌ 大字 `align-items:flex-start` 横向 → 必须 `align-items:center` 三子元素(弗/中央/居)垂直居中

### F. 山雪畔式

asset: `assets/hero-F-shanxuepan.html`

**形态：** 3-4 字标题左上铺开 + 左竖列 (装饰线 + 单字纵排地点) + 价格独立定位 + 右侧 vertical 3 tags。

| 元素 | spec |
|---|---|
| 容器 | 790×1000, bg fallback `#1a1410`, bg image cover + 顶 overlay |
| 主标 | 3-4 字独立 `<span>`, **200px Songti SC Bold 白** (figma 219.59 缩到 200 给右留 ~150px), 容器 `position:absolute; top:36; left:40; display:flex` 左对齐自然贴 (不 justify-content:space-between) |
| 左竖列 | `top:312; left:38; flex column align-items:flex-start; gap:16`; 含装饰线 + 地点 (价格独立定位见下) |
| 装饰线 | 1px × 140, `rgba(255,217,178,0.8)`, margin-left:15 |
| 单字地点 | 每字独 `<span>`, 30px PingFang Regular `#ffd9b2`, 如 `云/南/·/丽/江/白/沙` 7 字 |
| **价格 ⭐** | **独立绝对定位 `top:772; left:38`** (与末 right tag 同 Y 线 — 锁住地点字数变化不影响价格 Y, 2026-05-22 用户规定); display:flex baseline gap:6 |
| 价格 lab | 30px PingFang Medium 白 |
| 价格 num | 40px DIN Alternate Bold `#ffd9b2` cream |
| 右侧 3 tags | `top:552; right:40; flex column gap:62` |
| Tag CN | 28px PingFang 白 包圆括号 |
| Tag EN | 14px Helvetica 50% opacity, `margin-right:28` (= `）`全宽 at 28px, EN 右边线对齐 CN 末字) |
| 配套英文 | 价格**不带** YUNNAN·LIJIANG 配套英文 (用户偏好删) |

**关键约束：**
- ❌ 标题 `justify-content:space-between` 让 3 字铺满全宽 → 字号小 + 左对齐自然贴, 右留 150-200px 空间
- ❌ 标题字号缩太小 (130-150) → **200px** 才有视觉重量
- ❌ 价格嵌套 `.hero__left` flex column 底部 → 地点字数变化让"价格在列底"Y 不固定。**必须**价格独立绝对定位 `top:772; left:38` (top:772 = last tag start Y = 552 + 2×(48+62))
- ❌ 价格 `align-items:flex-end` → baseline 对齐让混合字号 lab/num 视觉底齐
- ❌ 侧边 tag EN 对齐 `）` 整体右边线 → 必须对齐 **CN 文字本体** (跳过括号全宽), `margin-right:28` (= 28px CN 字号下 `）`全宽), EN `opacity:0.5` 副标层级

### G. 三亚神秘岛式

asset: `assets/hero-G-sanya-shenmidao.html`

**形态：** 与 A 同源 (全幅 bg 沉浸 + 3 横向 tags) 但主标题改 SVG 美术字 + 价格挪底部贴口号无 bar + 顶左品牌 logo + 双 overlay 暖棕替代纯黑。适用 SVG 标题资产已就绪 (含中文主+英文副+tagline 三层排版) + 海岛/野奢自然图包。

| 元素 | spec |
|---|---|
| 容器 | 790×1086, bg fallback `#1a1410`, 全幅 bg image cover |
| **顶/底双 overlay** | 上下各 925 高暖棕渐变 `linear-gradient(180deg/0deg, rgba(58,40,24,0.30)→0)` (色值由图包定, [[feedback-color-consistency]]; 不用纯黑) |
| **顶左 logo** | 品牌 logo image, `top:31 left:56 height:39 width:auto` |
| 顶右地点 | 28px PingFang Medium 白, top:36 right:56 (仅地区 2 字, 无「」brackets per 用户偏好) |
| **主标题 SVG** | `<img>` 而非文本; `top:100 left:50% translateX(-50%) width:720`; SVG 内含中文主+英文副+tagline + 自带 drop-shadow filter (CSS 不再额外加) |
| **价格 (底部贴口号变体)** | `bottom:140 left:70` 绝对定位贴底; 无 fill, transparent + `text-shadow:0 2px 6px rgba(0,0,0,0.5)` |
| 价格 lab | `Songti SC Bold 32px` 白 (与 tag `.cn` 同字体同字号, 视觉一脉) + `transform:translateY(-3px)` 补偿 Songti 下伸笔画 |
| 价格 num | `DIN Alternate Bold 50px #fed671` gold |
| 价格对齐 | `align-items:baseline + gap:6` (居中 bar 变体是 8-14px) |
| 3 tags | `bottom:60 justify-content:space-evenly` (距底 60 比 A 的 ~34 更松, 给底部价格留呼吸) |
| Tag CN | 32px Songti SC Bold 白 包圆括号「（）」(总字数 ≤14 用 32, 超字数按 A 字数阶梯缩) |
| Tag EN | 14px Helvetica opacity 0.7 |

**关键约束：**
- ❌ 主标是大 SVG 美术字时仍套居中 gradient bar (A 默认) → 占位重复 + 抢空间, **必须**改"价格挪底部贴口号同列 + 删 bar"
- ❌ 底部价格 lab 用 A 居中变体的 27px PingFang → **必须** Songti SC Bold 32 与口号同字体同字号, 否则两段视觉脱节
- ❌ 底部价格 `left` 用 space-evenly 纯算式位 (`(790-3×tag_w)/4 ≈ 54`) → Songti SC 全角括号「（」墨色相对 bbox 左 ~+16px (可见括号在 bbox 右), 算式位 `+16 = 70` 才视觉对齐 leftmost tag 首字
- ❌ 底部价格 `align-items:flex-end` 或 baseline 不补偿 → Songti 中文字底有 ~3-4px 下伸笔画, 纯 baseline 让 "晚/起" 视觉底低于 DIN 数字; **必须** baseline + lab `translateY(-3px)` 上推补偿 (此 trick 适用所有 hero 中文+DIN 数字混排底齐场景, 不止 G)
- ❌ overlay 用纯黑 `rgba(0,0,0,.3)` → 与图包暖棕色调脱节, **必须**改图包定色 (此例 `rgba(58,40,24,.30)` per [[feedback-color-consistency]])
- ❌ SVG 主标题外加 CSS `text-shadow` 或 `filter:drop-shadow` → SVG 内已有 `<filter>` 阴影, 重复加导致双阴影/模糊
- ❌ SVG 内 `<g transform="translate()">` 调位时未同步扩 `<filter>` region (`x/y/width/height`) → 移动后阴影被原 filter 框裁切丢失边角

### H. hidden草书叠中文式

asset: `assets/hero-H-hidden.html` (cite figma `FVeGQSPiEWcSaenaawgsuq` node `91:25`)

**形态：** 与 G 同源 (全幅 bg 沉浸 + 底部贴口号价格 + 3 横向 tags) 但主标题改纯文本: 大号草书英文在上 + 中文品牌名在下, flex column 居中层叠。英文/中文内容均可替换, 自动水平居中。

| 元素 | spec |
|---|---|
| 容器 | 790×1086, bg fallback `#1a1410`, 全幅 bg image cover |
| 顶/底双 overlay | 与 G 一致: 上下各 925 高暖棕渐变 (色值由图包定) |
| 顶左 logo | 与 G 一致: 品牌 logo image, `top:31 left:56 height:39` |
| 顶右地点 | 与 G 一致: 28px PingFang Medium 白, `top:36 right:56` |
| **主标题容器** | `position:absolute; top:100; left:50%; transform:translateX(-50%); display:flex; flex-direction:column; align-items:center` |
| **英文 (上)** | `240px Bickham Script Pro #f3804b` 橙, `letter-spacing:24px`, `padding-left:24px` (补偿尾随 letter-spacing 视觉偏移) |
| **中文 (下)** | `96px Source Han Serif SC SemiBold` 白, `margin-top:-120px` (固定层叠间距, 英文笔画穿过中文), `position:relative; z-index:1` (中文在英文之上) |
| 价格 / tags | 与 G 完全一致 (底部贴口号变体) |

**关键约束：**
- ❌ 英文用 absolute 定位 + 固定 left → 内容变化后不居中。**必须** flex column `align-items:center` 让两行都自动居中
- ❌ 英文有 `letter-spacing` 但不补偿 → 视觉偏左。**必须** `padding-left` = letter-spacing 值 (per § 2.1 规则 7 变体)
- ❌ 中文 `margin-top:0` 或正值 → 英文和中文分离, 失去层叠穿插效果。**必须** `margin-top:-120px` 让英文草书笔画自然穿过中文区域
- ❌ 中文不加 `position:relative; z-index:1` → 英文笔画遮挡中文。中文必须在英文之上
- ❌ 标题 `top` < 70px → 与顶部 logo 太近缺呼吸 (per § 2.1 规则 5)

### I. 斜体网格式

asset: `assets/hero-I-skew-grid.html` (cite figma `FVeGQSPiEWcSaenaawgsuq` node `91:40`)

**形态：** 与 G/H 同源 (全幅 bg 沉浸 + 底部贴口号 + 3 横向 tags) 但主标题为斜体网格: 中文限宽强制每行 2 字形成网格 + 英文草书居中叠加 + 整体斜体变形。适合 4/6 字品牌名 (2×2 或 2×3 网格)。

| 元素 | spec |
|---|---|
| 容器 | 790×1086, bg fallback `#1a1410`, 全幅 bg image cover |
| overlay / logo / loc | 与 G/H 一致 |
| **主标题外层** | `position:absolute; top:140; left:50%; translateX(-50%)` |
| **主标题内层** | `flex column align-items:center` + `transform: scale(1.1) rotate(-15deg) skewX(-15deg) scaleY(0.97)` |
| **中文** | `Source Han Serif SC Light 115.2px/180px` 白, `width:235px` (强制 2 字/行), `text-align:justify` |
| **英文** | `Brittany Signature 60px #fffc57` 黄, `position:absolute; top:50%; left:50%; translate(-50%,-50%)` 居中叠加 |
| 价格 / tags | 与 G/H 完全一致 |

**关键约束：**
- ❌ 斜体变形应用在单个文本上 → **必须**应用在包裹中英文的 `.hero__title-inner` 容器上, 英文 absolute 定位在内层, 随容器一起变形
- ❌ 中文不限宽 → 所有字排一行失去网格效果。**必须** `width:235px` (≈ 2 字宽) 强制换行
- ❌ 中文 `text-align:center` → 2 字/行居中时字间距不均。用 `justify` 让每行 2 字均匀撑满宽度
- ❌ 5 字品牌名 (如"三亚神秘岛") 用 2 字宽会出现末行 1 字孤字 → 视觉可接受, 或调 width 为 3 字宽 (~353px)

### J. 自适应线框式

asset: `assets/hero-J-line-frame.html` (cite figma `FVeGQSPiEWcSaenaawgsuq` node `91:13`)

**形态：** 极简变体 — 4 条不对称渐隐装饰线围成几何框架 + 居中标题 + 右上小地名。无底部价格 / 无 tags / 无 logo。线框随标题字数自适应缩放。

| 元素 | spec |
|---|---|
| 容器 | 790×1053 (非 1086), bg fallback `#1a1410`, 全幅 bg image cover |
| overlay | **仅顶部** 925 高 `linear-gradient(180deg, rgba(0,0,0,0.30) 0%, transparent 72.1%)` (无底部 overlay) |
| **线框容器** | `position:absolute; top:40; left:50%; translateX(-50%); height:470; padding:0 20px` — **宽度由标题文字撑开**, padding = V 线与文字间距 20px |
| **标题** | `Source Han Serif SC Medium 84px/1.6` 白, `padding-top:81px` 在流中撑宽 frame, `text-align:center; white-space:nowrap` |
| **地名** | `PingFang SC Medium 22px` 白, `top:44 right:11` (右端距右 V 线 11px) |
| **上横线** | `left:-85px; top:80; width:calc(100% + 85px + 23px); height:1px` — 左延 85, 右延 23 |
| **下横线** | `left:-30px; top:215; width:calc(100% + 30px + 140px); height:1px` — 左延 30, 右延 140 |
| **左竖线** | `left:0; top:-19; width:1px; height:331px` |
| **右竖线** | `right:0; top:12; width:1px; height:458px` |
| **线条样式** | 两端渐隐 taper: `linear-gradient(方向, transparent 0%, #fff 10%, #fff 90%, transparent 100%)` |

**自适应规则：**
- 标题字数变 → frame 宽度变 → V 线跟随 → H 线 `calc(100% + N)` 自动拉长
- 地名长度变 → 右端始终距右 V 线 11px (absolute right:11)
- Y 坐标全固定 (单行标题, 高度不变)

**关键约束：**
- ❌ 线框固定宽度 (如 685px) → 字数变化后线与文字间距不一致。**必须**用 padding + calc 自适应
- ❌ 线条用纯色 1px → 失去 Figma 原 width profile 两端变细效果。**必须**用 gradient 两端渐隐
- ❌ 线条对称排布 (4 线等长/等距) → 失去设计感。保持原 Figma 不对称延伸量 (85/23/30/140)
- ❌ 加底部 overlay / 价格 / tags → J 是极简变体, 不含这些元素

---

## § 2. 跨 Layout 共通约定

**所有 layout 都必须遵守** (不重复写在各 Layout token 表里)。

### 2.1 视觉对齐 7 条规则 ⚠️ 核心 taste

**与 Figma 像素 1:1 复刻的最大区别。** Figma 坐标值是参考, 不是命令——设计师在 Figma 里也是凭感觉摆位置。

1. **同行不同高度元素用 flex `align-items:center` 不是相同 `top`**
   场景: 顶部 logo (65高) + 「四川·甘孜」(28高) 共一行
   反例: 两个都 `top:36` → 视觉错位

2. **混合字号文本"对齐"用 `align-items:flex-end` 不 baseline**
   场景: 价格条 `1-2晚 798 元起` (30+48+30 混排)
   反例: `baseline` → 中文小字看起来浮起来

3. **必要时配 `transform:translateY(-Xpx)` 微调让视觉底齐**
   场景: 规则 2 后中文部分还差 2-3px 才贴齐数字底沿 → 中文 `translateY(-3px)`

4. **关键内容 (标题/价格/章节名) 默认水平居中到海报中轴**
   做法: `left:50% + transform:translateX(-50%)`, 不要硬编码 `left:288px`

5. **Figma 给的 top 太挤, 主标题与顶部元素之间 ≥70px 呼吸**
   场景: 原 Figma 标题 `top:79`、顶部 `top:36` → 仅 15px → 标题下移到 `top:150` 量级

6. **大标题 (≥80px) 必须加 `letter-spacing: 0.04~0.08em`**
   原因: 中文字形繁简差异大 (如"悦慕山"中"慕"密"山"疏), 默认零字距 → 视觉间隙不均

7. **加了 `letter-spacing` 的居中元素要补偿尾随空白**
   原因: letter-spacing 在最后一个字后也加一段尾距, 仅 `translateX(-50%)` 视觉偏左
   做法: `transform: translateX(calc(-50% + Xem))`, X = letter-spacing/2

### 2.2 字体系统

| 用途 | 主字体 | fallback |
|---|---|---|
| 装饰大标题 (≥80px) | `Songti SC` / `FliggyFont` / `SimSong` | `STSongti-SC-Regular`, `STSong`, `serif` |
| 中文正文 | `PingFang SC` | `-apple-system`, `sans-serif` |
| 数字 (价格/面积) | `DIN Alternate` Bold | `Helvetica Neue`, `Arial`, `sans-serif` |
| 英文小标 (PEAK VIEW 类) | `Helvetica` / `PilGi` (手写体) | `Arial`, `cursive` |
| 表头/装饰英文 | `ChillDINGothic` Bold/SemiBold | `Helvetica Neue`, `Arial Black` |

### 2.3 ⭐ 侧边 tag 通用规则 (Layout E 弗居 / F 山雪畔)

**EN 副标必须对齐 CN 文字, 不对齐括号; 按 tag 所在边对齐。**

| Tag 位置 | CN 对齐 | EN 对齐方向 | 偏移做法 |
|---|---|---|---|
| **右侧** (F) | `text-align:right`, `（CN）` 整体右贴边 | EN 右边线对齐 **CN 末字** (不对齐 `）`) | `margin-right:28px` (= `）`全宽 at 28px CN 字号) |
| **左侧** (E) | 默认左贴边, `（CN）` 整体左贴边 | EN 左边线对齐 **CN 首字** (不对齐 `（`) | `margin-left:28px` (= `（`全宽 at 28px CN 字号) |

- **EN 默认 50% 可见度**: `opacity:0.5`, 副标层级感
- **Why** (用户 2026-05-18): "英文是和文字对齐, 不是和括号" — 括号 `（）` 是装饰, CN 才是内容
- **括号偏移按 CN 字号缩放**: CN 28px → 偏移 28; CN 24px → 偏移 24

### 2.4 主标题字号分档 (按品牌字数)

| 字数 | 主标字号 | 适用 layout |
|---|---|---|
| 3 字 (e.g. "悦慕山" "山雪畔") | **180px** (A) / 200px (F) / 150px (E 单字 × 2) | A/F/E |
| 4 字 (含中点, e.g. "坐忘·元所") | **130-140px** | A |
| 5 字 | **110-120px** | A |

加 `max-width:710px` + `white-space:nowrap` 兜底。**HTML asset 默认不 `<br>` 强制换行** (cite [[feedback-title-no-wrap]])。

**注意：** 上表只约束 HTML hero asset。AI / touring prompt 不使用这个“绝不换行”作为硬命令；prompt 需要根据标题字数、图2标题样式、背景留白和画面重心判断标题是否自然分行，并用文字约束模型。长品牌名或参考标题本身为双行时，可以要求合理分行。

### 2.5 颜色 token

| 用途 | 值 | 不要用 |
|---|---|---|
| 正文文字 | `#3a3a3a` | ❌ `#000` (视觉重量差太多) |
| 海报底色 | `#fafaf8` | ❌ 纯白 `#fff` (缺暖意) |
| 头图价格强调 | `#fed671` 金 (A) / `#ff4800` 橙 (B) / `#6bfff9` cyan (C) / `#f56513` 橙 (E) / `#ffd9b2` cream (F) | — |
| 价格 drop-shadow | `drop-shadow(0 4px 2px rgba(0,0,0,.25))` | — |
| 标题 text-shadow | `text-shadow: 0 4px 4px rgba(0,0,0,.3)` | — |

**装饰元素色彩约束** (cite [[feedback-color-consistency]] + full-poster § 7): 不引入新色 hex, 用模块已有主色 hue + 低 alpha。隔断线一律 **solid** 不 dashed (2026-05-25 用户规定)。

### 2.6 内容禁超 790 (cite [[feedback-no-overflow]])

- 790 是硬上限。渲染前估宽: `字符数 × 字号 + (字符数-1) × letter-spacing < 790`
- **`.poster{overflow:hidden}` 兜底**: 任何子元素 (含 absolute 定位 tag/title) 不可视超 790, validator block 缺失 (cite full-poster § 7)

### 2.8 ⭐ 顶右地点统一模板 (2026-05-25 用户规定)

**适用 Layout A / B / C** (有"顶右地点"的 layout). Layout E (中央 location 框) / Layout F (左竖列单字纵排地点) 各自的地点位置/样式不动。

**模板（统一 spec, 不允许 per-layout 装饰差异）：**

```html
<div class="hero__loc">「{地点}」</div>
```

```css
.hero__loc{
  position:absolute;
  top:36px; right:56px;
  color:#fff;
  font:500 28px/1 "PingFang SC",sans-serif;
  white-space:nowrap;
  opacity:1;
  text-shadow:none;
  filter:none;
  z-index:2;
}
```

**统一要点：**
- 位置: `top:36 right:56` absolute (Layout A 行山世外 hero 是模板)
- 字体: `500 28px PingFang SC` (不用 ChillDINGothic 等装饰字体)
- 色: 白 `#fff` (跨 layout 不允许各自色, 默认 #fff)
- 地址视觉: `color:#fff; opacity:1; text-shadow:none; filter:none`，不使用透明白或阴影
- 格式: `「{地点}」` 书名号包裹

**禁止装饰** (移除 Layout B 原菱形 / Layout C 原 pin 等):
- ❌ B 原 `.hero__location__shape` 橙菱形 clip-path → 去掉
- ❌ C 原 `.hero__location__pin` 白 pin clip-path → 去掉
- ❌ 各 layout 各自 `.hero__topbar` flex 容器 → 简化为单个 `.hero__loc` 绝对定位

**Why** (2026-05-25 用户): "凡是位于右上角的地址都采用一样的位置和样式" — 跨 layout 一致性优先于各 layout figma 原装饰; 行山世外 hero (Layout A) 是模板。

---

### 2.7 主标提取规则（语义拆分后的 3-5 字 brand short）

主标**不**直接渲染 wireframe 全名，也不得仅做字符串 `.replace("酒店", "")`。先按语义拆成 `品牌名 + 主题/系列名 + 完整住宿类型短语 + 门店/地址后缀 + 英文副名`，再从品牌名与经证实属于品牌表达的主题/系列名中组成 3-5 字主标。完整住宿类型短语要整体删除，例如“雪景度假酒店”必须整体删除，不能只删“酒店”后留下“雪景度假”。“雪景、温泉、亲子、设计师、精品、野奢”等词若与“度假酒店、民宿、客栈、庄园、营地、度假村”等实体类型共同构成经营类型/定位短语，默认随类型整体删除；只有 logo、门头、品牌物料或用户明确说明其属于品牌/系列名时才保留。

| Wireframe 全名 | Hero 主标 |
|---|---|
| 悦慕山·ANANDA温泉疗愈民宿（海螺沟冰川森林公园店） | "悦慕山" (3 字 ✓) |
| 山雪畔.日照金山.野奢雪山观景酒店 | "山雪畔" (3 字 ✓) |
| 坐忘·元所云峰桢里山居 | "坐忘·元所" (4 字+中点) — 2 字过短继续吃下一段 |
| 泉州也宋·悦源行邸酒店 Maison Fontainejoie | "泉州也宋" (4 字, 舍英文副名) |
| 曼园｜宋风雪景度假酒店（丽江古城南门店） | "曼园·宋风"（品牌“曼园”+主题“宋风”；整体删除“雪景度假酒店”和门店后缀） |

**取规则**：
1. 先删除括号门店后缀、地址信息和英文副名，再识别完整住宿类型短语；不得把类型短语中的修饰词误留为标题。
2. 以 logo、门头和品牌资料确认品牌名/系列名边界；无法确认某修饰词属于品牌还是经营类型时失败关闭，不能凭审美保留。
3. 艺术名称不足 3 个有效字符时，才继续纳入已确认的主题/系列段；不要为了凑字把住宿类型吃回来。
4. 主标通常 3-5 个有效字符；超长时按真实品牌分段裁决，不得机械切到第 5 字造成语义残缺。
5. **英文副名 (e.g. Maison Fontainejoie) 默认不渲染**到 hero 主标。

---

## § 3. Excel 头图字段映射 (C1:H13 合并区)

头图所有信息塞一个 cell, `\n` 分隔:

```
四川·甘孜
                                        ← 空行 (视觉分隔)
悦慕山·ANANDA温泉疗愈民宿（海螺沟冰川森林公园店）
1-2晚798元起
```

**解析规则：**
- 第 1 行非空 → 顶部右侧地点 (`「xxx」` 包裹后渲染)
- 含中括号 `「」` 直接用, 否则给它加上
- 倒数第 2 行 = 民宿全名 (不直接渲染到 hero, 留给公区模块用)
- **倒数第 1 行** 形如 `N-N晚NNN元起` → 价格条; 拆 `{1-2晚}` `{798}` `{元起}` 三段 (num 单独抽出来用 accent 色)

**Hero cell 行数变体：**
- 3 行 → location / 全名 / 价格 (标准, 悦慕山)
- 4+ 行 → location / 全名 / **促销标(可舍弃)** / 价格 (变体, 丽江山雪畔)
- **未映射到已知字段的中间行默认舍弃**, 不要硬塞 badge

**亮点 1/2/3 cell (行 14 C/E/G 三列):**
```
亮点1
新店开业
```
- 第 1 行 ("亮点N") → skip (表头)
- 第 2 行 (中文) → tag CN (如 "新店开业")
- **英文副标题需模型译出** (NEW OPEN 等), 约束 3 词以内全大写
- 常见映射: 新店开业→NEW OPEN, 贡嘎雪山→PEAK VIEW, 户外硫磺温泉→WILD SPRING

**多行情况** (如亮点 3 cell 含 "权益丰富 / 户外硫磺温泉"):
- 选**视觉重量更强**的 (具体地标/特色 > 抽象描述词)
- 不确定时 ask user

---

## § 4. 图片字段约定 + 工作流

### 成品 Hero 替换：默认完整等比接入

用户提供或确认的、已经包含标题/价格/亮点的 Hero bitmap 属于“成品 Hero”，不是普通背景素材。替换进 HTML 时：

- `image-package.json` 对应图片必须声明 `"render_mode":"finished-bitmap"`。
- `asset-plan.json.preflight.hero_image` 必须声明源尺寸、渲染尺寸和 `fit_mode:"exact"`。
- 固定渲染宽度 790px，高度按 `790 × source_height / source_width` 计算；`.hero` 与承载 bitmap 的 `.hero__bg` / `<img>` 必须使用这一等比例尺寸。
- 禁止 `background-size:cover`、`object-fit:cover`、固定旧 Hero 高度、负位移或任何截边做法。
- 比例不同只能调整 Hero 容器高度；soft fade 可以覆盖图片底部，但不得通过增加重复 HTML 标题、价格或亮点补偿图片内容。
- 只有用户明确授权裁剪时才允许 crop，并在 `hero_image.crop_authorized:true` 与 `crop_reason` 中记录原话或等价理由。

**图片查找顺序：**
1. **首选** `头图.png` (`替换图/` 子目录命名约定)
2. **次选** `酒店外观.jpg` / `酒店外观-1.jpg` (`首图/大图/` 子目录)
3. **找不到** → HTML 用占位灰块 + 明确提示用户路径

**工作流：**

1. **demo 优先** (用户 2026-05-18 沉淀): 收到生成请求先建 demo HTML (默认 `~/Downloads/{品牌}-hero/`), 不动 SKILL.md
2. 读 Excel `C1:H13` + `C14/E14/G14` 亮点 cell, 按 § 3 解析字段
3. 在图包查 `头图.png`；若是用户确认的成品 Hero，标记 `render_mode:"finished-bitmap"`，先计算等比高度并写入 `preflight.hero_image`
4. 走 § 0 决策表选 Layout A-F
5. 读对应 `assets/hero-{X}-{brand}.html` 1:1 模板
6. **模板复用 ≠ 抄坐标**: 模板里视觉对齐结构 (flex/translate 补偿) 是 § 2.1 7 条规则的产物, **直接复用结构 + 替换文字内容**
7. **用户确认** — 浏览器打开让用户看, 按反馈迭代
8. **OK 才 sediment** — 用户说"OK"才把 demo 沉淀到 asset/SKILL (cite [[feedback-demo-first]])

---

### § 4.1 Codex adapter（manual-hook 等价步骤）

Claude Code 的自动 hook 在 Codex 里不会自动触发。  
hero 产出后必须手动跑：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py hero /absolute/path/to/hero-demo.html
```

完整海报若使用 ruled-title overlay，不能只凭 Golden Example 通过：最终 HTML 必须由 render validator 检查一个闭合 frame、四条 `1.5px` `userSpaceOnUse` 渐隐 extension、与 frame 同色的 `opacity:1→0` stops，以及真实可见的 22px layout 地址。

## § 5. Gotchas (currently effective)

### 跨 Layout 通用
- ❌ **HTML hero asset 里随意让标题换行** → HTML 模板默认标题单行，字数多走阶梯缩字号 (主标 200→180→150→120→100), letter-spacing 同步从 0.06em 减到 0.02em。若是 AI / touring prompt，不套这条硬规则，改按 `touring-hero` 的标题字数 + 图2样式 + 背景留白判断是否分行。
- ❌ 4-5 字品牌名仍用 180px → 超 790 宽 (5字×180+letter-spacing ≈ 957)。**字号必须随字数缩** (§ 2.4 字号分档)
- ❌ 抄 Figma `top:79px` 把标题压顶 → 缺呼吸 (违反 § 2.1 规则 5)
- ❌ 大标题不加 `letter-spacing` → 中文字间距不均 (违反 § 2.1 规则 6)
- ❌ 价格混合字号用 `align-items:baseline` → 中文小字浮起来 (违反 § 2.1 规则 2)
- ❌ `letter-spacing` + `translateX(-50%)` 居中后视觉偏左 (违反 § 2.1 规则 7)
- ❌ 用 `#000` 写正文 → 视觉重量错 (§ 2.5 颜色 token)
- ❌ 把 hero 主标写成 wireframe 全名 → § 2.7 取核心 brand short (3-5 字)
- ❌ 首段 2 字就停 (如"坐忘·元所云峰桢里山居" 只取"坐忘") → 继续吃下一段 ≥ 3 字 (§ 2.7)
- ❌ 模型自造长英文 tag 副标 (如 "NEW OPENING CEREMONY") → 必须 3 词以内全大写
- ❌ 用户说"头图"/"首图"/"顶部图" → 全部指 hero。Excel `C1:H13` 即头图区, 别与"主图"/"首页大图"混
- ❌ Excel 一个 cell 多行内容时强行全渲染 → 按 § 3 字段映射规则筛选
- ❌ 找不到 `头图.png` 就硬上其他名 (如 `酒店外观.jpg`) 不告知用户 → 必须明确提示
- ❌ figma context 显示 text-black 但 rendered 视觉为白时盲信 figma 数据 → **rendered 视觉为准** (figma render engine 可能有 layer mix-blend)
- ❌ **把用户提供的竖版/2:3成品 Hero 塞进固定790×1086容器** → 成品图默认禁止裁剪。读取源图宽高，固定输出宽790px，高度按 `790×sourceHeight/sourceWidth` 计算；背景框与 Hero 容器使用同一等比例尺寸。只有用户明确授权裁剪时才可保留固定容器，并在 `preflight.hero_image.crop_authorized/crop_reason` 记录许可。

### Top Bar 通用组件（logo + 地址）

#### Topbar 可读性状态

- 渲染后检查 logo／地址落点的局部背景。白色地址在浅天空、云层、浅墙或高光水面上对比不足时，给 hero 增加 `.hero--topbar-scrim`。
- scrim 只能使用主标题同一色相的低透明渐隐；调用处设置 `--hero-title-color`。地址仍必须保持 `#fff`、`opacity:1`、无 shadow、无 filter，不得以改暗文字、描边或投影替代。
- 对比足够时不启用 scrim；它是可读性状态，不是默认装饰。

当用户提供成品 hero 设计稿（文字已烘焙在图中）或任意 hero 需要顶部品牌标识时，自动叠加 top bar：

**注册 layout 优先级：** 先解析 `touring-hero/prompts/overlay-slots.json`。只要当前 `layout_id` 已注册，其 `composition_mode`、Touring/HTML职责分工、Logo、地址、价格、图标、位置关系和碰撞规则全部优先于下述通用 topbar；通用 topbar 只能用于 `layout_match:"none"` 或没有专属 overlay slot 的旧HTML layout。所有当前 Touring 注册 layout 都禁止自动套用完整的“左Logo＋右地址”通用 topbar。若专属 slot 写明 `logo-only-topbar`，只能复用Logo-only变体，禁止补地址；若写明 independent overlays，只能复用资产中的Logo位图或明确允许的字体属性，禁止继承 `.hero__top` 的左右同行、固定边距、gap 或 flex 对齐。不得仅因为DOM复用了 `.hero__logo` / `.hero__addr` 类名，就把它记录或实现成通用 topbar。

- **结构**：logo 左 + 地址右，`position:absolute` 覆盖在 hero 顶部
- **asset**：`assets/hero-topbar-pig-logo.html`（唯一默认 topbar，logo 固定使用 `assets/img/logo.png` 的白色小猪民宿标识）
- **触发**：完整海报替换 hero 成图后自动叠加；已注册 layout 必须先查 `touring-hero/prompts/overlay-slots.json`，其 layout-specific overlay composition 优先于本通用 topbar；不要临时用酒店字标、项目 logo 或自造文字 logo 代替小猪民宿 logo。
- **配置**：logo 高度 36px（宽度 auto）；地址固定 `PingFang SC Regular 28px/1`、`color:#fff`、`opacity:1`、`text-shadow:none`、`filter:none`。地址字号与小猪民宿 wordmark 的可见字高接近，禁止回退到 22px，禁止用 `rgba(...,.8)` 或任何透明度弱化。
- **地址内容**：默认写作 `「{省份}·{地级市}」`，例如 `「安徽·黄山」`；不要写到区县/乡镇（如 `安徽·黟县宏村镇`），也不要只留省份。用户给出明确文案时以用户文案为准。这条只适用于 `.hero__addr` topbar，不改旧 layout 的 `.hero__loc` 路由。
- **变体**：用户说“不要地址 / 只用 logo / logo 在右上角”时，仍保留 `.hero__top` 合成层，但改为 logo-only right：`.hero__top{justify-content:flex-end}`，只渲染 `.hero__logo`，不渲染空地址占位影响布局。
- **Logo 与地址都不加阴影**：logo 图本身按资产原样显示，禁止给 `.hero__logo`、`.hero__top` 或 `.hero__addr` 加 `filter:drop-shadow()`、`box-shadow`、`text-shadow`、半透明底、胶囊底或描边。浅底导致可读性不足时换 hero 顶部落点或询问用户，不能降低地址不透明度或私加阴影。
- **间距**：top 36px，左右各 40px（与海报内边距对齐）
- **成图放置**：用户给已经完成构图/文字的 Hero bitmap 时，默认完整保留。读取像素尺寸；输出宽固定790px，容器高=`790×源图高÷源图宽`，`.hero` 与 `.hero__bg` 同尺寸。把 `mode/source_width/source_height/render_width/render_height/fit_mode:exact` 写入 `preflight.hero_image`。不得以“底部是淡出区”为由自行裁剪。只有用户明确说可以裁时才写 `crop_authorized:true` 与 `crop_reason`。
- **职责边界**：注册 Layout 的元素归属只读 `touring-hero/prompts/overlay-slots.json`。Prompt 默认不生成地点；仅当该 Layout 要求受控地点且用户明确授权时生成精确地点纯文字。Logo、定位图标、地址栏和 topbar 始终属于 HTML 或禁止项。未注册 fallback 才由本通用组件叠加顶部 Logo＋地址。

### Touring prompt 当前有效约束（同步 touring-hero）

当 hero 走 prompt-only 链路时，遵守以下沉淀规则：

- 主标题必须真正参考图2标题本身的字形、笔触粗细、书写节奏、字面重心、横竖笔关系和整体气质；不要偷换成普通宋体、黑体、印刷体或常规衬线字。
- 主标题只取核心品牌短名，英文副名不进主标题；若用户要求不显示英文，prompt 必须明确禁止英文副标题。
- 主标题是否分行由标题字数、图2参考、背景留白和画面重心共同决定；不要机械要求单行，也不要机械要求双行。生成 prompt 时应把判断写成文字约束。
- 价格是标题组附近的辅助信息，不是独立价格条或促销组件；整行通常不超过画面宽度 25%-28%。
- 价格数字主要通过颜色突出，只略大于两侧文字；不要靠大字号、阴影、容器、胶囊、底色、圆角、发光或 3D 抢主标题。
- 价格数字与左右文字同一基线，数字左右留白要视觉对称；左段到数字的间距与数字到右段的间距要一致。
- 亮点按数量分流：恰好一句时固定放在主标题与价格之间，不得居底；两句及以上并列亮点才使用底部纯文字横向排布。除非线框明确要求，不加星号、竖线、圆括号、分隔符、底色、描边、胶囊或按钮感。
- hero 文字颜色尽量不超过 3 个：主标题/地点一组主色，价格左右文字/亮点一组辅助色，价格数字一组强调色。
- touring / AI hero prompt 默认不生成地址或地点；注册 Layout 的受控地点例外必须由用户授权并由 contract 锁定。Logo、定位图标、地址栏与品牌角标不进入 Prompt。完整海报 HTML 只添加 overlay registry 判定为 HTML-owned 的元素，未注册 fallback 才叠加通用 topbar。

### Layout 各特有

各 Layout 特有反例已在 § 1 各 Layout "关键约束" 段落, 不在此重复。

---

## § 6. Archive (deprecated / 搁置, 保留备查)

- ⏸ **颜色对比规则** (深底→白字 / 浅底→深字 + Layout A 价格 bar 翻 #FFFFFF) — **2026-05-22 搁置**。原因: 实测 (amita-hero-light demo) Codex 在分区 luminance 判定上反复出错 (top-right 树叶区 / 底部泳池反光区 跟整图明暗判定不一致), 凭印象判失误率高。**当前对策**: 颜色由用户直接指定/验证, 所有 hero asset 维持现有深底版本默认值。**未来重启需要**: 用 PIL/JS 在 hero bg 图按 hero 元素 bbox 区域 sample luminance + 输出推荐色, 而非凭印象判。

---

## § 7. 已验证模板

| asset | Layout | 来源 |
|---|---|---|
| `hero-A-yuemushan.html` | A 悦慕山式 (Frame 66) | figma `FVeGQSPiEWcSaenaawgsuq` node `83:2` |
| `hero-B-conglaiman.html` | B 从来漫式 | figma `1R10JyyxblWkRoTnX95oN9` |
| `hero-C-weichi.html` | C 未迟·山下四时式 | figma `1R10JyyxblWkRoTnX95oN9` |
| `hero-E-fuju.html` | E 弗居式 | figma `1R10JyyxblWkRoTnX95oN9` node `227:4988` |
| `hero-F-shanxuepan.html` | F 山雪畔式 | figma `1R10JyyxblWkRoTnX95oN9` node `227:6326` |
| `hero-H-hidden.html` | H hidden草书叠中文式 | figma `FVeGQSPiEWcSaenaawgsuq` node `91:25` |
| `hero-I-skew-grid.html` | I 斜体网格式 | figma `FVeGQSPiEWcSaenaawgsuq` node `91:40` |
| `hero-J-line-frame.html` | J 自适应线框式 | figma `FVeGQSPiEWcSaenaawgsuq` node `91:13` |
| `assets/img/{conglaiman,weichi,fuju,shanxuepan}-bg.png` | 对应背景图 | figma 渲染下载 |

**待补：**
- `hero-D-wangshanxue.html` — Layout D 望山雪式 (双行巨字描边)

---

## § 8. 模型选择 + 范围外

**模型选择参考：**
- **Codex Opus / Sonnet 4.x**: 照 § 2.1 7 条规则 + § 1 各 Layout token 表通常能直接出可用 HTML
- **GPT 系**: 倾向"按 Figma 抄坐标", 需在 prompt 里强调"用 7 条对齐规则, 不要只看 Figma 数值"
- 输出明显违反规则 1-7 → 指出具体规则号让模型改

**范围外：**
- Layout D 望山雪式 (双行巨字描边): 等真实需求出现时补
- 楸野田园式静默头图 / t2 雅致双语头图: 真实需求出现时补
