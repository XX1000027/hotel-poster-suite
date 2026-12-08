# 度假风 Zone1（原野奢）：已确认主题

入口：`../assets/wild-luxury/manifest.json`。这是叙事模块的主题装饰与确认稿，不是固定的两段模板，也不创建新的照片 layout。

## 选版与组合

沿用 Full Poster → Zone1 的逐 section 路由，读取当前项目内容与图片，再从共享 registry/canonical routing 选择真实资产。S1 按用户确认只选择正文独立于图片区的版式，不使用 Style5、Overlap 等内嵌正文关系。这个限制仅限野奢 S1；S2 及后续仍可用原有嵌入式版式。不要把图片随意拉成纵排、发明 token 来冒充已有 layout。

已确认组合：S1 `double-stack`（两张710×360横图，gap12，独立正文）；S2 `style5-1p1l-embedded-copy`。它们是已验证例子，不限制以后 section 数量或固定组合。其它候选仍按原规则、来源照片及本次 S1 正文位置要求判断，实际适配后再留存。

## 调用

1. 读取选中的原始 canonical HTML/CSS，保留图片骨架；确认稿 `../assets/wild-luxury/approved-reference/index.html` 可查看完整装饰 DOM。酒店名、地址、正文和照片都用项目来源替换，不复制示例文案。
2. poster 声明 `data-style-variant="wild-luxury"`，Zone1 的 `.public-section` 声明 `data-zone1-style="wild-luxury"`。原子 CSS 之后加载 `zone1-theme.css`，并复制它相对引用的字体资源。
3. `.gongqu` 内保留独立 opener 和 `.wild-word` 装饰图，首个叙事 section 用 `.wild-card` 包裹所选图片骨架及独立 `.sec-center` 正文。S2+ 用 `.wild-secondary`；具体骨架仍来自原 canonical asset。opener 不使用标准模块标题。
4. S1 固定「艺术字＋奶油底板」组合。S1色块总宽710（含左右padding24），图片骨架等比缩至662宽、底部padding40；艺术字在文字层下方，艺术字底部进入S1顶部4.266602px；按下方2026-10-30登记的SVG定位。长酒店名换行时更新 `--wild-s1-top` 为当前S1顶部相对 `.gongqu` 的坐标，保持重叠量。
5. 图片→独立正文26px，section间64px；opener酒店名→地址16px，地址→S1 48px。独立正文当前600宽、PingFang HK/SC400 26px/41.858px；嵌入正文保留其选中原子的几何和字号，此次Style5为24px/1.6。颜色#344c43。正文装饰圆环为31.5px、border7px #8fcb45、opacity .65，位于正文首字左上后层。

Style 5 类内嵌正文（含上横图＋Style 5组合）统一在文段右上角使用圆环，位于文字后层；外径31.85、描边9.1、opacity .4。

## 证据与边界

用户已确认当前组合并授权登记。manifest列出确认稿、theme及registration-report。渲染记录显示图片加载、无溢出、26px和64px间距符合确认稿。通用模块校验器仍对野奢独立正文26px报字体差异，状态保留failed；不表示全部诊断通过，不改动通用/东方规则。艺术字已替换为原始轮廓SVG，不再使用带浅绿底的旧PNG。完整海报仍按项目来源冻结asset-plan并保留主题属性覆盖；PNG交付沿用Full Poster交付工具。


最新确认覆盖：全部文段圆环 opacity=.4；Style5 圆环在首行右上文字下层，right:18px、top:9px，不能悬浮到文段框外。S1总宽710px包含底板padding。当前几何在云渡确认稿验证；其他文案需按首行字形检查重叠位置，不改变已有layout。


## 2026-10-30 用户确认：Leisure Retreat

S1装饰英文正式使用 **Leisure Retreat**。直接调用 `../assets/wild-luxury/leisure-retreat.svg`，这是从用户提供的完整SVG提取的原始路径与渐变；不以系统字体、Bickham近似字形或textLength拉伸重建。透明背景，原始双层use填充与渐变坐标保持不变。旧Wild Retreat PNG仅保留作历史资料；Relax & Unwind试稿未登记。

790px画布中艺术字左边50.550125px、宽695.647644px、高71.531601px；底边进入S1奶油底板4.266602px。原SVG艺术字y=80.735001，底板y=148；动态排版按底板定位，不机械固定top。当前HTML参考的S1顶部默认156px，以CSS变量 `--wild-s1-top` 适配换行。

完整用户参考归档在 `approved-reference/leisure-retreat-source.svg`，含718px底板与670px单图的原始样例。此次登记替换的是装饰资产；已有按内容选版机制继续使用，完整参考不可作为整张固定图片替代可编辑模块，也不把样例照片、文案或单图数量推广为所有S1要求。
