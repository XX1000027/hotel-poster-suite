const {chromium}=require('playwright'),assert=require('node:assert/strict');const check=require('../scripts/check_benefit_group_spacing.cjs');
(async()=>{const b=await chromium.launch({headless:true,executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'});const p=await b.newPage();
async function run(gap,margin,expected){await p.setContent(`<style>.benefits{display:flex;flex-direction:column;gap:${gap}px}.benefit{line-height:34px}.benefit+.benefit{margin-top:${margin}px}</style><div class="benefits" data-package-role="benefits"><div class="benefit">食 双早</div><div class="benefit">享<br>多行权益</div></div>`);return p.evaluate(`(${check.toString()})(document,${expected})`)}
for(const [g,m,t,result] of [[24,0,24,'passed'],[24,28,24,'failed'],[32,0,32,'passed'],[24,0,32,'failed'],[0,24,24,'passed']])assert.equal((await run(g,m,t))[0].status,result);
console.log('5 browser cases passed');await b.close()})();
