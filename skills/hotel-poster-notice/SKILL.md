---
name: hotel-poster-notice
description: Load when user wants to generate the 购买须知 module (purchase notice) of a Chinese hospitality (酒店/民宿) promotional H5 poster — the bottom block listing 【入住人数】【加床政策】【宠物规则】【退改规则】 etc. Triggers like "做购买须知", "排须知段", "套购买须知模板". NOT for hero, 套餐详情, 公区介绍, 房型介绍.
---

## 首次使用与执行前检查（共享版）

首次在本会话使用本套件时，先简短告知用户：“本套件已做安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。我会先检查本次所需环境、字体和素材，缺失时给出处理方法；成品仍需逐项验收。”同一会话不重复提醒，环境变化或新问题出现时再说明。

在生成前运行共享预检脚本 `../hotel-poster-full-poster/scripts/check_reuse_environment.py`（相对本 SKILL.md 所在目录解析为绝对路径）。读取 PDF 加 `--pdf`，读取 Excel 加 `--xlsx`，浏览器预览或 PNG 导出加 `--render`；每个已选源文件、HTML asset、图片及字体文件用 `--file /absolute/path` 检查。先确定任务实际依赖，不为未使用的功能要求安装环境。

把输出中的 blocked 项用用户能理解的语言说明具体影响和修复方法，暂停受影响步骤；其他独立工作可继续。预检脚本缺失或无法运行时明确说明“预检未完成”，不可视为通过。按本模块规范检查所选系统字体是否可用，不能静默替换字体。非 macOS 平台告知字体与排版待验证。预检 passed 只代表所选环境检查通过，不代表文案、字体效果、视觉或 PNG 已验收；继续执行原有模块及交付检查。提醒不要求用户额外确认才能开展已授权工作。

**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**现代风格入口：** 用户要求现代模板、现代套餐/公区/房型/须知时，读取[现代 Frame108 模块调用](../hotel-poster-full-poster/references/modern-style.md)及对应manifest。现代与东方、野奢并列；Zone1、Zone2和房型垫图使用共享独立背景层，避免重复裁切或随正文拉伸。当前只有列明组合已验证，其余按内容路由适配；套餐保持同一完整family。

# Hotel Poster 购买须知

