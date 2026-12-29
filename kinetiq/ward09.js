// River guest studio. The optional consumer gets a presentation descriptor only.
// This rehearsal never holds a study lease or writes to a game or native world.
(() => {
  "use strict";
  const T = THREE,
    bodies = archive.models.slice(0, 3);
  const forms = {
    carrier: {
      name: "Carrier",
      names: ["Harbour", "Wayfarer", "Ranger"],
      cue: "Gait",
      act: "Lift together",
      duty: "Carry the lamp",
      why: "Two hands can hold the bar with a consenting partner.",
      ranges: [0.55, 0.51, 0.53],
      width: [0.49, 0.43, 0.43],
    },
    echo: {
      name: "Echo",
      names: ["Kestrel", "Moonray", "Glimmer"],
      cue: "Wingbeat",
      act: "Inspect the lane",
      duty: "Scout the route",
      why: "I can see the route from above, but have no grasping surfaces.",
      ranges: [7, 9, 5],
      width: [1.55, 1.95, 1.24],
    },
    rooted: {
      name: "Rooted",
      names: ["Alder", "Rowan", "Willow"],
      cue: "Growth",
      act: "Witness the landing",
      duty: "Watch the landing",
      why: "Roots hold the bank. I sense nearby events but cannot walk or grip.",
      ranges: [1.4, 2.2, 1.8],
      width: [0.92, 1.14, 1.05],
    },
  };
  const palette = ["#55abff", "#ffb572", "#95efd0", "#f3869c"];
  const initial = "carrier",
    defaultForm = () => ({
      kind: initial,
      variant: 0,
      edge: palette[0],
      pace: 50,
      size: 100,
    });
  const names = ["Mira", "Tao", "Noa", "Ilya", "Lian"];
  const prefix = "kinetiq.forms.visitor.1",
    schema = "kinetiq.binding/1";
  const copy = (x) => JSON.parse(JSON.stringify(x));
  const person = () => ({
    edition: "river-guest",
    stable_key: crypto.randomUUID(),
    name: "Mira",
    revision: 0,
    form: defaultForm(),
    previous: null,
    greeting: "two pulses",
    events: [],
  });
  const valid = (f) =>
    f &&
    Object.keys(f).sort().join(" ") === "edge kind pace size variant" &&
    Object.hasOwn(forms, f.kind) &&
    palette.includes(f.edge) &&
    Number.isInteger(f.variant) &&
    f.variant >= 0 &&
    f.variant <= 2 &&
    Number.isInteger(f.pace) &&
    f.pace >= 0 &&
    f.pace <= 100 &&
    Number.isInteger(f.size) &&
    f.size >= 85 &&
    f.size <= 115;
  function profile(v) {
    return (
      v &&
      v.edition === "river-guest" &&
      names.includes(v.name) &&
      /^[0-9a-f-]{36}$/.test(v.stable_key) &&
      v.greeting === "two pulses" &&
      Number.isSafeInteger(v.revision) &&
      v.revision > 0 &&
      valid(v.form) &&
      (!v.previous || valid(v.previous)) &&
      Array.isArray(v.events) &&
      v.events.length <= 16 &&
      v.events.every((s) => typeof s === "string" && s.length <= 120)
    );
  }
  function read() {
    const text = localStorage.getItem(prefix);
    if (!text) return null;
    const v = JSON.parse(text);
    if (!profile(v)) throw Error("Unknown save");
    return v;
  }
  const skin = `
  :host{all:initial;color-scheme:dark}
  *{box-sizing:border-box}
  dialog{color:#f5f3e8;background:#092028;width:min(1370px,97vw);height:min(910px,96dvh);max-width:100vw;max-height:100dvh;overflow:auto;overscroll-behavior:contain;border:1px solid #33545d;border-radius:20px;font:14px/1.43 system-ui;padding:0;--green:#9ce7d5;--muted:#b5c9ca;--line:#29464d;--brass:#ffc78d}
  dialog::backdrop{background:#020c11cf;backdrop-filter:blur(6px)}
  button,input,select{font:inherit;color:inherit;accent-color:var(--green)}
  button,select,input[type=text]{background:#13303a;border:1px solid #375761;padding:9px 12px;border-radius:9px;max-width:100%;cursor:pointer}
  button{font-weight:500}button:hover,button[aria-pressed=true]{background:#1b4547;border-color:var(--green);color:var(--green)}
  button:disabled{cursor:auto;opacity:.48}
  button.primary{background:var(--green);color:#0c2d35;font-weight:650;border:none}
  :focus-visible{outline:3px solid var(--brass);outline-offset:2px}
  h1,h2,p{margin:0}h1,h2{font:normal 30px/1.1 Georgia,serif}h2{font-size:22px}
  p{color:var(--muted);font-size:13px}
  small{display:block;font:600 11px/1.4 ui-monospace,monospace;letter-spacing:1.5px;text-transform:uppercase;color:var(--green)}
  .row,header,.rail,nav{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  header{min-height:72px;padding:14px 21px;border-bottom:1px solid var(--line)}
  header small{border-right:1px solid #81969b;padding-right:17px;margin-right:9px;letter-spacing:2.6px}
  #close{margin-left:auto}
  main{display:grid;grid-template-columns:minmax(0,1fr) minmax(380px,34%);height:calc(100% - 73px)}
  #visual{position:relative;background:#174452;isolation:isolate;overflow:hidden}
  canvas{display:block;width:100%;height:100%;touch-action:none}
  #badge,#title,.rail,#compare{position:absolute;left:22px;top:20px}
  #badge,#compare,.rail button{background:#071e28e6;backdrop-filter:blur(10px);padding:9px 13px;border-radius:11px;border:1px solid #cdeeff33}
  #compare{left:auto;right:22px}
  .rail{top:auto;bottom:20px}
  .rail button:hover,#compare[aria-pressed=true]{border-color:var(--green)}
  #title{top:auto;bottom:75px;right:22px;text-shadow:0 2px 12px #00141f;pointer-events:none}
  #title h2{font-size:clamp(30px,4vw,56px)}
  #title p{font-size:15px;margin-top:5px;color:#ffecd0}
  aside{overflow-y:auto;overscroll-behavior:contain;display:flex;flex-direction:column;min-width:0}
  article{padding:19px 20px;display:grid;gap:13px}
  section{border-top:1px solid var(--line);padding-top:14px;display:grid;gap:10px}
  nav,#variants{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
  nav button{padding:12px 8px}
  #variants button{padding:7px 3px;font-size:13px}
  #swatches{display:flex;gap:9px}
  #swatches button{width:23px;height:23px;padding:0;border:1px solid #ffffff33;border-radius:50%}
  #swatches button[aria-pressed=true]{outline:1px solid white;outline-offset:3px}
  .line{display:flex;justify-content:space-between;align-items:center;gap:8px}
  .fields{display:grid;grid-template-columns:77px minmax(50px,1fr) 48px;gap:10px;align-items:center}
  .fields input{width:100%}
  output{text-align:right;color:var(--green);font-variant-numeric:tabular-nums}
  table{border-collapse:collapse;font-size:13px}th,td{text-align:right;border-bottom:1px solid var(--line);padding:5px 0}td:first-child,th:first-child{text-align:left;color:var(--muted)}td:last-child,th:last-child{color:var(--green)}
  summary{cursor:pointer;color:var(--green)}
  details[open]>summary{margin-bottom:8px}details p{margin:5px 0 8px}
  #say{flex:1;min-width:100px}
  #reason{color:var(--brass)}
  footer{margin-top:auto;position:sticky;bottom:0;background:#0b242ef7;border-top:1px solid var(--line);padding:12px 20px 18px;display:grid;gap:10px}
  #save{flex:1}#notice{color:#f0dabc;line-height:1.32;font-size:13px}
  [hidden]{display:none!important}
  @media(max-width:820px){
   dialog{width:100vw;height:100dvh;border:0;border-radius:0}
   header{min-height:56px;padding:9px 14px}header small{display:none}h1{font-size:24px}
   main{display:block;height:auto}#visual{height:47dvh;min-height:320px}
   #title,#badge,.rail{left:12px}#badge,#compare{top:11px;font-size:12px}#compare{right:12px}
   .rail{bottom:11px;gap:5px}.rail button{padding:7px 10px;font-size:12px}
   #title{bottom:58px}#title p{font-size:13px}
   aside{overflow:visible}article{padding:16px 14px}footer{padding:12px 14px}button{padding:8px}
   #jump{display:inline}
  }
  `;
  const markup = `
  <header><small>River Voices · local</small><h1>My Avatar</h1><button id="close">Close</button></header>
  <main><div id="visual">
    <canvas aria-label="Three-dimensional rehearsal of your form. Drag to orbit."></canvas>
    <small id="badge"></small><button id="compare" aria-pressed="false">Compare in motion</button>
    <div id="title"><h2 id="look"></h2><p id="description"></p></div>
    <div class="rail"><button id="greet">Greet</button><button id="act"></button><button id="pause">Pause</button><button id="front">Reset view</button></div>
  </div>
  <aside>
    <article>
    <div class="line"><label>Visitor <select id="name" aria-label="Guest alias"></select></label><div class="row"><button id="undo">Undo</button><button id="redo">Redo</button></div></div>
    <nav aria-label="Form"></nav><div id="variants" aria-label="Variants"></div>
    <div class="row"><input type="text" id="say" maxlength="240" aria-label="Describe a change in English or Chinese" placeholder="Float above the river · 让我飞"><button id="ask">Ask Lumi</button></div>
    <p id="lumi">Try “Keep my blue edge and let me float” or “我还能帮忙吗”. Local commands only.</p>
    <section>
      <div class="line"><span>Edge</span><div id="swatches"></div><label><input type="checkbox" id="locked" checked> Lock</label></div>
      <div class="fields">
      <label for="size" id="scale"></label><input id="size" type="range" min="85" max="115"><output id="sizeOut" for="size"></output>
      <label for="pace" id="rhythm"></label><input id="pace" type="range" min="0" max="100"><output id="paceOut" for="pace"></output>
      </div>
    </section>
    <section id="effect">
     <h2>What changes</h2>
     <table><thead><tr><th>Rehearsal</th><th id="prev"></th><th id="next"></th></tr></thead><tbody id="diff"></tbody></table>
     <p id="reason"></p><p id="promise"></p>
     <label>My contribution <select id="role" aria-label="Choose my contribution"></select></label>
     <div class="row"><button id="idea" hidden>Try local AI idea</button><button id="nativeLook">Save for River</button></div><button id="explain">Why can I still help?</button>
    </section>
    <section>
     <details><summary>Returning to the river</summary><p id="log"></p>
      <div class="row"><button id="restore">Restore last form</button><button id="remove">Delete guest</button></div>
      <div id="confirmRemoval" hidden><p>Delete this local visitor and their form history on this browser?</p>
      <button id="delete">Delete here</button><button id="keep">Keep guest</button></div>
     </details>
     <details><summary>Personalize privately</summary>
       <p>Three original clothed bodies and procedural forms. A compatible look file contains only shape and color settings. It cannot transfer a person, job or permission.</p>
       <label><input id="rights" type="checkbox"> I own this recipe and approve a local preview.</label>
       <p><input type="file" id="recipe" accept=".json" aria-label="Owned look file" disabled></p>
       <button id="export">Export look only</button>
       <p>Photography, autonomous likeness, background reuse and training are off. No uploads or network calls.</p>
     </details>
    </section>
    </article>
    <footer><div role="status" aria-live="polite" id="notice"></div><div class="row"><button id="revert">Discard edits</button><button class="primary" id="save">Review change</button></div></footer>
  </aside></main>`;
  const vec = (...a) => new T.Vector3(...a);
  function group(parent, x = 0, y = 0, z = 0) {
    const o = new T.Group();
    o.position.set(x, y, z);
    parent.add(o);
    return o;
  }
  function shape(root, geometry, color, x, y, z, lit = false) {
    const m = new T.Mesh(
      geometry,
      lit
        ? new T.MeshBasicMaterial({ color })
        : new T.MeshStandardMaterial({
            color,
            roughness: 0.56,
            metalness: 0.08,
          }),
    );
    m.material.color.convertSRGBToLinear();
    m.position.set(x, y, z);
    root.add(m);
    return m;
  }
  function oval(root, c, x, y, z, a, b, d, lit = false) {
    const o = shape(root, new T.SphereGeometry(1, 24, 16), c, x, y, z, lit);
    o.scale.set(a, b, d);
    return o;
  }
  function stem(root, c, x, y, z, u, v, w, r) {
    const from = vec(x, y, z),
      to = vec(u, v, w),
      dif = to.clone().sub(from);
    const o = shape(
      root,
      new T.CylinderGeometry(r * 0.65, r, dif.length(), 10),
      c,
      ...from.lerp(to, 0.5).toArray(),
    );
    o.quaternion.setFromUnitVectors(vec(0, 1, 0), dif.normalize());
    return o;
  }
  function dispose(obj) {
    obj.traverse((o) => {
      o.geometry?.dispose();
      o.material?.map?.dispose();
      o.material?.dispose();
      if (o.isSkinnedMesh) o.skeleton?.dispose();
    });
    obj.removeFromParent();
  }
  function scenery(scene) {
    let seed = 49;
    const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const shade = document.createElement("canvas");
    shade.width = 16;
    shade.height = 512;
    const ctx = shade.getContext("2d"),
      g = ctx.createLinearGradient(0, 0, 0, 512);
    for (const [i, c] of [
      [0, "#142447"],
      [0.22, "#55788e"],
      [0.37, "#d78a7f"],
      [0.48, "#ffe0a4"],
      [1, "#10242c"],
    ])
      g.addColorStop(i, c);
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 16, 512);
    const sky = new T.CanvasTexture(shade);
    sky.encoding = T.sRGBEncoding;
    scene.background = sky;
    scene.fog = new T.FogExp2(0x6a5452, 0.036);
    scene.add(new T.HemisphereLight(0xe9fff9, 0x7378a5, 0.76));
    for (const [x, y, z, c, p] of [
      [5, 4, -4, 0xffbf76, 2.3],
      [-3, 2, 3, 0xb5deff, 0.83],
    ]) {
      const l = new T.DirectionalLight(c, p);
      l.position.set(x, y, z);
      scene.add(l);
    }
    oval(scene, 0xffebba, 5, 2.8, -16, 0.81, 0.81, 0.81, true).material.fog =
      false;
    const water = shape(
      scene,
      new T.PlaneGeometry(80, 80),
      0x184957,
      0,
      -0.17,
      0,
    );
    water.rotation.x = -Math.PI / 2;
    for (let i = 0; i < 44; i++) {
      const a = i * 0.143,
        d = 9 + rand() * 5;
      oval(
        scene,
        i % 2 ? 0x263e4e : 0x385269,
        d * Math.sin(a),
        -1,
        d * Math.cos(a),
        2.3,
        1.5 + rand() * 2.35,
        2.4,
      );
    }
    for (let i = 0; i < 290; i++) {
      const x = rand() * 17 - 8,
        z = rand() * 12 - 9;
      oval(
        scene,
        Math.abs(x + z * 0.29) < 0.58 ? 0xffc080 : 0x3d7984,
        x,
        -0.168,
        z,
        0.045 + rand() * 0.31,
        0.002,
        0.007,
        true,
      );
    }
    for (let k = -8; k <= 8; k++) {
      const x = k * 0.68,
        y = 0.63 - 0.012 * k * k,
        z = -4.8;
      stem(scene, 0x52383a, x, 0, z, x, y + 0.4, z, 0.05);
      if (k < 8) {
        for (const dy of [0, 0.4])
          stem(
            scene,
            0x633824,
            x,
            y + dy,
            z,
            x + 0.68,
            0.63 - 0.012 * (k + 1) ** 2 + dy,
            z,
            dy ? 0.035 : 0.1,
          );
      }
      if (k % 2 === 0)
        oval(scene, 0xffca73, x, y + 0.54, z, 0.079, 0.123, 0.079, true);
    }
    const fireflies = [];
    for (let i = 0; i < 90; i++)
      fireflies.push(
        oval(
          scene,
          i % 3 ? 0xffcd77 : 0x8de7e9,
          rand() * 8 - 4,
          rand() * 3,
          rand() * 4 - 3,
          0.009,
          0.009,
          0.009,
          true,
        ),
      );
    return (t) =>
      fireflies.forEach(
        (f, i) => (f.position.y = 1.5 + 1.45 * Math.cos(i * 4.8 + t * 0.25)),
      );
  }
  function figure(scene, f) {
    const parent = group(scene),
      model = group(parent),
      s = f.size * 0.01,
      edge = f.edge,
      root = f.kind === "rooted";
    const floor = shape(
      parent,
      new T.CylinderGeometry(0.62, 0.69, 0.18, 48),
      0x19363a,
      0,
      -0.09,
      0,
    );
    const stripe = shape(
      parent,
      new T.TorusGeometry(0.59, 0.009, 6, 80),
      edge,
      0,
      0.008,
      0,
      true,
    );
    stripe.rotation.x = Math.PI / 2;
    model.scale.setScalar(s);
    const ripples = [0, 1].map(() => {
      const ring = shape(
        parent,
        new T.TorusGeometry(0.5, 0.009, 6, 64),
        edge,
        0,
        -0.16,
        0,
        true,
      );
      ring.rotation.x = Math.PI / 2;
      return ring;
    });
    let step = () => {},
      alive = true;
    if (f.kind === "carrier") {
      const fallback = group(model);
      oval(fallback, 0x1c5264, 0, 1, 0, 0.24, 0.38, 0.17);
      oval(fallback, 0xaf7b63, 0, 1.53, 0, 0.14, 0.18, 0.15);
      for (const side of [-1, 1]) {
        stem(fallback, 0x243342, side * 0.1, 0, 0, side * 0.13, 0.9, 0, 0.09);
        stem(
          fallback,
          0x1c5264,
          side * 0.3,
          0.68,
          0,
          side * 0.21,
          1.27,
          0,
          0.07,
        );
      }
      if (bodies[f.variant])
        new T.GLTFLoader().parse(
          Uint8Array.from(atob(bodies[f.variant]), (c) => c.charCodeAt(0))
            .buffer,
          "",
          ({ scene: body }) => {
            if (!alive) {
              dispose(body);
              return;
            }
            dispose(fallback);
            model.add(body);
            const bones = {};
            body.traverse((o) => {
              if (o.isBone) bones[o.name] = o;
            });
            const trim = shape(
              model,
              new T.TorusGeometry(0.174, 0.013, 8, 52),
              edge,
              0,
              1.36,
              0,
              true,
            );
            trim.rotation.x = Math.PI / 2;
            trim.scale.y = 0.73;
            model.rotation.y = 0.18;
            step = (t, wave) => {
              for (const [sign, s] of [
                [1, "left_"],
                [-1, "right_"],
              ]) {
                const gait = Math.sin(t * 3.9) * sign;
                bones[s + "arm"].rotation.set(
                  -gait * 0.25,
                  0,
                  sign * (wave && sign > 0 ? 1.14 : -0.53),
                );
                bones[s + "elbow"].rotation.x = wave && sign > 0 ? -0.9 : -0.18;
                bones[s + "leg"].rotation.x = 0.24 * gait;
                bones[s + "knee"].rotation.x = 0.32 * Math.max(0, gait);
              }
              bones.head.rotation.y = 0.16 * Math.sin(t);
            };
          },
          () => {},
        );
    } else {
      const ink = 0x102337,
        body = [0x168482, 0x236da5, 0xb05262][f.variant],
        warm = 0xffca74;
      const face = group(model, 0, root ? 1.12 : 0, 0);
      oval(face, root ? 0x674135 : body, 0, 0, 0, 0.32, 0.34, 0.34);
      oval(
        face,
        root ? 0xdeb683 : 0xbcebee,
        0,
        -0.04,
        0.164,
        0.29,
        0.247,
        0.235,
      );
      for (const sign of [-1, 1]) {
        oval(face, ink, sign * 0.116, 0.015, 0.371, 0.048, 0.072, 0.045);
        oval(
          face,
          0xffffff,
          sign * 0.119,
          0.042,
          0.409,
          0.015,
          0.018,
          0.013,
          true,
        );
        oval(face, warm, sign * 0.18, -0.066, 0.338, 0.04, 0.016, 0.014, true);
      }
      const crest = shape(
        face,
        new T.OctahedronGeometry(0.058),
        warm,
        0,
        0.169,
        0.323,
        true,
      );
      crest.scale.y = 1.6;
      const band = shape(
        face,
        new T.TorusGeometry(0.286, 0.025, 8, 52),
        edge,
        0,
        -0.19,
        0,
        true,
      );
      band.rotation.x = 1.35;
      if (root) {
        stem(model, 0x533323, 0, 0, 0, 0, 1.15, 0, 0.215);
        for (let i = 0; i < 10; i++) {
          const a = i * 0.628,
            x = Math.cos(a),
            z = Math.sin(a);
          stem(model, 0x85563b, 0, 0.22, 0, x * 0.49, 0.04, z * 0.49, 0.081);
          const h = 1.3 + f.pace * 0.003 + 0.12 * Math.sin(3 * a);
          stem(model, 0x563729, 0, 1.23, 0, x * 0.43, h, z * 0.43, 0.043);
          for (let j = 0; j < 3; j++) {
            const leaf = oval(
              model,
              j === 2 ? edge : [0x4bb686, 0xc16b45, 0x448169][f.variant],
              x * (0.38 + j * 0.08),
              h + 0.1,
              z * (0.38 + j * 0.08),
              0.107,
              0.24,
              0.08,
              j === 2,
            );
            leaf.rotation.order = "YXZ";
            leaf.rotation.y = -a;
            leaf.rotation.z = -0.52 - j * 0.44;
          }
          oval(
            model,
            warm,
            x * 0.44,
            h - 0.08,
            z * 0.44,
            0.042,
            0.062,
            0.042,
            true,
          );
        }
        step = (t) => (face.rotation.y = 0.21 * Math.sin(t * 1.7));
      } else {
        const wings = [];
        for (const sign of [-1, 1]) {
          const wing = group(model, 0.205 * sign, 0.055, -0.067);
          wings.push([wing, sign]);
          wing.scale.x = [1, 1.36, 0.73][f.variant];
          for (let j = 0; j < 5; j++) {
            const a = sign * (1.35 + j * 0.23),
              len = 0.335 - j * 0.027;
            const feather = oval(
              wing,
              j === 0 ? edge : j === 4 ? warm : body,
              Math.sin(a) * len,
              Math.cos(a) * len,
              -j * 0.044,
              0.092,
              len + 0.032,
              0.049,
              j === 0,
            );
            feather.rotation.z = -a;
          }
          const ear = oval(
            model,
            body,
            0.19 * sign,
            0.269,
            -0.012,
            0.094,
            0.21,
            0.098,
          );
          ear.rotation.z = -sign * 0.57;
          stem(
            model,
            edge,
            0.13 * sign,
            -0.19,
            0,
            0.17 * sign,
            -0.52,
            -0.22,
            0.026,
          );
          oval(
            model,
            warm,
            0.17 * sign,
            -0.52,
            -0.22,
            0.042,
            0.061,
            0.042,
            true,
          );
        }
        step = (t, wave) => {
          model.position.y = 1.06 + 0.115 * Math.sin(t * 2);
          model.rotation.y = -0.28 + 0.24 * Math.sin(t);
          for (const [wing, sign] of wings)
            wing.rotation.z =
              sign * (0.38 + 0.53 * Math.sin(t * 4.4) + (wave ? 0.4 : 0));
        };
      }
    }
    return {
      parent,
      animate(t, signal) {
        step(t * (0.55 + f.pace * 0.009), signal >= 0 && signal < 2);
        ripples.forEach((o, i) => {
          const dt = signal - i * 0.58;
          o.visible = dt >= 0 && dt < 1.3;
          o.scale.setScalar(1.45 + dt * 0.87);
        });
      },
      destroy() {
        alive = false;
        dispose(parent);
      },
    };
  }
  window.openWardrobe = () => {
    if (document.getElementById("ward09")) return;
    const host = document.createElement("div");
    host.id = "ward09";
    document.body.append(host);
    const shadow = host.attachShadow({ mode: "open" });
    shadow.innerHTML =
      "<style>" +
      skin +
      "</style><dialog aria-label='My Avatar'>" +
      markup +
      "</dialog>";
    const $ = (id) => shadow.getElementById(id),
      say = (s) => ($("notice").textContent = s);
    const modal = shadow.querySelector("dialog");
    modal.addEventListener("keydown", (e) => e.stopPropagation());
    modal.showModal();
    const scene = new T.Scene(),
      cam = new T.PerspectiveCamera(43, 1, 0.03, 56);
    const renderer = new T.WebGLRenderer({
      antialias: true,
      canvas: shadow.querySelector("canvas"),
    });
    renderer.outputEncoding = T.sRGBEncoding;
    const river = scenery(scene),
      controls = new T.OrbitControls(cam, renderer.domElement);
    controls.enablePan = false;
    controls.minDistance = 2;
    controls.maxDistance = 9;
    controls.maxPolarAngle = 1.53;
    let guest = person(),
      draft,
      alias,
      compare = false,
      paused = matchMedia("(prefers-reduced-motion:reduce)").matches,
      actors = [],
      undo = [],
      redo = [],
      tick = 0,
      last = performance.now(),
      pulse = -20,
      raf,
      review = false;
    function front() {
      const { clientWidth: w, clientHeight: h } = $("visual");
      if (!h || !w) return;
      renderer.setPixelRatio(Math.min(devicePixelRatio, 1.7));
      renderer.setSize(w, h, false);
      cam.aspect = w / h;
      cam.updateProjectionMatrix();
      cam.position.set(
        0,
        1.52,
        Math.max(3.55, (compare ? 5.15 : 2.82) / cam.aspect),
      );
      controls.target.set(0, 0.94, 0);
      controls.update();
    }
    const ro = new ResizeObserver(front);
    ro.observe($("visual"));
    function frame(now) {
      if (!paused) tick += Math.min((now - last) * 0.001, 0.065);
      last = now;
      river(tick);
      actors.forEach((a) => a.animate(tick, tick - pulse));
      renderer.render(scene, cam);
      raf = requestAnimationFrame(frame);
    }
    function close() {
      cancelAnimationFrame(raf);
      ro.disconnect();
      controls.dispose();
      actors.forEach((a) => a.destroy());
      scene.background.dispose();
      dispose(scene);
      renderer.dispose();
      host.remove();
    }
    modal.onclose = close;
    $("close").onclick = () => modal.close();
    function buttons(container, labels, fn) {
      labels.forEach((s, i) => {
        const b = document.createElement("button");
        b.textContent = s;
        b.onclick = () => fn(i);
        container.append(b);
      });
    }
    const values = Object.keys(forms),
      nav = shadow.querySelector("nav");
    buttons(
      nav,
      values.map((x) => forms[x].name),
      (i) => change({ kind: values[i] }),
    );
    buttons($("swatches"), ["Blue", "Amber", "Mint", "Rose"], (i) =>
      change({ edge: palette[i] }),
    );
    [...$("swatches").children].forEach((b, i) => {
      b.setAttribute("aria-label", b.textContent);
      b.textContent = "";
      b.style.background = palette[i];
    });
    names.forEach((n) => $("name").add(new Option(n, n)));
    function checkpoint() {
      return { draft: copy(draft), alias };
    }
    function apply(snapshot) {
      draft = copy(snapshot.draft);
      alias = snapshot.alias;
      refresh();
    }
    function change(updates, name = alias) {
      if (
        $("locked").checked &&
        updates.edge !== undefined &&
        updates.edge !== draft.edge
      )
        return say("Unlock the edge to change it.");
      const proposed = { ...draft, ...updates };
      if (!valid(proposed)) return;
      undo.push(checkpoint());
      redo.length = 0;
      apply({ draft: proposed, alias: name });
    }
    function select(node, i) {
      [...node.children].forEach((b, j) =>
        b.setAttribute("aria-pressed", i === j),
      );
    }
    function metrics(f) {
      const r = forms[f.kind],
        s = f.size / 100;
      return [
        r.name,
        (r.ranges[f.variant] * s).toFixed(2) + " m",
        (1.85 - r.width[f.variant] * s).toFixed(2) + " m",
        f.kind === "carrier" ? "Paired" : "None",
      ];
    }
    function explain() {
      const f = forms[draft.kind],
        m = metrics(draft);
      return (
        f.why +
        " My " +
        f.name.toLowerCase() +
        " range is " +
        m[1] +
        ". " +
        (parseFloat(m[2]) < 0
          ? "The lane is too narrow."
          : parseFloat(m[1]) <
              { carrier: 0.5, echo: 6, rooted: 1.6 }[draft.kind]
            ? "My target is too far away. I can signal instead."
            : "I can " + f.act.toLowerCase() + ".")
      );
    }
    function preview() {
      review = false;
      $("save").textContent = "Review change";
      say("Preview only · two pulses remain your greeting.");
    }
    function refresh(keepRole = false) {
      const role = keepRole ? $("role").value : null;
      const r = forms[draft.kind],
        m = metrics(draft),
        old = metrics(guest.form);
      actors.forEach((a) => a.destroy());
      actors = (compare ? [guest.form, draft] : [draft]).map((f, i) => {
        const a = figure(scene, f);
        a.parent.position.x = compare ? (i ? 1 : -1) * 1.01 : 0;
        return a;
      });
      $("name").value = alias;
      select(nav, values.indexOf(draft.kind));
      $("variants").replaceChildren();
      buttons($("variants"), r.names, (i) => change({ variant: i }));
      select($("variants"), draft.variant);
      select($("swatches"), palette.indexOf(draft.edge));
      for (const b of $("swatches").children) b.disabled = $("locked").checked;
      $("look").textContent = compare
        ? "Before  /  After"
        : r.names[draft.variant];
      $("badge").textContent =
        alias + " · guest " + (guest.revision || "preview");
      $("description").textContent = compare
        ? old[0] + " on the left · " + r.name + " on the right"
        : r.name + " · " + r.duty;
      $("act").textContent = r.act;
      $("pause").textContent = paused ? "Play" : "Pause";
      $("compare").setAttribute("aria-pressed", compare);
      $("rhythm").textContent = r.cue;
      $("scale").textContent =
        draft.kind === "carrier"
          ? "Stature"
          : draft.kind === "echo"
            ? "Wingspan"
            : "Spread";
      for (const k of ["size", "pace"]) {
        $(k).value = draft[k];
        $(k + "Out").textContent = draft[k] + "%";
      }
      $("prev").textContent = "Current";
      $("next").textContent = "Preview";
      $("diff").replaceChildren();
      ["Form", "Action range", "Lane clearance", "Grip"].forEach((label, i) => {
        const row = $("diff").insertRow();
        for (const item of [label, old[i], m[i]])
          row.insertCell().textContent = item;
      });
      $("reason").textContent = r.why;
      $("promise").textContent =
        "You promised to help with the lamp. It rests on the pier. Changing shape keeps that promise open.";
      $("role").replaceChildren();
      if (
        parseFloat(m[2]) >= 0 &&
        parseFloat(m[1]) >= { carrier: 0.5, echo: 6, rooted: 1.6 }[draft.kind]
      )
        $("role").add(new Option(r.duty, "help"));
      $("role").add(new Option("Signal from the bank", "signal"));
      $("role").add(new Option("Decline this role", "decline"));
      if (role) $("role").value = role;
      $("undo").disabled = !undo.length;
      $("redo").disabled = !redo.length;
      $("restore").disabled = !guest.previous;
      $("remove").disabled = !guest.revision;
      $("log").textContent =
        guest.events.join(" · ") || "New guest. No changes saved yet.";
      preview();
    }
    $("locked").onchange = () => {
      for (const b of $("swatches").children) b.disabled = $("locked").checked;
    };
    $("undo").onclick = () => {
      redo.push(checkpoint());
      apply(undo.pop());
    };
    $("redo").onclick = () => {
      undo.push(checkpoint());
      apply(redo.pop());
    };
    $("name").onchange = (e) => change({}, e.target.value);
    for (const k of ["size", "pace"]) {
      $(k).oninput = (e) => {
        $(k + "Out").textContent = e.target.value + "%";
        preview();
      };
      $(k).onchange = (e) => change({ [k]: Number(e.target.value) });
    }
    $("compare").onclick = () => {
      compare = !compare;
      refresh(true);
      front();
    };
    $("front").onclick = front;
    $("pause").onclick = () => {
      paused = !paused;
      $("pause").textContent = paused ? "Play" : "Pause";
    };
    $("greet").onclick = () => {
      pulse = tick;
      say(
        alias +
          " · two pulses. " +
          (paused
            ? "Press Play to animate."
            : "Your greeting travels with you."),
      );
    };
    $("act").onclick = () => {
      pulse = tick;
      const k = draft.kind,
        range = parseFloat(metrics(draft)[1]);
      say(
        "Rehearsal · " +
          (parseFloat(metrics(draft)[2]) < 0
            ? "The lane is too narrow. Reduce the span or signal here."
            : k === "echo"
              ? range >= 6
                ? "The marker is visible at 6 m. Signal sent."
                : "The marker is 6 m away, beyond this form’s sight."
              : k === "rooted"
                ? range >= 1.6
                  ? "Landing sensed at 1.6 m."
                  : "The landing is outside my roots."
                : range >= 0.5
                  ? "Grip in range. Waiting for a partner."
                  : "The 0.5 m handle is beyond my reach."),
      );
    };
    if (Array.isArray(archive.idea) && archive.idea.length === 2) {
      $("idea").hidden = false;
      $("idea").onclick = () => {
        const [variant, pace] = archive.idea;
        change({ kind: "echo", variant, pace });
        say(
          "Local AI rehearsal · An airborne survey keeps your trim and greeting. Use Undo to decline.",
        );
      };
    }
    $("nativeLook").onclick = () => {
      const look = {
        schema: "finalverse.avatar/1",
        family: draft.kind === "carrier" ? "human" : draft.kind,
        seed: draft.variant,
        height_cm: Math.round((174 * draft.size) / 100),
        build_pct: draft.size,
        edge: draft.edge,
        color: ["#168482", "#236DA5", "#B05262"][draft.variant],
        greeting: "pulse",
        gait:
          draft.kind === "rooted"
            ? "sway"
            : draft.kind === "echo"
              ? "glide"
              : draft.pace > 55
                ? "brisk"
                : "calm",
        style: ["linen", "moss", "ember"][draft.variant],
        hat: "none",
      };
      const link = document.createElement("a");
      link.download = "River-look.json";
      link.href = URL.createObjectURL(
        new Blob([JSON.stringify(look)], { type: "application/json" }),
      );
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      say(
        "Appearance only. Open the look in River to preview it. Your promise stays here.",
      );
    };
    $("explain").onclick = () => say("Lumi · " + explain());
    $("ask").onclick = () => {
      const cmd = $("say").value.toLowerCase(),
        kind = /float|fly|echo|飞|飘|浮/.test(cmd)
          ? "echo"
          : /root|tree|树|扎根/.test(cmd)
            ? "rooted"
            : /human|carry|carrier|人形|搬运/.test(cmd)
              ? "carrier"
              : null;
      if (kind)
        change({
          kind,
          ...(/blue|蓝/.test(cmd) && !$("locked").checked
            ? { edge: palette[0] }
            : {}),
        });
      $("lumi").textContent =
        kind || /help|promise|why|帮|承诺|为什么/.test(cmd)
          ? explain() + " Your greeting stays."
          : "Try “Float”, “Carrier”, “Tree”, “漂浮”, “人形” or “树”.";
    };
    $("say").onkeydown = (e) => {
      if (e.key === "Enter" && !e.isComposing) $("ask").click();
    };
    $("role").onchange = preview;
    function reset() {
      draft = copy(guest.form);
      alias = guest.name;
      undo = [];
      redo = [];
      refresh();
    }
    function current() {
      const v = read();
      return v
        ? v.revision === guest.revision && v.stable_key === guest.stable_key
        : guest.revision === 0;
    }
    function bind() {
      const { edition, stable_key, revision, greeting } = guest;
      window.onBinding?.({
        schema,
        edition,
        stable_key,
        revision,
        greeting,
        kind: guest.form.kind,
        edge: guest.form.edge,
      });
    }
    $("save").onclick = () => {
      const action = $("role").selectedOptions[0].textContent;
      if (!review) {
        review = true;
        $("save").textContent = "Confirm & save";
        say(
          "Save this " +
            forms[draft.kind].name +
            " on this browser? " +
            action +
            ". Lamp support stays on the pier.",
        );
        return;
      }
      try {
        if (!current())
          return say("The saved form changed. Close and reopen My Avatar.");
        const revision = guest.revision + 1;
        const next = {
          ...guest,
          revision,
          name: alias,
          form: copy(draft),
          previous: guest.form,
          events: [
            ...guest.events,
            "#" +
              revision +
              " · " +
              forms[draft.kind].name +
              " · " +
              action +
              " · promise open",
          ].slice(-16),
        };
        if (!profile(next)) throw Error();
        localStorage.setItem(prefix, JSON.stringify(next));
        guest = next;
      } catch {
        return say(
          "Cannot save in this browser. Your preview is still available.",
        );
      }
      reset();
      say(
        "Saved here · " +
          action +
          ". Same visitor, same promise. The lamp stays on the pier.",
      );
      bind();
    };
    $("restore").onclick = () => {
      if (guest.previous) {
        change(guest.previous);
      }
    };
    $("revert").onclick = reset;
    $("remove").onclick = () => ($("confirmRemoval").hidden = false);
    $("keep").onclick = () => ($("confirmRemoval").hidden = true);
    $("delete").onclick = () => {
      try {
        if (!current()) return say("Changed in another window. Reload first.");
        localStorage.removeItem(prefix);
        guest = person();
        reset();
        $("keep").click();
        say("This local guest was deleted.");
      } catch {
        say("Local storage unavailable.");
      }
    };
    $("rights").onchange = () => {
      $("recipe").disabled = !$("rights").checked;
    };
    $("recipe").onchange = async (e) => {
      const file = e.target.files[0];
      e.target.value = "";
      try {
        if (!$("rights").checked || !file || file.size > 1024) throw Error();
        const value = JSON.parse(await file.text());
        if (!$("rights").checked || !valid(value) || !modal.open) throw Error();
        change(value);
      } catch {
        say("Use a valid owned look file under 1 KB.");
      }
    };
    $("export").onclick = () => {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(
        new Blob([JSON.stringify(draft)], { type: "application/json" }),
      );
      a.download = "Studio-variant.json";
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    };
    try {
      guest = read() || guest;
    } catch {}
    reset();
    if (!guest.revision) change({ kind: "echo" });
    else say("Welcome back. " + guest.events.at(-1));
    front();
    raf = requestAnimationFrame(frame);
  };
})();
