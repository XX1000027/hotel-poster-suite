---
name: hotel-poster-zone1-narrative
description: >-
  Load for 自由组合的 zone1 酒店叙事 sub-section（与 zone2 解耦，可独立或与 zone2 自由搭配）of a Chinese hospitality promotional H5 poster.
  按 section 独立决策，根据标题有无、图片数量与方向选 layout。Triggers include "zone1", "做 zone1 X", and "做酒店叙事段排版".
  Do not load for branded public-area packages, hero, package, rooms, notice, or zone2 facilities.
---

## 首次使用与执行前检查（共享版）

首次在本会话使用本套件时，先简短告知用户：“本套件已做安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。我会先检查本次所需环境、字体和素材，缺失时给出处理方法；成品仍需逐项验收。”同一会话不重复提醒，环境变化或新问题出现时再说明。

在生成前运行共享预检脚本 `../hotel-poster-full-poster/scripts/check_reuse_environment.py`（相对本 SKILL.md 所在目录解析为绝对路径）。读取 PDF 加 `--pdf`，读取 Excel 加 `--xlsx`，浏览器预览或 PNG 导出加 `--render`；每个已选源文件、HTML asset、图片及字体文件用 `--file /absolute/path` 检查。先确定任务实际依赖，不为未使用的功能要求安装环境。

把输出中的 blocked 项用用户能理解的语言说明具体影响和修复方法，暂停受影响步骤；其他独立工作可继续。预检脚本缺失或无法运行时明确说明“预检未完成”，不可视为通过。按本模块规范检查所选系统字体是否可用，不能静默替换字体。非 macOS 平台告知字体与排版待验证。预检 passed 只代表所选环境检查通过，不代表文案、字体效果、视觉或 PNG 已验收；继续执行原有模块及交付检查。提醒不要求用户额外确认才能开展已授权工作。

**大横图统一尺寸（用户确认）**：同一完整海报内，Zone1/Zone2的大横图统一尺寸；790px画布采用710×380px，与S1单张大横图一致。仅“2+3”组合中的横图沿用该组合专用几何。上1下2的顶部大图、双张纵排中的每张大图均不例外；不得分别沿用不同资产的360/400/455.6758px历史高度。保持cover取景并复核主体。此规则不指垫图、Hero或小图。


## Zone1默认轮廓裁剪（ZONE1-CUTOUT-DEFAULT-028）

用户提供的Zone1垫图默认视为已选定用于轮廓裁剪：必须先执行去天空或外部背景的透明轮廓处理，并查看实际合成；不得自行退回普通矩形垫图。此规则替代历史“先决定是否裁轮廓”的默认可选流程，不适用于Zone2、房型或普通section照片。用户明确要求保留背景时优先遵从。

屋顶、山坡、树冠局部出画，以及边缘存在日光，均不是跳过裁剪的理由；沿已有真实轮廓处理，不补造缺失主体。仅当无法可靠分离背景，或处理会破坏关键建筑、人物等内容时，展示具体问题并请用户换图或明确确认保留背景。未获回复时记录待处理，不默默交付矩形替代方案。

轮廓抠图、底部非关键区域裁切、底部渐隐分别检查，不互相替代。去背景后评估雪地、栏杆等非关键前景能否裁掉以控制占位，记录实际裁切或不裁切理由；不规定所有照片统一裁切比例。亮点按裁后真实轮廓设计，不直接沿用旧图坐标，保留主体与文字净空。

在既有asset-plan的zone1_cutout内记录decision（cutout/preserve-background/pending）、reason、processed（裁后图片路径）、bottom_crop_review、composition_review。保留背景须记录user_confirmation（原话）；pending不能声称完成。运行scripts/validate_cutout_decision.py --plan <asset-plan.json>检查决策记录；该检查不代替原尺寸目视复核，也不改变PNG交付器门槛。



**度假风 S1 装饰更新（2026-10-30）：** 英文使用原始矢量 `assets/wild-luxury/leisure-retreat.svg`（Leisure Retreat）；定位和调用见 `references/wild-luxury-zone1-style.md`，不再调用旧 Wild Retreat PNG。

**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**三列竖框（图包 `S1 3c`）：** 选用共享 `three-column-portrait-frame`，三框各226×280px、间距16px；支持横图逐张取景。文件夹`3c`不是旧内部上1下2的`3c`。调用与命名见[3c版式](../hotel-poster-public-area/references/three-column-portrait-frame.md)。 `S1 stack+3c`表示先将其余图片全宽上下堆叠，再接底部三列；未标“水平”的普通横图不自行并排。逐图取景优先主体完整及更多有效环境信息；具体分配与顺序规则见同一说明。



现代Zone1垫图亮点按用户默认统一三组，资料不足时不编造，详见当前制作规范第5节。S1新增卖点按垫图决定图内混合或图外独立结构；不适合叠字时使用用户715×146错落三组参考，详见[现代S1文案与轮廓垫图](references/modern-cutout-backdrop.md)。
现代轮廓垫图的S1默认改为“底部淡出至中性过渡底 → 白色原文正文 → S1图片”，替代首图直接压垫图160px；opener与卖点保留更清楚的分组留白。详见同一参考的2026-11-05更新，仅适用于此轮廓变体。

**现代风格入口：** 用户要求现代模板、现代套餐/公区/房型/须知时，读取[现代 Frame108 模块调用](../hotel-poster-full-poster/references/modern-style.md)及对应manifest。现代与东方、野奢并列；Zone1、Zone2和房型垫图使用共享独立背景层，避免重复裁切或随正文拉伸。当前只有列明组合已验证，其余按内容路由适配；套餐保持同一完整family。 现代垫图灰色渐变沿用共享`theme.css`与`backdrop-contract.json`的`current_defaults.shade`（#1E2328，0%/.26、40%/.52、85%/0，图层opacity:1）；不要从旧source_layers恢复旧色值。 现代Zone1 opener名称默认字重600（font-weight与wght均600），64px/75px、wdth850及名称／地址间距保持。

# Hotel Poster zone1 酒店叙事

Opener断行按Full Poster的“Opener语义换行偏好”执行：先实际测宽，必要时按完整语义分两行；避免中点起行，确需在中点断开时留在上一行末尾。介绍区保留全名，用户确认的断行优先。现代轮廓样板与[当前制作规范](references/cutout-current-guide.md)同步展示此规则，不另建一套字号或断行策略。

现代轮廓开场的可视入口为[HTML样板与完整规范](references/examples/yolo-cutout/index.html)，对应[当前制作规范](references/cutout-current-guide.md)。样板直接调用正式asset，案例颜色和坐标不作通用默认；用户已确认底色根据实际垫图底部选择，优先于历史浅中性灰案例。普通背景层的现代灰色遮罩规则不替代轮廓组件的双层渐变。

最终合成复核接入[FP-FINAL-VISUAL-REVIEW-035](../hotel-poster-full-poster/references/final-visual-review.md)：裁剪选择、轮廓、来源文案、opener/卖点、连接线、正文接图与可读性逐项记录，修改对应模块后重新复核。

**后续复用按整组关系执行：** 每次新建、换图、裁剪、改文案或重新组合Zone1，先读[当前制作规范第3节的位置关系与第9–10节的复核流程](references/cutout-current-guide.md)。同时处理卖点与S1来源正文；先定真实轮廓，再安排名称地址、卖点、连接线、淡出、正文及首组图片。裁剪完成不等于开场完成，文案位置不能沿用旧图坐标；相邻关系须根据实际字形和可见轮廓重测。只改变无关模块时沿用已确认Zone1，不从旧脚本回退。

