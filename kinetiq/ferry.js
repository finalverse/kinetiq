"use strict";
const $=id=>document.getElementById(id), T=THREE, V=(...args)=>new T.Vector3(...args);
const worlds=archive.worlds, people=[..."ABCDEFGH"], policy=r=>r.policy==="utility"?"Rules":"Local AI";
const paired=r=>worlds.find(w=>w.report.seed===r.seed&&w.report.condition===r.condition&&w.report.policy!==r.policy);
let w=worlds.find(x=>x.report.policy==="local_ai"&&x.report.uses.length)||worlds[0], t=1, actor=w.report.workers[0]||"A", playing=false;
const renderer=new T.WebGLRenderer({canvas:$("view"),antialias:true,preserveDrawingBuffer:true});
renderer.outputEncoding=T.sRGBEncoding;
const scene=new T.Scene(), camera=new T.PerspectiveCamera(48,1,.05,460);
scene.fog=new T.FogExp2(0xd99787,.0053);
const controls=new T.OrbitControls(camera,$("view"));
controls.maxPolarAngle=1.51;controls.maxDistance=150;controls.minDistance=1.8;
let free=false,loop=0;
controls.addEventListener("start",()=>free=true);
controls.addEventListener("change",()=>{if(free)renderer.render(scene,camera)});
const sky=new T.Mesh(new T.SphereGeometry(310,48,24),new T.ShaderMaterial({
  side:T.BackSide,depthWrite:false,vertexShader:"varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader:"varying vec3 d;void main(){vec3 r=normalize(d);float h=max(0.,r.y);float s=distance(r,normalize(vec3(-.26,.097,-1.)));vec3 c=mix(vec3(1.,.64,.38),vec3(.12,.24,.41),smoothstep(0.,.59,h));c+=vec3(.26,.27,.2)*exp(-s*6.)+.6*(1.-smoothstep(.052,.054,s));gl_FragColor=vec4(c,1.);}"
}));
scene.add(sky);
const water=new T.Mesh(new T.PlaneGeometry(590,590),new T.ShaderMaterial({
  uniforms:{sec:{value:0}},vertexShader:"varying vec3 p; void main(){p=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}",
  fragmentShader:"varying vec3 p; uniform float sec; void main(){vec3 r=normalize(p-cameraPosition);float a=sin(p.z*7.+sin(p.x*.86+sec)*1.3+sec)*.5+.5*sin(p.z*13.-sec*2.+p.x*2.); float h=pow(1.-abs(r.y),5.);float g=exp(-abs(r.x+.31+.03*a)*13.)*max(0.,-r.z);vec3 c=mix(vec3(.042,.15,.19),vec3(.46,.5,.57),h)+a*.037+vec3(.88,.43,.17)*g*(h+.24)*smoothstep(-.2,.82,a);gl_FragColor=vec4(c,1.);}"
}));
water.rotation.x=-Math.PI/2;water.position.y=-.48;scene.add(water);
scene.add(new T.HemisphereLight(0xedeaff,0x655772,.62));
const sun=new T.DirectionalLight(0xffaa6b,1.85);sun.position.set(-8,5,-18);scene.add(sun);
renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
sun.castShadow=true;sun.shadow.mapSize.set(1536,1536);
Object.assign(sun.shadow.camera,{left:-23,right:23,bottom:-16,top:16,near:.1,far:65});
sun.shadow.normalBias=.016;sun.shadow.bias=-.0002;scene.add(sun.target);
const fill=new T.DirectionalLight(0xffdec9,.42);fill.position.set(3,5,4);scene.add(fill);
const cube=new T.BoxGeometry(), batches=new Map();
function blocks(color,x,y,z,a,b,c,angle=0,glow=false){
  const key=color+(glow?"lit":"");
  if(!batches.has(key))batches.set(key,{color,glow,items:[]});
  const m=new T.Matrix4().makeRotationY(angle);m.scale(V(a,b,c));m.setPosition(x,y,z);
  batches.get(key).items.push(m);
}
const wood=[0x92614b,0x91624e,0x855946,0x885f4e,0x9a6a54], dark=0x29373a, gold=0xffd990;
const routeMarks=new T.Group();scene.add(routeMarks);
function planks(x,z,length,width,angle=0,rail=true){
  const n=Math.ceil(length/.31);
  function at(offset,along,y,a,b,c,color,lit=false){
    blocks(color,x+offset*Math.cos(angle)+along*Math.sin(angle),y,z+along*Math.cos(angle)-offset*Math.sin(angle),a,b,c,angle,lit);
  }
  for(let i=0;i<n;i++)at(0,(i+.5-n/2)*length/n,-.09,width,.18,length/n-.009,wood[(i*13%17)%5]);
  if(rail)for(const sign of [-1,1]){
    const edge=sign*width/2;
    at(edge,0,.55,.06,.055,length,dark);at(edge,0,.94,.092,.08,length,0xb48c68);
    for(let j=0;j<length;j+=3.7){
      at(edge,j-length/2,.23,.15,1.7,.15,dark);
      at(edge,j-length/2,1.09,.13,.09,.13,gold,true);
    }
  }
}
planks(13,-1.5,30,52,0,false);
planks(13,-65,26,52,0,false);
for(const x of [-9,9,36]){
  planks(x,-34.25,36.5,3.4);
  const line=new T.Line(new T.BufferGeometry().setFromPoints([V(x,.025,-15),V(x,.025,-52),V(0,.025,-77)]),
    new T.LineDashedMaterial({color:0x98f6ea,dashSize:1,gapSize:.45}));
  line.computeLineDistances();routeMarks.add(line);
}
for(const z of [13,-16,-53,-77])for(let i=-12;i<=38;i+=3){
  if(z===-77&&i===0)continue;
  if(z===-16||z===-53){if([-9,9,36].some(x=>Math.abs(x-i)<3))continue}
  blocks(dark,i,.09,z,.28,1.4,.28);
  blocks(0xdfb788,i,.82,z,.29,.07,.29);
}
// Ferry, cabin, wheelhouse, illuminated ports and railings.
for(const [h,a,b,c,k] of [[0,25,2,6,0x153442],[1,25,.42,6,0xac4433],[2.3,20,2.4,5,0xffe7bd],[3.55,22,.26,6,dark],[4.48,7,1.8,4,0xe8ddbd],[5.46,8,.25,5,dark],[6.6,.14,3,.14,dark]]){
  blocks(k,0,h,-81.5,a,b,c);
}
for(let i=-9;i<=9;i+=1.5)blocks(gold,i,2.4,-78.96,1.03,.92,.14,0,true);
for(let i=-3;i<=3;i++)blocks(0x224859,i,4.68,-79.44,.82,1,.14);
blocks(0xe15741,-5.7,4.66,-82,1.35,2,1.6);blocks(dark,-5.7,5.76,-82,1.45,.36,1.7);
blocks(0xffb369,0,7.91,-81.5,3,.14,.14,0,true);
for(let layer=0;layer<3;layer++){
  const points=[],N=820,r=110+layer*31;
  for(let j=0;j<N;j++){
    const a=j/N*Math.PI*2;
    const h=3.3+layer*3.4+2*Math.sin(7*a+layer)+1.45*Math.cos(13*a)+Math.cos(23*a+layer*7)+Math.sin(62*a)*.54+Math.sin(j*194)*.42;
    for(const y of [-2,h])points.push(r*Math.cos(a),y,r*Math.sin(a));
    if(!layer && j%3===1)blocks(gold,r*.94*Math.cos(a),1+Math.sin(j)*.52,r*.94*Math.sin(a),.33,.24,.33,0,true);
  }
  const ridge=new T.BufferGeometry(),idx=[];
  for(let j=0;j<N*2;j+=2){const k=(j+2)%(2*N);idx.push(j,j+1,k,k,j+1,k+1)}
  ridge.setIndex(idx);ridge.setAttribute("position",new T.Float32BufferAttribute(points,3));
  scene.add(new T.Mesh(ridge,new T.MeshBasicMaterial({color:[0x040b11,0x1b1625,0x241d28][layer],side:T.DoubleSide})));
}
for(const {items,color,glow} of batches.values()){
  const mesh=new T.InstancedMesh(cube,glow?new T.MeshBasicMaterial({color}):new T.MeshLambertMaterial({color:new T.Color(color).convertSRGBToLinear()}),items.length);
  mesh.castShadow=mesh.receiveShadow=!glow;
  if(wood.includes(color)){
    mesh.material.onBeforeCompile=shader=>{
      shader.vertexShader="varying vec3 grain;\n"+shader.vertexShader.replace("#include <begin_vertex>","#include <begin_vertex>\ngrain=(instanceMatrix*vec4(position,1.)).xyz;");
      shader.fragmentShader="varying vec3 grain;\n"+shader.fragmentShader.replace("#include <color_fragment>", "#include <color_fragment>\nfloat a=grain.z*276.+sin(grain.x*1.4+grain.z*4.)*4.;diffuseColor.rgb*=.76+.052*sin(a)+.034*sin(a*2.32+grain.x*7.)+.08*sin(grain.z*13.);");
    };
  }
  items.forEach((m,i)=>mesh.setMatrixAt(i,m));scene.add(mesh);
}
const light=new T.Group(), halo=new T.PointLight(0xffb951,0,10), grips=new T.Group();
scene.add(light);light.add(halo,grips);halo.position.y=2.1;
const surface=new T.BufferGeometry();surface.setAttribute("position",new T.Float32BufferAttribute(archive.lamp.flat(),3));surface.computeVertexNormals();
light.add(new T.Mesh(surface,new T.MeshStandardMaterial({color:0x945327,side:T.DoubleSide})));
function box(group,c,x,y,z,a,b,d){
  const m=new T.Mesh(cube,new T.MeshLambertMaterial({color:c}));m.scale.set(a,b,d);m.position.set(x,y,z);group.add(m);return m;
}
box(light,0x49372c,0,1.06,0,1.04,.05,.05);box(light,dark,0,.045,0,.48,.09,.28);
for(const sign of [-1,1]){
  const handle=new T.Mesh(new T.SphereGeometry(.061),new T.MeshBasicMaterial({color:0x4fffd4}));
  handle.position.set(.52*sign,1.06,0);grips.add(handle);
}
const bulb=new T.Mesh(new T.SphereGeometry(.16),new T.MeshBasicMaterial({color:0xffeda1}));bulb.position.y=2.09;light.add(bulb);
const gate=new T.Group();scene.add(gate);
box(gate,0xc5482d,0,.85,0,3.4,.35,.12);
for(let x=-1.4;x<=1.5;x+=.55)box(gate,0xffffff,x,.85,.071,.26,.35,.02);
for(let x of [-1.4,1.4])box(gate,dark,x,.49,0,.13,1,.16);
function disk(glow){
  const c=document.createElement("canvas");c.width=c.height=128;const ctx=c.getContext("2d");
  const g=ctx.createRadialGradient(64,64,3,64,64,63);
  g.addColorStop(0,glow?"#ffcc55ec":"#160f19bd");g.addColorStop(1,"#00000000");ctx.fillStyle=g;ctx.fillRect(0,0,128,128);
  return new T.CanvasTexture(c);
}
const glint=new T.Sprite(new T.SpriteMaterial({map:disk(true),blending:T.AdditiveBlending,depthWrite:false}));
glint.scale.set(2,2,1);bulb.add(glint);
const shadow=disk(false), cast=[];
async function loadBody(data,i){
  const buffer=Uint8Array.from(atob(data),c=>c.charCodeAt(0)).buffer;
  const {scene:body}=await new Promise((ok,fail)=>new T.GLTFLoader().parse(buffer,"",ok,fail));
  const bones={};body.traverse(o=>{if(o.isBone)bones[o.name]=o;if(o.isMesh){o.frustumCulled=false;o.castShadow=true}});
  const shade=new T.Mesh(new T.PlaneGeometry(1.38,.9),new T.MeshBasicMaterial({map:shadow,transparent:true,depthWrite:false}));
  shade.position.y=.012;shade.rotation.x=-Math.PI/2;body.add(shade);
  const ring=new T.Mesh(new T.RingGeometry(.43,.46,48),new T.MeshBasicMaterial({color:0x7bfce1,side:T.DoubleSide}));
  ring.rotation.x=-Math.PI/2;ring.position.y=.024;body.add(ring);
  scene.add(body);cast[i]={body,bones,ring};
}
function pose(index,time,moving,hand){
  const {bones}=cast[index],step=moving?Math.sin(time*5.9+index):0;
  for(const [i,s] of ["left_","right_"].entries()){
    let k=i===0?step:-step;
    bones[s+"leg"].rotation.x=.38*k;
    bones[s+"knee"].rotation.x=.48*Math.max(0,k);
    bones[s+"foot"].rotation.x=-.18*k;
    if(hand===i){
      const v=archive.rig[index].grips[i].angles;
      for(const [j,key] of ["arm","elbow"].entries()){
        const axis=V(...v.slice(j*3,j*3+3)), angle=axis.length();
        bones[s+key].quaternion.setFromAxisAngle(axis.normalize(),angle);
      }
    }else{
      bones[s+"arm"].rotation.set(-.29*k,0,(i?1:-1)*.59);
      bones[s+"elbow"].rotation.set(-.19,0,0);
    }
  }
}

