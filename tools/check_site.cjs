// Local review only. Requires Playwright and installed Chrome.
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

async function check() {
  const browser = await chromium.launch({channel:'chrome', headless:true});
  const errors = [];
  try {
    for (const width of [1440,390]) {
      const page = await browser.newPage({viewport:{width,height:900}});
      await page.context().setOffline(true);
      page.on('pageerror', e => errors.push(e.message));
      page.on('requestfailed', r => {
        if (!r.failure().errorText.includes('ABORTED')) errors.push(r.url().slice(0,160));
      });
      for (const name of ['index','guide','head/index','body/index','prediction/index']) {
        await page.goto(pathToFileURL(path.resolve('_site',name+'.html')).href);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width,name);
        if (name === 'index') {
          const canvas=page.locator('canvas[data-ready]');
          await canvas.waitFor({timeout:10000});
          const snapshot=()=>canvas.evaluate(e=>e.toDataURL());
          await canvas.scrollIntoViewIfNeeded();
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
          const original=await snapshot();
          for (const mode of [1,2]) {
            await page.locator('[data-mode="'+mode+'"]').click();
            await page.waitForFunction(([value,first]) => {
              const el=document.querySelector('canvas');
              return el.toDataURL() !== first &&
                document.querySelector('[data-mode="'+value+'"]').ariaPressed === 'true';
            },[mode, original]);
          }
          await page.locator('[data-reset]').click();
          await page.waitForFunction(first=>document.querySelector('canvas').toDataURL()===first,original);
          await page.locator('input[type=range]').press('End');
          await page.waitForFunction(first=>document.querySelector('canvas').toDataURL()!==first,original);
        }
        if (name === 'head/index' || name === 'body/index') {
          await page.evaluate(()=>window.scrollTo(0,document.body.scrollHeight));
          await page.locator('canvas').last().waitFor({state:'attached',timeout:10000});
        }
        if (name === 'prediction/index') {
          await page.locator('#sec1-wipe-shell').scrollIntoViewIfNeeded();
          await page.waitForFunction(()=>document.querySelector('#sec1-vid-left').readyState>=2);
        }
        console.log('OK',width,name);
      }
      await page.close();
    }
    assert.deepEqual(errors,[]);
  } finally {
    await browser.close();
  }
}

check().catch(e=>{console.error(e);process.exitCode=1});
