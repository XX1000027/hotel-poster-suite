(async()=>{await document.fonts.ready;
 // Count visible letters/numbers; punctuation and decorative brackets do not affect symmetry.
 function orderHighlights(group){
   if(!group)return;
   const items=[...group.children];if(items.length!==3)return;
   const count=n=>[...(n.querySelector('.hero__highlight-cn')?.textContent||'').replace(/[^\p{L}\p{N}]/gu,'')].length;
   const sizes=items.map(count);
   // Prefer the existing endpoints on ties; preserve relative order of the chosen pair.
   const pairs=[[0,2],[0,1],[1,2]];
   pairs.sort((a,b)=>Math.abs(sizes[a[0]]-sizes[a[1]])-Math.abs(sizes[b[0]]-sizes[b[1]]));
   const [left,right]=pairs[0],middle=[0,1,2].find(i=>i!==left&&i!==right);
   [left,middle,right].forEach(i=>group.appendChild(items[i]));
 }
 window.HeroLayout01={orderHighlights};
 orderHighlights(document.querySelector('.hero__highlights'));
 const highlights=document.querySelector('.hero__highlights');
 if(highlights){
  const items=[...highlights.children],fitCtx=document.createElement('canvas').getContext('2d');
  const measure=(n,size,brackets=false)=>{const cs=getComputedStyle(n);fitCtx.font=`${cs.fontWeight} ${size}px ${cs.fontFamily}`;const t=brackets?'（'+n.textContent+'）':n.textContent;return fitCtx.measureText(t).width+(parseFloat(cs.letterSpacing)||0)*t.length;};
  let size=30,widths=[];
  for(;size>=28;size--){widths=items.map(n=>measure(n.querySelector('.hero__highlight-cn'),size,true)+12);if((items.length===3?2*Math.max(widths[0],widths[2])+widths[1]:widths.reduce((a,b)=>a+b,0))<=highlights.clientWidth)break;}
  size=Math.max(28,size);
  if(items.length===3){
   const side=Math.max(widths[0],widths[2]);
   const middle=Math.max(widths[1],highlights.clientWidth-2*side);
   const total=side*2+middle;
   highlights.style.gridTemplateColumns=`${side/total*100}% ${middle/total*100}% ${side/total*100}%`;
  }else{highlights.style.gridTemplateColumns=`repeat(${items.length},minmax(0,1fr))`;}
  for(const item of items){const cn=item.querySelector('.hero__highlight-cn'),en=item.querySelector('.hero__highlight-en');cn.style.fontSize=size+'px';en.style.fontSize='16px';
   cn.style.whiteSpace='nowrap';
   if(measure(cn,size,true)>item.clientWidth){highlights.dataset.needsReview='highlight-overflow';}
   if(measure(en,16)>item.clientWidth){en.style.whiteSpace='normal';en.style.overflowWrap='break-word';}
  }
 }
 const frame=document.querySelector('.hero__frame'),title=document.querySelector('.hero__frame-title');let style=getComputedStyle(title);
 for(const size of [120,116,112,108,104,100,96,92,88,84,80,76,72,68,64]){title.style.fontSize=size+'px';title.querySelectorAll('span').forEach(n=>n.style.lineHeight=size+'px');if(title.getBoundingClientRect().width<=600)break;}
 style=getComputedStyle(title);
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');ctx.font=`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;ctx.textBaseline='alphabetic';
 const text=title.textContent,tracking=parseFloat(style.letterSpacing)||0;
 let advance=0,min=Infinity,max=-Infinity,ascent=0,descent=0;
 for(const char of text){const m=ctx.measureText(char);min=Math.min(min,advance-m.actualBoundingBoxLeft);max=Math.max(max,advance+m.actualBoundingBoxRight);ascent=Math.max(ascent,m.actualBoundingBoxAscent);descent=Math.max(descent,m.actualBoundingBoxDescent);advance+=m.width+tracking;}
 const fontAscent=ctx.measureText(text).fontBoundingBoxAscent??ascent,fontDescent=ctx.measureText(text).fontBoundingBoxDescent??descent;
 const lineHeight=parseFloat(style.lineHeight);const y=(lineHeight-fontAscent-fontDescent)/2+fontAscent-ascent;
 let x=min,w=max-min,h=ascent+descent;
 if(title.children.length){
  const first=title.firstElementChild,last=title.lastElementChild;
  ctx.font=`${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
  x=first.offsetLeft-ctx.measureText(first.textContent).actualBoundingBoxLeft;
  w=last.offsetLeft+ctx.measureText(last.textContent).actualBoundingBoxRight-x;
 }
 const priceBox=document.querySelector('.hero__price');
 for(const el of priceBox.children){
  const c=getComputedStyle(el);ctx.font=`${c.fontWeight} ${c.fontSize} ${c.fontFamily}`;
  const m=ctx.measureText(el.textContent),fa=m.fontBoundingBoxAscent,fd=m.fontBoundingBoxDescent;
  const baseline=(parseFloat(c.lineHeight)-fa-fd)/2+fa;
  const bottom=el.offsetTop+baseline+m.actualBoundingBoxDescent;
  el.style.transform=`translateY(${38-bottom}px)`;
  el.dataset.inkBottom='38';
 }
 // Four rules use the current text's measured ink, not the reference title's fixed width.
 const set=(selector,values)=>Object.assign(frame.querySelector(selector).style,values);
 set('.hero__line--h-top',{left:(x-88)+'px',top:y+'px',width:(w+88)+'px'});
 set('.hero__line--h-bottom',{left:x+'px',top:(y+h)+'px',width:(w+68)+'px'});
 set('.hero__line--v-left',{left:x+'px',top:y+'px',height:(h+69)+'px'});
 set('.hero__line--v-right',{left:(x+w)+'px',top:(y-66)+'px',height:(h+66)+'px'});
 const addr=frame.querySelector('.hero__frame-loc');addr.style.left=(x+w-(document.querySelector('.hero--hotel')?10:12))+'px';addr.style.right='auto';addr.style.bottom='auto';addr.style.top=(y-40)+'px';addr.style.transform='translateX(-100%)';
 // Preserve the reference last-glyph gap, compensating font side bearings.
 const addrStyle=getComputedStyle(addr);ctx.font=`${addrStyle.fontWeight} ${addrStyle.fontSize} ${addrStyle.fontFamily}`;
 const last=[...addr.textContent.trim()].at(-1)||'';
 const lastMetric=ctx.measureText(last),referenceMetric=ctx.measureText('林');
 const bearingDelta=(lastMetric.width-lastMetric.actualBoundingBoxRight)-(referenceMetric.width-referenceMetric.actualBoundingBoxRight);
 addr.style.left=(parseFloat(addr.style.left)+bearingDelta)+'px';
 // Keep title, price and guide related after font fitting or title movement.
 const hero=frame.closest('.hero'),heroStyle=getComputedStyle(hero);
 const gap=parseFloat(heroStyle.getPropertyValue('--hero-price-gap'))||34;
 priceBox.style.top=(frame.offsetTop+title.offsetHeight+gap)+'px';
 const guide=hero.querySelector('.hero__guide');
 if(guide)guide.style.top=(priceBox.offsetTop+priceBox.offsetHeight+(parseFloat(heroStyle.getPropertyValue('--hero-guide-gap'))||19))+'px';
 frame.dataset.titleInk=JSON.stringify([x,y,w,h]);document.documentElement.dataset.heroReady='true';
})();
