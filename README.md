# 酒店完整海报 Skills

用于根据套餐文案和酒店图包制作完整酒店／民宿海报，分为 **单店** 和 **通兑** 两种情况。

## 两种制作场景

| 场景 | 适用需求 | 执行入口 |
|---|---|---|
| 单店完整海报 | 介绍一家酒店或民宿，展示套餐、公区、房型和购买须知 | `hotel-poster-full-poster` |
| 通兑完整海报 | 一张海报展示多家门店、共享套餐及各店介绍和房型 | `hotel-poster-tongdui`，复用完整海报的规范和模块 |

通兑是完整海报的编排变体：按套餐与门店关系调整内容分组、顺序和归属。两种场景共用底层模板与交付工具，具体选版由助手根据资料完成。

## 怎么使用

安装后，把套餐资料和图片交给助手，说明要做单店还是通兑即可，不需要自己逐个选择模块。

**单店示例**

> 用完整海报 skills，为这家民宿制作单店完整海报。套餐文案见 PDF，照片见图包，使用现代风格，最终导出 PNG。

**通兑示例**

> 用完整海报 skills，为这三家酒店制作通兑完整海报。套餐、适用门店及规则见 PDF，各店照片已分文件夹，最终导出 PNG。

请提供：
- 套餐 PDF、Excel 线框或确认过的文案，包括价格、房型、权益、使用日期和加价规则。
- 酒店图包；通兑按门店分文件夹，标明图片归属。
- 想要的风格，例如现代、东方或度假风，以及输出格式。
- 已有海报的修改任务，提供原 HTML、相关素材和具体修改要求。

缺少信息时，助手应指出具体缺项，不自行补造套餐内容。

## 安装

建议使用 macOS。需要 Git、Python 3.10+、Node.js 20+；PDF 解析使用 Poppler，图片渲染使用 Playwright Chromium。

```bash
git clone https://github.com/XX1000027/hotel-poster-suite.git
cd hotel-poster-suite
python3 install.py --check
python3 install.py
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm install --prefix "$HOME/.agents" playwright
"$HOME/.agents/node_modules/.bin/playwright" install chromium
brew install poppler
```

默认安装到 `~/.agents/skills` 和 `~/.agents/hooks`，并替换分发文件中的路径占位符。请使用安装后的 skills，不要直接运行仓库内未转换路径的模板。

安装器不会覆盖已有同名 skill 或 hook。更新时先在仓库执行 `git pull`，备份并移走旧版本后重新安装。也可用 `python3 install.py --root /absolute/path` 安装到独立目录，此时 npm 的安装位置也须改为该目录。

如果助手没有发现已安装的 skills：
- Codex：将 skill 文件夹链接到 `${CODEX_HOME:-$HOME/.codex}/skills/`。
- Claude Code：将 skill 文件夹链接到 `~/.claude/skills/`。

链接前处理已有同名目录，勿覆盖本地修改；然后重启会话。运行脚本时保持 Python 虚拟环境已激活。

## 使用前提醒与交付

助手首次加载本套件时，会按 SKILL.md 的要求说明当前验证范围，并检查本次任务所需环境和文件。缺少字体、素材或运行依赖时，应说明影响和处理方法，暂停受影响的步骤。

目前已完成安装和部分脚本验证，尚未完成真实业务资料的端到端出图验收。非 macOS 平台的字体与排版仍需验证。环境检查通过不等于成品验收通过；每次任务仍执行对应内容、视觉及交付检查。具体记录见 [VALIDATION.md](VALIDATION.md)。

单店与通兑分别执行各自的资产冻结和规范诊断，保留真实结果。PNG 共用 `deliver_poster.cjs`，以本次 `.delivery.json` 中的 `deliveryStatus=ready` 确认可交付。不可用或未执行的检查如实标注，不伪报通过。项目规则见 [AGENTS.md](AGENTS.md)。

## 内部模块（供维护者参考）

本套件包含 2 个编排入口和 6 个共用模块。它们共同完成上述两种完整海报流程；仅修改某一段时，也可调用对应模块。

| 类型 | Skill | 职责 |
|---|---|---|
| 编排入口 | `hotel-poster-full-poster` | 单店完整海报及共用编排、资产与交付规范 |
| 编排入口 | `hotel-poster-tongdui` | 通兑完整海报的套餐与门店组织 |
| 共用模块 | `hotel-poster-hero` | 真实照片 HTML 首屏 |
| 共用模块 | `hotel-poster-package` | 套餐价格、房型、权益与规则 |
| 共用模块 | `hotel-poster-zone1-narrative` | 酒店介绍与环境叙事 |
| 共用模块 | `hotel-poster-zone2-facilities` | 公共设施介绍 |
| 共用模块 | `hotel-poster-rooms` | 房型介绍 |
| 共用模块 | `hotel-poster-notice` | 购买须知 |

套餐价房、权益和规则须来自同一完整模板家族，不跨家族拼接。模板、脚本和参考规范随套件提供；个人账号、原始业务资料及历史项目文件不包含在内。

## 维护与素材说明

`manifest.json` 记录分发文件的 SHA-256，安装前验证源文件完整性；安装时替换路径会改变文本哈希。更新 skills 后须同步更新清单。hooks 为配套脚本，不会自动修改助手的全局配置。

模板参考图片、品牌图形和字体保留各自已有许可文件，本仓库不为第三方素材另授开源许可。正式海报使用实际项目资料，并遵守相应素材的使用条件。
