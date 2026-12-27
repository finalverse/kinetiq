// Run with Playwright and a local Chrome. The viewer itself needs no server.
const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url");
const path=require("node:path");
const fs=require("node:fs");

(async()=>{
  const file=path.resolve(process.argv[2]);
  const browser=await chromium.launch({channel:"chrome",headless:true});
  try{
    for(const width of [1390,390]){
      const page=await browser.newPage({viewport:{width,height:895},offline:true});
      page.setDefaultTimeout(8000);
      const errors=[];
      page.on("pageerror",e=>errors.push(e.message));
      page.on("console",entry=>{if(entry.type()==="error") errors.push(entry.text());});
      page.on("request",req=>{if(/^https?:/.test(req.url())) errors.push("Network request");});
      await page.goto(pathToFileURL(file).href);
      await page.waitForSelector("canvas");
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
      const set=async(id,value)=>page.locator("#"+id).evaluate((e,v)=>{
        e.value=v;e.dispatchEvent(new Event("input"));
      },value);
      const frame=async()=> {
        await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
        return page.locator("canvas").screenshot();
      };
      const snap=async name=>{
        if(process.argv[3]) await page.screenshot({path:path.join(process.argv[3],name+"-"+width+".png")});
      };
      const body=await frame();
      await snap("studio");
      await page.click("#play");
      const before=await page.textContent("#clock");
      await page.waitForFunction(t=>document.getElementById("clock").textContent!==t,before);
      await page.click("#play");
      await set("phase",500);
      await page.click("[value=face]");
      const face=await frame();
      assert(!face.equals(body));
      await snap("face");
      await set("smile",0);
      assert(!(await frame()).equals(face));
      await page.fill("#prompt","taller, broader shoulders, smile and use ember");
      await page.click("#plan");
      assert((await page.textContent("#proposal")).includes("will change"));
      await page.click("#apply");
      assert.equal(await page.inputValue("#legs"),"80");
      await set("mix",62);
      await page.click("[value=pair]");
      const pair=await frame();
      await snap("compare");
      await page.fill("#prompt","duplicate and delete");
      await page.click("#plan");
      assert(await page.isDisabled("#apply"));
      await page.click("[value=wire]");
      assert(!(await frame()).equals(pair));
      await page.click("[value=clay]");
      await page.click("#reset");
      for(const button of ["save","obj"]){
        const download=page.waitForEvent("download");
        await page.click("#"+button);
        const text=fs.readFileSync(await (await download).path(),"utf8");
        if(button==="save"){
          const profile=JSON.parse(text);
          assert.equal(profile.mix,.62);
          assert.equal(profile.palette,"ember");
        }else{
          assert.equal(text.match(/^v /gm).length,37105);
          assert.equal(text.match(/^f /gm).length,74000);
          assert(!/NaN|Infinity/.test(text));
        }
      }
      assert.deepEqual(errors,[]);
      console.log("Passed offline Studio",width);
      await page.close();
    }
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
