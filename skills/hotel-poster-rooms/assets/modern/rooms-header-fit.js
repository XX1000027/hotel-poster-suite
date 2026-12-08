/* ROOMS-NAME-FIT-015: modern conditional rows; no text rewriting. */
(()=>{
 async function fit(){
 await document.fonts.ready;
 const ctx=document.createElement('canvas').getContext('2d'),report=[];
 const bearing=n=>{const s=getComputedStyle(n);ctx.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;return ctx.measureText(n.textContent).actualBoundingBoxLeft||0;};
 for(const h of document.querySelectorAll('[data-style-variant="modern"] .room__header')){
  const n=h.querySelector('.room__name'),m=h.querySelector('.room__meta');if(!n||!m)continue;
  n.style.marginLeft=m.style.marginLeft='0px';delete h.dataset.needsReview;h.dataset.headerLines='1';
  const hs=getComputedStyle(h),available=h.clientWidth-parseFloat(hs.paddingLeft)-parseFloat(hs.paddingRight);
  let fits=false;
  for(const size of [32,30,28,26]){n.style.fontSize=size+'px';if(n.getBoundingClientRect().width+m.getBoundingClientRect().width+12<=available){fits=true;break;}}
  if(!fits){h.dataset.headerLines='2';for(const size of [32,30,28,26]){n.style.fontSize=size+'px';if(n.getBoundingClientRect().width<=available)break;}}
  // Align visible glyph edges, including opening brackets; do not use a fixed -.5em.
  const shift=bearing(n);n.style.marginLeft=shift+'px';
  if(!fits)m.style.marginLeft=bearing(m)+'px';
  if(n.getBoundingClientRect().width>available+.5||m.getBoundingClientRect().width>available+.5)h.dataset.needsReview='header-overflow';
  report.push({name:n.textContent,lines:Number(h.dataset.headerLines),fontSize:parseFloat(getComputedStyle(n).fontSize),availableWidth:available,nameWidth:n.getBoundingClientRect().width,metaWidth:m.getBoundingClientRect().width,opticalOffset:shift,needsReview:h.dataset.needsReview||null});
 }
 window.roomsHeaderReview=report;return report;
 }
 window.ModernRoomsHeader={fit};fit();
})();
