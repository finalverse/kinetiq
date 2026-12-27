"use strict";
(async () => {
const $ = id => document.getElementById(id), stage=$("stage"), T=THREE;
const camera=new T.PerspectiveCamera(33,1,.02,220), scene=new T.Scene();
const renderer=new T.WebGLRenderer({antialias:true});
renderer.outputEncoding=T.sRGBEncoding;
renderer.setPixelRatio(Math.min(devicePixelRatio,1.65));
stage.append(renderer.domElement);
const orbit=new T.OrbitControls(camera,renderer.domElement);
orbit.enablePan=false; orbit.minDistance=.95; orbit.maxDistance=15; orbit.maxPolarAngle=Math.PI*.50;
const vec=(...args)=>new T.Vector3(...args);
let seed=712;
function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}
function mesh(geo,material,x,y,z,parent=scene){
  const object=new T.Mesh(geo,material);
  object.position.set(x,y,z);parent.add(object);return object;
}
const solid=color=>new T.MeshStandardMaterial({color,roughness:.83});
const plain=color=>new T.MeshBasicMaterial({color:new T.Color(color).convertSRGBToLinear()});
const box=(w,h,d,mat,x,y,z)=>mesh(new T.BoxGeometry(w,h,d),mat,x,y,z);
const sky=new T.ShaderMaterial({
  side:T.BackSide, depthWrite:false,
  vertexShader:'varying vec3 ray;void main(){ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 ray;
  void main(){
    vec3 d=normalize(ray);float t=clamp(d.y,0.,1.);
    vec3 col=mix(vec3(1.,.69,.48),vec3(.23,.34,.55),smoothstep(.012,.265,t));
    col=mix(col,vec3(.04,.105,.21),smoothstep(.14,.44,t));
    float s=distance(d,normalize(vec3(.105,.11,-1.)));
    col+=vec3(1.,.58,.2)*exp(-7.*s)*.38;
    col=mix(col,vec3(1.,.96,.78),1.-smoothstep(.031,.032,s));
    gl_FragColor=vec4(col,1.);
  }`});
const dome=mesh(new T.SphereGeometry(175,48,30),sky,0,0,0);
const water=new T.ShaderMaterial({
  uniforms:{clock:{value:0}},
  vertexShader:'varying vec3 p;void main(){p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader:`varying vec3 p;uniform float clock;
   float hash(vec2 q){return fract(sin(dot(q,vec2(13.1,78.2)))*14532.14);}
   void main(){
     float r=length(p.xy), t=clock*.55;
     float z=p.y*13.+sin(p.x*2.+t)*.6+sin(p.x*.33-p.y+t);
     float n=hash(vec2(floor(p.x*1.9+sin(t+floor(z))),floor(z)));
     float light=exp(-abs(p.x-.105*p.y-.7)/(.25+.035*r));
     vec3 color=mix(vec3(.07,.21,.29),vec3(.65,.54,.58),min(1.,r/29.));
     color+=n*.067+vec3(.97,.52,.24)*light*(.24+smoothstep(.58,.98,n));
     float glitter=step(.71,hash(vec2(floor(p.x*3.+.65*n),2.)));
     color+=vec3(1.,.67,.24)*glitter*smoothstep(.71,1.,n)*smoothstep(5.,23.,r)*.8;
     gl_FragColor=vec4(color,1.);
   }`});
mesh(new T.PlaneGeometry(220,220),water,0,-.56,0).rotation.x=-Math.PI/2;
for(let level=0;level<3;level++){
  const verts=[],radius=[95,65,40][level];
  for(let i=0;i<=360;i++){
    const a=i*Math.PI/180,x=Math.cos(a)*radius,z=Math.sin(a)*radius;
    const y=radius*((.056+.024*Math.sin(a*8+level)+.013*Math.cos(a*21+level)+.008*rand())*(1-.25*level));
    verts.push(x,y,z,x,-1,z);
  }
  const geo=new T.BufferGeometry(),indices=[];
  geo.setAttribute("position",new T.Float32BufferAttribute(verts,3));
  for(let j=0;j<720;j+=2) indices.push(j,j+1,j+2,j+1,j+3,j+2);
  geo.setIndex(indices);
  mesh(geo,new T.MeshBasicMaterial({color:new T.Color([0xb17d82,0x765f75,0x39455d][level]).convertSRGBToLinear(),side:T.DoubleSide}),0,0,0);
}
function points(vertices,color,size){
  const geo=new T.BufferGeometry();
  geo.setAttribute("position",new T.Float32BufferAttribute(vertices,3));
  scene.add(new T.Points(geo,new T.PointsMaterial({size,color})));
}
const skyline=[],stars=[];
for(let i=0;i<3500;i++){
  const a=rand()*Math.PI*2;
  stars.push(Math.cos(a)*115,16+rand()*90,Math.sin(a)*115);
}
points(stars,0xffedd1,.17);
const distant=[0x243042,0x30384e,0x232941,0x42394a,0x50445b].map(plain);
box(60,.18,4,distant[0],0,-.49,-23);
const windows=[];
for(let i=0;i<92;i++){
  const x=rand()*56-28,z=-22-rand()*3,h=.82+rand()**3*2;
  const width=.3+rand()*.7,mat=distant[i%5];
  box(width,h,.8,mat,x,h/2-.55,z);
  if(i%3===0)box(width*.58,.17,.4,mat,x,h-.52,z);
  if(i%7===0)box(.027,.42,.02,mat,x,h-.31,z);
  for(let u=.061;u<width-.04;u+=.087)for(let v=.27;v<h-.08;v+=.11){
    if(rand()>.53)windows.push([x+u-width/2,v-.55,z+.402]);
  }
  for(let j=0;j<6;j++) skyline.push(x+rand()*.34-.17,rand()*(h-.23)-.43,z+.41);
}
points(skyline,0xffce83,.049);
const win=new T.InstancedMesh(new T.PlaneGeometry(.038,.051),plain(0xffce83),windows.length);
windows.forEach((xyz,i)=>{
  win.setMatrixAt(i,new T.Matrix4().makeTranslation(...xyz));
  win.setColorAt(i,new T.Color().setScalar(.22+.78*rand()));
});
scene.add(win);
const key=new T.DirectionalLight(0xffe5cb,.95),rim=new T.DirectionalLight(0xffb26d,1.35);
key.position.set(-3,4,4);rim.position.set(2,3,-4);
scene.add(key,rim,new T.HemisphereLight(0xd6e4ff,0xb9a2ad,.53));
function texture(size,paint){
  const c=document.createElement("canvas");c.width=c.height=size;paint(c.getContext("2d"),size);
  const tex=new T.CanvasTexture(c);tex.encoding=T.sRGBEncoding;return tex;
}
const wood=texture(512,(ctx,n)=>{
  ctx.fillStyle="#896353";ctx.fillRect(0,0,n,n);
  for(let i=0;i<1600;i++){
    const y=rand()*n,x=rand()*n-180;
    ctx.fillStyle=rand()>.5?"#341b1519":"#fbd4961c";ctx.fillRect(x,y,40+rand()*390,.5+rand()*2);
  }
});
for(let i=0;i<34;i++){
  const plank=new T.MeshStandardMaterial({color:new T.Color().setScalar(.58+rand()*.4),map:wood});
  const cut=(i%3-1)*1.21+(rand()-.5)*.56;
  const z=i*.25-2.48;
  box(3+cut-.007,.12,.24,plank,(cut-3)/2,-.061,z);
  box(3-cut-.007,.12,.24,plank,(cut+3)/2,-.061,z);
}
const timber=solid(0x523c36),metal=solid(0x303640),rope=solid(0x987461);
for(const x of [-2.94,2.94]){
  for(let z=-2.5;z<6;z+=2){
    mesh(new T.CylinderGeometry(.085,.109,1.37,12),timber,x,.04,z);
    mesh(new T.CylinderGeometry(.092,.092,.07,16),metal,x,.71,z);
    if(z<5) mesh(new T.TubeGeometry(new T.QuadraticBezierCurve3(vec(x,.56,z),vec(x,.09,z+1),vec(x,.56,z+2)),18,.018,6,false),rope,0,0,0);
  }
}
function soft(color){
  return texture(128,(ctx,n)=>{
    const grad=ctx.createRadialGradient(64,64,0,64,64,64);
    grad.addColorStop(0,color+"e5");grad.addColorStop(.44,color+"5f");grad.addColorStop(1,color+"00");
    ctx.fillStyle=grad;ctx.fillRect(0,0,n,n);
  });
}
const shadow=new T.MeshBasicMaterial({map:soft("#110f1c"),transparent:true,depthWrite:false});
const halo=soft("#ffb854");
const pair=[],fixtures=new T.Group();
scene.add(fixtures);
for(let i=0;i<2;i++){
  const root=new T.Group();scene.add(root);root.position.x=i?.85:-.85;
  for(const x of [0,-.13,.13]){
    const o=mesh(new T.PlaneGeometry(x?.38:1.55,x?.48:.84),shadow,x,.004,.03,root);
    o.rotation.x=-Math.PI/2;
  }
  pair.push({root});
}
function release(obj){
  obj.traverse(n=>{
    if(!n.isMesh&&!n.isSprite)return;
    if(n.isMesh)n.geometry.dispose();
    if(n.material.map&&n.material.map!==halo)n.material.map.dispose();
    n.material.dispose();
  });
  obj.removeFromParent();
}
function lamps(site){
  for(const child of [...fixtures.children])release(child);
  if(!site.mesh)return;
  const v=[],parts={stem:[],light:[]};
  let part;
  for(const row of site.mesh.split("\n")){
    const [tag,...words]=row.split(" ");
    if(tag==="g")part=words[0];
    if(tag==="v")v.push(words.map(Number));
    if(tag==="f")for(const index of words)parts[part].push(...v[Number(index)-1]);
  }
  const approved=site.status==="placed";
  for(const k of Object.keys(parts)){
    const geo=new T.BufferGeometry();
    geo.setAttribute("position",new T.Float32BufferAttribute(parts[k],3));geo.computeVertexNormals();
    const mat=approved?(k==="stem"?solid(0x0b141a):plain(0xffefad)):new T.MeshBasicMaterial({wireframe:true,color:0x9affed});
    mat.side=T.DoubleSide;
    mesh(geo,mat,0,0,0,fixtures);
  }
  if(approved) for(const [x,north] of site.design.blockers){
    const glow=new T.Sprite(new T.SpriteMaterial({map:halo,transparent:true,blending:T.AdditiveBlending,depthWrite:false}));
    glow.position.set(x,5.22,-north+.16);glow.scale.setScalar(1.22);fixtures.add(glow);
    const lamp=new T.PointLight(0xffb471,1.7,8);lamp.position.set(x,5,-north);fixtures.add(lamp);
  }
}
let running=!matchMedia("(prefers-reduced-motion: reduce)").matches,view="pair",last=0,start=0,frames=0;
function fit(){
  const w=stage.clientWidth,h=stage.clientHeight;
  renderer.setSize(w,h);camera.aspect=w/h;camera.updateProjectionMatrix();
  const portrait=view==="iris"||view==="ren",wide=view==="wide";
  const x=portrait?(view==="iris"?-.85:.85):0,y=portrait?1.435:wide?2.38:.91;
  const d=Math.max(portrait?1.85:wide?14.3:4.92,(portrait?1:wide?12:6.35)/camera.aspect);
  camera.position.set(x+(portrait?-.13:0)*d,y+d*(wide?.095:.061),d);
  orbit.target.set(x,y,0);orbit.update();
  for(const button of document.querySelectorAll("nav button[value]"))button.setAttribute("aria-pressed",button.value===view);
}
new ResizeObserver(fit).observe(stage);
$("play").textContent=running?"Pause":"Play";
document.querySelector("nav").onclick=e=>{
  if(e.target.value){view=e.target.value;fit();}
  if(e.target.id==="play"){running=!running;$("play").textContent=running?"Pause":"Play";}
};
function frame(t){
  const dt=Math.min(.08,(t-last)/1000);last=t;
  if(running){
    water.uniforms.clock.value+=dt;
    for(const actor of pair)actor.mixer?.update(dt);
  }
  dome.position.copy(camera.position);renderer.render(scene,camera);
  if(++frames && t-start>=1500){$("fps").textContent=Math.round(1000*frames/(t-start))+" fps";start=t;frames=0;}
  requestAnimationFrame(frame);
}
fit();requestAnimationFrame(frame);

let current,busy=false;
const labels={initialize:"Prepare bodies",activate:"Activate pair",enter:"Enter world",meet:"Exchange a greeting",
  design:"Design pier lamps",advise:"Consult local AI",place:"Approve local trial",decline:"Decline",
  inspect:"Inspect placement",remove:"Remove lamps",switch:"Switch Iris","switch-ren":"Switch Ren",suspend:"Suspend",
  restore:"Resume",leave:"Leave",transfer:"Travel",retire:"Retire"};
async function request(path,args={}){
  const response=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json","X-Studio":location.hash.slice(7)},body:JSON.stringify(args)});
  if(!response.ok)throw Error("Request refused or service unavailable. Refresh to check the last saved state.");
  return response.json();
}
async function updateBody(person,i){
  const actor=pair[i],row=current.site.records[i];
  if(row){
    const [east,north,up]=row.position;
    actor.root.position.set(east-8,up,8-north);
  }
  actor.root.rotation.y=(i?-1:1)*(person.pose==="nod"?.76:.22);
  if(actor.key===person.key)return;
  const result=await request("/body",{slot:i,key:person.key});
  const raw=Uint8Array.from(atob(result.data),v=>v.charCodeAt(0));
  const model=await new Promise((ok,fail)=>new T.GLTFLoader().parse(raw.buffer,"",ok,fail));
  if(actor.model){
    actor.mixer.stopAllAction();actor.mixer.uncacheRoot(actor.model);release(actor.model);
  }
  actor.model=model.scene;actor.root.add(model.scene);
  actor.mixer=new T.AnimationMixer(model.scene);
  actor.mixer.clipAction(model.animations[0]).play();
  actor.mixer.setTime(i?.46:.15);actor.key=person.key;
}
function add(parent,tag,text,cls){
  const el=document.createElement(tag);
  if(cls)el.className=cls;
  el.textContent=text;parent.append(el);return el;
}
function display(){
  const {world,state,site,metrics,people,plans,revision,history,canExport}=current;
  const here=state==="resident",review=site.status==="review",active=site.status==="placed";
  $("phase").textContent=state;
  $("world").textContent=world==="Pier"?"Evening Pier":"Quiet Inlet";
  $("revision").textContent="Edition  ·  "+String(revision).padStart(3,"0");
  $("eyeline").textContent="Finalverse   /   "+(here?"Local world":"Cast preview");
  $("caption").textContent=here?(review?"Lamp preview · Wireframe":active?"Pier lamps · Private trial":"Two residents at dusk"):"Synthetic performers · Outside the live world";
  $("title").textContent=!here?"The lightkeepers":!site.contacts?"First encounter":review?"Review the lamps":active?"Light on the pier":site.status==="empty"?"A shared project":"Trial closed";
  const tips={registered:"Meet Iris and Ren. Prepare their two generated bodies before entering the harbor.",
    ready:"Both bodies passed the preview checks. Activate their movement and expressions.",
    active:"Enter a private edition. Each resident gets a separate journal and a place on the pier.",
    suspended:"Both residents are offline. Resume the visit or leave with a saved checkpoint.",
    departed:"Revisit this world or travel with the same identities. Contacts and journals stay behind."};
  $("brief").textContent=tips[state]||(!site.contacts?"Ask both residents to greet each other. A contact is recorded only after both are available.":
    review?"Two edge lamps · "+site.design.triangles+" triangles. The central path passed the movement test. Approving uses one local work unit.":
    active?"The trial is saved. Inspect the placement, revisit after departure or remove both lamps. Removal keeps the work record.":
    site.status==="empty"?"Both residents nodded. Generate a lighting proposal and test the central walkway before deciding.":
    "This proposal is closed. You can change embodiment or travel to the other world after leaving.");
  $("actions").replaceChildren();
  for(const op of Object.keys(plans)){
    const dissent=site.votes.some(v=>v.choice==="defer");
    const btn=add($("actions"),"button",op==="place"&&dissent?"Override advice and approve trial":op==="transfer"?"Travel to "+(world==="Pier"?"Inlet":"Pier"):labels[op]);
    btn.dataset.op=op;btn.onclick=()=>sync(op);
  }
  $("count").textContent=metrics.occupancy+" present";
  $("cast").replaceChildren();
  people.forEach((p,i)=>{
    const row=add($("cast"),"div","","person"),name=i?"Ren":"Iris";
    const badge=add(row,"i",name[0]);badge.style.background={jade:"#217867",ember:"#b6512c",cobalt:"#395ab3"}[p.palette];
    const col=add(row,"div","");add(col,"b",name+" · "+(i?"Maker":"Surveyor"));
    add(col,"span",[p.cognition,p.palette,p.pose||p.suit].join(" · "));
    if(canExport)add(row,"button","Save").onclick=()=>sync("save",i);
  });
  $("tick").textContent="Tick "+site.tick;
  $("ledger").replaceChildren();
  const entries=[["Visits",site.visits],["Iris → Ren contacts",site.contacts],["Work units left",site.units],["Pier lamps",site.status]];
  if(site.design)entries.push(["Surface",site.design.area.toFixed(2)+" m²"],["Inspections",site.inspections]);
  site.records.forEach((r,i)=>entries.push([i?"Ren · ENU":"Iris · ENU",r.position.join(", ")+" m"]));
  for(const [key,value] of entries){add($("ledger"),"dt",key);add($("ledger"),"dd",value);}
  $("opinions").replaceChildren();
  if(review&&site.votes.length)add($("opinions"),"p",site.votes[0].model+" · Advisory only");
  if(review)for(const v of site.votes)add($("opinions"),"p",v.role+" · "+v.choice+" ("+v.reason+")");
  $("log").textContent=history.join("  →  ");
  $("policy").textContent=current.available.join(" and ")+" · "+(current.access==="operator"?"Operator control":"Read only")+" · Local export "+(canExport?"enabled":"disabled");
}
async function sync(op,slot){
  if(busy)return;
  busy=true;
  $("note").textContent="";$("message").hidden=false;
  $("message").textContent=op==="advise"?"Checking local AI availability…":"Preparing the scene…";
  document.querySelectorAll("aside button").forEach(b=>b.disabled=true);
  try{
    if(op==="save"){
      const result=await request("/save",{slot,key:current.people[slot].key});
      $("note").textContent="Saved in "+result.saved;
      return;
    }
    current=op?await request("/apply",{op,approval:current.plans[op]}):await request("/view");
    await Promise.all(current.people.map(updateBody));
    lamps(current.site);display();
    if(["design","inspect","place","remove","decline","meet","transfer"].includes(op)){
      view=["design","place","inspect"].includes(op)?"wide":"pair";fit();
    }
    if(current.state==="suspended"||op==="restore"){
      running=op==="restore";$("play").textContent=running?"Pause":"Play";
    }
  }catch(e){
    $("note").textContent=e.message||"Unable to display this edition.";
    if(!current||!pair.every(p=>p.model))add($("actions"),"button","Retry").onclick=()=>location.reload();
  }finally{
    busy=false;$("message").hidden=true;
    document.querySelectorAll("aside button").forEach(b=>b.disabled=false);
  }
}
$("directions").onsubmit=async e=>{
  e.preventDefault();
  try{
    const plan=await request("/suggest",{text:$("intent").value});
    const btn=document.querySelector('[data-op="'+plan.op+'"]');
    btn.focus();btn.scrollIntoView({block:"nearest"});
    $("note").textContent="Suggested action · "+btn.textContent+". Click to confirm.";
    $("help").textContent="";
  }catch{$("help").textContent="No matching action is available. Try one short request.";}
};
await sync();
})();
