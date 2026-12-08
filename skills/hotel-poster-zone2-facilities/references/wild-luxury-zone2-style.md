# 野奢 Zone2 调用

用户已确认并授权登记的组合为 **原生 F1＋S1 图内标题**。登记表：`../assets/wild-luxury/manifest.json`；可调用样式资产：`../assets/wild-luxury/zone2-f1-s1-wild-luxury.html`。

## 复用范围

这是既有 Zone2 F1 的野奢适配，不创建新的 layout。资产的 article 完整保留 `f1-s1-chill-overlay.html` 的 DOM，通过原 `zone2-layouts.css` 复用两列、8px间距、240px高图片框与 S1 图内底部白字/深色渐变。模块标题直接调用 Full Poster 的 `assets/wild-luxury/theme.css`，沿用已确认的中文括号、后层圆环和英文艺术字；画布沿用野奢浅绿背景。

四格、示例名称与四色占位仅是原资产示例，不代表固定数量或真实酒店设施。生产时按 Zone2 既有 facility_item/section_group 语义决定标签、按实际照片与裁剪预算选版；字体仍是原S1的ChillDINGothic及其回退栈，不把未加载字体声称为原字体验证通过。

调用时先按内容选原生 Zone2 layout；F1＋S1 命中本组合后读取其真实HTML和本地依赖。其它 layout 继续按本 skill 的已有资产及标题关系适配，预览确认后再登记，不把本示例固定成所有项目结构。用户明确要求原生 Zone2 layout 的任务，不用跨模块共享布局代替其选型意图。

## 来源和排除

用户明确说明 Figma 没有 Zone2。Figma 3:88 属于 Zone1，不能当作Zone2来源。本轮旧的奶油渐变单图、共享三图搭配自行添加的类别标题均未获登记；不要将这些旧预览当作已确认的野奢样式。当前登记只覆盖上述F1＋S1组合。

## 验证

见 `registration-report.json` 与 `render-report.json`。原生article逐字一致、原布局CSS保持一致；确认稿模块校验通过，710px宽、padding0、模块标题44px、无水平溢出。占位稿无真实照片，不具备照片裁剪验证结论。
