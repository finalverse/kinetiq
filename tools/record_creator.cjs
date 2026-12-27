// Render a silent timeline review. node tools/record_creator.cjs Preview.html | ffmpeg ...
const {chromium}=require("playwright");
const {pathToFileURL}=require("node:url");
const {once}=require("node:events");
const path=require("node:path");

(async()=>{
  const browser=await chromium.launch({channel:"chrome",headless:true});
  try {
    const page=await browser.newPage({viewport:{width:1440,height:900},offline:true});
    await page.goto(pathToFileURL(path.resolve(process.argv[2])).href);
    await page.waitForSelector("#loadMask[hidden]",{state:"attached"});
    const duration=Number(await page.locator("#seek").getAttribute("max"));
    if(!(duration>0&&duration<=24000))throw Error("Unexpected duration");
    for(let i=0;i<Math.ceil(duration*30/1000);i++){
      const t=Math.round(i*1000/30);
      await page.evaluate(async ms=>{
        const slider=document.querySelector("#seek");
        slider.value=ms;
        slider.dispatchEvent(new Event("input"));
        const action=document.querySelector("#cuts [aria-pressed=true]");
        await new Promise(ok=>requestAnimationFrame(ok));
        if(action!==document.querySelector("#cuts [aria-pressed=true]")||ms===0){
          const view={wave:"portrait",present:"full",nod:"face",listen:"portrait"}[document.querySelector("#motion").textContent];
          document.querySelector('#cameras [value="'+view+'"]').click();
        }
        await new Promise(ok=>requestAnimationFrame(ok));
      },t);
      const frame=await page.screenshot({type:"jpeg",quality:97});
      if(!process.stdout.write(frame))await once(process.stdout,"drain");
    }
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
