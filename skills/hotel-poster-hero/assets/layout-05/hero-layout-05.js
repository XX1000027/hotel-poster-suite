// HERO-HTML-LAYOUT05-013: measurements belong to this Hero only.
(()=>{for(const hero of document.querySelectorAll('[data-html-hero-layout="html-hero-05"]')){
 if(hero.layout05)continue;
 const longName=hero.dataset.layoutVariant==='long-name-two-line';
 const exchange=hero.dataset.layoutVariant==='tongdui-two-line';
 const mixed=/^(?=.{2,60}$)(?=.*[A-Za-z㐀-鿿])[A-Za-z0-9㐀-鿿]+(?:[ ·&・-][A-Za-z0-9㐀-鿿]+)*$/;
 const byId=id=>hero.querySelector('[id="'+id+'"]');
 const groups=[byId('广东·惠州').parentElement,...[...hero.querySelectorAll('.highlight-en')].map(en=>en.parentElement)];
 const transforms=new Map(groups.map(n=>[n,n.getAttribute('transform')||'']));
 function setTitle(title){if(longName)throw new Error('Use setTitleLines for long-name-two-line');if(exchange ? !mixed.test(title) : (!/^[㐀-鿿]+(?:·[㐀-鿿]+)*$/.test(title)||(title.match(/[㐀-鿿]/g)||[]).length<5))throw new Error('Layout05 requires more than four Han characters');byId('text-ifwaaxh70h-7').querySelector('tspan').textContent=title;hero.dataset.visibleTitle=title;alignHero05();}
 function setScopeTitle(text){if(!exchange||!mixed.test(text))throw new Error('Invalid exchange scope title');byId('momoo-exchange-title').textContent=text;hero.dataset.scopeTitle=text;alignHero05();}
 function setTitleLines(lines){if(!longName||!Array.isArray(lines)||lines.length!==2||lines.some(t=>typeof t!=='string'||!t.trim())||!mixed.test(lines.join('')))throw new Error('Provide two semantic name lines');const spans=byId('text-ifwaaxh70h-7').querySelectorAll('tspan');lines.forEach((t,i)=>spans[i].textContent=t);hero.dataset.visibleTitle=lines.join('');alignHero05();}
 hero.layout05={refresh:alignHero05,setTitle,setScopeTitle,setTitleLines};
 document.fonts.ready.then(alignHero05);addEventListener('resize',alignHero05);
function alignHero05(){
 for(const [el,transform] of transforms)el.setAttribute("transform",transform);
 delete hero.dataset.highlightReview;
 delete hero.dataset.titleReview;
const ctx=document.createElement('canvas').getContext('2d');
function ink(el){const t=el.querySelector('tspan')||el,cs=getComputedStyle(el);ctx.font=`${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;const m=ctx.measureText(t.textContent);const y=Number(t.getAttribute('y'));return {top:y-m.actualBoundingBoxAscent,bottom:y+m.actualBoundingBoxDescent};}
const title=byId('text-ifwaaxh70h-7'),titleSpan=title.querySelector('tspan');
const titleLines=[...title.querySelectorAll('tspan')];
const titleWidth=()=>Math.max(...titleLines.map(n=>n.getComputedTextLength()));
let size=longName?78:100;title.setAttribute('font-size',size);while(titleWidth()>650&&size>36){size-=.5;title.setAttribute('font-size',size);}
for(const line of titleLines)line.setAttribute('x',(750-line.getComputedTextLength())/2);
if(titleWidth()>650)hero.dataset.titleReview='needs-review';else delete hero.dataset.titleReview;
if(exchange){const scope=byId('momoo-exchange-title');let z=Math.min(68,size*.78);scope.setAttribute('font-size',z);while(scope.getComputedTextLength()>650&&z>36){z-=.5;scope.setAttribute('font-size',z);}if(scope.getComputedTextLength()>650||z<size*.6)hero.dataset.titleReview='needs-review';}
const nights=byId('1-2晚'),unit=byId('元起'),number=byId('888');
unit.querySelector('tspan').setAttribute('x',nights.getComputedTextLength()+3+number.getComputedTextLength()+3);number.querySelector('tspan').setAttribute('x',nights.getComputedTextLength()+3);nights.parentElement.setAttribute('transform',`translate(${(750-(nights.getComputedTextLength()+number.getComputedTextLength()+unit.getComputedTextLength()+6))/2},${longName?310:266})`);
const target=ink(nights).bottom;
for(const el of [unit,number]){const t=el.querySelector('tspan');t.setAttribute('y',Number(t.getAttribute('y'))+target-ink(el).bottom);}
orderHighlights05();
alignHighlightColumns05();
for(const en of hero.querySelectorAll('.highlight-en')){const cn=en.previousElementSibling, t=ink(en);const box=cn.getBBox();en.setAttribute('x',box.x+box.width/2);en.setAttribute('y',Number(en.getAttribute('y'))+ink(cn).bottom+10-t.top);}
const addr=byId('广东·惠州'),pin=byId('形状结合'),bounds=pin.getBBox(),text=ink(addr);
pin.setAttribute('transform',`translate(0,${(text.top+text.bottom)/2-(bounds.y+bounds.height/2)})`);
const logo=hero.querySelector('.hero__logo');
const scale=Math.min(Number(logo.getAttribute('width'))/280,Number(logo.getAttribute('height'))/70);
const center=Number(logo.getAttribute('y'))+(Number(logo.getAttribute('height'))-70*scale)/2+35.0*scale;
const group=addr.parentElement;
const addressBox=addr.getBoundingClientRect();
const rootScale=hero.querySelector(':scope>svg').getBoundingClientRect().width/750;
const dx=(hero.querySelector(':scope>svg').getBoundingClientRect().left+712.4476*rootScale-addressBox.right)/rootScale;
group.setAttribute('transform',group.getAttribute('transform')+` translate(${dx},0)`);const point=new DOMPoint(0,(text.top+text.bottom)/2).matrixTransform(group.getCTM());const svg=hero.querySelector(':scope>svg');const logoTarget=new DOMPoint(0,center).matrixTransform(svg.getCTM());
const delta=(logoTarget.y-point.y)/group.getCTM().d-3;
group.setAttribute('transform',group.getAttribute('transform')+` translate(0,${delta})`);
updatePriceBand05();
hero.dataset.ready='true';
document.documentElement.dataset.layoutReady='true';
}

function alignHighlightColumns05(){
 const groups=[...hero.querySelectorAll('.highlight-en')].map(en=>({en,cn:en.previousElementSibling,group:en.parentElement}));
 groups.sort((a,b)=>a.cn.getBoundingClientRect().left-b.cn.getBoundingClientRect().left);
 const scale=hero.querySelector(':scope>svg').getBoundingClientRect().width/750;
 const origin=hero.querySelector(':scope>svg').getBoundingClientRect().left;
 const widths=groups.map(g=>Math.max(g.cn.getBBox().width,g.en.getBBox().width));
 const side=Math.max(widths[0],widths[2]);
 const centers=[32+side/2,375,718-side/2];
 groups.forEach((g,i)=>{const r=g.cn.getBoundingClientRect();const dx=centers[i]-((r.left+r.right)/2-origin)/scale;g.group.setAttribute('transform',(g.group.getAttribute('transform')||'')+` translate(${dx},0)`);});
 if(widths[1]/2+side+16>343)hero.dataset.highlightReview='needs-review';
}

function updatePriceBand05(){
 const ns='http://www.w3.org/2000/svg',svg=hero.querySelector(':scope>svg');
 let gradient=svg.querySelector('#price-band-gradient');
 if(!gradient){gradient=document.createElementNS(ns,'linearGradient');gradient.id='price-band-gradient';gradient.setAttribute('x1','0%');gradient.setAttribute('x2','100%');
 for(const [offset,opacity] of [['0%',exchange?'.60':'.38'],['65%',exchange?'.40':'.22'],['100%','0']]){const stop=document.createElementNS(ns,'stop');stop.setAttribute('offset',offset);stop.setAttribute('stop-color','var(--hero-price-band-color, #e8e0d9)');stop.setAttribute('stop-opacity',opacity);gradient.append(stop);}svg.querySelector('defs').append(gradient);}
 const group=byId('888').parentElement;
 const boxes=['1-2晚','888','元起'].map(id=>byId(id).getBBox());
 const left=Math.min(...boxes.map(b=>b.x)),right=Math.max(...boxes.map(b=>b.x+b.width));
 let rect=group.querySelector('[data-price-band]');
 if(!rect){rect=document.createElementNS(ns,'rect');rect.setAttribute('data-price-band','');rect.setAttribute('aria-hidden','true');group.prepend(rect);}
 for(const [key,value] of Object.entries({x:left-12,y:6,width:right-left+24,height:48,fill:'url(#price-band-gradient)'}))rect.setAttribute(key,value);
}

function orderHighlights05(){
 const slots=[...hero.querySelectorAll('.highlight-en')].map(en=>({cn:en.previousElementSibling.querySelector('tspan'),en}));
 if(slots.length!==3)return;
 slots.sort((a,b)=>a.cn.getBoundingClientRect().left-b.cn.getBoundingClientRect().left);
 const items=slots.map(({cn,en})=>({cn:cn.textContent,en:en.textContent,count:[...cn.textContent.replace(/[^\p{L}\p{N}]/gu,'')].length}));
 const pairs=[[0,2],[0,1],[1,2]].sort((a,b)=>Math.abs(items[a[0]].count-items[a[1]].count)-Math.abs(items[b[0]].count-items[b[1]].count));
 const [left,right]=pairs[0],middle=[0,1,2].find(i=>i!==left&&i!==right);
 [left,middle,right].forEach((j,i)=>{slots[i].cn.textContent=items[j].cn;slots[i].en.textContent=items[j].en;});
}

}})();
