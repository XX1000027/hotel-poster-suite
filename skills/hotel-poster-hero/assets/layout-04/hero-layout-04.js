// HERO-HTML-LAYOUT04-012: scope all measurements to this Hero.
(()=>{for(const hero of document.querySelectorAll('[data-html-hero-layout="html-hero-04"]')){
 if(hero.layout04)continue;
 const byId=id=>hero.querySelector('[id="'+id+'"]');
 function fit(){const frame=hero.parentElement;if(!frame.hasAttribute('data-layout04-frame'))return;const s=Math.min(1,innerWidth/790);frame.style.width=790*s+'px';frame.style.height=1000*s+'px';hero.style.transform=`scale(${s})`;}
 function refresh(){fit();sortVerticalHighlights04();alignPrice04();alignPriceLocation04();fitHighlights04();alignHighlightEnglish();hero.dataset.ready='true';}
 function setTitle(title){if(!/^[㐀-鿿]{3}$/.test(title))throw new Error('Layout04 requires exactly three Han characters');
 [...title].forEach((char,i)=>hero.querySelectorAll('[data-title-index="'+i+'"] tspan').forEach(n=>n.textContent=char));hero.dataset.visibleTitle=title;hero.dataset.titleCount='3';hero.querySelector('svg').setAttribute('aria-label',title);refresh();}
 hero.layout04={refresh,setTitle};addEventListener('resize',refresh);
 document.fonts.ready.then(()=>{refresh();document.documentElement.dataset.ready='true';});
function alignHighlightEnglish(){
 const pairs=[['text-68lg2pjz37-23','oriental-esthetics'],['text-68lg2pjz37-25','scenic-area'],['text-68lg2pjz37-27','no-markup']];
 const ctx=document.createElement('canvas').getContext('2d');
 function rightInset(text,excludeClosing=false){
  const st=getComputedStyle(text);ctx.font=`${st.fontWeight} ${st.fontSize} ${st.fontFamily}`;
  const chars=Array.from(text.textContent.trim()),tracking=parseFloat(st.letterSpacing)||0;let suffix=0;
  if(excludeClosing&&/[）)]/.test(chars.at(-1))){const closing=chars.pop();suffix=ctx.measureText(closing).width+tracking;}
  const m=ctx.measureText(chars.at(-1));return suffix+m.width-m.actualBoundingBoxRight+tracking;
 }
 for(const [cnId,enId] of pairs){
  const cn=byId(cnId),en=byId(enId);
  const use=[...hero.querySelectorAll('use')].find(n=>(n.getAttribute('href')||n.getAttribute('xlink:href'))==='#'+cnId&&!n.hasAttribute('filter'));
  if(!cn||!en||!use||!cn.textContent.trim()||!en.textContent.trim())continue;
  const a=use.getBBox(),b=en.getBBox();
  const target=new DOMPoint(a.x+a.width-rightInset(cn,true),a.y).matrixTransform(use.getScreenCTM()).matrixTransform(en.getScreenCTM().inverse());
  const span=en.querySelector('tspan');span.setAttribute('x',Number(span.getAttribute('x'))+target.x-(b.x+b.width-rightInset(en)));
 }
}

function alignPrice04(){
 const ids=['头图-晚数','头图-价格','元起'],nodes=ids.map(id=>byId(id));
 const ctx=document.createElement('canvas').getContext('2d');let x=0,target;
 for(const n of nodes){const t=n.querySelector('tspan'),cs=getComputedStyle(n);ctx.font=`${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;const m=ctx.measureText(t.textContent);if(target===undefined)target=Number(t.getAttribute('y'))+m.actualBoundingBoxDescent;t.setAttribute('x',x);t.setAttribute('y',target-m.actualBoundingBoxDescent);x+=n.getComputedTextLength()+3;}
}

function alignPriceLocation04(){
 const address=byId('YUNNAN·LIJIANG');
 const nodes=['头图-晚数','头图-价格','元起'].map(id=>byId(id));
 if(!address||nodes.some(n=>!n))return;
 const boxes=nodes.map(n=>n.getBoundingClientRect());
 const center=(Math.min(...boxes.map(b=>b.left))+Math.max(...boxes.map(b=>b.right)))/2;
 const local=new DOMPoint(center,boxes[0].top).matrixTransform(address.getScreenCTM().inverse());
 address.setAttribute('text-anchor','middle');
 address.querySelector('tspan').setAttribute('x',local.x);
}

function fitHighlights04(){
 // Width is a photo-specific allowance, not automatic subject recognition.
 delete hero.dataset.highlightReview;
 const width=Number(hero.dataset.highlightMaxWidth||210);
 const ids=['text-68lg2pjz37-23','text-68lg2pjz37-25','text-68lg2pjz37-27'];
 for(const id of ids){const text=byId(id);if(!text||!text.textContent.trim())continue;let size=28;
 text.setAttribute('font-size',size);
 while(text.getComputedTextLength()>width&&size>24){size-=.5;text.setAttribute('font-size',size);}
 if(text.getComputedTextLength()>width)hero.dataset.highlightReview='needs-review';
 }
}

function sortVerticalHighlights04(){
 const pairs=[['text-68lg2pjz37-23','oriental-esthetics'],['text-68lg2pjz37-25','scenic-area'],['text-68lg2pjz37-27','no-markup']];
 const slots=pairs.filter(([cn,en])=>byId(cn)?.textContent.trim() && byId(en)?.textContent.trim() && [...hero.querySelectorAll('use')].some(n=>(n.getAttribute('href')||n.getAttribute('xlink:href'))==='#'+cn))
  .map(([cn,en])=>[byId(cn)?.querySelector('tspan'),byId(en)?.querySelector('tspan')])
  .filter(pair=>pair.every(Boolean));
 const items=slots.map(([cn,en],index)=>({cn:cn.textContent,en:en.textContent,index,count:(cn.textContent.match(/\p{Script=Han}/gu)||[]).length})).sort((a,b)=>a.count-b.count||a.index-b.index);
 slots.forEach(([cn,en],i)=>{cn.textContent=items[i].cn;en.textContent=items[i].en;});
}

}})();
