# 野奢房型介绍

入口 `../assets/wild-luxury/manifest.json`；参考资产 `rooms-reference.html`；主题 `rooms-wild-luxury.css`。按用户要求登记，已完成结构/渲染检查；本次新预览尚未获得用户逐项视觉确认。

继续使用标准 Rooms 的图数路由和 DOM，不创建新 layout：1张single、2张pair、3张main-plus-pair，stack仅在用户明确要求重点展示/上下排时按standard路由使用。本次渲染检查覆盖前三种，未声称stack已视觉验证。

正式组合从`.rooms`开始。示例页面的大标题归Full Poster的野奢共享theme，不复制进Rooms内容根。模板的示例名称、规格和重复照片仅展示槽位；生产时按实际房型内容与图包完整替换。

Figma3:118提供710×76墨绿渐变Header，#2b4248渐变到65%alpha，白字、左右padding20。房型名字号默认32px，实测按32/30/28/26适配；当前本机FZJunHJW_Zhun替代源FZJunHeiS-M-GB，不能宣称原字体完全一致。meta保留Rooms标准22px（Figma为26px），与名称同白色。保留标准图片尺寸710×400、双图349×223、图片gap12、Header→图片20、房型间60以及居底裁切，未照搬Figma的16px图片间距和454.566px主图高度。

加载顺序：canonical Rooms基底/图片几何 → `rooms-wild-luxury.css`主题覆盖 → 单卡名称适配。Header和图片左边都在40px，宽710；不要叠加东方Header或新增第二套Header DOM。其它长规格结构继续按Rooms已有可选组件处理，遇到实际内容后适配，不把本例视为全部长文案已验证。

证据见manifest的registration-report和render-report。登记没有修改标准与东方asset，也不改变其选型规则。
