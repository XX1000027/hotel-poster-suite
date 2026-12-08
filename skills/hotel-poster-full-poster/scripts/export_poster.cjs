// Usage: node export_poster.cjs /absolute/index.html /absolute/output.png /absolute/asset-plan.json
// Set NODE_PATH to the bundled node_modules and CHROME_PATH to the browser.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const {pathToFileURL, fileURLToPath} = require('url');
const {chromium} = require('playwright');
const hash = p => crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
async function main() {
  const args = process.argv.slice(2);
  if (args.length !== 3 || args.some(p => !path.isAbsolute(p))) throw Error('Provide absolute HTML, PNG and plan paths');
  const [html, png, plan] = args;
  if (new Set(args).size !== 3 || !png.endsWith('.png')) throw Error('Distinct HTML, PNG and plan paths required');
  const proof = png + '.provenance.json';
  // Do not overwrite an earlier deliverable or its evidence.
  if (fs.existsSync(png) || fs.existsSync(proof)) throw Error('Choose a new output filename');
  const resources = new Map([[html, hash(html)]]);
  if (fs.existsSync(plan)) resources.set(plan, hash(plan));
  const failures = [];
  const browser = await chromium.launch({headless:true, args:["--disable-gpu"], ...(process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {})});
  try {
    const page = await browser.newPage({viewport:{width:790,height:1000}, deviceScaleFactor:1});
    page.on('request', request => {
      const url = request.url();
      if (url.startsWith('file:')) {
        try { const p = fileURLToPath(url); if (!resources.has(p)) resources.set(p, hash(p)); }
        catch(e) { failures.push(String(e)); }
      } else if (!url.startsWith('data:') && !url.startsWith('blob:')) failures.push('Unbound external resource: '+url);
    });
    page.on('requestfailed', r => failures.push('Resource failed: '+r.url()));
    await page.goto(pathToFileURL(html).href, {waitUntil:'networkidle'});
    await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].map(async image => {
        if (!image.complete) await image.decode();
        if (!image.naturalWidth) throw Error('Image did not load: '+image.src);
      }));
    });
    const poster = page.locator('.poster');
    if (await poster.count() !== 1) throw Error('Expected one .poster');
    const box = await poster.boundingBox();
    if (!box || box.height <= 0 || Math.abs(box.width-790) > 0.1) throw Error('Poster width must be 790px');
    if (failures.length) throw Error(failures.join('\n'));
    const bytes = await poster.screenshot({type:'png', animations:'disabled'});
    const after = await poster.boundingBox();
    if (!after || Math.abs(after.height-box.height)>0.1 || Math.abs(after.width-box.width)>0.1) throw Error('Poster geometry changed during capture');
    if (bytes.readUInt32BE(16)!==790 || Math.abs(bytes.readUInt32BE(20)-box.height)>1) throw Error('PNG does not cover full poster');
    for (const [p, before] of resources) if (hash(p) !== before) throw Error('Source changed during export: '+p);
    if (failures.length) throw Error(failures.join('\n'));
    fs.writeFileSync(png, bytes, {flag:'wx'});
    fs.writeFileSync(proof, JSON.stringify({version:1, status:'captured', selector:'.poster',
      html:{path:html,sha256:hash(html)}, plan:fs.existsSync(plan)?{path:plan,sha256:hash(plan)}:{path:plan,status:"unavailable",blocksExport:false},
      capture:{width:box.width,height:box.height},
      png:{path:png,sha256:hash(png)}, resources:[...resources].map(([path,sha256])=>({path,sha256}))}, null, 2)+'\n', {flag:'wx'});
    console.log(proof);
  } finally { await browser.close(); }
}
main().catch(e=>{console.error(e);process.exitCode=2;});
