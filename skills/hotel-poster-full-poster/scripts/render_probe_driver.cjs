// Execute the same injected rule probe in a real browser; never replace its result.
const {chromium}=require('playwright');
const {pathToFileURL}=require('url');
(async()=>{let browser;try{
 browser=await chromium.launch({executablePath:process.argv[2],headless:true,args:['--allow-file-access-from-files']});
 const page=await browser.newPage({viewport:{width:1000,height:1000}});
 page.on('pageerror',err=>console.error(err.message));
 await page.goto(pathToFileURL(process.argv[3]).href,{waitUntil:'load',timeout:45000});
 await page.locator('#full-poster-render-report').waitFor({timeout:45000});
 process.stdout.write(await page.content());
 }finally{if(browser)await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=2;});
