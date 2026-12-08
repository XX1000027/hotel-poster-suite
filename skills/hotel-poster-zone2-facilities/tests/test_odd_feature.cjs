const fs=require('fs'),path=require('path'),assert=require('assert');
const {chromium}=require('playwright');
(async()=>{
 const root=path.resolve(__dirname,'..');
 const checker=fs.readFileSync(path.join(root,'scripts/validate_odd_feature.js'),'utf8');
 const asset=fs.readFileSync(path.join(root,'assets/f1-odd-feature-s1-overlay.html'),'utf8');
 const basePath=fs.existsSync(path.join(root,'assets/zone2-layouts.css'))?path.join(root,'assets/zone2-layouts.css'):'/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-zone2-facilities/assets/zone2-layouts.css';
 const css=fs.readFileSync(basePath,'utf8')+asset.match(/<style>([\s\S]*?)<\/style>/)[1];
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME_PATH||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});
 const results=[];
 try{
 const page=await browser.newPage({viewport:{width:790,height:1600}});
 for(const [name,count,mutation,expected] of [
  ['odd-feature-three-pass',3,'',true],['odd-feature-five-pass',5,'',true],
  ['odd-feature-even-fail',4,'',false],['odd-feature-wrong-main-fail',3,'wrong-main',false],
  ['odd-feature-short-main-fail',3,'short-main',false],['odd-feature-group-fail',3,'group',false]
 ]){
 const items=Array.from({length:count},(_,i)=>({id:'f'+i,name:'设施'+i,semantic_role:'facility_item',photo_count:1,render_label:true}));
 const key='f'+(count-1),config={items,featured_item:{id:key,reason:'explicit key facility'}};
 if(mutation==='group')items[0].semantic_role='section_group';
 const cells=items.map((x,i)=>`<div class="cell ${i===count-1?'cell--featured':''}" data-zone2-item-id="${x.id}"><img src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='900' height='600'/%3E"><span class="label">${x.name}</span></div>`).join('');
 await page.setContent(`<style>*{box-sizing:border-box} ${css} ${mutation==='short-main'?'.facility-grid--odd-feature>.cell--featured{height:240px}':''}</style><article class="facility-grid zone2-frame zone2-label-s1-chill facility-grid--odd-feature" data-zone2-layout="f1-odd-feature-s1-overlay" data-zone2-featured-item="${mutation==='wrong-main'?'f0':key}">${cells}</article>`);
 const errors=await page.evaluate(({checker,config})=>new Function('root','source',checker+';return validateZone2OddFeature(root,source)')(document.querySelector('article'),config),{checker,config});
 assert.strictEqual(errors.length===0,expected,name+':'+errors.join(';'));
 results.push({case:name,status:'passed',observedErrors:errors});
 }
 console.log(JSON.stringify({status:'passed',cases:results},null,2));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
