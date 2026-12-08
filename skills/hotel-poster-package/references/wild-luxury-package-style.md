# 野奢套餐

视觉风格标识：`wild-luxury`。统一入口：[野奢单店模块调用](../../hotel-poster-full-poster/references/wild-luxury-style.md)。读取 `../assets/wild-luxury/manifest.json`，区分已验证 family 与制作参考。

当前用户校正已同步到制作参考：header 店名双向居中；房型与价格汉字及数字共基线；规则 key 27px，正文含门店名400字重；标准模块标题改用 Full Poster 的共享野奢 theme.css，圆环在中文下层，Zone1 opener不采用该组件。具体DOM见统一入口“共享模块标题”。

价格数字在共同基线基础上作 `translateY(1px)` 光学校正。卡内两列权益与下方通用权益使用相同左右内边距12.5px和350px列距，使类别与正文分别纵向对齐。所有权益类别汉字统一深绿 `#032c13`；「」按用户最新要求保留原荧光绿 `#8fcb45`，价格和模块标题圆环保留各自强调色。

本风格与东方同属视觉层，先按当前文案选 Package layout。用户已明确允许不同 layout 在实际出海报时再适配；没有现成野奢 family 时继续完成该家族的适配与验证，不强行选已有 H 结构，也不要求提前补齐全部 A–N。

H-STORE-HEADER 已按用户确认登记为完整 family：`assets/wild-luxury/package-H-store-header-wild-luxury.html`。直接读取此文件，连同相对字体资源与 Full Poster 共享 theme.css 复用；authoring-reference 仅保留历史来源。注册验证见 `assets/wild-luxury/registration-report.json`。这里的验证范围为用户确认视觉、角色完整性、资源和路由；旧 H 几何、类别归并及门店加粗诊断继续保留，不标为全部通过。示例文案含其他门店规则，字体有已记录的替代；正式制作时以当前项目文案为准。原始 Figma 的“娱”类别不是以后项目均可绕过类别归并的授权。

价格/房型、权益和规则作为同一完整 family 保存。匹配家族完成后，登记 `assets/layout-registry.json` 与此风格 manifest，再由现有 `registered_family_asset` 路径统一解析。沿用已有来源、冻结、完整家族与交付检查，不另设一套以参考截图替代结构的流程。


## Layout B 用户确认变体

复用 `assets/wild-luxury/package-B-wild-luxury.html` 完整家族，价房、权益、规则不可跨家族拼接。价房表连续无间隙，外圈12px圆角，内部无圆角；header高79px，连续渐变且无分隔描边；数据块之间1px `rgba(52,76,67,.3)` 隔断，整表1.5px `#344c43`外框，填充`#fffbf2`。共享权益独立色框，填充、外框、圆角与价房区相同。使用规则为色框外独立区，透明无框，距上区24px，左内边距12px；key方正俊黑粗27px/35px，正文PingFang SC Regular25px/35px、400字重，深色`#032c13`，无圆点。家族默认宽720px，两列各50%。数量按当前项目内容变化。此登记记录用户确认视觉与完整家族角色，不能将旧Full Poster诊断失败改写为通过。


## Layout A 用户确认变体

完整资产`assets/wild-luxury/package-A-wild-luxury.html`及同名CSS。保留A的多个价格共享同组房型关系、42/58列宽、房型字号适配脚本。类别间距32px、同类别条目12px、类别到正文12px沿用A；用户确认权益左padding24px（替代原40px），右padding40px。类别为自然宽度26px：绿色普惠体SemiBold「」加深色方正俊黑，不强行压成40px或绝对定位。header79px；独立奶油白权益框；规则在框外，左padding12px。原资产示例文案仅供模板演示，实际内容从项目来源替换。引用时同读CSS及相对字体资源，完整family不可跨layout混搭。


## Layout C 用户确认变体

