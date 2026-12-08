# 东方 Zone1：双横图与一横三竖

按每店 S1 的实际照片签名选择；不得把新布局当成任意混排豁免。

| 图片签名 | layout token | asset |
|---|---|---|
| 2横、0竖 | `oriental-s1-double-landscape` | `assets/zone1-oriental-s1-double-landscape.html` |
| 1横、3竖 | `oriental-s1-landscape-triple-portrait` | `assets/zone1-oriental-s1-landscape-triple-portrait.html` |

新布局源于用户确认的昆明帕普曼万达 v8。复用原东方外框704×584、中间stack540×584、左右各82px；上横图540×287，下排3竖图各(540−20)/3×287，横纵图缝均10px。竖图使用object-fit:cover居中裁切，不拉伸。英文中心固定于stack的x270/y292，保留Big Caslon/Baskerville、86px起始、48px下限、480px安全宽度、#f2d18b/40%，复制fitS1Words并测量真实文本。示例SKYLINE可按项目语义替换。

两侧两字竖排、线、圆点及正文样式沿用原版；文字必须从来源语义选择，不硬编码万达名称。左右装饰top103、高442、线1×266、点8×8，正文宽540、上距26。连续Zone1 section间距64px由完整海报控制，不写入单个asset外边距。

每店独立选版，plan的selected/eligible_layouts、image_signature、image_group、asset及保护类/选择器/DOM链必须匹配所选分支。其他签名保持不支持；源图片真实性、语义、冻结、PNG交付规则保持原有要求。此登记不使既有海报或旧诊断自动通过。
