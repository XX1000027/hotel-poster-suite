---
name: hotel-poster-full-poster
description: Load when user wants to generate a **完整海报** (full poster, 5 modules orchestrated together) for Chinese hospitality (酒店/民宿) — combining Hero + Package + 公区 + Rooms + Notice into one HTML output. Triggers like "做完整海报", "做整张海报", "用这个线框做完整海报", "出完整海报 demo", "生成 hotel poster", "整合所有模块". This skill is **平级 sibling** of the 7 atomic module skills (hero / package / public-area / zone1-narrative / zone2-facilities / rooms / notice) — NOT a parent. Its role is **orchestration spec + cross-module enforcement + final checker**. NOT for single module generation (用对应 module skill 直接 trigger 即可).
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



**权益整体展示（PACKAGE-BENEFIT-OWNERSHIP-021）**：以来源版面为准。原本位于共同权益区域的门店专属、房型专属或带晚数条件的条目，继续在同一个完整权益区域展示，保留原文的门店名称及适用条件；不得仅因出现“专属”、门店名或晚数差异，拆进单店卡、价格列或单独权益块。只有来源在单个SKU内部已明确单列权益时，才按该SKU独立承载。内容中的适用限制不等于版面需要拆分；选版必须先保持来源权益整体性。


**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**季节命名：** 度假风现分为“度假风·春季”和“度假风·冬季”。原有浅草绿、奶油白、荧光绿版本正式命名为春季，沿用原有资产和默认行为；只说“度假风/度假风格”默认春季。明确说冬季时才加载冬季overlay。内部主风格ID仍为`wild-luxury`，季节键分别为`spring`、`winter`，不复制或改动原布局。

**冬季变体：** 用户要求“度假风冬季版”“冬季度假风”或“雪季度假风”时，保留wild-luxury主风格，读取[度假风·冬季调用](references/wild-luxury-winter.md)及`assets/wild-luxury/variants/winter/manifest.json`，加载独立主题overlay；普通度假风不自动改为冬季。

**现代风格入口：** 用户要求现代模板、现代套餐/公区/房型/须知时，读取[现代 Frame108 模块调用](references/modern-style.md)及对应manifest。现代与东方、野奢并列；Zone1、Zone2和房型垫图使用共享独立背景层，避免重复裁切或随正文拉伸。当前只有列明组合已验证，其余按内容路由适配；套餐保持同一完整family。

# Hotel Poster 完整海报 整合 skill

**垫图主动清晰化：** 各风格的Zone1、Zone2及房型垫图均按[共享清晰度流程](references/backdrop-image-quality.md)检查最终展示尺寸；不够清楚时自行使用同源高清图或保真清晰化，无需再次询问。保留原图并核对增强后的主体、细节及最终合成效果；不以增大像素或减弱遮罩冒充清晰化。

**野奢风格入口：** 用户要求野奢风格时，读取[野奢单店模块调用](references/wild-luxury-style.md)及其 manifest 中当前模块来源。野奢与东方并列，按模块调用；Package 先按文案选 layout，缺少对应野奢 family 时在实际任务中适配、验证并沉淀，不强行套用 H 示例。参考可调用与已验证资产分开记录。

## 最终合成复核