**垫图先看图再主动选型：** 现代Zone1照片有可分离天空与可靠山脊/树冠/屋顶、裁剪不损坏主体且有助于开场留白时，主动优先选择轮廓开场；室内、轮廓不可靠、裁剪损坏主体或天空需保留时用普通垫图。局部建筑、边缘截断本身不是不裁的理由，按现有主体能否完整保留判断；本表述与当前制作规范第1节一致，纠正旧入口“局部一律普通垫图”的歧义。不等用户点名“裁剪”，也不把所有照片一律抠图。执行[制作前主动选型](references/modern-cutout-backdrop.md#制作前主动选型2026-11-05)，图内是否能叠字单独判断。

轮廓垫图开场已登记为`cutout-copy-first-v1`：读取[组件manifest](assets/modern/zone1-cutout-opening.json)及其HTML/CSS，作为opener＋S1正文过渡组件组合使用；后接图片仍独立按registry选版。渐变依据实际建筑与前景设置起止、正文位置及底色过渡范围，没有通用固定高度，详见[正式组件入口](references/modern-cutout-backdrop.md)。

**轮廓裁剪开场（2026-11-05）：** 统一先以渐变承接S1来源正文，再接S1图片组；正文后的图片照常按本技能数量、方向及图文关系选择各种正式layout，保留全部配图，不固定成单横图，也不改变S2及后续选版。普通图片框cover裁切不触发此分支。见[轮廓垫图衔接](references/modern-cutout-backdrop.md)。垫图放大后按[共享清晰度流程](../hotel-poster-full-poster/references/backdrop-image-quality.md)检查与增强，不以减弱遮罩代替。

## 图片适配执行指引

**横竖混排的长文案选版（用户偏好）：** 先按当前主题字号、行高和候选正文槽宽度评估实际换行与高度，再选择 layout；不以固定字数作为门槛。若嵌入正文会明显挤压横图、迫使竖图或整组过高、造成不自然裁切或阅读失衡，直接选择已登记的纯图片骨架搭配独立正文，不再使用嵌入式，也不需要再次询问。短文案且比例协调时仍可选 Style 5 / Overlap。此偏好优先于下文按横竖数量给出的嵌入式默认；例如 2横+1竖可使用 `portrait-stack-1p2l` 后接本模块合法独立正文。保留全部图片、原文及已确认 section 归属，不靠缩小字号、删文或拆散已确认语义来迁就版式。沿用现有 layout_decisions / selection_override 记录实际选型理由与本用户偏好，按既有流程冻结资产并预览，无需增加字数门禁或报告。

**文段拆分的编辑判断（用户偏好，非机械分段规则）：** PDF的句号、换行或单元格边界不是唯一分段依据。先通读原文并查看各组实际配图；同一长句在逗号处发生明确的场景或主题转换，且后续图片能对应时，可以按完整语义拆成几段。保持原文顺序、事实和修饰关系，不补写内容，不按图片组数平均分配，也不要求每组都有正文。若整段共同描述同一主题、拆开会打断语义，或不拆也有自然的图文关系，则保留整段，后续图片可作纯展示；不默认全放S1，也不默认每组必拆。拆与不拆都成立且差异很小时，以阅读连贯为优先直接选择并在既有内容合同记录理由；只有选择会明显改变图文归属且无法判断时，才简短展示候选边界请用户确认。用户已确认的分配保持不变。此判断适用于Zone1和Zone2；S1/S2是模块内部section编号，不等同于Zone1/Zone2，不因拆段自动跨模块搬移。仅调整段落归属或分隔，不改变原文内容。用户已确认的段尾标点处理：拆分后独立展示的叙述段落以中文句号“。”收尾；原切分处的逗号、分号或顿号改为句号，原来没有结束标点则补句号，原有句号不重复添加。此处理仅用于完整叙述段落，不用于标题、标签、设施名称或列表碎片；引号或括号内部标点按语义保留，不机械替换内部字符。原始PDF证据逐字保留，调整后的标点写入有效content-contract，并注明来源为用户确认的段尾标点规范，避免将调整后的句号伪装成PDF原文。沿用现有来源完整性和图文映射检查，自动检查不替代语义审查。

先盘点整组并选asset，再按原图片框裁切；补图或换图后只复看受影响的整组。执行细节见[共享图片适配](../hotel-poster-public-area/references/photo-fit-review.md)，合并进现有预览，不新增检查步骤或报告。


**野奢风格入口：** 用户要求野奢风格时，读取[野奢单店模块调用](../hotel-poster-full-poster/references/wild-luxury-style.md)及其 manifest 中当前模块来源。野奢与东方并列，按模块调用；Package 先按文案选 layout，缺少对应野奢 family 时在实际任务中适配、验证并沉淀，不强行套用 H 示例。参考可调用与已验证资产分开记录。

**野奢 Zone1 已登记：** 读取[野奢 Zone1 主题与调用](references/wild-luxury-zone1-style.md)及其 manifest；沿用现有逐 section 选版，S1 按用户确认使用独立正文与艺术字/底板装饰。确认稿为 double-stack + 后续 Style5，不固定后续项目组合。

**共享竖图叠横图（FP-PUBLIC-PORTRAIT-STACK-034）：** 纯图片及每图可选设施标签可选 `portrait-stack-1p2l`（左竖 325×536，右侧两横各 377×264，gap 8px，整体 710×536）。上方再加 710×400 横图时选 `top-landscape-portrait-stack-3l1p`（整体 710×944），直接复用下方原子、层间 gap 8px。两个布局均可跨 Zone1/Zone2 使用；标签有来源才显示，长名称可在完整圆括号组前断行。没有内嵌正文槽；长文案采用非嵌入式时，可与本模块合法独立正文组合，不把正文塞入图片原子。几何来源为用户确认的纳主藏邸 Zone2；以后复用直接选择 registry 登记的 asset，不再覆盖 F1 网格来模拟。共享 HTML/CSS 见 `../hotel-poster-public-area/assets/shared-portrait-stack-1p2l.html` 与 `shared-top-landscape-portrait-stack.html`。


可见正文不得保留线框序号；阅读顺序只由 DOM 与 `data-zone1-section-id` 表达。

## Project content contract（完整海报强制）

Zone1 section 数量是项目级约束，不是全局固定值。只能使用项目 `content-contract.json` 冻结的 section；每个 narrative wrapper 必须带 `data-zone1-section-id`。合同中 `title:null` 时禁止生成小标题。PDF parser 的 `unassigned_rows` 必须先分流或由用户明确排除，未处理前不得渲染。

Asset 中的示例标题与正文只用于展示文字槽位，禁止进入项目成品。生成时必须用同一 `section_id` 的 content-contract 内容替换 `data-copy-slot`；`title:null` 删除标题节点，正文为空则删除正文节点。标题与正文都为空时，只有合同明确声明 `kind:"visual-support"` 才可保留纯图片 section，否则失败关闭。

**门店信息污染失败关闭：** opener/门店信息区只允许酒店全名与地址。若 PDF 在该区域出现一句话介绍、公区叙事、房型信息或其他非门店字段，parser 必须写入 `public_area.opener.unassigned_rows` / `content-contract.source_routing_issues`，立即向用户报告原文、页码/行号和建议归属。未经用户确认，不得把它放到酒店标题下方，不得自动创建 Zone1 section，也不得静默删除。用户确认移入 Zone1 后，才以独立 section id 写入合同；确认排除时也必须保留 `resolution_status:"user-confirmed"` 及理由。

**Opener 字体路由提示：** 酒店名称与下文叙事小标题是不同角色。单店 opener 按 Full Poster 使用宋体 700；通用通兑每店 opener 按 `hotel-poster-tongdui` § 7 使用 FliggyFont 900，东方通兑使用宋体 700。这里的 Songti SC Medium 32px 仅描述 narrative 小标题，不能套到酒店名称。opener 的 DOM、字号适配与间距仍归 Full Poster 管理。

**Opener 组件接口：** `.opener__name` 固定声明 `data-opener-content-model="canonical-text-v1"`，并且只接收来源酒店名。`single` 模式必须是纯文本、不得含任何子元素；`semantic-two-line` 只允许用一个 `<br>` 在来源合同规定的位置断行。禁止用空 `span`、不可见字符、空格、图标或装饰节点补偿居中。Opener DOM、居中、字号降级、换行、东方括号与间距全部由 Full Poster 独占校验；Zone1 module validator 只检查 opener 未进入 narrative section、叙事正文未污染 opener。项目 HTML 不得改写标题内部结构。

**机器门禁：** 生成或修改本模块前读取 `references/gate-contract.json`。Harness 会从命中的 asset 路径自动发现并冻结该 contract。新增任何“必须/禁止”硬规则时，必须同步增加唯一 rule id、机器 checker、可执行 assert（如适用）和负例回归；缺一项则本 Skill 未完成。

`ZONE1-STRUCTURE-CLOSED-006` 的 `preflight.zone1.text_carrier_selectors` 由既有 freeze 从选中 asset 的真实文字节点和 `data-copy-slot` 自动生成，并限定在各自 `section_id` 内；不要手填 `.gongqu` 等宽泛容器来放行。渲染检查复核清单是否仍对应选中 asset。酒店名/地址直接沿用 Full Poster 的 opener 选择器；可选文案槽存在不代表必须填文案，仍以 PDF 为准。东方与通用使用同一机制，不复制样例文案、不增加生产步骤。

从 catalog/demo 拆出单-section canonical asset 时，必须登记 `references/asset-extraction-manifest.json`，并运行 `scripts/validate_asset_extractions.py`。目标文件的来源图片顺序和受保护 CSS 声明必须与来源完全一致；只允许增加 wrapper、`data-*` 身份字段和不改变原结构的语义标签。对照未通过前禁止切换 registry。

选择这些独立 canonical assets 时，必须读取 `references/canonical-asset-routing.json`，用其中的 `registry_id`、身份 token 和精确文件路径完成路由；不得从 catalog 页的位置、标题或文件名猜测。新增、拆分、改名或移动 canonical asset 后，先运行 `scripts/validate_canonical_asset_routing.py`。检查通过才允许引用或冻结；该检查统一覆盖 registry 映射、单 section 身份、copy slots、本地 CSS 依赖与 Zone1 module validator，不为每个 asset 单独增加 validator。

公区介绍上半段 — 介绍酒店本身（地理位置、建筑风格、调性叙事）。**按 section 独立决策**：每个 section 根据自身的标题有无 + 图片内容独立选择 layout，文字排版风格全海报统一。

**与 zone2 的关系：** zone1 处理酒店叙事段；zone2 处理设施分块（酒吧/咖啡厅/茶室 等）。两者同属"公区介绍"模块，可独立选 + 自由组合。

**共享图片骨架 registry：** zone1 与 zone2 共用的图片几何骨架，统一记录在 `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-public-area/assets/public-area-photo-layout-registry.json`。先按图片数量 + 横竖结构命中 registry，再由 zone1 决定文段是独立排、并列排，还是嵌入图片结构。

**混合方向编组偏好：** `1横+1竖+正文` 使用基础 Style 5。正文适合嵌入时，精确 `2横+1竖+正文` 默认使用 `shared-landscape-plus-style5-2l1p-v2`：新增横图作为独立通栏层置于上方，下方完整复用且不得改动基础 Style 5。

**权威边界：** zone1 的**文段排列方式、文段放置位置、图文关系**，以本 skill 现有 rules + assets 为唯一权威来源。共享 registry **只负责图片骨架**，不能覆盖、改写或弱化 zone1 已沉淀好的文段规范。

---

## § 0. ⭐ 决策路径

**输入：**
- 线框 / content-contract 给出已确认的 section 及其可选标题、正文；允许无文案的 `visual-support` section
- 用户提供配图文件夹，按已确认的 section 映射图片；原文分段不明确时，文件夹分组数量、名称、顺序与实际照片可辅助确认 section 边界；不能仅凭文件夹数强拆正文或改派模块
- cite [[feedback-user-picks-photos]]

### 核心思路：按 section 独立决策，文字风格统一

**文段分配先于选版（2026-09-22用户偏好）：** 每次先读整店全文，再逐组查看S1/S2/S3实际照片，按主题把原文片段分配给最匹配的图片组。S1不默认接收全部介绍；PDF一个连续文本块也可能包含多个叙事单元。先把映射理由记录清楚再选asset，不先做S1后把剩余照片一律当纯展示。照片用于理解和分配已有内容，不用于发明文案；不按组数均分、不为了每组有字硬拆。具体记录与原文完整性复核沿用下述Full Poster流程。

已确认的`section_id → source_group → body`映射在换布局、修字体或重冻结时保持不变。同一PDF单元格可以包含多个完整语义单元；不能因为提取结果只有一个文本块就把所有正文合并回S1。只有用户修改或新的明确来源冲突才重新划分；已有原文片段顺序、覆盖与每组归属由浏览器逐组核对。

段落识别与询问时机沿用 [Full Poster Step 1.5](../hotel-poster-full-poster/SKILL.md#step-15-已确认-section-与图包组映射对账mandatory) 的语义复核流程，独立 Zone1 任务也适用：同一单元格不等于一个叙事单元，先读完整原文、核对实际图片，再判断是否仍有归属歧义。解析器零段落／数量不一致本身不触发用户确认；清晰的来源映射由 Agent 记录后继续，不能先把漏识别的正文归为无文案展示。此说明不改变 opener 污染处理、东方 S1 精确图片签名限制或既有资产选版规则。

⭐ **Zone1文案以用户指示和来源原文为准，section映射结合逐组照片分析后写入content-contract。** `opener`（民宿名称 / 地址这类板块开头信息）不算 section，只算 title/address block。进入正文后，PDF 每个独立 section = 1 个 Zone1 section；该 section 有标题或正文就逐字渲染，没有标题或正文就保持纯图片，禁止为了套 Asset 补文案，也禁止仅因无文案改派 Zone2。photo zone 分组也是原文分段有歧义时的辅助证据：结合分组数、名称、顺序和照片内容确认语义单元，再记录到 content-contract；不得仅凭数量新造文案或改派模块。单组内图片数量与方向用于选择 layout。空文件夹可以忽略；非空图片组与 PDF section 边界确实无法对应时才 ASK，不得自行改派模块。

**全量用图硬规则（2026-07-13）：** 每个 zone1 图片组中的全部图片都必须展示，不存在后备图。只有用户明确点名删除时才可排除。若图片数量、方向或文段关系没有命中已验证 layout，先提供 2-3 个能容纳全部图片的方案让用户选择，未确认前不得排版，不得自行省图。

**同 section 版式节奏硬规则（2026-07-29）：** 一个 `data-zone1-section-id` 内组合两个或更多 layout atom 时，每个 atom 必须标记 `data-zone1-layout="<稳定版式 token>"`，并且 DOM 阅读顺序中相邻 token 必须不同。`A → B → A` 合法，`A → A → B` 非法；文字块不重置相邻关系。该规则约束组合节奏，不绑定某个具体 asset，也不允许以“图片不同”作为连续重复同版式的理由。

**每个 section 独立决策流程：**

图包文件夹名中的“水平排列／纵向排列／右大左二”按 Full Poster Step 1.5 的目录指示约定读取、记录并选版；不得只读取 sN 编号。1+2 默认上1下2，明确“水平排列”改左1右2，明确“右大左二”反转。用户最新对话覆盖旧目录指示；若固定东方 S1 或实际照片与请求冲突，明确报告冲突，不静默忽略。


### 东方风格 S1 图片签名路由

`ZONE1-S1-WORD-FIT-026`：复用资产时连同 `fitS1Words` 脚本一起复制，等待 `document.fonts.ready`，字体加载完成或窗口变化后重新测量每个S1。用真实文本Range宽度控制480px安全区，不能只用带max-width的容器宽度判断；居中仍由原有left:50%与translate(-50%,-50%)承担。更新英文内容后调用fitS1Words；48px仍超宽应报告，不裁切。渲染诊断调用 `node ../hotel-poster-package/scripts/validate_n_s1.cjs /absolute/index.html`，逐店检查英文实际边界中心；回归位于 `../hotel-poster-package/tests/test_n_flow.cjs`。此项不改变图片、英文位置、颜色或选择词语的规则。

当完整海报风格为 `oriental` 时，单店及通兑每店的首个 narrative section 独立按图片签名选东方资产：**2横→双横图；1横3竖→一横三竖**。先读取[东方S1布局分支](references/oriental-s1-layouts.md)及对应实际HTML资产。其他签名仍需重新分配或更换图片，不自动裁竖为横或跨组借图。S1 中间只显示一个与酒店气质
匹配的英文单词，固定居中于两图间缝，安全宽度 480px，超长时只缩字号。东方模块级 title
使用 `[]` 装饰；每家店 opener 也逐店执行 Full Poster 的东方括号条件（来源店名无完整圆括号组则显示 `[]`），不能因重建店名而丢失装饰标记；narrative 文段小标题不加括号；正文使用 Sky Heart。

该固定路由只约束 **东方 Zone1 S1 的 layout 选择**。S2 及后续 Zone1 sections 继续执行本 Skill 的普通
section 决策；Zone2 继续执行 `hotel-poster-zone2-facilities` 与 full-poster 规则，不继承
两横图限制。但“独立路由”不等于“退出东方主题”：东方通兑的每个 exchange group、每个 S2+ section 仍必须覆盖东方标题字体/色与正文字体/色，禁止残留默认 Fliggy/绿色组件。默认 `.exchange-heading` 只有显式 `data-oriental-zone1="true"` 且计算样式通过 `TD-ORIENTAL-ZONE1-COVERAGE-020` 才可保留。

东方 S1 两侧竖排文字是“正文语义标签”，不是酒店名槽位。左右各固定两个中文字符，结合该 section 的来源标题/正文和实际照片，提炼能描述酒店、古城、院落或空间气质的词组（可作有依据的语义概括，不要求机械截取连续两个字）；禁止把酒店名拆成左右两边，禁止重复主标题，也禁止使用“左侧/右侧/ZONE”等工程占位词。所有东方 Zone1 正文载体（`.section-copy__body`、`.body-center-540` 及选中 Asset 的 body 槽）统一使用24px/1.6 Sky Heart 正文角色与 Oriental heading 色，不因 S1/S2 或 layout 改变。

### 用户确认的侧字推敲偏好（2026-09-22）

选词前一起看S1两张照片和对应文段，先判断该店最突出的环境、空间与居住感受，再比较两三组候选。最终左右两词各自自然成词，语气与词性尽量协调；两边表达互补的信息，不同门店也应体现区别。检查完整词读起来是否自然，再检查竖排逐字后的视觉效果。

不要因为来源出现“木质／实木”就直接采用：材料属性通常不像空间意象，除非这段确实在讲材料工艺。也不要为了显得东方而套用空泛、牵强的诗词，或暗示照片及原文没有的景观与体验。已有的来源引文只是依据，不代替审美判断。`reason`写清“这两词为什么适合这组图与正文、彼此如何搭配”，不要只写“准确双字语义”。

本次三春里用户确认孟店“山居／林隐”、仲店“观景／揽山”；这是该项目的选词结果，不是其他酒店可直接套用的默认词库。用户明确指定词时记录用户原话及依据，仍保留真实来源引文，不把用户指令伪装成PDF原文。通常自行完成推敲，不新增每次选词都要用户确认的步骤。

填入侧字前，在现有 `asset-plan.integrity_contract.module_copy_contract.zone1.semantic_side_labels` 记录左右各一个完整词的 `section_id`、`side:left/right`、`text`、`source_quote` 和 `reason`。引用该 section 的原文；地理语义也可引用来源 opener 的名称/地址，但不能把品牌名拆成装饰字。原文“庭院”提炼为“院落”等情况须写清语义依据，不把示例词直接登记为无来源的 `structural_literals`。freeze 核对引文确实存在、两个词各为双字；语义是否恰当仍需 Agent 核对，不以“引文存在”代替理解。渲染时用完整词再按字换行，检查按完整 `.side__title` 核对，不按 `<br>` 拆字。改侧字时同步此记录；此约束只用于 `oriental-s1-double-landscape`，不扩散到通用或其他 layout。

1. **判断实际存在的文案**：
   - **有标题** → 固定结构：配图在上 + 居中式文段在下（图→文 26px）
   - **无标题但有正文** → layout 灵活：可选 Group 左右并排 / 居中body + 配图在上
   - **标题、正文均无** → 按已确认的 `visual-support` 选择兼容图片 layout；下表的文段描述只在源内容有文案时适用，不保留示例文字或空文案专属间距

2. **看该 section 的 photo zone 文件夹**（图片数量 + 方向）→ 先命中共享 photo registry，再选 zone1 具体组合：

| 文件夹内容 | 推荐 Layout |
|---|---|
| 1张图 | 先查现有 assets / shared registry 的可用骨架，再根据文段长度与图片气质选择；不要为单图另造全局固定规范 |
| 1竖+1横 | **嵌入式双图**：Style 5 Group 左右并排，或 Overlap 大图+竖图重叠；两者都要保持图文贴合、18px 图文间距、cover 裁切 |
| 2张横图 | 默认 `layout-landscape-stack` 纵向排列；只有第二张满足连续全景安全切片条件且相邻 section 需要节奏变化时，才升级为 Split3 |
| 2横+1竖（同一无标题叙事 section） | **`shared-landscape-plus-style5-2l1p-v2`**：上方独立横图，下方原封不动 Style 5（左竖、右正文+横图） |
| 3张竖图 | `layout-triple`：三竖图横排 + 该 section 的独立居中文段 |
| 1横+3竖 | `landscape-plus-triple-portrait`：顶部横图 + 三竖图横排 + 该 section 的独立居中文段 |
| 3张横图(1大+2小) | 上1下2 / `3C` 派生 |
| 3张横图(2+1大) | 上2下1 |
| 4张横图（2主图+2辅助图） | `layout-1l2s1l`：大图 → 两张辅助小图并排 → 大图；两张横大图不得连续。只有四图确实同等重要时才用全宽 Stack |
| 5张（3横+2竖，zone1叙事） | 不使用五图错落拼贴的 3横2竖变体；需要时选 `layout-1plus-pairs`（1横 + 两组横竖），未确认图片主次时先询问用户 |
| 5张（2横+3竖） | Zone1 / Zone2 共用默认 `layout-5mosaic-3p2l`：三竖主骨架 + 两横短槽错落拼贴；文案有无不影响该图片骨架 |
| 2张横图（第二张为连续全景候选） | 先保留 Stack 作为 fallback；仅在 `split3_eligibility` 三项全部通过时使用大图+切3等分 |

3. **Group 左右并排视觉节奏**：多个无标题 section 连续使用 Group 时，**交替镜像**（section 2 左图右文 → section 3 左文右图 → section 4 左图右文...）

4. **连续 section 的图片 layout 要有节奏变化**：相邻 section 尽量**不要使用同一种 photo group / 图片骨架**。优先在可兼容的备选 layout 间切换（如 `3A / 3B / 3C` 或 `上1下2 / 上2下1`），避免连续两段视觉结构完全一致。**只有当当前图片数量 + 方向组合只支持唯一一种合理排法时，才允许连续重复同一 group。**

5. **文字排版风格全海报统一**：所有 section 的文段要么都用居中式，要么都用图文左对齐式（不混搭）

---

## § 1. Layout 构件目录

所有 layout：**外框宽 710px**（在 790 海报宽内，左右各 40px margin 由 public-area 容器统一控制 — zone1 自身只渲染 710 内容）。

**普通 photo layout 图内 gap 默认 12px。** 三竖图原子 `layout-triple` 及其 `landscape-plus-triple-portrait` 组合使用 16px；`shared-landscape-plus-style5-2l1p-v2` 的顶部横图到 Style 5、Style 5 左右两列也为 16px；Style 5 右列正文到横图属于图文间距，固定 18px。

### 1.1 居中式文段（标题+body）

参见 `assets/text-center.html`。

```css
.sec-center{margin-top:26px;display:flex;flex-direction:column;align-items:center;gap:16px;text-align:center}
.sec-center .title{font:500 32px/1 "Songti SC","STSongti-SC-Black",serif;color:#3a2818;white-space:nowrap}
.sec-center .body{font:400 24px/1.6 "PingFang SC",sans-serif;color:#3a2818;width:540px}
```

**规范：**
- 标题：Songti SC Medium 32px，居中，`white-space:nowrap`（不允许换行，字多才缩字号 32→28→24；不要把“细一号”理解成缩字号）
- body：PingFang SC Regular 24px/1.6（400），居中，**固定宽 540px**
- 标题→body：gap 16px
- 图→文：26px（`margin-top:26px`）
- 无标题的纯 body 也可用此居中式排版（省略 title，仅 body 540w 居中）
- section 之间间距：64px（`margin-bottom:64px`）
- 若线框标题中出现 `·` 两侧带空格（如 `自然之境 · 雪山的寂静之悦`），输出前要**去掉空格**，统一为紧贴的 `自然之境·雪山的寂静之悦`

### 1.2 Group 左右并排（1竖+1横）

参见 `assets/catalog/zone1-body-styles-demo.html`。

```css
/* Group: 竖图左大(325) + 右列(body+横图小369×230) */
.grp{display:grid;grid-template-columns:325px 369px;column-gap:16px}
.grp .left{overflow:hidden;position:relative}
.grp .left img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
.grp .right{display:flex;flex-direction:column}
.grp .right .body{font:400 24px/1.6 "PingFang SC",sans-serif;color:#3a2818;padding-top:6px}
.grp .right .photo{margin-top:18px;width:369px;height:230px;overflow:hidden}
.grp .right .photo img{width:100%;height:100%;object-fit:cover;display:block}

/* Group 镜像: 左列(横图+body) + 右大竖图 */
.grp-mirror{display:grid;grid-template-columns:369px 325px;column-gap:16px}
.grp-mirror .left{display:flex;flex-direction:column;gap:18px}
.grp-mirror .left .photo{width:369px;height:230px;overflow:hidden}
.grp-mirror .left .photo img{width:100%;height:100%;object-fit:cover;display:block}
.grp-mirror .left .body{font:400 24px/1.6 "PingFang SC",sans-serif;color:#3a2818}
.grp-mirror .right{overflow:hidden;position:relative}
.grp-mirror .right img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}
```

**⚠️ 大图必须 `position:absolute`**：portrait 图的 natural height 会撑大 grid row。正确做法：容器 `overflow:hidden;position:relative` + img `position:absolute;inset:0;width:100%;height:100%;object-fit:cover`。

**Adaptation rule**：body、左侧竖图与右下横图共同适配。Zone1 的 `shared-landscape-plus-style5-2l1p-v2` 整组最小 430px，不设置固定最大高度；正文按真实高度占位，右下横图自动取得剩余空间且不得低于 200px，左侧竖图填满整组高度，两张图片底部必须对齐。正文增长时右下图会适度缩短，同时整组与左图也自然增高。若实际视觉中过高，应改选文案与图片分离的 layout，不得压缩正文或隐藏溢出内容。

**图文嵌入间距规则（2026-07-07）：**
- Group / mirror 里，文字块与相邻图片之间的 gap 必须是固定值，默认 **18px**（可在 16-24px 微调），不能用 `margin-top:auto` / `justify-content:space-between` 让文段被剩余空间推到底部。
- 文字与图片要像拼图一样互相适应：文字按自身内容占高，邻近小图通过裁剪、缩高或 flex 填充剩余空间来补齐整组底线。
- 若同组需要与另一侧大图底线对齐，优先裁剪/调整图片高度，不要把文字块上下硬拉开。
- mirror 结构中若为“上小图 + 下文字”，`小图 → 文字` gap 也按同一规则固定，不因左列总高而变化。
- 实现时避免 `.stack .photo{flex:1}` 把上图撑高后在视觉上造成“图→文”大空档；应给上图明确 flex-basis / height，或用 grid rows `auto 18px auto`，再通过裁剪图片来贴合文段。
- 无标题纯正文段不能继承标题场景的 `p{margin-top}`；需要加 `.text-card > p:first-child{margin-top:0}`，否则实际图文间距会变成 `gap + p margin`，看起来明显大于 18px。
- 图片数量只是 layout 输入信号；具体图片几何排版以现有 assets / shared registry 为准，不为“单图”额外沉淀独立全局规范。

### 1.2.1 `shared-landscape-plus-style5-2l1p-v2`（2横+1竖）

读取共享几何 `../hotel-poster-public-area/assets/shared-2l1p-triptych.css` 与 Zone1 适配资产 `assets/zone1-landscape-plus-style5-v2.html`。共享 CSS 默认正文为 PingFang SC 24px/1.6；只有位于 `.poster[data-style-variant="oriental"]` 内时才使用东方 Sky Heart 与 heading 色。Zone2 复用同一 CSS 时遵循相同主题作用域，图片几何与间距不随风格切换。

1. 第一层固定为独立 710×380 横图；到下方 Style 5 的图片间距固定为 16px，与 Style 5 左右图片间距一致。
2. 第二层必须是完整 Style 5：325px 左竖图 + 16px + 369px 右列，最小高度 430px且不设固定最大高度。正文按自身高度排布，右下横图自动占据剩余空间且不得低于 200px；正文较长时整组自然增高，左侧竖图随 grid row 同步增高，并与右下横图保持底部对齐。
3. Style 5 右列仍为来源正文 + 18px + 横图；不得因上方横图改变其 DOM、列宽或图文关系。
4. 根节点必须标记 `data-zone1-layout="shared-landscape-plus-style5-2l1p-v2"`；Style 5 标记 `data-layout-atom="style5-1p1l-embedded-copy"`。
5. 必须使用命名隔离资产，禁止在项目 CSS 中用通用 `.grp/.right/.body` 选择器重写 Style 5。

**图文嵌入几何流程（2026-07-08）：**
1. 先确定 section 外框宽度和列宽（如 Group 为 `325 + 16 + 369`），再把文段放进固定或可收缩宽度中。
2. 根据文段真实高度决定相邻图片高度；图片负责裁剪适配，文段不负责被空白推开。
3. 图文之间只保留一个显式 gap（默认 18px，允许 16-24px），不能同时叠加 `gap + margin + padding`。
4. 同一组的底线必须对齐：相邻图片底边与文段块底边 / 右列底边视觉差不超过 2px；如果不齐，优先改图片裁切高度或文段宽度。
5. 渲染后检查 `getBoundingClientRect()`：`gap = text.top - image.bottom` 或 `image.top - text.bottom`；`bottomDiff = abs(image.bottom - text.bottom)`。gap 超出 16-24px 或 bottomDiff > 2px 时必须调整，不交付。
6. 不要用“整体居中”替代底线对齐；嵌入式图文要看相邻元素之间的几何关系。

### 1.3 Photo Layout 目录

⭐ **先查共享 registry：** `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-public-area/assets/public-area-photo-layout-registry.json`

⭐ **有标题的文段：固定"配图在上，文段在下"结构。** 无标题文段也可以用此结构，但不强制。

⭐ **文段位置 follow assets：** zone1 生成时，凡是现有 assets 已明确示范的文段位置（居中式、Group 左右并排、Overlap 内嵌、图上文下等），直接按 assets 复刻，不要因为共享 registry 存在就重排文段。

| Layout | 图片数 | 结构 | 关键尺寸 |
|---|---|---|---|
| **单张全宽** | 1张图 | 现有图片骨架之一 | 需要时参考 assets / registry，不作为单图硬规则 |
| **横图纵向 stack** | 2-4张同等重要横图 | `.layout-landscape-stack`，每张 710×360，按原顺序纵向排列 | gap:12；2横默认 |
| **大图+双小图+大图** | 4张横图（2主+2辅） | `.layout-1l2s1l`：710×380 主图 + 双列 220h 辅图 + 710×380 主图 | gap:12；禁止两张主图连续 |
| **上方横图 + Style 5** | 3张(2横+1竖) | 710×380 横图 + 原始 Style 5 | 图片 gap:16，token `shared-landscape-plus-style5-2l1p-v2` |
| **triple 竖图横排** | 3张竖图 | 3 列等分 × 350h | gap:16，token `layout-triple` |
| **顶部横图 + triple 竖图** | 1横+3竖 | 710×380 横图 + 3列竖图 × 350h + 独立居中文段 | 横图→三竖图及三竖图列间均为16px，token `landscape-plus-triple-portrait` |
| **上1下2** | 3张(1大横+2小横) | 全宽 710×380 + 下排2等分×220h | gap:12 |
| **上2下1** | 3张(2横+1大横) | 上排2等分×250h + 全宽 710×380 | gap:12 |
| **1横+两组横竖** | 5张(3横+2竖) | 顶部全宽 710×360 + 两排 430/268 横竖组合，第二排镜像 | gap:12；当前保留的 3横+2竖 recipe，未确认主图时先询问用户 |
| **五图错落拼贴 3P2L** | 5张(2横+3竖) | 左右错落短槽 + 中部整高竖图；三竖图进入竖槽，两横图进入横槽 | `layout-5mosaic-3p2l`，默认 |
| **五图拼贴** | 5张(混合) | 左列(221w:248h+140h) + 中竖(244w:400h) + 右列(221w:140h+248h) | gap:12, absolute 定位；优先用于 zone2/设施总览 |
| **大图+切3等分** | 2张横图 | 710×320 × 2, 第2张被2条12px底色条切3等分 | 上下 gap:12，内部两条分隔均为12px，分隔条=底色 |
| **Overlap 大图+竖图重叠** | 1横+1竖 | 大图 660×380 + 右下竖图 260-278w 重叠 95-112px + 左下文字 | 嵌入式：文段距大图底边 18px，右图底部与文段底部同基线，竖图 cover 裁切 |

**Layout 选择逻辑：**
1. 先看图片方向（横/竖）— cite [[feedback-orientation-first-layout]]
2. 按数量+方向匹配：1横→单张全宽+文段，1竖→单张裁切+文段，1竖+1横→基础 **Style 5 Group** 或 **Overlap**；2横+1竖→`shared-landscape-plus-style5-2l1p-v2`；新增横图只在 Style 5 上方，不进入 Style 5 DOM。
3. Split3 不是“两张横图”的默认路由。只有同时满足以下三项才可从 Stack 升级：第二张是连续建筑/空间/风景全景；人物、文字、门牌和核心主体均避开两条 divider；相邻 section 已使用普通 stack/大图组合且确实需要节奏变化。资产计划必须写 `split3_eligibility` 三个布尔值并全部为 `true`，同时保留 `fallback_layout:"double-stack"`。
4. 保证对齐：所有图片边缘与容器 710px 对齐，普通 photo layout 内部 gap 默认 12px；`layout-triple`、`landscape-plus-triple-portrait` 与 `shared-landscape-plus-style5-2l1p-v2` 使用专用 16px 图片结构间距
5. **多个 Group section 交替镜像**

**横图纵向 Stack CSS：**
```css
.layout-landscape-stack{display:flex;flex-direction:column;gap:12px;width:710px}
.layout-landscape-stack .ph{width:710px;height:360px;overflow:hidden}
.layout-landscape-stack .ph img{width:100%;height:100%;object-fit:cover;display:block}
```

**4横图两主两辅 CSS：**
```css
.layout-1l2s1l{display:flex;flex-direction:column;gap:12px;width:710px}
.layout-1l2s1l .big{width:710px;height:380px;overflow:hidden}
.layout-1l2s1l .pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.layout-1l2s1l .pair .ph{height:220px;overflow:hidden}
.layout-1l2s1l img{width:100%;height:100%;object-fit:cover;display:block}
```

**五图拼贴 CSS（absolute 定位）：**
```css
.layout-5mosaic{position:relative;width:710px;height:400px}
.layout-5mosaic .ph{position:absolute;overflow:hidden}
.layout-5mosaic .ph img{width:100%;height:100%;object-fit:cover;display:block}
.layout-5mosaic .ph-lt{left:0;top:0;width:221px;height:248px}
.layout-5mosaic .ph-lb{left:0;top:260px;width:221px;height:140px}
.layout-5mosaic .ph-center{left:233px;top:0;width:244px;height:400px}
.layout-5mosaic .ph-rt{left:489px;top:0;width:221px;height:140px}
.layout-5mosaic .ph-rb{left:489px;top:152px;width:221px;height:248px}
```

**Zone1 1横+两组横竖 CSS：** `assets/zone1-5photo-1plus-pairs.html`

```css
.layout-1plus-pairs{display:flex;flex-direction:column;gap:12px;width:710px}
.layout-1plus-pairs .feature{width:710px;height:360px;overflow:hidden}
.layout-1plus-pairs .pair{display:grid;grid-template-columns:430px 268px;gap:12px;height:290px}
.layout-1plus-pairs .pair--reverse{grid-template-columns:268px 430px}
.layout-1plus-pairs img{width:100%;height:100%;object-fit:cover;display:block}
```

**大图+切3等分 CSS：**
```css
.layout-split3{display:flex;flex-direction:column;gap:12px;width:710px}
.layout-split3 .big{width:710px;height:320px;overflow:hidden}
.layout-split3 .big img{width:100%;height:100%;object-fit:cover;display:block}
.layout-split3 .split{position:relative;width:710px;height:320px;overflow:hidden}
.layout-split3 .split img{width:100%;height:100%;object-fit:cover;display:block}
.layout-split3 .split::before,
.layout-split3 .split::after{content:"";position:absolute;top:0;bottom:0;width:12px;background:#fafaf8;z-index:1}
.layout-split3 .split::before{left:calc((710px - 24px) / 3)}
.layout-split3 .split::after{left:calc((710px - 24px) / 3 * 2 + 12px)}
```

**Overlap 大图+竖图重叠 CSS：**
```css
.z1__overlap{position:relative;width:710px}
.z1__overlap .main-photo{width:660px;height:380px;overflow:hidden;background-size:cover;background-position:center}
.z1__overlap .bottom-row{margin-top:-95px;position:relative;z-index:1}
.z1__overlap .text-block{width:414px;min-width:0;padding-top:113px;display:flex;flex-direction:column}
.z1__overlap .text-block .sec-title{font:500 32px/1 "Songti SC","STSongti-SC-Black",serif;margin-bottom:16px}
.z1__overlap .text-block .body{font:400 24px/1.6 "PingFang SC",sans-serif}
.z1__overlap .side-photo{position:absolute;right:0;bottom:0;width:278px;height:360px;overflow:hidden;background-size:cover;background-position:center}
```
- 当前权威版本：2026-07-09 郁园 overlap demo 用户确认版；以 `assets/zone1-overlap-section.html` 为准。
- 大图 660×380（非 710 全宽，给右下竖图留视觉层次）
- `margin-top:-95px` 让 bottom-row 与大图重叠；若竖图需要更强嵌入感，可在 95-112px 内调整
- `padding-top:113px`（95px 重叠补偿 + 18px 间距）保证文字顶部与大图底边间距 18px；若重叠量改成 112px，则 padding-top 同步为 130px
- 竖图必须 `cover` 裁切，禁止 `contain`；竖图裁切要有纵深，不要为了完整露出建筑/边角而缩成小图
- 竖图允许在 cover 基础上轻微 zoom（约 108%-118%）来增强嵌入感；这属于裁切强化，不等于 `contain`
- 竖图高度固定在 340-380px 区间，`position:absolute; right:0; bottom:0`；**竖图底部必须与文段底部处于同一条基线**。若文段高度不够，右图应上移并增加覆盖主图面积，而不是向下伸出或让底线错开。
- 验收标准：`text.top - main.bottom = 18px`；`abs(side.bottom - text.bottom) <= 2px`。若不达标，不交付。
- 有标题：sec-title + body；无标题：纯 body（padding-top 不变）

---

## § 2. 尺寸 + 间距

| 项 | 值 | 说明 |
|---|---|---|
| 海报总宽 | **790px** | 与 hero / package / rooms / notice 一致 |
| Zone1 内容宽 | **710px** | 左右各 40px margin 由 public-area 容器控制 |
| Zone1 padding-top | **0** | 子区，spacing 由 public-area 统一 |
| **图 → 文** | **26px** | 图片下方紧跟文字 |
| **文 → 图** | **60px** | 文字之后接图片，给呼吸空间 |
| **图 → 图** (layout 内) | **默认 12px** | `layout-triple`、`landscape-plus-triple-portrait`、`shared-landscape-plus-style5-2l1p-v2` 例外为 16px；Style 5 右列正文→横图为图文间距 18px |
| **跨 section** | **64px** | section 间距 |
| **切3等分分隔条** | **12px** | 两条分隔都固定 12px，颜色=底色 #fafaf8；与 layout 上下 gap 同值 |
| **zone1 → zone2** | **100px** | 由 zone2 padding-top:100 承载 |

cite [[feedback-spacing-hierarchy]] [[feedback-module-spacing]]。

---

## § 3. 字体 + 颜色

### 3.1 字体规范

| 元素 | 字体 | 大小 / 行高 / 重量 |
|---|---|---|
| 居中式标题 | Songti SC Medium | **32px / 1 / 500**（字多才缩 32→28→24）|
| body 正文(居中式) | PingFang SC Regular | **24px / 1.6 / 400** |
| body 正文(Group / Overlap) | PingFang SC Regular | **24px / 1.6 / 400** |

**字体跨 zone 一致性（重要）：** zone1 + zone2 组合时，标题字体 + 正文字体必须一致，不要 zone2 突然变黑体/SourceHan。

### 3.2 颜色映射（按图包气质，参 [[feedback-color-consistency]]）

**zone1 字色统一规则 ⭐**：zone1 所有文字统一使用同一个 heading 色，不分层不用 rgba 弱化。

| 图包气质 | zone1 统一字色 | accent |
|---|---|---|
| 暖棕 (山雪/木质/温泉) | **`#3a2818`** | `#c8965a` 金 |
| 冷蓝 (海岛/天空/玻璃) | **`#1d2945`** | 跟图包 |
| 暖灰米 (古镇/茶禅) | **`#5a4a3a`** | 跟图包 |
| 冷灰 (城市/工业) | **`#1d2945`** | 钢蓝 |
| 暖绿棕 (森林/山林) | **`#2e3a1d`** | 跟图包 |

**绝不用 `#000` 纯黑**，cite [[feedback-color-consistency]]。

---

## § 4. 工作流

1. **读线框 zone1 段**：
   - 先检查 opener/门店信息区是否混入非“酒店名+地址”内容；发现一句话介绍或叙事段时停止自动排版并通知用户，禁止顺手放到标题下方
   - 先识别 opener/title-address block（**不计入 section 数**）
   - 按 PDF / content-contract 确认 section 边界，计入叙事 section 和已确认的无文案 `visual-support` section；不以正文段数代替 section 总数
   - 同一单元格内的**双换行**用于识别候选段落边界，最终以源内容与冻结的 section 映射为准
   - 列出各 section 实际存在的标题和 body — **原样保留**；缺失字段不补写（cite [[feedback-wireframe-fidelity]]）
   - 识别 opener/title-address block，但不在本 skill 决定其字号、刻线、断行或位置；这些规则由 `hotel-poster-full-poster` 统一管理。Zone1 只确认 opener 不计入 narrative section，并检查不得把叙事正文误塞入 opener。
   - 若标题/短语中出现 `·` 两侧空格，输出前删除空格，保留紧贴的 `·`

2. **用户提供 photo zone 文件夹**：
   - 将各文件夹映射到已确认的 section；例如名为 `zone2/` 的第二组配图不因此属于 Zone2 模块
   - **按已确认的 section 对账，图片必须全量使用**：空文件夹可以忽略；已确认的无文案图片 section 独立保留，不因正文段数少于文件夹数而强制合并。非空图片组归属不明时 ASK 用户确认 section 边界与归属，不预设必须并入已有段落，不擅自新增 section 或文案，也不忽略图片
   - 检查每个文件夹内图片的**数量 + 方向（横/竖）**— cite [[feedback-user-picks-photos]] [[feedback-orientation-first-layout]]
   - 建立每组 `required_image_paths`；最终逐路径核对，不能按审美或清晰度筛掉任何图片

3. **按 section 独立选 layout（§ 0 决策流程）**：
   - 有标题 → 固定图上文下，photo layout 按图片内容选（§ 1.3）
   - 无标题但有正文 + 1竖+1横 → Style 5 Group 或 Overlap 二选一；二者都按嵌入式规则处理（图文 18px、竖图 cover 裁切、文段贴合图片），不要套 1+2 / 普通图上文下
   - 无标题 + 每段仅 1 张图 → 回到现有 assets / shared registry 判断图片骨架；不要为了单图另造规范
   - 无标题但有正文 + 3竖/3横/5混等 → photo layout on top + 居中body below
   - 无标题且无正文的 `visual-support` → 选数量、方向兼容的已登记图片 layout，移除可选文案及其专属间距，不复制 Asset 示例文案；下文图文间距只适用于实际存在文案的 section
   - 按实际图片内容灵活组合
   - 若 assets 已存在更直接对应的 zone1 构图，优先复刻 asset，而不是只按 registry 抽象骨架重新拼
   - 若相邻两个 section 都有多个可兼容 photo layout，**主动错开**，不要连续使用同一个图片 group；只有唯一可行时才允许重复
   - 同一个 section 内组合多个 layout atom 时，为每个 atom 写 `data-zone1-layout`；相邻 token 必须不同，禁止两个相同 layout 紧挨
   - 若没有能使用全部图片的已验证 layout，或不确定主次/顺序/横竖组合，**先 ASK 用户**，不能 ad-hoc 编排
   - 将每段决策写入 `asset-plan.preflight.zone1.layout_decisions[]`：`section_id`、横竖图数量、全部合格候选、最终选择和至少一条理由。Harness 验证选择属于候选集合；多个候选同时成立时，不强行判定唯一“最优”，语义顺序、用户指定主次和相邻版式差异都可以成为选择理由。

4. **取色（§ 3.2）**：图包气质 → 统一字色 + accent 色

5. **渲染 HTML**：
   - frame 宽 710
   - 每个 section 独立渲染对应 layout，仅渲染源内容实际存在的标题 / 正文
   - 间距按 § 2 表（图→文 26px / section 间 64px / 普通图内 gap 默认 12px；`layout-triple` 与 `landscape-plus-triple-portrait` 按专用 16px；`shared-landscape-plus-style5-2l1p-v2` 按专用 16px/18px 规则）
   - Group 大图必须 `position:absolute`（防 portrait 撑大 grid row）
   - 文案 figma 原换行 `<br>`

6. **自检 checklist**：
   - [ ] 宽 ≤ 790、内容 ≤ 710（cite [[feedback-no-overflow]]）
   - [ ] 文案原样保留（cite [[feedback-wireframe-fidelity]]）
   - [ ] section 与冻结的内容映射一致，包含已确认的 `visual-support`；无文案 section 未被强制合并、改派 Zone2 或补入示例文案
   - [ ] Group 中 body 字数变化 → 大图 grid stretch 自适配
   - [ ] Overlap 中正文顶部距主图底边 18px，右图底部与文段底部 `bottomDiff <= 2px`
   - [ ] 间距：图→文 26 / 文→图 60 / 普通图→图默认 12 / 三竖图原子与其一横三竖组合专用 16px / `shared-landscape-plus-style5-2l1p-v2` 专用 16px/18px / cross-section 64（cite [[feedback-spacing-hierarchy]]）
   - [ ] 颜色统一、无 `#000`（cite [[feedback-color-consistency]]）
   - [ ] zone1 padding-top = 0（cite [[feedback-module-spacing]]）
   - [ ] 多 Group section 交替镜像
   - [ ] 每个 section 都有候选 layout 清单；`selected ∈ eligible_layouts` 且理由可回溯
   - [ ] 图片方向与 layout 位匹配（cite [[feedback-orientation-first-layout]]）
   - [ ] 每个图片组 `used_image_paths = required_image_paths`，逐路径无遗漏；排除清单只包含用户明确删除的图片
   - [ ] 对照 § 5 Gotchas 再扫一遍：opener 不算 section、连续 section 不重复 layout、section 小标题不换行、opener 括号组独立换行且保留 `｜/|`、`·` 两侧无空格
   - [ ] 手动运行 `poster-module-validator.py zone1`，通过后再交付

7. **demo 给用户看，等确认 OK 才能更新 skill / 沉淀（cite [[feedback-demo-first]]）。** 先在 `~/Downloads/{品牌}-zone1-demo.html` 出 demo。

### 4.1 完整公区组合（zone1 + zone2）

```html
<div class="poster" style="width:790px;background:#fafaf8">
  <section class="gongqu" style="padding:0 40px">
    <article class="z1">
      <!-- zone1 sections -->
    </article>
    <section class="z2" style="padding-top:100px">
      <!-- zone2 facility frames -->
    </section>
  </section>
</div>
```

---

### § 4.2 Codex adapter（manual-hook 等价步骤）

zone1 产出后必须手动跑：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py zone1 /absolute/path/to/zone1-demo.html
```

validator 会额外卡住这些高频错误：
- 东方 Zone1 S1 未使用 `oriental-s1-double-landscape`，或不是恰好两个 landscape 槽位
- opener（民宿/酒店名称、地址）误放进 narrative section
- 相邻 narrative sections 连续使用同一种 photo group（非唯一可行时）
- zone1 section 标题和正文颜色不一致
- section 标题没有 nowrap / Songti SC Medium 32px
- Group 大图缺 `position:absolute`
- `·` 两侧或中文数字之间被额外加空格

## § 5. Gotchas

### 2026-07-15：可组合图片原子与 opener 长标题

- `layout-triple` 与 `.landscape-frame` 仍是可组合原子，但精确命中 `2横+3竖` 时默认改走 `layout-5mosaic-3p2l`，不再把 `[landscape?] + triple + [landscape?]` 当作默认结果。
- 五图混合方向必须按精确签名路由：`2横+3竖 → layout-5mosaic-3p2l`。`3横+2竖` 不使用五图错落拼贴，保留 `layout-1plus-pairs`；未确认哪张横图作为顶部主图时先询问用户。
- 用户给 `1横+3竖`、`3竖+1横`、`2横+3竖` 时，分别只渲染对应数量的可选槽位；不得补位、留空、删图。
- Zone1 narrative section 小标题保持 32px 单行；完整海报 opener 的字号、括号断行和 710px 溢出规则由 full-poster skill 统一管理，Zone1 不重复定义。

### 通用
- ❌ **先定 layout 再硬塞图** → 必须先看图片方向再选 layout（cite [[feedback-orientation-first-layout]]）
- ❌ **用共享 registry 覆盖 zone1 文段规范** → registry 只管图片骨架；文段位置、图文关系、正文嵌入方式必须以 zone1 assets 和本 skill 规则为准
- ❌ **连续 section 用两个一样的图片 group** → 相邻 section 应优先错开 layout 节奏；除非当前图片数量和方向只支持唯一一种合理排法，才允许连续重复
- ❌ **把所有标题都按“不换行”处理** → narrative section 小标题不换行；酒店 opener 若有末尾括号组，括号组必须完整另起一行。
- ❌ **把 opener 也算进 zone1 section 数** → opener 只算 title/address block，不算 section；section 总数按冻结的内容映射，包含已确认的叙事 section 与无文案 `visual-support`
- ❌ **把门店信息区的一句话介绍自动放到酒店标题下方** → 这是源文件分区异常，不是合法 opener lead；必须登记 routing issue 并先通知用户，由用户确认移入哪个 Zone1 section 或排除
- ❌ **忽略线框里的双换行** → 同一单元格内双换行默认就是 narrative section 边界，不能强行并回一段
- ❌ **保留 `·` 两侧空格原样输出** → 若线框里写成 `A · B`，输出时要清洗成 `A·B`
- ❌ **用户要求“小标题细一号”就缩小字号** → 错。zone1 小标题默认保持 32px，优先把 Songti 字重从 Bold/700 降到 Medium/500；只有字数过长才缩 32→28→24
- ❌ **frame 宽 ≠ 710** → 必须 710（cite [[feedback-no-overflow]]）
- ❌ **加 zone1 模块大标题**（如"酒店介绍"）→ 不加
- ❌ **zone1 加 padding-top** → 必须 0
- ❌ **自主挑图或把某些图当后备图** → 用户给进模块的全部图片都必须使用；我只决定经用户确认的主次和 layout（cite [[feedback-user-picks-photos]]）
- ❌ **用文件夹数或正文段数直接决定 section 数** → 按 PDF / content-contract 已确认的 section 映射处理；空目录可忽略，已确认的无文案图片 section 保留。非空目录归属不明才 ASK，不预设合并进现有段落
- ❌ **不懂排版时先做一个再说** → 未命中已验证图片数量/方向布局时先 ASK 用户，所有选项都必须容纳全部图片
- ❌ **省略/缩短文案** → 原样保留（cite [[feedback-wireframe-fidelity]]）
- ❌ **未经确认就更新 SKILL.md** → demo 先行（cite [[feedback-demo-first]]）
- ❌ **同一海报混搭居中式+图文左对齐式** → 统一用一种文段风格
- ❌ **layout class 套在 wrapper article 上** → layout 套内层 div，外层 article 用 block
- ❌ **zone1+zone2 字体不一致** → 标题 + 正文跨 zone 统一
- ❌ **按图片数量另造新规范** → 具体图片排版直接查对应 assets / shared registry；数量只作为路由信号，不是新增全局 layout 的理由。

### Group 左右并排
- ❌ **把 1竖+1横理解成只能 Style 5** → 错。Style 5 和 Overlap 都是合法嵌入式排版；选择取决于图片气质和文段位置。短文案不应无故改成不匹配的 1+2 或制造大空档；长文案按前述用户偏好选独立正文布局。
- ❌ **大图不用 position:absolute** → portrait 图会撑大 grid row
- ❌ **多 Group 同向** → 必须交替镜像
- ❌ **大图固定高度** → 应 grid stretch 跟随 body 高度
- ❌ **上图+正文实际间距超过 18px** → 检查正文首段是否还有 `margin-top`；无标题纯正文必须 `p:first-child{margin-top:0}`。
- ❌ **项目现场用通用类拼“顶部横图+Style 5”** → 必须命中命名隔离的 `shared-landscape-plus-style5-2l1p-v2`；上方横图是兄弟层，Style 5 内部保持原样。
- ❌ **recipe 顶部横图与 Style 5 之间不是 16px** → 只保留外层 `gap:16px`，禁止同时叠加 margin。
- ❌ **三竖图原子或一横三竖组合仍使用普通 12px gap** → 两种 layout 的图片结构间距均固定 16px；一横三竖中包括横图→三竖图和三列竖图之间的间距。

### 居中式文段
- ❌ **body 宽度 ≠ 540** → 固定 540px
- ❌ **图→文间距 ≠ 26** → 固定 26px

### 图文左对齐式文段
- ❌ **给文段标题额外加色块/竖条** → 当前 zone1 文段不加色块，`sec-footer` 直接渲染标题 + body
- ❌ **标题和 body 左边线不齐** → 标题与正文使用同一个 `.txt` 容器，左边线对齐

### 五图拼贴
- ❌ **五图混合方向仍按总数模糊路由** → `2横+3竖` 绑定 `layout-5mosaic-3p2l`；`3横+2竖` 只能使用保留的 `layout-1plus-pairs` 或在没有明确主图时先询问用户。不得把横图塞入竖槽或反向强裁切。cite [[feedback-zone1-five-image-narrative]]
- ❌ **用 grid 而非 absolute** → grid 无法精确控制左右列错落高度，必须 absolute

### 切3等分
- ❌ **3等分用3张独立照片** → 必须是1张照片被分隔条切
- ❌ **分隔条颜色 ≠ 底色** → 必须等于海报底色 #fafaf8
- ❌ **分隔条宽度 ≠ 12** → 必须 12px；两条分隔位置按 `(710px - 24px) / 3` 重新等分，禁止只改宽度不改 left
- ❌ **两张横图无条件路由到 Split3** → 默认使用 `layout-landscape-stack`；缺少任一 `split3_eligibility` 条件时必须走 fallback `double-stack`
- ❌ **4张横图的两张主图连续上下排列** → 两主两辅时必须使用 `layout-1l2s1l`，在两张 710×380 主图之间插入双小图组；只有四图同等重要时才使用全宽 Stack

### Overlap 大图+竖图重叠
- ✅ **权威 asset** → 使用 `assets/zone1-overlap-section.html` 的 2026-07-09 用户确认版；不要回退旧 flex row / contain / 16px gap 写法。
- ❌ **大图用 710 全宽** → 必须 660，给竖图留层次
- ❌ **文段相对主图底边间距不是 18px** → Overlap 也按嵌入式规则：`padding-top = overlap + 18px`。例如 `margin-top:-95px` → `padding-top:113px`；`margin-top:-112px` → `padding-top:130px`。
- ❌ **bottom-row 横向间距仍用 16px 或随便拉开** → 文段和竖图之间横向 gap 固定 18px；absolute 版本中用 `text-block width = 710 - 278 - 18` 保证，不靠 flex gap。
- ❌ **竖图用 contain / 完整露出导致像贴图** → 必须 `background-size:cover` / `object-fit:cover`；通过 `background-position` 控制主体，不用 contain。
- ❌ **竖图裁剪太少、像完整缩略图** → 竖图需要保留足够裁切和纵深，宽 260-278px、高 340-380px 之间调整；必要时在 cover 基础上 zoom 108%-118%；优先裁掉边缘/天空/地面，而不是缩小完整画面。
- ❌ **右图底线低于/高于文段底线** → 右图必须 `position:absolute; right:0; bottom:0` 贴住 bottom-row 的底部；bottom-row 的高度由 text-block 决定。短文段时右图上移并覆盖更多主图，不允许保持原位造成底部不齐。
- ❌ **短文段时右图底线不跟文段底线齐** → 短文段仍保持文段顶部距主图底边 18px，同时右图 `bottom:0` 贴住文段底线；右图因此上移并覆盖更多主图，这是正确的嵌入效果。

### 不适用规范
- **[[feedback-hanging-indent]]** — N/A：zone1 无小标题→正文结构

---

## § 6. References

### assets/
- `references/canonical-asset-routing.json` — 独立 canonical assets 的唯一可引用入口表；选择前按 `registry_id` 和身份 token 读取精确 HTML
- `scripts/validate_canonical_asset_routing.py` — 统一验证入口表、共享 registry、单-section asset、copy slots 与模块校验是否形成闭环
- `assets/text-center.html` — 居中式文段原子（标题+body）
- `assets/catalog/zone1-body-styles-demo.html` — `catalog-only` 总览页，仅用于浏览比较；禁止选择、冻结或整页复制
- `assets/zone1-single-landscape.html` / `zone1-double-landscape-stack.html` — 单横图与双横图 stack 的单-section canonical assets
- `assets/zone1-four-landscape-1l2s1l.html` — 四横图两主两辅的单-section canonical asset
- `assets/zone1-top1-bottom2.html` / `zone1-top2-bottom1.html` — 三横图两种节奏的单-section canonical assets
- `assets/zone1-split3.html` — 满足全景安全切片条件时使用的单-section canonical asset
- `assets/zone1-style5-embedded-copy.html` / `zone1-style5-embedded-copy-mirror.html` — Style 5 与镜像版单-section canonical assets
- `assets/zone1-overlap-section.html` — Overlap 大图+竖图重叠 layout 原子（有标题/无标题两种示例）
- `assets/zone1-triple-portrait.html` — 单 section 的三竖图 + 独立文段 canonical asset
- `assets/zone1-landscape-plus-triple-portrait.html` — 单 section 的顶部横图 + 三竖图 + 独立文段 canonical asset
- `assets/明训别院-zone1-demo.html` — 有标题 + 多种 photo layout 组合示例（4 section × 4 种 layout）
- `assets/zone1-5mosaic-mixed-orientation.html` — 五图错落拼贴 canonical asset：仅保留 3P2L（3竖+2横）
- `assets/三亚神秘岛-zone1-demo.html` — 新流程典型案例（1有标题单张 + 3无标题Group交替镜像）

### 通用规范 cite
- [[feedback-no-overflow]] — 790/710 宽不溢出
- [[feedback-demo-first]] — demo 经用户确认才能沉淀
- [[feedback-hanging-indent]] — **N/A**
- [[feedback-spacing-hierarchy]] — 多级间距分层
- [[feedback-module-spacing]] — zone1 padding-top 0
- [[feedback-color-consistency]] — 跟图包气质、禁 `#000`
- [[feedback-wireframe-fidelity]] — 文案原样保留
- [[feedback-user-picks-photos]] — 用户挑图
- [[feedback-skill-construction-workflow]] — 6 步流程
- [[feedback-title-no-wrap]] — 标题禁换行
- [[feedback-orientation-first-layout]] — 先看图片方向再选 layout

### 可选2+3布局（2026-10-26用户确认并要求登记）

**通兑优先级更新（2026-11-11）：** 通兑任务优先评估本2+3布局，用其图文组合整合每店的公区与酒店／民宿介绍；这取代旧文“不是通兑默认布局”的说明。优先不等于素材不足仍强套：依据图包与正文适配，不凑五图、不自动复制内容；当次用户指定其它布局优先。单店及其它任务仍按原候选路由。

逐图展示按[2+3主体与裁切复核](references/two-plus-three-photo-display.md)执行。以下尺寸为原资产基线；先尝试原框逐图取景，主体无法兼顾时按该参考记录具体高度覆盖，不把固定横幅比例等同于最佳展示。

目录`S1 2+3`（S编号按实际段落替换）显式选择`overlap-two-plus-three`。读取[正式资产](assets/zone1-overlap-two-plus-three.html)及canonical routing对应项；通兑优先评估此布局，素材不适配时仍保留其它候选。五图按01—05依次为顶部大图、右下叠图、下方三张横图。主图710×464，右图318宽、最小302高（含10px边框）；文段384宽，图文间距8px；下方三图710×247、间距12px，距双图组合28px。长文案自然撑高区域，右图同步增长；不裁字、不缩字硬塞。边框映射海报底色，文字映射主题色。当前样张后三图50% 75%，项目逐图检查主体后决定裁切重心，不能机械居中或强制全部75%。

本版式用户授权把PDF长文案整理为简短标题＋文段：结合原文与配图提炼标题、调整断句和标点、去掉重复表达，保留事实与核心信息，不新增无依据卖点。保留PDF原文及编辑稿对应关系；已有短文案不人为扩写。该授权优先于本版式中title:null时禁止提炼标题的旧默认；不扩展为其它版式全局改写权限。

登记资产只含一个叙事section；门店header与门店末尾分隔线由通兑composer独立添加。来源样张用于验证几何，示例照片和文字不得直接进入其他酒店成品。

### 现代主题最新正文与混排偏好
现代主题正文使用ModernPuHui3（普惠体3.0 Regular）400、24px/34px（替代历史苹方Light300、24/39）；独立文段与嵌入文段共用字体，槽宽和对齐按所选layout。精确1竖＋2横且有来源正文，优先`shared-landscape-plus-style5-2l1p-v2`：上横图、下左竖图、下右正文在上横图在下；保持正文夹在上下横图之间。长文造成比例失衡或照片主体不适合时继续采用已有独立正文路由，不强套。完整现代规则见[modern-style.md](../hotel-poster-full-poster/references/modern-style.md#1竖2横的优先布局2026-10-29)。

**现代 Zone1 轮廓垫图（用户确认）：** 采用抠天空、三组卖点与虚线连接的开场时，读取[专用构图规范](references/modern-cutout-backdrop.md)。仅现代Zone1适用；重点是主体/窗口高度分别记录、连接点3px且倾角≤45°、颜色按实际背景选取。不得把平潭单个构图强套其他酒店，也不默认添加灰色蒙版。

现代轮廓开场的opener到最高卖点默认80px；调整时联动整个下方组合，执行[当前规范第3节](references/cutout-current-guide.md)及ZONE1-CUTOUT-GAP-027，不把普通垫图160px套入此变体。
