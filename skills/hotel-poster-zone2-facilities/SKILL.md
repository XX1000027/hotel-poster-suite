---
name: hotel-poster-zone2-facilities
description: >-
  Load for the freely composable zone2 facilities sub-section of a Chinese hospitality promotional H5 poster.
  List-style regions with one photo per item prefer the flexible F1 two-column grid; other facilities use frames selected by photo count.
  Triggers include zone2, 做 zone2 X, 排 N 个设施 M 张图的设施介绍, 按 frame 拼设施模块, and 公区设施部分排版.
  Do not load for branded complete public-area requests such as 做悦慕山式公区, 套 t1 公区, or 做从来漫式公区; use hotel-poster-public-area instead.
  Not for hero, package, rooms, notice, or zone1 narrative modules.
---

## 首次使用与执行前检查（共享版）

首次在本会话使用本套件时，先简短告知用户：“本套件已做安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。我会先检查本次所需环境、字体和素材，缺失时给出处理方法；成品仍需逐项验收。”同一会话不重复提醒，环境变化或新问题出现时再说明。

在生成前运行共享预检脚本 `../hotel-poster-full-poster/scripts/check_reuse_environment.py`（相对本 SKILL.md 所在目录解析为绝对路径）。读取 PDF 加 `--pdf`，读取 Excel 加 `--xlsx`，浏览器预览或 PNG 导出加 `--render`；每个已选源文件、HTML asset、图片及字体文件用 `--file /absolute/path` 检查。先确定任务实际依赖，不为未使用的功能要求安装环境。

把输出中的 blocked 项用用户能理解的语言说明具体影响和修复方法，暂停受影响步骤；其他独立工作可继续。预检脚本缺失或无法运行时明确说明“预检未完成”，不可视为通过。按本模块规范检查所选系统字体是否可用，不能静默替换字体。非 macOS 平台告知字体与排版待验证。预检 passed 只代表所选环境检查通过，不代表文案、字体效果、视觉或 PNG 已验收；继续执行原有模块及交付检查。提醒不要求用户额外确认才能开展已授权工作。

**大横图统一尺寸（用户确认）**：同一完整海报内，Zone1/Zone2的大横图统一尺寸；790px画布采用710×380px，与S1单张大横图一致。仅“2+3”组合中的横图沿用该组合专用几何。上1下2的顶部大图、双张纵排中的每张大图均不例外；不得分别沿用不同资产的360/400/455.6758px历史高度。保持cover取景并复核主体。此规则不指垫图、Hero或小图。


**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**三列竖框（图包 `S1 3c`）：** 选用共享 `three-column-portrait-frame`，三框各226×280px、间距16px；支持横图逐张取景。文件夹`3c`不是旧内部上1下2的`3c`。调用与命名见[3c版式](../hotel-poster-public-area/references/three-column-portrait-frame.md)。 `S1 stack+3c`表示先将其余图片全宽上下堆叠，再接底部三列；未标“水平”的普通横图不自行并排。逐图取景优先主体完整及更多有效环境信息；具体分配与顺序规则见同一说明。



**现代风格入口：** 用户要求现代模板、现代套餐/公区/房型/须知时，读取[现代 Frame108 模块调用](../hotel-poster-full-poster/references/modern-style.md)及对应manifest。现代与东方、野奢并列；Zone1、Zone2和房型垫图使用共享独立背景层，避免重复裁切或随正文拉伸。当前只有列明组合已验证，其余按内容路由适配；套餐保持同一完整family。 现代垫图灰色渐变沿用共享`theme.css`与`backdrop-contract.json`的`current_defaults.shade`（#1E2328，0%/.26、40%/.52、85%/0，图层opacity:1）；不要从旧source_layers恢复旧色值。

# Hotel Poster zone2 设施介绍

公区垫图在最终放大取景下检查清晰度；优先高清同源图，必要时保真增强并核对真实设施结构。清晰化与遮罩深浅分开处理，执行[共享垫图清晰度流程](../hotel-poster-full-poster/references/backdrop-image-quality.md)。

## 图片适配执行指引

**横竖混排的长文案选版（用户偏好）：** 先按当前主题字号、行高和候选正文槽宽度评估实际换行与高度，再选择 layout；不以固定字数作为门槛。若嵌入正文会明显挤压横图、迫使竖图或整组过高、造成不自然裁切或阅读失衡，直接选择已登记的纯图片骨架搭配独立正文，不再使用嵌入式，也不需要再次询问。短文案且比例协调时仍可选 Style 5 / Overlap。此偏好优先于下文按横竖数量给出的嵌入式默认；例如 2横+1竖可使用 `portrait-stack-1p2l` 后接本模块合法独立正文。保留全部图片、原文及已确认 section 归属，不靠缩小字号、删文或拆散已确认语义来迁就版式。沿用现有 layout_decisions / selection_override 记录实际选型理由与本用户偏好，按既有流程冻结资产并预览，无需增加字数门禁或报告。

**文段拆分的编辑判断（用户偏好，非机械分段规则）：** PDF的句号、换行或单元格边界不是唯一分段依据。先通读原文并查看各组实际配图；同一长句在逗号处发生明确的场景或主题转换，且后续图片能对应时，可以按完整语义拆成几段。保持原文顺序、事实和修饰关系，不补写内容，不按图片组数平均分配，也不要求每组都有正文。若整段共同描述同一主题、拆开会打断语义，或不拆也有自然的图文关系，则保留整段，后续图片可作纯展示；不默认全放S1，也不默认每组必拆。拆与不拆都成立且差异很小时，以阅读连贯为优先直接选择并在既有内容合同记录理由；只有选择会明显改变图文归属且无法判断时，才简短展示候选边界请用户确认。用户已确认的分配保持不变。此判断适用于Zone1和Zone2；S1/S2是模块内部section编号，不等同于Zone1/Zone2，不因拆段自动跨模块搬移。仅调整段落归属或分隔，不改变原文内容。用户已确认的段尾标点处理：拆分后独立展示的叙述段落以中文句号“。”收尾；原切分处的逗号、分号或顿号改为句号，原来没有结束标点则补句号，原有句号不重复添加。此处理仅用于完整叙述段落，不用于标题、标签、设施名称或列表碎片；引号或括号内部标点按语义保留，不机械替换内部字符。原始PDF证据逐字保留，调整后的标点写入有效content-contract，并注明来源为用户确认的段尾标点规范，避免将调整后的句号伪装成PDF原文。沿用现有来源完整性和图文映射检查，自动检查不替代语义审查。

先盘点整组并选asset，再按原图片框裁切；补图或换图后只复看受影响的整组。执行细节见[共享图片适配](../hotel-poster-public-area/references/photo-fit-review.md)，合并进现有预览，不新增检查步骤或报告。


**野奢风格入口：** 用户要求野奢风格时，读取[野奢单店模块调用](../hotel-poster-full-poster/references/wild-luxury-style.md)及其 manifest 中当前模块来源。野奢与东方并列，按模块调用；Package 先按文案选 layout，缺少对应野奢 family 时在实际任务中适配、验证并沉淀，不强行套用 H 示例。参考可调用与已验证资产分开记录。

