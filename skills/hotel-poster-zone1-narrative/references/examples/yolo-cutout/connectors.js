document.fonts.ready.then(()=>{
 const root=document.querySelector('.z1-cutout'),svg=root.querySelector('.z1-cutout__connections'),origin=root.getBoundingClientRect();
 const ctx=document.createElement('canvas').getContext('2d');
 function ink(el){const rect=el.getBoundingClientRect(),s=getComputedStyle(el);ctx.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;const m=ctx.measureText(el.textContent),lh=parseFloat(s.lineHeight),fa=m.fontBoundingBoxAscent||parseFloat(s.fontSize)*.8,fd=m.fontBoundingBoxDescent||parseFloat(s.fontSize)*.2;const baseline=rect.top+(lh-fa-fd)/2+fa;return {left:rect.left+(rect.width-m.width)/2-m.actualBoundingBoxLeft,right:rect.left+(rect.width-m.width)/2+m.actualBoundingBoxRight,top:baseline-m.actualBoundingBoxAscent,bottom:baseline+m.actualBoundingBoxDescent};}
 const boxes=[...root.querySelectorAll('.z1-point')].map(n=>{const b=[...n.children].map(ink);return {l:Math.min(...b.map(x=>x.left))-origin.left,r:Math.max(...b.map(x=>x.right))-origin.left,y:(Math.min(...b.map(x=>x.top))+Math.max(...b.map(x=>x.bottom)))/2-origin.top};});
 svg.replaceChildren();
 [[0,1],[1,2]].forEach(([a,b])=>{const x1=boxes[a].r+3,x2=boxes[b].l-3,y1=boxes[a].y,y2=boxes[b].y;const line=document.createElementNS('http://www.w3.org/2000/svg','line');const length=Math.hypot(x2-x1,y2-y1),n=Math.max(2,Math.round(length/10)),dash=length/(2*n-1);Object.entries({x1,y1,x2,y2,stroke:'#747672','stroke-width':1,'stroke-dasharray':`${dash} ${dash}`}).forEach(([k,v])=>line.setAttribute(k,v));svg.append(line);});
});
