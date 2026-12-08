# 历史参考：旧 PNG 截图与裁剪流程

以下原文从 full-poster SKILL.md 的 Step 7 与 PNG checklist 迁移保留，仅用于追溯，已被 `scripts/export_poster.cjs` + 最终 Harness 验证替代。制作新海报时不执行本页步骤，也不把本页作为当前命令入口。

原文中的临时文件、品红测量、整页截图与 PIL 裁剪均属于旧流程；当前流程见 [SKILL.md](../../SKILL.md)。

## 旧操作原文

1. **在原目录生成 2 个临时 HTML**（同目录保图片路径）：
   - `_measure.html`：body bg = `#ff00ff`（品红色，用于精确探测 poster 底边）
   - `_export.html`：body bg = `{posterGround}`（poster 同色，干净导出）
   - 两个文件共同 override：
     ```css
     html,body{background:... !important;padding:0 !important;margin:0 !important;}
     body{display:block !important;justify-content:initial !important;}
     .poster{box-shadow:none !important;margin:0 auto;}
     ```

2. **用 headless Chrome 截 `_measure.html`**（window-size=790,10000）→ 用 Python PIL 从底部扫描找第一个**非品红**像素行 → 得到 `poster_height`

3. **用 headless Chrome 截 `_export.html`**（同 window-size）→ 用 PIL `crop((0, 0, 790, poster_height))` 裁到精确高度

4. **PIL 验证**（自动，不需用户操作）：
   - 宽度 == 790
   - 顶部第 1 行中心像素 ≠ body bg 灰 `(232,232,230)` 且 ≠ 品红
   - 底部最后 1 行中心像素 ≠ body bg 灰 且 ≠ 品红
   - 图片像素总数 > 100（非全白/全色块 → 说明图片加载了）

5. **Read PNG 目视确认**：用 Read 工具打开 PNG 检查：
   - 所有图片是否正常显示（非空白占位）
   - 顶底无多余色块
   - 内容完整（hero 到 notice 全在）

6. **清理临时文件**：删除 `_measure.html` / `_export.html` / `/tmp/poster_measure.png`

**输出**：`~/Downloads/{品牌名}-full-poster/梦山径海报.png`（或 `{品牌名}海报.png`）

**Chrome 命令模板**：
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --headless --disable-gpu \
  --screenshot="{output_path}" \
  --window-size=790,10000 \
  "file://{html_path}"
```

**Python 测量模板**：
```python
from PIL import Image
img = Image.open(measure_png)
w, h = img.size
pixels = img.load()
def is_magenta(p): return p[0]>240 and p[1]<15 and p[2]>240
poster_height = h
for y in range(h-1, -1, -1):
    if not is_magenta(pixels[w//2, y]):
        poster_height = y + 1; break
```


## 旧清单原文

### PNG 导出 checklist（Step 7 完成后走一遍）
- [ ] 临时 HTML 在原目录（非 `/tmp/`）？图片相对路径 `photos/...` 可达？
- [ ] body padding/margin 已 override 为 0？box-shadow 已去除？
- [ ] PNG 宽度 == 790？
- [ ] 顶部无灰色/品红色块？（第 1 行像素 ≠ body bg）
- [ ] 底部无灰色/品红色块？（最后 1 行像素 ≠ body bg）
- [ ] 所有图片正常渲染？（非空白/broken image 占位）
- [ ] 内容完整（hero → notice 全可见）？
- [ ] 临时文件已清理？

