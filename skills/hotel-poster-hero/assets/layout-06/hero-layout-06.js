(()=>{
async function fit(hero){
 await document.fonts.ready;
 const bar=hero.querySelector('[data-slot="price-bar"]'),texts=bar.querySelectorAll('text'),left=texts[0],right=texts[1];
 const measure=(node,replace)=>{const clone=node.cloneNode(true);clone.style.visibility='hidden';bar.append(clone);replace(clone);const width=clone.getComputedTextLength();clone.remove();return width};
 const lp=(120-measure(left,n=>n.textContent='3天2晚'))/2;
 const rp=(150-measure(right,n=>n.querySelector('[data-slot="price"]').textContent='2490'))/2;
 const lw=left.getComputedTextLength()+2*lp,rw=right.getComputedTextLength()+2*rp,total=lw+rw,r=12;
 const paths=bar.querySelectorAll('path');
 paths[0].setAttribute('d',`M12 0 H${lw+12} V49 H12 Q0 49 0 37 V12 Q0 0 12 0`);
 paths[1].setAttribute('d',`M${lw+r} 0 H${total-r} Q${total} 0 ${total} 12 V37 Q${total} 49 ${total-r} 49 H${lw+r} Q${lw} 49 ${lw} 37 V12 Q${lw} 0 ${lw+r} 0`);
 left.setAttribute('x',lw/2);right.setAttribute('x',lw+rw/2);bar.setAttribute('transform',`translate(${(750-total)/2},351)`);
 bar.dataset.blackVisibleWidth=lw;bar.dataset.redWidth=rw;bar.dataset.leftPadding=lp;bar.dataset.rightPadding=rp;
const highlights=[...hero.querySelectorAll('[data-slot^="highlight-"]')];
 const groups=highlights.map(text=>{
  const group=text.parentElement,parens=[...group.querySelectorAll('text')].filter(n=>n.getAttribute('font-size')==='64');
  const label=text.textContent.trim();text.textContent=label;text.setAttribute('x','55');text.setAttribute('y','50');text.setAttribute('text-anchor','start');
  const w=text.getComputedTextLength();parens[1].querySelector('tspan').setAttribute('x',55+w+10);
  const star=group.querySelector('text[font-size="80"] tspan');star.setAttribute('x',55+w+40);star.setAttribute('y','66');
  const a=parens[0].getBBox(),b=parens[1].getBBox();text.setAttribute('text-anchor','middle');text.setAttribute('x',(a.x+a.width+b.x)/2);
  const t=text.getBBox();text.setAttribute('y',50+(a.y+a.height/2)-(t.y+t.height/2));return group;
 });
 if(groups.length){
  const host=groups[0].parentElement;host.setAttribute('transform','translate(0,0)');host.parentElement.setAttribute('transform','translate(0,864)');
  const boxes=groups.map(g=>g.getBBox()),sum=boxes.reduce((n,b)=>n+b.width,0),gap=groups.length>1?Math.min(64,Math.max(20,(710-sum)/(groups.length-1))):0,totalWidth=sum+gap*(groups.length-1);
  let cursor=(750-totalWidth)/2;groups.forEach((g,i)=>{g.setAttribute('transform',`translate(${cursor-boxes[i].x},0)`);cursor+=boxes[i].width+gap});
 }
 hero.dataset.ready='true';
}
window.HeroLayout06={fit,ready:Promise.all([...document.querySelectorAll('[data-html-hero-layout="html-hero-06"]')].map(fit))};
})();