**野奢 Zone2 已登记：** [调用说明](references/wild-luxury-zone2-style.md)与其 manifest 收录已确认的原生 F1＋S1 图内标题组合，复用统一野奢模块标题。Figma 未提供 Zone2；四格仅为示例，不固定项目数量，其它组合不视为已验证。

**共享竖图叠横图（FP-PUBLIC-PORTRAIT-STACK-034）：** 纯图片及每图可选设施标签可选 `portrait-stack-1p2l`（左竖 325×536，右侧两横各 377×264，gap 8px，整体 710×536）。上方再加 710×400 横图时选 `top-landscape-portrait-stack-3l1p`（整体 710×944），直接复用下方原子、层间 gap 8px。两个布局均可跨 Zone1/Zone2 使用；标签有来源才显示，长名称可在完整圆括号组前断行。没有内嵌正文槽；长文案采用非嵌入式时，可与本模块合法独立正文组合，不把正文塞入图片原子。几何来源为用户确认的纳主藏邸 Zone2；以后复用直接选择 registry 登记的 asset，不再覆盖 F1 网格来模拟。共享 HTML/CSS 见 `../hotel-poster-public-area/assets/shared-portrait-stack-1p2l.html` 与 `shared-top-landscape-portrait-stack.html`。


**机器门禁：** 生成或修改本模块前读取 `references/gate-contract.json`。Harness 会从命中的 asset 路径自动发现并冻结该 contract。新增任何“必须/禁止”硬规则时，必须同步增加唯一 rule id、机器 checker、可执行 assert（如适用）和负例回归；缺一项则本 Skill 未完成。

公区介绍下半段，设施分块铺排。遇到“区域/设施名称罗列 + 每项 1 张图”的列表型输入时，优先使用数量可变的 F1 两列网格；其它输入再按**每个设施的照片数**选择 frame，独立 frame 之间固定 56px 间距。

**与 zone1 的关系：** zone1（酒店叙事/lead+body）由 `hotel-poster-public-area` 处理；zone2（设施分块）由本 skill 处理。两者同属“公区介绍”模块。Zone2 的 atomic asset、`.facility` 与 `[data-zone2-layout]` 四边 `padding:0`；当 Zone2 紧接 Zone1 时，只有 public-area/full-poster 组合层创建的 Zone2 subsection 入口 wrapper 承载 `padding-top:100px`。若公区只有 Zone2，则不再额外添加这份子区切换间距。

**共享 layout registry：** zone1 与 zone2 的 layout 原子默认双向通用，统一记录在 `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-public-area/assets/public-area-photo-layout-registry.json`。Zone2 选型必须搜索 registry 的全部候选，不能只搜本目录的 f1-f9；Zone1 的 Style 5、Overlap、stack、1+2、1横+Style5 等，只要图片方向、数量和文案槽匹配，都可直接用于 Zone2。复用完整 layout 时保留其 DOM、几何、gap 和图文嵌入关系；只把语义角色改成设施内容，并继续遵守 Zone2 的模块标题、设施标题位置和文案来源规则。

---

## § 0. ⭐ 决策路径（最重要）

**输入：** 线框给出 N 个设施，每个设施 M_i 张照片（用户已挑好图，cite [[feedback-user-picks-photos]]）。每个设施文件夹内的全部照片都是必须使用的正式素材，不存在后备图；`M_i` 必须按真实全量计数。

**sN section 绑定：** 图包 `zone2/s1、s2、s3…` 是 section 顺序证据，不是设施名称。解析器必须按数字自然排序（`s1,s2,…,s10`），并将 PDF 第 N 个 Zone2 section、图包 `sN` 和 HTML 第 N 个 section 三方绑定。PDF 的设施项 `zone2.items` 与 section 是两层结构：多个设施项可以共同位于一个 section，禁止用 item 数量冒充 section 数量。只有 PDF section 边界与 `sN` 文件夹数量一致时才能按序自动确认；不一致或 PDF 边界尚未解析时 fail closed。每个 `sN` 内全部图片归属于同一 section。内容合同必须在 `zone2.sections[]` 冻结 `id:z2-N`、`section_index:N`、`source_group:sN`、`photo_count`、`required_image_paths`、`item_refs` 和 `body_ref`；每一段来源正文必须被且只被一个 section 引用，禁止跨 section 合并、互换、复制或遗漏。HTML 对应根节点必须同时声明 `data-zone2-item-id="z2-N"` 和 `data-zone2-source-group="sN"`。**正文归属与正文位置是两件事：** 归属由 `body_ref → z2-N` 锁定；位置由当前选中 layout 的合法文字载体决定，可在图上、图下、图侧或图文内嵌，不得将“所有正文都在图下”当成通用规则。
字段结构以 `references/zone2-source-facts-v1.schema.json` 为准。

**全量用图硬规则（2026-07-13）：** 最终每个设施 `展示图片数 = 图包图片数`。只有用户明确点名删除时才可排除。未命中已验证 frame，或不确定 4 张/6+ 张、横竖组合、主次顺序时，先 ASK 用户选择能容纳全部图片的布局，不能弃图或自行造 frame。

**用户素材编组意图（强默认）：** 精确 `1横+1竖+来源正文` 使用基础 Style 5。精确 `2横+1竖+来源正文` 使用 `shared-landscape-plus-style5-2l1p-v2` 和 `assets/zone2-landscape-plus-style5-v2.html`：新增横图独立置于上方，下方 Style 5 保持原样；上方横图到 Style 5 与 Style 5 左右图片间距统一为 16px。精确 `2横+3竖` 在 Zone1 和 Zone2 都优先使用共享 `layout-5mosaic-3p2l`；是否存在来源文案不改变这个图片骨架。

### Branch A — Frame1 数量可变两列网格（先判语义，再判是否标名）

F1 只定义两列图片几何，不自动赋予逐图设施名。`N` 不限于 6；asset 的 6 格只是示例，不是数量合同。先在 `content-contract.json.zone2.items[]` 冻结下列两种互斥语义：

- `facility_item`：图包明确给出逐项设施名，且每个 item 恰好 1 张图。写入 `semantic_role:"facility_item"`、`photo_count:1`、`render_label:true`；每格必须且只能显示该 item 的精确名称，使用 S1 图内底部 overlay。
- `section_group`：一个 section/group 名下有多张图片，例如“工坊、大堂”文件夹内 6 张图，但没有 6 个逐图设施名。写入 `semantic_role:"section_group"`、真实 `photo_count:N`、`render_label:false`；使用纯 F1 图片网格，禁止把组名重复贴到每张图，也禁止插入隐藏 label 充 validator。

两种模式都只渲染真实图片，不为凑 6 格添加空 cell、占位设施或虚构文案；同一个 F1 grid 不得混合两种语义。

参见 `assets/f1.html`（纯图片结构资产）与 `assets/f1.png`（视觉参考）。

**奇数单图设施的关键大图（ZONE2-F1-ODD-FEATURE-020）：** 对 `facility_item` 列表，图片数为3、5、7等奇数时，允许选择一张关键图跨两列，使用 `assets/f1-odd-feature-s1-overlay.html`。大图置于首行，其余图按原顺序两两排列；3张即“1+2”。“两倍大图”指占两列宽，采用710×400高框，其余351×240，gap8px，仍须通过20%垂直裁切预算，不能机械压成710×240。用户指定优先；否则可根据来源明确的核心设施或主图信号选择，并记录理由，关键图无法确定时再询问。

