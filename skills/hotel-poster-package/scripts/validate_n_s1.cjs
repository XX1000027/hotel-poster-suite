// Focused rendered diagnostics; does not replace source-content or full-poster validation.
const {chromium}=require('playwright');
const {pathToFileURL}=require('url');
async function inspect(page){return page.evaluate(()=>{
 const errors=[],evaluated=[];
 const rect=n=>n.getBoundingClientRect();
 const textRect=n=>{const r=document.createRange();r.selectNodeContents(n);return r.getBoundingClientRect()};
 const fail=(id,msg)=>errors.push(id+': '+msg);
 for(const group of document.querySelectorAll('.pkg-dense-group')){
  evaluated.push('PACKAGE-N-FLOW-041');
  const title=group.querySelector('.pkg-dense-price-text'),card=group.querySelector('.pkg-dense-card');
  if(!title||!card){fail('PACKAGE-N-FLOW-041','missing title/card');continue;}
  const tr=rect(title);
  for(const n of title.querySelectorAll('.pkg-dense-price-tiers>span,.summary')){
   const r=textRect(n);
   if(r.left<tr.left-1||r.right>tr.right+1||r.bottom>rect(card).top)fail('PACKAGE-N-FLOW-041','title overflow: '+n.textContent);
   if(n.matches('.pkg-dense-price-tiers>span')&&getComputedStyle(n).whiteSpace!=='nowrap')fail('PACKAGE-N-FLOW-041','price atom may split');
  }
  if(rect(card).top< tr.bottom+23)fail('PACKAGE-N-FLOW-041','title/card spacing or overlap');
  const col=group.querySelector('.pkg-dense-right'),benefits=group.querySelector('.pkg-dense-benefits');
  if(col&&benefits){const r=rect(col),b=rect(benefits),s=getComputedStyle(col);
   const center=(r.top+parseFloat(s.paddingTop)+r.bottom-parseFloat(s.paddingBottom))/2;
   if(Math.abs((b.top+b.bottom)/2-center)>1.5)fail('PACKAGE-N-FLOW-041','benefits not vertically centered');
   for(const list of benefits.querySelectorAll('.pkg-dense-benefit__items')){
    if(!list.children.length||[...list.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()))fail('PACKAGE-N-FLOW-041','benefits require separate item blocks');
    let prev=null;for(const item of list.children){const x=rect(item);if(prev&&x.top<prev.bottom-1)fail('PACKAGE-N-FLOW-041','benefit items not one per row');prev=x;}
   }
  }
 }
 for(const root of document.querySelectorAll('.oriental-s1')){
  evaluated.push('ZONE1-S1-WORD-FIT-026');
  const word=root.querySelector('.spring'),stack=root.querySelector('.photo-stack');
  if(!word||!stack){fail('ZONE1-S1-WORD-FIT-026','missing word/stack');continue;}
  const w=textRect(word),p=rect(stack);
  if(w.width>481||Math.abs((w.left+w.right-p.left-p.right)/2)>1.5)fail('ZONE1-S1-WORD-FIT-026','English word overflow or off center: '+word.textContent);
 }
 return {status:errors.length?'failed':'passed',evaluated_rules:[...new Set(evaluated)],errors};
});}
async function main(){const browser=await chromium.launch({headless:true,...(process.env.CHROME_PATH?{executablePath:process.env.CHROME_PATH}:{})});try{
 const page=await browser.newPage({viewport:{width:790,height:1000}});await page.goto(pathToFileURL(process.argv[2]).href);await page.evaluate(()=>document.fonts.ready);
 const report=await inspect(page);console.log(JSON.stringify(report,null,2));process.exitCode=report.errors.length?1:0;
}finally{await browser.close();}}
module.exports={inspect};if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=2});
