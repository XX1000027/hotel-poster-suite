function fit(){const s=Math.min(1,innerWidth/790);const canvas=document.querySelector('.canvas');if(!canvas)return;canvas.style.width=790*s+'px';canvas.style.height=930*s+'px';const hero=document.querySelector('.hero');hero.style.transformOrigin='top left';hero.style.transform=`scale(${s})`;}fit();addEventListener('resize',fit);
document.fonts.ready.then(()=>{const c=document.createElement('canvas').getContext('2d');positionTitle();const places=[...document.querySelectorAll('.place')];if(places.some(n=>n.getBoundingClientRect().width>140))places.forEach(n=>n.style.top='-24px');const nodes=[...document.querySelectorAll('.price>*')];const bottoms=nodes.map(n=>{const s=getComputedStyle(n);c.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;const m=c.measureText(n.textContent);return (parseFloat(s.fontSize)-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxDescent-m.actualBoundingBoxDescent;});const target=Math.max(...bottoms);nodes.forEach((n,i)=>n.style.top=(bottoms[i]-target)+'px');balanceTitleSpacing();document.documentElement.dataset.ready='true';});

// Explicit slots prevent accidental truncation of a hotel's full name.
window.HeroLayout02={
  setTitle({mainTitle,middleText=''}){
    const chars=Array.from(mainTitle.trim());
    if(!/^[\p{Script=Han}]{2,3}$/u.test(chars.join('')))throw new Error('Layout 02主标题须为2或3个汉字；后续文案请放入middleText。');
    const hero=document.querySelector('.hero');
    hero.dataset.titleCount=String(chars.length);
    const upper=hero.querySelector('.character.first');upper.replaceChildren(...chars.slice(0,-1).map(char=>{const span=document.createElement('span');span.textContent=char;return span;}));
    hero.querySelector('.character.last').textContent=chars.at(-1);
    const middle=hero.querySelector('.hotel');
    middle.textContent=middleText ? `（${middleText}）` : '';
    hero.setAttribute('aria-label',[mainTitle,middleText].filter(Boolean).join('，'));
    document.fonts.ready.then(()=>{positionTitle();balanceTitleSpacing();});
  },
  splitTitle(fullTitle){
    const match=fullTitle.trim().match(/^([\p{Script=Han}]{2})[·・](.+)$/u);
    if(!match)throw new Error('请明确指定mainTitle与middleText，不自动截断无分隔符的完整名称。');
    return {mainTitle:match[1],middleText:match[2]};
  }
};

// Measure visible glyphs, including both location labels and the English subtitle.
function balanceTitleSpacing(){
 const hero=document.querySelector('.hero');
 const group=hero.querySelector('.title-group');
 // Measure at original scale, then transform the whole composition once.
 group.style.transform='none';
 fitMiddleRules();
 const upper=hero.querySelector('.character.first'),lower=hero.querySelector('.character.last');
 const open=hero.querySelector('.quote.open'),close=hero.querySelector('.quote.close');
 [upper,lower,open,close].forEach(n=>n.style.transform='none');
 if(hero.dataset.titleCount!=='3'){group.style.transform='';return;}
 const scale=hero.getBoundingClientRect().width/790;
 const ctx=document.createElement('canvas').getContext('2d');
 function ink(n){
  const s=getComputedStyle(n),r=n.getBoundingClientRect();
  ctx.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;
  const m=ctx.measureText(n.textContent);
  const baseline=(parseFloat(s.lineHeight)-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent;
  return {top:r.top/scale+baseline-m.actualBoundingBoxAscent,bottom:r.top/scale+baseline+m.actualBoundingBoxDescent};
 }
 const middle=[...hero.querySelectorAll('.hotel,.english,.place')].filter(n=>n.textContent.trim()).map(ink);
 const top=Math.min(...middle.map(b=>b.top)),bottom=Math.max(...middle.map(b=>b.bottom));
 const gap=24;
 const up=top-gap-ink(upper.lastElementChild||upper).bottom;
 const down=bottom+gap-ink(lower).top;
 [upper,open].forEach(n=>n.style.transform=`translateY(${up}px)`);
 [lower,close].forEach(n=>n.style.transform=`translateY(${down}px)`);
 hero.dataset.titleGap=String(gap);
 group.style.transform='translateY(-50px) scale(.85)';
}

function positionTitle(){const c=document.createElement("canvas").getContext("2d");document.querySelectorAll('.character').forEach((n,i)=>{const style=getComputedStyle(n);const size=parseFloat(style.fontSize);const line=parseFloat(style.lineHeight);c.font=`${size}px HeroTitle`;const m=c.measureText(n.textContent);const baseline=(line-m.fontBoundingBoxAscent-m.fontBoundingBoxDescent)/2+m.fontBoundingBoxAscent;n.style.top=([336,617][i]-baseline)+'px';});}

function fitMiddleRules(){
 const hero=document.querySelector('[data-html-hero-layout="html-hero-02"]');if(!hero)return;
 const text=hero.querySelector('.hotel'),left=hero.querySelector('.rule.left'),right=hero.querySelector('.rule.right');
 const gap=12,edge=34,width=790;
 if(!text.textContent.trim()){left.style.width=right.style.width='174px';return;}
 const range=document.createRange();range.selectNodeContents(text);
 const box=range.getBoundingClientRect(),root=hero.getBoundingClientRect(),scale=root.width/width;
 const start=(box.left-root.left)/scale,end=(box.right-root.left)/scale;
 left.style.width=Math.max(0,start-gap-edge)+'px';right.style.width=Math.max(0,width-edge-end-gap)+'px';
 hero.dataset.middleRuleGap=String(gap);
}
addEventListener('resize',()=>document.fonts.ready.then(balanceTitleSpacing));

// Preserve Layout02 typography and region while fitting the confirmed three-item composition.
function fitHighlights(){
 const hero=document.querySelector('[data-html-hero-layout="html-hero-02"]');
 const group=hero?.querySelector('.highlights');if(!group)return;
 const items=[...group.children];if(items.length!==3)return;
 const count=n=>[...n.querySelector('.cn').textContent.replace(/[^\p{L}\p{N}]/gu,'')].length;
 const sizes=items.map(count),pairs=[[0,2],[0,1],[1,2]];
 pairs.sort((a,b)=>Math.abs(sizes[a[0]]-sizes[a[1]])-Math.abs(sizes[b[0]]-sizes[b[1]]));
 const [left,right]=pairs[0],middle=[0,1,2].find(i=>i!==left&&i!==right);
 const ordered=[items[left],items[middle],items[right]];ordered.forEach(n=>group.appendChild(n));
 const ctx=document.createElement('canvas').getContext('2d');
 const measure=n=>{const s=getComputedStyle(n);ctx.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;return ctx.measureText(n.textContent).width+(parseFloat(s.letterSpacing)||0)*n.textContent.length;};
 const widths=ordered.map(n=>measure(n.querySelector('.cn'))+12);
 const side=Math.max(widths[0],widths[2]),center=Math.max(widths[1],group.clientWidth-2*side),total=2*side+center;
 group.style.gridTemplateColumns=`${side/total*100}% ${center/total*100}% ${side/total*100}%`;
 if(group.dataset.needsReview==='highlight-overflow')delete group.dataset.needsReview;
 for(const item of ordered){const cn=item.querySelector('.cn');cn.style.whiteSpace='nowrap';if(measure(cn)>item.clientWidth)group.dataset.needsReview='highlight-overflow';}
}
window.HeroLayout02.fitHighlights=fitHighlights;
document.fonts.ready.then(fitHighlights);
addEventListener('resize',()=>document.fonts.ready.then(fitHighlights));
