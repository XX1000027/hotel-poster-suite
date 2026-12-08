/* HERO-HTML-LAYOUT08-019: authored semantic lines, never guessed or truncated. */
(()=>{
 const selector='[data-html-hero-layout="html-hero-08"]';
 const count=s=>[...new Intl.Segmenter('zh',{granularity:'grapheme'}).segment(s)].length;
 const lines=root=>[...root.querySelectorAll('.hero08__title-line')];
 function validate(root){
  const errors=[],title=root.querySelector('.hero08__title'),text=root.querySelector('.hero08__title-text'),canvas=root.querySelector('.hero08__canvas'),ls=lines(root);
  if(!title||!text||!canvas)return ['title-structure'];
  const scale=canvas.getBoundingClientRect().width/790,c=canvas.getBoundingClientRect();
  if(ls.length<1||ls.length>2)errors.push('title-line-count');
  if(!root.dataset.visibleTitle||ls.map(n=>n.textContent).join('')!==root.dataset.visibleTitle||text.textContent!==root.dataset.visibleTitle)errors.push('title-mismatch');
  for(const n of ls){
   if(!n.textContent.trim()||count(n.textContent)>7)errors.push('title-line-length');
   if(n.querySelector('br')||n.getBoundingClientRect().height>parseFloat(getComputedStyle(n).lineHeight)*scale+1)errors.push('title-line-wrap');
   if(n.getBoundingClientRect().width>650*scale+.5)errors.push('title-overflow');
   if(['fontSize','fontWeight','fontFamily'].some(k=>getComputedStyle(n)[k]!==getComputedStyle(title)[k]))errors.push('title-line-style');
  }
  if(parseFloat(getComputedStyle(title).fontSize)<72)errors.push('title-too-small');
  if(ls.length===2&&parseFloat(getComputedStyle(title).fontSize)>100)errors.push('two-line-title-too-large');
  if(ls.length===2&&title.getBoundingClientRect().height>216*scale+.5)errors.push('two-line-title-too-tall');
  const offer=root.querySelector('.hero08__offer');
  if(!offer)errors.push('price-missing');
  else if(offer.getBoundingClientRect().width>650*scale+.5)errors.push('price-overflow');
  if(offer&&offer.getBoundingClientRect().top<title.getBoundingClientRect().bottom+15*scale)errors.push('title-price-gap');
  const fade=root.querySelector('.hero08__fade'),mode=root.dataset.bottomFade;
  if(!['on','off'].includes(mode))errors.push('fade-mode');
  else if(!fade||(mode==='off')!==(getComputedStyle(fade).display==='none'))errors.push('fade-state');
  else if(mode==='on'&&(!getComputedStyle(fade).backgroundImage.includes('linear-gradient')||getComputedStyle(fade).visibility==='hidden'||Number(getComputedStyle(fade).opacity)===0))errors.push('fade-state');
  for(const el of root.querySelectorAll('.hero08__title-line,.hero08__offer,.hero08__english,.hero08__chinese')){
   if(!el.textContent.trim())continue;const r=el.getBoundingClientRect();
   if(r.left<c.left-.5||r.right>c.right+.5||r.top<c.top-.5||r.bottom>c.bottom+.5)errors.push('content-overflow');
   if(el.scrollWidth>el.clientWidth+1)errors.push('text-overflow');
  }
  return [...new Set(errors)];
 }
 async function fit(root){
  await document.fonts.ready;root.style.setProperty('--hero08-scale',root.clientWidth/790);
  const title=root.querySelector('.hero08__title'),ls=lines(root);root.dataset.titleLineCount=ls.length;
  if(title){let size=ls.length===2?100:128;title.style.fontSize=size+'px';while((ls.some(n=>n.getBoundingClientRect().width>650*root.clientWidth/790+.25)||(ls.length===2&&title.getBoundingClientRect().height>216*root.clientWidth/790+.5))&&size>72){title.style.fontSize=--size+'px'}}
  const errors=validate(root);root.dataset.layoutStatus=errors.length?'error':'ready';root.dataset.layoutErrors=errors.join(',');return errors;
 }
 async function setTitle(root,values){
  if(!Array.isArray(values)||!values.every(s=>typeof s==='string'))throw new TypeError('Provide authored semantic title lines');
  root.dataset.visibleTitle=values.join('');const text=root.querySelector('.hero08__title-text');text.replaceChildren(...values.map(s=>{const n=document.createElement('span');n.className='hero08__title-line';n.textContent=s;return n}));return fit(root);
 }
 const roots=[...document.querySelectorAll(selector)];
 window.HeroLayout08={fit,validate,setTitle,ready:Promise.all(roots.map(fit))};
 roots.forEach(root=>new ResizeObserver(()=>fit(root)).observe(root));
})();
