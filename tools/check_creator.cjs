// Usage: node tools/check_creator.cjs Preview.html [review-folder]
// Live runs read a private URL from CREATOR_URL. Omit the variable for offline checks.
const assert=require("node:assert/strict"), fs=require("node:fs"), path=require("node:path");
const {pathToFileURL}=require("node:url"), {chromium}=require("playwright");
(async()=>{
  const live=process.env.CREATOR_URL;
  const browser=await chromium.launch({channel:"chrome",headless:true});
  try{
    for(const width of [1400,390]){
      const page=await browser.newPage({viewport:{width,height:width===390?846:921},offline:!live});
      page.setDefaultTimeout(45000);
      const errors=[];
      page.on("pageerror",e=>errors.push(e.message));
      page.on("console",m=>{if(m.type()==="error")errors.push(m.text().slice(0,100));});
      page.on("request",r=>{if(/^http/.test(r.url())&&(!live||new URL(r.url()).origin!==new URL(live).origin))errors.push("Unapproved origin");});
      const start=Date.now();
      await page.goto(live||pathToFileURL(path.resolve(process.argv[2])).href);
      await page.waitForSelector("#loadMask[hidden]",{state:"attached"});
      const load=Date.now()-start;
      const snap=async name=>{
        if(process.argv[3])await page.screenshot({path:path.join(process.argv[3],name+"-"+width+".png")});
      };
      const draw=async()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))));
      const slider=async(key,v)=>{await page.locator("#"+key).evaluate((e,x)=>{
        e.value=x;e.dispatchEvent(new Event("input"));
      },v);await draw();};
      const download=async key=>{
        const wait=page.waitForEvent("download");
        await page.click("#"+key);
        return fs.readFileSync(await (await wait).path());
      };
      const settle=()=>page.waitForFunction(()=>!document.querySelector("#editor").inert);
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth && document.querySelector("footer").getBoundingClientRect().bottom<=innerHeight+1));
      await snap(live?"Creator":"Preview");
      const original=JSON.parse(await download("save"));
      const glb=await download("export");
      assert.equal(glb.toString("utf8",0,4),"glTF");
      const header=JSON.parse(glb.toString("utf8",20,20+glb.readUInt32LE(12)));
      assert.equal(header.skins[0].joints.length,88);
      await page.click("#start");await page.click("#play");
      const fps=await page.evaluate(async()=>{
        const begin=performance.now();let n=0;
        do{await new Promise(ok=>requestAnimationFrame(ok));n++;}while(performance.now()-begin<2200);
        return Math.round(10000*n/(performance.now()-begin))/10;
      });
      await page.click("#play");
      assert(Number(await page.inputValue("#seek"))>0);
      await slider("seek",0);
      const rest=await page.locator("canvas").screenshot();
      await slider("seek",1500);
      assert(!rest.equals(await page.locator("canvas").screenshot()));
      await page.click("[value=face]");await draw();await snap("Face");
      await page.click("[value=full]");await page.click("#grid");await page.click("#grid");
      await page.click("#cuts button:nth-child(2)");await draw();
      if(live&&width>700){
        await page.selectOption("#action","listen");await page.click("#applyCue");await settle();
        assert.match(await page.textContent("#notice"),/Updated/);
        await page.click("#add");await settle();assert.equal(await page.locator("#cuts button").count(),5);
        await page.click("#remove");await settle();assert.equal(await page.locator("#cuts button").count(),4);
        await page.click("[value=person]");await slider("mix",60);await slider("legs",40);
        await page.click("[value=ember]");await page.selectOption("#garment","race");
        await page.click("#dress");await settle();
        const edited=JSON.parse(await download("save"));
        assert.notEqual(edited.identity,original.identity);
        assert.equal(edited.garment,"race");await snap("Edited");
        await page.click("[value=ai]");await page.click("#draft");await settle();
        assert(await page.isEnabled("#accept"));
        console.log("Direction",await page.textContent("#plan"));
        await page.click("#accept");await settle();
        assert.match(await page.textContent("#notice"),/applied/);
        assert.equal(JSON.parse(await download("save")).identity,edited.identity);
        const file={name:"take.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(original))};
        await page.setInputFiles("#project",file);await settle();
        assert.deepEqual(JSON.parse(await download("save")),original);
        if(process.env.TEST_WAV){
          await page.click("[value=moves]");
          await page.setInputFiles("#wav",process.env.TEST_WAV);await settle();
          assert.match(await page.textContent("#audioStatus"),/Local audio/);
          const speech=JSON.parse(await download("save"));
          assert(speech.audio.levels.some(x=>x>0));
          await page.click("summary");await page.click("#detach");await settle();
          assert.equal(JSON.parse(await download("save")).audio,null);
        }
      }
      assert.deepEqual(errors,[]);
      console.log(JSON.stringify({width,mode:live?"live":"file",load_ms:load,raf_fps:fps}));
      await page.close();
    }
  }finally{await browser.close();}
})().catch(error=>{console.error(error.message.slice(0,470));process.exitCode=1;});
