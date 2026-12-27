// Local only. Run after verification with Playwright, Chrome and ffmpeg available.
const {chromium}=require("playwright"),{spawnSync}=require("node:child_process");
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert");
const root=path.resolve("dist/phase6"),dir=fs.mkdtempSync(path.join(root,"capture-"));
const rows=JSON.parse(fs.readFileSync(path.join(root,"verified/census.json"))).worlds;
const useful=rows.find(r=>r.uses.length),live=rows.find(r=>r.uses.length&&r.policy==="local_ai");
const adverse=rows.find(r=>r.reservations.length&&!r.uses.length);
const paired=rows.find(r=>r.policy==="local_ai"&&r.seed===adverse.seed&&r.condition===adverse.condition);
assert.deepEqual([useful.seq,live.seq,adverse.seq,paired.seq],[1,2,6,8]);
assert.deepEqual([useful.uses[0],live.uses[0]],[[38,"A",16.89],[55,"H",30.59]]);
const shots=[
 [6,1,1,10,"lamp","C","One lamp. Eight deadlines.","In the first world the rules planner pairs C and D on the east approach."],
 [6,1,10,36.98,"lamp","C","A shared load","Both grips must hold. Either resident can stop the carry."],
 [5,1,37,42,"follow","A","A crosses under the new light","One stock receipt at 37 s. At 38 s the lit route saves A an estimated 16.89 s."],
 [6,2,1,10,"lamp","E","Same pier, different crew","The first local AI pair is E and F. Each offers to help independently."],
 [6,2,10,37.98,"lamp","F","F keeps the commitment","Two fresh choices at 36 s keep this installation alive."],
 [4,2,38,40,"lamp","F","Installation confirmed","One lamp charged at 38 s. The builders must still catch the ferry."],
 [5,2,55,61,"follow","H","H takes the lit route","The route estimate falls by 30.59 s. H still misses the deadline."],
 [5,1,120,120,"ferry","C","Rules · 8 of 8 on time","Same layout, same departure. Both plots show the final second."],
 [4,2,120,120,"ferry","E","Local AI · 1 of 8 on time","E boards at 89 s. F misses the trip."],
 [5,6,34,39,"lamp","D","The first unused installation","D and E finish at 35 s. The east route closes one second later."],
 [5,8,34,39,"lamp","B","Same closure, different outcome","B and F have to set down the light. No stock is charged."],
 [5,8,120,120,"air","B","All 32 worlds · 256 trips","On time across eight paired seeds   /   Local AI 12 of 128   /   Rules 89 of 128"]
];
(async()=>{
 const browser=await chromium.launch({channel:"chrome",headless:true,args:["--enable-unsafe-swiftshader"]});
 const fps=12;let i=0;
 try{
  const p=await browser.newPage({viewport:{width:1440,height:810}});
  await p.goto(require("node:url").pathToFileURL(path.join(root,"Last Ferry.html")).href);
  await p.waitForFunction(()=>!!window.showTime);
  await p.addStyleTag({content:"footer,#forks,#jumps,aside article:last-of-type,aside article:nth-of-type(2){display:none} #stage{height:742px} #caption{max-width:92%;font-size:19px;padding:19px 24px}#caption b{font-size:32px} #event,#seen{font-size:17px} aside{gap:24px}"});
  await p.evaluate(()=>resize());
  for(const [length,seq,first,last,cam,key,heading,line] of shots){
   for(let j=0;j<length*fps;j++){
    const name=path.join(dir,String(i++).padStart(5,"0")+".jpg");
    if(j>0&&last===first){fs.copyFileSync(path.join(dir,String(i-2).padStart(5,"0")+".jpg"),name);continue}
    const time=first+(last-first)*j/(length*fps-1);
    await p.evaluate(({seq,time,cam,key,heading,line})=>{
     showTime(seq,time,cam,key);
     $("caption").replaceChildren(Object.assign(document.createElement("b"),{textContent:heading}),line);
    },{seq,time,cam,key,heading,line});
    await p.screenshot({path:name,type:"jpeg",quality:93});
   }
   console.log(i,seq,heading);
  }
 }finally{await browser.close()}
 const result=spawnSync("ffmpeg",["-nostdin","-v","error","-framerate",String(fps),"-i",path.join(dir,"%05d.jpg"),
  "-an","-c:v","libx264","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",path.join(root,"Last Ferry.mp4")],{stdio:"inherit"});
 assert.equal(result.status,0);
})().catch(e=>{console.error(e);process.exitCode=1});
