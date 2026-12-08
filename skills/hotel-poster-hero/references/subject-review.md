# 建筑主体复用检查 · HERO-SUBJECT-REVIEW-018

所有 Layout、变体、未来新布局及用户明确复刻的历史布局共用此流程。Reference 约束字体、阴影、装饰、组内关系、信息层级与大致区域；示例的绝对坐标不是新照片的建筑边界。先检查，再选版或适配。不能把原图比例接近画布当作主体检查完成。

## 复用前

1. 实际打开本次原图及准确 reference。标出每片主要建筑、屋顶、立面、泳池和其他重要主体；建筑群不能只标中央一栋。边界可用原图百分比矩形或补充轮廓说明，不把留白比例写成所有照片固定值。
2. 对 Logo、标题、价格、地点、每组亮点和装饰分别判断主体关系、局部明暗和 reference 样式。不存在的元素明确写不适用。Layout02允许ref式大字与建筑叠合，检查可读性、建筑辨识度与合理留白，不因相交直接失败；其他Layout标题实际笔画不得压屋顶；建筑与泳池保持连续展示；亮点不要落在关键屋顶、灯光或高纹理区。阴影不能代替主体避让。
3. 记录等比缩放、图片承载框与最终画布。空间不足时按 photo-aware-spacing 的已授权扩图流程处理；扩展环境而不移动、重建或新增设施，保留原图和处理图。扩图后重新取景，不直接把生成长度当Hero长度。原图已能容纳所有区域时写出不扩图的理由，不能为满足形式而生成。
4. 在现有 asset-plan 的 `hero_photo_review` 中保存记录。执行现有 freeze；单独Hero也使用下面的检查器，不依赖全海报才触发。

## 记录与失效

`hero_photo_review` 包含：

- `layout_id`、`preflight_status:"reviewed"`、`plan_sha256`。
- `source`、`reference`：实际查看的 `path`、`sha256`、`observations`。
- `subjects`：每项的 `source_bbox_percent:[left,top,right,bottom]` 和 `protection_reason`。无建筑时写 `no_architecture_reason` 并识别实际主体。
- `elements`：`logo/title/price/location/highlights/decoration`，每项含 `present`、`subject_relation`、`contrast`、`reference_style`；不存在时含 `present:false,reason`。亮点在观察文字中逐项说明中英文对比，不以组平均亮度代替。
- `photo_fit`：`canvas`、`image_box`、`outpaint_reason`，含本次真实适配结果。
- 渲染后填 `final`：`status:"reviewed"`、`hero_sha256`、实际原尺寸局部预览的 `evidence_path/evidence_sha256`、`observations`。

检查器为 `../hotel-poster-full-poster/scripts/hero_subject_review.py --plan ABS [--html ABS]`；`--fingerprints` 只计算指纹，不生成观察或标记完成。手工记录必须来自实际看图，不得以脚本自动填观察。文件哈希、布局参数、Hero DOM/CSS任一变更都使相应旧记录过期；仅套餐等其他模块改动不应使Hero记录过期。

## 最终复核

采用[逐模块reference对照的执行方式](../../hotel-poster-full-poster/references/final-visual-review.md#逐模块reference对照的执行方式)。特别核对标题实际字形到价格、价格到最高建筑/屋顶、建筑到底部亮点的关系；不能只量容器、不重叠就判定通过，也不能用统一间距替代各layout关系。字号或断行变化后，将标题与价格作为关联组、照片取景与亮点作为主体展示关系一起重查。原参考有渐变而用户取消时，分别记录原样与覆盖，不擅自恢复；原参考单行而用户明确允许/要求换行时，按当前授权适配并重新实排，不将模板默认描述成不可改变的规则。

在原始输出尺寸查看实际Hero，与reference对照主体位置、比例、关键细节、所有文字可读性、阴影和局部蒙层。标题阴影逐Layout复用，不默认删除或给全部文字加阴影。当前项目要求取消衔接渐变时不能擅自恢复。优先靠主体关系和文字落点解决亮点对比，仍不足再依授权调整局部承托。

预览用浏览器；PNG使用现有导出入口。可以把同一Hero原样提取到工作区局部预览HTML并通过正式导出器得到原尺寸证据，必须核对与完整HTML的Hero一致，不另写截图脚本。无法查看时写needs-review，不把代码存在、runtime ready或导出成功写成视觉通过。

本规则自动核验的是记录缺失和过期，不是自动建筑检测；人类/模型的视觉判断仍可能出错。不要承诺机器能保证所有照片构图正确。诊断不改变既有PNG交付入口。
