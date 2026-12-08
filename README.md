# 酒店海报 Skills 套件

供同事复用的 8 个酒店/民宿海报 skills，包含单店完整海报、套餐详情与多店通兑。保留完整模板家族、参考规范、字体/图片、校验脚本及测试源码。

本分发不包含 `touring-hero` 和 `hotel-poster-public-area`。公区使用独立的 zone1/zone2 skills；品牌公区整套入口不可用。原规范中对 Touring 的引用与校验要求仍保留，涉及 Hero/AI 提示词或 Touring 证据的任务须另行安装 `touring-hero`，缺失时应报告依赖不可用，不能跳过检查或宣称该能力已包含。

## 安装（macOS 推荐）

需要 Python 3.10+、Node.js 20+、Git；PDF 解析需要 Poppler。字体规范使用部分 macOS 系统字体，其他系统需另行验证字体效果。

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

安装器默认写入 `~/.agents/skills` 和 `~/.agents/hooks`，先验证文件 SHA-256，遇到已有同名 skill/hook 会停止，避免覆盖本地修改。更新前先备份并移走旧版本，再安装。可以用 `--root /absolute/path` 安装到独立目录；此时 npm 的 prefix 也应改为该目录。

源文件中的 `/__HOTEL_POSTER_SUITE__/agent` 和 `/__HOTEL_POSTER_SUITE__/home` 是安装占位符，会转换为安装目录和当前用户目录。不要直接运行仓库内未安装的模板/脚本。历史示例里的 Downloads 路径仍需换成当前任务输入，安装器不会提供原作者的项目文件。

Codex 若未发现 `~/.agents/skills`，将所需 skill 文件夹链接到 `${CODEX_HOME:-$HOME/.codex}/skills/`；Claude Code 可链接到 `~/.claude/skills/`。已有同名目录时先处理冲突，勿覆盖。重启会话后使用 skill 名称调用。脚本使用的 Python 应为已激活的虚拟环境。

## 包含的 skills

| Skill | 用途 |
|---|---|
| hotel-poster-full-poster | 单店完整海报编排、资产冻结、PNG 交付 |
| hotel-poster-package | 套餐价房、权益、使用规则完整家族 |
| hotel-poster-tongdui | 多店/多目的地通兑 |
| hotel-poster-hero | 真实照片 HTML 首屏 |
| hotel-poster-zone1-narrative | 酒店叙事 |
| hotel-poster-zone2-facilities | 公共设施 |
| hotel-poster-rooms | 房型介绍 |
| hotel-poster-notice | 购买须知 |

## 使用示例

每个 SKILL.md 入口均包含首次使用提醒，要求助手在执行前运行按任务选择的环境预检。缺少环境、字体或素材时，说明具体影响与处理方法；环境检查通过不代表海报成品已验收。该提醒由助手加载并遵循 skill 时执行，不是安装时弹窗。

- “使用 hotel-poster-full-poster，根据我提供的 PDF 和图包制作完整酒店海报，导出 PNG。”
- “使用 hotel-poster-package，按 PDF 原文制作套餐详情，价房、权益、规则使用同一个完整 family。”
- “使用 hotel-poster-tongdui，制作这三家酒店的通兑海报；先冻结 manifest 与 asset plan，再生成。”

请同时提供真实套餐文案/PDF/线框、酒店图片、期望风格和输出格式。AI 生图服务及其账户不随本仓库提供；没有对应工具时，只能完成提示词与校验，不能声称已经生成图。

## 交付规则

项目代理应读取本仓库 `AGENTS.md`，或将其规则加入实际海报项目。必须读取选中的真实 HTML 资产，不能只写 ASSET-SOURCE 注释。单店与通兑分别保留真实规范诊断结果；PNG 使用 `hotel-poster-full-poster/scripts/deliver_poster.cjs`，仅在 `.delivery.json` 的 `deliveryStatus` 为 `ready` 时交付。不可用检查记为 needs-review，不能伪报通过。套餐价房、权益、规则禁止跨家族拼接。

hooks 作为手动调用脚本提供，不会修改 Codex/Claude 全局设置。个人 memory、账号凭证、原始业务 PDF 和 Downloads 项目不包含在仓库；引用这些内容的历史测试需要自行补充 fixture，不能据此声称完整业务回归已通过。

## 素材与许可

本仓库包含模板参考图片、品牌图形和字体；保留原资源中已有的许可文件。不新增覆盖所有第三方素材的开源授权。复用者应遵守各自字体、图片与品牌素材的使用条件。示例酒店内容是模板参考，正式项目以用户提供的资料为准。

`manifest.json` 记录分发源文件哈希；它验证安装前的源文件，安装后的路径替换会改变文本哈希。每次更新模板后需重建 manifest。