首次交付与修改后执行[逐模块reference对照](../hotel-poster-full-poster/references/final-visual-review.md#逐模块reference对照的执行方式)：查看所选有效ref及当前成品，核对标签层级、正文续行、间距与相邻模块衔接；不以文案存在或无溢出代替参考关系复核。

**野奢购买须知已登记：**读取 `assets/wild-luxury/manifest.json`、完整 `notice-wild-luxury.html` 与样式；沿用原悬挂缩进结构，标题复用Full Poster共享主题，示例文案替换为当前来源。

**野奢风格入口：** 用户要求野奢风格时，读取[野奢单店模块调用](../hotel-poster-full-poster/references/wild-luxury-style.md)及其 manifest 中当前模块来源。野奢与东方并列，按模块调用；Package 先按文案选 layout，缺少对应野奢 family 时在实际任务中适配、验证并沉淀，不强行套用 H 示例。参考可调用与已验证资产分开记录。

东方完整海报的购买须知大标题必须执行 full-poster `FP-ORIENTAL-TITLE-ACCENT-020/021/022`：东方任务必须读取 `assets/oriental/manifest.json` 与 `assets/oriental/notice-reference.html`，保留 Notice flex hanging-indent DOM、PingFang 正文和既有字号，只通过共享 Theme 显示 `[购买须知]`、canonical 色块和东方 tokens；label 固定 `#88716A`，正文固定 `#5D453E`。标签和正文均使用共享 `oriental-theme.css` 的 `PingFang SC,sans-serif` 字体角色，保留基础资产字号、行高、标签字重和悬挂缩进。禁止把 Sky Heart 扩散到标签或正文，也不允许项目生成器再次手写覆盖字体；正文配色与字体检查逐项执行，不能只检查第一条或大标题。不得改动固定退改规则。

字体与配色回归：`scripts/tests/test_notice_font.cjs /绝对路径/index.html`，逐项核对全部标签与正文，并注入末条标签Sky Heart、末条正文serif作为反例，避免只检查第一项。

**机器门禁：** 生成或修改本模块前读取 `references/gate-contract.json`。Harness 会从命中的 asset 路径自动发现并冻结该 contract。新增任何“必须/禁止”硬规则时，必须同步增加唯一 rule id、机器 checker、可执行 assert（如适用）和负例回归；缺一项则本 Skill 未完成。

海报最末段，纯文字列表。整张 skill 解决三件事：**【XX】加粗**、**换行 hanging indent**、**末尾强制退改规则**。

## ⚠️ 末尾强制退改规则

每个套餐的购买须知最后一条必须是：

```text
【退改规则】本套餐支持有效期内未预约使用随时退，过期自动退；一经预约或部分预约即视为核销，将不退不改，敬请合理安排您的出行时间(其他具体套餐预约规则详见底部购买须知)
```

- PDF / Excel 已有完整固定正文：保留一条并移动到列表末尾。
- 已有【退改规则】但缺少固定正文或只缺末尾括号：补全固定正文，并移动到末尾；不得删除原始材料中的额外退改信息。
- 完全没有【退改规则】：自动新增该条，`source_row:null`，并记录为 `source_kind:"required-default"`。
- 最后一条之后禁止再出现其他 notice item、脚注或落款。
- 统一解析器 `parse_wireframe_unified.py` 必须负责自动补全；HTML render validator 和 notice module validator 必须再次验收，不能只依赖生成提示。
- 固定补句不冒充 PDF 原文：既有 freeze 自动在 `module_copy_contract.notice.required_default_rules` 登记 `NOTICE-REQUIRED-REFUND-TAIL-005`。文案来源检查读取该规则正文，仅在 Notice 正文包含完整固定句、额外文字仍来自 Notice 原文时认可；不手写重复的固定句白名单。东方和通用共用这条来源处理。
- 东方与通用的圆括号均使用半角 `()`，`【退改规则】` 等标签不变。固定正文以 `references/gate-contract.json` 的 `NOTICE-REQUIRED-REFUND-TAIL-005.required_content`（位于 `assert` 内）为准，解析器和检查器读取同一处；解析来源时先转换圆括号再补全，不能因全角版本重复追加固定句。`aria-hidden="true"` 不代表画面隐藏，不能用它跳过可见括号检查。

---

## ⚠️ 核心两条规则（其他都是默认）

### 规则 1：【XX】小标题必须加粗

每条须知形如：
```
【入住人数】可入住2大，至多加2位儿童(12岁以下)
```

- `【入住人数】` 部分用 `font-weight: 600`（PingFang Semibold）
- 内容部分用 `font-weight: 400`（PingFang Regular）
- 两段同字号 24px，同色 `#3a3a3a`

### 规则 2：换行 hanging indent

当内容文字超过一行（如【退改规则】【礼遇使用规则】通常很长），**第二行起的折行必须与第一行内容首字对齐，不能缩到【】下方**。

**正确：**
```
【退改规则】本套餐支持有效期内未预约使用随时退，过期自
            动退；一经预约或部分预约即视为核销...
            ↑ 第二行与"本"对齐
```

**错误：**
```
【退改规则】本套餐支持有效期内未预约使用随时退，过期自
动退；一经预约或部分预约即视为核销...
↑ 折行缩到最左边（无 hanging indent）
```

**实现**：用 flexbox baseline 对齐
```css
.item{
  display:flex;
  align-items:baseline;
  gap:4px;
}
.tag{ font-weight:600; flex-shrink:0; }
.content{ flex:1; }
```

`flex:1` 让 content 在剩余空间里自由换行——第二行天然与首字对齐。

---

## 字体 / 颜色 / 间距

| 元素 | 规格 |
|---|---|
| 章节标题 "购买须知" | `Songti SC Bold 44px` 居中 `#3a3a3a` |
| 【XX】tag | `PingFang SC Semibold 24px #3a3a3a` |
| 说明文字 | `PingFang SC Regular 24px #3a3a3a line-height:1.5` |
| 章节标题 → 列表 | gap **48px** |
| 列表项之间 | gap **12px** |
| 外层 notice section padding | left/right `40px` / bottom `84px` |
| `.notice-list` 自身 | 不再额外加左右 padding；避免和外层 section 的 40px 累加成假性 80px |
| 整体宽度 | 790px（满幅）|

---

## Excel 字段映射

线框中**单个 cell** 用 `\n` 分隔多条须知（如悦慕山线框 row 87）：

```
【入住人数】可入住2大，至多加2位儿童(12岁以下)
【加床政策】不可以加床；
【宠物规则】不可携带宠物
【门店联系电话】15281597878
【礼遇使用规则】未使用套餐礼遇不可折现,本套餐不可与其他优惠同时享用,套餐内容仅限在当次入住期间用;
【退改规则】本套餐支持有效期内未预约使用随时退...
```

**解析：**
1. 按 `\n` 分行
2. 每行用正则 `^【([^】]+)】(.*)$` 拆出 tag + content
3. 渲染成 `<div class="item"><span class="tag">【tag】</span><span class="content">{content}</span></div>`

---

## 跨酒店稳定性

不同酒店的须知**项数不同**（4-7 项）、**标签不同**：

| 酒店 | 标签集 |
|---|---|
| 悦慕山 | 入住人数 / 加床政策 / 宠物规则 / 门店联系电话 / 礼遇使用规则 / 退改规则 |
| 坐忘·元所 | 入住人数 / 加床规则 / 宠物规则 / 门店地址及电话 / 退改规则 |
| 丽江山雪畔 | （以线框为准）|

除末尾强制的【退改规则】外，skill 不预设标签清单——其余条目按线框 cell 实际内容渲染。

---

## Codex adapter（manual-hook 等价步骤）

notice 产出后必须手动跑：

```bash
python3 /__HOTEL_POSTER_SUITE__/agent/hooks/poster-module-validator.py notice /absolute/path/to/notice.html
```

validator 会额外卡住这些高频错误：
- `.item` / `.notice-item` 缺 `display:flex`，hanging indent 不稳
- `.content` 缺 `flex:1` 或 `min-width:0`
- `【XX】` tag 缺 `font-weight:600` / `flex-shrink:0` / `white-space:nowrap`
- 仍使用负 `text-indent` 伪装 hanging indent
- `.notice-list` 额外加左右 padding，和外层 40px 叠成假性 80px
- tag 没有使用全角 `【】`，或 tag 内混入正文
- 最后一条不是固定【退改规则】，或固定正文缺失/后面还有其他条目

## Gotchas

- ❌ **"购买须知" section title 换行** → 4 字短标题 44px Songti Bold 不会换行，但若品牌方改名（如「重要购买须知与服务条款」）会超。必须单行 — 按 44→36→30 阶梯缩字号（cite [[feedback-title-no-wrap]]）
- ❌ **【XX】tag 换行**（理论上不会，但若某条 tag 名极长）→ 单条【XX】必须单行，不能折成【入住 / 人数】。【XX】整体保持 `display:inline-block; white-space:nowrap`
- ❌ 用 `text-indent: -Xem` + `padding-left: Xem` 假装 hanging indent → 当 tag 长短不一（【入住人数】vs【礼遇使用规则】）会错位；用 flexbox baseline 才对
- ❌ tag 用普通 weight（400）→ 必须 Semibold（600）
- ❌ 整段统一加粗 → 只【XX】加粗，content 不加粗
- ❌ 把 tag 渲染成黑色，content 渲染成 rgba(0,0,0,0.6) → 全部统一 `#3a3a3a`
- ❌ 章节标题 "购买须知" 用其他字号 → 跟"套餐详情"/"房型介绍"统一 44px Songti Bold（跨模块章节标题约定）
- ❌ tag 加 [] 或 { } → 必须**全角**【】（不是半角 `[]`）

---

## 参考

- `assets/notice-yuemushan.html` — 悦慕山线框完整 demo（待生成）
- 跨模块章节标题约定（44px Songti Bold 居中）—— 见 `hotel-poster-public-area/SKILL.md` 同款
