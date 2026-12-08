const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert/strict');
(async()=>{
const root='/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/assets/wild-luxury/variants/winter';
const browser=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
try{
const page=await browser.newPage({viewport:{width:790,height:1000}});
await page.goto('file://'+process.argv[2]);await page.evaluate(()=>document.fonts.ready);
const geometry=()=>page.evaluate(()=>[...document.querySelectorAll('.module,.hero08,.room__header,.single-photo,.f3c')].map(n=>{const r=n.getBoundingClientRect();return [r.x,r.y,r.width,r.height]}));
const before=await geometry();
await page.addStyleTag({path:root+'/theme.css'});
await page.evaluate(()=>document.querySelector('.poster').dataset.season='winter');
assert.deepEqual(await geometry(),before);
const values=await page.evaluate(()=>{const css=s=>getComputedStyle(document.querySelector(s));return {body:css('.zone2-copy').color,price:css('.price-row .num').color,card:css('.pkg-block__price-bar').backgroundColor,highlights:css('.hero08__highlights').color,ground:css('.poster').getPropertyValue('--wild-poster-background'),fade:css('.hero08__fade').backgroundImage}});
assert.equal(values.body,'rgb(52, 78, 97)');assert.equal(values.price,'rgb(124, 169, 199)');assert.equal(values.card,'rgb(255, 255, 255)');assert.equal(values.highlights,'rgb(41, 71, 91)');assert(values.ground.includes('#f1f6fa'));assert(values.fade.includes('241, 246, 250'));
// Seasonal CSS must not override layout/font geometry or match non-winter posters.
const css=fs.readFileSync(root+'/theme.css','utf8');assert(!/(?:^|[;{])\s*(?:width|height|margin|padding|font|top|left|gap)\s*:/.test(css));
await page.evaluate(()=>{document.querySelector('.poster').removeAttribute('data-season');const sheet=[...document.styleSheets].at(-1);window.winterMatches=[...sheet.cssRules].filter(r=>r.selectorText&&document.querySelector(r.selectorText)).length});assert.equal(await page.evaluate(()=>window.winterMatches),0);
const result={status:'passed',checks:['winter colors','Hero snow-white fade','unchanged module geometry','no layout/font declarations','no matches without winter selector'],values};fs.writeFileSync(root+'/validation.json',JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
