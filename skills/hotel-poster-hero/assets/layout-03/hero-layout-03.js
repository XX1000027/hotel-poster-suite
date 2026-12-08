function fit(){const canvas=document.querySelector('.canvas');if(!canvas)return;const s=Math.min(1,innerWidth/790);canvas.style.width=790*s+'px';canvas.style.height=1100*s+'px';const hero=canvas.querySelector('.hero');hero.style.transformOrigin='top left';hero.style.transform=`scale(${s})`;}fit();addEventListener('resize',fit);
document.fonts.ready.then(()=>{const c=document.createElement('canvas').getContext('2d');document.querySelectorAll('[data-baseline]').forEach(n=>{const s=getComputedStyle(n);c.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;const m=c.measureText(n.textContent);const baseline=(parseFloat(s.lineHeight)-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent;n.style.top=(Number(n.dataset.baseline)-baseline)+'px';});sortHighlights03();alignOfferCenter();alignFourTitle();alignHighlightEnglish();alignLogo();document.documentElement.dataset.ready='true';});
function alignLogo(){
 const hero=document.querySelector('.hero');if(!hero)return;const logo=hero.querySelector('.hero__logo-flat');if(!logo)return;
 if(hero.dataset.storeMode==='single'){logo.style.bottom='auto';return;}
 const english=[...hero.querySelectorAll('.highlights-original text[id]')]
  .filter(n=>['oriental-esthetics','scenic-area','no-markup'].includes(n.id))
  .filter(n=>n.querySelector('tspan')?.textContent.trim() && getComputedStyle(n).display!=='none' && getComputedStyle(n).visibility!=='hidden');
 if(!logo||!english.length)return;
 const last=english.map(n=>n.querySelector('tspan')).sort((a,b)=>b.getBoundingClientRect().bottom-a.getBoundingClientRect().bottom)[0];
 const rect=hero.getBoundingClientRect(),scale=rect.width/790;
 logo.style.bottom=(1100-(last.getBoundingClientRect().bottom-rect.top)/scale)+'px';
}
addEventListener('resize',alignLogo);
document.fonts.addEventListener('loadingdone',alignLogo);

// Four-character asset: keep the original effect groups; align clear glyphs by column.
function alignFourTitle(){
 const hero=document.querySelector('.hero');if(hero.dataset.titleCount!=='4')return;
 const slots=[...hero.querySelectorAll('[data-title-slot]')],ctx=document.createElement('canvas').getContext('2d');
 for(const pair of [[0,1],[2,3]]){
  const entries=pair.map(i=>slots.find(g=>Number(g.dataset.titleSlot)===i)).filter(Boolean).map(g=>{
   if(!g.dataset.baseTransform)g.dataset.baseTransform=g.getAttribute('transform')||'';
   g.setAttribute('transform',g.dataset.baseTransform);
   const t=[...g.children].find(n=>n.tagName==='text'&&!n.hasAttribute('filter')),span=t.querySelector('tspan'),cs=getComputedStyle(t);
   ctx.font=`${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;const m=ctx.measureText(span.textContent);
   const center=Number(span.getAttribute('x'))+(m.actualBoundingBoxRight-m.actualBoundingBoxLeft)/2;
   return {g,x:new DOMPoint(center,0).matrixTransform(t.getCTM()).x,scale:t.getCTM().a};
  });if(entries.length!==2)continue;
  const center=(entries[0].x+entries[1].x)/2;
  entries.forEach(v=>v.g.setAttribute('transform',v.g.dataset.baseTransform+` translate(${(center-v.x)/v.scale},0)`));
 }
}

function alignHighlightEnglish(){
 const pairs=[['text-highlights03-25','oriental-esthetics'],['text-highlights03-27','scenic-area'],['text-highlights03-29','no-markup']];
 const ctx=document.createElement('canvas').getContext('2d');
 for(const [cnId,enId] of pairs){
  const cn=document.getElementById(cnId),en=document.getElementById(enId);
  if(!cn||!en)continue;
  const t=cn.querySelector('tspan'),et=en.querySelector('tspan');
  if(!t||!et)continue;
  const match=t.textContent.match(/[\p{Script=Han}0-9A-Za-z]/u);if(!match||!et.textContent)continue;
  const cs=getComputedStyle(cn),es=getComputedStyle(en);
  ctx.font=`${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
  const ink=t.getStartPositionOfChar(match.index).x-ctx.measureText(match[0]).actualBoundingBoxLeft;
  const local=new DOMPoint(ink,0).matrixTransform(t.getCTM()).matrixTransform(et.getCTM().inverse());
  ctx.font=`${es.fontWeight} ${es.fontSize} ${es.fontFamily}`;
  et.setAttribute('x',String(local.x+ctx.measureText(et.textContent[0]).actualBoundingBoxLeft));
 }
}
addEventListener('resize',alignHighlightEnglish);


function alignOfferCenter(){
 const hero=document.querySelector('.hero');if(!hero)return;
 const nodes=[...hero.querySelectorAll('.price>*')];if(!nodes.length)return;
 const scale=hero.getBoundingClientRect().width/790;if(!scale)return;
 const widths=nodes.map(n=>n.getBoundingClientRect().width/scale),gap=5;
 const center=395,total=widths.reduce((a,b)=>a+b,0)+gap*(nodes.length-1);
 let left=center-total/2;nodes.forEach((n,i)=>{n.style.left=left+'px';left+=widths[i]+gap;});
 for(const n of hero.querySelectorAll('.offer-label,.offer-rule')){
  n.style.left=(center-n.getBoundingClientRect().width/scale/2)+'px';
 }
}
addEventListener('resize',alignOfferCenter);
document.fonts.addEventListener('loadingdone',alignOfferCenter);
document.fonts.ready.then(()=>{
 const offer=document.querySelector('.hero .offer');if(!offer)return;
 new MutationObserver(()=>requestAnimationFrame(alignOfferCenter)).observe(offer,{subtree:true,childList:true,characterData:true});
});

window.HeroLayout03=Object.assign(window.HeroLayout03||{},{alignOfferCenter,setFourTitle(title){
 if(!/^[\p{Script=Han}]{4}$/u.test(title))throw new Error('Four-character title required');
 const hero=document.querySelector('.hero');if(hero.dataset.titleCount!=='4')throw new Error('Use four-character asset');
 hero.querySelectorAll('[data-title-slot]').forEach(g=>g.querySelectorAll('tspan').forEach(t=>t.textContent=[...title][Number(g.dataset.titleSlot)]));
 hero.dataset.visibleTitle=title;hero.querySelector('.title').setAttribute('aria-label',title);
 return document.fonts.ready.then(alignFourTitle);
}});
addEventListener('resize',alignFourTitle);

function sortHighlights03(){
 const pairs=[['text-highlights03-25','oriental-esthetics'],['text-highlights03-27','scenic-area'],['text-highlights03-29','no-markup']];
 const slots=pairs.map(p=>p.map(id=>document.getElementById(id)?.querySelector('tspan')))
  .filter(pair=>pair.every(n=>n && n.textContent.trim()));
 if(slots.length<2)return;
 const items=slots.map(([cn,en],i)=>({cn:cn.textContent,en:en.textContent,i,count:(cn.textContent.match(/\p{Script=Han}/gu)||[]).length})).sort((a,b)=>a.count-b.count||a.i-b.i);
 slots.forEach(([cn,en],i)=>{cn.textContent=items[i].cn;en.textContent=items[i].en;});
}

// Call after editing or removing highlight groups; retain the surviving source slots.
window.HeroLayout03.refreshHighlights=()=>document.fonts.ready.then(()=>{
 sortHighlights03();alignHighlightEnglish();alignLogo();
});
