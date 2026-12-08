// Modern v2 visual contract. Called by the shared browser validator.
function validateModernStyle(fail, checks) {
  const poster = document.querySelector('.poster[data-style-variant="modern"]');
  if (!poster) return;
  const near = (a,b) => Math.abs(parseFloat(a)-b) <= .5;
  for (const title of poster.querySelectorAll('.section-title')) {
    const cn=title.querySelector(':scope > h2'), en=title.querySelector(':scope > .section-title__en');
    if (!cn || !en) { fail('MODERN-TITLE', 'Module title requires Chinese and English children'); continue; }
    const s=getComputedStyle(cn), e=getComputedStyle(en), t=getComputedStyle(title);
    const imageTitle=!!title.closest('.modern-scene__heading');
    const expectedWeight=title.closest('.modern-scene--zone2')?'600':'700';
    if (!near(s.fontSize,44) || !near(s.lineHeight,imageTitle?55:64) || s.fontWeight!==expectedWeight || !s.fontFamily.includes('ModernChill')) fail('MODERN-TITLE', 'Chinese title typography differs');
    if (!near(e.marginTop,0) || !near(e.fontSize,22) || !near(e.lineHeight,27) || e.fontWeight!=='300' || !e.fontFamily.includes('Helvetica Neue') || (t.rowGap!=='normal' && !near(t.rowGap,0))) fail('MODERN-TITLE', 'English typography or zero CN/EN gap differs');
    if (title.closest('.package-section,.notice-section')) {
      const next=title.nextElementSibling;
      if (!next || !near(next.getBoundingClientRect().top-title.getBoundingClientRect().bottom,48)) fail('MODERN-TITLE-GAP', 'Title-to-content gap must be 48px');
    }
  }
  for (const num of poster.querySelectorAll('.price-row .num,.tier__price .num,.pkg-price__num')) {
    const s=getComputedStyle(num);
    if(s.color!=='rgb(233, 154, 80)' || !s.fontFamily.includes('ModernFliggy') || !near(s.fontSize,40) || s.fontWeight!=='700') fail('MODERN-PRICE', 'Computed price must be #E99A50 / ModernFliggy Bold / 40px');
  }
  for (const label of poster.querySelectorAll('.pkg-price__lab,.pkg-price__unit')) {
    const s=getComputedStyle(label);
    if (!near(s.fontSize,24) || s.fontWeight!=='400' || !s.fontFamily.includes('PingFang SC')) fail('MODERN-PRICE-AUX', 'Modern M stay and unit must use PingFang Regular 24px');
  }
  const modules=[...poster.children].flatMap(n=>n.matches('[data-exchange-group]')?[...n.children]:[n]).filter(n=>n.matches('.hero,.package-module,.package-section,.z1-cutout,.modern-scene--zone1,.modern-scene--zone2,.modern-scene--rooms,.notice-section'));
  const rank=n=>n.matches('.hero')?0:n.matches('.package-module,.package-section')?1:n.matches('.z1-cutout,.modern-scene--zone1')?2:n.matches('.modern-scene--zone2')?3:n.matches('.modern-scene--rooms')?4:5;
  if (modules.some((n,i)=>{
    if(!i || rank(n)>rank(modules[i-1]))return false;
    const previous=modules[i-1],a=previous.closest('[data-exchange-group]'),b=n.closest('[data-exchange-group]');
    return !(a&&b&&a!==b&&rank(previous)===4&&rank(n)===2);
  })) fail('MODERN-ORDER','Modern modules are duplicated or out of order');
  const top=n=>n.matches('.package-module,.package-section,.notice-section')?n.querySelector(':scope > .section-title'):n;
  const bottom=n=>n.matches('.modern-scene--rooms')?n.querySelector('.modern-room-footer .modern-section-footer__line'):n.matches('.z1-cutout,.modern-scene--zone1,.modern-scene--zone2')?n.querySelector('.modern-section-footer__line'):n.matches('.package-module,.package-section')?(n.querySelector('.combined-block')||n.lastElementChild):n;
  // Flatten actual Tongdui modules so Package→store, store interiors and store→store all get measured.
  for(let i=1;i<modules.length;i++) {
    const a=bottom(modules[i-1]), b=top(modules[i]);
    if(!a || !b) {fail('MODERN-BOUNDARY','Missing visible boundary anchor');continue;}
    const gap=b.getBoundingClientRect().top-a.getBoundingClientRect().bottom;
    if(modules[i].matches('.notice-section'))continue; // Shared composition probe measures last card→title, including all padding.
    if(!near(gap,80)) fail('MODERN-BOUNDARY',`Modern visible module gap must be 80px, got ${gap}`);
  }
  checks.push('Modern v2 computed title, price, module order and visible boundary checks executed');
}