在 `content-contract.zone2.featured_item` 冻结 `id` 和 `reason`；grid声明 `data-zone2-featured-item`，对应唯一cell使用 `.cell--featured`。保留各设施1张图、精确图内名称、原始DOM顺序，CSS仅将关键图视觉置顶；不增删图片、不补空格。该变体不用于偶数列表，也不将无逐图名称的多图 `section_group` 自动变成设施列表；单张图使用现有single-tall。普通列表与多图设施的3A/3B/3C路由保持独立。

### Branch A2 — 任意图片 asset + Zone2 外部整段正文

Zone2 普通图片 asset 只负责图片几何与设施标签，不需要内置正文槽。只要线框或 `content-contract.json.zone2.body` 明确提供一整段 Zone2 介绍，Full-poster 组合层就在全部普通图片 layout carrier 之后统一生成一个 `.zone2-copy`。F1、F2–F9 及其它共享 registry 的纯图片 layout 均适用，不得因为 asset 文件本身没有正文节点而丢弃、移动或改写正文。

普通外部正文顺序固定为：

1. Zone2 标准模块标题；
2. 完整 F1 图片组；
3. `.zone2-copy` 整段正文。

东方完整海报的 Zone2 大标题必须执行 full-poster `FP-ORIENTAL-TITLE-ACCENT-020/021/022`：保留所选 F1/共享 registry layout 的 DOM、图片关系和标题字号，只通过共享 Theme 增加 ASCII `[ ]`、canonical 色块和东方 tokens。东方不是新的 Zone2 layout；禁止因此改变设施标签语义或图片方向。Zone1 的排除规则不得扩散到 Zone2。

东方 Zone2 的来源正文 `.zone2-copy` 必须与东方 Zone1 正文使用同一文字角色：24px/1.6 Sky Heart、Oriental heading 色、540px 文本宽度。不同 section 可以更换图片 layout，但不得因此切回 PingFang 默认正文、改变字号/行高或为某一段单独换色。

正文必须位于图片组之后，禁止插在模块标题与图片之间。固定使用与 Zone1 正文相同的
`PingFang SC Regular 24px/1.6`，宽 `540px`，上间距 `28px`，水平居中且文字居中。
`f1-body-below.html` 与 `f1-s1-chill-overlay-body-below.html` 只作为“组合层如何把正文放在图片组后”的完整示例，不是正文路由门槛。设施标签仍由 `facility_item/render_label` 语义决定。没有 `zone2.body` 时禁止生成 `.zone2-copy`，也禁止为了“丰富版面”自行编写正文。

只有 Style 5 等把正文嵌进图片构图内部的特殊 layout 才需要声明 `requiredTextSlots:["body"]`。特殊内嵌正文与普通外部 `.zone2-copy` 二选一，不得同时渲染；正文内容都必须逐字等于 `content-contract.json.zone2.body`。

### Branch B — 共享 registry 全量候选（包括 Zone1 layout）

**适用：** 不是“每项1图的罗列型区域”。先按图片数量、横竖方向和是否存在来源正文查询共享 registry；Zone1/Zone2 的来源标签不得作为排除条件。只有共享 registry 全部 layout 都无法容纳时才 ASK。

**跨 Zone 复用规则：**
- 图片骨架天然通用：任何 registry layout 均可被 Zone1 或 Zone2 选择。
- 普通图片 layout 不需要正文槽；有 `zone2.body` 时由组合层在完整图片 carrier 之后追加统一 `.zone2-copy`。只有内嵌式 layout 才校验其专属正文槽。
- Zone2 为 `2横+1竖 + 一段正文` 且正文适合嵌入时，默认命中 `shared-landscape-plus-style5-2l1p-v2`；正文继续使用下方 Style 5 的右列嵌入槽。字体由同源 `../hotel-poster-public-area/assets/shared-2l1p-triptych.css` 按主题作用域处理：通用为 PingFang SC，只有 `.poster[data-style-variant="oriental"]` 内使用东方 Sky Heart 与 heading 色；两者均保持24px/1.6和原有图片几何。
- Zone2 为精确 `2横+3竖` 时固定命中共享 `layout-5mosaic-3p2l`，不再按“Zone2 五图”自动回退 F6；有来源正文时由合法文字载体承载，没有来源正文时只渲染五图。
- 同组横竖混排是用户的版式提示，不只是图片方向统计。若命中上面的 Style 5 强默认，先评估正文实际高度与裁剪；长文案按前述偏好改用图片与正文分离的布局；不能先按“3张图”路由到3A/3B/3C。
- 复用后在 `asset-plan.preflight.zone2.layout_decisions[]` 同时记录 `registry_layout_id`、`source_skill` 和 `adapted_text_roles`；source skill 只表示资产归档位置，不限制使用模块。

`f4plus1.html` 仅作为历史兼容资产保留；新的 5 项单图罗列默认仍走 F1，不再因 `N=5` 自动切换 4+1。

先只按**图片数量 + 横竖结构**选 frame 几何；**标题放置方式是第二层决策**，不要把几何和标题样式绑死。

按每设施照片数选 frame 形态：

| 设施照片数 M | Frame 形态 | figma 实例 | 排版描述 |
|---|---|---|---|
| **2张横图** | **double-stack（默认）** / 2H（有据例外） | shared stack / f8 | 优先上下全宽展示 |
| **3** | **3-A** (3H) | f4 / f7 | 3 张水平等宽 row |
| **3** | **3-B** (big-L+2-stack-R) | f2 / f3 | 1 大图左 + 2 小图右纵堆叠 |
| **3** | **3-C** (top-full + 2-row) | f5 / f9 | 1 张顶图全宽 + 下方 2 张 split row |
| **5** | **f6 形态 (2+3)** | f6 | 2 张顶部 row (各 ~349×250) + 3 张底部 row (各 ~229×300)，gap 12 |

#### 纵向优先路由（ZONE2-VERTICAL-FIRST-021；替代 ZONE2-THREE-PHOTO-ROUTING-018）

此处“用户明确指示”包括图包原始文件夹名中的“水平排列”等字样，不限于对话文本。完整保留目录名并按 Full Poster Step 1.5 写入方向与1+2排列意图，再选择兼容资产；不能归一化为 sN 后丢弃后缀。最新对话的修改／撤销高于旧目录标记；只在没有有效方向指示时使用默认纵向。


两张横图默认 `double-stack`：复用 `../hotel-poster-zone1-narrative/assets/zone1-double-landscape-stack.html`，上下全宽展示。三张横图默认 `3-C`：上方主大图、下方两小图，先评估 `f5-tall.html`。横图不等于横向排版；首要目标是图片主体清楚完整，裁切预算仍先于布局美感。

- `主图/大图/首图/大.jpg` 或合同主图信号只锁定主次；3-C放顶部大图，明确选择3-B时放左侧大图，不再强制3-B。
- 三张图仍必须比较全部方向兼容的3-A/3-B/3-C，在 `candidate_assessment` 写明取舍。不得按数量默认3-A；3-A每张横向裁切率仍不得超过25%。
- 改选横排须有用户明确指示 `selection_override`，或 `vertical_layout_conflict` 记录 `preferred_layout`、`kind:crop-budget|subject-obscured`、具体 `image_path`、`reason` 和 `alternative_preserves_content`。不能只写“更好看/避免重复”；程序检查证据完整性，主体保护仍需人工看图。
- 混合横竖图、单图设施列表和既有专用拼图路由不变。图框高度按实际比例及裁切预算选择或登记属性覆盖，不为了纵排强行压扁图片。

