/* ZONE1-CUTOUT-GAP-027: browser geometry snapshots in 790px design coordinates. */
(function(global){
 const selectors=['.z1-point','.z1-cutout__photo','.z1-cutout__ground','.z1-cutout__copy','.z1-cutout__photos'];
 function capture(root){
  const scale=root.getBoundingClientRect().width/790;
  const rect=n=>{const r=n.getBoundingClientRect();return {top:r.top/scale,bottom:r.bottom/scale,left:r.left/scale,width:r.width/scale,height:r.height/scale}};
  const address=root.querySelector('.opener__address')||root.querySelector('.z1-cutout__opener');
  if(!address)throw Error('Missing opener');
  const points=[...root.querySelectorAll('.z1-point')];
  const nodes=selectors.flatMap(s=>[...root.querySelectorAll(s)].map((n,i)=>({key:s+':'+i,...rect(n)})));
  const cs=getComputedStyle(root);
  return {opener:rect(address),gap:points.length?Math.min(...points.map(n=>rect(n).top))-rect(address).bottom:null,nodes,anchors:Object.fromEntries(['photo-top','copy-top','fade-start','fade-end','ground-end'].map(k=>[k,parseFloat(cs.getPropertyValue('--cutout-'+k))]))};
 }
 function validate(before,after,target=80){
  const near=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1;
  const errors=[];if(after.gap===null)return {status:'not-applicable',errors};
  const delta=target-before.gap;
  if(!near(after.gap,target))errors.push('opener gap differs from target');
  for(const k of ['top','bottom'])if(!near(after.opener[k],before.opener[k]))errors.push('opener moved');
  if(before.nodes.length!==after.nodes.length)errors.push('content changed');
  before.nodes.forEach((n,i)=>{const a=after.nodes[i];if(!a||a.key!==n.key){errors.push('node mismatch');return}if(!near(a.top-n.top,delta))errors.push(n.key+' did not move with group');for(const k of ['width','height','left'])if(!near(a[k],n[k]))errors.push(n.key+' changed '+k)});
  for(const k of Object.keys(before.anchors))if(!near(after.anchors[k]-before.anchors[k],delta))errors.push(k+' did not move with group');
  return {status:errors.length?'failed':'passed',delta,errors};
 }
 const api={capture,validate};if(typeof module!=='undefined')module.exports=api;else global.Zone1CutoutGap=api;
})(typeof window!=='undefined'?window:globalThis);
