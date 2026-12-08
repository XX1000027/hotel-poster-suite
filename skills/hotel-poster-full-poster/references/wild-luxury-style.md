# 度假风格（原野奢）：模块调用

**风格命名（2026-10-28）：** 原「野奢风」正式改称「度假风」；用户说度假风、度假风格、度假套餐时，调用原 `wild-luxury` 风格入口与资产。旧称仍兼容，内部 ID、目录和 CSS 类名保留 `wild-luxury`。这是命名更新，不改变已登记字体、布局或装饰，也不将瑞意宋试稿视为正式字体变更。

**季节命名：** 度假风现分为“度假风·春季”和“度假风·冬季”。原有浅草绿、奶油白、荧光绿版本正式命名为春季，沿用原有资产和默认行为；只说“度假风/度假风格”默认春季。明确说冬季时才加载冬季overlay。内部主风格ID仍为`wild-luxury`，季节键分别为`spring`、`winter`，不复制或改动原布局。

**冬季变体：** 用户要求“度假风冬季版”“冬季度假风”或“雪季度假风”时，保留wild-luxury主风格，读取[度假风·冬季调用](wild-luxury-winter.md)及`assets/wild-luxury/variants/winter/manifest.json`，加载独立主题overlay；普通度假风不自动改为冬季。

野奢是与东方并列的海报视觉风格，标识为 `wild-luxury`，不是某一个 Package layout。用户说“野奢海报”“野奢风格”“野奢套餐”“野奢房型/公区/须知”时，由当前模块技能读取本入口及 `../assets/wild-luxury/manifest.json` 中对应模块来源。完整海报调用各 atomic skill；单模块任务只加载实际所需的模块。

用户意图：需要出野奢风格海报时可以逐模块调用；不同 package layout 到实际使用时再适配。无需为了新增风格预先制作所有 A–N 变体，也无需为每次缺少变体重复询问是否允许适配。

## 来源与状态