**M=4 没有 native frame**（figma 9 个设施帧里没有 4 张的）。不得建议删成 3 张，也不得回退 `3-A` 弃 1。先 ASK 用户选择一个能使用 4 张图的方案；只有用户确认后才能制作 synthetic 2+2 或其它结构，并将获批结构沉淀为新 asset。

**多 frame 组合时的形态选择策略：**
- 图片清晰内容与主体完整优先，允许连续使用相同纵向布局。
- 视觉节奏只在同等内容保护效果的候选中比较，不作为强制横排的理由。

参见 `assets/f2.html` ... `assets/f9.html`（纯图片结构资产）与对应 png（视觉参考）。

### 图片比例与裁剪预算（先于样式选择）

- 先读取每张源图宽高。使用 `object-fit:cover` 且 `frameRatio > imageRatio` 时，垂直裁剪率为 `1 - imageRatio/frameRatio`。
- 把读取到的像素尺寸写入每个 Zone2 `<img data-source-width="..." data-source-height="...">`；Harness 优先使用这组冻结值，避免本地文件尚未解码时得到0。
- 垂直裁剪率必须 `≤20%`；超过时不得继续套用矮框，也不得只靠 `object-position` 转移损失。
- 全宽图片先用候选 asset 的实际图片框评估裁剪预算，不按原图比例直接输出自然高度。预算计算基准仍为 `显示宽度×源高/源宽`；20%预算对应最低高度 `ceil(显示宽度×源高/源宽×0.8)`。例如710px宽4:3图片的预算下限为426px：默认选择满足预算的已登记高框 asset，而不是选中400px框后静默改成533px。用户明确指定裁切时记录该用户覆盖；其他必要高度适配沿用属性级登记与冻结，保留整组结构与间距。
- 单张3:2横图优先 `assets/zone2-single-tall.html`（710×400），不要使用320px矮框。
- 三张图且顶部为3:2横图时优先 `assets/f5-tall.html`（顶部710×400，底部约351×240）；仅当全部主体处于安全区且裁剪率通过时才用原 `f5.html`。
- 资产计划记录实际选中的高框 asset；不要把原 `f5.html` 临时改高后仍声称复用了原几何。

### Branch B1 — 标题放置是独立决策

当 frame 几何确定后，再单独决定标题位置：

| 标题位置 | 适用 | 说明 |
|---|---|---|
| **图内底部 overlay** | 当该类别只有 1 张图时 | 标题直接置于对应图片底部，白字 + 底部渐变蒙版 |
| **图下居中** | 当该类别对应多张照片时 | 标题位于整组图片 section 底部居中 |
| **图上左对齐** | 当该类别对应多张照片时 | 标题位于整组图片 section 顶部居左；符号是否存在由具体风格决定，先不在骨架层强约束 |

当前 assets 先只沉淀**图片几何骨架**；标题位置规则如下：
- **单图类别**：标题必须进图内底部
- **多图类别**：标题放在整组图片 section 外，可选**下居中**或**上居左**

因此 f2/f3/f4/f5/f6/f7/f8/f9 的核心不是“9 个互斥样式”，而是：
- 几何层：`F1-flex-list` / `2H` / `3A` / `3B` / `3C` / `2+3`
- 标题层：`overlay-in-image` / `bottom-centered` / `top-left`

---

## § 1. Frame 形态目录（DOM + 尺寸）

所有 frame：**外框宽 710px**（在 790 海报宽内左右各留 40px margin）。

### Frame1 — 数量可变的两列罗列网格

```html
<article class="facility-grid">
  <div class="cell"><img src="..."><span class="label">餐厅</span></div>
  <div class="cell"><img src="..."><span class="label">茶室</span></div>
  ... 按真实 item 数继续，不补空 cell
</article>
```

```css
.facility-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;width:710px;margin:0 auto}
.facility-grid .cell{position:relative;height:240px;overflow:hidden}
.facility-grid .cell img{width:100%;height:100%;object-fit:cover;display:block}
.facility-grid .cell .label{
  position:absolute;left:0;right:0;bottom:0;
  padding:12px 0;text-align:center;
  background:linear-gradient(transparent,rgba(0,0,0,.55));
  color:#fff;font-size:22px;letter-spacing:4px;
  font-family:"ChillDINGothic","寒蝉德黑体","PingFang SC",sans-serif;font-weight:500;
}
```

逐项单图设施需要图片内小标题时，优先读取并复用 `assets/f1-s1-chill-overlay.html`。该资产只定义设施小标题，不改变 Zone2 模块大标题。

### Frame 4+1 — 历史兼容（新项目默认不用）

```css
.facility-4p1{width:710px;display:flex;flex-direction:column;gap:12px}
.facility-4p1 .grid4{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.facility-4p1 .card{display:flex;flex-direction:column}
.facility-4p1 .photo{position:relative;height:240px;overflow:hidden}
.facility-4p1 .photo img{width:100%;height:100%;object-fit:cover;display:block}
.facility-4p1 .last .photo{height:320px}
.facility-4p1 .label{
  position:absolute;left:0;right:0;bottom:0;
  padding:14px 8px 12px;text-align:center;
  background:linear-gradient(180deg,rgba(0,0,0,0),rgba(0,0,0,.62));
  color:#fff;font-size:26px;letter-spacing:4px;
  font-family:"Songti SC","STSongti-SC-Black","STSong",serif;font-weight:500;
}
```

- 前 4 个设施：2×2 grid，每张约 `349×240`
- 第 5 个设施：单独一行全宽，`710×320`
- label 放在图内底部 overlay，**不要**放到图下；5 张图之间的垂直 gap 必须一致

### Frame f6 — M=5 (2 top row + 3 bottom row)

```css
.f6{display:flex;flex-direction:column;gap:12px}
.f6 .top2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.f6 .top2 .cell{height:250px;overflow:hidden}
.f6 .top2 img{width:100%;height:100%;object-fit:cover;display:block}
.f6 .bot3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
.f6 .bot3 .cell{height:300px;overflow:hidden}
.f6 .bot3 img{width:100%;height:100%;object-fit:cover;display:block}
```

⚠️ **注意：** 把 `.f6` 套在内层 div 而不是直接套在 `<article class="facility">` 上 — 否则 flex `gap:12` 会污染 label 的间距（label 应在 `.facility` 下与 `.f6` 兄弟，但 `.f6` 不能是 `.facility` 本身）。详见 § 6 Gotchas。

### Frame 3-A — M=3 (3 horizontal equal)

```css
.f3a{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;height:240px}
.f3a .cell{overflow:hidden}
.f3a img{width:100%;height:100%;object-fit:cover}
```

### Frame 3-B — M=3 (1 big left + 2 small right stack)