const at=(q=w,sec=t)=>q.frames[Math.min(119,Math.max(0,Math.floor(sec)-1))];
const mix=(a,b)=>a.map((v,i)=>v+(b[i]-v)*(t%1));
const tally=(r,n)=>people.filter(a=>!r.misses.includes(a)&&r.arrivals[a]<=n).length;
const on=id=>$(id).getAttribute("aria-pressed")==="true";
const names={live:"Live AI",utility:"Rules",deferred:"Deferred",unavailable:"No model",rejected:"Rejected",timeout:"Timed out"};
function map(){
  const ctx=$("map").getContext("2d");ctx.clearRect(0,0,600,324);
  for(const [i,q] of [w,paired(w.report)].entries()){
    const f=at(q),r=q.report,cx=103+300*i;
    ctx.fillStyle=i?"#aec3ca":"#94e7d3";ctx.font="bold 23px system-ui";
    ctx.fillText(policy(r)+"   "+tally(r,t)+" / 8",20+300*i,35);
    const pt=([x,y])=>[cx+x*4.4,270-y*2.63];
    for(const [x,k] of [[9,"east"],[-9,"west"],[36,"loop"]]){
      ctx.strokeStyle=f.closed===k?"#f06f50":f.light.paid&&f.light.side===k?"#ffd185":"#517680";
      ctx.lineWidth=7;ctx.beginPath();ctx.moveTo(...pt([0,0]));
      for(const xy of [[x,15],[x,52],[0,77]])ctx.lineTo(...pt(xy));
      ctx.stroke();
    }
    ctx.fillStyle="#ffd185";ctx.beginPath();ctx.arc(...pt(f.light.pos),10,0,Math.PI*2);ctx.fill();
    for(const a of people){
      ctx.fillStyle=a===actor?"#7effdf":"#f7f2e7";ctx.beginPath();
      ctx.arc(...pt(f.people[a][0]),a===actor?10:6,0,Math.PI*2);ctx.fill();
    }
    ctx.fillStyle="#ffe2af";ctx.font="19px system-ui";ctx.fillText(f.light.status,163+i*300,300);
  }
}
function inspect(){
  const f=at(),r=w.report, l=f.light, sec=Math.floor(t);
  $("clock").textContent=[Math.floor((120-sec)/60),(120-sec)%60].map(x=>String(x).padStart(2,"0")).join(":");
  $("tag").textContent=(r.fork?"Private fork":"Replay")+" · "+policy(r)+" · "+r.condition;
  $("tick").textContent=sec+" / 120 s";$("scrub").value=t;
  $("count").textContent=tally(r,sec)+" / 8";
  const recent=w.frames.slice(0,sec).findLastIndex(x=>x.decisions[actor]);
  const [source,verb,target,signs]=w.frames[recent].decisions[actor];
  const checked=["live","utility"].includes(source);
  $("event").textContent=actor+" · "+names[source]+" at "+(recent+1)+" s · "+verb+" "+(target||"")+" · "+(checked?"decision permit checked":"no new permit");
  $("seen").textContent=(signs.join(" · ")||"No new signs")+" · "+(f.people[actor][3]?"boarded at "+f.people[actor][3]+" s":l.crew.includes(actor)?"on crew":f.people[actor][2]?"route "+f.people[actor][2]:"at pier");
  const benefit=r.uses.filter(u=>u[0]<=t).at(-1);
  let title=l.paid?"Light installed · "+l.side:l.crew.length?l.crew.join(" + ")+" · "+l.status:"Beacon at rest";
  let line=l.paid?"Two work permits · one stock receipt":l.crew.length?"Two offers matched · no charge yet":"No active commitment";
  if(f.closed)line+=" · "+f.closed+" closed";
  if(f.notes.some(n=>n[0]==="obstruction"))title="Carry stopped · path obstructed";
  if(benefit)line=benefit[1]+" used the lit route at "+benefit[0]+" s · "+benefit[2]+" s estimated saving";
  if(on("grip"))line=f.contact===null?"No measured contact":"Max sampled error "+(1000*f.contact).toFixed(3)+" mm · 18 samples";
  if(sec===120){title="Ferry departed";line=tally(r,sec)+" on time · "+r.misses.length+" missed their deadline"}
  $("caption").replaceChildren(Object.assign(document.createElement("b"),{textContent:title}),line);
  map();
}
function draw(){
  const f=at(),g=at(w,t+1),l=f.light,load=mix(l.pos,g.light.pos);
  let selected;
  for(const a of people){
    const [pos,id,,arrived]=f.people[a], next=g.people[a][0],p=mix(pos,next);
    const {body,ring}=cast[id],i=l.crew.indexOf(a),carrying=i!==-1&&l.status!=="approach";
    body.visible=!arrived;ring.visible=a===actor;
    body.position.set(p[0],0,-p[1]);
    let dx=next[0]-pos[0],dy=next[1]-pos[1];
    body.rotation.y=carrying?Math.PI:Math.hypot(dx,dy)>.001?Math.atan2(dx,-dy):Math.PI;
    pose(id,t,Math.hypot(dx,dy)>.001,carrying?1-i:-1);
    if(a===actor)selected=p;
  }
  light.position.set(load[0],0,-load[1]);halo.intensity=l.paid?4:0;bulb.visible=!!l.paid;
  grips.visible=on("grip");gate.visible=!!f.closed;gate.position.set(f.closed==="west"?-9:9,0,-16);
  routeMarks.visible=on("route");water.material.uniforms.sec.value=t;
  if(!free){
    const narrow=camera.aspect<1.15, cam=$("camera").value;
    let target=V(load[0],1.23,-load[1]),eye=V(3.6,2.5,narrow?10:6.5);
    if(cam==="lamp"){
      const opening=Math.max(0,Math.min(1,(10-t)/9));
      target.z+=opening*4;
      eye=V(2.25,1.63,narrow?9:5.65).lerp(V(2.4,4.7,narrow?24:16),opening);
    }
    if(cam==="air"){target=V(12,0,-32);eye=V(0,narrow?126:96,27)}
    if(cam==="follow"){target=V(selected[0],1,-selected[1]);eye=V(3.6,1.6,narrow?5:3.4)}
    if(cam==="ferry"){target=V(0,1.6,-76);eye=V(10,4,narrow?27:15)}
    camera.position.copy(target).add(eye);
    controls.target.copy(target);controls.update();
  }
  sun.target.position.copy(controls.target);sun.position.copy(controls.target).add(V(-8,7,-21));
  sky.position.copy(camera.position);renderer.render(scene,camera);inspect();
}
function jump(sec){loop++;playing=false;$("play").textContent="Play";t=sec;draw()}
function select(q){
  w=q;free=false;$("world").value=worlds.indexOf(q);
  const r=q.report;$("jumps").replaceChildren();
  for(const [name,n,a] of [["Offer",r.reservations[0]?.[0],r.reservations[0]?.[2]],["Change",36],["Install",r.paid],["Use",r.uses[0]?.[0],r.uses[0]?.[1]],["End",120]]){
    if(!n)continue;
    const b=document.createElement("button");b.textContent=name;
    b.onclick=()=>{if(a)$("person").value=actor=a;free=false;$("camera").value=name==="Use"?"follow":name==="End"?"ferry":"lamp";jump(n)};
    $("jumps").append(b);
  }
  jump(t);
}
function option(q){
  const r=q.report;
  $("world").add(new Option((r.fork?"Fork":String(r.seq).padStart(2,"0"))+" · "+r.seed+" · "+r.condition+" · "+policy(r),worlds.indexOf(q)));
}
function resize(){
  const {clientWidth:x,clientHeight:y}=$("stage");
  renderer.setPixelRatio(Math.min(devicePixelRatio,1.6));renderer.setSize(x,y,false);camera.aspect=x/y;camera.updateProjectionMatrix();draw();
}
function run(){
  archive.models=null;
  worlds.forEach(option);people.forEach(a=>$("person").add(new Option("Actor "+a,a)));
  $("person").value=actor;
  $("person").onchange=e=>{actor=e.target.value;free=false;draw()};
  $("crew").onclick=()=>{const r=w.report;actor=$("person").value=r.reservations[0]?.[2]||actor;
    $("camera").value="lamp";free=false;jump(r.reservations[0]?.[0]||1)};
  $("world").onchange=e=>select(worlds[Number(e.target.value)]);
  $("swap").onclick=()=>select(paired(w.report));
  $("camera").onchange=()=>{free=false;draw()};
  $("follow").onclick=()=>{$("camera").value="follow";free=false;draw()};
  for(const id of ["route","grip"])$(id).onclick=()=>{$(id).setAttribute("aria-pressed",String(!on(id)));draw()};
  $("scrub").oninput=e=>jump(+e.target.value);
  $("play").onclick=()=>{
    if(playing)return jump(t);
    if(t>=120)t=1;
    playing=true;$("play").textContent="Pause";
    const token=++loop;let last=performance.now();
    function animate(now){
      if(!playing||token!==loop)return;
      t+=Math.min(.3,(now-last)/1000)*1.5;last=now;
      if(t>=120)return jump(120);
      draw();requestAnimationFrame(animate);
    }
    requestAnimationFrame(animate);
  };
  const local=location.protocol==="http:"&&location.hash.startsWith("#local=");
  $("fork").disabled=!local;
  $("job").textContent=local?"Starts from this opening layout. AI trials use local Fabric.":"Offline replay · no model or writes";
  async function post(route,payload={}){
    const res=await fetch(route,{method:"POST",headers:{"Content-Type":"application/json","X-Studio":location.hash.slice(7)},body:JSON.stringify(payload)});
    if(!res.ok)throw Error();return res.json();
  }
  $("stop").onclick=()=>post("/stop").catch(()=>$("job").textContent="Worker unavailable");
  $("fork").onclick=async()=>{
    $("stop").hidden=false;$("fork").disabled=true;$("job").textContent="Running a separate trial…";
    try{
      let state=await post("/new",{seq:w.report.seq});
      while(state.state==="running"){
        await new Promise(r=>setTimeout(r,440));state=await post("/status");
      }
      if(state.state==="ready"){
        worlds.push(state.world);option(state.world);t=1;select(state.world);
        $("job").textContent="Verified fork · excluded from study";
      }else $("job").textContent="Trial "+state.state+" · excluded";
    }catch{$("job").textContent="Worker unavailable · no verified result"}
    finally{$("stop").hidden=true;$("fork").disabled=false}
  };
  window.showTime=(seq,time,cam,key)=>{
    actor=$("person").value=key;$("camera").value=cam;t=time;
    if(w!==worlds[seq-1])select(worlds[seq-1]);else jump(time);
  };
  resize();select(w);window.addEventListener("resize",resize);$("loading").hidden=true;
}
Promise.all(archive.models.map(loadBody)).then(run).catch(e=>{$("loading").textContent="Performer unavailable";console.error(e)});
