/* ZONE2-F1-ODD-FEATURE-020: shared by browser gate and real-DOM regression. */
function validateZone2OddFeature(root, zone2) {
  const errors = [];
  const items = zone2 && zone2.items || [];
  const selection = zone2 && zone2.featured_item || {};
  const cells = [...root.querySelectorAll(':scope > .cell')];
  const featured = cells.filter(x => x.classList.contains('cell--featured'));
  const close = (a,b) => Math.abs(a-b) <= 1;
  if (cells.length < 3 || cells.length % 2 !== 1 || cells.length !== items.length)
    errors.push('odd-feature requires an odd count >=3, matching all source items');
  if (items.some(x => x.semantic_role !== 'facility_item' || x.photo_count !== 1 || x.render_label !== true))
    errors.push('odd-feature only supports named one-photo facility items');
  if (!selection.id || !String(selection.reason || '').trim() || !items.some(x => x.id === selection.id))
    errors.push('odd-feature requires a source-bound key image and selection reason');
  if (root.dataset.zone2FeaturedItem !== selection.id || featured.length !== 1 || featured[0]?.dataset.zone2ItemId !== selection.id)
    errors.push('odd-feature must render exactly the selected key item as the large image');
  if (root.dataset.zone2Layout !== 'f1-odd-feature-s1-overlay')
    errors.push('odd-feature must use the registered layout');
  const style = getComputedStyle(root), box = root.getBoundingClientRect();
  if (!close(box.width,710) || style.display !== 'grid' || !close(parseFloat(style.columnGap),8) || !close(parseFloat(style.rowGap),8))
    errors.push('odd-feature grid must be710px wide with8px gaps');
  for (let i=0;i<cells.length;i++) {
    const cell=cells[i], r=cell.getBoundingClientRect(), isKey=cell===featured[0];
    if (cell.dataset.zone2ItemId !== items[i]?.id) errors.push('source DOM item order must remain stable');
    if (cell.querySelectorAll('img').length !== 1) errors.push('each cell must retain one source photo');
    if (!close(r.width,isKey?710:351) || !close(r.height,isKey?400:240))
      errors.push('odd-feature dimensions must be710x400 and351x240');
    if (isKey && !close(r.top,box.top)) errors.push('key image must occupy the first visual row');
  }
  return errors;
}
