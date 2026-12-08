---
name: hotel-poster-rooms
description: Load when user wants to generate the 房型介绍 module of a Chinese hospitality (酒店/民宿) promotional H5 poster — repeated room cards with a header and a photo-count-driven 1 / 2 / 1+2 image layout. Adapts to room count from the wireframe and per-room photo count from the image package. Triggers like "做房型介绍", "排房型段", "套房型模板", "做酒店房型展示". NOT for hero, 套餐详情, 公区介绍, 购买须知.
---

## 首次使用与执行前检查（共享版）

首次在本会话使用本套件时，先简短告知用户：“本套件已做安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。我会先检查本次所需环境、字体和素材，缺失时给出处理方法；成品仍需逐项验收。”同一会话不重复提醒，环境变化或新问题出现时再说明。

在生成前运行共享预检脚本 `../hotel-poster-full-poster/scripts/check_reuse_environment.py`（相对本 SKILL.md 所在目录解析为绝对路径）。读取 PDF 加 `--pdf`，读取 Excel 加 `--xlsx`，浏览器预览或 PNG 导出加 `--render`；每个已选源文件、HTML asset、图片及字体文件用 `--file /absolute/path` 检查。先确定任务实际依赖，不为未使用的功能要求安装环境。

把输出中的 blocked 项用用户能理解的语言说明具体影响和修复方法，暂停受影响步骤；其他独立工作可继续。预检脚本缺失或无法运行时明确说明“预检未完成”，不可视为通过。按本模块规范检查所选系统字体是否可用，不能静默替换字体。非 macOS 平台告知字体与排版待验证。预检 passed 只代表所选环境检查通过，不代表文案、字体效果、视觉或 PNG 已验收；继续执行原有模块及交付检查。提醒不要求用户额外确认才能开展已授权工作。

**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**现代风格入口：** 用户要求现代模板、现代套餐/公区/房型/须知时，读取[现代 Frame108 模块调用](../hotel-poster-full-poster/references/modern-style.md)及对应manifest。现代与东方、野奢并列；Zone1、Zone2和房型垫图使用共享独立背景层，避免重复裁切或随正文拉伸。当前只有列明组合已验证，其余按内容路由适配；套餐保持同一完整family。 现代垫图灰色渐变沿用共享`theme.css`与`backdrop-contract.json`的`current_defaults.shade`（#1E2328，0%/.26、40%/.52、85%/0，图层opacity:1）；不要从旧source_layers恢复旧色值。

# Hotel Poster 房型介绍

