"""Build a local visual reference from the shared opening asset and the YOLO case."""
from pathlib import Path
import re, json, shutil, html

S=Path(__file__).resolve().parents[1]
P=Path('/__HOTEL_POSTER_SUITE__/home/Downloads/雨崩悠乐-现代完整海报')
D=S/'references/examples/yolo-cutout'
D.mkdir(parents=True,exist_ok=True)
(D/'images').mkdir(exist_ok=True)
asset=S/'assets/modern/zone1-cutout-opening.html'
source=asset.read_text()
node=source.split('<div class="z1-cutout"',1)[1].split('</body>',1)[0]
node='<div class="z1-cutout"'+node
C=json.loads((P/'content-contract.json').read_text())
node=node.replace('PROJECT_S1_ID','yolo-s1').replace('data-opener-title-mode="single"','data-opener-title-mode="semantic-two-line"')
node=node.replace('data-opening-slot="hotel-name"></h2>','data-opening-slot="hotel-name">悠乐|YOLO·<br>日照金山·雨崩雪境山居</h2>')
node=node.replace('data-opening-slot="address"></p>','data-opening-slot="address">地址：'+html.escape(C['store']['address'])+'</p>')
shutil.copy2(P/'assets/zone1-cutout.png',D/'images/backdrop.png')
node=node.replace('class="z1-cutout__photo"','src="images/backdrop.png" class="z1-cutout__photo"')
points=''.join(f'<div class="z1-point z1-point--{pos}"><strong>{title}</strong><span>{body}</span></div>' for pos,title,body in [('left','一期一会','活在当下的山居'),('middle','直面雪山','神女峰与将军峰'),('right','雪山下午茶','把时光留给风景')])
node=node.replace('data-opening-slot="source-backed-highlights"></div>','data-opening-slot="source-backed-highlights">'+points+'</div>')
node=node.replace('<p data-copy-slot="body"></p>','<p data-copy-slot="body">'+html.escape(C['zone1']['sections'][0]['body'])+'</p>')
photoasset=(S/'assets/zone1-four-landscape-1l2s1l.html').read_text()
core='<div class="layout-1l2s1l"'+photoasset.split('<div class="layout-1l2s1l"',1)[1].split('<div class="sec-center"',1)[0]
paths=iter(C['zone1']['sections'][0]['required_image_paths'])
def photo(m):
 p=Path(next(paths)); name=f's1-{photo.i}.jpg'; photo.i+=1; shutil.copy2(p,D/'images'/name)
 return f'<img src="images/{name}" data-photo-orientation="landscape" alt="雨崩悠乐公区实景">'
photo.i=1
core=re.sub(r'<img\b[^>]*>',photo,core)
node=node.replace('data-opening-slot="selected-zone1-photo-assets"></div>','data-opening-slot="selected-zone1-photo-assets">'+core+'</div>')
shutil.copy2(P/'assets/zone1-connectors.js',D/'connectors.js')
css='''*{box-sizing:border-box}body{margin:0;background:#e8e9e6}.z1-cutout{--cutout-opener-top:40px;--cutout-photo-top:350px;--cutout-copy-top:830px;--cutout-fade-start:700px;--cutout-fade-end:875px;--cutout-transition-color:#594f48;--cutout-ground-end:1360px;--cutout-ground-hold:26%;--cutout-copy-photo-gap:24px;--cutout-copy-shadow:0 2px 6px rgba(0,0,0,.35);--cutout-ground-gradient:linear-gradient(to bottom,#594f48 0%,#594f48 26%,rgba(89,79,72,.74) 48%,rgba(89,79,72,.34) 76%,rgba(89,79,72,0) 100%);--cutout-photo-mask:linear-gradient(to bottom,#000 0px,#000 350px,rgba(0,0,0,.806019) 398.45px,rgba(0,0,0,.198413) 488.42px,transparent 525px)}
.z1-point{position:absolute;width:max-content;text-align:center;color:#292d2a}.z1-point strong{display:block;font:600 28px/36px ModernChill,sans-serif}.z1-point span{display:block;font:400 20px/28px ModernPuHui3,sans-serif;color:#50524f}.z1-point--left{left:80px;top:380px}.z1-point--middle{left:50%;top:400px;transform:translateX(-50%)}.z1-point--right{right:75px;top:320px}
'''
(D/'case.css').write_text(css)
(D/'preview.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>雨崩悠乐 · Zone1参考样板</title><link rel="stylesheet" href="../../../../hotel-poster-full-poster/assets/modern/theme-v2.css"><link rel="stylesheet" href="../../../assets/zone1-canonical-layouts.css"><link rel="stylesheet" href="../../../assets/modern/zone1-cutout-opening.css"><link rel="stylesheet" href="case.css"><body>'+node+'<script src="connectors.js"></script></body></html>')
doc=(S/'references/cutout-current-guide.md').read_text()
sections=[]
for block in doc.split('\n\n'):
 if block.startswith('# '): sections.append('<h1>'+html.escape(block[2:])+'</h1>')
 elif block.startswith('## '): sections.append('<h2>'+html.escape(block[3:])+'</h2>')
 else: sections.append('<p>'+html.escape(block).replace('\n','<br>')+'</p>')
(D/'index.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Zone1 · 样板与完整规范</title><style>body{margin:0;background:#f4f3ef;color:#272c2a;font:16px/1.85 system-ui}header{padding:32px 40px;background:#24332e;color:white}main{display:grid;grid-template-columns:minmax(790px,1fr) minmax(360px,600px);gap:32px;padding:32px;align-items:start}iframe{width:790px;height:2100px;border:0;background:#e8e9e6}article{background:white;padding:28px;border-radius:12px}h1{font-size:26px}h2{font-size:20px;margin-top:32px}a{color:inherit}@media(max-width:1200px){main{display:block}article{max-width:734px;margin-top:24px}}</style><header><h1>Zone1 轮廓开场 · 可视参考与完整规范</h1><p>左侧为真实照片样板，右侧为制作说明。案例参数不等于通用默认值。</p><a href="preview.html">单独打开样板</a> · <a href="../../cutout-current-guide.md">规范原文</a> · <a href="../../../assets/modern/zone1-cutout-opening.html">组件源码</a></header><main><iframe title="雨崩悠乐参考样板" src="preview.html"></iframe><article>'''+''.join(sections)+'</article></main></html>')
print(D/'index.html')
from sync_cutout_reference import sync
sync(S/'references/cutout-current-guide.md', D/'index.html')
