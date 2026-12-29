const {chromium}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true});
 try{
  for(const width of [1440,390]){
   const page=await browser.newPage({viewport:{width,height:900}});
   const errors=[];page.on('pageerror',e=>errors.push(String(e)));
   for(const route of ['index.html','systems.html','projects.html','narayani.html','more.html']){
    await page.goto('http://127.0.0.1:8765/'+route,{waitUntil:'load'});
    assert.equal(await page.locator('h1').count(),1,route);
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),route+' viewport '+width);
    assert.equal(errors.length,0,route+' '+errors.join('; '));
   }
   await page.goto('http://127.0.0.1:8765/index.html');
   await page.getByRole('link',{name:'Explore structural systems',exact:true}).click();
   assert.ok(page.url().endsWith('/systems.html'));
   assert.equal(await page.locator('#foundation-contact').count(),1);
   await page.goto('http://127.0.0.1:8765/index.html');
   await page.getByRole('link',{name:'Study directory',exact:true}).click();
   assert.ok(page.url().endsWith('/more.html'));
   assert.equal(await page.locator('main section.editorial-section').count(),4);
   assert.equal(await page.locator('main .chapter-card').count(),14);
   await page.getByRole('link',{name:'Foundation alternatives',exact:false}).click();
   assert.ok(page.url().endsWith('/systems.html#foundation-alternatives'));
   assert.equal(await page.locator('#foundation-alternatives').count(),1);
   await page.close();
   console.log('Structural presentation browser checks passed at '+width+' px');
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
