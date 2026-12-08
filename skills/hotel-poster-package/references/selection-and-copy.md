# 套餐分组、选版与括号

**权益整体展示（PACKAGE-BENEFIT-OWNERSHIP-021）**：以来源版面为准。原本位于共同权益区域的门店专属、房型专属或带晚数条件的条目，继续在同一个完整权益区域展示，保留原文的门店名称及适用条件；不得仅因出现“专属”、门店名或晚数差异，拆进单店卡、价格列或单独权益块。只有来源在单个SKU内部已明确单列权益时，才按该SKU独立承载。内容中的适用限制不等于版面需要拆分；选版必须先保持来源权益整体性。


## 先整体选版，再分组呈现（2026-11-05用户确认）

先通读全部SKU，列清价房绑定、共享/专属/明确无权益以及规则作用范围，再比较能完整承载整段的已登记family。优先用一个兼容family重复正式行、卡或区块；权益不同不等于需要不同layout。不要逐组独立选版后直接拼接。保留全部兼容候选比较，不把C升级为全局默认。

同一family无法准确表达关系、实际容量不足或用户明确要求分版时，才采用多family并记录原因；“这一组较短”不足以单独决定换版。各组仍使用同源完整family，不跨家族借权益或规则。

规则完整原文、适用条件和作用范围一致时，在同一family支持的载体集中展示一次并绑定适用SKU；不同条件分别保留。专属权益不随公共规则合并扩大范围。青岩的690/790有餐饮、1110三晚无餐饮，不应仅据有无权益分别选C和J再重复公共规则；同源结构分区展示时，共享权益列只覆盖实际有权益的档位。

沿用现有来源合同、候选路由、资产冻结及预览，不新增门禁。

已有 B 的多行价房表可按价格档重复房型；来源中的“2晚套餐专享”等短条件，可在同源权益正文保留并强调，同时用既有 `data-price-refs` 绑定相应价格。出现短条件不自动要求新增 layout，也不把专享项扩大为共同权益；仍比较已登记完整 family 的实际容量。推荐排序保留原样，B 只是兼容候选，并非默认首选。

PACKAGE-GROUP-CANDIDATES-039：package_groups 记录真实价房绑定，不需要人为补“基础/升级”类别名。grouping.dimension=none 不代表没有套餐组；房型名称中的丨/|不是类别证据。同组多价且权益、规则均共享或明确无时，F也是兼容候选。A仍可默认推荐，推荐顺序不等于唯一合法模板。保留既有用户确认布局时记录原始授权来源，不伪造当前轮原话；显式当前选版使用selection_override，仍验证兼容关系。

选型比较必须包含全部兼容候选。D把房型名放在单行header：多房型长清单必须按实际字体和可用宽度预检，容不下则换候选，不能强行扩成多行标题。F把清单放body，多价格在header；三个价格须检查实际宽度与组间距。F的房型清单先同行、按完整名称边界自然分行，不逐名强制独占行；行数由实际文字宽度决定，不按房型数量固定。完整名称不拆开与每名独占一行是不同规则，后者只在对应family明确要求时使用。容量提示不是渲染通过证明。

PACKAGE-ASCII-PARENS-038：生成前对**有效套餐业务文案**调用scripts/package_copy_checks.py的normalize_business_text，将全角圆括号转成半角()；保留括号内文字、【】等其他符号。不要修改原始证据、文件名、URL、HTML/CSS/JS字符串或Hero装饰。不要在模板拼接时再写回全角圆括号。完整海报与独立Package统一由validate_package_html.py检查有data-package-role/group标记的HTML正文（支持字符实体），脚本、样式、模板与显式隐藏节点排除。CSS隐藏、运行时新增文案仍需浏览器复核，不把静态检查冒充computed visibility检查。

回归：tests/test_manyuan_selection_copy.py。更改后同时运行现有route/demo测试。历史asset示例若仍有全角业务括号应报错并在适配时规范化，不能为消除失败而把来源全文批量改写。

## PACKAGE-BENEFIT-SCOPE-040 · 先确定权益归属，再生成价格卡

价格档数量不决定权益区数量。`source_facts_v2.benefits.scope=shared_all` 时，多档价房后统一展示一次完整同源family权益；差异加价规则在规则区按原价档标明，不因加价不同复制共同权益。专属权益按来源binding保留在对应组，mixed为共同项一次加专属项分别绑定，不把相同文字自动当作共同权益。

E 保留原 tiers + tier-benefits-module 完整结构，多档tiers和共享footer可同属一个 `data-package-group`，价格档使用 `data-sku-id` 区分；不要为满足每个group都有权益而把每档误声明成独立完整family。权益布局保持tag上、items下，不混入其他family。渐变可按用户要求覆盖权益与规则，记录属性覆盖。

`validate_package_html.py` 自动读取项目旁的asset-plan中来源事实，通过 `package_benefit_scope.py` 核对共同项展示次数、专属项所属组；专属容器使用data-package-group-refs / data-price-refs / data-room-group-refs声明实际来源绑定。混合共同项用data-benefit-scope=shared_all。此检查不替代PDF证据核验；无来源计划的独立asset只执行既有结构检查，不能宣称完成归属核验。

## Package E 已确认表现 · PACKAGE-E-CONFIRMED-044

通用E默认沿用慢可可确认稿：店名PingFang SC 600、26px/1.4、居中，括号后缀从左括号前另起一行，括号组不拆行；复制资产时保留package-e-name-break.js或在生成DOM时等效处理，多店之间原有换行保留。Header保留78px高度、圆角卡片及双价列，渐变为左深右浅（to left，浅色0%、深色100%），价格字号及配色角色不变。颜色继续映射当前海报主题，不强制使用慢可可蓝灰。

渐变由完整tier-benefits-module承载，覆盖权益和规则：0–72%维持同一浅色，72–100%淡出至透明；benefits和tier-rules自身透明。整块margin:32px 40px 0、width:710px，内部左右padding:24px，规则padding-bottom:0；完整渐变容器tier-benefits-module只保留一次padding-bottom:32px，不重复叠加子块margin或旧80px尾距。下一模块的100px入口由Full Poster承担。此为用户确认的新默认，替代旧版“仅benefits承载渐变”的E规则；其它family和东方E不受影响。
