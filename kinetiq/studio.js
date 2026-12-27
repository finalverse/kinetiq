// KINETIQ Studio. Shared by standalone exports and the product page.
function KinetiqStudio(root, mesh, start = {}) {
  const canvas = root.querySelector('canvas');
  const gl = canvas.getContext('webgl2', {alpha:true, antialias:true, preserveDrawingBuffer:true});
  const status = root.querySelector('[role=status]');
  if (!gl) {
    status.textContent = 'Enable WebGL 2 to inspect this mesh.';
    return;
  }
  const decode = (s, Type) => new Type(Uint8Array.from(atob(s), c => c.charCodeAt(0)).buffer);
  const base = decode(mesh.xyz, Int16Array);
  const other = mesh.alt ? decode(mesh.alt, Int16Array) : base;
  const faces = decode(mesh.tri, Uint16Array);
  const count = base.length;
  const program = gl.createProgram();
  function shader(type, source) {
    const s = gl.createShader(type);
    gl.shaderSource(s, '#version 300 es\n' + source);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program, s);
  }
  shader(gl.VERTEX_SHADER, `
    in vec3 p, n, edge;
    in float cavity, delta;
    uniform vec2 angle, scale;
    uniform float size;
    out vec3 normal, bary;
    out float ao, change;
    void main(){
      vec2 c=cos(angle), s=sin(angle);
      mat3 turn=mat3(c.x,0.,-s.x, 0.,1.,0., s.x,0.,c.x);
      mat3 tip=mat3(1.,0.,0., 0.,c.y,s.y, 0.,-s.y,c.y);
      vec3 v=tip*turn*p;
      normal=tip*turn*n; bary=edge; ao=cavity; change=delta;
      gl_Position=vec4(scale*v.xy,-v.z*0.5,1.);
      gl_PointSize=size;
    }`);
  shader(gl.FRAGMENT_SHADER, `
    precision highp float;
    in vec3 normal, bary;
    in float ao, change;
    uniform int mode;
    out vec4 outColor;
    void main(){
      vec3 n=normalize(normal);
      float key=clamp(dot(n,normalize(vec3(-0.62,0.75,0.56)))*0.65+0.38,0.,1.);
      float rim=pow(1.-max(0.,n.z),3.);
      float strip=pow(max(0.,dot(n,normalize(vec3(1.,.2,.08)))),3.);
      float sheen=pow(max(0.,dot(n,normalize(vec3(-.4,.5,.77)))),18.);
      vec3 col=mix(vec3(.115,.16,.2),vec3(.97,.94,.87),key);
      col+=vec3(.18,.17,.14)*sheen+vec3(.97,.35,.15)*strip;
      col=col*ao+rim*vec3(.19,.24,.29);
      // Roll the brightest diffuse and rim values into the available display range.
      col=mix(col, .68+.30*(1.-exp(-max(col-.68,vec3(0.))/.34)),step(.68,col));
      vec3 d=smoothstep(vec3(0.),fwidth(bary)*.85,bary);
      float line=1.-min(d.x,min(d.y,d.z));
      if(mode==1) col=mix(col*.26,vec3(.97,.82,.67),line*.84);
      if(mode==2) col=mix(vec3(.98,.36,.19),vec3(1.,.95,.82),key);
      if(mode==3) {
        float t=clamp(change,0.,1.);
        vec3 cool=mix(vec3(.10,.17,.26),vec3(.16,.78,.79),smoothstep(0.,.48,t));
        vec3 warm=mix(vec3(1.,.78,.27),vec3(1.,.24,.08),smoothstep(.72,1.,t));
        col=mix(cool,warm,smoothstep(.48,.72,t))*(.64+.46*key)*ao;
      }
      outColor=vec4(col,1.);
    }`);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  gl.enable(gl.DEPTH_TEST);
  const uniform = key => gl.getUniformLocation(program,key);
  const arrays = {};
  for (const [key, dim] of Object.entries({p:3,n:3,edge:3,cavity:1,delta:1})) {
    const loc = gl.getAttribLocation(program,key);
    const buffer = gl.createBuffer();
    const data = new Float32Array(faces.length*dim);
    gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    gl.vertexAttribPointer(loc,dim,gl.FLOAT,false,0,0);
    gl.enableVertexAttribArray(loc);
    arrays[key] = {buffer,data};
  }
  function upload({buffer,data}) {
    gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
    gl.bufferData(gl.ARRAY_BUFFER,data,gl.DYNAMIC_DRAW);
  }
  const xyz = new Float32Array(count), norms = new Float32Array(count);
  const distance=new Float32Array(count/3);
  const diff = new Float32Array(count), weights = new Float32Array(count/3);
  const controls=[...root.querySelectorAll('[data-channel]')];
  const layers=(mesh.layers||[]).map(pair=>pair.map(data=>decode(data,Int16Array)));
  let dirty=false, compare=false;
  function geometry(t) {
    norms.fill(0); diff.fill(0); weights.fill(0);
    dirty=false;
    if(compare) t=0;
    const values=controls.map(input=>compare?0:Number(input.value)/100);
    for (let i=0;i<count;i++) {
      let p=base[i]+t*(other[i]-base[i]);
      for(let j=0;j<layers.length;j++){
        const [a,b]=layers[j];
        p+=values[j]*(a[i]+t*(b[i]-a[i]));
      }
      xyz[i]=p/32767;
    }
    if(layers.length) for(let j=0;j<count;j+=3) {
      const dx=xyz[j]-base[j]/32767, dy=xyz[j+1]-base[j+1]/32767, dz=xyz[j+2]-base[j+2]/32767;
      distance[j/3]=Math.sqrt(dx*dx+dy*dy+dz*dz);
    }

    // Smooth normals and the one-ring Laplacian for a subtle cavity term.
    for(let i=0;i<faces.length;i+=3) {
      const a=3*faces[i], b=3*faces[i+1], c=3*faces[i+2];
      const x=xyz[b]-xyz[a], y=xyz[b+1]-xyz[a+1], z=xyz[b+2]-xyz[a+2];
      const u=xyz[c]-xyz[a], v=xyz[c+1]-xyz[a+1], w=xyz[c+2]-xyz[a+2];
      for(const j of [a,b,c]) {
        norms[j]+=y*w-z*v; norms[j+1]+=z*u-x*w; norms[j+2]+=x*v-y*u;
        weights[j/3]++;
        for(let k=0;k<3;k++) diff[j+k]+=xyz[a+k]+xyz[b+k]+xyz[c+k]-3*xyz[j+k];
      }
    }
    for(let i=0;i<count;i+=3) {
      const mag=Math.hypot(norms[i],norms[i+1],norms[i+2])||1;
      const curve=(diff[i]*norms[i]+diff[i+1]*norms[i+1]+diff[i+2]*norms[i+2])/mag;
      weights[i/3]=Math.max(.28,1-Math.max(0,curve)*115/(weights[i/3]||1));
      for(let j=i;j<i+3;j++) norms[j]/=mag;
    }
    for(let i=0;i<faces.length;i++) {
      const j=faces[i];
      arrays.edge.data[i*3+i%3]=1;
      arrays.cavity.data[i]=weights[j];
      arrays.delta.data[i]=distance[j]*(mesh.scale||1)/.02;
      for(let k=0;k<3;k++) {
        arrays.p.data[i*3+k]=xyz[j*3+k];
        arrays.n.data[i*3+k]=norms[j*3+k];
      }
    }
    Object.values(arrays).forEach(upload);
  }
  let yaw, pitch, zoom, mode, pointer, frame;
  const slider=root.querySelector('input[type=range]');
  const buttons=root.querySelectorAll('[data-mode]');
  function draw(){
    frame=0;
    if(dirty) geometry(+slider.value/100);
    const w=canvas.width, h=canvas.height;
    gl.viewport(0,0,w,h);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.uniform2f(uniform('angle'),yaw,pitch);
    const span=Math.min(w*1.16,h)*zoom;
    gl.uniform2f(uniform('scale'),span/w,span/h);
    gl.uniform1f(uniform('size'),Math.max(2,span/410));
    gl.uniform1i(uniform('mode'),mode);
    gl.drawArrays(mode===2?gl.POINTS:gl.TRIANGLES,0,faces.length);
    canvas.dataset.ready='true';
  }
  function request(){ if(!frame) frame=requestAnimationFrame(draw); }
  function setMode(m) {
    mode=m;
    const key=root.querySelector('[data-key]');
    if(key) key.hidden=m!==3;
    buttons.forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.mode)===m));
    request();
  }
  function reset(){
    yaw=start.yaw??-.46; pitch=start.pitch??.04; zoom=start.zoom??1.78;
    compare=false;
    slider.value=slider.defaultValue||0;
    controls.forEach(input=>input.value=input.defaultValue);
    refresh(); setMode(0);
  }
  buttons.forEach(b=>b.onclick=()=>setMode(Number(b.dataset.mode)));
  root.querySelector('[data-reset]').onclick=reset;
  function refresh(){
    for (const input of [slider,...controls]) {
      input.style.setProperty('--progress',input.value+'%');
      const output=root.querySelector('[data-value="'+input.id+'"]');
      if(output)output.textContent=(+input.value/100).toFixed(2);
    }
    dirty=true; request();
  }
  for (const input of [slider,...controls]) input.oninput=refresh;
  for(const button of root.querySelectorAll('[data-angle]'))button.onclick=()=>{
    yaw=Number(button.dataset.angle); pitch=0; zoom=start.zoom??1.78; request();
  };
  if (layers.length) canvas.onwheel=e=>{
    e.preventDefault();
    zoom=Math.max(.5,Math.min(4,zoom*Math.exp(-.001*e.deltaY)));
    request();
  };
  canvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault(); status.textContent='Graphics interrupted. Reload to restore the view.';
  });
  canvas.onpointerdown=e=>{
    canvas.setPointerCapture(e.pointerId); pointer=[e.clientX,e.clientY];
  };
  canvas.onlostpointercapture=()=>{pointer=null};
  canvas.onpointermove=e=>{
    if(!pointer) return;
    yaw+=(e.clientX-pointer[0])*.009;
    pitch+=(e.clientY-pointer[1])*.009;
    pointer=[e.clientX,e.clientY]; request();
  };
  canvas.onkeydown=e=>{
    const k=e.key;
    if(!['ArrowRight','ArrowLeft','ArrowDown','ArrowUp','+','=','-','Home'].includes(k))return;
    e.preventDefault();
    if(k==='Home') reset();
    yaw+=k==='ArrowRight'?.13:k==='ArrowLeft'?-.13:0;
    pitch+=k==='ArrowDown'?.13:k==='ArrowUp'?-.13:0;
    zoom=Math.min(4,Math.max(.5,zoom+('=+'.includes(k)?.15:k==='-'?-.15:0)));
    request();
  };
  function resize(){
    const ratio=Math.min(window.devicePixelRatio,2);
    canvas.width=Math.max(1,Math.round(canvas.clientWidth*ratio));
    canvas.height=Math.max(1,Math.round(canvas.clientHeight*ratio));
    request();
  }
  resize();
  reset();
  new ResizeObserver(resize).observe(canvas);
  return {
    refresh,
    compare(value){compare=value; refresh()},
    obj(){
      geometry(+slider.value/100);
      const lines=['# KINETIQ display mesh in metres. Rebuild the project for full precision.'];
      for(let i=0;i<count;i+=3) {
        const point=mesh.center.map((c,j)=>(c+mesh.scale*xyz[i+j]).toFixed(7));
        lines.push('v '+point.join(' '));
      }
      for(let i=0;i<faces.length;i+=3) lines.push('f '+[faces[i]+1,faces[i+1]+1,faces[i+2]+1].join(' '));
      return lines.join('\n')+'\n';
    }
  };
}
