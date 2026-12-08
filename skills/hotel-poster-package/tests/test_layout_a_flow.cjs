const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const {chromium} = require(process.env.HOME + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
(async () => {
  const browser = await chromium.launch({headless:true, executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', args:['--allow-file-access-from-files']});
  try {
    const page = await browser.newPage({viewport:{width:1000,height:1000}});
    for (const asset of ['package-A-yuemushan.html','oriental/package-A-oriental.html']) {
      await page.goto(pathToFileURL(path.resolve(__dirname,'../assets',asset)).href);
      await page.evaluate(() => document.fonts.ready);
      const inspect = html => page.locator('.room-text').first().evaluate((node, html) => {
        node.innerHTML = html; window.PackageARoomFit.run();
        return {size:getComputedStyle(node).fontSize, tokens:[...node.children].map(n => ({top:n.getBoundingClientRect().top,display:getComputedStyle(n).display,nowrap:getComputedStyle(n).whiteSpace}))};
      }, html);
      const short = await inspect('<span>大床房/</span><span>双床房</span>');
      assert.equal(short.tokens[0].top,short.tokens[1].top,asset+' short names should share a line');
      assert.equal(short.size,'28px');
      const long = await inspect('<span>庭院大床房/</span><span>庭院双床房/</span><span>庭院亲子房</span>');
      assert.ok(long.tokens[2].top>long.tokens[0].top,asset+' list should wrap');
      assert.equal(long.size,'28px','wrapping a list must not shrink whole group');
      assert.ok(long.tokens.every(t=>t.display==='inline-block' && t.nowrap==='nowrap'));
    }
    console.log('PASS: generic and Oriental A inline flow, boundary wrapping, atomic names and preserved size');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1;});