首次交付与修改后执行[逐模块reference对照](../hotel-poster-full-poster/references/final-visual-review.md#逐模块reference对照的执行方式)：明确所选完整asset，查看有效ref和实际成品的垫图清晰度、名称参数关系、图片骨架及模块衔接。已有用户覆盖持续有效；资源成功不等于视觉符合。

房型垫图在最终放大取景下检查清晰度；优先高清同源图，必要时保真增强并保留家具、空间结构及光照。清晰化不自动减弱遮罩。执行[共享垫图清晰度流程](../hotel-poster-full-poster/references/backdrop-image-quality.md)。

**野奢风格入口：** 用户要求野奢风格时，读取[野奢单店模块调用](../hotel-poster-full-poster/references/wild-luxury-style.md)及其 manifest 中当前模块来源。野奢与东方并列，按模块调用；Package 先按文案选 layout，缺少对应野奢 family 时在实际任务中适配、验证并沉淀，不强行套用 H 示例。参考可调用与已验证资产分开记录。

**野奢 Rooms 已登记：** 读取[野奢房型调用](references/wild-luxury-rooms-style.md)及其 manifest，继续使用标准图数路由，只应用野奢 Header 主题；正式内容根为`.rooms`，统一模块标题仍由 Full Poster 管理。

东方 Rooms 字体规则只由实际 DOM 上的 `data-style-variant="oriental"` 启用。CSS selector、注释或脚本中出现同名属性不得把普通 Rooms asset 判成东方风格。

东方完整海报的房型介绍大标题必须执行 full-poster `FP-ORIENTAL-TITLE-ACCENT-020/021/022`：保留房型模块原有标题字体与字号，通过共享 Theme 显示 `[房型介绍]` 并复用 canonical `.oriental-title-accent`。东方任务必须读取 `assets/oriental/manifest.json` 与 `assets/oriental/rooms-reference.html`；`ROOMS-ORIENTAL-HEADER-008` 锁定 710×72 墨色 Header、20/22px 左右 padding、默认32px/400 Sky Heart 房名（长内容按 ROOMS-NAME-FIT-015 适配）与 22px PingFang meta，同时保留所选 Rooms layout 的图片结构。完整海报合成时先加载通用 Rooms 的 DOM/图片布局，再在最后一个样式层应用仅限 `[data-style-variant="oriental"]` 的 `.room__header` 覆盖；不另造第二套 Header DOM，通用 Header 的背景、颜色、宽高、padding 或字体规则不得在东方主题层之后再次输出。单店与通兑都必须逐卡比较 header 和对应 `.room__photos` 的实际 left、right、width；只校验两者各自都是710px不算通过。禁止用临时 margin 补丁修某一张卡，统一由 Rooms Asset 根几何决定。不得从 Downloads 读取确认稿。

普通 Rooms 只使用 `assets/standard/manifest.json` 指向的 canonical `assets/standard/rooms-standard.html`。该 asset family 统一普通 Header、图片几何和间距，默认 `data-room-layout` 为 `single`、`stack`、`main-plus-pair`；用户明确要求左右并排时使用条件路由 `pair`；禁止再按酒店品牌选择普通 Rooms asset。东方 Header 与检查保持独立，图片路由共用。

**机器门禁：** 生成或修改本模块前读取 `references/gate-contract.json`。Harness 会从命中的 asset 路径自动发现并冻结该 contract。新增任何“必须/禁止”硬规则时，必须同步增加唯一 rule id、机器 checker、可执行 assert（如适用）和负例回归；缺一项则本 Skill 未完成。

海报中段（公区之后、须知之前）。N 个房型 card 顺序排列。

---

**通兑图片数量（2026-11-11用户更新）：** 通兑每房型默认从候选图中选择一张最佳照片，采用canonical `single`布局，详见[通兑默认偏好](../hotel-poster-tongdui/SKILL.md#用户默认偏好2026-11-11)。该要求替代2026-10-26通兑全量用图规则。先看完候选，依据床区完整、空间关系、自然光与清晰度选图；记录selected/excluded及理由，将实际使用inventory与冻结的required_image_count、expected_layout同步成1和single。未选素材保留为来源候选，不能仍计入必用图片而产生三图校验冲突。单店沿用下述图数路由；用户当次明确多图优先。

## ⚠️ 内容驱动两个维度

**最重要的一条规则**：房型数量和每房型图片数都看实际数据，不依赖 style 分类。

| 维度 | 来源 | 说明 |
|---|---|---|
| **房型数量** | 线框（Excel）| 1/2/3/4/N 个房型，按线框给的渲染 |
| **每房型图片数** | 图包 | 数 `房型介绍-房型X-图Y.jpg` 命名匹配的文件 |

**不分 Style A/B**：所有酒店共享同一视觉语言（字体/颜色/对齐/间距）。  
不同的只是**数量**——这是内容轴，不是风格轴。

**图包全量使用硬规则（2026-07-13，适用单店默认及用户明确要求全量用图的任务）：每个房型目录里的每一张图都是正式交付素材，不存在“备用图”。** 通兑默认单图按上方2026-11-11规则先完成选图，以下图数路由和完整性校验针对选定的实际使用图包；被明确排除的候选保留来源记录，不作为必用素材。

- 必须使用该房型目录中的全部图片；不得自行筛选、丢弃、隐藏、去重或只挑“代表图”。
- 只有用户明确点名“删掉 / 不使用 / 只保留某几张”时，才允许排除对应图片。
- 每个房型只支持 1 / 2 / 3 张横图，并按 canonical 路由直接排版。4 张及以上属于 Rooms 输入范围外，直接阻止并报告，不询问新布局、不省图。任何竖图、方图或方向无法识别的素材同样直接阻止，要求更换或重新归类素材。
- 图片清晰度、构图或审美判断不能成为省略素材的理由；可以调整裁切和版位，但不能少图。

---

## 视觉规则（与跨模块规范对齐）

1. Module section title、英文副标题、模块入口 padding 与标题→内容间距均由 Full Poster composer 管理，不属于 Rooms asset。
2. Room → Room: 60px
3. Room 内 header → photos: 20px
4. 主图 → 双图: 12px / 双图之间: 12px
5. **图片渲染统一用 `<div>` + `background-image: url(); background-size: cover`**——不用 `<img>`（在 flex 容器里没显式 height 会按自然尺寸溢出，这是已踩过的坑）
6. **所有房型图片统一居底展示**：主图与双图都必须使用 `background-position:center bottom`（computed value `50% 100%`）；不得按单图改回居中或居顶。该规则只控制裁切锚点，不允许遗漏图包素材。
7. **房型图片只接受横图**：Harness 按源文件真实宽高确认 `width > height`；竖图、方图及未知方向不进入 Rooms 排版，也不建立替代布局。

---

## 设计 Token

| 元素 | 字体 / 字号 / 颜色 |
|---|---|
| 房型名 | `"ChillDINGothic","寒蝉德黑体" Medium` `{heading色}`；默认32px，按 ROOMS-NAME-FIT-015 仅对放不下的房型缩字 |
| ChillDINGothic 可变字体 | `font-family + font-size + font-weight:500 + font-variation-settings:"wght" 500,"wdth" 850` |
| 床型/面积 meta | `PingFang SC Regular 22px` `#3a3a3a` |
| 海报底色 | `#fafaf8` |
| 间距 padding | 海报内边距 `0 40px` |

---

## Room card 结构（可重复）

### 1 张：single

```
┌────────────────────────────────────────┐
│ [房型名]              [床型/面积]      │  ← header (px-40, space-between)
│  ↕ 20                                   │
│ ┌────────────────────────────────────┐ │
│ │           [单图 710×400]            │ │
│ └────────────────────────────────────┘ │
└────────────────────────────────────────┘
```

### 2 张：默认 stack；用户明确要求并排时 pair（2026-11-19）

用户已确认后续双图房型默认上下展示；选择 `stack`：`.room__photos > .room__stack > div[data-bg]`，两张横图各710×400，上下排列、左边对齐、间距12px。Header、20px Header→图片间距和60px房型间距不变，通用与东方均适用。不因图片内容或 Agent 审美自行触发。

先读取后续对话，在 `content-contract.json rooms[]` 的对应房型条目登记 `presentation_request:{source:"user",intent:"single|emphasis|stack|pair",message_ref:"任务消息引用",user_quote:"原话"}`。每次只保存该对象最新的明确要求；后续改回并排则使用 `intent:"pair"`。没有左右并排请求时默认 stack；默认偏好无需伪造本轮用户引文，禁止从成品 class 反向制造授权。通兑先按单图选图，只有明确使用两图时才进入此路由。Harness 在原有 Rooms 绑定中选取条件路由并继续核对全部图片、顺序和 DOM；原有浏览器检查量测 stack 尺寸与间距，不新增 validator。该条件路由只改变双图房型，1张与1+2保持原样。

```
┌────────────────────────────────────────┐
│ [房型名]              [床型/面积]      │  ← header (px-40, space-between)
│  ↕ 20                                   │
│ ┌─────────────┐ ┌─────────────────┐   │
│ │             │ │                 │   │
│ │   [图 1]    │ │    [图 2]       │   │  ← 仅明确并排请求使用，gap-12
│ │             │ │                 │   │
│ └─────────────┘ └─────────────────┘   │
└────────────────────────────────────────┘
```

### 3 张：main-plus-pair（1+2）

上方使用一张 `.room__main` 710×400 主图，下方使用 `.room__pair` 左右双图，高223px。此三图结构保持不变，不受独立双图默认stack影响。主图→双图和双图内部间距均为12px。

独立双图仅在用户明确要求并排时使用pair，高223px；三图中的辅助pair仍默认保留。Harness 根据源文件真实像素冻结 `data-photo-orientation="landscape"`，不是根据文件名或 Agent 主观判断；任何非横图在 freeze 前直接阻止。

**header 用 `display:flex; justify-content:space-between; align-items:center`**——这是跨模块对齐规则 #1（同行不同高的元素不要给相同 top）。

---

## 多图自适应布局

按已确认的实际使用清单渲染，展示数与该清单一致。通兑候选图先选一张，不以候选文件总数决定展示数；排除记录保留：

| 图片数 | 布局 | 实现 |
|---|---|---|
| **1** | 单图 710×400（主图）| 1 × `.room__main`，无 `.room__pair` |
| **2，明确要求并排** | 左右双图 | 1 × `.room__pair`（含 2 个等宽子图，无 `.room__main`）|
| **2，默认上下展示** | 上下 stack | 1 × `.room__stack`，两张710×400横图、gap12；明确并排请求可覆盖 |
| **3** | 1 主 + 2 双（默认）| 1 × `.room__main` + 1 × `.room__pair`（含 2 子图）|
| **4+** | 不支持 | 直接阻止并报告输入超出 Rooms 范围；不设计新布局，也不得舍弃图片 |

仅实现表中 1–3 张布局，且素材必须全部为横图。超过3张或存在非横图时停止 Rooms 生成并报告素材问题。

### 房型名称内容适配（ROOMS-NAME-FIT-015；通用与东方共用）

#### 默认按实际宽度适配 Header

默认逐卡测量完整名称与完整参数：能同行就同行，名称32→30→28→26px选最大可容纳字号，参数22px、间隔至少12px、垂直居中。26px仍不能同行时，允许该卡名称在上、完整床型＋面积在下，行间12px；两行模式重新按完整可用宽度为名称选择32→30→28→26px，不沿用同行尝试时的缩小字号。名称或完整参数各自仍超出一整行时标记冲突，不删字、不继续缩字、不自动拆参数。

这是用户已确认的默认条件式适配，不再为普通“同行放不下→两行”重复询问。每卡记录字号、行数、实际宽度与必要的光学偏移，沿用既有asset-plan及来源合同；记录本默认规范为授权依据，不捏造新一轮用户原话。共享现代资产附带`rooms-header-fit.js`，复制模板时一并保留；脚本在字体加载后测量，并输出`window.roomsHeaderReview`，溢出标记`data-needs-review`。通用／东方按同一判断原则适配各自几何，现代脚本不直接套用到其他样式。

#### 用户明确指定的现代同组两行 Header

用户确认“名称一行、床型与面积下一行”的现代卡片组，采用同组一致结构；这不表示名称本身拆成两行。完整保留名称中的【主题前缀】、房型类型及括号内泡池/庭院信息，不为排版缩写。床型与面积仍为完整第二行、22px、与名称同色、左对齐、行间12px。

两行授权按下文既有记录；同组统一字号另在`preflight.rooms_header.name_size_policy="group-uniform"`登记。字体加载后对组内每个完整名称按32/30/28/26px测量，选择所有名称都能容纳的最大共同字号；不要逐卡忽大忽小，也不凭字数估计。不同`.rooms`容器分别计算，不跨酒店强行统一。26px仍放不下时说明冲突，不继续缩字、删字或擅自拆名称。未启用该策略的同行/其他布局继续使用逐卡最大字号规则。

视觉左对齐需检查真实字体字形：以名称首个可见字形（含开头括号）的左边缘与下行参数首个可见字形比较，并对齐图片左边缘；不要把“框坐标相同”当成字面已对齐。优先保持文字容器与图片边缘统一；如需标点悬挂，只针对实际以【等标点开头的名称，按该字体/字号实测记录一致的修正量。不得给所有房型一律套`margin-left:-.5em`，不得逐卡凭感觉挪动；不能裁掉括号或造成右侧溢出。当前自动几何检查仍按文本框对齐；光学偏移需在现有属性覆盖和人工复核记录中明确，不能宣称该检查已自动验证可见字形。



- 默认 `.room__name{font-size:32px;white-space:nowrap}`。加载实际字体后，按 Header 扣除左右 padding 的可用宽度测量房型名和 meta；两段文字至少相隔12px，保持左右同行、垂直居中。
- 32px 放不下时，依次尝试 **32 → 30 → 28 → 26**，采用满足边界和间距的**最大字号**；允许对该房型局部覆盖 `font-size`，并记录到现有 asset plan 的属性覆盖中。不得凭字数判断、无授权统一缩小所有房型、缩放整个 Header 或用裁切隐藏文字；已确认现代同组两行采用上文group-uniform分支。
- meta 始终22px，文案完整；通用保留 ChillDINGothic 500，东方保留 Sky Heart 400 和72px高的墨色 Header。名称縮字不会改变图片尺寸、20px Header→图片间距或60px卡片间距。内容适配的单卡字号覆盖必须放在主题默认字号之后。
- 26px仍不能同行时按上述默认条件式适配切换两行；完整名称或完整参数在整行宽度内仍放不下才报告冲突，不继续缩字、不删改文案。现有括号补充说明组件仍按下一条的适用条件使用。
- 用户明确要求两行 Header 时，按用户覆盖执行：在 preflight.rooms_header、content-contract.user_revisions 和 .room__header 的 flex-direction/align-items/gap 属性覆盖中绑定同一原话；两行左对齐、间距12px，名称按32/30/28/26px选择最大可容纳字号、参数22px，仍检查溢出、图片间距和全部素材。仅有 HTML 标记不能授权两行。
  - 条件式授权也适用：例如用户说“房型如果加了面积长度太长可以换行放置在名称的下面”，只将实测过长的房型改为名称在上、完整的“床型｜面积”在下；能放下的房型维持同行。不要仅在右侧 meta 内拆开床型和面积。两行 Header 高度随内容增加，不沿用单行72px限制；保留同色、左对齐及12px行间距。项目特例将授权原话写入上述已有记录；采用本节已确认默认策略时记录规范依据，不能把条件式换行误作整组统一两行。
- 房型名称中的括号统一使用英文半角 `()`：输入出现 `（内容）` 时规范为 `(内容)`，括号内部文字及其余房型名保持不变；最终 `.room__name` 禁止出现 `（` 或 `）`。
- 对“床型主句 + 括号补充说明”的 meta，先按普通同行 Header 渲染并测量最终几何。若 `.room__name` 与 `.room__meta` 相碰、meta 自身溢出，或 meta 超出 Header 内容边界，必须切换到 `assets/room-meta-long-parenthetical.html`；能完整放下则保留普通单行版。禁止用固定字符数猜测。
- 多字版固定语义接口为 `.room__meta.room__meta--split[data-room-meta-layout="long-parenthetical"]`，内部必须依次为 `.room__bed-stack`（床型主句、完整半角括号说明两行）、`.room__meta-divider`、`.room__area`。两行右对齐，中间为 1px、52px 高且与文字同色的隔断线，面积独立在右侧；不缩小 22px 字号、不删改或重组 PDF 文案。
- 同一两行组件也可承载来源明确的备选床型：在 meta 根节点增加 `data-room-meta-content="alternative-beds"`，第一行为主床型，第二行保留来源中的“或……”；不强加括号。最终检查按 `data-room-source-group`（缺省时按唯一房型名）对应有效内容合同，核对两行合并后的床型与独立面积；PDF 加本任务明确修改后的内容必须一致。未标记时仍按括号说明检查。东方和通用均保持上述几何规则，不新增一套布局。

---

## Excel 字段映射

线框中的房型段（如悦慕山行 53-82）：

```
Row 53: 部分房型展示                ← section header（"房型介绍" 也接受）
Row 56: 苔痕绿私汤双床房            ← Room 1 cell：第 1 行 = 房型名
        床型：2张1.5米双人床｜面积：40m²  ← 第 2 行 = 床型 + 面积（用 ｜ 分隔）
Row 73: 水天色·Nila｜私汤大床房     ← Room 2 cell
        床型：1张1.8米大床｜面积：40m²
```

**解析：**
1. 找 section header 行（含"房型展示"/"房型介绍"/"宿于X"等）
2. 后续每个 cell（按线框给的多列结构）= 一个房型
3. 每个 cell 内按 `\n` 分行：
   - 第一行 = 房型名；仅将其中 `（` / `）` 规范为 `(` / `)`
   - 后续行 = meta 原始字段；解析出床型与面积后映射到 asset 的两个语义槽（左床型、右面积），统一输出 `床型｜面积`
4. **`床型：` `面积：` 前缀可保留可去**——按 Figma 渲染往往去掉，直接 "2张1.5米双人床｜40m²"
5. **面积单位强制英文表示**：房型 meta 中的 `平方米` / `平米` / `㎡` 统一规范成 `m²`，如 `35–39平方米` → `35–39m²`、`110㎡` → `110m²`；`｜` 两侧仍不加空格。

---

## 房型图片主次与跨卡排序

房型图默认优先选同房型室内空间，避免用独栋外立面或公共庭院占用辅助槽；专属庭院/私汤等真实卖点及用户明确指定仍优先，详见[房型照片选择](references/photo-selection.md)。这是人工审选偏好，保持既有图数、归属和裁切检查。

按[房型照片选择](references/photo-selection.md)执行用户确认的三图审选顺序：主图优先面对床的完整房间，同时比较采光、空间、窗景和玄关／空墙占比；辅图一补充不同入住视角（允许从床上向外看），辅图二突出房型特色。按拍摄位置、方向与展示信息去重，再整组比较，最后在实际画框内复核。跨卡语义一致服从照片质量与信息互补，不机械同构；此偏好不改变图片数量、已绑定素材全量展示及用户明确选图的优先级。

`ROOMS-PHOTO-SELECTION-016`：每次制作先看实际照片和所选布局的裁切，再将逐图角色、选择理由、顺序、源文件哈希及裁切观察写入图片组的 `selection`；字段见[房型照片选择](references/photo-selection.md)。Full Poster 与通兑调用的共享 Harness 在 preflight/freeze 和 validate 核对这些记录，缺少记录、照片变化或顺序不一致时不能冻结。单独制作 Rooms 时同样先运行 `python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-rooms/scripts/validate_photo_selection.py /absolute/image-package.json`。不得批量将文件名排序的第一张登记为主图，也不得为了通过检查虚填视觉结论。机器只验证审选记录与素材一致，床铺视角、卖点可见度仍须实际看图。

选图与排序时读取 [房型照片选择](references/photo-selection.md)。默认由 Agent 看图分配主图及补充图，用户不需要命名“大图”。主图及补充图均优先选横图（宽大于高）；主图在横图中首选镜头面对床铺的完整房间全貌（从床尾／入口朝床头，正面或略斜均可），从床上／床头向窗外拍的视角留作补充；补充图优先卖点和不同床铺视角，卫生间作为缺图时的末选。跨房型尽量沿用同一槽位语义。此项是视觉选择指导，沿用现有图片数量、归属和裁切检查，不声称机器已识别视角或卖点。

## 图片命名约定

文件包里查找：
```
{图包目录}/房型介绍-房型{X}-图{Y}.{jpg|png}
```

- X = 房型序号（1, 2, 3, ...）
- Y = 该房型的图片序号（1, 2, 3）
- 普通图序号用于识别素材，不默认代表用户指定主次。主图/左右顺序按上述视觉指导在冻结前确定；用户明确指定“大图/主图”或顺序时优先遵从。冻结清单中的顺序才是最终槽位顺序。Y=4+ 的完整使用边界仍见上文。

**找不到图时**：占位灰块 + warning（同其他 skill 占位约定）。

---

## 工作流

1. 解析 Excel：定位房型 section，提取每个房型的名 + meta
   - 提取后立即做 meta normalize：面积单位统一为 `m²`，`平方米/平米/㎡` 不进入最终 HTML
2. 对每个房型，扫图包找 `房型介绍-房型X-图Y.*` 文件，或使用归属已明确的房型子文件夹；读取照片选择参考，查看实际图片后确定主次及跨卡顺序，再冻结图片清单
3. 建立该房型的图片清单，记录 `required_image_count`、全部路径和源像素方向；仅当数量为 1–3 且每张都是横图时，按图数选择 `single`、`stack` 或 `main-plus-pair`；双图有明确左右并排请求时选择 `pair`。4 张及以上或任一非横图直接阻止
   - 将 `content-contract.json rooms[]` 的房型名和 meta 绑定到精确图片组：名称与图片组完全相同时可直接使用；不完全相同时必须在该条目记录用户确认的 `source_group`，禁止模糊猜测
4. 渲染 N 个 room card，room card 之间统一保持 60px 间距
   - canonical DOM 只有一个 `.rooms` 根；每个 `.room` 必须是它的直接子元素。每个 `.room` 依次只有一个直接 `.room__header` 和一个直接 `.room__photos`；房型名/meta 是 Header 的直接子元素，main/pair/stack 是 Photos 的直接子元素；两个子图是 Pair 或 Stack 的直接子元素。禁止为了方便套无语义 wrapper
   - 最终每个 `.room` 必须写入与 `image-package.json` 完全相同的 `data-room-source-group`
   - 最终每个实际图片槽 `[data-bg]` 必须同时内联 `background-image:url(源图绝对路径)` 并写入同一路径的 `data-source-image`；Harness 会比对两者，防止溯源字段与真实显示图片不一致
5. 输出 `.rooms` 内容（N 个 card）；完整海报由 Full Poster composer 在外层添加模块入口和 CN＋EN 标题
6. 生成后自检：
   - [ ] 房型数 = 线框房型数；房型名除 `（）` → `()` 外原样保留；meta 已按 asset 语义槽规范为 `床型｜面积`，面积单位为 `m²`，不加空格
   - [ ] 房型面积单位已统一为 `m²`，无 `平方米` / `平米` / `㎡`
   - [ ] 房型名默认32px；只有实测放不下的房型按32/30/28/26px选择最大可容纳字号，meta保持22px，同行居中且文字间距≥12px；不存在不必要的缩字
   - [ ] room meta 颜色与房型名一致，不单独弱化
   - [ ] 含括号补充说明的长 meta 已做最终浏览器几何测量；普通版碰撞/越界时使用 `long-parenthetical` asset，且结构、两行右对齐、隔断线和面积槽通过 validator
   - [ ] 数字/Latin/｜ 两侧无多余空格
   - [ ] 图片用 background-image + object-fit/cover 等效策略，不用裸 `<img>` 撑坏容器
   - [ ] 每张主图和双图均以 `background-position:center bottom` 居底展示，computed value 为 `50% 100%`
   - [ ] 图包中的每张房型图片都已展示；内容相似也不得因此省略
   - [ ] 每个房型只有 1–3 张图片，且源像素均为横图；不存在竖图、方图或未知方向
   - [ ] 每个房型 `展示图片数 = 图包图片数`，并逐路径核对无遗漏；只有用户明确删除的图片可列入排除清单
   - [ ] 每个房型的 `data-photo-count`、`data-room-layout`、主图/双图 DOM 和图片顺序均与 `assets/standard/manifest.json` 的冻结路由一致
   - [ ] 最终只有一个 `.rooms` 根，`.room → header + photos → main/pair/stack → 图片槽` 保持 canonical 直接父子关系，无额外 wrapper
   - [ ] 每个房型的名称、meta 与有效内容合同的同一图片组一致；顺序默认沿用 PDF，后续明确调整以用户最新指示为准
   - [ ] Full Poster Harness 已按 `data-room-source-group` 逐组比较全部 `data-source-image`，无漏图、重复图或串房型
   - [ ] 手动运行 `poster-module-validator.py rooms`，通过后再交付
7. 写到 `~/Downloads/{品牌}-rooms.html`

---

## Codex adapter（manual-hook 等价步骤）

rooms 产出后必须手动跑：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py rooms /absolute/path/to/rooms.html
```

validator 会额外卡住这些高频错误：
- 任一 `.room__main` 或 `.room__pair > div` 没有以 computed `background-position:50% 100%` 居底展示
- `.room__header` 不是 flex center，导致房型名和 meta 视觉中线漂移
- `.room__name` / `.room__meta` 缺 `white-space:nowrap`
- `.room__name` 超出32/30/28/26px阶梯；浏览器检查再判断是否选择了能完整放下的最大字号，而不只检查字号范围
- `.room__meta` 单独写 color，破坏与房型名同色规则
- `.room__main` 不是 710×400，或 `.room__pair` 双图没有等分
- room 图片使用 `<img>`，而不是 `div + background-image`
- meta 中使用半角 `|` 或在 `｜` 两侧加空格
- 含括号的普通 meta 与房型名相碰或越出 Header，却没有切换 `long-parenthetical`
- `long-parenthetical` 缺语义子槽、括号说明（或明确标记的来源备选床型）没有独占第二行、隔断线不是 1×52px/文字同色，或面积没有保持在最右语义槽；备选床型缺少唯一来源对应或与有效内容合同不一致也必须失败

## Gotchas

- ❌ **无依据缩小房型名或把Header改成上下两行** → 通用与东方都按 ROOMS-NAME-FIT-015 实测选择32/30/28/26px最大可容纳字号；放得下就保留32px，26px仍放不下先ASK。此规则替代旧的“所有房型固定32px”，不改变其他标题规范。
- ❌ **房型名称保留中文全角括号 `（）`** → 一律规范为英文半角 `()`；只替换括号字符，不改括号内文字或其他名称内容。由 `ROOMS-NAME-PARENS-007` 阻止不合规交付
- ❌ **在 Rooms asset 内复制“房型介绍 / ROOM SELECTION”标题或标题间距** → module title 由 Full Poster composer 唯一负责，Rooms 正式引用从 `.rooms` 开始
- ❌ 用 `<img>` 标签在 flex 容器里 → 没显式 height 会溢出。**必须** `<div>` + `background-image`
- ❌ **房型图片使用 `background-position:center` / 居顶或逐张随意设锚点** → 所有房型主图与双图统一 `background-position:center bottom`，最终 computed value 必须是 `50% 100%`；由 `ROOMS-BOTTOM-ALIGN-006` 阻止不合规交付
- ❌ 把 figma metadata 里 `<text height="50">` 当成 `font-size:50px` → 那是 bounding box 高度（≈ font-size × line-height）。**真实 font-size 在 design_context React 代码里 cite**
- ❌ 按"楸野田园字号大"臆造 Style B 加大字号 → 实测两家都用 32/22。**不分 Style，只分内容数量**
- ❌ **把房型图片分成“使用 / 备用”并擅自遗漏** → 图包中该房型的全部图片都要使用；只有用户明确删除才可排除
- ❌ **双图无并排要求却恢复pair** → 默认`.room__stack`上下展示；只有明确左右并排请求才用`.room__pair`。通兑候选图数量不决定展示图数，先落实默认单图选图。
- ❌ **为4张以上或竖图发明 Rooms 布局** → Rooms 只支持每房型1–3张横图；超范围输入直接阻止并报告
- ❌ Section opener 加未验证的 hero bg 图 / 装饰线 → 没源头不要加，纯文字标题即可
- ❌ Header 用相同 `top:X` 把房型名和 meta 强对齐 → 用 flex `align-items:center`（跨模块规则 #1）
- ❌ 双图不等宽 → 用 `flex:1 1 0; min-width:0` 强制等分
- ❌ **因为多张图片内容相似而筛选或省略素材** → 相似内容不能覆盖“图包图片全部使用”的硬规则；可以调整裁切或在不漏图的前提下安排顺序，但每张图都必须展示
- ❌ **room__meta 单独给 muted 色** (`color:#8b6f47` / `#6e6b4a` 等) → meta 字色 = room__name 字色（跟 `.room__header` 容器色 inherit, 不在 `.room__meta` 写 `color:`）。整 row 一色视觉块感统一，不再拆"主名 + 副 meta"层级 ⭐ (2026-05-22 用户规定: 房型介绍颜色统一房型名色)
- ❌ **room meta 文本加 CJK-数字空格** (如 `1 张 1.8 米大床 ｜ 36m²`) → 严格按 wireframe 紧贴 `1张1.8米大床｜36m²`，｜两侧也不留空格 (cite [[feedback-no-added-cjk-digit-spaces]])
- ❌ **房型面积写中文单位**（`平方米` / `平米` / `㎡`）→ 房型介绍 meta 统一用英文 `m²`。例：`35–39平方米` → `35–39m²`，`110㎡` → `110m²`。这是房型 meta 的固定规范，不跟随 PDF 中文单位。
- ❌ **把线框里的拼接顺序直接塞进 `.room__meta`** → 先识别“床型”和“面积”字段，再按 asset 固定语义槽输出 `床型｜面积`；例如 `104m²｜1张2米特大床` 必须映射为 `1张2米特大床｜104m²`。这不是改写内容，而是套用 asset 的字段关系。
- ❌ **凭字符数决定是否使用多字 Header** → 字体、房型名和可用宽度都会改变结果；先渲染普通版并测量。只有发生实际碰撞/越界才切换，但一旦切换必须完整复用 `long-parenthetical` DOM 与样式接口。

---

## 正式 Asset

- `assets/standard/manifest.json` — 普通 Rooms 唯一路由入口
- `assets/standard/rooms-standard.html` — canonical 通用 asset，覆盖 1 张、2 张左右排列、1+2
- `assets/room-meta-long-parenthetical.html` — 普通同行 Header 实测放不下时使用的结构例外
- `assets/legacy/` — 历史酒店 demo，仅供追溯和查看，不得作为新海报的普通 Rooms 路由

---

## 范围外

- 每房型4张及以上图片，以及任何竖图/方图 Rooms 排版：不提供布局扩展，直接报告输入不符合当前房型规范
- 房型 card 子组件（如 amenity 标签、价格按钮）：当前 figma 未见，按需补
