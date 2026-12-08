// Computed relationships only. Roof clearance/crop/readability still require visual review.
function validateModernComposition(fail, checks) {
  const poster=document.querySelector('.poster[data-style-variant="modern"]');
  if(!poster)return;
  const visible=n=>n&&n.getBoundingClientRect().width>0&&getComputedStyle(n).display!=='none'&&getComputedStyle(n).visibility!=='hidden';
  const near=(a,b,t=.75)=>Math.abs(a-b)<=t;
  for(const scene of poster.querySelectorAll('.modern-scene--rooms')){
    const room=[...scene.querySelectorAll('.room')].filter(visible).at(-1);
    const lines=[...scene.querySelectorAll('.modern-room-footer')].filter(visible);
    if(!room||lines.length!==1){fail('MODERN-STORE-DIVIDER','Each room module needs exactly one end divider');continue;}
    const footer=lines[0],line=footer.querySelector('.modern-section-footer__line'),r=line?.getBoundingClientRect(),p=poster.getBoundingClientRect();
    if(scene.querySelector('.store-divider')||!r||!near(r.width,710)||!near(r.height,1)||!near(r.left-p.left,40)||!near(footer.getBoundingClientRect().top-room.getBoundingClientRect().bottom,80)||footer.querySelectorAll('.modern-section-footer__labels span').length!==3)fail('MODERN-STORE-DIVIDER','Modern end footer requires three labels and centered 710x1 line, 80px after last card; generic dot divider forbidden');
  }
  const notices=[...poster.querySelectorAll('.notice-section')].filter(visible);
  for(const notice of notices){
    if(notice.querySelector('.store-divider,.modern-section-footer'))fail('MODERN-NOTICE-FOOTER','Notice must not contain store or public-area footer');
    const rooms=[...poster.querySelectorAll('.room')].filter(n=>visible(n)&&(n.compareDocumentPosition(notice)&Node.DOCUMENT_POSITION_FOLLOWING));
    const room=rooms.at(-1),title=notice.querySelector(':scope > .section-title');
    if(!room||!visible(title)){fail('FP-MODULE-SPACING-012','Rooms→Notice needs a visible final card and title anchor');continue;}
    const a=room.getBoundingClientRect(),b=title.getBoundingClientRect(),gap=b.top-a.bottom;
    const divider=room.closest('.modern-scene--rooms')?.querySelector('.modern-room-footer .modern-section-footer__line');
    if(!divider||!near(b.top-divider.getBoundingClientRect().bottom,80))fail('FP-MODULE-SPACING-012',`Modern footer line→Notice requires 80px, got ${gap}`);
    const scene=room.closest('.modern-scene--rooms'),ground=getComputedStyle(scene||room).backgroundColor;
    // Sample exposed background at the poster edge, away from cards and text.
    const paintedAt=y=>{
      const x=poster.getBoundingClientRect().left+2;
      // elementsFromPoint is viewport-bounded; use box containment for long posters.
      const candidates=[poster,...poster.querySelectorAll('*')].filter(n=>{
        if(!visible(n)||['absolute','fixed'].includes(getComputedStyle(n).position))return false;const r=n.getBoundingClientRect();return x>=r.left&&x<r.right&&y>=r.top&&y<r.bottom;
      });
      for(const n of candidates.reverse()){const s=getComputedStyle(n);if(s.backgroundImage!=='none')return null;if(!['transparent','rgba(0, 0, 0, 0)'].includes(s.backgroundColor))return s.backgroundColor;}
      return null;
    };
    for(const f of [.1,.5,.9]){const color=paintedAt(a.bottom+gap*f);if(color&&color!==ground){fail('MODERN-NOTICE-GROUND','Rooms→Notice exposes a different background inside its spacing');break;}}
  }
  for(const scene of poster.querySelectorAll('.modern-scene--rooms')){
    const shade=scene.querySelector('.modern-backdrop__shade');
    if(!visible(shade)){fail('MODERN-ROOM-SHADE','Missing visible independent gray shade layer');continue;}
    const s=getComputedStyle(shade),stops=[...s.backgroundImage.matchAll(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)\s*([\d.]+)%/g)];
    const expected=[[30,35,40,.26,0],[30,35,40,.52,40],[0,0,0,0,85]];
    if(!near(+s.opacity,1,.01)||stops.length!==3||stops.some((m,i)=>{
      const values=[+m[1],+m[2],+m[3],m[4]===undefined?1:+m[4],+m[5]];
      return values.some((v,j)=>j<3&&i===2?false:!near(v,expected[i][j],.01));
    }))fail('MODERN-ROOM-SHADE','Gray shade must compute to #1E2328 alpha .26 at0%, .52 at40%, zero at85%, layer opacity1');
  }
  const ctx=document.createElement('canvas').getContext('2d');
  function ink(el){const r=el.getBoundingClientRect(),s=getComputedStyle(el);ctx.font=`${s.fontWeight} ${s.fontSize} ${s.fontFamily}`;const m=ctx.measureText(el.textContent),a=m.fontBoundingBoxAscent||parseFloat(s.fontSize)*.8,d=m.fontBoundingBoxDescent||parseFloat(s.fontSize)*.2,base=r.top+(parseFloat(s.lineHeight)-a-d)/2+a;return{l:r.left+(r.width-m.width)/2-m.actualBoundingBoxLeft,r:r.left+(r.width-m.width)/2+m.actualBoundingBoxRight,t:base-m.actualBoundingBoxAscent,b:base+m.actualBoundingBoxDescent};}
  for(const z of poster.querySelectorAll('[data-zone1-opening="cutout-copy-first-v1"]')){
    const points=[...z.querySelectorAll('.z1-point')].filter(visible),origin=z.getBoundingClientRect();
    if(points.length!==3){fail('ZONE1-HIGHLIGHT-THREE-029',`Expected3 sourced highlight groups, got ${points.length}; missing source copy requires review, never invented text`);continue;}
    const center=points[1].getBoundingClientRect();
    if(!near(center.left+center.width/2,origin.left+origin.width/2))fail('ZONE1-HIGHLIGHT-THREE-029','Middle highlight must align to poster center');
    const address=z.querySelector('.opener__address')||z.querySelector('.z1-cutout__opener');
    if(!address||!near(Math.min(...points.map(n=>n.getBoundingClientRect().top))-address.getBoundingClientRect().bottom,80))fail('ZONE1-CUTOUT-GAP-027','Address→highest highlight must measure80px');
    const boxes=points.map(n=>{const b=[...n.children].map(ink);return{l:Math.min(...b.map(x=>x.l)),r:Math.max(...b.map(x=>x.r)),y:(Math.min(...b.map(x=>x.t))+Math.max(...b.map(x=>x.b)))/2};});
    const lines=[...z.querySelectorAll('.z1-cutout__connections line')];
    if(lines.length!==2){fail('ZONE1-CONNECTOR-INK-030','Three highlights require two measured connector lines');continue;}
    lines.forEach((line,i)=>{
      const v=k=>+line.getAttribute(k),x1=v('x1'),x2=v('x2'),y1=v('y1'),y2=v('y2');
      const angle=Math.atan2(Math.abs(y2-y1),x2-x1)*180/Math.PI;
      if(!near(x1+origin.left-boxes[i].r,3)||!near(boxes[i+1].l-x2-origin.left,3)||!near(y1+origin.top,boxes[i].y)||!near(y2+origin.top,boxes[i+1].y)||angle>45)fail('ZONE1-CONNECTOR-INK-030','Connector must use actual ink,3px endpoint clearance and angle≤45°');
      const dash=getComputedStyle(line).strokeDasharray.split(/[ ,]+/).map(parseFloat),length=Math.hypot(x2-x1,y2-y1),offset=parseFloat(getComputedStyle(line).strokeDashoffset)||0;
      if(dash.length!==2||!dash.every(n=>n>0)||((length-.05+offset)%(dash[0]+dash[1])+(dash[0]+dash[1]))%(dash[0]+dash[1])>dash[0])fail('ZONE1-CONNECTOR-INK-030','Connector last dash is not visible');
    });
  }
  checks.push('Modern computed boundary, gray shade, highlight count/axis/gap and ink connectors checked; contour clearance/readability require visual review');
}
