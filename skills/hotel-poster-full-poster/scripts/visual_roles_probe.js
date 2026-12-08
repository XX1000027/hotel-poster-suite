/* Browser checks for layout-specific photo fit, theme tokens and copy ownership. */
function inspectPosterVisualRoles(root, content = {}, confirmedStyles = []) {
  const errors = [], checks = [];
  const fail = (rule, message) => errors.push({rule, message});
  const clean = s => String(s || '').replace(/\s+/g, '');
  const near = (a, b) => Math.abs(parseFloat(a) - b) < .3;
  for (const choice of confirmedStyles) {
    const nodes = root.querySelectorAll(choice.selector);
    if (!nodes.length) fail('FP-CONFIRMED-CHOICES-037', `Confirmed style target missing: ${choice.selector}`);
    for (const node of nodes) for (const [name, expected] of Object.entries(choice.styles || {})) {
      const actual = getComputedStyle(node, choice.pseudo || null).getPropertyValue(name).trim();
      if (actual !== expected) fail('FP-CONFIRMED-CHOICES-037', `${choice.selector} ${name}: expected confirmed ${expected}, got ${actual}`);
    }
  }
  for (const zone of ['zone1', 'zone2']) for (const section of content[zone]?.sections || []) {
    if (typeof section.body !== 'string' || !section.body) continue;
    const nodes = [...root.querySelectorAll(`[data-${zone}-section-id]`)].filter(n => n.getAttribute(`data-${zone}-section-id`) === section.id);
    const bodies = nodes.flatMap(n => [...n.querySelectorAll('[data-copy-slot="body"],.zone2-copy')]);
    // A marker is required when a section-specific body is contracted.
    if (nodes.length !== 1 || bodies.length !== 1 || clean(bodies[0]?.textContent) !== clean(section.body))
      fail('FP-CONFIRMED-CHOICES-037', `${zone}/${section.id}: paragraph differs from its confirmed section or has duplicate carriers`);
  }
  for (const label of root.querySelectorAll('[data-zone2-label-style="s1-chill"] .label')) {
    const cs = getComputedStyle(label), family = cs.fontFamily.split(',')[0].trim().replace(/["']/g, '');
    if (family !== 'ChillDINGothic' || !near(cs.fontSize,22) || cs.fontWeight !== '500' || !near(cs.lineHeight,22) || !near(cs.letterSpacing,4))
      fail('ZONE2-F1-S1-CHILL-LABEL-012', 'S1 label requires ChillDINGothic Medium 22px/1, weight 500, letter-spacing 4px');
    const faces = [...document.fonts].filter(f => f.family.replace(/["']/g,'') === 'ChillDINGothic');
    const weightLoaded = faces.some(f => {const w=f.weight.split(/\s+/).map(Number);return f.status==='loaded' && w[0]<=500 && (w[1]??w[0])>=500;});
    if (!weightLoaded || !document.fonts.check('500 22px "ChillDINGothic"', label.textContent))
      fail('ZONE2-F1-S1-CHILL-LABEL-012', 'S1 Medium font resource is not loaded; fallback does not count as the selected typeface');
  }
  for (const hero of root.querySelectorAll('.hero[data-photo-fit="inset"]')) {
    const photo = hero.querySelector('.hero__bg'), hr=hero.getBoundingClientRect(), pr=photo?.getBoundingClientRect();
    if (!photo?.naturalWidth || !pr || pr.left>hr.left+.5 || pr.right<hr.right-.5 || !near(pr.bottom,hr.bottom))
      fail('HERO-PHOTO-FIT-016', 'Original-photo carrier must cover the full width and reach the Hero bottom');
    if (photo && getComputedStyle(photo).objectFit !== 'cover') fail('HERO-PHOTO-FIT-016','Photo fit must preserve the source aspect ratio with cover');
    if (hero.dataset.heroGuide==='hidden' && getComputedStyle(hero.querySelector('.hero__guide')).display!=='none') fail('HERO-PHOTO-FIT-016','Guide visibility differs from the selected state');
  }
  for (const group of root.querySelectorAll('[data-package-family="L-default"]')) {
    const price=group.querySelector('.single-price-roomlist__price'), panel=group.querySelector('.combined-block');
    if (!price || !panel) continue;
    const ps=getComputedStyle(price), cs=getComputedStyle(panel), compact=clean(cs.backgroundImage);
    if (!/^linear-gradient\(56deg,/.test(ps.backgroundImage) || !/0%/.test(ps.backgroundImage) || !/100%/.test(ps.backgroundImage))
      fail('PACKAGE-L-GRADIENT-043','Layout L price gradient must retain 56deg and 0%/100% stops; color comes from the project tokens');
    if (compact.replace('linear-gradient(180deg,','linear-gradient(')!=='linear-gradient(rgb(255,255,255)35.99%,rgba(255,255,255,0.12)101.72%)' || cs.backgroundColor!=='rgba(0, 0, 0, 0)')
      fail('PACKAGE-L-GRADIENT-043','Layout L benefit gradient structure differs or has an opaque backing color');
    if (!near(cs.paddingBottom,34) || parseFloat(cs.marginBottom)<0)
      fail('PACKAGE-L-GRADIENT-043','Layout L keeps 34px internal padding; negative margins must not cancel it');
  }
  checks.push('photo carrier, selected facility font, package gradient and confirmed copy/styles inspected');
  return {errors, checks};
}
if (typeof module !== 'undefined') module.exports = {inspectPosterVisualRoles};