首次制作及修改后，执行[逐模块reference对照](references/final-visual-review.md#逐模块reference对照的执行方式)，无需等待用户再次提出参考ref：先确定有效参考及用户覆盖，再比较位置关系，最后查看同尺度成品；读过源码、看过参考、看过成品与完成对照不能互相替代。保持现有检查器与PNG交付边界，不以导出ready宣称视觉符合。

制作完成后按[FP-FINAL-VISUAL-REVIEW-035](references/final-visual-review.md)检查最终HTML中的Hero、Zone1和当前Modern Package C，保存实际原尺寸观察与模块证据；改变相关模块后旧复核失效。Hero同时核对用户约定高度，不为了避让无限加长。自动记录检查不替代视觉判断，也不改变下述PNG导出入口。

## 交付流程（当前执行入口）

制作阶段：首次从PDF制作或修改海报时，核对有效文案、价格权益、图片及明显溢出，将检查融入制作过程。资产读取、内容合同与制作前冻结仍遵循制作规范。完整规范Harness仅在用户明确要求检查、审查或验收时运行；其真实结果保留为诊断，不是PNG交付门槛。

导出阶段：用户要求“导出PNG”代表认可当前版本。直接调用 `hotel-poster-full-poster/scripts/deliver_poster.cjs HTML绝对路径 新PNG绝对路径 asset-plan绝对路径`，只加载一次页面，等待图片与字体，捕获完整 `.poster`，核对790px宽度、实际高度和本次截图来源。`.delivery.json.deliveryStatus=ready` 即交付。仅资源加载失败、截图失败、空画布、截断或导出期间来源变化等技术问题阻止交付。

导出不重读PDF、不要求内容合同存在、不重新freeze、不重跑文案/版式/Harness验收，也不因旧报告失败、合同过期、旧PDF缺失或模块计数诊断阻断。计划存在时记录本次哈希，缺失时如实记为unavailable，不要求补建才能截图。无需用户额外批准跳过检查。quality/diagnostics未运行时记not-run，不能声称规范已通过。

本节优先于下文保留的旧交付、检查与Harness执行条款；旧条款仍作为制作规范或按需审查参考，不能重新增加导出前置条件。


**当前Hero默认路由（HERO-HTML-DEFAULT-006）：** 使用hotel-poster-hero，根据标题结构、照片主体和用户指定选择对应共享HTML布局；选版与复用细则见 [Hero HTML 接入](references/hero-html-routing.md)。采用真实照片与HTML文字。旧A–K仅历史参考；AI prompt流程仅在用户明确要求时启用。HTML模式声明preflight.hero_html，不填hero_prompt_contract/hero_touring_run，不把真实背景照片当finished-bitmap。Layout01地址、Logo和刻线执行自身合同。

通用文案与 Zone1 边界门禁：东方与通用的所有可见文案统一使用半角括号 `()`，带 `hidden` 的来源证据节点不参与可见括号检查；`aria-hidden="true"` 只影响读屏，不代表画面隐藏，不能豁免。括号拆在多个行内 span 时，应拼接同一文案模块的文字后判断配对。Zone1 opener 的 `title-to-address` 固定为 16px，`address-to-first-content` 现代风格为160px，其余风格为48px；这两个间距由 Full Poster 按风格管理；现代160px与现代资产保持一致，用户明确覆盖优先。

**通用风格字体隔离：** 当 `preflight.poster_style.id=default` 时，所有登记的正文语义角色禁止计算为东方专用正文 `font-family`。共享资产只可复用几何与信息关系；东方专用正文font-family必须由东方主题显式启用，不能从共享布局资产泄漏到通用海报。

## 照片适配的制作顺序

所有HTML Hero在复用前执行[HERO-SUBJECT-REVIEW-018](../hotel-poster-hero/references/subject-review.md)。freeze核验源图、参考及所有元素的主体关系记录；validate核验当前Hero视觉证据是否过期。仍为制作诊断，不改变PNG导出入口。

**Opener语义换行偏好（用户确认）：** 没有用户指定断行时，先用当前主题真实字体与可用宽度测量完整酒店名，正常放得下则单行，过长再按品牌／主题／门店完整语义分两行。不按固定字数均分，不拆开中英文品牌组、完整词组或括号组，不为两行等长破坏语义。两行同层级，介绍区保留全名，不沿用Hero省略品牌规则。中点尽量与两侧短语同处一行；必须在中点断开时放在上行末尾，避免下行以中点起头，不删原标点。已确认断行持续有效，如“悠乐|YOLO· / 日照金山·雨崩雪境山居”。在现有opener_title记录来源、display_lines及测量／语义理由，拼接与全名一致；复看两行实际宽度、居中、地址间距和最高卖点净空。现代使用所选asset的64px/75px、600字重，不机械套用通用44px字号阶梯及1.2行高；其他主题按自身规范。此为既有人工语义换行判断的细化，不新增按字数截断或自动视觉门禁。

Zone1开场复用同时遵循[当前制作规范的组件关系与复核流程](../hotel-poster-zone1-narrative/references/cutout-current-guide.md)：不能只接入裁剪图而漏掉有来源的卖点/正文；名称地址、卖点、轮廓、连接线、过渡正文和首组图片作为整组复核。保留最新版项目决定，重新组合后检查没有回退。

现代Zone1先查看本项目实际垫图，再读取现代manifest的`modules.zone1.opening_variants`决定普通背景或轮廓开场。命中`cutout-copy-first-v1`时，打开其`visual_reference`查看渲染，同时读取`production_guide`、准确HTML/CSS及组件manifest；参考页用于对照关系，生产直接复用asset，不能从雨崩成品复制项目CSS。为新照片重新设置取色、轮廓、渐变与文案参数，后续图片独立选版；判断理由写入现有asset-plan并冻结。完成后对照参考检查本项目实际渲染。此为既有选型与复用流程的入口同步，不把登记或脚本通过当成视觉通过。

Hero先确认名称与变体，按其入口完成比例筛查和主体净空判断；无法证明原图或裁切可满足既定构图时执行扩图，再排字；合成与交付时落实其[制作与局部复核流程](../hotel-poster-hero/references/photo-aware-spacing.md#制作与局部复核流程)，单独查看当前 Hero 的原始输出尺寸（100%比例）并保留观察记录，不以长图缩略图或导出 ready 代替；Zone1/Zone2按[共享图片适配](../hotel-poster-public-area/references/photo-fit-review.md)先盘点整组选版，再按框裁切。沿用既有冻结和导出流程；最终预览统一查看照片主体、画幅节奏和文字空间，不额外建合同或报告。补图/换图只重新处理受影响的模块。具体资产几何与裁剪预算仍归原子技能。

用户已经确认的主题配色、图片组与文段映射、局部装饰选择属于项目决定，优先于asset示例和旧来源解析。维护现有content-contract和asset-plan中的对应字段；只更新本次要求涉及的属性，重新freeze不能重新推导并覆盖已确认的选择。浏览器检查逐section核对正文和已记录主题token，保留真实来源全文供重复/遗漏检查。

## Hero 规范归属（用户确认）

HTML Hero 的布局、字体、文字颜色、价格背景、装饰、阴影、内部间距及照片适配以 hotel-poster-hero 所选布局的规范与完整 asset 为准。full-poster 负责来源内容、资产冻结、模块接入、衔接及交付验证，不用全局主题规则覆盖 Hero。冲突时修正 full-poster 的条款及调用，不修改 Hero 去迎合旧通用规则。最新用户明确要求仍优先。

Layout1 保留价格条渐变；标题与价格辅助文字同色，数字独立强调色。整张海报保持协调的色系，不要求 Hero 数字与套餐数字使用完全相同色值。字体、Logo、地址及亮点对齐同样遵循所选 Hero 布局。

## 阅读顺序与规则优先级

先按当前交付入口确定模式，再读取 [Hero HTML 接入](references/hero-html-routing.md) 和实际使用的原子模块技能。普通真实照片 HTML 任务不执行下方仅属 AI prompt/Touring 的步骤。历史备份仅供追溯，不作为当前执行入口。

本文下方保存了历史细则与检查器定位锚点；其中 harness 的退出码、passed、覆盖率属于规范诊断。任何旧条款将它们描述为 PNG 交付阻断时，按顶部当前交付流程执行，保留诊断结果并处理具体成品问题。模块结构与内容约束仍然有效。不要把代码检查器支持范围当作所有布局都已验证。

## Fail-closed content gate

维护本 Skill 或任一 Atomic Skill 的规则前，读取 `references/rule-maintenance-policy.json` 和生成的 `references/current-rule-index.json`。索引只负责导航，contract 原文仍是语义权威。禁止继续追加按日期命名的补充段；新增硬规则必须进入完整 Rule ID 链。更新 contract 后运行：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/generate_rule_index.py \
  --output /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/references/current-rule-index.json
```

日常验证使用同一命令加 `--check`；索引缺失或过期时退出 2。渐进维护阶段不重写或删除既有正文；替代规则使用 contract 的 `supersedes` 显式登记。

For every new or rebuilt full poster:

1. Parse the wireframe/PDF into a project content contract before HTML. Reconcile this task's subsequent explicit user messages before freezing or final validation; the PDF is the baseline, not an immutable final source. Never use existing HTML as the copy source.
2. Write `content-contract.json` with exact Zone1 section ids, nullable titles, bodies and source rows. Add its absolute path to `asset-plan.json.content_contract`.
   - 同时在 `integrity_contract.module_copy_contract` 为每个实际模块建立独立来源清单，并在最终模块唯一根节点标记 `data-copy-module="hero|package|zone1|zone2|rooms|notice"`。`source_literals` 收录 PDF 对应模块原文与本次任务用户后续明确批准的字段修改合并后的有效内容，不能仍只允许旧 PDF。`structural_literals` 只能收录该模块规范允许的固定标题/标签，不用于豁免改价、改名或改权益。禁止把整份 PDF 文本作为所有模块的共同来源池。
   - PDF 输入还必须包含 `pdf_claims[]`：用于核对 PDF 来源的精确原文、页码和 `[x0,y0,x1,y1]` 页面坐标。用户后续修改写入有效内容清单及修改来源，不把修改后的文字伪装成 PDF 原文。
   - 若合同存在 `zone2.body`，普通 Zone2 图片 asset 仍只负责图片几何；组合层必须在最后一个完整图片 layout carrier 后紧邻生成唯一 `.zone2-copy`。不得要求 F1–F9 asset 自带正文槽，也不得把正文插到标题与图片之间、某个 cell 内或某个 facility 内。只有 registry 明确声明内嵌正文的 Style 5 等特殊 layout 可以在构图内部承载正文，且不得同时生成外部 copy。两种模式的文字都必须逐字等于 `zone2.body`；合同无正文则两种模式都禁止。
3. Treat parser `unassigned_rows` as blocking review items. Do not append them to the preceding section.
4. Add `data-zone1-section-id` to each narrative wrapper; when a sourced subtitle exists, add its exact value as `data-zone1-section-title`. A null contract title forbids the attribute and any visual subtitle.
   - `title:null` 指正文小标题缺省，不禁止 Full Poster 管理的酒店 opener。首个 canonical opener 容器中的 `opener__name` 不计入正文标题节点；其子树中的额外标题、重复 opener 和显式正文标题仍检查。此区分适用于东方与通用；opener 来源、结构和排版继续由现有独立检查负责，不豁免文案比对。
   - Zone1 文案比对按角色分开：酒店 opener 名称/地址核对 `content-contract.store`，不拼入正文；所选 asset 的 `data-style-word` 使用本次冻结的 `module_copy_contract.zone1.structural_literals`，侧栏使用已有 `semantic_side_labels` 的 section/side/text/source_quote/reason。这些词随本次酒店内容选择，禁止强制复用 asset 示例词，也禁止从成品反向登记来消除报错。Agent 在冻结前核对英文含义、侧栏概括与来源是否相符；程序只证明选词已登记、引用有来源、成品使用一致，不声称自动证明翻译/概括正确。只有核对通过且所选 asset 确有对应槽位的附属文字才从正文比较中扣除；剩余文字仍须逐字等于该 section 的标题+正文。缺字、改写、额外文字、错词或重复附属槽不能因此放行，无需新增文案文件或 validator。
5. Freeze the asset plan after the content contract and any in-scope Hero prompt validation artifacts exist, then write/modify HTML. The harness must compare every rendered Zone1 section against the frozen contract.
6. When Hero prompt production is in scope, `hero_prompt_contract` must name the prompt contract and passed validation report. A stale report hash fails delivery. The user-requested Hero omission below does not require prompt artifacts.
7. PDF 项目必须运行 `scripts/verify_pdf_content.py`，完成 `pdftotext -layout`、`pdftotext -raw`、逐页 PNG 渲染和逐条 claim 对账。将 PDF 绝对路径写入 `asset-plan.json.source_wireframe`，将通过报告及 sha256 写入 `pdf_content_evidence`；报告缺失、失败或过期时 Harness 拒绝冻结和交付。证据绑定当前 PDF 文件内容哈希与 `pdf_claims[]` 的 id、原文、页码、坐标及通过结果，不绑定原存放路径。文件迁移或仅修改用户批准的有效内容可复用原报告；PDF 内容或原文条目变化必须重新运行核对，不能手改报告使其通过。有效内容合同仍须单独重新冻结并校验，复用 PDF 证据不豁免用户修改来源检查。回归：`tests/test_pdf_evidence_binding.py`。
8. 使用本轮 Touring 成图时，`preflight.hero_image.source_kind` 必须为 `touring-generated`，并声明顶层 `hero_touring_run`。选中已注册 Hero layout 时还必须声明 `layout_validation_report`。Harness 必须重新执行 Touring run validator（它会独立重跑 layout validator），直接检查 layout report 已运行且通过，冻结 run/report/output/layout-report 哈希，并确认最终 HTML 引用该次校验通过的所选图片。用户直接提供的现成 Hero 使用 `source_kind:user-supplied`，不得伪造 Touring 运行证据。

Keep this workflow in scripts/contracts; do not duplicate layout examples here.

### Hero 范围：按用户本轮要求执行

本用户在完整海报任务中说“不要 Hero / 不用生成 Hero”，通常是在测试其余模块的 skills：从套餐详情开始，跳过 Hero 图片、Hero HTML、Hero 提示词及对应验证产物；不额外询问是否需要提示词。按已有字段在 `content-contract.hero` 记录 `render_mode:"omitted"` 与用户原因，保留其余模块的原有 preflight、freeze、validate 流程。只有用户明确要求使用现成头图时，才将该图纳入海报；不能仅因图包含 `hero.jpg` 就自行加入。

下文 Hero prompt、prompt-only、Touring 生图与 Hero 成图接入说明仅在相应工作确属本轮范围时适用；省略 Hero 不免除其余模块的资产和内容检查。

**当前工作流补充（2026-06-23）：hero 可走 prompt-only 链路。**  
若项目当前约定是“hero 由 prompt skill 产出 prompt，不生成 HTML”，则完整海报的 HTML 适配与校验范围只覆盖：

- `package`
- `public-area` / `zone1` / `zone2`
- `rooms`
- `notice`

此时 `hero` 视为外部上游产物：
- 要么在 full-poster demo 中临时留空 / 用占位注释
- 要么在最终拼接阶段由用户后续替换 hero 成图

**不要为了凑完整海报流程，强行再生成一版 hero HTML。**

### Prompt-first 用户自助生图（交互路由）

当用户在完整海报任务中说“先给我 prompt”“我自己上传生成 Hero”“不用内置浏览器生”或同义表达时，切换为两阶段交付：

1. **本轮只完成 Hero prompt。** 立即按 `touring-hero` 生成 prompt、contract、validation report并运行 validator；通过后在本轮 final 中完整交付可复制 prompt、上传清单、reference 及三个文件路径。
2. **本轮不得等待或制作完 HTML 后再给 prompt。** Prompt 交付是独立阶段终点；交付后结束本轮，让用户立即开始外部生图。
3. **下一轮继续 HTML。** 用户让继续时，再冻结 asset plan并制作其余模块；Hero 可按 prompt-only 规则暂留占位，不等待成图。
4. **成图回传后接入。** 用户提供 Hero 位图后再替换占位，执行 OCR、layout/bitmap 检查及最终 harness。

除非用户明确改口要求自动 Touring 生图，否则不得打开 Touring 或替用户提交生成。该交互路由只改变交付顺序，不降低 prompt、HTML 或最终 PNG 的任何验证门槛。

**Hero 元素归属（注册 Layout 优先）：**
- 用户给到 Hero 成图后，HTML 里用该成图替换 Hero 区域背景/图片。
- 先用 `hero_template_route.layout_match` 查询 `touring-hero/prompts/overlay-slots.json`。命中注册 Layout 时，该条目的 `touring_generation` 与 `html_overlay_contract` 是 Logo、地址、价格、定位图标及装饰元素的唯一归属来源；禁止再套通用“左 Logo＋右地址”topbar。
- 注册 Layout 在 `asset-plan.json.preflight.hero_overlay` 写入精确 `layout_id`、`composition_mode` 与可选 `variant`，模块 id 使用 `hero-overlay`。最终 `.hero` 必须重复 `data-hero-layout-id` 与 `data-hero-composition-mode`，并严格满足该 Layout 的 required / forbidden / exact class contract。
- 只有 `layout_match:"none"` 或没有注册 overlay slot 的旧 Layout，才使用 `hero-topbar-pig-logo.html` 的通用 fallback，模块 id 使用 `hero-topbar`。
- Touring 默认不生成地点；只有注册 Layout 自身要求受控地点且用户明确授权时，才按 prompt contract 生成精确地点纯文字。Logo、定位图标、地址栏和 topbar 仍不得烘焙进位图。
- 成品 Hero bitmap 默认禁止裁剪。读取源图宽高，固定输出宽790px，高度按源图比例计算；`.hero` 与 `.hero__bg` 必须同尺寸。只有用户明确授权裁剪时才允许固定旧容器，并在 `preflight.hero_image` 记录 `crop_authorized:true` 与原因。
- Logo 不加任何阴影或底板：禁止给 `.hero__logo` 加 `filter:drop-shadow()`、`box-shadow`、`text-shadow`、半透明底、胶囊底或描边。

**Hero soft fade + poster ground 补充（2026-07-02）：完整海报底色不再默认纯白 / 近白。**
- Step 2 决定全局色调时，必须同时决定 `posterGround`（整张海报底色）。
- `posterGround` 要从 hero / 主图气质推导：夜景/海景可用冷雾灰蓝，茶禅/古镇可用暖米灰，山林可用浅灰绿，木质/温泉可用暖纸灰。
- 完整海报 `.poster{background:...}`、hero 底部 soft fade 的最终 stop、导出 `_export.html` body bg 必须使用同一个 `posterGround`。
- **替换现成 Hero 位图时先判断底部有效留白，再决定是否使用 soft fade。** 若 Hero 底部的纯天空、纯地面、纯水面或无关纹理不足以容纳完整渐变高度，或价格、亮点、标题、Logo、建筑、人物、产品、景观主体等有效内容已进入拟渐变区域，必须自动禁用 soft fade；不得让渐变遮盖、漂白或削弱这些内容，也不得为了保留渐变而裁切、缩放或移动 Hero。此时在 `asset-plan.json.preflight.hero_fade` 写入 `state:"disabled"` 和具体 `reason`，直接保留原始位图硬边。只有底部存在足够且不承载信息的留白时才允许启用渐变。用户无需另行提醒。
- 信息卡片内部仍可使用白色或半透明白以保证可读性，但页面大底不能无脑固定 `#fafaf8`。
- 若 hero 图本身已自然淡出，或下一个模块不是浅底内容区，可跳过 soft fade；若使用 soft fade，必须让渐变终点匹配 `posterGround`。
- 默认使用 `smoothstep-v1` 九节点透明度曲线（0/.043/.156/.316/.5/.684/.844/.957/1，对应 0%–100% 的 12.5% 等分采样）。旧 Figma 三节点曲线 `0 → 63.545%(.800309) → 100%` 在深色夜景上会暴露中段斜率断层，禁止直接用于新海报。
- soft fade 只覆盖 hero 底部，不通过负 margin / 改 padding 来改变 Hero → Package 间距；第一个内容模块仍按 100px module gap 落位。
- soft fade 必须盖在 hero 背景图之上，且视觉上能看到从 hero 底部过渡到 `posterGround`；若 hero 底部仍硬切，优先把 fade height 提到 `240-280px` 并检查 z-index。若底部有亮点文字，文字层级高于 fade，fade 层级高于背景图。
- 当页面大底不是白色时，Package / 信息表格等内容卡片内部优先用 `#fff` 或半透明白，保证信息块清晰；价格标题/价格数字若已在用户确认稿中成立，不因主题色调整自动改色。

**Hero prompt 交付要求（Hero 在本轮制作范围内时适用）：**
- 默认Hero使用hotel-poster-hero按标题与照片选定的共享HTML布局（见references/hero-html-routing.md），不要求prompt。仅用户明确要求AI生图或prompt时才启用touring-hero；省略Hero或仅接入现成头图也不额外生成prompt。
- 除非用户明确说“不需要 hero prompt”，否则 final 里必须包含：
  - HTML demo 路径
  - hero prompt 文本或独立 prompt 文件路径
- 这是 Hero prompt 制作范围内的交付物，不允许等用户追问；不向已省略 Hero 的测试任务扩展此要求。

整合 skill (orchestrator)：当用户要生成完整海报（5 模块）时，**Codex 读本 SKILL.md 后按 § 0 Workflow 跨 module 协调生成**。

**架构定位（重要）：**
- 跟其它 7 个 hotel-poster-* skill **平级**（harness 不区分父子，全是 sibling）
- 本 skill 的内容 = **workflow spec + cross-module 一致性约束 + checker**
- harness **不会**自动 sequence skills — Codex 必须读懂 § 0 后**主动**按顺序去 invoke 各 module skill 的内容
- 若需硬强制 re-read（防 Codex 偷懒），用 `update-config` skill 配 `UserPromptSubmit` hook 自动 inject rules

**2026-07-08 自动化修复闸门（防“知道规则但没走流程”）：**

完整海报每次必须先产出并遵守一份内部执行摘要，再进入 HTML：

1. `wireframe_json`：先跑 `parse_wireframe_unified.py`，得到 hero / package / zone1 / zone2 / rooms / notice 的结构化模块、段数、价格/权益关系、warnings。
2. `image_package_json`：有图包时先跑 `parse_image_package.py`，把其中 `image_usage_policy.required_image_paths` 视为必须全量使用的素材清单；不用图包反推线框模块数量，也不得把任何图片视为备用图。
3. `module_route_manifest`：逐模块写明 `module → skill → asset source → adapted items → required image paths → used image paths → validator command`；没有 asset source 的信息结构不能直接渲染，任何模块 `required ≠ used` 时不得进入交付。
   - Zone1 每个 section 还必须记录 `image_signature / eligible_layouts / selected / reasons`。多个 layout 合法时允许保留多个候选；Harness 只拒绝“所选不在候选中”或“没有选择理由”，不虚构唯一最优解。
   - 图片方向不得信任手写 `orientation`。Canonical preflight 必须打开 `image-package.json` 指向的源图，按真实宽高重算 landscape/portrait/square；声明与像素不符时禁止 freeze，单店和通兑共用同一检查。
4. `hero_prompt_manifest`：默认走hotel-poster-hero对应共享布局制作真实照片HTML并冻结preflight.hero_html；仅用户明确请求Hero prompt时走touring-hero，省略Hero则跳过。
5. `validator_manifest`：每个已渲染模块跑 `poster-module-validator.py`，整张跑 full-poster validator；若 validator 暂时覆盖不到某条视觉规则，必须在 final 里说明人工检查点。

以上按本轮实际制作范围适用；任一适用项缺失，本次完整海报视为未完成，不交付最终答案。

---

## § 0. ⭐ Workflow（mandatory steps）

> ⚠️ **每一步都不能跳。** 跳步 = 重复 2026-05-21 觅野仙踪 demo 的崩溃（发明 title / 顺序反 / section title 没标准化 / 价格 y 不对齐 / 等）。

### Step 0: Mandatory Re-read（cite [[feedback-must-reread-before-generating]]）

**生成任何内容前**，必须 Read 以下文件 — **不允许凭印象**：

1. **hard rules memory（全部）**：
   - `/__HOTEL_POSTER_SUITE__/agent/memory/MEMORY.md`（索引）
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_no_overflow.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_demo_first.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_hanging_indent.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_spacing_hierarchy.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_module_spacing.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_color_consistency.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_wireframe_fidelity.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_user_picks_photos.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_skill_construction_workflow.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_title_no_wrap.md`
   - `/__HOTEL_POSTER_SUITE__/agent/memory/feedback_must_reread_before_generating.md`
   - 以及 `MEMORY.md` 中列出的新增海报反馈（如 no-gradients / layout-I / destination / pkg-rules 等）。

2. **7 个 module skill 的 § Gotchas**（不需读全 SKILL.md，只读 Gotchas 章节）：
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-hero/SKILL.md` § Gotchas
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/SKILL.md` § Gotchas
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-public-area/SKILL.md` § 11 Gotchas
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone1-narrative/SKILL.md` § 6 Gotchas
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/SKILL.md` § 6 Gotchas
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-rooms/SKILL.md` § Gotchas
   - `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-notice/SKILL.md` § Gotchas

3. **本 SKILL.md 的 § 1-§ 8 全部内容**（从 § 0 Step 0 一直读到 § 8 References）

读完才能进入 Step 1。

### Step 0.5: Module Execution Gate（强制，不靠记忆）

每次渲染任意单模块前，必须先完成该模块的执行闸门：

1. 读取该 module skill 的**跨 layout/style 通用规范**。
2. 读取该 module skill 的 **Gotchas / 自检 checklist**。
3. 读取即将命中的 `assets/*.html` 样板，复用其 DOM/CSS 结构手法。
4. 生成前写清楚该模块的结构决策，不允许只说“看起来像某 layout”。
5. **Asset trace 强制，不等于原样复制**：凡是使用 package / zone1 / zone2 / rooms / notice 的结构片段，HTML 注释必须写明 `ASSET-SOURCE: /absolute/path/to/assets/xxx.html | reused: class1,class2,... | adapted: ...`。如果找不到可作为结构基底的 asset，必须先 ASK 用户，不能 ad-hoc 新写信息结构。
   - 线框里存在“一句话介绍 / slogan / 副句”不代表可以新增独立视觉槽。所选 asset 没有对应 DOM/文字层级时，禁止自创 `tagline / quote / badge / 小标题`；先使用 asset 已有正文槽，无法承载时 ASK 用户。
   - **内容结构闭合：** 禁止添加线框、`content-contract.json` 与所选 Asset 都没有的可见文字或容器，包括英文尾注、品牌署名、氛围句、装饰性副标题、免责声明和占位文案。每个原子模块必须由 Gate Contract 声明允许的直接子节点；额外节点即使“视觉上合理”也必须失败。
   - **模块级文案隔离：** 某句话即使存在于 PDF，只要不属于当前模块的来源行，也不得出现在当前模块。门店信息不能进入套餐 SKU，房型介绍不能进入权益，公区正文不能进入 Hero；不得摘要、改写或自行补齐。`validate_integrity_contract.py` 必须逐个 `data-copy-module` 对照 `module_copy_contract`，而不是用整份 PDF 做全局模糊匹配。
6. 生成后跑对应 validator：`python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py {module} /absolute/path/to/output.html`。

这一步是 Codex 里的 manual-hook 等价层：没有自动 PostToolUse hook 时，靠此步骤强制把 SKILL.md 规则、assets 和 validator 串起来。任何模块若跳过这一步，即使结构看起来正确，也视为流程不完整。

### Step 0.6: Frozen Asset Harness（强制失败闸门）

`ASSET-SOURCE` 注释不能证明真正复用了 asset。完整海报必须先做 **preflight → freeze → HTML → validate**；顺序反了、没有 asset、类名/DOM/CSS 不符时脚本退出 2，禁止导出或交付最终 PNG。preflight 是首版 HTML 的失败闸门，不是渲染后的补救：它逐项重读选中的 source asset，并核对图片方向、Zone1 构图、Package 状态和 Hero topbar 对比决策。

**Package 风格必须显式冻结：** 只要计划中存在 `package-*` module，`asset-plan.json.preflight.package_style.id` 就必须明确写 `default` 或具体风格。用户要求东方风格时必须写 `id:"oriental"` 与 canonical reference；`minimum_role_counts` 中不可重复的结构角色由所选完整 family asset 自动派生，`benefit-tag / benefit-body / rule-key / rule-body` 等可重复内容角色由归并后的 `content-contract.json` 派生。Asset 示例的重复数量不得反向要求成品拆分同类权益或空标题规则。`expected_role_counts` 已退役，新冻结出现即失败。

东方 Package family 的文件解析统一调用 `package_route_model.registered_family_asset()`；机器以 `assets/layout-registry.json.approvedFamilyAssets` 为入口，并要求它与 `assets/oriental/manifest.json.verified_variants` 完全一致。所选 layout 未注册完整东方 asset 时必须停止，先新增、验证并注册该 layout 的完整东方 asset；禁止基础 asset + components 临时交付，也禁止 Full Poster、独立 Package 或 Agent 各自拼文件名猜测另一套结果。

**Package role 只读 asset 自声明：** Full Poster 只从所选 family asset 的 `data-package-role="price-room|benefits|rules"` 判断能力；layout 名和 `.card/.benefits/.rules` 等 CSS class 不能补推缺失 role。缺少语义 role 的旧或不完整 asset 必须先补全并验证，不能靠人工 class 对照表放行。

**Package 路由只认一个来源：** module 只输入 `package_route.source_facts_v2`。Full Poster freeze 调用 Package v2 模型，自动生成 `relation_signature / ranked_candidates / candidate_assessment / selected_layout`；第一候选是默认 family layout。只有 `selection_override` 完整记录兼容候选、`user-current-turn|full-poster-contract` 来源、原因与原话时才允许改选。旧 `source_facts`、`price_room_binding`、`benefit_scope`、`container_relationship`、`eligible_layouts`、`recommended_layout` 与 assessment `status/priority` 全部拒绝。

**东方 Zone1 S1 路由：** 每店按精确图片签名选择：2横0竖使用 `oriental-s1-double-landscape`；1横3竖使用 `oriental-s1-landscape-triple-portrait`。对应资产和受保护几何见 [东方S1布局分支](../hotel-poster-zone1-narrative/references/oriental-s1-layouts.md)。plan必须绑定唯一 eligible/selected、真实image_group和image_signature；其他签名仍拒绝，S2+与Zone2独立路由。

**Zone1 composer 外壳归属：** Atomic Zone1 asset 只提供 `[data-zone1-section-id]` section 内部结构，不内置完整公区模块根。Full-poster composer 必须将所有选中的 Zone1 sections 放入唯一 `.public-section > .gongqu`，再交给 render validator；禁止把 atomic asset 的独立 demo 根直接当成完整公区结果。东方 Zone1 回归也必须经过同一 composer 外壳，不能绕过组合层测试。

**FP-PUBLIC-PORTRAIT-STACK-034：** 共享 `portrait-stack-1p2l` 及 `top-landscape-portrait-stack-3l1p` 依 registry 选择，保留 710px 总宽、325/377px 列宽与 8px gap；纯图片布局不吞并来源正文。对应尺寸在渲染时检查，标签两行时检查文字溢出。

**东方跨模块主题与大标题（装饰：FP-ORIENTAL-TITLE-ACCENT-020 / FP-ORIENTAL-TITLE-BRACKETS-021 / FP-ORIENTAL-THEME-022；字体：FP-SINGLE-STORE-TITLE-FONT-025）：** 任一模块选择东方风格时，必须冻结 `preflight.poster_style` 的 `id:"oriental"`、canonical `title_accent_component`、`theme_component` 与 `hero_style_reference`，并只在 `.poster` 声明一次全局 `data-style-variant="oriental"`。Package 根使用自己的 `data-package-style="oriental"`，不得占用全局主题属性。单店完整海报中，Package、Zone2、Rooms、Notice 的可见 `.section-title` 中文 `h2` 始终使用 `Songti SC/STSong/SimSun/serif` 宋体角色；东方主题只增加规范色块与括号，不改变标题字体。标题前放置唯一 `<i class="oriental-title-accent" aria-hidden="true"></i>`；色块锁定 26×30px、顶部 `#FF7F35` 向下透明，中文标题通过共享 Theme 显示 ASCII `[ ]`。源文案保持无括号，字号和 CN/EN 间距不变。Zone1 酒店名的括号与 opener 结构由 Full Poster `FP-ZONE1-OPENER-009` 统一管理，Zone1 文段标题禁止括号和通用色块；Package Layout N 不渲染标题、括号或色块。禁止复制近似 CSS。

**东方完整覆盖门禁（FP-ORIENTAL-MODULE-COVERAGE-026）：** 东方完整海报按冻结计划中的模块统计 Package、每个 Zone1 section、每个 Zone2 section、每张 Rooms card 与 Notice 的东方覆盖率。根节点写 `data-style-variant="oriental"` 不算完成；每个子单元都必须通过其 canonical reference 的字体、颜色与几何角色。Notice 必须声明 `data-oriental-notice-asset="reference-v1"`，Rooms 必须声明东方 Rooms reference，Zone1/Zone2 的每段正文分别执行统一东方正文合同。模块范围由现有 `modules[].id` 和 `integrity_contract.module_copy_contract` 共同确定，不以 HTML 是否存在或模块标题是否显示反推。计划要求的模块须满足 `passed == total > 0`；计划未使用且成品没有的模块标记 `not-applicable`，不强制生成。实际出现的子单元仍全部检查，不能借未计划之名跳过。检查失败保留为规范诊断；具体成品问题须修复，PNG交付按 deliver_poster.cjs 的结果判定；最终 render report 必须输出 `oriental_coverage`。

**东方语义覆盖架构（FP-ORIENTAL-SEMANTIC-VALIDATOR-027）：** 各模块按自己的东方入口复用，不采用一刀切的覆盖方式。Package 必须由 `registered_family_asset()` 解析并读取所选 layout 已注册的完整东方 family；未注册时停止，先新增、验证并注册完整 family，禁止临时拼接基础 asset 与 components 交付。Zone2、Rooms、Notice 继续使用通用基础 Asset + 东方 Theme Overlay，仅结构变化时使用专用 Asset；Zone1 S1 使用已登记的东方结构 Asset。东方计划必须在 `plan.validators` 声明 `oriental-semantic`。Harness 必须把它记录为独立且已执行的结果，并与浏览器检查共用计划模块范围：仅对计划要求的模块确认 `passed == total > 0`，允许未使用的模块不出现；实际渲染的其他单元也不能跳过样式检查。该分支仅在 `poster_style.id=oriental` 时运行，不改变通用风格的检查范围。

**Validator 执行不可选：** 最终 `harness validate` 必须带 `--run-validators`；缺少该 flag 直接失败。计划包含任意 `package-*` module 时，`plan.validators` 必须包含 `package`；东方计划还必须包含 `oriental-semantic`。Harness 从实际 module id 自动补齐 package、zone1、zone2、rooms、notice 的检查，并始终执行 full-poster；清单中的额外检查保留，同一检查只执行一次。随后执行 poster validator、浏览器 render validator和适用的东方语义覆盖检查；不能以静态 asset parity 或根节点主题标记代替最终样式检查。

**复核与交付范围：** `hero_bitmap_ocr.human_reviews` 是复核证据，不是渲染输入；仅新增此记录不要求改写 HTML，OCR 仍逐次验证精确图片和文字绑定。改价格、图片、位置带或置信度要求不属于这个例外。未提供 `--preview` 的成功报告为 `html-validated`、`delivery_ready:false`，仅用于制作中检查；最终 PNG 连同导出证据通过才为 `passed`、`delivery_ready:true`。确认记录改变计划后，旧 PNG 的计划绑定仍需重新捕获，不得伪造导出证据。

跨模块硬规则的机器权威源是 `references/full-poster-contract.json`。开始项目时必须读取该文件，并在 `asset-plan.json.preflight.module_titles` 为实际出现的模块声明 `standard|none`。普通模块标题不是 asset；由 contract + 浏览器计算样式 validator 约束。所有 `standard` 标题必须使用 `<header class="section-title" data-module-title="package|rooms|notice|zone2">`；`none` 状态禁止渲染该标题。新增跨模块 `必须/禁止` 规则时，必须同时在 contract 中登记唯一 rule id 和 checker，禁止只把规则追加到 SKILL.md 长文。

Atomic Skill 的硬规则由各自 `references/gate-contract.json` 管理。Harness 会从 `asset-plan.json.modules[].asset` 的真实路径自动发现命中的 Atomic Skill，preflight 阶段审计 contract，freeze 阶段冻结路径、rule id 与 sha256，render 阶段自动执行其中的机器断言并输出 `gate_coverage`。以下任一情况直接退出 2：选中的 Skill 缺 contract、hard rule 没有机器 checker、render-validator rule 没有可执行 assert、rule id 跨 Skill 重复、contract 在 freeze 后发生变化，或 hard rule 覆盖率不是 100%。新增 Atomic Skill 硬规则时必须同步提交：唯一 rule id + checker + assert（如适用）+ 负例回归；禁止只补 SKILL.md 文案或只改 full-poster 的单点 validator。

**本机已验证的浏览器运行环境：** 执行下列命令及 Step 7 导出时，在同一 shell 使用以下环境。`POSTER_RENDER_DRIVER=playwright` 让现有 render validator 通过 Playwright 执行同一套浏览器规则，避免本机直接 `Chrome --dump-dom` 的超时；它不跳过或替换校验。其他机器应使用其已配置的 Node 依赖与 Chrome 路径。

```bash
export NODE_PATH=/__HOTEL_POSTER_SUITE__/home/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules
export CHROME_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
export POSTER_RENDER_DRIVER=playwright
```

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/poster_asset_harness.py preflight \
  --plan /absolute/project/asset-plan.json \
  --images /absolute/project/image-package.json \
  --report /absolute/project/preflight-report.json

python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/poster_asset_harness.py freeze \
  --plan /absolute/project/asset-plan.json

# HTML 必须在 freeze 成功后生成或修改

python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/poster_asset_harness.py validate \
  --plan /absolute/project/asset-plan.json \
  --html /absolute/project/index.html \
  --preview /absolute/project/preview.png \
  --report /absolute/project/asset-harness-report.json \
  --run-validators

# 独立回归（skill 维护时运行）
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/tests/run_regression_tests.py

# 规则一致性审计（规范 → validator → 正反回归 → Asset）
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/audit_skill_consistency.py \
  --skill /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-rooms \
  --report /absolute/project/skill-consistency-report.json
```

维护硬规则时，在所属 Atomic Skill 的 `gate-contract.json` 中用 `consistency_audit.required_rule_ids` 登记必须追踪的 Rule ID，并在对应 rule 的 `consistency` 中登记规范文字锚点、validator 锚点、正反回归和 Asset 清单。`assets` 支持 `[{path,contains}]`（逐文件检查路径与锚点）或 `{glob,module}`（对匹配文件执行模块 validator）；格式错误、空清单、缺文件／锚点、正反例不成对或模块 validator 失败均退出2。validator 锚点定位代码，不要求运行时拼接的完整报错句逐字出现在源码中。报告的 `verification` 区分文字锚点、文件存在、回归用例登记和已执行模块 validator；登记检查不能证明测试执行或视觉正确，实际测试仍由原有模块测试入口负责。新增或修改被追踪规则后运行该审计，仅对报告列出的规则与检查范围作结论。

若同一规则同时声明 `module-validator` 与 `render-validator`，一致性记录必须分别使用对应 `kind` 追踪两条检查链，并为 render validator 提供可执行 `assert`。只实现静态 CSS 检查或只实现浏览器 computed-style 检查均不得视为规则链完整。

渲染回归报告必须区分：`failure_kind:rule-violation`（规则正确拦截）、`environment`（Chrome 缺失、崩溃、超时或未产出探针报告）、`configuration`（contract/plan 错误）与 `input`（HTML 无法注入）。失败用例只有得到 `rule-violation` 才算通过；环境故障同样返回 2，但禁止冒充规则命中。

`asset-plan.json` 每个 entry 必须声明：`id`、精确 `asset` 绝对路径、`reused_classes`、`required_dom_chains`、`required_selectors`。顶层还必须写 `image_package` 与 `preflight`（version 1）：注册 Hero Layout 写 `hero_overlay:{layout_id,composition_mode,variant?}`，其 module id 为 `hero-overlay`；未注册 fallback 才写 `hero_topbar:{contrast,address,...}`，module id 为 `hero-topbar`。成品 Hero 写 `hero_image: {mode:finished-bitmap,source_kind,source_file,source_sha256,source_width,source_height,render_width,render_height,fit_mode:exact}`，其中 `source_kind` 只能是 `touring-generated|user-supplied`。Touring 成图还必须声明 `hero_touring_run: {run_file,validation_report,selected_output,selected_result_id,output_sha256}`；若选中注册 Layout，再加入 `layout_validation_report`。freeze 自动追加运行证据和 overlay registry 的冻结哈希。Package A 每个 `package_group` 写 `state: breathing|edge`（edge 必须有 reason），Zone1 写 `opener_title_mode`、图片方向计数和 composition。所有 `package-*` entry 还必须声明 `package_group`；harness 强制同组 price/room、benefits、rules指向同一个 package asset。确有用户覆盖或 full-poster 跨模块覆盖时，逐项写 `allowed_css_overrides: [{selector, property,reason}]`；asset 中即使属于主题色但必须固定的属性，写入 `locked_css_properties: [{selector,property,reason}]`。禁止写整模块 wildcard。只有通用 fallback topbar 才锁定 `.hero__addr` 的 `color`、`text-shadow` 和 `filter`。完整海报含 AI prompt 时还必须声明顶层 `hero_prompt_contract`，由 harness 检查默认禁地点或 Layout 的受控地点授权、单句亮点顺序及项目要求的禁止/位置短句。

Package 首次选择或更换 family asset 时，对应 module 必须写 `package_route.replay_required:true` 并运行独立 `package-route`；asset 未变的主题/排版调整与重复导出写或保留 `false`，门禁记录 `skipped-unchanged`，不重复解析 PDF。该标记只控制是否复放路由，不免除 Package DOM、内容合同和浏览器成品校验。

**Zone1 / Zone2 section 图片绑定（两种风格共用）：** `layout_decisions[]` 用 `section_id` 对应来源文段，用 `image_group` 对应本模块图包的实际 group。已有内容合同的 `source_group` 可直接复用；仅一个图片 section 对应唯一非空 group 时可自动绑定，不按数量猜多个文件夹的对应关系。缺少 `image_signature` 时，原有 preflight 自动从图片像素补全；已填写的数量、`source_images` 路径和尺寸必须与真实图片一致，冲突不得静默覆盖。每个非空 group 都应有且仅有一个 section 决策；纯文段无需虚构图片 group。图片总数仅核对来源，不决定整个 Zone1 的排列。绑定及选版检查由同一次 preflight / freeze 完成，不增加独立命令。

**成品 Hero 位图 OCR：** 每张成品 Hero 必须在顶层声明 `hero_bitmap_ocr: {image_file,validation_report,title,price,highlights,bands_from_bottom,minimum_confidence}`；OCR 图片必须与 `preflight.hero_image.source_file` 路径和 SHA-256 完全一致。Harness 对位图内真实可见的标题、价格和全部亮点执行精确文字、置信度与位置带检查。隐藏 HTML、透明文字或位图外叠字不能作为通过证据。

**颜色边界：** asset 的 `color/background/background-color/background-image/border-color/box-shadow/fill/stroke` 默认允许映射为当前海报主题，不要求复制原 asset 色值。字体、字号、行高、宽高、gap、padding、margin、圆角、flex/grid、position、overflow、transform 默认受保护。

**最终条件：** 当前 PNG 的 `.delivery.json.deliveryStatus` 必须为 `ready`，且来源哈希与最终 HTML 一致。Harness 报告保留真实诊断状态，不作为 PNG 导出门槛。这里的 preview 指最终交付 PNG，不是每次 CSS/文案微调都必须重导的中间文件。

旧 `poster-validator.py` 由 Harness 以 `--full-poster` 显式调用，不依赖文件夹名称；只有退出码 0 且输出 `[POSTER-CHECK] passed` 才记为通过。缺失／不可读文件及未执行完成均阻断。自动钩子仍保留路径筛选，命令行自动筛选跳过会输出 `skipped`，不能作为完成证据。Package 入口100px的静态提示同时识别 padding-top 与 padding 简写，实际级联及可见间距仍由浏览器检查。回归：`tests/test_legacy_check_delegation.py`、`tests/test_final_gate_metadata_fixes.py`。

浏览器文案来源检查与静态检查共用当前模块的 `module_copy_contract.source_literals`，因此已核实的后续修改和注册 Hero 叠字不因缺少于原 PDF 再次误报。已声明模块不能借用其他模块或整份内容合同里的文字；固定标签、侧栏语义及默认须知仍走各自原有检查。回归：`tests/test_final_gate_metadata_fixes.py`（两种主题的合法文案、错字及跨模块借用负例）。

最终 validate 的来源／冻结配置前置检查失败时立即停止，报告仍为 `failed`，后续成品、浏览器、OCR 和 PNG 检查标记 `not-run`，不得写成通过或版式违规。保留具体前置错误，修复来源并按需要重新冻结后再运行；不自动改合同、哈希或海报来消除报错。两种主题共用此执行顺序。回归：`tests/test_validation_prerequisite_stop.py`。

重新冻结时，现有时间顺序检查使用 `render_revision` 记录成品要求最后变化的时间。只整理内容合同顶层的来源路径、修改记录链接／摘要及模块来源标签，且其他成品要求摘要完全不变时，保留原要求时间，不强制改写 HTML。有效文案、图片、布局、授权、资产或未知字段变化仍重置时间；来源证据、成品内容、样式和 PNG 绑定继续完整校验。旧计划没有摘要时不能追溯豁免，首次建立摘要仍按本次冻结时间起算。禁止改时间戳或加空注释凑通过。通用与东方共用，回归：`tests/test_render_revision.py`。

**v2 完整性合同：** 新建或实质改造的完整海报使用 `asset-plan.json.version:2`，并声明 `integrity_contract`。它固定文案来源优先级（用户本轮 > 修订表 > 原线框，旧 HTML 永不作为来源）、结构化标题字段、静态 Zone2 `data-zone2-layout` 与每个 asset 的四向 padding、带 `data-field-id` 的价格/电话/加价等字段级数字、每张图片的唯一模块归属及窄范围 CSS 覆盖。正式 HTML 禁止通过 JavaScript 的 `textContent`、`innerText`、`innerHTML` 或 `setAttribute` 修改可见文案和版式标记。Harness 在源码层检查这些内容；render validator 再从浏览器 computed style 验证 title/body/room 的字体合同。

### Step 1: 解析线框

读用户给的 wireframe。**当前支持两类输入：**

1. `Excel (.xlsx)`：优先先跑结构化解析脚本
2. `PDF (.pdf)`：若内容仍是同一种“左标签 / 右内容”的线框表格，可继续沿用同一套 skills；但先做 `render + text extract + 人工校对`

`xlsx` 工作流：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_wireframe_unified.py /absolute/path/to/wireframe.xlsx --pretty
```

`pdf` 工作流：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_wireframe_unified.py /absolute/path/to/wireframe.pdf --pretty

python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/verify_pdf_content.py \
  --pdf /absolute/path/to/wireframe.pdf \
  --contract /absolute/project/content-contract.json \
  --render-dir /absolute/project/pdf-evidence-pages \
  --report /absolute/project/pdf-content-evidence.json \
  --reviewed-by codex-visual-review
```

解析输出的统一 JSON 是后续 layout router / render 的输入层；生成时先看 `modules / anchors / counts / warnings`，不要边扫原文件边凭记忆判断。若统一 JSON 的 `warnings` 指出某模块识别不稳，先用旧脚本或人工复核该模块，不直接进入 render。

**PDF 适用边界（2026-06-29）：**
- 若 PDF 仍然是类似 Excel 的结构化线框表，skills **基本照常适用**
- 失去的主要是 `xlsx` 的单元格边界、merge 区域、天然行列坐标这些机器信号
- 因此 PDF 模式下，`routing 规则` 继续适用，但 `输入解析层` 要从“直接读 sheet”切到“先抽文本和版面，再整理成结构”
- 当前统一入口 `parse_wireframe_unified.py` 会优先用 `pdfplumber` 抽取文本，失败时 fallback 到 `pdftotext -layout`；PDF 输出 schema 与 Excel 相同，但 `warnings` 往往更重要，必须先读完再决定是否需要人工确认。
- 解析 JSON 只是候选结构，不是最终真相。最终合同中的每条 `pdf_claims` 必须同时命中 layout/raw 两条提取通道，并有对应页面 PNG 和人工视觉复核；任何一条不能证明时 fail closed。

| 段 | 行标识 | 对应 module |
|---|---|---|
| Hero | "「XX地」/品牌名/X天X晚/{X}元起" + 亮点 1/2/3 | `hotel-poster-hero` 按标题与照片选共享布局，见 references/hero-html-routing.md；明确AI请求才走touring-hero |
| Package | "套餐详情" / 价格 / 房型 / 【住】【食】【享】 / ● rules | `hotel-poster-package` |
| 公区 | "民宿名称：XX｜地址：XX" + 后续 ·xxx 叙事 body 段 | `hotel-poster-zone1-narrative` (+ `-zone2-facilities` 如有设施列表) OR `hotel-poster-public-area` |
| Rooms | "部分房型展示" / "X 房型展示" / 后续 房型卡 | `hotel-poster-rooms` |
| Notice | "温馨提示" / "购买须知" + 【XX】rule | `hotel-poster-notice` |

**注意**：线框文案 100% 保留（cite [[feedback-wireframe-fidelity]]）。除非是 § 5 标准化 section title。

### Step 1.5: 已确认 section 与图包组映射对账（mandatory）

**图包目录的显式排列指示（Zone1 / Zone2，单店与通兑共用）：** 必须读取完整原始文件夹名，不能提取 `s1` 后丢弃“水平排列”等后缀。`s1 水平排列`、`s2 纵向排列` 等是用户随图包提供的布局意图，优先于默认纵向；最新对话中对同一 section 的明确修改或撤销优先于旧文件夹名。目录标记只决定该组的排列意图，不改变照片归属、文段内容或数量。

对 **1+2 图片骨架**，约定：未标方向／“纵向排列”为上1下2；“水平排列”为左1大图＋右2小图上下堆叠；“水平排列，右大左二”为左2小图上下堆叠＋右1大图。这不是把任意三图都强制做1+2：先确认适用骨架，再解释方向；横向布局方向也不等于源照片是横图。

在既有 section 的 `presentation_request` 或 `layout_decisions` 中保留 `source_folder_name`、`requested_direction`、`requested_arrangement`、`request_source` 和最终 `selected`；目录来源使用 `request_source:"image-folder-name"`。需要 `selection_override` 的路由，以完整目录名作为用户指示引文。已确认存在更晚指令时同时记录该指令及覆盖原因。读取素材时完成识别，选版后对照所选资产的真实几何复核一次；不要仅复制“水平”字段而仍输出纵向资产。照片方向、裁切或现有资产不能满足时说明具体冲突并询问，不得静默退回默认、跨组借图或漏图。


**生成代码复用：** `scripts/hotel_section_binding.py` 提供 `render_opener`（纯文本／一个 `<br>`，按来源圆括号判断东方装饰）和 `bind_sections`。后者适用于通兑中已确认一 section 对应一图片组的 Zone1 映射：逐店确定首个 narrative、核对 section/门店/原文/来源页码和图片组，并检查东方 S1 资产与两横图；不负责自动切句或替代语义复核。纯文字、多组对应一个 section 等其他合法结构仍走既有流程，不为调用这个辅助函数强改映射。对应回归：`scripts/tests/test_hotel_section_binding.py`。它补充生成阶段检查，不替代最终 Harness。

**文段拆分的编辑判断（用户偏好，非机械分段规则）：** PDF的句号、换行或单元格边界不是唯一分段依据。先通读原文并查看各组实际配图；同一长句在逗号处发生明确的场景或主题转换，且后续图片能对应时，可以按完整语义拆成几段。保持原文顺序、事实和修饰关系，不补写内容，不按图片组数平均分配，也不要求每组都有正文。若整段共同描述同一主题、拆开会打断语义，或不拆也有自然的图文关系，则保留整段，后续图片可作纯展示；不默认全放S1，也不默认每组必拆。拆与不拆都成立且差异很小时，以阅读连贯为优先直接选择并在既有内容合同记录理由；只有选择会明显改变图文归属且无法判断时，才简短展示候选边界请用户确认。用户已确认的分配保持不变。此判断适用于Zone1和Zone2；S1/S2是模块内部section编号，不等同于Zone1/Zone2，不因拆段自动跨模块搬移。仅调整段落归属或分隔，不改变原文内容。用户已确认的段尾标点处理：拆分后独立展示的叙述段落以中文句号“。”收尾；原切分处的逗号、分号或顿号改为句号，原来没有结束标点则补句号，原有句号不重复添加。此处理仅用于完整叙述段落，不用于标题、标签、设施名称或列表碎片；引号或括号内部标点按语义保留，不机械替换内部字符。原始PDF证据逐字保留，调整后的标点写入有效content-contract，并注明来源为用户确认的段尾标点规范，避免将调整后的句号伪装成PDF原文。沿用现有来源完整性和图文映射检查，自动检查不替代语义审查。

**先语义复核，再判断是否需要询问（既有来源与 ASK 规则的执行顺序，通用／东方均适用）：**

这里的“已确认”包括 Agent 依据原文、页面和实际图片核实的清晰映射，不等于每个段落都要用户再次确认；合同中明确要求用户授权的改文案、删图、跨模块改派等事项仍按原规则执行。

1. 解析器的零段落、数量不符、`unknown` 或 `unassigned_rows` 是复核线索，不是源文件没有内容或必须询问用户的结论。先回看原 PDF 页面／Excel 单元格和完整原文，区分提取漏识别、空模板行与真实缺失。真正落在 opener 区域的非门店文案仍执行原有用户确认门禁，不能借语义复核自动改派。
2. 按主题、指代与上下文识别独立叙事单元。同一单元格、单个连续文本块可以包含“区位与定位”“建筑与体验”等多个单元；双换行只是线索，句号也不自动等于新段落。保留原文顺序和全部文字，不为匹配图片组数硬拆、不补标题或改写。
3. 每次都逐店查看用户图包中 s1/s2/s3 等各组的实际照片，概括每组的主体与场景，再将原文语义单元逐组对应；不等原文出现歧义才看图，也不只读文件夹名。即使PDF是一整段，也要检查其中是否包含分别对应后续图片组的建筑、环境、体验或晨暮观景等叙事，再回到完整原文确认候选切分。图包可以帮助在合理的语义切分之间作选择，不必先独立确定文段数才看图；文件夹数相等本身仍不证明归属正确。原文和图片能清楚对应时，直接把原文片段、来源页码／行号、`source_group` 与判断依据记录在已有 content-contract / module_route_manifest 中继续，不新增确认文件。
4. 复核后仍有两个合理且会影响成品的映射，或确有缺失／冲突，再询问；说明已核对的原文、图片内容及剩余歧义。无法访问或读取必要素材时说明具体缺失，不猜测。不要仅因解析失败请求用户重新分段，也不要把尚未识别的正文当作不存在而先建议 `visual-support`。

**生成前的可执行诊断：** 现有 preflight/freeze 自动调用 `scripts/zone1_mapping_audit.py`，输出 `zone1-mapping-evidence` 检查及具体 `needs-review` 项；它是语义复核辅助，不是PNG门禁。独立运行：`python3 scripts/zone1_mapping_audit.py --content /absolute/content-contract.json --images /absolute/image-package.json --report /absolute/zone1-mapping-report.json`。读到提示先回看原文与图片并修正映射，不把freeze返回成功理解为拆段合理。

沿用content-contract记录：每个section的 `image_review` 包含实际看过的 `image_paths`、`subject_summary`，无正文时补 `no_copy_reason`；`source_mapping_reason`说明图文关联。`zone1.mapping_review.stores[store_id]` 保存独立核对的整店 `source_text` 与 `source_location`，以及按原文顺序的 `semantic_units:[{text,section_id,reason}]`。先分析语义单元再分配section，不从已分配body拼出整店原文来冒充来源。全部正文放S1时，`all_in_s1_review`记录 `compared_groups` 和判断理由；合理的单叙事不强拆。非一组一section的合法结构出现诊断时逐项解释，不改坏映射来消除提示。没有实际看图就留待复核，不填虚假的已查看记录。

诊断仅核对证据完整性、原文覆盖及分配一致性，不声称自动理解图像。回归包含用户确认的三春里2+3段、错误全归S1、重复遗漏、缺看图记录，以及无需拆分的单叙事案例；见 `scripts/tests/test_zone1_mapping_audit.py`。

**2026-09-22用户纠正后的执行重点：** S1不是整店文案的默认容器。“PDF每店只有一段，所以全放S1，其余组纯展示”不能作为映射理由。先完成“整店原文 → 每组照片主题 → 对应原文片段”的判断，再冻结、选版与渲染。若原文只有一个不可拆的叙事单元，仍可放在最匹配的一组，其余纯图片；关键是实际分析，而不是强求每组都有正文。

在已有 `content-contract.zone1.sections` 中，用 `source_group`、来源页码/行号和 `source_mapping_reason` 记录对应关系；理由说明该组照片呈现什么、为什么承接这段原文。对纯图片组也说明为何没有独立正文。冻结前通读所有片段，检查原文无遗漏、无重复、顺序连贯、代词不悬空；句号、分号、逗号仅是候选边界，先保留完整语义。用户已明确的分段优先。映射清楚时直接继续，不增加逐段审批步骤。这是对现有语义复核流程的落实，不新增自动语义判定门禁。

例如“酒店坐落于……高端度假民宿。项目萃取……精神原乡。”可先识别两个语义单元，再核对 s1／s2 的图像；这不是“酒店介绍固定两段”或“两个句号对应两个图片组”的模板。

在进入 layout 决策前，必须先做一次**已确认 section / 图片组 / 设施条目**映射对账。优先跑图包解析脚本：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_image_package.py /absolute/path/to/image-package --wireframe /absolute/path/to/wireframe.xlsx --pretty
```

对账时同时参考：
- wireframe JSON 的 `counts.zone1_section_count / zone2_item_count / room_count`（解析计数是对账线索，不能覆盖 PDF / content-contract 已确认的 section，尤其不能漏掉无文案图片 section）
- image-package JSON 的 `modules.zone1.group_count / modules.zone2.image_count / modules.rooms.group_count`
- `reconciliation.checks[]` 里的 `status`

1. **zone1 section 数**：以 PDF / content-contract 确认的 section 为准，包含叙事 section 和已确认的无文案 `visual-support`；不能仅数正文段；原文有歧义时允许结合图包分组辅助确认，但不得仅按文件夹数硬拆正文。**opener（民宿名称/地址）不计入 section 数**  
2. **zone1 图片组数**：以用户实际给的 `zone1/A B C...` 文件夹数为准  
3. **zone2 条目数**：以线框列出的设施/体验/客房配置 item 数为准，不以图片总数为准  
4. **rooms 房型数**：以线框房型卡数为准，不以房型目录数为准

**对账规则：**

**全量用图优先级：图包中的每一张图都是正式素材，不存在“备用 / 多余 / 质量不好所以不用”。** 线框决定文案和 section 语义，但不能授权丢图。只有用户明确点名删除时才允许排除，并在 manifest 中记录排除路径与用户指令。

- 先逐一核对**已确认 section 与图片组的实际归属**，不是只比较数量；数量相等也不能替代语义匹配。
- 已确认的无文案 `visual-support` 是独立 section：保留其图片组，不因正文段数较少而强制合并、补文案或改派 Zone2。文件夹名中的 `zone2` 也不能代替模块归属判断。
- 已确认的纯文字 section 可以不配图；opener 单独处理，仍不计入 section 数。需要配图的 section 缺图时 **ASK 用户**，不能挪用别段图片硬凑。
- 非空图片组没有明确对应的 section 时，**ASK 用户确认边界与归属**；不预设必须并入已有段落，也不擅自新增 section、标题或正文。已确认的多组映射到同一 section 可以保留，不要求数量机械相等。
- 归属明确但现有 layout 无法容纳全部图片时，给出 2-3 个能用全图片的方案让用户确认；不得先做再删图。
- 若 **zone2 item 数** 与现成 frame 数不完全吻合：
  - 先按 item 语义分组，再用现有 atomic frame 原则组合
  - 只要线框明确列了这些 item，就可以做组合式编排；**不要因为图包里有图就额外发明 item 标题**
  - 若组合后仍没有清晰结构、会扭曲 wireframe 语义或无法用完对应模块的全部图片，**必须 ASK 用户**

- 若 `unclassified_count > 0`：这些图片仍是必须使用的正式素材；先按本节流程核对源文、目录和实际图片，只有归属仍不明确时 ASK 用户，不得忽略。

**zone1 段落拆分补充：**
- 同一单元格内的**双换行**用于识别候选段落边界，最终以源内容与冻结的 section 映射为准，不能据此漏掉无文案 section
- 标题或短语中若出现 `·` 两侧空格（如 `A · B`），进入 render 前统一清洗为 `A·B`

执行顺序是完整原文 → 语义候选 → 图包分组及实际照片辅助判断 → 记录确定的 section 映射；仍有实质歧义再问用户。不能机械按句号、单元格或文件夹数切分，也不能因程序未识别而停止语义复核。

### Step 2: 决定全局色调（cite [[feedback-color-consistency]]）

**这一步在 Step 4 之前**，因为色调要传递给所有 module 用。

1. 看用户给的图包前 3 张主图，识别气质，并同时决定 `posterGround`：

| 图包气质 | heading 色 | body 色 | accent 色 | muted 色 | posterGround |
|---|---|---|---|---|---|
| 暖棕（山雪/木质/温泉）| `#3a2818` | `rgba(0,0,0,.6)` 或 `#5d453e` | `#c8965a` 金 | `#8b6f47` | `#f4eee7` / 暖纸灰 |
| 冷蓝（海岛/天空/玻璃/夜景）| `#1d2945` | `#2e4a6e` | 蓝绿/aqua | `#6e8aa8` | `#eef2f3` / 冷雾灰蓝 |
| 暖灰米（古镇/茶禅）| `#5a4a3a` | `#8b7c6a` | 古铜 | `#a8967c` | `#f4f1ea` / 暖米灰 |
| 冷灰（城市/工业）| `#1d2945` | `#6e8aa8` | 钢蓝 | `#8b8b8b` | `#eef0f2` / 冷纸灰 |
| 暖绿棕（森林/山林）| `#2e3a1d` | `#5d6e4a` | 金/绿 | `#5d6e4a` | `#eef2ea` / 浅灰绿 |

2. 把这套色调和 `posterGround` 传给所有 module（不是每个 module 各选一套）。

3. **绝不用** `#000` 纯黑 / 纯灰 `#3a3a3a` 不跟图包（cite [[feedback-color-consistency]] § 4.3）。

4. **整张底色不再固定 `#fafaf8`**：
   - 先从 hero 下半部 / 主图气质判断冷暖，再选一个接近白但带环境色的 `posterGround`。
   - hero 底部反差大时，soft fade 的终点必须等于 `posterGround`，不要用白色雾层硬接。
   - 卡片、表格、价格区内部可继续使用 `#fff` 或 `rgba(255,255,255,.72~.9)` 保持信息清晰。
   - 只有当 hero 底部已经很亮、整张海报本身就是干净白底气质、或用户明确要求白底时，才可使用 `#fafaf8`，并在生成记录里说明这是 deliberate choice。

5. **soft fade 生成规则（smoothstep-v1）**：
   - 默认使用 `.hero::after`，`position:absolute; left:-17px; right:-1px; bottom:0; height:220px; pointer-events:none`。
   - 曲线固定使用 Contract 的 `smoothstep-v1` 九节点采样，禁止恢复旧三节点高透明控制点。
   - 把 `posterGround` 转成 RGB 后代入：`linear-gradient(to bottom,rgba(R,G,B,0) 0%,rgba(R,G,B,.043) 12.5%,rgba(R,G,B,.156) 25%,rgba(R,G,B,.316) 37.5%,rgba(R,G,B,.5) 50%,rgba(R,G,B,.684) 62.5%,rgba(R,G,B,.844) 75%,rgba(R,G,B,.957) 87.5%,rgb(R,G,B) 100%)`。
   - 若顶部边缘仍明显，优先把 `height` 增加到 `240-280px`；不要提高顶部 opacity，也不要把第一个模块往上拉。
   - 第一个内容模块加 `position:relative; z-index:2` 即可；保持原本 `padding-top:100px`，不要用 negative margin 侵入 hero。

### Step 3: 决定公区路由

| 用户原话 | 路由 |
|---|---|
| "做悦慕山式公区" / "套 t1 公区" / "用 t2 色条公区" / "做从来漫式/未迟式/弗居式 公区" | `hotel-poster-public-area` (品牌套餐整套联动) |
| 用户没明确说品牌名公区 → **默认走 zone1+zone2** | `hotel-poster-zone1-narrative` + `hotel-poster-zone2-facilities` |
| 用户原话出现 "zone1" / "zone2" / "长兴仟那" / "悦源行邸" / "弗居三横/切3等分" | zone1+zone2 |

### Step 4: 渲染各模块（按顺序 — 每个 module **必须走自身 § 0 决策表选 layout**）

**模块标题归 full-poster 统一管理（2026-06-29）：**
- `套餐详情`、`部分房型展示`、`购买须知` 等模块标题，归 full-poster 统一决定是否出现、字号、英文字和上下间距
- 各 atomic module asset 若自带标题，只把它当成**独立 demo shell**
- 拼完整海报时，优先取各 module asset 的 **content core**，再由 full-poster 注入模块标题
- **Layout N 是明确例外**：当 package 命中 `package-N-dense-exchange-split.html` 时，不注入任何 Package 模块标题；禁止 `套餐详情`、`PACKAGE DETAILS` 和 `.section-title`，首个可见内容直接是卡外价格摘要。

⭐ **ANTI-INERTIA: DECISION LOG 强制注释** (2026-05-22 用户规定, validator 卡死)
- 每个 module section 开头**必须**有 HTML 注释证明走了决策表，缺一即 validator block:
  ```html
  <!-- DECISION: hero prompt = touring-hero 自然野奢风 | signal: 3-字 brand "阿米塔" + 海滨图包 + 首屏价格 | cite: touring-hero SKILL 风格判定 + 价格规则 -->
  <!-- DECISION: package = Layout A 单行卡 | signal: 1 房型组 ↔ 2 价 + 1 套权益 | cite: package SKILL § 0 决策表 -->
  <!-- DECISION: gongqu = zone1 minimal + zone2 4 facilities f6/3-A/3-B/f6 | signal: 1 段 R41 + 4 设施 | cite: zone1 § 0 + zone2 § 0 -->
  <!-- DECISION: rooms = yuemushan adaptive 3 cards | signal: 3 房型各 3 photos | cite: rooms SKILL § 0 -->
  ```
- 格式必须含 2 个 keyword: `signal:` + `cite:`（这两是走决策表的证据；layout 命名各 module 不同 — Layout F / zone1 Style A / yuemushan adaptive 都算）
- 实际制作的 module 都要: hero prompt（本轮包含时） / package / gongqu (或公区/zone1/public-area) / rooms (notice 单 layout 不需要)
- **目的**: 防止默认套上次 layout (inertia bias) — 强制每次都跑决策表并显式记录路径

⭐ **Asset Base / Allowed Adaptation / Forbidden Invention（防自创，但保留价格区适配空间）**

`ASSET-SOURCE` 约束的是**结构来源和信息关系**，不是要求 100% 原样复制。尤其 package 价格 section 经常会遇到价格档数量、短说明、房型名长度不同，必须保留内容适配空间。

**Asset Base（必须）**
- 每个使用现成结构的模块必须在对应 section 开头写 `ASSET-SOURCE`，且要精确到文件：
  ```html
  <!-- ASSET-SOURCE: /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-F-wangshanxue.html | reused: benefits, benefit, benefit__tag, benefit__items, pkg__divider, rules | adapted: theme color + content count -->
  ```
- Package 必须整套使用一个 asset family：price/room、benefits、rules 的 `ASSET-SOURCE` 都指向同一个 `package-*.html`。可以分别标注复用的 class，但不能跨 Package layout 借片段。
- 若只写“参考 F layout / 接近 F”而没有具体 asset 文件、复用 class 名和适配说明，视为未完成执行闸门。

**Allowed Adaptation（允许）**
- 数量适配：价格档从 1/2 个变成 3/4 个，房型 block 从 1 个变成 N 个，权益 items 增减。
- 内容适配：按线框替换价格、房型、权益、规则；早餐/下午茶等**紧贴某个价格档的短说明**可作为该价格档的 note，但要保留价格与说明的绑定关系。
- 容器适配：高度随内容增加；房型Header例外按 Rooms `ROOMS-NAME-FIT-015` 保持同行，默认32px，实测放不下才按32/30/28/26px选择最大可容纳名称字号，meta保持22px；26px仍放不下先ASK，不自动上下排版。价格列可按数量等分、gap/padding调整。
- 主题适配：颜色与描边色按当前主题允许的 token 映射；字体按所选通用／东方风格的模块角色合同执行，不可任意替换，也不可覆盖明确锁定的属性。asset 原始蓝/黑/橙只作为层级手法参考。
- 同源适配：来源明确只有权益或只有规则时，可以清除并省略当前 Package asset 中另一类的示例业务区块，但必须在 group root 记录该类 `explicit-none` 状态；不能把另一个 Package asset 的权益/规则拼进来。

**Forbidden Invention（禁止）**
- 不允许在没有 asset 基底的情况下新增全新的 price/benefits/rules 信息结构。
- 不允许改变 asset 的核心信息关系：例如共享权益不能被拆成每个房型都有一套；价格和权益不在同 card 时不能硬加 price→benefits divider；独立价格档之间不能加中线。
- 不允许为了“看起来完整”补线框没有的文案、列名、门店名、权益或规则。
- 如果现有 asset 只能覆盖 70% 以下，或适配会改变核心信息关系，先 ASK 用户选择：换 asset / 临时 demo / 沉淀新 asset。

⭐ **不确定 / 没找到对应模版 → 必须 ASK 用户, 不准 ad-hoc 编** (2026-05-25 用户规定)

**触发条件 (满足任一即 ASK)**：
- 走完决策表 + 各 module § 0 后, **没有现成 Layout / Style 匹配 wireframe 数据形态** (e.g. wireframe 给 numbered list 但 zone1 4 style 都是 sec body 形态)
- wireframe 内容跨越多个 layout 边界 (e.g. 3-4 段 body 但所有 layout 只装 2 段)
- 图包数量不符 layout 要求 (e.g. layout 需要 5 photos 但图包只 3 张)
- **section / 房型 / 设施条目与图片组的归属无法确认，或现有布局无法使用该模块全部图片**（已确认的无文案 section、多组配图映射不因计数不同重复 ASK）
- 图包种类缺失 (e.g. 缺 hero bg / 公区 lead / 房型 photos)
- 用户偏好 vs wireframe-fidelity 冲突 (e.g. 标题用 wireframe 全名 vs hero 取名规则)
- color / 字号 / spacing 等数值用户没给, 自己拍脑袋

**ASK 格式**:
```
我没找到 X 对应模版 / 我对 Y 不确定, 提供 3 选项:
A. {方案 A 描述 + 优劣}
B. {方案 B 描述 + 优劣}
C. {方案 C 描述 + 优劣}
你选哪个 / 还是有别的方案?
```

**反例（之前犯的错）**：
- 無用合器 demo: zone1 没找到 numbered list 匹配的 style → 我 ad-hoc "minimal numbered list" 编了一个 (实际 Style A f1 的 Group 1+2 可以装, 应该 ASK 用户)
- 多次跨 demo: zone1 "minimal" 变体我反复编 (xingshan/yuyuan/wuyong/...) → 都是 ad-hoc, 应该 ASK 或沉淀新 style

**ASK 之后**:
- 用户回答后, 按用户选的方案做
- 如果用户说"加新 style" → demo 出来用户确认后 sediment 到对应 module SKILL § 1 (cite [[feedback-demo-first]])
- 如果用户选现有 style → 用现有 asset 1:1 复用

**重要**：每个 module **必须用其现成 assets/ 模板**（不要凭印象写 CSS，cite [[feedback-must-reread-before-generating]] 反例：觅野仙踪 demo 第一次重写所有 CSS 失败）。

**决策原则**：选 layout 时**必须走每个 module SKILL 自身的 § 0/§ Layout 路由决策表**，不能凭"看起来像 B"拍脑袋。下面是各 module 决策表压缩版（生成时回读各 module SKILL 完整决策）：

#### 4.1 Hero prompt (cite `touring-hero` SKILL)

本节仅在本轮包含 Hero prompt 制作时执行；用户要求省略 Hero 或仅接入现成头图时，跳过提示词步骤。适用时，用户明确要求AI生图或prompt时才产出 **touring prompt**；默认真实照片HTML走hotel-poster-hero的对应共享布局：

1. 读取 `touring-hero/SKILL.md`，按图包气质选择风格分类、图2标题模板、图3-6风格参考。
2. prompt 只写背景图 + 主标题 + 副标题/标语 + 价格 + 线框明确存在的亮点；默认不生成 Logo、地址、地点、定位图标、顶部地址栏或品牌角标。只有注册 Layout 要求受控地点且用户明确授权时，才生成 contract 锁定的地点纯文字；其他禁止项不变。注册 Layout 的亮点数量、位置、方向、分列和净空全部读取其 `layout-contract.json`，不得追加通用亮点规则；只有用户确认使用未注册 fallback 时，才采用通用单句/多句分流。
3. 标题是否分行由标题字数、图2参考、背景留白和画面重心判断；不要继承旧 HTML hero asset 的“标题默认单行”硬规则。
4. 价格行按 touring-hero 的价格文案结构处理：以主数字为锚点，左段/右段同一行，数字靠颜色突出，不靠过大字号、阴影、胶囊或底色。
5. 按 `touring-hero` 的 Fail-closed 交付门落盘 `{品牌}-hero-prompt.md`、`{品牌}-hero-prompt-contract.json` 和 `{品牌}-hero-prompt-validation.json`，运行独立 validator；未通过不得把完整海报任务标记为完成。
6. 完整海报工作流启用自动 Hero 生图时，读取 `touring-hero/references/touring-browser-workflow.md`：固定使用 `GPT Image 2` 和 `1024×1536`（2:3），上传图1至图6，生成并下载；选中注册 layout 时先运行 `validate_layout_output.py`，再写入 version 2 `touring-run.json` 并运行 `validate_touring_run.py`。随后把运行文件、报告、layout 报告（适用时）、所选结果 ID、图片路径和 sha256 写入 `asset-plan.json.hero_touring_run`，再 freeze；未通过不得接入 HTML。
7. 只有用户明确要求“做 hero HTML asset / 老模板复刻”时，才读取 `hotel-poster-hero` 的 HTML layout assets。
8. 用户后续给到 Hero 成图，或自动 Touring 流程得到已验证成图时，先按注册 Layout 的元素归属合同完成 HTML composition；仅未注册 fallback 叠加通用 topbar。随后按需叠加 soft fade。

#### 4.2 Package (cite package SKILL § Layout 路由) ⭐ **常踩坑：必须走决策表，不要看到"多价"就选 B**
| 数据特征 | 选 Layout |
|---|---|
| **只有房型/套餐标题 + 1-N 个价格**, price/room section 本身不承载权益/规则；若线框另有共享权益/规则，J 后另起权益/规则块 | **J 短价格卡** |
| **N 价格 ↔ 同一组房型**, 1 套共享权益 (如 1晚798/2晚1498, 房型都是 苔痕绿/水天色) | **A 单行卡** |
| **N 价格 ↔ 各自不同房型**, 1 套共享权益 (如 1晚→田园景观, 2晚→庭院榻榻米) | **B 多行表** |
| **多房型, 每房型有自己的价格档**, 权益**所有房型共享** (左房型右权益分工) ⭐ | **C 双列纵分** |
| **多房型, 每房型有自己的价格 + 自己的权益** (每房型完全独立, 不共享权益) | **D 多 block 堆叠** |
| **1-N 个 tier/section, 每 section 有 N 个价格列** (如 2晚/3晚 双价) + 多房型 list + 共享权益；单 tier 类别卡如 Figma p6 也归这里 | **E 山雪畔式** |
| **1-N 个 tier/section, 每 section 1-2 价格 + 类别｜房型 list (多类别可叠) + 共享权益 + 规则** | **F 望山雪式** |
| **单卡集成所有内容** (1:1 价房 row + 圆括号 (食)/(享) tag + 集成规则) | **G 从来漫式** |
| **1-N 个独立描边卡**；header 居中显示"套餐名+价格"或多价格列 + 每行 门店｜房型；卡外共享权益/规则；Figma p9 归这里 | **H 黑框卡片式** |
| **header 为门店/套餐名 + row 左房型右价格 + 每卡专属权益** | **H-STORE-HEADER 门店标题卡式** |
| **区域通兑三列表**, capsule 表头 + 区域｜门店｜房型三列 + 区域/门店 block 跨行 | **I 区域通兑三列表** |
| **目的地通兑三列表**, 表头 bar + 门店｜套餐内容｜加价规则 + zebra + grouped benefits | **I-destination 目的地通兑** |
| **左侧门店/地址/房型，右侧套餐权益**，多门店但权益不是规则列 | **K 门店权益双列** |

asset path: `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/package-*.html`; routing registry: `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/layout-registry.json`

**原则**：Package layout 只按文案结构/信息承载方式分类，不按视觉变体分类。字体、颜色、明暗、品牌气质必须跟 Step 2 的整张海报风格走；asset 中的蓝色、黑色、米色、装饰字体等只作层级和设计手法参考，可借鉴渐变色块、圆括号 tag、描边卡、capsule 表头等结构手法。

**权益原则**：每个 Package group 必须确认 `price-room / benefits / rules` 三类状态。`price-room` 是始终存在的销售关系根，内部可包含区域/门店/套餐组→房型→价格；门店不是第四个 role。权益/规则状态为 `present` 时必须使用同一 family 的对应 role；来源明确为“无”时记录 `explicit-none`，可省略空白可见区块；字段缺失、未知或解析不到时按 `unresolved` fail closed。禁止补造内容、standalone shared asset 和跨 Package 借结构。

**Section 粒度**：Package layout 可按套餐组/section/card/block/row 独立复用或交替使用，数量由线框决定。A/B/C/D/E/F/G/H/I/I-destination/J/K 全部适用；asset 示例里有多个 tier / 多个 card / 多个区域只是样例容量，不是使用门槛；禁止为了凑数量发明内容。

**关键信号识别**：
- "共享权益" → 继续看 price/room 结构：同组房型多价用 A、1:1 多行用 B、左房型右权益用 C、tier/cards 用 E/F/H
- 多房型各自价格档 + 共享权益 → **C** ⭐
- 一组房型 + 多价 → A 或 B (看价格是否绑定具体房型)
- 只有房型/套餐标题 + 价格 → **J**；J card 不内嵌权益，线框另有权益/规则时后方独立输出
- 多门店/多区域通兑 → 优先判断 **H / I / I-destination / K**，不要强塞 A-G

#### 4.3 公区 (按 Step 3 路由后)
- **public-area**: cite public-area SKILL § 0 图数决策表 (1 图→Style A b / 3 图→Style A c / 4 图→Style F 或 E v1 / 6 图→Style A 大引子 + c×2 / 9-12 图→Style E 多 feature)
- **zone1-narrative**: cite zone1 SKILL § 0 → 4 style 按内容结构选 (A 双 section / B 红条 sandwich / C 弗居 三横 / D 弗居 切3等分)
  - **板块开头必加** (酒店名+地址, cite public-area § 5 a Style A)
  - Style B 上图→sec title = 26 (特例)
  - big image position:absolute (cite zone1 SKILL § 6)
- **zone2-facilities**: cite zone2 SKILL § 0 → 先匹配图片数量与方向的精确组合，再按 facility 数 N + 每设施 photo count M_i 选 frame
  - 精确 `2横+3竖` 优先使用共享 `layout-5mosaic-3p2l`，有无来源正文均适用；不能仅按 M=5 回退 f6。其他组合继续按 Zone2 路由：M=2→f8, M=3→3-A/3-B/3-C 三选一错开, M=5→f6, M=6→f1 (Branch A 特例)。

#### 4.4 Rooms (cite rooms SKILL)
- 普通 Rooms 使用 canonical asset family；房型卡依次排列，每房型按实际图片数选择 single（1）、pair 左右双图（2）或 main-plus-pair（3）。双图房型有用户明确“重点展示 / stack”请求时，按 Rooms 的 presentation_request 条件路由选择上下 stack；通用与东方共用，不能从成品倒填授权。
- manifest: `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-rooms/assets/standard/manifest.json`
- asset path: `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-rooms/assets/standard/rooms-standard.html`
- 若普通 Header 实测碰撞或越界，读取并冻结 manifest 登记的 `../room-meta-long-parenthetical.html` 条件组件；未触发时不使用
- 每个最终 `.room` 写入 `image-package.json` 的精确 `data-room-source-group`；每个实际 `[data-bg]` 图片槽同时内联 `background-image:url(源图绝对路径)` 并写入同一路径的 `data-source-image`。Harness 冻结后按房型组逐路径比对，也会核对溯源字段与真实背景图；漏图、重复图、串房型或字段伪匹配均不得交付
- `content-contract.json rooms[]` 默认按 PDF 顺序保存房型名与 meta；用户后续明确调整顺序时按 Step 7 的最终上下文依据更新，不要求恢复 PDF 顺序。始终绑定同一图片组。房型名与图片组完全同名时可自动绑定；否则必须记录用户确认的精确 `source_group`。Harness 同时冻结并核对房型顺序、名称、meta 与图片组，禁止 A 房型图片搭配 B 房型文案

#### 4.5 Notice (cite notice SKILL)
- 单 layout: 【XX】hanging indent flex baseline
- asset path: `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-notice/assets/notice-{brand}.html`

**正文 module 渲染时**应用 Step 2 决定的统一色调（Hero 按自身 Skill） + 对应风格的字体角色（§ 2）。单店完整海报的 Package、Zone2、Rooms、Notice 标准模块标题统一使用 Songti SC Bold；东方主题只增加规范装饰，不改变标题字体。通用风格正文使用 PingFang SC Regular，价格数字使用 DIN Alternate；zone2 facility label + rooms 房型名用 ChillDINGothic/寒蝉德黑体。东方风格的正文、价格和局部标题按各模块已登记的东方角色执行，不用通用字体覆盖；FliggyFont 保留给通兑海报标题系统。

### Step 5: 拼接 + 强制跨 module 规范

把 5 段 HTML 拼到一个 790 wide 海报容器：

```html
<div class="poster" style="width:790px;background:{posterGround}">
  <section class="hero">...</section>          <!-- 0 padding-top -->
  <section class="pkg">...</section>           <!-- padding-top:100 -->
  <section class="gongqu">...</section>        <!-- padding-top:100 -->
  <section class="rooms-section">...</section> <!-- padding:100px 0 0；左右 40px 由 Rooms asset 内部承担 -->
  <section class="notice">...</section>        <!-- padding-top:100 / padding-bottom:80 -->
</div>
```

模块间距 cite § 1 表。强制规范 cite § 2 (字体) / § 3 (色调) / § 5 (section title)。

**Hero 成图接入规则（仅已有位图/AI成图，不用于真实照片 HTML 布局）：**
- 若 hero 只是占位：保留占位并同步交付 hero prompt。
- 若用户已提供 / 已生成 Hero 成图：用成图替换 `<section class="hero">` 的背景或 `<img>`，然后查询 `touring-hero/prompts/overlay-slots.json`。
- 命中注册 Layout：module id 使用 `hero-overlay`；从该 Layout 的 `html_overlay_contract` 添加 required classes、拒绝 forbidden classes，并服从 exact counts。`.hero` 同时声明精确的 `data-hero-layout-id` 与 `data-hero-composition-mode`。不得先建立 `.hero__top + .hero__addr` 再移动成专属样式。
- 注册 Layout 的专属地址统一使用 `.hero__layout-address`，专属价格使用 `.hero__layout-price`；它们不继承通用 `.hero__addr` 的括号格式、固定位置或颜色。Logo-only Layout 可按 contract 使用 `.hero__top.hero__top--logo-only`，但禁止补地址。
- 未命中注册 Layout：module id 使用 `hero-topbar`，才可 1:1 复用 `/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-hero/assets/hero-topbar-pig-logo.html` 的通用左 Logo＋右地址结构。此 fallback 地址继续锁定 `PingFang SC Regular 28px/1`、`#fff`、`opacity:1`、无阴影/滤镜，默认 `「{省份}·{地级市}」`。
- 所有 HTML overlay 必须位于 Hero section 内部并绝对定位；Touring 已生成的元素不得在 HTML 重复添加，HTML-owned 元素不得要求 Touring 烘焙。
- 成品 Hero bitmap 必须先读取源图尺寸，按790px输出宽等比计算容器高度；`.hero`、`.hero__bg` 与源图保持同一宽高比。把尺寸与 `fit_mode:exact` 写入 `preflight.hero_image`，Harness 会阻断未授权裁剪。
- Touring 成图必须把 `source_kind:touring-generated`、`source_file`、`source_sha256` 写入 `preflight.hero_image`；最终 HTML 的 `src` 或 `background-image:url(...)` 必须解析到 `hero_touring_run.selected_output`。只写相同文件名、引用历史结果或复制成另一文件都不算绑定成功。
- 若 hero 底部与下方内容区亮度/色相反差大，必须加 hero soft fade：
  - 用 `.hero::after` / `.hero-section::after` 叠加 `pointer-events:none` 的渐变层。
  - 渐变终点必须等于 Step 2 的 `posterGround`，禁止固定白色终点。
  - 默认高度用 `220px`（790 宽海报），曲线使用 Contract 的 `smoothstep-v1` 九节点采样；深色夜景或可见边缘使用 `240-280px`。
  - CSS 示例：`background:linear-gradient(to bottom,rgba(R,G,B,0) 0%,rgba(R,G,B,.043) 12.5%,rgba(R,G,B,.156) 25%,rgba(R,G,B,.316) 37.5%,rgba(R,G,B,.5) 50%,rgba(R,G,B,.684) 62.5%,rgba(R,G,B,.844) 75%,rgba(R,G,B,.957) 87.5%,rgb(R,G,B) 100%)`。
  - 顶部边缘可见时，增加渐变高度到 `240-280px`，不要靠改 module gap 或负 margin 解决。
  - `.hero__top` 层级必须高于 soft fade；第一个内容模块可加 `position:relative; z-index:2` 保证标题/卡片不被遮盖。
  - 若 hero 底部有重要文字/价格/标签靠近底边，先降低渐变高度或跳过，并在 final 中说明。

### Step 6: Self-check checklist

每个 module 渲染完 / 整张拼完 → 走 § 7 Gotchas checklist 自检。**违规立即修，不能 commit 错的 HTML**。

完整海报最终交付前还必须检查：
- [ ] final 中有 hero prompt，或有独立 `{品牌}-hero-prompt.md` 路径；除非用户明确说不需要。
- [ ] hero prompt 同目录存在 contract 与 validation report；独立 validator exit code 为 `0` 且 report `status` 为 `passed`。
- [ ] 若 HTML 已接入生成后的 hero 成图，是否先读取注册 Layout 的 overlay slots，并按其 required / forbidden / exact classes 补齐元素？不得统一套通用 topbar。仅用户确认的未注册 fallback 使用通用 topbar：复用 `hero-topbar-pig-logo.html`，保留 `.hero__top` 的 `top:36px; left:40px; right:40px`；地址锁定 PingFang SC Regular 28px/1、`#fff`、`opacity:1`、无 text-shadow/filter。用户明确只放 logo 或不要 topbar 时按对应授权处理。
- [ ] 替换现成 Hero 位图时是否检查了底部有效留白？若拟渐变区内存在价格、亮点、标题、Logo、建筑、人物、产品或景观主体，是否已自动设置 `hero_fade.state:"disabled"` 并记录原因，而不是继续叠加渐变？
- [ ] Step 2 已明确 `posterGround`，且 `.poster` 背景不是无脑固定白色；若使用 `#fafaf8`，必须是有意识的设计选择。
- [ ] 若 hero → package 有 soft fade，渐变最终 stop 与 `.poster` 的 `posterGround` 完全一致。
- [ ] Package 若使用 H-STORE-HEADER，价格必须仍在 `.pkg-card__row` 右侧 `.pkg-card__price-col`，与 `.pkg-card__room-col` 同 row；禁止整合时把价格挪到 header、房型下方或另一个 block。
- [ ] Package 的价格、权益、规则是否全部来自同一个已选 package asset？选 B 就用 B 的 `combined-block/benefits/rules`，选 J 就用 J 自带的卡外权益结构；禁止引用 standalone shared asset 或跨 layout 借权益。
- [ ] zone1 里 1竖+1横图片组合必须在 Style 5 Group / Overlap 两个嵌入式变体中决策；不硬性默认 Style 5，但无论选哪个都要保持 18px 图文间距、cover 裁切、文段贴合图片。
- [ ] Rooms 房型 meta 面积单位统一为 `m²`，不得出现 `平方米` / `平米` / `㎡`。
- [ ] 若出现 zone2 / 设施内容，必须有 zone2 板块标题；标题文案按线框内容语义判断，不机械默认"公共设施"。
- [ ] 若 zone1 + zone2 同时出现，必须检测到 100px 子区切换间距，推荐由 `.z2{padding-top:100px}` 承载。
- [ ] package 里每个 price/room 主体、benefits、rules 的结构都有 `ASSET-SOURCE` 注释，且包含 `reused:` 和 `adapted:`。
- [ ] 如果权益使用 F/H/K/I-destination 等 asset 的片段，核心 DOM class 与 asset 保持一致；允许内容数量、高度、主题色、字号阶梯适配，但不能改成自造信息结构。
- [ ] package validator 已运行；若 validator 报缺 asset-source，不交付。
- [ ] full-poster validator 已运行：`python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py full-poster /absolute/path/to/index.html`。

输出：`~/Downloads/{品牌名}-full-poster/index.html`

### Step 7: PNG 导出（只在最终交付时执行）

**最终校验前回查本次对话（Agent 执行）：** 回看本次任务中提供 PDF 之后的用户消息，按模块、具体对象与字段整理用户明确要求的修改和撤销；同一字段以最后一次明确指示为准，未修改字段仍沿用 PDF。不要仅凭 assistant 的完成说明、现有 HTML、页面内容或其他任务记录认定修改已经获准；导出授权不等于内容变更授权。指示未明确覆盖多个模块时，不擅自扩散到其他同名文字。

此回查也覆盖房型顺序、主副图选择、替换图及图片排列，不只覆盖文案。浏览器批注的用户 Comment 是修改依据，页面 Target/截图仅用于解析其指代；“左下做大图”应结合当时截图或修改前映射确定具体文件，不能按当前成品猜测。讨论中的建议不视为已确认；后续明确指令只替代同一对象同一字段的旧指令。将消息引用、原话与有效修改写入项目已有 `user-updates.json`，再同步 `content-contract.rooms`、`image-package` 的顺序/图片归属和相应冻结布局记录；不得只改 HTML，也不得从 HTML 反向生成批准记录。未获准差异仍拦截。若现有程序无法表达已批准的特定布局，报告为“校验尚不支持该批准布局”，不要假装同步完成或放宽所有房型规则。

Hero 最终目标文字与位图核对分别处理：先从上下文确定目标；低置信度人工确认使用 `touring-hero/SKILL.md` 的 `hero_bitmap_ocr.human_reviews`，不新增独立检查入口，不把一般导出授权当成具体价格已核对。

**修改后的记录同步范围（复用现有 freeze，不增加命令）：**

新项目把最终套餐事实保存在内容合同里；每个套餐 module 的 `package_route.source_facts_ref` 写精确 JSON pointer（单套餐例如 `/package/source_facts_v2`，多套餐分别指向各自事实对象，禁止广播同一对象）。`freeze` 使用 `source_sync.py` 自动生成 `source_facts_v2` 快照；HTML 生成器调用 `source_sync.package_source(plan,module_id)` 读取同一来源，不再另抄套餐到 render-data。后续改价仍由 Agent 根据真实用户消息更新内容合同及原有 `source_amendments`，同步程序不负责判断授权。

迁移旧单套餐内容合同时，设置 `package.package_groups_source:"source_facts_v2"` 后删除重复的 `package.package_groups` 摘要，现有内容检查通过 `package_price_rows()` 从事实中的 room/price 引用派生所需价格。生成器同样使用此函数获取房型与价格关系，不再维护 render-data.packages；标签原文保留，不在共用函数中猜晚数、币种或删去条件。项目生成器如需拆分晚数和金额，只接受其明确支持的格式，否则停止。未设置该来源标记的历史合同继续使用原摘要，不自动迁移；此变更不替代房型/价格关系的原有检查。

对应 `integrity_contract.numeric_fields[]` 以 `source_ref` 指向同一合同中的具体值；`source_extract:exact` 保留原值，`amount-yuan` 只从含唯一“数字元”的字段提取金额，无法唯一提取则停止，不猜测。其他文案槽、主题、布局选择不自动改写。

图片采用 `integrity_contract.image_assignments_source:"image-package"`，由已确认图包的 module/group/images 映射生成精确文件归属；Logo及图包外装饰资源写入 `image_assignments_external`。换图只更新对应图包记录，freeze 自动替换派生归属。多个模块争用同一文件或外部归属重叠时停止，不悄悄删图。历史项目未声明这些引用时保持原行为；迁移时先核实来源和外部资源，不能直接丢弃原清单。回归：`tests/test_source_sync.py`。这套同步在现有 freeze 内执行，不新增独立 validator 或用户填表步骤。

| 已确认的修改 | Agent 更新的来源记录 | 后续处理 |
|---|---|---|
| 房型展示顺序、名称、meta | `content-contract.rooms[]`，始终保留精确 `source_group` | 顺序以此数组为准，不必再为展示顺序重排图包文件夹或图片组字典 |
| 房型内主副图、图片顺序或替换图 | `image-package.modules.rooms.groups[精确组名].images[]`；有图片归属或数量变化时同步现有用图清单 | 只改获准组；不改其他房型、不丢图；替换图按现有流程重新确认图片事实 |
| 双图改 stack／撤回并排 | 对应 `content-contract.rooms[].presentation_request` 的 intent、message_ref、user_quote | 最新请求为 `pair` 时撤销旧 stack；不修改全局默认布局 |
| 价格、权益或其他文案 | 对应内容合同字段及所属模块 `source_literals`，涉及数字时同步 `numeric_fields`；套餐保留已有 `source_amendments` | Hero 位图目标另同步 `hero_bitmap_ocr` 对应字段；仅在用户修改范围确实包含 Hero 时更新 |

`preflight.rooms_image_usage.groups` 是 freeze 从上述来源重新生成的结果，禁止另行手填或保留旧快照。重新冻结失败时，磁盘中的旧计划仍是旧版本，不得宣称记录已同步，也不得手改哈希；先解决阻塞再重跑。`user-updates.json` 的 application_status 只记实际完成状态，不作为程序通过证据。上下文解释由 Agent 完成，程序不自动理解自然语言；不为此新增一套更新日志或通用补丁系统。回归使用 `tests/test_rooms_image_usage_harness.py` 的来源修改／撤回用例。

由 Agent 更新已有 `content-contract.json`、对应模块的 `source_literals`/数字记录和最终事实，不要求用户重复填写修改清单。套餐沿用 `package_route.source_facts_v2.source_amendments`，记录对应字段、原值、新值、本次任务消息引用及用户指示原文；不得从成品反向编造批准依据。保留原 PDF 的来源证据，不伪造新文字在 PDF 中的坐标。更新后按原有 freeze 流程重新冻结、校验，旧通过报告不能沿用。遇到“PDF 中没有/与 PDF 不同”的报错，先核对本次后续用户消息，不直接回退成旧文案；确实无法读取有关消息或指代无法确定时，明确缺少的依据并询问用户。这是东方与通用共用的来源整理职责，不新增 validator，不要求用户重批已经明确的修改。

HTML 迭代阶段在浏览器中查看和修改即可，**不要因每一处 CSS、文案或选图调整重复导出 PNG**。人工视觉复核只覆盖图片裁切、整体配色，以及模块衔接/留白/视觉节奏；用户若发现问题会直接提出修改。用户明确表示“导出 PNG / 可以导出 / 交付 PNG”，即代表这三项人工视觉复核已通过，立即导出，不得再要求用户逐项确认或填写额外记录。若用户在导出后继续修改 HTML，则旧 PNG 不再是交付物；等待下一次用户再次要求导出后再重导、验证。

**导出目标硬规则：最终PNG只能截取 `.poster` 元素本体。禁止对 `body`、`html` 或浏览器页面使用 `fullPage` 截图作为交付物。** 浏览器 viewport 可以宽于790px，但两侧 viewport gutter 不能进入PNG；Harness 会读取PNG IHDR并强制宽度恰好790px。

> ⚠️ **临时 HTML 必须放在原目录**（保相对路径 `photos/...` 可达），**不能放 `/tmp/`**（2026-06-08 反例：图片全丢）。

**流程**：

当前最终导出使用 `scripts/export_poster.cjs`，复用上文已配置的浏览器运行环境：`node /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/export_poster.cjs /absolute/index.html /absolute/new-output.png /absolute/asset-plan.json`。使用已配置的 Playwright Node 环境（`NODE_PATH`）及 Chrome（`CHROME_PATH`）。脚本等待资源加载、仅截取 `.poster`，自动写入同名 `.png.provenance.json`；新输出不能覆盖旧交付物。实际加载的本地图片、CSS、字体文件与 HTML、计划、PNG 均绑定内容哈希，远程资源需先合法落为本地资源后导出。最终 Harness 核对此证据；文件变化或证据缺失必须重导，禁止为旧 PNG 手工补造来源证据。系统字体不属于本地请求资源，此记录不替代字体计算样式检查。旧交付物无需追溯补证；此流程用于后续导出。没有额外的用户填写步骤，capture 成功仍不等于最终门禁通过。

**当前操作：** 使用 `deliver_poster.cjs` 完成轻量成品检查、调用 `export_poster.cjs` 捕获 `.poster` 并核对PNG；仅其 `.delivery.json.deliveryStatus=ready` 表示可交付。原有 `validate --preview ... --run-validators` 另作规范诊断，失败不等于成品检查失败。无需制作 `_measure.html` / `_export.html`、品红底测量或 PIL 裁剪。

旧操作与旧清单已原文迁移至 [历史参考](references/history/legacy-png-export.md)，不属于当前执行步骤。

---

## § 1. 模块顺序 + 间距（cite [[feedback-module-spacing]]）

**模块顺序**：Hero → Package → 公区 → Rooms → Notice（**不可调换**）

**A. 全局大模块间距（full-poster 管）**：

| 过渡 | 间距 | 等级 | 说明 |
|---|---|---|---|
| Hero → Package | **100** | L4 | 默认模块间距（2026-06-10 用户改 120→100）|
| Package → 公区 | **100** | L4 | 默认模块间距 |
| 公区 → Rooms | **100** | L4 | 指公区最后一个子区（zone2 如有，否则 zone1）到 Rooms |
| Rooms → Notice | **100** | L4 | 同上 |
| Notice 末 → 海报底 | **80** | L3+ | 收尾呼吸（2026-05-21 用户改 100→80）|

**B. 公区内部子区间距（full-poster 组合层管）**：

| 过渡 | 间距 | 等级 | 说明 |
|---|---|---|---|
| zone1 → zone2 | **100** | L3+ | 同属公区，但是两个子区的切换；由一处承担，推荐 `.zone2{padding-top:100px}` |

**C. 模块内部间距（atomic module 管，full-poster 只防叠加）**：
- section title → 内容：`48px`，由 full-poster 统一标题结构管理
- package 价格/权益/规则内部 gap：由 package skill 管
- zone1 section 内部图片/文段 gap：由 zone1 skill 管
- zone2 frame 内部与 frame 之间 gap：由 zone2 skill 管
- rooms 卡片内部图片 gap：由 rooms skill 管
- notice item 内部 hanging indent / item gap：由 notice skill 管

**实现要点**：
- 用每个模块的 `padding-top` 实现间距（不要 margin-top，避免 collapse）
- 左右留白样式若与模块入口作用于同一节点，只设置 `padding-left/right`，不要用 `padding:0 40px` 简写覆盖 Full Poster 的 `padding-top:100px`；通用与东方风格均适用。
- 第一个 hero `padding-top:0`
- Notice 用 `padding-bottom:80` 收尾
- 模块入口外壳不增加尾部留白，使用 `padding-bottom:0`（Notice 的 80px 收尾除外）；此要求不等于清除内部 asset 的 padding。
- full-poster 生成时必须确保 `.package-section` / `.public-section` / `.rooms-section` / `.notice-section` 等模块入口都满足 100px 顶部间距；若某模块使用通用 `.section{padding-top:100px}` 继承，也算合规
- 普通 `.rooms-section` 固定使用 `padding:100px 0 0`：Full Poster 只承担模块顶部间距，Rooms canonical `.rooms`、`.room__header` 与 `.room__photos` 唯一承担左右 40px；禁止两层同时加水平 padding
- **Layout L 底部边界：** 默认版与东方版的 `.combined-block` 固定保留 34px 内部底距；下一模块从卡片底边起留 100px，由下一模块 `padding-top` 承担。不得清零卡片内部 padding 来满足模块外部间距，也不得用规则文字底边替代卡片底边测量。
- **保留 asset 内部留白，清除额外的模块外部尾距。** 不能因某个 `.combined-block / .card / .rules` 位于末尾就把其 padding 一律清零。例如 Package A 已启用的 `.combined-block--breathing` 保留合同要求的 34px 底部呼吸感；这属于卡片内部，不是模块间距。由现有 `FP-MODULE-BOUNDARY-GAP-014` 量测前模块可见底边到下一模块首个可见内容的 100px，发现叠加时修正额外外壳留白，不破坏所选 asset。
- ⭐ **zone1 类模块内 section 间距统一 64px**（2026-06-03 用户规定）— 公区 zone1 的 `.z1__section{margin-bottom:64px}` 和 zone1* 第二段（如"把生活藏进酒店里"）的 section 间距都用 64px，保持跨 zone1 模块一致
- 完整海报必须在 `asset-plan.json.preflight.module_boundary_validation` 声明
  `{"enabled":true,"target_gap_px":100}`。Render Validator 会量测
  Hero→Package、Package→公区、公区→Rooms、Rooms→Notice 四个可见边界；任一边界因前模块
  `padding-bottom/margin-bottom` 与下一模块 `padding-top` 叠加而不等于 100px，触发
  `FP-MODULE-BOUNDARY-GAP-014` 并禁止交付。

---

## § 2. 跨 module 字体一致

**整张海报字体规范**：

| 元素类型 | 字体 | 样式 |
|---|---|---|
| 单店完整海报标准模块标题（Package / Zone2 / Rooms / Notice） | `"Songti SC", "STSongti-SC-Black", "STSong", serif` | Bold 700；普通与东方主题一致，东方只增加规范装饰 |
| 单店 Zone1 opener 酒店名（通兑见 tongdui § 7） | `"Songti SC", "STSongti-SC-Black", "STSong", serif` | Bold 700 / 字号与降级规则见 § 5 |
| **zone2 facility label** | `"ChillDINGothic", "寒蝉德黑体", sans-serif` | Medium 500 / 22px (S1 overlay) 或 26px (S2/S3) |
| **rooms 房型名** | `"ChillDINGothic", "寒蝉德黑体", sans-serif` | Medium 500 / 默认32px；内容适配由 Rooms ROOMS-NAME-FIT-015 唯一管理，东方字体覆盖保持独立 |
| **zone2 desc text** | `"PingFang SC", sans-serif` | Light 300 / 24px |
| 所有正文 / body / description / benefits content | `"PingFang SC", -apple-system, sans-serif` | Regular 400 |
| 价格数字（hero / pkg）| `"DIN Alternate", "Helvetica Neue", Arial, sans-serif` | Bold 700 |
| 双语 EN 副标题（hero tags）| `"PilGi", cursive` 或具体 figma cite | 按 hero skill 规范 |

**禁止**：
- ❌ 混用 黑体 / SourceHan / 微软雅黑 等其它中文字体
- ❌ 除上表列出的 ChillDINGothic 用途外，其它标题位置不要用装饰字体

cite zone1 SKILL § 4.1 / zone2 SKILL § 4.6 / [[feedback-color-consistency]]。

单店完整海报不为标准模块标题加载 FliggyFont；这些标题由系统宋体角色承载。正文的 FliggyFont 由通兑 Skill 管理；Hero Layout5 的 FliggyFont 由 Hero Skill 管理，不能因此禁用。

---

## § 3. 跨 module 色调一致（cite [[feedback-color-consistency]]）

**Step 2 决定的色调贯穿整张海报**：

主题适配只允许替换颜色 token。资产中的渐变层数与渐变函数类型属于结构属性：
`linear-gradient(...)` 不得被改成纯色、`radial-gradient(...)` 或不同层数的渐变；确需改变时，
必须在冻结的 `asset-plan.json` 中为对应 selector/property 记录用户或 full-poster 理由。

| 元素 | 色 | 来源 |
|---|---|---|
| 整张底色 | Step 2 `posterGround` | 跟 hero / 图包气质，不固定白色 |
| 标题色 | Step 2 heading 色 | 跟图包 |
| 正文色 | Step 2 body 色 | 跟图包，3 档分层（cite color-consistency § 4.2）|
| accent 突出色 | Step 2 accent 色 | 正文价格与装饰按各模块规范映射；Hero 按自身布局及底图确定强调色，保持协调色系 |
| muted 色 | Step 2 muted 色 | 引号符 / 前缀 / 副标 muted |

**posterGround 原则（2026-07-02）：**
- `posterGround` 是完整海报的环境底色，不是固定白纸底。
- 从 hero / 主图推导一个低饱和、接近白的底色：冷夜景→冷雾灰蓝，茶禅/古镇→暖米灰，山林→浅灰绿，木质/温泉→暖纸灰。
- hero soft fade、`.poster`、导出 body bg 必须使用同一个 `posterGround`。
- 内容卡片内部允许使用白色或半透明白，形成信息面；不要把整张大底都做成纯白。
- 已确认的山林参考：淡竹元×房车使用 `posterGround:#EFF1E9`，hero soft fade 使用同色加高矩形；套餐卡 body 用白色，价格标题数字保留原深色，其它文字/线条可收进墨绿/灰绿体系。

**反例**：
- Hero 与正文强调色应协调；根据底图采用不同明度或色值是允许的，不以完全相同色值替代视觉判断。
- ❌ 暖棕图包配 `#3a3a3a` 冷灰文字 → 不跟气质
- ❌ Pkg card 用 `#3a3a3a` 黑灰，公区 zone1 sec title 用 `#3a2818` 暖棕 → 跨 module 色调断层
- ❌ 夜景 / 深色 hero 直接接 `#fafaf8` 白底，靠一层白雾硬过渡 → 应先选冷雾灰蓝等 `posterGround`，再让渐变淡入该底色


**正文主题映射**：渲染正文 module 时，把 Step 2 的色映射到对应模块允许的颜色 token（Hero 按自身 Skill，不强制覆盖）（如 `#3a3a3a` → `#3a2818`），并把 `.poster` 底色设为 Step 2 的 `posterGround`。

---

## § 4. 公区路由（详细）

| 用户原话特征 | 路由 | 触发的 skill |
|---|---|---|
| 含品牌名 + "公区"（悦慕山式 / t1 / t2 / 从来漫式 / 未迟式 / 弗居式 公区）| public-area 整套 | `hotel-poster-public-area` |
| 含 "zone1" / "zone2" / "做 zone1 X" / 含 zone1 独有 style 名（长兴仟那 / 悦源行邸 / 弗居三横 / 弗居切3等分）| zone1+zone2 atomic | `hotel-poster-zone1-narrative` + `hotel-poster-zone2-facilities` |
| 都没明确 → **默认 zone1+zone2** | zone1+zone2 atomic | 同上 |

**zone1+zone2 组合规范**（cite zone1 SKILL § 5.1 / zone2 SKILL § 5.1）：
- zone1 顶部加板块开头（酒店名 + 地址，cite public-area § 5 a Style A）
- zone1 ↔ zone2 间距 **100px**（zone2 padding-top:100 承担）
- zone1 结尾到 zone2 标题的 gap **只能由一处承担**：推荐 `.zone2{padding-top:100px}`，此时 `.zone1` 不再额外加 `padding-bottom:64/100`；禁止 `zone1 padding-bottom + zone2 padding-top` 叠加成 160px+。
- 公区容器 padding `0 40` 给 zone1/zone2 内容 710 宽

---

## § 5. Section title 标准化

**固定 module title 与内容驱动 title 分开处理**（线框写啥都按这个套，**不属于 wireframe-fidelity 违反**因为这是 template 命名约定，不是 body 文案内容）：

| 模块 | 固定 title | Source |
|---|---|---|
| Package | **`套餐详情`** | 跨模块约定 |
| 公区 zone1 opener | **无固定 section title**；板块开头**酒店名同 44px** | 不加"公区介绍"/"酒店介绍"/"ZONE 1"；酒店名 + 地址作为 公区 entry，跟 套餐详情/房型介绍/购买须知 视觉层级一致 ⭐ |
| 公区 zone2 title | **内容驱动 title** | 优先用 PDF/线框给的标题；若未给，按设施/体验内容语义命名。不是固定"公共设施"，也不是技术标签"zone2"。 |
| Rooms | **`房型介绍`** | 跨模块约定（线框写"部分房型展示"也用"房型介绍"）|
| Notice | **`购买须知`** | 跨模块约定（线框写"温馨提示"也用"购买须知"）|

**字号**：固定 module title + 公区 zone1 酒店名 + 公区 zone2 内容标题 统一 **44px Songti SC Bold 700 居中**（视觉层级一致；不用 Black 900，避免压得太重）。

**单店 / 通兑作用域：** 上述宋体角色用于单店完整海报。通用通兑的标准标题与每店 `.opener__name` 使用 FliggyFont 900；东方通兑使用宋体 700，具体由 `hotel-poster-tongdui` § 7 管理。Full Poster 继续拥有 opener 的 DOM、居中、44px 默认字号与降级、语义换行和间距；复用这些结构规则不等于继承单店字体。Zone1 narrative 的宋体小标题也不覆盖 opener。
- **Opener局部装饰独立维护：** 酒店名、地址、语义换行与间距由本节管理；不得因修改叙事正文或更换图片而重排opener。装饰仅沿用所选主题明确提供的元素或用户指示。用户已移除的短线应在已有`preflight.confirmed_styles`中记录对应伪元素样式（如`selector:".zone1-opener"`、`pseudo:"::after"`、`content:"none"`），浏览器按最终样式核对，不能仅在一次HTML里隐藏。主题规定的括号独立处理，不因此一并移除。
- 完整海报的 Zone1 opener 由本 skill 统一拥有：生成器必须直接输出 canonical `opener__name` class，禁止仅使用局部 `heading__title`、`hotel-name` 等名称；括号语义换行、710px 宽度、真实居中和 44→40→38→36px 降级均由 full-poster validator 统一检查。任何降级字号（包括语义两行）都必须在 `opener_title.font_measurement` 记录 `available_width_px`、`default_width_px`、`selected_width_px`，且满足默认宽度溢出、选定宽度可容纳。Zone1 narrative skill 不单独决定 opener 的 DOM 或视觉规则。
- **公区地址不是主标题**：地址用正文/副信息层级，`PingFang SC Regular 24px/1.5`，颜色取 Step 2 的 body 或 muted 色；禁止与酒店名同 font-weight / 同 heading 色，否则层级会糊在一起。
- **公区 zone1 酒店名不绑 EN 副标**：禁止出现 `ZONE 1` / `HOTEL INTRO` / `ABOUT HOTEL` 等工程标签或泛标题；zone1 opener 只有酒店名 + 地址（必要时可有线框给出的品牌副名，但仍作为酒店名的一部分，不是模块 EN 副标）。
- **通兑逐店应用：** 下述 opener 括号条件逐个 `exchange_group` 判断，不能只处理第一家。无来源圆括号组的店名需保留 `data-oriental-title` 及资产的 `::before/::after` 方括号；替换 opener 时不得丢失该标记。语义两行仍使用纯文本加一个 `<br>`，不得用两个 `span` 重建店名。核对时逐店检查左右括号实际可见，不能只看字体或 class。
- **东方方括号统一几何（FP-ORIENTAL-TITLE-BRACKETS-021 / FP-ZONE1-OPENER-009）：** 单店和通兑每家店的 opener、套餐／公区／房型／须知标准模块标题均复用 `assets/oriental-theme.css` 的方括号伪元素：`position:relative;top:-0.06em;margin-left:0;margin-right:0`。44px 字号上移2.64px，随字号等比例变化；正文基线不移动。不再保留 opener 资产的 `.18em` 间距，也不加字面空格补间距。共享主题在原子资产之后接入，逐店逐标题检查计算样式；普通风格、来源圆括号和 narrative 小标题不受该装饰规则影响。
- **东方 opener 括号条件（FP-ZONE1-OPENER-009）：** 来源酒店名任意位置已有完整 `()` 或 `（）` 时，保留来源圆括号（显示统一半角），不加固定 `[]`，不输出 `data-oriental-title`，也不能通过伪元素或字面文字添加方括号。只有不含圆括号组的酒店名才保留东方 `[]` 装饰。以来源名称判断，不受换行影响；如 `香格里拉纳主·藏邸(独克宗古城店)` 分成两行后也不加外层方括号。
- **Opener 两行标题行高（FP-ZONE1-OPENER-009）：** `semantic-two-line` 统一 `line-height:1.2`，44px 字号对应 52.8px 行高；获准降级至 40/38/36px 时分别为 48/45.6/43.2px。这里是每行行盒的高度，不是在两行之间再加 52.8px 空白；不使用额外 margin 模拟行距。单行不受这条两行规则影响，标题至地址仍为 16px、地址至正文仍为 48px。 单店与通兑每家店均执行本条；行高必须绑定 `.opener__name[data-opener-title-mode="semantic-two-line"]` 本体，不能绑在 `span` 或依赖旧子节点。使用 `render_opener` 时同时接入 `hotel_section_binding.OPENER_LAYOUT_CSS`，放在资产默认字体声明之后，避免 `font:…/1` 重置行高。浏览器逐店验证实际行高等于字号×1.2，DOM改成 `<br>` 后也必须通过。
- **公区酒店名中英文共用 canonical opener 结构**：`opener__name` 内保留来源文字，禁止把 Latin 或括号拆成 span、flex 子项或单独位移。单行模式仅使用纯文本；语义两行模式仅增加一个 `<br>`，不另设英文小字号或独立字体。
- **长名按语义和实测适配**：超过16字且确需换行时，可在“品牌名 / 描述及门店”的完整语义边界使用一个 `<br>`，例如 `悦慕山·ANANDA温泉疗愈民宿<br>(海螺沟冰川森林公园店)`；英文品牌文字也须完整保留，不因英文身份强制换行。默认两行均保持44px，整个 opener 按710px容器真实居中。
- 极长名（30字以上）的 step-down 阶梯为 `44 → 40 → 38 → 36`；降级前必须按 `FP-ZONE1-OPENER-009` 保存实测证据，不能凭字数直接缩小或改结构。
- 字数粗估仅用于初筛：44px约容16字中文，最终以实际字体测量为准。
- 其他 section title (套餐详情/房型介绍/购买须知 4 字短) 仍**严格单行 nowrap** — 例外只针对公区酒店名 (long brand name)

**section title → 内容 间距 ⭐ (2026-05-28 用户 v3)**：`.section-title{margin-bottom:48px}` (跨 module 统一 48, 对齐三亚海报标准)。套餐详情/房型介绍/购买须知 三个 section title block (含 CN+EN) 跟下方内容都 48px gap。

**⭐ 固定 module section title 绑 EN 副标；zone2 根据内容动态生成 EN 副标 (2026-05-22 用户规定 v2 + 2026-07-06 修订)**：

| CN section title | EN 副标 (全大写) |
|---|---|
| **套餐详情** | **PACKAGE DETAILS** |
| **房型介绍** | **ROOM SELECTION** |
| **购买须知** | **RESERVATION TERMS** |

- **公区酒店名不绑** EN 副标（公区已有 hotel-name + addr 两行结构，加 EN 副标过重）
- **zone2 内容 title 绑动态 EN 副标**：公区 zone2 `.z2__title` 或 public-area `.pub__facility-title` 与 module section title 同层级，**字号 = 44px**（与套餐详情/房型介绍/购买须知/公区酒店名同级，不是 zone1 section 小标题的 32px）(2026-06-09 用户规定)。但 CN/EN 文案必须由线框或内容语义决定：
  - PDF/线框给标题：直接使用，例如 `丰富的公共设施 / PUBLIC FACILITIES`、`茶事体验 / TEA EXPERIENCES`、`亲子玩乐 / FAMILY FUN`
  - PDF/线框只给 item：按 item 归类，例如 餐厅/茶点 → `餐饮茶点 / DINING & TEA`；旅拍/汉服/游园 → `旅拍体验 / PHOTO EXPERIENCES`；泳池/健身/停车 → `公共设施 / PUBLIC FACILITIES`
  - 禁止机械套 `FACILITY HIGHLIGHTS`，也禁止使用 `ZONE 2`、`FACILITIES` 这种没有内容判断的技术标签
- **CN ↔ EN 间距**: `margin-top:12px` (用户 2026-05-22 改, 原 16px) — 居中对齐 CN
- **整 section title (CN+EN) ↔ 下方内容**: `.section-title{margin-bottom:48px}` (跨模块统一, 2026-05-28 v3: 60→48 对齐三亚海报)
- **字号 / 字体**: 22px Helvetica Neue / Arial Regular 大写, letter-spacing 0.1em
- **颜色**: 固定 `#DAD3D1` (浅灰米, 跨所有色调主题不变 — 非 heading 色, 是装饰副标层级)

HTML 结构:
```html
<header class="section-title">
  <h2>套餐详情</h2>
  <div class="section-title__en">PACKAGE DETAILS</div>
</header>
```

CSS:
```css
.section-title{text-align:center;margin-bottom:48px}
.section-title h2{font:700 44px/1 "Songti SC","STSongti-SC-Black",serif;color:{heading};letter-spacing:0.02em}
.section-title__en{margin-top:12px;margin-bottom:48px;font:400 22px/1 "Helvetica Neue",Arial,sans-serif;color:#DAD3D1;letter-spacing:0.1em;text-transform:uppercase;text-align:center}
/* standalone use (after facility h3 sibling): self-handles margin-bottom; wrapped 用法 (inside .section-title) by parent */
.section-title > .section-title__en{margin-bottom:0}
/* facility h3 sibling: margin-bottom 必须 0, 让 EN 12px gap 生效 (防 margin collapse) */
.z2__title, .pub__facility-title{margin-bottom:0}
```

**HTML 结构（facility 用法）**:
```html
<header class="section-title">
  <h2 class="z2__title">丰富的公共设施</h2>
  <div class="section-title__en">PUBLIC FACILITIES</div>
</header>
[zone2 content]
```
- ⭐ **zone2 标题不固定**：CN 标题和 EN 配文必须跟线框内容走，不一定是"设施"。例如线框写"客房"则用"客房 / GUEST ROOM"，写"餐饮"则用"餐饮 / DINING"，写"公共设施"才用"公共设施 / PUBLIC FACILITIES"。若线框没有给明确标题，则按设施内容语义归类：茶室/点茶/汉服/游园这类体验项优先用"茶事体验 / TEA & GARDEN EXPERIENCES"或同义标题，不要机械默认"公共设施"。严格以线框 Excel/PDF 与设施内容为准（cite [[feedback-wireframe-fidelity]]）

**HTML 结构（标准 module section title 用法）**:
```html
<header class="section-title">
  <h2>套餐详情</h2>
  <div class="section-title__en">PACKAGE DETAILS</div>
</header>
[module content]
```
- header.section-title 包 CN+EN, parent 处理 margin-bottom:48

---

## § 6. Wireframe 解析规则

单店套餐 sheet 典型行 marker（参考 觅野仙踪 / 海螺沟悦慕山 / 山雪畔 / 坐忘元所 4 个线框实测）：

| 行 | 内容样式 | 切到哪个 module |
|---|---|---|
| R1 | "「{地名}」\n\n{品牌名}\n\nX天X晚游\n\n"打卡 xxx"\n\nX元起" | Hero |
| R14 | "亮点1 / 亮点2 / 亮点3" + 标签内容 | Hero (tags 区) |
| R15-R17 | "套餐详情" / "X天X晚｜X元起" / "【住】【食】【享】" benefits | Package |
| R25-R27 | "● 可使用日期 / ● 加价政策 / ● 不可用日期" rules | Package (rules) |
| R30-R32 | "民宿名称：XX｜地址：XX" | 公区 zone1 板块开头 |
| R34+ / R36+ | "·{title} · {subtitle}" 或纯叙事 body 段 | 公区 zone1 sec / grp body |
| R55+ | "部分房型展示" + 房型卡 | Rooms |
| R107+ | "温馨提示" / "购买须知" 后跟【XX】list | Notice |

**Excel 解析 hint**：
- 用 `python3 -c "import openpyxl; ..."` 读 sheet → 按行扫
- `｜`（全角竖线）是字段分隔符（cite public-area § 5 解析）
- "民宿名称：" / "地址：" / "套餐详情" / "温馨提示" 等是 section anchor

**Codex 建议做法（新增）**：
- 先跑结构化解析脚本，再做 layout router / render：
  ```bash
  python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_wireframe_unified.py /absolute/path/to/wireframe.xlsx --pretty
  python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_image_package.py /absolute/path/to/image-package --wireframe /absolute/path/to/wireframe.xlsx --pretty
  ```
- 输出 JSON 里的 `modules.hero / modules.package / modules.public_area / modules.rooms / modules.notice` 作为中间层，避免边读 Excel/PDF 边猜模块边渲染
- `counts.zone1_section_count / zone2_item_count / room_count` 用于 Step 1.5 对账；**不要**再从图包文件夹数反推这些数量

---

## § 7. Gotchas（已知反例，不要重蹈）

### 跨 module 通用
- ❌ **凭印象写 CSS / 不读现成 assets 模板** → 直接 Read 各 module assets/*.html 抄结构（cite [[feedback-must-reread-before-generating]]）
- ❌ **跳过 Step 0 mandatory re-read** → 11 条 hard rules + 7 module § Gotchas 必须每次 re-read（cite [[feedback-must-reread-before-generating]]）
- ❌ **模块顺序不对** → 严格 hero→pkg→公区→rooms→notice，不调换
- ❌ **模块间距错** → 必须全部 100/100/100/100/80（end），对齐三亚海报标准
- ❌ **用空 section / spacer 凑模块间距** → `package-section / public-section / rooms-section / notice-section` 必须是包含真实内容的模块入口本身，并由该入口唯一承担 `padding-top:100px`；前一模块不得另加外部尾距，但保留所选 asset 的内部 padding，禁止双重叠加。
- ❌ **用一条全局字体规则覆盖所有模块角色** → 标准模块标题统一宋体；正文、价格、设施名与房型名按§ 2及所选通用／东方模块合同执行。合法的角色字体差异不是错误，未声明的替换才需修正。
- ❌ **跨 module 色调不一致**（hero 暖棕，pkg 冷灰）→ Step 2 决定一套色，全程用（§ 3）
- ❌ **section title 用了线框原话**（"部分房型展示" / "温馨提示"）→ 必须用标准化（"房型介绍" / "购买须知"，§ 5）
- ❌ **公区加了"公区介绍" / "酒店介绍" section title** → 公区无 section title（§ 5）
- ❌ **公区地址和酒店名同色同重量** → 酒店名按单店／通兑主题选择 44px heading 字体；地址是 24px PingFang body/muted，不能用 heading 色
- ❌ **发明文案**（如发明 sec1 title「鹿栏晴沙·海岛潜居」）→ 严格 wireframe 提取（cite [[feedback-wireframe-fidelity]]）
- 正文标题按对应模块处理换行；Hero 标题的横排、竖排、分段及字号遵循所选 Hero 布局，不统一施加单行或缩字规则。
- ❌ **Rooms meta 直接照搬线框拼接顺序** → 解析床型与面积字段，再按 Rooms asset 的固定语义槽输出 `床型｜面积`；例如 `28m²｜1张1.8米大床` 映射为 `1张1.8米大床｜28m²`。
- ❌ **Rooms 房型面积保留 PDF 中文单位**（`平方米` / `平米` / `㎡`）→ 房型介绍 meta 固定统一为英文 `m²`，如 `35–39平方米` → `35–39m²`；不因此改动其他文案。
- ❌ **Package room-text 加房型 meta** → 房型列只放房名，meta 是 rooms section 的事
- ❌ **Package 选了 J/I 等不内嵌权益 layout 就丢弃权益** → layout 只解决 price/room/table 主体结构；线框有权益/规则时按作用范围在后方或右列输出，线框没有才不渲染
- ❌ **Package H-STORE-HEADER 价格和房型不在同一 row** → 必须保留 `package-H-store-header.html` 的核心关系：`.pkg-card__row > .pkg-card__room-col + .pkg-card__price-col`；价格不进 header、不放房型下方、不另起 block。
- ❌ **Package 价房与权益/规则不同源** → 当前 package 选了哪个 asset，权益和规则就必须使用同一个 asset 的对应 layout；rules-only 也只能从同源 asset 内裁剪，不能跨 package 借结构。
- ❌ **用 #000 / #3a3a3a 等"中性灰"** → 必须跟图包气质（§ 3）
- ❌ **价格 / 房型 vertical y 不对齐** → 两列 line-height 设成 max font size（如 40px），line-box 统一
- ❌ **图包没看就开始渲染** → Step 2 必须先看图包气质决定色调
- ❌ **按文件夹数或正文段数直接决定 zone1 section 数** → 以 PDF / content-contract 确认的 section 为准，包含无文案 `visual-support`；图片组只用于映射，不反向决定文案或模块归属（cite [[feedback-wireframe-vs-image-groups]])
- ❌ **需要配图的 section 缺图时挪用别段图片硬补** → 已确认的纯文字 section 可以不配图，opener 单独处理且不计 section；真正缺图时 ASK 用户（cite [[feedback-wireframe-vs-image-groups]])
- ❌ **把图包里的图片称为“多余 / 备用”并忽略** → 所有图片都必须用于其模块；归属不明时确认归属，布局装不下时确认排版方案，不强制把已确认的无文案 section 合并到别段，也禁止擅自补新文案（cite [[feedback-no-unauthorized-embellish]])
- ❌ **不确定 / 没找到对应模版就 ad-hoc 编** (e.g. zone1 没匹配 style 就编 "minimal numbered list") → 必须 **ASK 用户**, 提供 2-3 个 options 让用户选 (cite Step 4 ASK 规则 + 2026-05-25 用户规定; 反例: 無用合器 demo zone1)
- ❌ **隔断线用 `dashed` / `dotted`** → 跨所有模块所有 layout: 隔断线一律 **solid** (2026-05-25 用户规定)
- ❌ **装饰元素引入新色 hex** (e.g. card bg `#fdf8e8` 随手填, 隔断 `rgba(0,0,0,0.18)` 等不属于模块色调) → 必须用**模块已有的主色 hue** (heading/border 等) + 低 alpha 弱化 (`rgba({hex}, 0.15~0.3)`). 不引入新色 (2026-05-25 用户规定)
- ❌ **完整海报大底无脑用 `#fafaf8` 白底** → Step 2 必须先定 `posterGround`；hero 深色/夜景/复杂底部时，poster 背景和 hero soft fade 终点都要跟 `posterGround`，不要白雾硬接。
- Hero 底部衔接按所选 Hero Skill 和当前照片检查；需要渐变时协调终点与正文底色，保留原有层级，不强制240–280px高度或覆盖底部文案。
- ❌ **竖版/2:3成品 Hero 塞进固定高度** → 默认按源图比例计算 Hero 高度并完整显示；禁止 `center top` 只保顶部、裁底部的旧做法。只有用户明确授权裁剪时才可例外，并写入冻结计划。
- ❌ **`.poster` 缺 `overflow:hidden` 兜底** → 任何子元素 (absolute 定位 hero tags / 长 wireframe 文案 / 长 brand name 等) 可能溢出 790 视觉宽 (典型反例: 3 hero tags CN 18 字 × 32px = 576 + gap 64×2 = 704 + brackets 192 = 896px > 790, spread 出 poster 边). **必须**`.poster{width:790px; ... ; overflow:hidden}` 强制 clip, validator block 缺失 (cite [[feedback-no-overflow]] + 用户 2026-05-22 规定)
- ❌ Hero 亮点溢出时用 overflow:hidden 裁掉文字 → 按所选 Hero 布局的字号、列宽和间距规则适配，保持完整文案；无法容纳须标记待处理，不能以裁切冒充通过。
- ❌ **中文间隔号 `·` 两侧加空格**（如 `从来漫 SlowDown · 观星雪山民宿` / `云南 · 白沙古镇` / `丽江 · 山雪畔`）→ **严禁加空格**，紧贴原样（`从来漫SlowDown·观星雪山民宿` / `云南·白沙古镇` / `丽江·山雪畔`）。`·` 自带空隙，加空格 = 改写线框文案。同理 `「」` 引号内侧也不加空格（cite [[feedback-middledot-no-spaces]] / 父规则 [[feedback-wireframe-fidelity]]）
- HTML Hero 标题使用来源或用户确认名称，按实际字数选择布局；不得为凑布局自行删减品牌名。AI prompt 模式的标题提取另按 touring-hero 执行，不覆盖 HTML 模式。
- ❌ **给数字 / Latin / ｜ 两侧加空格**（如 `2026 年 4 月 3 日` / `200 元/间夜` / `2 大 1 小` / `1 张 1.8 米大床 ｜ 36m²` / `西式 brunch` / `10 周岁`）→ **严禁加空格**，严格按 wireframe 原样紧贴（`2026年4月3日` / `200元/间夜` / `2大1小` / `1张1.8米大床｜36m²` / `西式brunch` / `10周岁`）。我有训练数据"中英之间加空格"偏好，但**海报用户的设计稿就不加** — 加 = 改写。cite [[feedback-no-added-cjk-digit-spaces]] / 父规则 [[feedback-wireframe-fidelity]]。
- ❌ **rooms 段 room__meta 单独色** (`color:#8b6f47` muted) → room__meta 字色 = room__name 字色（跟 `.room__header` 容器色 inherit）。统一为整 row 一色，视觉块感，不再拆主从。
- ❌ **Package rules 保留 `●` 前缀** → 渲染时去掉 wireframe 原文的 `●` 前缀，跨所有 Layout 通用 (2026-06-09, cite [[feedback-drop-rule-bullet]])
- ❌ **Package `.rules` 用 body/muted 色** → rules 文字色 = heading 色，与 `.benefit` 权益区一致 (2026-06-09, cite [[feedback-pkg-rules-heading-color]])
- ❌ **zone2 板块标题用 32px** → zone2 `.z2__title` = **44px**（与 module section title 同级），不是 zone1 section 小标题的 32px (2026-06-09, cite [[feedback-z2-title-44px]])
- ❌ **zone1 酒店名下方加 `ZONE 1` / `ABOUT HOTEL` / `HOTEL INTRO`** → zone1 opener 不绑 EN 副标；只能展示酒店名 + 地址（以及线框给出的品牌副名），禁止工程标签进入画面。
- ❌ **zone1 酒店名把英文或括号拆成独立 span 再移位** → 使用 `opener__name` 纯文本；需要语义两行时仅允许一个 `<br>`，不拆分装饰节点。
- ❌ **zone1 opener 英文另设小字号、或长名溢出** → 中英文保持同一标题字体角色；按710px实测选择单行／语义两行及有证据的44/40/38/36px，不新增英文副标。
- ❌ **zone1 文段结尾到 zone2 标题 gap 过大** → 检查是否 `zone1 padding-bottom` 和 `zone2 padding-top` 叠加；子区切换固定 100px，由一处承担。
- ❌ **zone2 标题固定写“公共设施 / FACILITY HIGHLIGHTS”** → zone2 是内容驱动标题：优先用 PDF/线框标题；没有标题时根据 item 语义命名，EN 副标同步变化，禁止 `ZONE 2` 这种技术标签。
- ❌ **zone1 1竖+1横硬性默认 Style 5 或错套 1+2 / 上图下文** → Style 5 Group 与 Overlap 都可用，关键是嵌入式：图文 18px、竖图 cover 裁切、文段贴合图片；禁止普通上图下文和松散拼图。

### zone1 specific (cite zone1 SKILL § 6)
- ❌ Style B 上图→sec title 用 60 间距 → 必须 **26**（hero+title 视为整体）
- ❌ Style B 自创 subtitle 元素 → 不允许，title 后半进 body 开头
- ❌ Style B bar 高度 ≠ 标题字号 → bar 高度跟字号同步（如 title 48px → bar 48px）
- ❌ big image 用 `<img height:100%>` 不加 position:absolute → portrait 图撑大 grid row。**必须** 容器 `position:relative` + img `position:absolute;inset:0;width:100%;height:100%;object-fit:cover`
- ❌ zone1 没加板块开头（酒店名 + 地址）→ 必须加（cite public-area § 5 a Style A）

### zone2 specific (cite zone2 SKILL § 6)
- ❌ facility article 直接 `display:flex; gap:N` → 污染 label 间距。layout class 套内层 div
- ❌ 把 layout 套在 article 上 → label 被 flex gap 污染
- ❌ M=4 强行套 f6 或 3-A → f6 会留空、3-A 会漏图；先 ASK 用户确认一个能使用全部 4 张图的布局
- ❌ 完整海报中 zone2 只放设施图、不放板块标题 → 必须有 `.z2__title` / `.pub__facility-title` 等标题结构，并绑定与内容语义一致的 EN 副标
- ❌ zone1 与 zone2 之间仍按普通 frame 间距 56 或更大的模块间距随意处理 → 两者同属公区子区，切换间距固定 100px
- ❌ 单图类别标题放图外 / 多图类别标题放图内 → 单图进图片底部，多图在整组 section 外

### 各模块自有 Gotchas
全部去对应 module SKILL.md § Gotchas 看（Step 0 已读）。本 SKILL 不重复列。

### Self-check checklist（生成完毕走一遍）

- [ ] Zone1 opener 长酒店名是否以 710px 实测宽度决定单／双行？仅 opener 可按“品牌名 / 描述及门店”语义换行，不能 overflow。
- [ ] Zone1 opener 是否显式声明 `data-opener-title-mode="single|semantic-two-line"`？“标题不换行”的泛规则不适用于 semantic-two-line opener。
- [ ] Zone1／Zone2 精确 `2横+3竖` 是否优先使用共享 `layout-5mosaic-3p2l`？有无正文只由 PDF 决定，不改变该图片骨架；改选须有现有合同允许的明确授权。
- [ ] Package 联合权益块若启用底部呼吸感，padding 是否属于 `.combined-block`，且使用同源固定尾部渐变状态而非 `.rules` 补丁？
- [ ] Hero 是否先解析注册 Layout 的元素归属？required / forbidden / exact classes 是否一致，且没有把通用 topbar 套到注册 Layout？未注册 fallback 的白色地址才执行 topbar 对比审查。
- [ ] 11 条 hard rules 全合规？逐条 review
- [ ] 模块顺序 hero→pkg→公区→rooms→notice？
- [ ] 模块间距 100/100/100/100/80？
- [ ] 四个真实模块入口 computed `padding-top` 是否均为 100px、入口是否非空？是否没有空 spacer，且前一模块末尾没有额外外部 padding/margin 叠加？
- [ ] Step 2 已选择 `posterGround`？`.poster` 背景和 hero soft fade 终点一致？没有无脑白底？
- [ ] 标准模块标题是否保持 Songti SC，其他文字是否按当前通用／东方风格的模块角色合同使用字体，未被全局 CSS 误覆盖？
- [ ] Hero 配色符合所选 Hero Skill、底图和整体协调要求？正文主题没有覆盖其价格渐变、辅助文字色与独立强调色？
- [ ] section title 标准化？套餐详情 / 房型介绍 / 购买须知，公区无？
- [ ] 文案 100% 来自 wireframe？无发明？
- [ ] 标题全部单行？房型名是否按 Rooms ROOMS-NAME-FIT-015 使用32/30/28/26px中最大的可容纳字号，meta仍22px，没有越界或不必要缩字？
- [ ] Rooms meta 是否解析后映射为 `床型｜面积`？面积单位统一 `m²`？Package room-text 不带 meta？
- [ ] `image_package_json.image_usage_policy.required_image_paths` 是否逐项出现在对应模块的 `used image paths`？每个模块 `required image count = used image count`？未分类图片是否已先问用户，且仅排除了用户明确删除的图片？
- [ ] zone1 板块开头 (酒店名+地址) 加了？opener 没算成 section？zone1↔zone2 间距 100？
- [ ] zone1 的 1竖+1横是否在 Style 5 Group / Overlap 中做了明确决策？若用 Overlap，是否满足 18px、cover 裁切、竖图不 contain？
- [ ] zone2 有语义标题？单图/多图类别的小标题位置符合规则？
- [ ] Package H 价格列位置及当前 Package asset 自带的权益/规则核心 class 是否保留？是否没有借用 standalone 或其它 Package layout？
- [ ] 若 Hero 已替换成生成图，`.hero` 是否声明 `data-hero-layout-id` / `data-hero-composition-mode`？注册 Layout 是否只添加 registry 指定的元素；未注册时才使用通用 topbar？成品图是否按源图比例完整显示并写入 `preflight.hero_image`？
- [ ] 若 hero 来自 Touring，本轮 `touring-run.json` 与通过报告是否已写入 `hero_touring_run`？所选 result ID、输出哈希、`preflight.hero_image.source_file` 和最终 HTML 引用是否指向同一张图？
- [ ] 各 module § Gotchas 走过一遍？
- [ ] HTML 输出 ≤ 790 宽？无 overflow？
- [ ] 中文 `·` 间隔号两侧无空格？`「」` 引号内侧无空格？（grep `' · '` 应该 0 匹配，cite [[feedback-middledot-no-spaces]]）

### 共享 Package A 与公区纵向优先

Package A（通用与东方）组装时保留 `hotel-poster-package/assets/package-a-room-fit.js`：外链须修正为可加载路径，或原样内联。只复制DOM/CSS会丢失字号适配，静态与浏览器校验均拦截；执行 PACKAGE-A-ROOM-FIT-030 的整组最大适配字号规则。

公区每个设施含两张横图时默认double-stack、三张横图时默认3-C；执行 ZONE2-VERTICAL-FIRST-021。主图标记决定大图槽内容，不决定横排；图片主体清楚完整优先于版式错款。混合横竖图与设施列表保留已有专用路由。

### 组装修订的实际边界检查
现代分隔线以[现代规范](references/modern-style.md)为准：复用三列英文/年份＋710px细线收尾组件，房型末缘到组件顶部80px，线底到下模块80px；购买须知后不加。现代不使用通用圆点线及32px间距。

### PNG 导出 checklist（Step 7 完成后走一遍）
- [ ] 使用 `export_poster.cjs` 捕获唯一 `.poster`，PNG 宽度为 790？
- [ ] 自动生成的 `.png.provenance.json` 与当前 HTML、计划、素材及 PNG 一致？
- [ ] 所有图片正常渲染，本轮实际包含的模块完整可见？
- [ ] 当前 PNG 的 `.delivery.json.deliveryStatus` 为 `ready`，来源哈希一致，规范诊断已保留真实结果？

旧临时文件和品红像素检查见 [历史参考](references/history/legacy-png-export.md)，当前导出无需执行。

---

## § 8. References

### 7 个 module skill 链接
- [touring-hero](../touring-hero/SKILL.md) — 明确AI请求时的 hero prompt 生成入口
- [hotel-poster-hero](../hotel-poster-hero/SKILL.md) — 真实照片 HTML Hero 的选版、完整资产复用与照片适配入口
- [hotel-poster-package](../hotel-poster-package/SKILL.md) — Package 12 layouts (A-K + I-destination; registry-assisted routing)
- [hotel-poster-public-area](../hotel-poster-public-area/SKILL.md) — 公区 6 styles (整套品牌套餐)
- [hotel-poster-zone1-narrative](../hotel-poster-zone1-narrative/SKILL.md) — zone1 4 styles (atomic 自由组合)
- [hotel-poster-zone2-facilities](../hotel-poster-zone2-facilities/SKILL.md) — zone2 9 frames (atomic 自由组合)
- [hotel-poster-rooms](../hotel-poster-rooms/SKILL.md) — Rooms adaptive
- [hotel-poster-notice](../hotel-poster-notice/SKILL.md) — Notice hanging indent
- [wireframe-unified-schema](references/wireframe-unified-schema.md) — Excel/PDF 线框统一中间 JSON schema
- [package-wireframe-schema](references/package-wireframe-schema.md) — package 子结构 schema

### 11 条 hard rules（全部应用到位）
- [[feedback-no-overflow]] — 790 宽不溢出（§ 7 Gotchas + Self-check）
- [[feedback-demo-first]] — demo 经用户确认才能沉淀（用户测试新海报时遵守）
- [[feedback-hanging-indent]] — Notice / Pkg benefits 信息列表 hanging indent（cite 各 module SKILL）
- [[feedback-spacing-hierarchy]] — 4 级间距 hierarchy（§ 1 间距表）
- [[feedback-module-spacing]] — 模块间距（§ 1，100/100/100/100/80）
- [[feedback-color-consistency]] — 色调跟图包气质 + 跨 module 一致（Step 2 / § 3）
- [[feedback-wireframe-fidelity]] — 文案 100% 保留 + 不发明（§ 7 Gotchas + 各 module）
- [[feedback-structured-input-layer]] — 完整海报先解析 wireframe JSON + image-package JSON，再做 layout routing/rendering（Step 1 / Step 1.5）
- [[feedback-user-picks-photos]] — 用户挑图（cite 各 module SKILL）
- [[feedback-skill-construction-workflow]] — 本 skill 按此构建
- [[feedback-title-no-wrap]] — 任何标题禁换行（§ 7 Gotchas）
- [[feedback-must-reread-before-generating]] — Step 0 强制 re-read（§ 0）
- [[feedback-middledot-no-spaces]] — 中文 `·` 间隔号两侧无空格（§ 7 Gotchas + self-check）
- [[feedback-no-added-cjk-digit-spaces]] — 数字/Latin/｜ 两侧禁止加空格（§ 7 Gotchas + self-check）

### Codex adapter（Claude hooks 等价手动步骤）

Claude Code 的 `UserPromptSubmit` / `PostToolUse` hooks 在 Codex 中不会自动触发。Codex 生成完整海报时必须显式执行以下等价步骤：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-rules-injector.py "做完整海报"
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_wireframe_unified.py /absolute/path/to/wireframe.xlsx --pretty
python3 /__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts/parse_image_package.py /absolute/path/to/image-package --wireframe /absolute/path/to/wireframe.xlsx --pretty
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-validator.py /__HOTEL_POSTER_SUITE__/home/Downloads/{品牌名}-full-poster/index.html
```

效果：
- 第一条等价于 Claude 的 `UserPromptSubmit` 注入：输出 memory 索引 + 各 module Gotchas。
- 第二条把 Excel/PDF 线框先拆成统一结构 JSON，中间层先确定模块结构 / 段数 / item 数，再进入 layout 决策。
- 第三条把图包拆成稳定 JSON，并与已确认 section / item / 房型做归属对账；解析段数不覆盖已确认的无文案 section。
- 第四条等价于 Claude 的 `PostToolUse` validator：检查 790 宽、overflow、section title、模块顺序、DECISION LOG、字体、标点空格、rules 等硬规则。
- 其它单模块（hero / public-area / zone1 / zone2 / rooms / notice）统一走 `/__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py`。
- 通兑海报使用 `/__HOTEL_POSTER_SUITE__/agent/hooks/tongdui-validator.py`。

### Demo 输出位置
- `~/Downloads/{品牌名}-full-poster/index.html` + `~/Downloads/{品牌名}-full-poster/photos/`
- demo 用户确认后才沉淀任何 skill 改动（cite [[feedback-demo-first]]）

### 多套餐通兑的组间距

多个独立通兑套餐之间默认72px：从前组最后一条使用规则文字行框底边到后组套餐opener（无opener则价格摘要）顶边，包含容器已有留白，不叠加跨模块100px。此规则仅适用于通兑Package内部编排，其他模块间距不变。实现细节见[通兑规范的多个套餐间距条款](../hotel-poster-tongdui/SKILL.md)。用户最新指示优先。

### 已有项目套餐修改入口
改金额、日期或原文而不改变绑定关系时保留 family；新增/删除 SKU、改变价格—房型绑定或权益作用范围时，先合并 content-contract 与用户修订，再更新 source_facts_v2，执行 `scripts/prepare_package_revision.py --plan /absolute/asset-plan.json`。不得手填派生路由字段。关系变化自动计算候选与默认 family；切换必须读取并使用完整新 family 的 DOM、CSS、runtime、权益和规则，清理旧 family 元数据，再冻结。辅助脚本只准备方案，不声称已经改完 HTML。
已确认的设计偏好写入 `design_preferences`，换版时逐项落实；当前 A/L 房型上限28px，适用卡片保留34px底距。新模板无相应能力须明确适配，不能默默恢复大字号。
用户明确授权直接修改已有 HTML 且原 PDF 缺失时，可记录 `existing_project_revision:{mode:"effective-contract-edit",source:"user-current-turn",quote:"用户明确授权原话"}`。仅允许复用 hash 一致且 claims 未变的既有通过证据；原 PDF 未重新核验标为 `source_review.status:needs-review`，不得宣称 PDF 检查通过。首次制作、claims 改变、报告损坏或现存 PDF 哈希变化不适用。有效合同、用户修改来源、布局、资源及成品检查继续执行。