```css
.f3b{display:grid;grid-template-columns:460px 1fr;gap:8px;height:360px}
.f3b .big{overflow:hidden}
.f3b .big img{width:100%;height:100%;object-fit:cover}
.f3b .stack{display:grid;grid-template-rows:1fr 1fr;gap:8px}
.f3b .stack .cell{overflow:hidden}
.f3b .stack img{width:100%;height:100%;object-fit:cover}
```

### Frame 3-C — M=3 (1 top full + 2 split below)

```css
.f3c .top{height:320px;overflow:hidden}
.f3c .top img{width:100%;height:100%;object-fit:cover}
.f3c .bottom{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px;height:200px}
.f3c .bottom .cell{overflow:hidden}
.f3c .bottom img{width:100%;height:100%;object-fit:cover}
```

### Frame f8 — M=2 (2 horizontal equal)

```css
.f8{display:grid;grid-template-columns:1fr 1fr;gap:8px;height:240px}
.f8 .cell{overflow:hidden}
.f8 img{width:100%;height:100%;object-fit:cover}
```

---

## § 2. 文字样式（每次输出从 S1/S2/S3 中选 1，整次输出统一）

> ⚠️ **每次输出（一张海报内）只能用一种**。不要混用 S2 + S3。只有 `facility_item + render_label:true` 的 F1 才强制 S1；`section_group` F1 不渲染标签。

### S1 — 图内 overlay（F1 罗列网格使用）

每格图片底部贴底，半透明黑底 + 白字。详见 § 1 F1 CSS。

### S2 — 下方居中「xxx」

```css
.facility__label{
  margin-top:16px;text-align:center;
  font-family:"Songti SC","STSongti-SC-Black","STSong",serif;
  font-weight:500;font-size:26px;letter-spacing:6px;
  color:{图包气质决定的 heading 色，如 #3a2818 暖棕 / #1d2945 冷蓝};
}
.facility__label::before{content:"「";color:{muted,如 #8b6f47};margin-right:2px}
.facility__label::after{content:"」";color:{muted};margin-left:2px}
```

气质：**clean / journal / 居中对称**。适合现代简约图包、坐忘式 zen 度假、雅致酒店。

### S3 — 上方左对齐（符号版或纯文字版）

```css
.facility__label{
  margin-bottom:16px;
  font-family:"Songti SC","STSongti-SC-Black","STSong",serif;font-weight:500;
  font-size:26px;letter-spacing:6px;color:{heading 色};
}
.facility__label::before{content:"·-";color:{muted};margin-right:6px}
/* 或 content:"｜" */
```

变体：
- `top-dot`：`·-xxx`
- `top-bar`：`｜xxx`
- `top-plain`：只保留 `xxx` 文字，不加符号（如 `f6`）

气质：**杂志感 / 错落 / 编辑感**。适合自然山林、民俗、古镇、禅意茶室图包；其中 `top-plain` 更克制，适合大面积多图或花园类安静场景。

### 选择依据

按图包气质决定（cite [[feedback-color-consistency]] 的图包→色调映射）：

| 图包气质 | 推荐文字样式 |
|---|---|
| 现代简约 / 雅致酒店 / zen 度假 | S2 「xxx」 |
| 自然山林 / 民俗 / 古镇 / 茶禅 / 户外野奢 | S3 ·-xxx |
| 6 设施 × 1 张标准网格 | S1（强制） |

---

## § 3. 尺寸 + 间距

| 项 | 值 | 间距等级 | 说明 |
|---|---|---|---|
| 海报总宽 | **790px** | — | 与 hero / package / rooms / notice 一致；超出即 ❌ cite [[feedback-no-overflow]] |
| Frame 外框宽 | **710px** | — | 海报内左右各 40px margin |
| Atomic asset / `.facility` / layout padding | **0** | — | 图片与设施布局自身不拥有子区或模块边界间距 |
| 同 frame 内格间 gap | **8px** | **L1** | grid / multi-cell 内部 |
| Label 距图（S2/S3）| **16px** | **L1** | 实测 32 / 24 都太松，16 刚好 |
| Frame 之间间距 | **56px** | **L3 起点** | 2026-05-25 调整 48→56；原 48 视觉偏紧，56 = L3 下限，是 zone2 同子区内的"半隔断" |
| **zone1 → zone2 子区切换间距** | **100px** | **L3+** | 仅当 Zone1 与 Zone2 同时存在时，由组合层的 Zone2 subsection 入口 wrapper 单独以 `padding-top:100px` 承载；禁止同时在 Zone1 尾部加 100px |
| 公区 → 房型 跨模块间距 | **100px** | 海报特殊 (≈L4) | cite [[feedback-module-spacing]] |

**spacing-hierarchy（cite [[feedback-spacing-hierarchy]]）：** zone2 的 4 个间距值（8 / 16 / 56 / 100）落在 L1 / L1 / L3 / L3+，符合 4 级 hierarchy；不能用 32 一刀切（破坏视觉节奏）。

**zone2 是子区，不是独立 module：** 整张海报模块顺序仍是 hero / package / public-area / rooms / notice，zone2 嵌在 public-area 内（zone1 之后）。zone2 起始位置 = zone1 末尾 + 100px 子区切换间距（由 public-area/full-poster 组合层统一控制），**zone2 独立 demo 自身不再加 module padding-top**。cite [[feedback-module-spacing]] [[feedback-spacing-hierarchy]]。

---

## § 4. 颜色（继承 [[feedback-color-consistency]]）

zone2 的所有色（label 文字色、overlay 蒙版色、引号符 muted 色）必须与海报整体色调一致 — 跟图包气质走，不能凭空选橙/红/蓝。

### 4.1 图包气质 → 色调映射

| 图包气质 | heading 色 (label 主文字) | muted 色 (引号符/前缀) |
|---|---|---|
| 暖棕 (山雪/木质/温泉) | `#3a2818` | `#8b6f47` |
| 冷蓝 (海岛/天空/玻璃) | `#1d2945` | `#6e8aa8` |
| 冷灰 (城市/工业) | `#1d2945` | `#8b8b8b` |
| 暖灰米 (古镇/茶禅) | `#5a4a3a` | `#a8967c` |
| 暖绿棕 (森林/山林) | `#2e3a1d` | `#5d6e4a` |

### 4.2 文字色 3 档分层（cite [[feedback-color-consistency]] 派生规则 3）

zone2 通常只用到前 2 档（heading + muted），但若有 hover/extra meta 则取第 3 档：

| 档位 | 用途 | 暖系 | 冷系 |
|---|---|---|---|
| 重 | label 主文字 | `#3a2818` | `#1d2945` |
| 中 | 副信息（暂未用） | `#5d453e` | `#2e4a6e` |
| 淡 | 引号符 / 前缀 | `#8b6f47` | `#6e8aa8` |

### 4.3 禁用纯黑/过深陷阱（cite [[feedback-color-consistency]] 派生规则 2 + 4）

- ❌ **`#000` 纯黑**：白底海报里显得割裂，用 `#3a2818` 暖 / `#1d2945` 冷 替代
- ❌ **`#3a2818` 用于 1px 描边/小图标**：在小尺寸下肉眼接近黑，识别度差。zone2 没描边/图标元素，无此风险，但若未来扩展（如加分隔线/小 tag）必须避免

### 4.4 描边色 = 同位 bg 色（cite [[feedback-color-consistency]] 派生规则 1）

