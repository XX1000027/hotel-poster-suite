// Part of the existing render gate, not a separate production step.
function validatePackageStrokes(cfg, fail, checks, rule) {
  const modules = (cfg.package_modules || []).filter(m => m.package_family?.variant === 'oriental');
  if (!modules.length) {
    checks.push(`${rule.skill}/${rule.id} not-applicable: no selected Oriental package`);
    return;
  }
  const sides = ['top', 'right', 'bottom', 'left'];
  const elements = root => [root, ...root.querySelectorAll('*')].filter(n => n.namespaceURI === 'http://www.w3.org/1999/xhtml');
  const signature = node => node.localName + [...node.classList].map(c => '.' + CSS.escape(c)).join('');
  for (const group of new Set(modules.map(m => String(m.package_group)))) {
    const selected = modules.filter(m => String(m.package_group) === group);
    const assets = new Set(selected.map(m => m.asset));
    const roots = [...document.querySelectorAll('[data-package-group]')].filter(n => n.dataset.packageGroup === group);
    if (assets.size !== 1 || roots.length !== 1) {
      fail(`package group ${group} requires one selected asset and one output root`);
      continue;
    }
    const module = selected[0], root = roots[0];
    if (root.dataset.packageStyle !== 'oriental' || root.dataset.layout !== module.package_family.layout) {
      fail(`package group ${group} does not match its selected Oriental family`);
      continue;
    }
    const reference = cfg.package_stroke_references[module.asset];
    if (!reference?.html) {
      fail(`package group ${group} cannot read stroke reference: ${reference?.error || 'missing asset'}`);
      continue;
    }
    const frame = document.createElement('iframe');
    frame.setAttribute('aria-hidden', 'true');
    frame.style.cssText = 'position:fixed;left:-100000px;top:0;width:790px;height:1000px;visibility:hidden;pointer-events:none';
    document.body.appendChild(frame);
    try {
      const doc = frame.contentDocument;
      const parsed = new DOMParser().parseFromString(reference.html, 'text/html');
      // Styles are already local/inlined. No scripts, images or other resource
      // loads are necessary for computed border comparison.
      parsed.querySelectorAll('script,link,iframe,object,embed,base').forEach(n => n.remove());
      parsed.querySelectorAll('*').forEach(n => [...n.attributes].forEach(a => {
        if (/^on/i.test(a.name) || ['src', 'srcset'].includes(a.name)) n.removeAttribute(a.name);
      }));
      doc.replaceChild(doc.importNode(parsed.documentElement, true), doc.documentElement);
      const sourceRoots = [...doc.querySelectorAll('[data-package-group]')].filter(n =>
        n.dataset.layout === module.package_family.layout && n.dataset.packageStyle === 'oriental');
      if (sourceRoots.length !== 1) throw new Error('asset requires one matching package root');
      const sourceRoot = sourceRoots[0];
      const sourceStyle = n => frame.contentWindow.getComputedStyle(n);
      // Require the asset's border-bearing structures, without freezing row or
      // tier counts. Missing class/element must not become a silent pass.
      const carriers = new Set(elements(sourceRoot).filter(n => sides.some(side =>
        parseFloat(sourceStyle(n).getPropertyValue(`border-${side}-width`)) > 0)).map(signature));
      if (!carriers.size) throw new Error('selected Oriental asset has no border-bearing structure');
      for (const selector of carriers) {
        const found = elements(root).some(n => n.matches(selector) && n.closest('[data-package-group]') === root);
        if (!found) fail(`package group ${group} is missing asset stroke carrier ${selector}`);
      }
      for (const role of ['price-room', 'benefits', 'rules']) {
        if (![...root.querySelectorAll(`[data-package-role="${role}"]`)].some(n => n.closest('[data-package-group]') === root))
          fail(`package group ${group} is missing ${role} carrier`);
      }
      // Render the actual row/tier count under canonical CSS, retaining the
      // asset ancestors (e.g. Oriental N). This honors :last-child and sibling
      // dividers; positional pairing against fixed demo rows would not.
      const clone = doc.importNode(root, true);
      elements(clone).forEach(n => n.removeAttribute('style'));
      clone.querySelectorAll('script,style,link').forEach(n => n.remove());
      clone.querySelectorAll('[src],[srcset]').forEach(n => { n.removeAttribute('src'); n.removeAttribute('srcset'); });
      sourceRoot.replaceWith(clone);
      // Theme colors may change. Transfer only color-valued tokens, never
      // border sizes/styles, so a broken output cannot define its own standard.
      const actualStyle = getComputedStyle(root);
      for (const property of actualStyle) {
        const value = actualStyle.getPropertyValue(property).trim();
        if (property.startsWith('--') && /^(#|rgba?\(|hsla?\()/i.test(value) && CSS.supports('color', value))
          clone.style.setProperty(property, value);
      }
      const actualNodes = elements(root).filter(n => !n.matches('script,style,link'));
      const expectedNodes = elements(clone);
      if (actualNodes.length !== expectedNodes.length) throw new Error('reference element pairing failed');
      actualNodes.forEach((node, i) => {
        const actual = getComputedStyle(node), expected = sourceStyle(expectedNodes[i]);
        const allowed = property => selected.some(m => (m.allowed_css_overrides || []).some(o =>
          o.property === property && o.reason && ['user', 'full-poster-contract'].includes(o.source) && node.matches(o.selector)));
        for (const side of sides) {
          for (const part of ['width', 'style', 'color']) {
            if (part !== 'width' && parseFloat(expected.getPropertyValue(`border-${side}-width`)) === 0 &&
                parseFloat(actual.getPropertyValue(`border-${side}-width`)) === 0) continue;
            const property = `border-${side}-${part}`;
            if (actual.getPropertyValue(property) !== expected.getPropertyValue(property) && !allowed(property))
              fail(`package group ${group} ${signature(node)} ${property}: expected ${expected.getPropertyValue(property)}, got ${actual.getPropertyValue(property)}`);
          }
        }
        if (actual.boxShadow !== expected.boxShadow && !allowed('box-shadow'))
          fail(`package group ${group} ${signature(node)} box-shadow differs from selected asset`);
      });
    } catch (error) {
      fail(`package group ${group} stroke comparison failed: ${error.message}`);
    } finally {
      frame.remove();
    }
  }
}
