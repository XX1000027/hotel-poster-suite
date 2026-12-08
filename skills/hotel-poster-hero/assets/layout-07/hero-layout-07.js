// Single-property composition omits the exchange badge entirely.
const layout07Root=document.querySelector('[data-html-hero-layout="html-hero-07"]');
if(layout07Root?.dataset.offerMode!=='exchange')layout07Root?.querySelector('.exchange')?.remove();
document.getElementById('bg')?.addEventListener('input',e=>document.querySelector('.hero').style.setProperty('--hero-bg',e.target.value));

async function alignExchangeBadge(){
 await document.fonts.ready;
 const hero=document.querySelector('.hero'),art=hero.querySelector('.title-art'),badge=hero.querySelector('.exchange');
 if(!badge || badge.hidden)return;
 const last=art.querySelector('[data-title-slot="char-3"]');
 if(!last)return;
 const bounds=last.getBBox(),point=art.createSVGPoint();
 point.x=bounds.x;point.y=bounds.y+bounds.height;
 const bottom=point.matrixTransform(last.getScreenCTM()).y;
 badge.style.top=(bottom-hero.getBoundingClientRect().top-badge.getBoundingClientRect().height)+'px';
 const shi=art.querySelector('[data-title-slot="char-2"]'),shiBounds=shi.getBBox(),center=art.createSVGPoint();
 center.x=shiBounds.x+shiBounds.width/2;center.y=shiBounds.y;
 const centerX=center.matrixTransform(shi.getScreenCTM()).x;
 badge.style.left=(centerX-hero.getBoundingClientRect().left-badge.getBoundingClientRect().width/2)+'px';
}
alignExchangeBadge();window.addEventListener('resize',alignExchangeBadge);
document.querySelector('.exchange')?.addEventListener('input',alignExchangeBadge);