zone2 现状无描边元素。若未来扩展（如给某个 frame 加边框），描边色必须等于同位 bg 色（保持视觉一致），不要描黑/灰。

### 4.5 Frame1 S1 overlay

`linear-gradient(transparent, rgba(0,0,0,.55))` 普适，文字 `#fff`。这是 overlay 文字唯一允许用 `#fff` 的场景（因为底色是黑渐变蒙版，对比度必需）。

### 4.6 字体跨 zone 一致性

Zone2 字体按语义角色分开：
- 选中S1时复用`zone2-layouts.css`内置的ChillDINGothic可变字体（400–700，标签取500）；必须加载真实字体文件，禁止把Regular静态字体声明成500来冒充Medium。浏览器检查字体加载状态以及最终字号、行高、字重、字距，不能只查CSS里是否出现字体名。
- 模块大标题：**Songti SC Bold 44px**。
- S1 图片内设施小标题：**ChillDINGothic Medium 500 22px**，回退寒蝉德黑体 / PingFang SC。
- S2/S3 图外 section 标题：保持所选资产定义，不得反向覆盖 S1 图片内小标题。
- 引号符 `「」` / 前缀 `·-`：跟随 muted 色

与 zone1 字体一致性：
- zone1 标题与 zone2 模块大标题使用 **Songti SC** 系列；S1 图片内设施小标题是独立语义角色，使用 ChillDINGothic。
- zone1 正文（26px PingFang SC Regular）跟 zone2 frame1 S1 overlay 文字非同一族但同体系（PingFang 是 sans）

模块大标题内部不得混用字体；Songti 模块大标题与 ChillDINGothic 图片内设施小标题可以并存，因为二者语义层级不同。正文仍统一使用 PingFang SC。

---

## § 5. 工作流

1. **读线框，列出所有设施名**（如 酒吧 / 咖啡厅 / 花园 / 茶室）→ 得到 N
   - **设施名严格按线框原文**（"咖啡厅" 不要写 "Cafe"，"非遗体验" 不要缩成 "非遗"）— cite [[feedback-wireframe-fidelity]]
   - **设施顺序按线框列出**，不要重排
   - ⭐ **zone2 板块标题不固定为"设施"**：根据线框文案确定 CN 标题 + EN 配文（如"客房/GUEST ROOM"、"餐饮/DINING"、"公共设施/FACILITY HIGHLIGHTS"），严格以线框为准
2. **用户挑图：**
   - 默认用户已挑好图（每设施 M_i 张），列出 (设施名, M_i, 文件名)— cite [[feedback-user-picks-photos]]
   - 这里的“挑好”表示全部图片都要使用；仅当用户明确点名删除时才可排除。“你自己选”只授权选择主次和版位，不授权省图
3. **走决策路径（§ 0）：**
   - 同组同时含横图+竖图且有来源正文 → `2横+1竖` 直接选 `shared-landscape-plus-style5-2l1p-v2`，`1横+1竖` 选基础 Style 5。
   - 若存在来源明确的 `zone2.body` → 图片 layout 仍只按图片数量、方向和标签语义选择；普通 layout 由组合层在全部图片 carrier 后追加 `.zone2-copy`，内嵌式 Style 5 才使用专属 body slot
   - 若是逐项命名设施、∀i M_i=1 且不存在 `zone2.body` → Branch A `facility_item`（数量可变 F1 + S1 精确名称）；若一个分组名下有多图但无逐图名称 → Branch A `section_group`（数量可变纯 F1，无标签）
   - 否则 → Branch B（Frame 2-9 自由组合）
4. **Branch B：** 先检索共享 registry 的全部 layout（包括 Zone1 Style 5/Overlap/stack 等），再按 M_i、方向和文案槽选型；只有无匹配项时才限制在 f2-f9 或 ASK。多 M=3 设施时错开兼容形态。
   - M_i=3 时先执行“M=3 路由门禁”：识别主图信号、优先3-C、比较3-A/3-B/3-C及裁切，再考虑相邻节奏；视觉错款不能推翻主图与裁切硬约束。
   - M_i 没有命中已验证 frame 时先 ASK，不能用少图 frame 丢掉剩余图片
5. **选文字样式（§ 2）：** 看图包气质决定 S2 / S3（**整次输出统一**，不混用）
6. **取颜色（§ 4）：** 由图包气质 → heading + muted 色（不用 `#000`、不与海报其它模块色调冲突）
7. **渲染 HTML：** 每个 frame 按 § 1 CSS，frame 间 56px，label 按 § 2 选定样式
8. **自检：**
   - [ ] 宽 ≤ 790、frame 内容 ≤ 710（不溢出，cite [[feedback-no-overflow]]）
   - [ ] 设施数 = 线框 N、设施名原样保留、顺序未变（cite [[feedback-wireframe-fidelity]]）
   - [ ] F1 已按冻结语义路由：逐项单图 `facility_item` 才用 S1；多图 `section_group` 为纯图且无任何 label 节点
   - [ ] 颜色与海报其它模块协调（cite [[feedback-color-consistency]]）
   - [ ] frame 间距 56 / label-img 16 / cell gap 8（cite [[feedback-spacing-hierarchy]]）
   - [ ] Zone2 atomic asset、`.facility` 与 `[data-zone2-layout]` 四边 padding = 0；若前方存在 Zone1，Zone2 subsection 入口 wrapper 单独承担 `padding-top:100px`（cite [[feedback-module-spacing]]）
   - [ ] 每个实际 layout 根节点必须声明 `data-zone2-layout="{registry token}"`；该节点与 `.facility` 四边 computed padding = 0。Zone1→Zone2 的 100px 只能由子区入口承担，不能塞进图片 layout
   - [ ] 对照 § 6 Gotchas 再扫一遍：逐项单图设施优先 F1+S1；多图分组优先纯 F1 或匹配 frame，组名只处于 section 层级、整张不混用 S2/S3
   - [ ] 有整段正文时，普通 layout 的 DOM 顺序为 title → 全部图片 carrier → 唯一 `.zone2-copy`；正文必须紧跟最后一个 carrier。内嵌正文 layout 不得再生成外部 copy；无正文来源时两者都不得出现
   - [ ] 每个设施 `used image count = M_i` 且 `used_image_paths = required_image_paths`；只有用户明确删除的图片可进入排除清单
   - [ ] PDF section 数量 = `sN` 文件夹数量 = HTML `data-zone2-item-id` 数量；`sN` 自然排序、逐组图片数和路径均与冻结绑定一致
   - [ ] 每个混合横竖图片组已优先评估 Style 5；未使用时有明确的用户指定、正文缺失或裁剪/主体安全区冲突记录
   - [ ] 每个三图 section 都冻结了全部兼容候选的比较；主图已进入所选3-C顶部或获准3-B左侧大图；3-A 的每张横向裁切率均 ≤25%
   - [ ] 手动运行 `poster-module-validator.py zone2`，通过后再交付
9. **demo 给用户看，等确认 OK 才能更新 skill / 沉淀（cite [[feedback-demo-first]]）。** 不要直接改 SKILL.md / assets，先在 `~/Downloads/{品牌}-zone2-demo.html` 出 demo，用户拍板后再 sediment（如有需要）。

### 5.1 完整公区组合（zone1 + zone2）

当 zone1 + zone2 在同一海报内组合：

