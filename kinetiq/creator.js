"use strict";
(async()=>{
const $=key=>document.getElementById(key);
const live=location.hostname==="127.0.0.1" && location.hash.startsWith("#local=");
const token=location.hash.slice(7),stage=$("stage");
let doc,model,mixer,geometry,track,duration,cursor=0,playing=false,selected=0,pending=null;
let view="portrait",wire=false,dark=false,activeTab="moves",color="jade",voice=null,busy=false;
const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true});
renderer.outputEncoding=THREE.sRGBEncoding;
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
stage.appendChild(renderer.domElement);
const scene=new THREE.Scene(), camera=new THREE.PerspectiveCamera(26,1,.012,26);
const orbit=new THREE.OrbitControls(camera,renderer.domElement);
orbit.enablePan=false;orbit.minDistance=.27;orbit.maxDistance=13;orbit.maxPolarAngle=2.65;
const key=new THREE.DirectionalLight(0xfff5ec,.83), rim=new THREE.DirectionalLight(0xd7efff,.87);
key.position.set(3,5,5);rim.position.set(-3,3,-3);
scene.add(key,rim,new THREE.HemisphereLight(0xf2faff,0xb3bbcb,.54));
const floor=new THREE.GridHelper(10,40,0x666f78,0x676f78);
floor.material.transparent=true;floor.material.opacity=.18;scene.add(floor);
const tex=document.createElement("canvas");tex.width=tex.height=128;
const ctx=tex.getContext("2d"),gradient=ctx.createRadialGradient(64,64,0,64,64,64);
gradient.addColorStop(0,"#172a4199");gradient.addColorStop(.5,"#16283944");gradient.addColorStop(1,"#16283900");
ctx.fillStyle=gradient;ctx.fillRect(0,0,128,128);
const shadow=new THREE.MeshBasicMaterial({transparent:true,map:new THREE.CanvasTexture(tex),depthWrite:false});
for(const x of [0,-.17,.17]){
  const disk=new THREE.Mesh(new THREE.PlaneGeometry(x?.32:1.55,x?.5:.92),shadow);
  disk.rotation.x=-Math.PI/2;disk.position.set(x,.001,.04);scene.add(disk);
}
let dirty=true,previous=performance.now(),frames=0,startTime=0;
orbit.addEventListener("change",()=>dirty=true);
function group(id,value){
  for(const el of $(id).querySelectorAll("button")) el.setAttribute("aria-pressed",String(el.value===value));
}
function switchTab(tab){
  activeTab=tab;
  for(const name of ["moves","person","ai"]) $(name).hidden=name!==tab;
  group("tabs",tab);
}
function fit(){
  const w=stage.clientWidth,h=stage.clientHeight,aspect=w/h;
  renderer.setSize(w,h); camera.aspect=aspect;camera.updateProjectionMatrix();
  const tall=track?.metrics.height_m||1.72;
  const [height,width,y,x]=view==="face"?[.44,.43,tall-.148,0]:
    view==="portrait"?[1.18,1.46,tall-.365,.04]:[2.39,1.58,tall/2,0];
  const dist=Math.max(height,width/aspect)/.46;
  orbit.target.set(x,y,.035);camera.position.set(x+.19*dist,y+.04*dist,dist+.035);
  orbit.update();group("cameras",view);dirty=true;
}
new ResizeObserver(fit).observe(stage);
const fmt=t=>(t/1000).toFixed(2);
const sum=i=>doc.cues.slice(0,i).reduce((n,c)=>n+c.ms,0);
function play(on){
  if(on && cursor>=duration) cursor=0;
  playing=on;previous=performance.now();frames=0;startTime=previous;
  $("play").textContent=on?"Ⅱ":"▶";$("play").setAttribute("aria-label",on?"Pause":"Play");
  if(!on) voice?.pause();
  dirty=true;
}
function invalidate(){
  pending=null;$("plan").textContent="";$("accept").disabled=true;
}
function syncAudio(){
  if(!voice) return;
  const at=(cursor-doc.audio.start)/1000;
  if(!playing||at<0||at>=voice.duration){voice.pause();return;}
  if(Math.abs(voice.currentTime-at)>.06)voice.currentTime=at;
  if(voice.paused)voice.play().catch(()=>{$("audioStatus").textContent="Audio unavailable. Timing remains active.";});
}
function paint(){
  mixer.setTime(Math.min(cursor/1000,duration/1000-.000001));
  renderer.render(scene,camera);
  $("clock").textContent=fmt(cursor)+" / "+fmt(duration)+" s";
  $("seek").value=cursor;
  let i=0;while(i<doc.cues.length-1 && cursor>=sum(i+1)) i++;
  $("motion").textContent=doc.cues[i].action;
  group("cuts",String(i));
  syncAudio();
}
function frame(now){
  if(playing && mixer){
    cursor+=now-previous;
    if(cursor>=duration){
      if(doc.loop)cursor%=duration;
      else {cursor=duration;play(false);}
    }
    frames++;
    if(now-startTime>=800){
      $("info").textContent=Math.round(1000*frames/(now-startTime))+" fps  ·  88 joints";
      frames=0;startTime=now;
    }
    dirty=true;
  }
  previous=now;
  if(dirty&&mixer){dirty=false;paint();}
  requestAnimationFrame(frame);
}
function range(group,key,label,min,max,step){
  const row=document.createElement("label");row.className="row";row.htmlFor=key;
  row.textContent=label;
  const val=document.createElement("output");row.append(val);
  const input=document.createElement("input");
  Object.assign(input,{type:"range",id:key,min,max,step});
  input.oninput=()=>val.textContent=key==="ms"?fmt(+input.value)+" s":input.value+(key==="yaw"?"°":"");
  $(group).append(row,input);
}
range("timing","ms","Duration",1200,6000,50);
range("timing","amount","Strength",0,1,.01);
range("timing","smile","Smile",0,1,.01);
range("timing","yaw","Head turn",-35,35,1);
range("shape","mix","Identity blend",0,1,.01);
range("shape","legs","Leg length",-1,1,.01);
range("shape","shoulders","Shoulder width",-1,1,.01);
function populate(obj){
  for(const [k,v] of Object.entries(obj)){
    if(!$(k))continue;
    $(k).value=v;
    if($(k).type==="range")$(k).oninput();
  }
}
function choose(i,jump=true){
  selected=i;
  if(jump){
    play(false);cursor=sum(i)+doc.cues[i].ms/2;
    if(live)switchTab("moves");
  }
  $("cueTitle").textContent="Cue "+(i+1);
  $("remove").disabled=doc.cues.length===1;
  $("add").disabled=doc.cues.length===8;
  populate(doc.cues[i]);dirty=true;
}
function panel(){
  invalidate();$("cuts").replaceChildren();
  doc.cues.forEach((c,i)=>{
    const b=document.createElement("button"),s=document.createElement("small");
    b.textContent=c.action;b.style.flex=c.ms+" 1 0";b.value=i;
    s.textContent=fmt(c.ms)+" s";b.append(s);b.onclick=()=>choose(i);$("cuts").append(b);
  });
  $("loop").setAttribute("aria-pressed",String(doc.loop));
  $("seek").max=duration;
  $("meter").replaceChildren();$("meter").hidden=!doc.audio;
  if(doc.audio){
    for(let i=0;i<duration;i+=40){
      const bar=document.createElement("i");
      bar.style.height=1+(doc.audio.levels[Math.floor((i-doc.audio.start)/40)]||0)/14+"px";
      $("meter").append(bar);
    }
  }
  $("byline").textContent="Synthetic · Seed "+doc.profile.seed+" · Rev "+doc.revision;
  $("readout").textContent="Body preview · 64 controls + 24 twist joints · 5 facial channels · "+
    (geometry.byteLength/1048576).toFixed(2)+" MiB · "+track.metrics.heldout_mm.toFixed(2)+" mm held-out face error.";
  $("audioStatus").textContent=doc.audio?(voice?"Local audio attached":"Timing only · No embedded recording"):"Silent performance";
  $("detach").disabled=!doc.audio;
  $("info").textContent="30 Hz clip  ·  88 joints";
  $("garment").value=doc.garment;
  color=doc.profile.palette;group("palette",color);
  for(const k of ["mix","seed","target","legs","shoulders"])populate({[k]:doc.profile[k]});
  let index=0;while(index<doc.cues.length-1 && cursor>=sum(index+1))index++;
  choose(index,false);
}
function unload(){
  if(!model)return;
  scene.remove(model);mixer.stopAllAction();mixer.uncacheRoot(model);
  model.traverse(o=>{if(o.isMesh){
    o.geometry.dispose();o.material.map?.dispose();o.material.dispose();o.skeleton?.dispose?.();
  }});
}
async function install(result){
  const binary=atob(result.data),raw=new Uint8Array(binary.length);
  for(let i=0;i<binary.length;i++)raw[i]=binary.charCodeAt(i);
  const gltf=await new Promise((resolve,reject)=>new THREE.GLTFLoader().parse(raw.buffer,"",resolve,reject));
  play(false);unload();
  if(voice && doc.audio?.source!==result.project.audio?.source){
    URL.revokeObjectURL(voice.src);voice=null;
  }
  geometry=raw;doc=result.project;track=result;result.data=null;
  model=gltf.scene;scene.add(model);
  model.traverse(o=>{if(o.isMesh){o.frustumCulled=false;o.material.wireframe=wire;}});
  mixer=new THREE.AnimationMixer(model);
  const clip=mixer.clipAction(gltf.animations[0]);
  clip.setLoop(THREE.LoopOnce,1);clip.clampWhenFinished=true;clip.play();
  duration=sum(doc.cues.length);cursor=doc.cursor;
  panel();fit();paint();
}
function notice(text){$("notice").textContent=text;}
async function send(path,body){
  const response=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Studio":token},
    body:JSON.stringify(body),signal:AbortSignal.timeout(60000)});
  if(!response.ok)throw Error(response.status===503?"Check Ollama and the installed model.":"Check timing, clip limits and project values. Keep the total under 24 seconds.");
  return response.json();
}
async function task(message,work){
  if(busy)return;
  busy=true;$("editor").inert=true;$("open").disabled=true;notice(message);
  try{await work();}catch(e){notice(e.message);}
  finally{busy=false;$("editor").inert=false;$("open").disabled=false;}
}
async function edit(changes,index=selected){
  const {profile,garment,cues,audio}=doc;
  const result=await send("/edit",{project:doc,profile,garment,cues,audio,...changes});
  await install(result);choose(Math.min(index,doc.cues.length-1),false);
  cursor=sum(selected)+doc.cues[selected].ms*.5;
  notice("Updated the preview. Save a project to keep this revision.");
}
function save(name,bytes){
  const a=document.createElement("a"),url=URL.createObjectURL(new Blob([bytes],{type:"application/octet-stream"}));
  a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2500);
}
$("save").onclick=()=>save("Performer.json",JSON.stringify({...doc,cursor:Math.round(cursor)},null,2));
$("export").onclick=()=>save("Performance.glb",geometry);
$("seek").oninput=e=>{play(false);cursor=+e.target.value;dirty=true;};
$("play").onclick=()=>play(!playing);
$("start").onclick=()=>{play(false);cursor=0;};
$("loop").onclick=()=>{if(busy)return;doc.loop=!doc.loop;invalidate();$("loop").setAttribute("aria-pressed",String(doc.loop));};
$("cameras").onclick=e=>{if(e.target.value){view=e.target.value;fit();}};
$("reset").onclick=fit;
$("night").onclick=()=>{dark=!dark;stage.classList.toggle("night",dark);rim.intensity=dark?1.4:.87;dirty=true;};
$("grid").onclick=()=>{
  wire=!wire;$("grid").setAttribute("aria-pressed",String(wire));
  model.traverse(o=>{if(o.isMesh)o.material.wireframe=wire;});dirty=true;
};
onkeydown=e=>{if(e.code==="Space"&&e.target===document.body){e.preventDefault();play(!playing);}};
if(live){
  $("tabs").hidden=$("editor").hidden=$("open").hidden=false;
  $("status").textContent="Local runtime";
  $("model").textContent=initial.ollama?"Gemma · Local":"Rules";
  if(!initial.ollama)$("prompt").value="wave, present, nod, listen";
  $("tabs").onclick=e=>{if(e.target.value)switchTab(e.target.value);};switchTab("moves");
  $("applyCue").onclick=()=>task("Building motion…",async()=>{
    const cues=structuredClone(doc.cues);
    cues[selected]={action:$("action").value,ms:+$("ms").value,amount:+$("amount").value,smile:+$("smile").value,yaw:+$("yaw").value};
    await edit({cues});
  });
  $("remove").onclick=()=>task("Removing cue…",()=>edit({cues:doc.cues.filter((_,i)=>i!==selected)}));
  $("add").onclick=()=>task("Adding cue…",()=>{
    const cues=structuredClone(doc.cues);
    cues.splice(selected+1,0,{action:"nod",ms:1800,amount:.7,smile:.5,yaw:0});
    return edit({cues},selected+1);
  });
  $("palette").onclick=e=>{if(e.target.value){color=e.target.value;group("palette",color);}};
  $("new").onclick=()=>$("seed").value=Math.floor(Math.random()*100000);
  $("dress").onclick=()=>task("Binding identity and baking materials…",()=>{
    const profile={...doc.profile,palette:color};
    for(const k of ["seed","target","mix","legs","shoulders"])profile[k]=Number($(k).value);
    return edit({profile,garment:$("garment").value});
  });
  $("open").onclick=()=>$("project").click();
  $("project").onchange=e=>task("Opening project…",async()=>{
    const f=e.target.files[0];e.target.value="";
    if(!f||f.size>16384)throw Error("Choose a project under 16 KiB.");
    const result=await send("/restore",{project:JSON.parse(await f.text())});
    await install(result);notice("Project restored.");
  });
  $("prompt").oninput=invalidate;
  $("draft").onclick=()=>task("Preparing a proposal…",async()=>{
    invalidate();
    pending=await send("/draft",{project:doc,prompt:$("prompt").value});
    $("plan").textContent=pending.plan.cues.map(c=>c.action+" · "+fmt(c.ms)+" s").join(" → ");
    $("accept").disabled=false;notice("Review the order and timing before applying.");
  });
  $("accept").onclick=()=>task("Evaluating approved cues…",async()=>{
    const result=await send("/apply",{project:doc,...pending});
    await install(result);notice("Direction applied. Press play to review.");
  });
  $("voice").onclick=()=>$("wav").click();
  $("wav").onchange=e=>task("Analyzing locally…",async()=>{
    const file=e.target.files[0];e.target.value="";
    if(!file||file.size>5000000)throw Error("Choose a mono PCM16 WAV under 5 MB.");
    const buf=await file.arrayBuffer(),v=new DataView(buf),str=i=>String.fromCharCode(...new Uint8Array(buf,i,4));
    if(str(0)!=="RIFF"||str(8)!=="WAVE")throw Error("Expected a WAV.");
    let rate=0,samples;
    for(let i=12;i+8<=buf.byteLength;){
      const name=str(i),size=v.getUint32(i+4,true);
      if(i+8+size>buf.byteLength)throw Error("Truncated WAV.");
      if(name==="fmt "&&size>=16&&v.getUint16(i+8,true)===1&&v.getUint16(i+10,true)===1&&v.getUint16(i+22,true)===16)rate=v.getUint32(i+12,true);
      if(name==="data" && size%2===0)samples=new Int16Array(buf,i+8,size/2);
      i+=8+size+(size%2);
    }
    if(!samples||rate<8000||rate>96000||samples.length<rate/20||samples.length/rate>24)throw Error("Expected mono PCM16, 50 ms to 24 s.");
    const rms=[];
    for(let i=0;i*rate/25<samples.length;i++){
      const a=Math.floor(i*rate/25),b=Math.min(samples.length,Math.floor((i+1)*rate/25));
      let energy=0;for(let j=a;j<b;j++)energy+=(samples[j]/32768)**2;
      rms.push(Math.sqrt(energy/(b-a)));
    }
    const sorted=[...rms].sort((a,b)=>a-b),q=.9*(rms.length-1),lo=Math.floor(q),hi=Math.ceil(q);
    const peak=Math.max(.04,sorted[lo]+(sorted[hi]-sorted[lo])*(q-lo)-.005);
    const levels=rms.map(r=>Math.round(255*Math.sqrt(Math.min(1,Math.max(0,(r-.005)/peak)))));
    levels[0]=0;levels.push(0);
    const bytes=new Uint8Array(4+samples.byteLength);
    new DataView(bytes.buffer).setUint32(0,rate,true);
    bytes.set(new Uint8Array(buf,samples.byteOffset,samples.byteLength),4);
    const source=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))).map(b=>b.toString(16).padStart(2,"0")).join("");
    const start=sum(selected);
    await edit({audio:{source,start,levels}});
    if(voice)URL.revokeObjectURL(voice.src);
    voice=new Audio(URL.createObjectURL(file));cursor=start;panel();
    notice("Timing added at this cue. Playback starts with Play.");
  });
  $("detach").onclick=()=>task("Removing timing…",()=>edit({audio:null}));
}else $("offline").hidden=false;
await install(initial);
$("loadMask").hidden=true;
requestAnimationFrame(frame);
})().catch(error=>{document.getElementById("loadMask").textContent="Failed to load the character. "+error.message;console.error(error);});
