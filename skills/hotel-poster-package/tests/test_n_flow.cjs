const assert=require('assert'),path=require('path'),{pathToFileURL}=require('url'),{chromium}=require('playwright');
const REGRESSION_CASES=['package-n-flow-pass','package-n-flow-fail'];
const {inspect}=require('../scripts/validate_n_s1.cjs');
(async()=>{const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});try{
 const page=await browser.newPage({viewport:{width:790,height:1000}});
 for(const rel of ['../assets/package-N-dense-exchange-split.html','../assets/oriental/package-N-oriental.html']){
  await page.goto(pathToFileURL(path.resolve(__dirname,rel)).href);await page.evaluate(()=>document.fonts.ready);
  await page.evaluate(()=>{const t=document.querySelector('.pkg-dense-price-text');t.querySelector('.summary').textContent='示例门店豪华海景露台花园观景房型四选一';});
  let report=await inspect(page);assert.deepEqual(report.errors,[],JSON.stringify(report));
  assert(await page.evaluate(()=>{const t=document.querySelector('.pkg-dense-price-text');return t.querySelector('.summary').getBoundingClientRect().top>t.querySelector('.pkg-dense-price-tiers').getBoundingClientRect().top+10;}));
  await page.addStyleTag({content:'.pkg-dense-price-text{flex-wrap:nowrap!important;white-space:nowrap}.pkg-dense-price-tiers{flex-wrap:nowrap!important;flex-shrink:0!important}.pkg-dense-price-text .summary{white-space:nowrap!important;flex-shrink:0}'});
  assert((await inspect(page)).errors.some(x=>x.includes('title overflow')));
  await page.reload();await page.evaluate(()=>document.fonts.ready);
  await page.addStyleTag({content:'.pkg-dense-right{min-height:1400px;align-items:flex-start!important}'});
  assert((await inspect(page)).errors.some(x=>x.includes('vertically centered')));
 }
 const s1=path.resolve(__dirname,'../../hotel-poster-zone1-narrative/assets/zone1-oriental-s1-double-landscape.html');
 await page.goto(pathToFileURL(s1).href);await page.evaluate(()=>document.fonts.ready);
 await page.evaluate(()=>{const s=document.querySelector('.oriental-s1');s.parentNode.append(s.cloneNode(true));document.querySelectorAll('.spring').forEach((n,i)=>n.textContent=i?'COURTYARD':'PANORAMA');window.dispatchEvent(new Event('resize'));});
 assert.deepEqual((await inspect(page)).errors,[]);
 await page.addStyleTag({content:'.spring{font-size:140px!important}'});
 assert((await inspect(page)).errors.some(x=>x.includes('ZONE1-S1-WORD-FIT-026')));
 console.log('PASS: both N assets long-summary wrap; nowrap and top-alignment negatives; multi-store S1 fit and overflow negative');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
