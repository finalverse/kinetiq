"use strict";
(() => {
const $ = id => document.getElementById(id);
function decode(str, Type) {
  const bits = atob(str), bytes = new Uint8Array(bits.length);
  for (let i=0; i<bits.length; i++) bytes[i]=bits.charCodeAt(i);
  return new Type(bytes.buffer);
}
const p = {...study.profile}, tracks = study.tracks;
const legs=decode(study.offsets.legs,Float32Array), shoulders=decode(study.offsets.shoulders,Float32Array);
const reference=p.mix>.5?0:1;
const rest = decode(study.rest, Float32Array), faces = decode(study.faces, Uint16Array);
const zones = decode(study.zones, Uint8Array), N=rest.length;
function unpack(t) {
  t.frames=decode(t.frames, Int16Array);
  t.smile=decode(t.smile, Int16Array);
  t.active=decode(t.active, Uint16Array);
}
tracks.forEach(unpack);
const scene=new THREE.Scene(), canvas=$("scene"), camera=new THREE.PerspectiveCamera(27,1,.01,25);
const renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
renderer.outputEncoding=THREE.sRGBEncoding;
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
canvas.append(renderer.domElement);
const controls=new THREE.OrbitControls(camera,renderer.domElement);
controls.enablePan=false; controls.minDistance=.32; controls.maxDistance=12;
controls.minPolarAngle=.35; controls.maxPolarAngle=2.6;
const key=new THREE.DirectionalLight(0xfff4ee,1.5);
key.position.set(3,4,3);
const rim=new THREE.DirectionalLight(0xe0faff,.69);
rim.position.set(-2,2,-2);
scene.add(key,rim,new THREE.HemisphereLight(0xf4faff,0xb6b6bf,.43));
const palette={jade:0x126c69,ember:0xc84420,cobalt:0x234cc7};
let view="body", mode="suit", phase=.5, playing=false, dirty=true, pending=null;
const uniforms={suit:{value:new THREE.Color()},monochrome:{value:0}};
const fabric=new THREE.MeshStandardMaterial({roughness:.66,metalness:.03});
const wire=new THREE.MeshBasicMaterial({wireframe:true,color:0x25394a,transparent:true,opacity:.66});
fabric.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms, uniforms);
  shader.vertexShader="attribute vec3 bindPoint; attribute float region; varying vec3 xyz; varying float part;\n"+
    shader.vertexShader.replace("#include <begin_vertex>",
      "#include <begin_vertex>\n xyz=bindPoint; part=region;");
  shader.fragmentShader="varying vec3 xyz; varying float part; uniform vec3 suit; uniform float monochrome;\n"+
    shader.fragmentShader.replace("#include <color_fragment>", `
    float u=abs(xyz.x), y=xyz.y, z=xyz.z;
    vec3 skin=vec3(.57,.297,.185), dark=vec3(.028,.016,.011), bone=vec3(.78,.80,.79);
    vec3 navy=vec3(.011,.022,.048), slate=vec3(.039,.066,.107), gold=vec3(.96,.37,.06);
    vec3 col=skin;
    if(part>11.99 && part<12.01) {
      vec2 eye=(xyz.xy-vec2(sign(xyz.x)*.0309,1.6042))/.006;
      float r=length(eye);
      col=mix(vec3(.67,.71,.69),vec3(.009,.012,.008),1.-smoothstep(.96,1.03,r));
      if(r<.88) col=vec3(.045,.16,.121)*(.85+.35*eye.y+.19*cos(39.*atan(eye.y,eye.x)));
      if(r<.49) col=vec3(.003);
      if(length(eye-vec2(.26,.32))<.153) col=vec3(1.3);
    } else if(part>2.5 && part<11.5 && (y<1.56 || z>.065)) {
      if(part<3.5 && y>1.565 || (part>7.5 && part<8.5)) col=bone;
      else if(part<5.5 && y>1.565) col=dark;
      else if(part<7.5) col=mix(skin,vec3(.375,.096,.075),smoothstep(.0,6.,part));
      else col=vec3(.064,.009,.012);
    } else if(y>1.448) {
      float line=1.66-.12*u-2.*u*u-.82*max(.10-z,0.);
      if (part<12.5 && y>line) {
        float streak=sin(1420.*xyz.x+470.*z+480.*y);
        col=dark*(1.+.14*streak+smoothstep(.0,.011,y-line)*.45);
      } else {
        float arch=1.626-7.*(u-.031)*(u-.031);
        if(z>.095 && abs(y-arch)<.0031-.0018*smoothstep(.03,.056,u) && u>.012 && u<.056) col=dark;
        col*=1.-.36*exp(-length((vec2(u,y)-vec2(.031,1.606))*vec2(48.,95.)));
        if(y<1.54 && y>1.51 && u<.023 && z>.11) col=mix(col,vec3(.38,.08,.063),.15);
      }
    } else if(part<.5) {
      if(u>.242 && y>.86){
        float seam=(u-y*.23);
        col=seam>.235?navy:seam>.22?gold:seam>.09?slate:suit;
      } else if(y<.027) col=bone;
      else if(y<.133) col=navy;
      else if(y<.145) col=suit;
      else if(y<.98) {
        col=navy;
        if (u>.171 && y>.54) col=suit;
        if (y>.39 && y<.515 && z>.024) col=slate;
      } else {
        float band=y-.54*u-1.188;
        col=y<1.013 || y>1.41?navy:abs(band)<.012?bone:band<0.?suit:band<.083?slate:suit;
        if (u<.003 && z>.08 && y>1.013) col=gold;
        if (u<.006 && z>.08 && y>1.344 && y<1.38) col=gold;
        if (length(vec2(xyz.x-.093,y-1.315))<.014 && z>.05) col=gold;
      }
      col*=.985+.015*sin(y*2000.)*cos(1700.*xyz.x);
    }
    diffuseColor.rgb=mix(col,vec3(.39,.46,.49),monochrome);
    `);
};
function paint() {
  uniforms.suit.value.setHex(palette[p.palette]).convertSRGBToLinear();
  uniforms.monochrome.value=mode==="suit"?0:1;
}
function shadowMap(){
  const c=document.createElement("canvas");
  c.width=c.height=128;
  const ctx=c.getContext("2d"), g=ctx.createRadialGradient(64,64,0,64,64,64);
  g.addColorStop(0,"#1324348a"); g.addColorStop(.48,"#1c304033"); g.addColorStop(1,"#1c304000");
  ctx.fillStyle=g; ctx.fillRect(0,0,128,128);
  return new THREE.CanvasTexture(c);
}
const shadowMat=new THREE.MeshBasicMaterial({transparent:true,map:shadowMap(),depthWrite:false});
function actor(){
  const geo=new THREE.BufferGeometry(), positions=new THREE.BufferAttribute(new Float32Array(N),3);
  positions.setUsage(THREE.DynamicDrawUsage);
  geo.setAttribute("position",positions); geo.setAttribute("region",new THREE.BufferAttribute(zones,1));
  geo.setAttribute("bindPoint",new THREE.BufferAttribute(rest,3));
  geo.setIndex(new THREE.BufferAttribute(faces,1));
  const group=new THREE.Group(), mesh=new THREE.Mesh(geo,fabric), edges=new THREE.Mesh(geo,wire);
  mesh.frustumCulled=edges.frustumCulled=false;
  group.add(mesh,edges);
  for (const x of [-.17,.17,0]){
    const disc=new THREE.Mesh(new THREE.PlaneGeometry(x ? .35:1.54,x ? .55:.86),shadowMat);
    disc.position.set(x,.0001,.04); disc.rotation.x=-Math.PI/2; group.add(disc);
  }
  scene.add(group);
  return {group,geo,positions,edges};
}
const left=actor(), right=actor();
const floor=new THREE.GridHelper(8,32,0x8a9ca7,0x90a2af);
floor.material.transparent=true; floor.material.opacity=.19;
scene.add(floor);
const lerp=(a,b,w)=>a+(b-a)*w;
function sample(actor,mix) {
  const t=phase*24, a=Math.floor(t)%24, b=(a+1)%24, r=t%1, vertices=actor.positions.array;
  const style=actor===left?study.profile:p;
  const A=tracks[0].frames, B=tracks[1].frames, off=a*N, next=b*N;
  for(let i=0; i<N; i++){
    const x=lerp(A[off+i],A[next+i],r), y=lerp(B[off+i],B[next+i],r);
    vertices[i]=lerp(x,y,mix)/14000+legs[i]*style.legs+shoulders[i]*style.shoulders;
  }
  tracks.forEach((tr,j)=>{
    const w=(j ? mix : 1-mix)*p.smile/20000, size=tr.active.length*3;
    if (!w) return;
    for (let i=0; i<size; i++) {
      vertices[3*tr.active[Math.floor(i/3)]+i%3]+=w*lerp(tr.smile[a*size+i],tr.smile[b*size+i],r);
    }
  });
  actor.positions.needsUpdate=true;
  actor.geo.computeVertexNormals();
  actor.edges.visible=mode==="wire";
  actor.group.children[0].position.y=actor.edges.position.y=-lerp(tracks[0].floor,tracks[1].floor,mix);
  if(view==="face"){
    const eyes=tracks.map(tr=>tr.eyes[a].map((v,i)=>lerp(v,tr.eyes[b][i],r)));
    const y=lerp(eyes[0][1],eyes[1][1],mix)+actor.edges.position.y-.035+.07538*p.legs;
    camera.position.y+=y-controls.target.y; controls.target.y=y;
  }
}
function fit(){
  const aspect=canvas.clientWidth/canvas.clientHeight;
  renderer.setSize(canvas.clientWidth,canvas.clientHeight);
  camera.aspect=aspect;camera.updateProjectionMatrix();
  const face=view==="face", pair=view==="pair";
  const size=face ? .44 : 2.31;
  const d=Math.max(size,(pair?2.56:face?.4:1.36)/aspect)/.475;
  camera.position.set((pair?0:.17)*d,(face?1.59:.96)+d*.07,d);
  controls.target.set(0,face?1.59:.87,face?.06:0);controls.update();
  dirty=true;
}
function pressed(group,value){
  for(const b of $(group).querySelectorAll("button")) b.setAttribute("aria-pressed",String(b.value===value));
}
function sync(){
  for(const name of ["mix","smile","legs","shoulders","seconds"]){
    $(name).value=name==="seconds"?p[name]:100*p[name];
    $(name+"Val").textContent=["legs","shoulders"].includes(name)?p[name].toFixed(2):name==="seconds"?p[name].toFixed(2)+" s":Math.round(p[name]*100)+"%";
  }
  $("lightVal").textContent=$("light").value+"%";
  key.intensity=+$("light").value/110;
  pressed("views",view); pressed("modes",mode); pressed("colors",p.palette);
  canvas.classList.toggle("closeup",view==="face");
  $("label").textContent=view==="pair"?(reference?"B":"A")+" · Reference     /     Current blend":
    (view==="face"?"Facial study":"Full body")+"   /   "+p.palette;
  $("from").textContent="A  ·  Seed "+p.seed; $("to").textContent="B  ·  Seed "+p.target;
  $("fit").textContent="Neutral face error   ·   A "+tracks[0].error.toFixed(2)+" mm   /   B "+tracks[1].error.toFixed(2)+" mm. Studio interpolates shapes for display.";
  left.group.visible=view==="pair"; left.group.position.x=-.57;
  right.group.position.x=view==="pair"?.57:0; floor.visible=view!=="face";
  paint(); dirty=true;
}
function animate(on) {
  playing=on; $("play").textContent=on?"Ⅱ":"▶";
  $("play").setAttribute("aria-label",on?"Pause motion":"Play motion");
}
let previous=performance.now();
controls.addEventListener("change",()=>{dirty=true;});
function draw(now){
  if(playing) {phase=(phase+Math.min(.1,(now-previous)/1000)/p.seconds)%1;dirty=true;}
  previous=now;
  if(dirty) {
    dirty=false;
    if(view==="pair") sample(left,reference);
    sample(right,p.mix);
    controls.update();
    $("phase").value=phase*1000;
    $("clock").textContent=(phase*p.seconds).toFixed(2)+" / "+p.seconds.toFixed(2)+" s";
    renderer.render(scene,camera);
  }
  requestAnimationFrame(draw);
}
$("phase").oninput=e=>{animate(false); phase=+e.target.value/1000; dirty=true;};
$("play").onclick=()=>animate(!playing);
onkeydown=e=>{if(e.code==="Space"&&e.target===document.body){e.preventDefault();animate(!playing);}};
$("reset").onclick=fit;
function cancelEdit(){
  if(pending) $("proposal").textContent="Controls changed. Inspect the edit again.";
  pending=null; $("apply").disabled=true;
  $("receipt").disabled=true; $("result").textContent="";
}
for(const name of ["mix","smile","legs","shoulders","seconds","light"]){
  $(name).oninput=e=>{
    cancelEdit();
    if (name!=="light") p[name]=+e.target.value/(name==="seconds"?1:100);
    sync();
  };
}
for (const id of ["colors","modes","views"]) $(id).onclick=e=>{
  if(!e.target.value) return;
  if(id==="colors"){cancelEdit();p.palette=e.target.value;}
  if(id==="modes") mode=e.target.value;
  if(id==="views"){view=e.target.value;fit();}
  sync();
};
$("prompt").oninput=cancelEdit;
$("plan").onclick=()=>{
  cancelEdit();
  const actions={"slow down":{seconds:5}, slow:{seconds:5}, fast:{seconds:2}, smile:{smile:1},
    taller:{legs:.8}, shorter:{legs:-.8}, "broader shoulders":{shoulders:.75}, neutral:{smile:0}, "blend halfway":{mix:.5}, jade:{palette:"jade"}, ember:{palette:"ember"}, cobalt:{palette:"cobalt"}};
  const changes={};
  for(const part of $("prompt").value.toLowerCase().trim().replace(/[.!]+$/,"").split(/\s*(?:,|\band\b|\bthen\b)\s*/)){
    const key=part.replace(/^use /,""), action=Object.hasOwn(actions,key)?actions[key]:null;
    if(!action || Object.keys(action).some(k=>k in changes)){
      $("proposal").textContent="Choose one instruction per control. Try “smile and use jade”.";return;
    }
    Object.assign(changes,action);
  }
  pending=changes;
  $("proposal").textContent=Object.entries(changes).map(([k,v])=>k+" "+p[k]+" → "+v).join(" · ")+
    (["legs","shoulders","mix"].some(k=>k in changes && changes[k]!==p[k])?". Identity will change.":". Identity preserved.");
  $("apply").disabled=false;
};
$("apply").onclick=()=>{
  if(!pending) return;
  Object.assign(p,pending); sync();cancelEdit();$("proposal").textContent="Applied to this preview. Save a profile to keep it.";
};
function save(name,data){
  const a=document.createElement("a"),url=URL.createObjectURL(new Blob([data],{type:"application/octet-stream"}));
  a.download=name;a.href=url;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
$("save").onclick=()=>save("performer.json",JSON.stringify(p,null,2));
$("obj").onclick=()=>{
  animate(false);sample(right,p.mix);
  const lines=["# KINETIQ Studio preview / synthetic / metres / phase "+phase], xyz=right.positions.array;
  for(let i=0;i<N;i+=3) lines.push("v "+xyz[i]+" "+xyz[i+1]+" "+xyz[i+2]);
  for(let i=0;i<faces.length;i+=3) lines.push("f "+(faces[i]+1)+" "+(faces[i+1]+1)+" "+(faces[i+2]+1));
  save("study.obj",lines.join("\n"));
};
// The file build has no network permissions. Only the local launcher grants a session.
if(location.hostname==="127.0.0.1" && location.hash.startsWith("#local=")){
  const token=location.hash.slice(7);
  $("model").textContent="Gemma 4 · Local";
  $("status").textContent="Local Studio";
  $("proposal").textContent="Describe a greeting. Inspect the proposed edits before applying them.";
  $("localTools").hidden=false;
  async function request(path,args){
    const response=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Studio":token},
      body:JSON.stringify(args),signal:AbortSignal.timeout(98000)});
    if(!response.ok) throw Error("Request rejected");
    return response.json();
  }
  async function guarded(task){
    const panel=document.querySelector("aside");
    panel.inert=true;panel.setAttribute("aria-busy","true");
    try {await task();}
    catch {cancelEdit();$("proposal").textContent="Check the instruction, Ollama and the local Studio session.";}
    finally {panel.inert=false;panel.removeAttribute("aria-busy");}
  }
  $("plan").onclick=()=>guarded(async()=>{
    cancelEdit(); $("proposal").textContent="Interpreting with local Gemma…";
    const response=await request("/plan",{profile:p,prompt:$("prompt").value});
    const edits=Object.entries(response.explanation.changes);
    pending=response.profile;
    const modifies=edits.some(([k,[a,b]])=>["legs","shoulders","mix"].includes(k) && a!==b);
    $("proposal").textContent=edits.map(([k,[a,b]])=>k+" "+a+" → "+b).join(" · ")+
      (modifies?". Identity will change.":". Identity preserved.");
    $("apply").disabled=false;
  });
  $("apply").onclick=()=>guarded(async()=>{
    if(!pending) return;
    if(pending.wave!==p.wave || pending.turn!==p.turn){
      $("proposal").textContent="Evaluating new poses…";
      const data=await request("/motion",{profile:pending});
      data.tracks.forEach(unpack);
      tracks.splice(0,2,...data.tracks);
    }
    Object.assign(p,pending); sync(); cancelEdit();
    $("proposal").textContent="Preview applied. Check motion to rehearse the edited profile.";
  });
  $("verify").onclick=()=>guarded(async()=>{
    cancelEdit();
    $("result").textContent="Checking 25 samples…";
    const {checkpoint,approval,document:jsonFile}=await request("/check",{profile:p});
    const repair=checkpoint.repairs.length?" Proposed duration "+checkpoint.profile.seconds+" s.":"";
    $("result").textContent="25 samples · Peak wrist speed "+checkpoint.wrist_m_s.toFixed(2)+" m/s."+repair+
      " Face error "+checkpoint.metrics.heldout_mm.toFixed(2)+" mm. Review key "+approval;
    $("result").style.overflowWrap="anywhere";
    $("receipt").disabled=false;
    $("receipt").onclick=()=>save("checkpoint.json",jsonFile);
  });
}
new ResizeObserver(fit).observe(canvas);
sync();fit();requestAnimationFrame(draw);
})();
