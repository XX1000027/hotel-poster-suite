# 度假风·冬季

度假风分为春季与冬季；原有度假风为默认春季版。本文件是度假风 `wild-luxury` 的冬季变体，内部变体键为 `winter`。用户说“度假风冬季版”“冬季度假风”或“雪季度假风”时，加载 `assets/wild-luxury/variants/winter/manifest.json`。

## 调用

保留各模块选中的完整度假风资产和原有字体、DOM、图片几何、间距及信息归属。最后加载 `assets/wild-luxury/variants/winter/theme.css`，在海报根节点使用：

```html
<main class="poster" data-style-variant="wild-luxury" data-season="winter">
```

计划仍使用 `preflight.poster_style.id: wild-luxury`，额外记录 `season: winter`、变体manifest与overlay的绝对路径；不要创建不被路由识别的新主风格ID。将主题文件作为额外来源冻结，遵循既有制作与交付流程。

本变体采用雪白/冰蓝底、深蓝灰正文与标题、冰蓝价格/圆环、白色卡片、深蓝灰渐变Header。Hero Layout08价格使用香槟金，亮点使用深蓝灰，底部透明渐隐到雪白。字体及文字层级沿用度假风和所选Hero资产。

## Hero与图片

Layout08的冬季色与渐变已随overlay提供，但标题行数、照片缩放、取景位置继续按布局规范逐图确定。那拉提的20%放大及照片坐标不写入复用CSS；不得把特定建筑取景套给其他酒店。渐变停靠点可按实际主体调整，检查建筑完整、中英文可读和底部接缝。其他Hero布局只协调颜色，按自身资产适配，不自动继承08的渐变。

优先使用真实冬季照片。选择本变体不代表授权AI修改酒店照片；用户明确要求季节转换时才生成，保留原图、编辑来源和说明。不得把AI季节转换图写成冬季实拍。

## 已确认范围

用户确认的那拉提项目包含Layout08、完整Package D家族、Zone1 single/double-stack、Zone2 single-full/F5-tall、Rooms main-plus-pair与度假风Notice。完整效果参考见manifest中的PNG。其他套餐家族和图片组合仍按各自完整资产适配并复核，不能仅因同属度假风就宣称已验证。

本变体只保存主题与调用方式，不把那拉提的酒店名称、价格、权益、图片、房型数量或选图删图决定作为默认内容。
