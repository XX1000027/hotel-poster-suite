// node deliver_poster.cjs /absolute/index.html /absolute/new.png /absolute/asset-plan.json
const fs=require('fs'),path=require('path'),crypto=require('crypto'),{spawnSync}=require('child_process'),{pathToFileURL}=require('url'),{chromium}=require('playwright');
const sha=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
async function inspect(page,contract){
 return page.evaluate(c=>{
  const errors=[],checks=[],manualReview=[];const roots=document.querySelectorAll('.poster');
  if(roots.length!==1)return {errors:['Expected one .poster'],checks,manualReview};
  const root=roots[0],box=root.getBoundingClientRect();
  if(Math.abs(box.width-790)>.1||box.height<=0)errors.push('Poster geometry must be 790px wide and nonempty');else checks.push('poster geometry');
  for(const im of root.querySelectorAll('img'))if(!im.complete||!im.naturalWidth)errors.push('Unloaded image: '+im.src);
  checks.push('image elements loaded; background resources also checked by capture');
  const compact=s=>String(s||'').replace(/\s+/g,'').replace(/（/g,'(').replace(/）/g,')');
  const text=compact(root.textContent);
  const priceValues=[c.hero?.price,...(c.package?.prices||[])].filter(v=>typeof v==='string'&&v);
  if(!priceValues.length)manualReview.push('No supported price fields in content contract; verify latest confirmed prices manually');
  for(const value of priceValues)if(!text.includes(compact(value)))errors.push('Confirmed price missing: '+value);
  if(priceValues.length)checks.push('confirmed contract prices present (not a fresh PDF interpretation)');
  for(const mod of ['zone1','zone2'])for(const s of c[mod]?.sections||[]){
   if(!s.body)continue;
   const id=s.id||s.section_id;
   const matches=[...root.querySelectorAll(`[data-${mod}-section-id]`)].filter(n=>n.getAttribute(`data-${mod}-section-id`)===id);
   // Zone2 copy may follow its photo atom inside the section wrapper.
   const carriers=matches.map(n=>mod==='zone2'?(n.closest('.zone2-section')||n):n);
   if(!carriers.length)manualReview.push(`${mod}/${id}: source section marker unavailable`);
   else if(!carriers.some(n=>compact(n.textContent).includes(compact(s.body))))errors.push(`${mod}/${id}: confirmed section copy missing`);
  }
  for(const n of root.querySelectorAll('.opener__name,.room__header,.notice-list .content,.section-title h2,[data-copy-slot="body"]')){
   const s=getComputedStyle(n),r=n.getBoundingClientRect();if(s.display==='none'||!r.width||!r.height)continue;
   if(r.left<box.left-1||r.right>box.right+1)errors.push('Text outside poster: '+n.textContent.slice(0,60));
   if(n.scrollWidth>n.clientWidth+2)errors.push('Horizontal text overflow: '+n.textContent.slice(0,60));
   if(['hidden','clip'].includes(s.overflowY)&&n.scrollHeight>n.clientHeight+2)errors.push('Clipped text: '+n.textContent.slice(0,60));
  }
  checks.push('visible text container overflow');
  return {errors,checks,manualReview,mode:root.getAttribute('data-poster-kind')==='tongdui'?'tongdui':'single',stores:[...root.querySelectorAll('[data-exchange-group]')].map(n=>n.getAttribute('data-exchange-group'))};
 },contract);
}
async function main(){
 const [html,png,plan]=process.argv.slice(2);
 if(![html,png,plan].every(p=>p&&path.isAbsolute(p)))throw Error('Absolute HTML, PNG and plan paths required');
 const reportPath=png+'.delivery.json';
 if(fs.existsSync(png)||fs.existsSync(reportPath)||fs.existsSync(png+'.provenance.json'))throw Error('Choose a new output filename');
 const report={version:2,mode:'export-only',deliveryStatus:'checking',quality:{status:'not-run',reason:'Content and visual review belong to production, not export.'},diagnostics:{status:'not-run',blocksExport:false}};
 const save=()=>fs.writeFileSync(reportPath,JSON.stringify(report,null,2)+'\n');
 try {
  report.html={path:html,sha256:sha(html)};
  report.diagnostics.reports=['harness-report.json','tongdui-harness-report.json'].map(n=>path.join(path.dirname(plan),n)).filter(p=>fs.existsSync(p));
  if(report.diagnostics.reports.length)report.diagnostics.status='previous-report-available';
  // One browser load only. Never reopen a PDF/content contract or rerun Harness here.
  const capture=spawnSync(process.execPath,[path.join(__dirname,'export_poster.cjs'),html,png,plan],{encoding:'utf8',env:process.env});
  if(capture.status!==0)throw Error(capture.stderr||capture.stdout||String(capture.error||'Capture failed'));
  const bytes=fs.readFileSync(png),proof=JSON.parse(fs.readFileSync(png+'.provenance.json'));
  if(bytes.length<24||bytes.subarray(0,8).toString('hex')!=='89504e470d0a1a0a'||bytes.readUInt32BE(16)!==790||Math.abs(bytes.readUInt32BE(20)-proof.capture.height)>1||!proof.capture.height||proof.html.sha256!==report.html.sha256||proof.png.sha256!==sha(png))throw Error('PNG dimensions or captured source mismatch');
  report.png={path:png,width:bytes.readUInt32BE(16),height:bytes.readUInt32BE(20),sha256:sha(png)};
  report.capture={status:'passed',checks:['resources loaded','full poster dimensions','captured source and PNG integrity']};
  report.deliveryStatus='ready';save();console.log(reportPath);
 } catch(e) {
  report.deliveryStatus='capture-failed';report.capture={status:'failed',error:String(e)};save();throw e;
 }
}
// Optional production-stage inspection; never invoked by the export entrypoint.
module.exports={inspect};if(require.main===module)main().catch(e=>{console.error(e);process.exitCode=2});