```html
<section class="gongqu" style="padding:0 40px">
  <article class="z1">...zone1 内容...</article>
  <section class="z2" style="padding-top:100px">
    <article class="facility">...facility 1...</article>
    <article class="facility">...facility 2...</article>
    ...
  </section>
</section>
```

**组合规范（与 zone1 SKILL § 5.1 镜像）：**
- **zone1 ↔ zone2 间距 100px**（由 zone2 `padding-top:100` 承载）
- **字体按同一语义角色跨 zone 一致** — 模块标题遵循对应主题，正文遵循正文角色；S1图内设施标签独立使用ChillDINGothic 22px/500，不能被模块标题或正文样式覆盖（详 § 4.6）
- **色调跨 zone 一致** — heading + muted 按图包气质同一套（§ 4.1，cite [[feedback-color-consistency]]）

---

### § 5.2 Codex adapter（manual-hook 等价步骤）

zone2 产出后必须手动跑：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py zone2 /absolute/path/to/zone2-demo.html
```

validator 会额外卡住这些高频错误：
- 完整输出缺 zone2 板块标题（纯几何 asset 文件 `f1-f9/f4plus1` 除外）
- 单图类别标题被放到图片外
- 多图类别标题被塞进单张图片内，而不是放在整组 section 外
- 同一张海报混用 S2「xxx」和 S3 顶部前缀标题样式
- f6 的 `gap:12px` 直接挂到 `.facility` 外层，污染 label 间距
- `·` 两侧或中文数字之间被额外加空格
- Zone2 `.facility` 或所选图片 layout 根节点存在任意非零 computed padding（包括复用 Zone1 Style 5 时遗留的底部 padding）
- 任一 Facility 缺少唯一的直接子级 `data-zone2-layout` 根节点；F1 独立 grid 也必须在 grid 自身声明该属性

## § 6. Gotchas

- ⭐ **zone2 板块标题字号 = 44px**（与 module section title 同级：套餐详情/房型介绍/购买须知/公区酒店名 统一 44px Songti SC Bold 居中）。不是 zone1 section 小标题的 32px。(2026-06-09 用户规定)
- ⭐ **zone2 必须有板块标题**：完整海报中 zone2 不能只裸露设施图；标题 CN/EN 按线框语义确定，如 `公共设施 / FACILITY HIGHLIGHTS`，字号遵循上一条 44px。
- ⭐ **所有单图类别标题都放图内底部**：不只 4+1，凡是某个类别只对应 1 张图，小标题都必须放在该图片底部 overlay；不要挪到图外。
- ⭐ **多图类别标题只放 section 外**：当某个类别对应 2 张及以上照片时，标题只能放整组图片的**底部居中**或**顶部居左**，不要再塞回单张图里。
- ⭐ **F1 数量不设为 6**：只要是罗列型区域且每项 1 图，就优先 F1；2 列自动增行，只渲染真实 item，不补空格。
- ❌ **Label 距图 32px 或更大** → 太松，破坏 frame 紧凑感。**固定 16px**（实测调整）
- ❌ **普通多 frame 间距用 32 / 64 / 80 等其它值** → 必须 **56**；F1 内部 cell gap 固定 8px
- ❌ **整张海报混用 S2 + S3** → 每张海报内只能用一种文字样式
- ❌ **F1 S1 overlay 与其它 frame 混搭** → 罗列型单图区域应作为一个完整 F1 网格，不再拆成多个单图 frame
- ❌ **把 Zone2 整段正文放在标题与图片之间，或挂进某个图片 cell / facility 内** → 普通 layout 的来源正文由组合层固定为最后一个完整图片 carrier 的紧邻后继兄弟节点；asset 是否内置正文槽不影响此规则
- ❌ **把“无正文 F1”自动等同于逐图 label** → 错。`f1-body-below` 不渲染图片内设施名；无正文 F1 也只有 `facility_item + render_label:true` 才使用 S1，`section_group` 必须无 label 节点
- ❌ **自行增加介绍、英文尾注、品牌署名或氛围句** → 只有线框、内容合同或所选 Asset 明确提供的文字槽可以渲染
- ❌ **把 F1 示例的 6 格当成数量限制** → F1 是数量可变的两列网格；4、5、6 或更多 item 都按真实数量生成，不补空格
- ❌ **把 `padding-top:100px` 加进 Zone2 atomic asset、`.facility` 或 `[data-zone2-layout]`** → 这些内部根必须为 **0**；仅当 Zone1 位于前方时，组合层的 Zone2 subsection 入口 wrapper 才承担一次 100px
- ❌ **把留白写进 Zone2 layout 根节点的 padding** → `.facility` 与实际图片 layout 根节点四边 padding 必须为 **0**；子区切换用外层入口间距，图片内部节奏只用 asset 规定的 gap/margin
- ❌ **自主从图包删图 / 把图片当后备** → 用户给进设施模块的全部图片都必须使用；“你自己选”只允许决定主次和版位，不允许省图（cite [[feedback-user-picks-photos]]）
- ❌ **省略线框设施名/缩短** → 线框写"咖啡厅"就用"咖啡厅"，不要改成"咖啡"或"Cafe"（cite [[feedback-wireframe-fidelity]]）
- ❌ 为了避免相邻同款而牺牲图片清晰内容 → 允许连续纵向布局。
- ❌ **看到 3 张图就默认 3-A** → 必须比较 3-A/3-B/3-C。文件名或合同出现主图信号时默认3-C并绑定顶部主图；3-A 任一图横向裁切超过 25% 即禁用
- ❌ **认为 Zone1 layout 不能用于 Zone2** → registry layout 跨 zone 通用；归档目录不是使用边界。Zone2 必须把 Zone1 Style 5、Overlap、stack 等加入候选，内容槽匹配即可复用。
- ❌ **2横+1竖套3A/3B/3C或用通用类现场拼装** → 使用命名隔离的 `shared-landscape-plus-style5-2l1p-v2`，上方横图不得干扰下方 Style 5。
- ❌ **把 Zone2 模块大标题与图片内设施小标题锁成同一字体** → 模块大标题固定 Songti SC 44px Bold；命中 `f1-s1-chill-overlay.html` 时，S1 图片内设施小标题固定 ChillDINGothic 22px Medium。
- ❌ **Frame 内宽 ≠ 710 或外溢** → 必须 710 (cite [[feedback-no-overflow]])
- ❌ **photo 用 `<img>` 不加 object-fit:cover** → 比例错乱、溢出。所有 cell 必须 `overflow:hidden` + `img{object-fit:cover;width:100%;height:100%}`
- ❌ **机械套用320px/200px矮框** → 先算裁剪率；垂直损失超过20%时改选 `zone2-single-tall.html` / `f5-tall.html` 或其他比例匹配 asset。Harness 会按图片自然尺寸和实际框尺寸阻断。
- ❌ **label 颜色硬编码** → 必须按图包气质走（§ 4 表），不要写死橙/红/蓝
- ❌ **沉淀本次具体海报到 assets/** → assets 只放跨海报通用素材（9 个 figma frame 参考图）；具体海报输出到 `~/Downloads/{品牌}-zone2-demo.html`，不入 skill 沉淀
- ❌ **未经用户确认就更新 SKILL.md 或 assets/** → demo 必须先给用户看，OK 才沉淀（cite [[feedback-demo-first]]）
- ❌ **未授权重排设施顺序 / 重命名设施 / 漏设施** → 严格按线框原文 + 原顺序；ZONE2-F1-ODD-FEATURE-020允许已记录关键图视觉置顶，DOM与其余项顺序保留（cite [[feedback-wireframe-fidelity]]）
- ❌ **用 `#000` 作为 label 文字色** → 用 `#3a2818`（暖）/ `#1d2945`（冷）替代（cite [[feedback-color-consistency]]）
- ❌ **frame 间距和 label 间距用同一个值（如都用 32 一刀切）** → 必须分层：F1 cell gap 8 (L1) / label-img 16 (L1, 仅图下 label 时) / 普通 frame 间 56 (L3) / zone1→zone2 切换 100 (L3+)（cite [[feedback-spacing-hierarchy]]）
- ❌ **facility label 换行（设施名过长导致 2 行）** → label 必须单行。设施名极长（如「日照金山观景台」7+ 字）时缩 label 字号 26 → 22 → 18（letter-spacing 同步 6 → 4 → 2）。绝不 `<br>` 强制换行（cite [[feedback-title-no-wrap]]）
- ❌ **把 layout class（带 flex/grid + gap）直接套在 `<article class="facility">` 上** → label 会被 flex gap 污染，距离图变成 `gap + margin-top:16` = 28px 而非纯 16px。**正确做法：layout 套内层 div**，结构如下：
  ```html
  <!-- ❌ 错 -->
  <article class="facility f6">  <!-- f6 是 flex container 带 gap -->
    <div class="top2">...</div>
    <div class="bot3">...</div>
    <div class="facility__label">...</div>  <!-- 被 gap 污染！ -->
  </article>
  <!-- ✅ 对 -->
  <article class="facility">
    <div class="f6">  <!-- f6 在内层，gap 只影响内部 -->
      <div class="top2">...</div>
      <div class="bot3">...</div>
    </div>
    <div class="facility__label">...</div>  <!-- 干净 margin-top:16 -->
  </article>
  ```
