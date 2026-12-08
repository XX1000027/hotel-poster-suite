# Layout N 内容适配

本页适用于通用 N 与完整东方 N，不改变其他 layout 的标题换行方式。复用资产的完整 CSS，S1 则保留其完整 script；只复制 DOM 不足以保留自适应。

## PACKAGE-N-FLOW-041

卡外价格摘要不是强制单行标题。“价格档组”和来源适用范围 `.summary` 分成两个 flex item；放得下同行，放不下适用范围整组进入下一行。每档价格为独立 nowrap span，价格组自身过宽时在档与档之间换行。适用范围超过整行宽度才自然折行，不能用 nowrap、固定高度、裁切或持续缩字兜底。价格标题高度自适应，至卡片保持24px。通用字体保持 Fliggy 900，东方保持宋体700与 heading 色；不改内部header、门店名与房型的字体角色。

权益作为一个组在右列可用内容高度内垂直居中，组内左对齐。来源每项权益独立一个子块，长项目自然续行，不用分号合并多个来源项。同类别可共用tag，不跨SKU合并权益。

## PACKAGE-N-RULE-SCOPE-042

规则合并与权益是否相同是两件事。同一package group内，来源逐SKU规则的key、完整value及适用条件都相同时，复用同源 `.pkg-dense-rules` 在适用SKU之后集中展示一次；用 `data-sku-refs` 列出适用SKU，SKU可用 `aria-describedby` 关联唯一规则ID。不同条件不因正文相同就合并。

全部相同用一个公共规则区；部分相同只提取公共行，差异行仍绑定对应SKU。规则区仍在同一个package group内，不引用standalone资产。用 `.pkg-dense-rules--shared` 保留24px卡外间距。没有来源店名不添加店名；有店名沿用现有强调规范。

`scripts/package_rule_merge.py` 提供精确合并与覆盖对账，输入必须来自已核实的来源，不从最终HTML反推来源。每行 `condition` 是来源确定的适用条件，无附加条件填空字符串；未确定则先核实，不传空字符串假装已知。`validate_rule_coverage` 比较渲染模型与来源模型，拒绝重复、漏项和扩大作用域；它不替代最终DOM检查。

渲染后运行 `node scripts/validate_n_s1.cjs /absolute/index.html`（需Playwright）；检查实际标题边界、价格原子、标题到卡片距离、权益中心与逐项排列。来源项数/原文另由内容合同检查，不按分号猜测条目。回归：`tests/test_n_flow.cjs`、`tests/test_rule_merge.py`。本诊断不替代PNG交付入口。