完整家族`assets/wild-luxury/package-C-wild-luxury.html`及同名CSS：保留C左侧多个房型与各自价格、右侧贯通共享权益、卡外规则。卡宽730px、左列295px、header78px；间距沿用C。房型名保留原C三段渐隐手法，换成浅灰绿RGB191/198/200，0%处opacity.85、50%处.5、100%处0，文字#2b4248；不要改成深色渐变或不透明终点。类别使用自然宽度绿色「」与深色26px方正俊黑，不压缩定位。保留右栏内padding32px36px；note改为100%以适配栏宽，规则正文min-width0可换行。全部示例文案替换为当前来源，不能拆成跨家族片段。检查证据见registration-C-report.json，模板渲染验证不等于源PDF内容验证。


## Layout D 用户确认变体

完整家族`assets/wild-luxury/package-D-wild-luxury.html`及同名CSS。保留D原有710px分块、block间距56px、78px房型header与98px价格bar；各block权益在价房卡外，保持原权益双列排列及padding32px24px、间距，不套用B/A权益框。普通与长表头统一WildChill32px，后续更长来源标题须验证可见完整性。墨绿渐变header、奶油白价格bar、绿色价格，类别自然宽26px绿色普惠体「」和深色方正俊黑；卡外规则key27/35、正文25/35常规字重。使用同family完整价房/权益/规则，示例文案由项目来源替换。资源、字体、溢出验证记录见registration-D-report.json。


## Layout E 用户确认变体

完整家族`assets/wild-luxury/package-E-wild-luxury.html`及同名CSS。保留E多tier与双价格列、房型清单、纵向共享权益及渐变填充结构和间距。所有价格数字按用户确认上移1px：transform:translateY(0px)。野奢墨绿header、奶油白主体、绿色价格与绿色「」、深色类别；使用规则key27/35、正文25/35常规字重。示例文案必须替换为项目来源，验证记录见registration-E-report.json。

Layout E 最新确认：权益正文左侧缩进15.86px，使正文起点与26px左括号「的可见左边缘对齐；保持类别标题和绿色括号的位置不变。


## Layout F 用户确认变体

完整家族`assets/wild-luxury/package-F-wild-luxury.html`及同名CSS。保留F的710px卡片、30px卡间距、78pxheader、28px主体内边距以及类别｜房型悬挂对齐。共享权益保留原F左类别右内容关系、48px上间距、18px类别正文间距、6px条目间距；正文22px轻字重，绿色自然宽度「」和26px深色方正俊黑类别。卡外规则保留原间距，key27/35、正文25/35常规字重。价格数字保留原F translateY(1px)，不套用E专属上移修正。示例文案由项目来源替换，资源和渲染记录见registration-F-report.json。


## Layout G 用户确认变体

完整家族 `assets/wild-luxury/package-G-wild-luxury.html` 及同名CSS。710px一体卡，36px/44px内边距；价房、权益、规则同卡。用户确认权益类别位于正文上方，28px/36px；绿色「」+深色俊黑类别，类别margin-left:-.61em补偿字形留白，使「可见左边缘与权益正文、房型及规则起点对齐。条目gap6px、类别正文gap12px、组间20px。规则key27/35，正文25/35常规字重。渲染无溢出，示例文案非销售校验。


## Layout H 单店用户确认变体

完整家族 `assets/wild-luxury/package-H-wild-luxury.html` 及同名CSS。仅登记原H单店分支，区别于H-STORE-HEADER门店标题式；多店分支未适配。保留710px描边卡、79px价格header、89px房型行、24px卡间距；header深色横向渐变、绿色价格数字、乳白卡体。卡外共享权益保持横向类别与正文，组间24px、条目及类别正文间距10px。绿色自然宽度「」与26px深色俊黑类别。卡外规则key27/35、正文25/35。资源及渲染记录见registration-H-report.json；旧日期仅为原模板示例，生成时需替换。


## Layout J 用户确认变体