- ❌ **M=4 设施强行套 f6 或 3-A** → f6 会留空、3-A 会漏图。M=4 没有 native frame，必须 ASK 用户确认一个能使用全部 4 张图的方案
- ❌ **不懂图片组合仍直接排版** → 未命中已验证 frame 时先 ASK；不得 ad-hoc 编排或舍弃任何图片

### 不适用规范说明
- **[[feedback-hanging-indent]]** — N/A：zone2 是图片+短 label，没有"小标题→正文"结构。若未来扩展（给设施加描述段），需补该规则

---

## § 7. References

### assets/（html 纯图片结构资产 + figma png 视觉参考）
- `assets/zone2-layouts.css` — zone2 通用样式基底（710 宽 frame、各 frame grid/flex 几何；标题挂载能力先保留在 css，但 html asset 默认不放标题）
- `assets/f1.html` + `assets/f1.png` — 数量可变的两列罗列网格；6 格仅为视觉示例
- `assets/f1-s1-chill-overlay.html` — F1 两列罗列网格 + S1 图片内寒蝉德黑体设施小标题；模块大标题不属于此资产
- `assets/f1-s1-chill-overlay-body-below.html` — F1 两列罗列网格 + S1 图片内寒蝉德黑体设施小标题 + 完整图片组底部来源正文
- `assets/f1-body-below.html` — 有来源整段正文时使用；图片组在前，540px 居中正文在后
- `assets/f2.html` + `assets/f2.png` — 3-B (big-L + 2-stack-R) 纯图片骨架
- `assets/f3.html` + `assets/f3.png` — 3-B 纯图片骨架
- `assets/f4.html` + `assets/f4.png` — 3-A (3 horizontal) 纯图片骨架
- `assets/f5.html` + `assets/f5.png` — 3-C (top-full + 2-row) 纯图片骨架
- `assets/f5-tall.html` + `assets/f5-tall.png` — 3-C 高框版，顶部710×400、底部约351×240
- `assets/zone2-single-tall.html` + `assets/zone2-single-tall.png` — 单图高框版，710×400
- `assets/f6.html` + `assets/f6.png` — M=5 (top2 + bottom3) 纯图片骨架
- `assets/f7.html` + `assets/f7.png` — 3-A 纯图片骨架
- `assets/f8.html` + `assets/f8.png` — M=2 (2H) 纯图片骨架
- `assets/f9.html` + `assets/f9.png` — 3-C 纯图片骨架
- `assets/f4plus1.html` — 历史兼容的 4+1 纯图片骨架；新罗列型单图输入优先 F1
- `assets/zone2-title-placement-demo.html` — zone2 标题放置三种情况示例（单图进图内底部 / 多图底部居中 / 多图顶部居左）
- `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-public-area/assets/public-area-photo-layout-registry.json` — zone1 / zone2 共用图片骨架 registry（只描述图片排版，不描述标题和正文）
- `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/assets/zone2-landscape-plus-style5-v2.html` — Zone2 的“上方横图 + 原始 Style 5”适配资产

### 相关通用规范（全部 8 条 hard rules 应用到位）
- [[feedback-no-overflow]] — 790/710 宽不溢出（§ 3 + 自检 + Gotchas）
- [[feedback-demo-first]] — demo 经用户确认才能沉淀（§ 5.9 + Gotchas）
- [[feedback-hanging-indent]] — **N/A**：zone2 无小标题→正文结构（Gotchas 末尾说明）
- [[feedback-spacing-hierarchy]] — L1/L1/L2-L3/L3 四个间距分层（§ 3 表 + Gotchas）
- [[feedback-module-spacing]] — Zone2 内部布局 padding 为 0；有 Zone1 时由组合层 subsection 入口单独承担 100px（§ 3 + Gotchas）
- [[feedback-color-consistency]] — 跟图包气质、3 档分层、禁 `#000`、描边=bg 色（§ 4 全节）
- [[feedback-wireframe-fidelity]] — 设施名/顺序原样保留（§ 5.1 + Gotchas）
- [[feedback-user-picks-photos]] — 用户挑图，我选 layout（§ 0 + § 5.2 + Gotchas）
- [[feedback-title-no-wrap]] — facility label 禁换行，字数多缩字号

### 现代主题最新正文与混排偏好
现代主题正文使用ModernPuHui3（普惠体3.0 Regular）400、24px/34px（替代历史苹方Light300、24/39）；独立文段与嵌入文段共用字体，槽宽和对齐按所选layout。精确1竖＋2横且有来源正文，优先`shared-landscape-plus-style5-2l1p-v2`：上横图、下左竖图、下右正文在上横图在下；保持正文夹在上下横图之间。长文造成比例失衡或照片主体不适合时继续采用已有独立正文路由，不强套。完整现代规则见[modern-style.md](../hotel-poster-full-poster/references/modern-style.md#1竖2横的优先布局2026-10-29)。

现代Zone2垫图与标题/首图的位置关系、用户不裁剪分支及主体冲突处理，执行[现代风格规范](../hotel-poster-full-poster/references/modern-style.md)的“参考位置与照片主体一起验收”。恢复参考坐标不等同于构图通过；与完整海报组合时区分窗口内关系和模块外80px。
