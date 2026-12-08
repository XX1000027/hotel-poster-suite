const fs=require('fs'),assert=require('assert'),os=require('os'),path=require('path'),{spawnSync}=require('child_process'),{chromium}=require('playwright');
const root='/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-full-poster/scripts';const {inspect}=require(root+'/deliver_poster.cjs');
(async()=>{const b=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH,args:['--disable-gpu']});const p=await b.newPage({viewport:{width:790,height:1000}});const c={hero:{price:'1晚428元起'}};const markup=(n=1)=>'<style>body{margin:0}.poster{width:790px;min-height:200px}</style><main class="poster" '+(n>1?'data-poster-kind="tongdui"':'')+'>1晚428元起'+Array.from({length:n},(_,i)=>'<section data-exchange-group="s'+i+'"><div class="opener__name">酒店'+i+'</div></section>').join('')+'</main>';
for(const n of [1,3]){await p.setContent(markup(n));const q=await inspect(p,c);assert.equal(q.errors.length,0);assert.equal(q.stores.length,n)}
await p.setContent(markup());assert((await inspect(p,{hero:{price:'1晚999元起'}})).errors.some(x=>x.includes('price')));
await p.setContent(markup()+'<script>document.querySelector(".opener__name").style.cssText="width:10px;white-space:nowrap"</script>');assert((await inspect(p,c)).errors.some(x=>x.includes('overflow')));
await p.setContent(markup());assert((await inspect(p,{})).manualReview.length);
await p.setContent(markup().replace('</main>','<img src="file:///missing-delivery-test.png"></main>'));assert((await inspect(p,c)).errors.some(x=>x.includes('image')));
await b.close();
const dir=fs.mkdtempSync(path.join(os.tmpdir(),'poster-delivery-test-'));fs.writeFileSync(dir+'/index.html',markup(3));fs.writeFileSync(dir+'/content.json',JSON.stringify(c));fs.writeFileSync(dir+'/plan.json',JSON.stringify({content_contract:dir+'/content.json'}));fs.writeFileSync(dir+'/tongdui-harness-report.json',JSON.stringify({status:'failed',errors:['intentional diagnostic failure']}));const run=spawnSync(process.execPath,[root+'/deliver_poster.cjs',dir+'/index.html',dir+'/candidate.png',dir+'/plan.json'],{env:process.env,encoding:'utf8'});assert.equal(run.status,0,run.stderr);const report=JSON.parse(fs.readFileSync(dir+'/candidate.png.delivery.json'));assert.equal(report.deliveryStatus,'ready');assert.equal(report.diagnostics.blocksExport,false);assert.equal(JSON.parse(fs.readFileSync(dir+'/tongdui-harness-report.json')).status,'failed');assert.equal(report.quality.status,'not-run');
function captureCase(name,html,plan,ok){
 fs.writeFileSync(dir+'/'+name+'.html',html);
 const out=dir+'/'+name+'.png';
 const result=spawnSync(process.execPath,[root+'/deliver_poster.cjs',dir+'/'+name+'.html',out,plan],{env:process.env,encoding:'utf8'});
 const delivery=JSON.parse(fs.readFileSync(out+'.delivery.json'));
 assert.equal(result.status,ok?0:2,result.stderr);
 assert.equal(delivery.deliveryStatus,ok?'ready':'capture-failed');
 if(ok){assert.equal(delivery.png.width,790);assert.equal(delivery.png.height,200);}
}
fs.writeFileSync(dir+'/stale-plan.json',JSON.stringify({content_contract:dir+'/missing-contract.json',policy_sha256:'stale'}));
captureCase('stale-contract',markup(5).replace('1晚428元起','已确认新版文案'),dir+'/stale-plan.json',true);
captureCase('missing-plan',markup(),dir+'/absent-plan.json',true);
captureCase('missing-image',markup().replace('</main>','<img src="file:///missing-export-image.png"></main>'),dir+'/plan.json',false);
captureCase('missing-background',markup().replace('<main','<style>.poster{background-image:url(file:///missing-export-bg.png)}</style><main'),dir+'/plan.json',false);
captureCase('wrong-width',markup().replace('width:790px','width:780px'),dir+'/plan.json',false);
console.log('PASS: production inspector retained; export succeeds with failed diagnostics, stale/missing contracts and missing plan; missing images/backgrounds and invalid capture geometry fail with reports');})();
