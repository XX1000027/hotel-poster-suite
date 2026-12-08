const fs=require('fs'),assert=require('assert/strict'),config=JSON.parse(fs.readFileSync(0,'utf8')),{chromium}=require(config.playwright),out=config.output;
(async()=>{let b=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});let results=[];try{let p=await b.newPage({viewport:{width:790,height:1100}});let errors=[];p.on('pageerror',e=>errors.push(e.message));
const url=require('url').pathToFileURL(config.asset).href;
async function reset(){await p.goto(url);await p.waitForFunction(()=>document.querySelector('.hero').dataset.ready==='true')}
async function check(name,pass){await p.locator('#full-poster-render-report').evaluateAll(ns=>ns.forEach(n=>n.remove()));await p.addScriptTag({content:fs.readFileSync(out+'/probe.js','utf8')});const r=JSON.parse(await p.locator('#full-poster-render-report').textContent());const e=r.errors.filter(e=>e.rule==='HERO-HTML-LAYOUT05-013');results.push({name,errors:e});assert.equal(e.length===0,pass,name+JSON.stringify(e));}
await reset();await check('hero-layout05-tongdui-render-pass',true);
await p.evaluate(()=>{let h=document.querySelector('.hero');h.layout05.setTitle('SEASIDE茉茉海');h.layout05.setScopeTitle('8店通兑')});await check('reuse',true);
await p.evaluate(()=>document.querySelector('.hero').dataset.scopeTitle='9店通兑');await check('hero-layout05-tongdui-scope-fail',false);
await reset();await p.evaluate(()=>document.querySelector('#momoo-exchange-title').setAttribute('y','190'));await check('hero-layout05-tongdui-overlap-fail',false);
await reset();await p.evaluate(()=>document.querySelector('#price-band-gradient stop').setAttribute('stop-opacity','.1'));await check('hero-layout05-tongdui-gradient-fail',false);
await reset();await p.evaluate(()=>document.querySelector('.hero').layout05.setTitle('超长标题'.repeat(12)));await check('overflow',false);
await reset();for(let i=0;i<10;i++)await p.evaluate(()=>document.querySelector('.hero').layout05.refresh());await check('repeat',true);await p.setViewportSize({width:375,height:800});await p.waitForTimeout(100);await check('responsive',true);assert.ok(await p.locator('.hero').evaluate(n=>n.getBoundingClientRect().width<=375.1));assert.deepEqual(errors,[]);
await p.setViewportSize({width:790,height:1100});await reset();await p.locator('.hero').screenshot({path:out+'/variant-review.png'});
}finally{await b.close();fs.writeFileSync(out+'/browser-report.json',JSON.stringify(results,null,2))}})().catch(e=>{console.error(e);process.exit(1)});