async function alignPriceGlyphs(){
 await document.fonts.ready;
 const parts=[...document.querySelectorAll('.price>span')];
 parts.forEach(el=>el.style.transform='none');
 const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d');
 const metrics=parts.map(el=>{const cs=getComputedStyle(el);ctx.font=`${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;const m=ctx.measureText(el.textContent);return {el,cs,m};});
 // Period and unit share a single typography/baseline; fit the numeral visually to their glyph bottom.
 const ref=metrics[0],num=metrics[1];
 function glyphBottom(item){const r=item.el.getBoundingClientRect();const size=parseFloat(item.cs.fontSize),line=parseFloat(item.cs.lineHeight);const ascent=item.m.fontBoundingBoxAscent??size*.85,descent=item.m.fontBoundingBoxDescent??size*.15;return r.top+(line-ascent-descent)/2+ascent+(item.m.actualBoundingBoxDescent||0);}
 num.el.style.transform=`translateY(${glyphBottom(ref)-glyphBottom(num)}px)`;
}
alignPriceGlyphs();document.querySelector('.price').addEventListener('input',alignPriceGlyphs);window.addEventListener('resize',alignPriceGlyphs);


async function centerLocationDivider(){
 await document.fonts.ready;
 const group=document.querySelector('.location'),upper=group.querySelector('.province'),lower=group.querySelector('.city'),line=group.querySelector('.location-divider');
 const context=document.createElement('canvas').getContext('2d');
 function inkBox(el){
  const style=getComputedStyle(el),r=el.getBoundingClientRect();
  context.font=`${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
  const m=context.measureText(el.textContent),size=parseFloat(style.fontSize),height=parseFloat(style.lineHeight);
  const ascent=m.fontBoundingBoxAscent??size*.85,descent=m.fontBoundingBoxDescent??size*.15;
  const baseline=r.top+(height-ascent-descent)/2+ascent;
  return {top:baseline-m.actualBoundingBoxAscent,bottom:baseline+m.actualBoundingBoxDescent};
 }
 const a=inkBox(upper),b=inkBox(lower);
 line.style.top=((a.bottom+b.top)/2-group.getBoundingClientRect().top-.5)+'px';
}
centerLocationDivider();window.addEventListener('resize',centerLocationDivider);
document.querySelector('.location').addEventListener('input',centerLocationDivider);


document.querySelectorAll('[data-theme-color]').forEach(input=>input.addEventListener('input',()=>{
 const hero=document.querySelector('.hero'),key=input.dataset.themeColor;hero.style.setProperty('--'+key,input.value);
 const rgb=input.value.slice(1).match(/../g).map(x=>parseInt(x,16)).join(' ');
 if(key==='poster-ground')hero.style.setProperty('--ground-rgb',rgb);
 if(key==='location-ink')hero.style.setProperty('--location-rgb',rgb);
}));


window.HeroLayout07={
 async setTitle({mainTitle,english=[],variant="compact",characterOffsets={}}){
  const chars=Array.from(mainTitle).filter(c=>c!=='·');
  if(chars.length!==4)throw new Error('Layout07 requires four title characters');
  await document.fonts.ready;
  const svg=document.querySelector('.title-art');
  for(const [key,value] of [...chars.map((c,i)=>['char-'+i,c]),...english.map((c,i)=>['english-'+i,c])]){
   const old=svg.querySelector('[data-title-slot="'+key+'"]');if(!old)continue;
   const b=old.dataset.slotBox?JSON.parse(old.dataset.slotBox):old.getBBox();
   const box={x:b.x,y:b.y,width:b.width,height:b.height};
   const t=document.createElementNS('http://www.w3.org/2000/svg','text');
   t.setAttribute('data-title-slot',key);t.dataset.slotBox=JSON.stringify(box);
   t.setAttribute('font-family',key.startsWith('char')?'SiyinSong':'Georgia');t.setAttribute('font-size','100');
   t.setAttribute('fill',key.startsWith('char')?'var(--title-ink)':'var(--english-ink)');t.textContent=value;old.replaceWith(t);
   const n=t.getBBox(),scale=Math.min(box.width/n.width,box.height/n.height);
   t.setAttribute('transform',`translate(${box.x+(box.width-n.width*scale)/2-n.x*scale} ${box.y+(box.height-n.height*scale)/2-n.y*scale}) scale(${scale})`);
  }
  if(variant==='compact'){
   svg.style.left='24px';svg.style.top='54px';svg.style.width='390px';
   const ctx=document.createElement('canvas').getContext('2d');
   function place(key,top){
    const t=svg.querySelector('[data-title-slot="'+key+'"]');if(!t)return top||0;
    const box=JSON.parse(t.dataset.slotBox),cn=key.startsWith('char');
    t.removeAttribute('transform');t.setAttribute('font-size',cn?'100':'24');
    t.setAttribute('letter-spacing',cn?'0':'2');
    const raw=t.getBBox(),scale=cn?100/raw.height:1;
    ctx.font=cn?'400 100px SiyinSong':'400 24px Georgia';
    const ink=ctx.measureText(t.textContent),height=ink.actualBoundingBoxAscent+ink.actualBoundingBoxDescent;
    const y=top??box.y+(box.height-height*scale)/2;
    const shift=characterOffsets[key]||0;
    t.setAttribute('transform',`translate(${box.x+(box.width-raw.width*scale)/2-raw.x*scale+shift} ${y+ink.actualBoundingBoxAscent*scale}) scale(${scale})`);
    return y+height*scale;
   }
   const a=place('char-0'),b=place('english-0',a+4);place('char-2',b+5);
   const c=place('char-1'),d=place('english-1',c+4);place('char-3',d+5);
  }else{svg.style.removeProperty('left');svg.style.removeProperty('top');svg.style.removeProperty('width');}
  svg.setAttribute('aria-label',mainTitle+' '+english.join(' '));
  await alignExchangeBadge();
 }
};