视觉来源：[野奢度假模版](https://www.figma.com/design/WZK9K1obCTXOFz8b5nHnVJ?node-id=3-2)。本地来源快照见 manifest。`reference-ready` 表示风格来源可调用，不表示已经存在通过所有检查的 HTML 家族。套餐 H-STORE-HEADER、B 已按用户确认登记为完整野奢 family，见 Package manifest；其 authoring-reference 保留历史来源。示例门店、价格、日期、权益均用当前项目来源替换。

## 按模块调用

| 模块 | 原子技能 | Figma 来源 | 使用方式 |
|---|---|---|---|
| 套餐 | hotel-poster-package | 3:3 | 先按价房/权益/规则关系选 layout，再查同 layout 的野奢完整 family；参考当前 H-STORE-HEADER 的视觉语言，按需适配新 family |
| 酒店叙事 Zone1 | hotel-poster-zone1-narrative | 3:78（酒店 opener、单横图、正文） | 已登记[Zone1主题](../../hotel-poster-zone1-narrative/references/wild-luxury-zone1-style.md)：逐section选现有layout；S1独立正文＋艺术字/底板；double-stack已确认，后续不固定 |
| 公区设施 Zone2 | hotel-poster-zone2-facilities | 无；用户确认 Figma 未添加 Zone2，3:88 属于 Zone1 | 已登记[原生 F1＋S1 野奢适配](../../hotel-poster-zone2-facilities/references/wild-luxury-zone2-style.md)，保留原图片/标题关系并复用统一模块标题；其它组合按需预览 |
| 房型 | hotel-poster-rooms | 3:112；首卡 3:117 | 已登记[野奢房型主题](../../hotel-poster-rooms/references/wild-luxury-rooms-style.md)：沿用 single/pair/main-plus-pair，710×76墨绿渐变Header、白色房型名及规格，保留Rooms标准图片尺寸与间距 |
| 购买须知 | hotel-poster-notice | 3:141 | 沿用悬挂缩进结构，深绿 PingFang 标签/正文；标签加粗，正文常规 |
| Hero | hotel-poster-hero + touring-hero | 参考文件未提供 Hero | 按 Hero 自身布局路由与用户政策执行，风格协调不代表已有野奢专用 Hero 模板 |

完整公区任务由 hotel-poster-public-area 协调 Zone1/Zone2，读取 3:65 的整体来源。野奢目前范围为单店；通兑扩展另按通兑结构适配，不把本单店示例认定为通兑模板。

## 视觉角色参考

### 共享模块标题（当前实现）

与东方的 `oriental-theme.css` 一样，由 Full Poster 提供唯一主题组件 `../assets/wild-luxury/theme.css`，套餐、公区标准标题、房型、须知复用同一 DOM 与样式；Zone1 的 opener 保持独立，不添加该标记。没有标题的 layout 不因此增加标题。加载在原子模块样式之后；复制到项目时同步复制 CSS 相对引用的 fonts。

```html
<main class="poster" data-style-variant="wild-luxury">
  <header class="section-title" data-module-title="package">
    <h2><i class="wild-title-accent" aria-hidden="true"></i><span class="wild-title-copy">套餐详情</span></h2>
    <div class="section-title__en">Package Introduction</div>
  </header>
</main>
```

替换模块标识与标题文案即可复用，方括号由 CSS 输出。圆环按Figma居中描边换算：可见外径24.5px、描边7px、opacity .4；定位h2右侧-1.875px、顶部.25px。圆环 `z-index:0`，中文文案 `z-index:1`，处于同一隔离层；圆环始终在文字下一层。装饰相对标题定位，不按790px画布写死横坐标。标题的英文字体与中文字体当前沿用已记录的本机版本；这不代表原Figma字体已完整取得。

### 当前套餐校正

根据用户逐项批注：店名在79px header 内水平、垂直居中；房型汉字与右侧价格汉字使用共同基线，价格数字与汉字也以基线对齐。两侧汉字统一 PingFang SC 26px/36px，数字 DIN Alternate 40px。规则 key 从25px改为27px，规则正文及其中门店名全部400字重，不加粗。门店语义标记仍保留。这是野奢当前样式的用户明确覆盖，不改变东方或通用 family 的门店加粗规则；旧诊断仍如实记录。

以下是 Figma 的角色取值，不是对所有 layout 的几何覆盖：画布宽790；常用内容宽710；浅草绿背景 `#eaf1e6`，局部 `#e5efdf`；主体文字 `#344c43`；标题/须知深绿 `#133a20`；价格和装饰荧光绿 `#8fcb45`；卡片奶油白 `#fffbf2`；header 为 `#2b4248` 到同色65%透明的横向渐变。以可读性及当前来源照片协调主题时，保留明暗层级。

标准标题来源为 Fliggy Fonts Medium 44px，英文 Bickham Script Pro Semibold 40px、40%透明；中文方括号及右上浅绿圆环形成装饰。标题归 Full Poster；Package content core 不自行增加标题。现有通用/东方宋体标题与橙色色块不是野奢来源，不应未经适配直接套用。项目冻结时逐属性记录来源差异，保留现有校验真实诊断。

套餐店名使用 ChillDINGothic Medium 30px；价数字 DIN Alternate Bold 40px；晚数/单位27px；房型 PingFang SC 26px；权益正文 Alibaba PuHuiTi 3.0 Light 22px；类别26px、绿括号与深绿汉字分色；规则正文 PingFang SC 25px、规则 key 方正俊黑。房型 header 来源为方正俊黑32px + PingFang26px；须知24px/36px PingFang，标签600、正文400。字体缺失应记录替代，首稿本机2.0普惠体与Fliggy Bold不能标成原字体。

## Package 按需适配与沉淀

1. 使用现有 Package 路由从当前源文案选 layout；野奢不强制选择 H-STORE-HEADER。
2. 查询 `package_route_model.registered_family_asset(layout, 'wild-luxury')`。存在完整 family 时读取它；未注册时进入本次适配工作，不回退默认风格或停止在要求用户再次授权。
3. 打开准确的基础 layout HTML 与野奢来源。保留该 layout 的价房绑定、权益作用范围和规则关系，在同一新 family 内适配字体、色彩、header、类别装饰。不同 layout 的权益结构随其家族，不从本 H 参考抽走权益拼接。
4. 把新 family 写到 `hotel-poster-package/assets/wild-luxury/`，验证来源、结构与浏览器效果，记录检查结果。完成后将文件登记到 layout-registry 的 `styleVariants.wild-luxury.approvedFamilyAssets` 以及野奢 manifest 的 `verified_variants`。未验证的首稿仍放 authoring_references。
5. 在项目计划中记录 `preflight.poster_style.id` / `preflight.package_style.id` 为 `wild-luxury`，保存实际 asset 和必要属性覆盖后按原流程冻结。HTML 全局属性由 poster 根管理，package 只声明 `data-package-style`。

其他模块首次落地同样保存实际使用的 asset/overlay 和对应验证证据，逐步登记；当前文件只提供来源与调用路径，不冒充已完成每一种图量与 layout 的适配。现有诊断不改写为 passed；PNG 仍按 Full Poster 的 deliver_poster.cjs 执行。


## 已同步的公共规范

整张poster背景统一复用theme.css的`--wild-poster-background`：Figma3:2原始纵向渐变，17.662221%浅绿→23.796344%较深绿→100%浅绿。按整张poster高度分布，不在模块内重复渐变。Zone1文段装饰opacity=.4，Style5嵌在首行右上文字后面。购买须知读取`../../hotel-poster-notice/assets/wild-luxury/manifest.json`：完整悬挂缩进资产、24/36 PingFang，标签600正文400，深绿#133a20，标题使用共享组件。

Hero维持现有布局路由与用户政策，当前不声称存在已确认的专用野奢Hero。Zone2仅F1+s1-chill已确认；其他layout由原子技能选准确资产后适配与检查，不能自创布局或标成已验证。全部已登记模块的状态以manifest为准，完整海报诊断与交付检查照常运行，不能把局部视觉确认当作全部诊断通过。


### Package asset 标题归属校正

野奢 package 正式 asset 不含模块级「套餐详情」标题 DOM 或本地 `.section-title` 样式。模块标题由 Full Poster 在组合时统一添加，桌面预览与 authoring-reference 可保留展示外壳标题，但不得随正文登记。登记前必须检查正式 HTML 不存在 `.section-title` / `[data-module-title]`；卡内房型、门店、套餐 header 属于 layout，必须保留。共享 theme.css 仍可供预览底色及主题资源使用，不代表标题由 package 管理。


### 通兑调用

通兑已接入wild-luxury独立visual_theme合同与真实样式校验，按hotel-poster-tongdui的内容模型填写并冻结。共享theme、Zone1、Rooms、Notice复用本规范；Package按同family分支选用，模块标题由Full Poster管理。回归见hotel-poster-tongdui/tests/test_wild_luxury_theme.py；主题回归不是某张生产海报整体验收，项目仍需来源、manifest和组合校验。


2026-10-30：度假风Zone1 S1艺术字已更新为 **Leisure Retreat**，来源为用户确认SVG轮廓与渐变。调用 `../../hotel-poster-zone1-narrative/assets/wild-luxury/leisure-retreat.svg`；几何与S1锚定按Zone1规范。旧Wild Retreat与Relax & Unwind不再作为当前装饰。