完整家族 `assets/wild-luxury/package-J-wild-luxury.html` 及同名CSS。保留710px短价格卡、86pxheader、24px卡间距与权益原渐变终点。用户接受类别在正文上方、绿色「可见左边缘与正文和规则左对齐（类别margin-left:-.61em）；26px类别、28px组间距、12px条目间距及40px载体内边距。资源和渲染见registration-J-report.json。


## Layout L 用户确认变体

完整家族 `assets/wild-luxury/package-L-wild-luxury.html` 及同名CSS，保留原房型自适应脚本。710×155px，202/486px列、22px间隙。类别28px/36px，保留原容器起点；正文置于类别下方，padding-left17.08px与绿色「可见边缘对齐，条目10px、组间28px。规则key27/35、正文25/35。验证见registration-L-report.json。


### Package asset 标题归属校正

野奢 package 正式 asset 不含模块级「套餐详情」标题 DOM 或本地 `.section-title` 样式。模块标题由 Full Poster 在组合时统一添加，桌面预览与 authoring-reference 可保留展示外壳标题，但不得随正文登记。登记前必须检查正式 HTML 不存在 `.section-title` / `[data-module-title]`；卡内房型、门店、套餐 header 属于 layout，必须保留。共享 theme.css 仍可供预览底色及主题资源使用，不代表标题由 package 管理。


## Layout M 用户确认变体

完整家族 `assets/wild-luxury/package-M-wild-luxury.html` 及同名CSS。保留712px同卡结构、92px房型header、278px价格列、原权益与卡外规则间距。深色横向渐变header、奶油白卡体、30%透明度隔断线、绿色价格。类别28px，绿色「」与深色俊黑汉字，margin-left:-.61em使括号可见左边缘与正文对齐。规则key27/35、正文25/35。正式asset不含模块标题及本地标题样式，房型header保留；标题由Full Poster添加。验证见registration-M-report.json。


## Layout N 单店包栋用户确认变体

完整家族 `assets/wild-luxury/package-N-wild-luxury.html` 及同名CSS，仅原N单店包栋分支，多店通兑未适配。保留730px卡、370/360px双列、68px表头、原权益和底部规则间距。顶部价格摘要整行38px、ChillDINGothic500字重，价格数字继承标题字体、字重和颜色，不独立着色。卡头32px深色渐变底，类别26px绿色「」加深色俊黑，内部隔断线30%透明度。规则key27/35、正文25/35。无模块标题，Full Poster负责统一标题。验证见registration-N-report.json。


## Layout K 用户确认变体

资产 `assets/wild-luxury/package-K-wild-luxury.html` 及同名CSS。保留730px卡、330px左列、76px表头，以及原门店/地址/房型和权益间距。32px寒蝉表头，连续深色渐变且表头无隔断；奶油白填充。外描边1.5px不透明#344c43（内收outline，保持原列几何），内部1px隔断30%透明度。类别26px自然宽度绿色「」和深色俊黑汉字。原K无规则，记录absent-in-source，不借用其它layout规则。无模块标题，Full Poster统一管理。验证见registration-K-report.json。


## H / N 多店分支用户确认

按同一layout的门店数量读取 manifest.verified_branches 或 layout-registry.styleVariants.wild-luxury.approvedFamilyBranches；不覆盖原单店asset。H多店：`assets/wild-luxury/package-H-multi-store-wild-luxury.html`，保留710px价房卡与原门店/房型分列、卡外共享权益和规则。N多店：`assets/wild-luxury/package-N-multi-store-wild-luxury.html`，保留730px多店左栏与右侧共享权益、底部规则；卡外价格摘要38px/500统一字体颜色。两者完整家族使用同名CSS、1.5px外围描边、30%内部隔断，无模块标题。样例内容含历史日期，实际出图按来源替换。验证分别见registration-H-multi-store-report.json与registration-N-multi-store-report.json。
