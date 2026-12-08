/* PACKAGE-A-ROOM-FIT-030: canonical runtime; preserve when composing an asset. */
(()=>{
  if(window.PackageARoomFit)return;
  const steps=[28,26,24];
  const bounds=n=>{const r=document.createRange();r.selectNodeContents(n);return r.getBoundingClientRect()};
  function fit(root){
    const names=[...root.querySelectorAll('.room-text')];
    if(!names.length)return;
    let chosen=null;
    for(const size of steps){
      names.forEach(n=>n.style.fontSize=size+'px');
      if(names.every(n=>{
        const p=n.parentElement,ps=getComputedStyle(p),ns=getComputedStyle(n);
        const width=p.clientWidth-parseFloat(ps.paddingLeft)-parseFloat(ps.paddingRight)-parseFloat(ns.paddingLeft)-parseFloat(ns.paddingRight);
        return [...n.children].every(line=>bounds(line).width<=width+0.25);
      })){chosen=size;break;}
    }
    root.dataset.packageRoomFitState=chosen===null?'overflow':'ready';
    names.forEach(n=>n.dataset.roomFitSize=String(chosen??24));
    root.dispatchEvent(new CustomEvent('package-room-fit',{detail:{size:chosen,overflow:chosen===null}}));
  }
  function run(){
    const roots=new Set([...document.querySelectorAll('.room-text')].map(n=>n.closest('[data-package-group]')||n.closest('[data-layout="A"]')||n.closest('.card')));
    roots.forEach(r=>{if(r)fit(r)});
  }
  let pending=false;
  const schedule=()=>{if(!pending){pending=true;requestAnimationFrame(()=>{pending=false;run()})}};
  window.PackageARoomFit={run,fit,steps};
  async function start(){
    await document.fonts.ready;run();
    window.addEventListener('resize',schedule);
    document.fonts.addEventListener('loadingdone',schedule);
    new MutationObserver(schedule).observe(document.body,{childList:true,subtree:true,characterData:true});
    const widths=new WeakMap();
    const observer=new ResizeObserver(entries=>{for(const e of entries){const w=e.contentRect.width;if(widths.get(e.target)!==w){widths.set(e.target,w);schedule()}}});
    document.querySelectorAll('.room-text').forEach(n=>observer.observe(n.parentElement));
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start,{once:true});else start();
})();
