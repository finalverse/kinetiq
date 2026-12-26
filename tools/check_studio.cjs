// Offline tests for an exported expression study. Optional second argument is an evidence folder.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

async function main() {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    for(const width of [1390,390]){
      const page = await browser.newPage({viewport:{width,height:860}});
      const errors=[];
      page.on('pageerror', e=>errors.push(e.message));
      await page.context().setOffline(true);
      await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
      const canvas=page.locator('canvas[data-ready]');
      await canvas.waitFor({timeout:8000});
      const snapshot=async()=>canvas.evaluate(async c=>{
        await new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(ok)));
        return c.toDataURL();
      });
      const initial=await snapshot();
      if(process.argv[3])await page.screenshot({path:path.join(process.argv[3],width+'.png'),fullPage:true});
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      for(const selector of ['#mix','#s0','#s1','#s2','#s3']){
        await page.locator(selector).press('End');
        assert.notEqual((await snapshot())===initial,true,selector);
        await page.click('[data-reset]');
        assert.equal((await snapshot())===initial,true,'reset');
      }
      for(const selector of ['#compare','[data-mode="3"]','[data-angle="0"]','#neutral']) {
        await page.click(selector);
        assert.notEqual((await snapshot())===initial,true,selector);
        await page.click('[data-reset]');
      }
      const download=async id=>{
        const ready=page.waitForEvent('download');
        await page.click(id);
        return fs.readFile(await (await ready).path());
      };
      const project=await download('#save');
      const obj=await download('#export');
      assert.equal(obj.toString().match(/^v /gm).length,17821);
      if(process.argv[3]) {
        await fs.writeFile(path.join(process.argv[3],'display.obj'),obj);
        await fs.writeFile(path.join(process.argv[3],'project.json'),project);
      }
      await page.click('#neutral');
      const load=buffer=>page.locator('input[type=file]').setInputFiles({name:'test.json',mimeType:'application/json',buffer});
      await load(project);
      await page.waitForFunction(()=>document.querySelector('[role=status]').textContent.includes('Loaded'));
      assert.equal((await snapshot())===initial,true,'round trip');
      await load(Buffer.from('{"extra":true}'));
      await page.waitForFunction(()=>document.querySelector('[role=status]').textContent.includes('Choose'));
      assert.equal((await snapshot())===initial,true,'rejected project');
      assert.deepEqual(errors,[]);
      console.log('OK',width);
      await page.close();
    }
  } finally {await browser.close()}
}
main().catch(err=>{console.error(err);process.exitCode=1});
