const assert=require('assert'),fs=require('fs'),os=require('os'),path=require('path');
const {pathToFileURL}=require('url'),{chromium}=require('playwright');
const skills=path.resolve(__dirname,'../../..'),full=path.resolve(__dirname,'..');
const packageCSS=fs.readFileSync(path.join(skills,'hotel-poster-package/assets/package-L-p10-single-price-roomlist.html'),'utf8').match(/<style>([\s\S]*?)<\/style>/)[1];
const href=p=>pathToFileURL(path.join(skills,p)).href;
const photo='data:image/svg+xml,'+encodeURIComponent('<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900"><rect width="1600" height="900" fill="green"/></svg>');
const fixture=`<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="${href('hotel-poster-hero/assets/layout-01/hero-layout-01.css')}"><link id="z2css" rel="stylesheet" href="${href('hotel-poster-zone2-facilities/assets/zone2-layouts.css')}"><style>${packageCSS}\n:root{--p10-slab-start:#d6e2d8;--p10-slab-end:#f0eee4}.poster{width:790px}.hero{--hero-photo-top:180px;--hero-photo-width:1405px;--hero-photo-blend:13%}</style><main class="poster"><div class="zone1-opener">酒店名与地址</div><section class="hero hero--hotel" data-photo-fit="inset" data-hero-guide="hidden"><img class="hero__bg" src="${photo}"><div class="hero__guide"></div></section><section data-package-family="L-default"><div class="single-price-roomlist__price"></div><div class="combined-block">规则正文</div></section><section data-zone1-section-id="z1-1"><div data-copy-slot="body">山林与建筑。</div></section><section data-zone1-section-id="z1-2"><div data-copy-slot="body">借窗为画框。</div></section><section class="zone2-label-s1-chill" data-zone2-label-style="s1-chill"><div class="label">长旅沁庐云栖时尚餐厅</div></section></main><script src="${pathToFileURL(path.join(full,'visual_roles_probe.js')).href}"></script>`;
const content={zone1:{sections:[{id:'z1-1',body:'山林与建筑。'},{id:'z1-2',body:'借窗为画框。'}]}};
const choices=[{selector:'.zone1-opener',pseudo:'::after',styles:{content:'none'}},{selector:'.single-price-roomlist__price',styles:{'--p10-slab-start':'#d6e2d8','--p10-slab-end':'#f0eee4'}}];
(async()=>{const dir=fs.mkdtempSync(path.join(os.tmpdir(),'poster-roles-')),file=path.join(dir,'fixture.html');fs.writeFileSync(file,fixture);const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});let count=0;
try{const page=await browser.newPage({viewport:{width:1000,height:1000}});const reload=async()=>{await page.goto(pathToFileURL(file).href);await page.evaluate(()=>document.fonts.ready)};const inspect=()=>page.evaluate(({content,choices})=>inspectPosterVisualRoles(document.querySelector('.poster'),content,choices),{content,choices});
await reload();assert.deepEqual((await inspect()).errors,[]);count++;
const cases=[
 ['opener line restored',()=>{const s=document.createElement('style');s.textContent='.zone1-opener::after{content:"";display:block;width:64px;height:1px;background:gray}';document.head.append(s)},'FP-CONFIRMED-CHOICES-037'],
 ['theme reset',()=>document.querySelector('.single-price-roomlist__price').style.setProperty('--p10-slab-start','#6afbf6'),'FP-CONFIRMED-CHOICES-037'],
 ['gradient direction',()=>document.querySelector('.single-price-roomlist__price').style.background='linear-gradient(90deg,red 0%,blue 100%)','PACKAGE-L-GRADIENT-043'],
 ['opaque backing',()=>document.querySelector('.combined-block').style.backgroundColor='white','PACKAGE-L-GRADIENT-043'],
 ['zero internal breathing',()=>document.querySelector('.combined-block').style.paddingBottom='0','PACKAGE-L-GRADIENT-043'],
 ['negative spacing hack',()=>document.querySelector('.combined-block').style.marginBottom='-34px','PACKAGE-L-GRADIENT-043'],
 ['font override',()=>document.querySelector('.label').style.fontFamily='PingFang SC','ZONE2-F1-S1-CHILL-LABEL-012'],
 ['label tracking',()=>document.querySelector('.label').style.letterSpacing='.08em','ZONE2-F1-S1-CHILL-LABEL-012'],
 ['missing font',()=>{document.querySelector('#z2css').disabled=true;document.querySelector('.label').style.cssText='font:500 22px/1 ChillDINGothic;letter-spacing:4px'},'ZONE2-F1-S1-CHILL-LABEL-012'],
 ['paragraph swap',()=>{const n=document.querySelectorAll('[data-copy-slot]'),a=n[0].textContent;n[0].textContent=n[1].textContent;n[1].textContent=a},'FP-CONFIRMED-CHOICES-037'],
 ['bottom gap',()=>document.querySelector('.hero__bg').style.height='790px','HERO-PHOTO-FIT-016']
];for(const [name,mutate,rule] of cases){await reload();await page.evaluate(mutate);assert((await inspect()).errors.some(e=>e.rule===rule),name);count++}console.log(`PASS ${count} visual-role fixtures: baseline plus theme, gradients, spacing, fonts, paragraph ownership and Hero bottom negatives.`);
}finally{await browser.close();fs.rmSync(dir,{recursive:true,force:true})}})().catch(e=>{console.error(e);process.exitCode=1});
