/* PACKAGE-L-ROOM-FIT-035: preserve canonical runtime when composing Layout L. */
(()=>{
 if(window.PackageLRoomFit)return;
 const steps=[[28,42],[26,40],[24,38]];
 function fit(box){
  const p=box.querySelector('p');if(!p)return;
  let chosen=null;
  for(const [size,line] of steps){
   p.style.fontSize=size+'px';p.style.lineHeight=line+'px';p.style.letterSpacing='0px';
   const width=Math.min(464,p.getBoundingClientRect().width,box.clientWidth);
   const atoms=[...p.querySelectorAll('[data-room-name]')];
   if(atoms.length&&atoms.every(n=>n.getBoundingClientRect().width<=width+.25)&&p.scrollWidth<=width+1&&p.getBoundingClientRect().height<=box.clientHeight-24+.25){chosen=size;break;}
  }
  box.dataset.roomFitSize=String(chosen??24);box.dataset.roomFitState=chosen===null?'needs-review':'ready';
 }
 function run(){document.querySelectorAll('.single-price-roomlist__rooms').forEach(fit)}
 let pending=false;const schedule=()=>{if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;run()})}};
 window.PackageLRoomFit={fit,run,steps};
 async function start(){await document.fonts.ready;run();document.fonts.addEventListener('loadingdone',schedule);window.addEventListener('resize',schedule);
 new MutationObserver(schedule).observe(document.body,{subtree:true,childList:true,characterData:true});
 const widths=new WeakMap();const observer=new ResizeObserver(entries=>{for(const e of entries){const w=e.contentRect.width;if(widths.get(e.target)!==w){widths.set(e.target,w);schedule()}}});document.querySelectorAll('.single-price-roomlist__rooms').forEach(n=>observer.observe(n));
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
