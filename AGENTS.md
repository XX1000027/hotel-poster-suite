# 酒店海报制作与交付

- 本分发按用户要求不包含 touring-hero 与 hotel-poster-public-area。公区可用 zone1/zone2 原子 skills；不要调用未安装的品牌公区整套入口。涉及下述 Touring/Hero 门禁时，必须明确提示另行安装依赖，不得把缺失当作通过或删除原门禁。

- 完整酒店/民宿海报加载 hotel-poster-full-poster 及其路由的原子模块 skills；读取精确选中的 assets/*.html，ASSET-SOURCE 注释不能替代真实资产。
- 写 HTML 前创建 asset-plan.json，并用 hotel-poster-full-poster/scripts/poster_asset_harness.py freeze --plan /absolute/project/asset-plan.json 冻结。
- 通兑还须加载 hotel-poster-tongdui，建立 tongdui-manifest.json v1.1，与 asset plan 一起在 HTML 前冻结。按对应入口运行单店/通兑规范诊断，保留失败，不把诊断当作 PNG 导出门禁。
- 请求 PNG 时运行 hotel-poster-full-poster/scripts/deliver_poster.cjs，传绝对 HTML、新 PNG 与 plan 路径；deliveryStatus=ready 才可交付。具体质量失败应修复或报告，不可用检查记 needs-review，不能假称通过，也不要求用户豁免全部诊断。
- 用户要求跳过 assets 时拒绝该工作流并展示 harness 失败。颜色可映射主题；DOM、几何、字体、间距、信息关系受保护，变更须记录属性级授权与理由。
- 每个 package_group 的价房、权益、规则必须来自同一个完整 package family，禁止 standalone shared-benefits 或跨家族借用。
- 每个酒店 Hero/首屏/AI 头图/提示词任务都加载 touring-hero，提示词、合同、校验报告写入磁盘并运行 validate_hero_prompt.py；不得交付仅内联或未通过的提示词。
- Touring/AI 提示词默认禁止地址、位置文字及图标、logo、topbar。仅用户明确要求参照 Hero 风格生成位置文字，且合同同时声明 allow_location_overlay:true、forbid_location_overlays:false、非空精确 location_text、location_character_sequence、数值 location_position_percent 时例外。提示词逐字锁定位置，禁止变体和额外位置文字；仍禁止位置图标、logo、topbar。单句亮点放标题与价格之间，只有多项亮点组可放底部。
- HTML Hero topbar 复用 hotel-poster-hero/assets/hero-topbar-pig-logo.html；地址固定 PingFang SC Regular 28px/1、不透明 #fff、opacity:1、无 text-shadow/filter，在 asset plan 中锁定，不随主题改。
- 本仓库 skills 先通过 install.py 安装后再使用；仓库中的路径占位符不能直接用于项目。
