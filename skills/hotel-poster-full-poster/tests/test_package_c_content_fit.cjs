const {chromium}=require('playwright');
const assert=require('assert');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_PATH});
 try {
  const page=await browser.newPage({viewport:{width:790,height:1200}});
  await page.goto('file:///__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-package/assets/modern/package-C-modern.html');
  await page.evaluate(()=>document.fonts.ready);
  async function inspect(copy) {
   return page.evaluate(copy=>{
    const inner=document.querySelector('.right__content');inner.textContent=copy;
    const outer=document.querySelector('.modern-package-c .right');
    const a=outer.getBoundingClientRect(),b=inner.getBoundingClientRect(),s=getComputedStyle(inner);
    return {dx:Math.abs((a.left+a.right-b.left-b.right)/2),dy:Math.abs((a.top+a.bottom-b.top-b.bottom)/2),align:s.textAlign,overflow:inner.scrollWidth>inner.clientWidth+1,height:b.height,width:b.width};
   },copy);
  }
  const short=await inspect('双人早餐');const long=await inspect('4大2小早餐(1688套餐专享)');
  for(const r of [short,long]){assert(r.dx<=1.1);assert(r.dy<=1.1);assert.equal(r.align,'left');assert(!r.overflow)}
  assert(long.width>short.width);assert(Math.abs(long.height-short.height)<1);
  const paragraph=await inspect('这是需要按照来源完整保留并允许合理换行的长权益说明，包含适用日期及套餐范围，不应通过隐藏或缩小字号使其强制保持单行。');assert(!paragraph.overflow);assert(paragraph.height>long.height);
  await page.evaluate(()=>document.querySelector('.right__content').style.width='100%');
  const broken=await inspect('双人早餐');assert(broken.width>short.width+100);
  console.log('PASS: natural width, block centering, internal left alignment, one-line exclusive benefit, long-copy wrapping; full-width regression detected');
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
