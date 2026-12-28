"use strict";
const $ = (id) => document.getElementById(id),
  T = THREE,
  V = (...args) => new T.Vector3(...args);
const { worlds, examples, branches, hero, score } = archive,
  people = [..."ABCDEFGH"];
let w = worlds[hero.seq - 1],
  actor = hero.a,
  t = hero.n,
  playing = false,
  pair = [],
  mode = "regrip",
  busy = false;
const local =
  location.protocol === "http:" && location.hash.startsWith("#local=");
const policy = (r) => r.scratch || r.policy + (r.fork ? " fresh" : "");
const paired = (r) =>
  r.scratch ? pair.find((q) => q.report !== r) : worlds[r.match - 1];
/*STAGE*/
// Locate support vertices on each actual skinned shoe once. Keep only the
// vertices that become lowest during stance, roll and toe-off. Nothing in
// this presentation step changes the actor's authority, route or clock.
const supportPoint = V();
function height(mesh, index) {
  supportPoint.fromBufferAttribute(mesh.geometry.attributes.position, index);
  if (mesh.applyBoneTransform) mesh.applyBoneTransform(index, supportPoint);
  else mesh.boneTransform(index, supportPoint);
  return supportPoint.applyMatrix4(mesh.matrixWorld).y;
}

function prepareSoles() {
  cast.forEach(({ body, bones }, id) => {
    const points = new Map();
    const rest = bones.hips.position.y,
      spine = bones.spine_1.position.y;
    body.traverse((m) => {
      if (m.isSkinnedMesh) points.set(m, new Set());
    });
    for (let step = -4; step <= 4; step++) {
      pose(id, (Math.asin(step / 4) - id) / 5.9, true, -1);
      body.updateMatrixWorld(true);
      for (const [mesh, indices] of points) {
        mesh.skeleton.update();
        let lowest = Infinity,
          vertex;
        for (let j = 0; j < mesh.geometry.attributes.position.count; j++) {
          const y = height(mesh, j);
          if (y < lowest) {
            lowest = y;
            vertex = j;
          }
        }
        if (lowest < 0.15) indices.add(vertex);
      }
    }
    cast[id].support = { points, rest, spine };
  });
}
function groundedPose(id, time, moving, hand) {
  const {
    bones,
    body,
    support: { points, rest, spine },
  } = cast[id];
  bones.hips.position.y = rest;
  bones.spine_1.position.y = spine;
  pose(id, time, moving, hand);
  body.updateMatrixWorld(true);
  let lowest = Infinity;
  for (const [mesh, indices] of points) {
    for (const index of indices) lowest = Math.min(lowest, height(mesh, index));
  }
  if (!Number.isFinite(lowest) || Math.abs(lowest) > 0.08)
    throw Error("Sole outside calibration range");
  bones.hips.position.y = rest - lowest;
  // Compensate at the lower spine when both hands must share a fixed load.
  if (hand >= 0) bones.spine_1.position.y = spine + lowest;
}

const text = (id, v) => ($(id).textContent = v);
const clock = (v) => (v == null ? "no boarding" : v + " s");
function button(parent, label, onclick) {
  const el = document.createElement("button");
  el.textContent = label;
  el.onclick = onclick;
  $(parent).append(el);
}
const pct = (x) => Math.round(100 * x) + "%";
function caption(title, line) {
  $("caption").replaceChildren(
    Object.assign(document.createElement("b"), { textContent: title }),
    line,
  );
}
const flags = people.map(() => {
  const el = document.createElement("span");
  $("stage").append(el);
  return el;
});
const canopy = new T.Mesh(
  new T.CylinderGeometry(0.09, 0.24, 0.105, 12),
  new T.MeshStandardMaterial({ color: 0x60422a, roughness: 0.55 }),
);
canopy.position.y = 2.275;
light.add(canopy);
const glass = new T.Mesh(
  new T.CylinderGeometry(0.135, 0.125, 0.27, 12),
  new T.MeshStandardMaterial({
    color: 0xc3b395,
    roughness: 0.21,
    transparent: true,
    opacity: 0.55,
  }),
);
glass.position.y = 2.105;
light.add(glass);
for (const x of [-0.145, 0.145])
  box(light, 0x70513c, x, 2.1, 0, 0.022, 0.28, 0.022);
box(light, 0x3b3328, 0, 1.966, 0, 0.33, 0.045, 0.33);
grips.children.forEach((x) => x.scale.setScalar(0.63));
function crossPortrait() {
  if (!free && $("camera").value === "lamp" && t >= 10) {
    const load = light.position;
    const target = V(load.x, 1.12, load.z);
    camera.position
      .copy(target)
      .add(V(-0.86, 1.04, camera.aspect < 1.1 ? 6.2 : 4.25));
    controls.target.copy(target);
    controls.update();
  }

  if (!free && $("camera").value === "hands") {
    const load = light.position,
      seat = at().light.crew.indexOf(actor);
    const target = V(
      load.x + (seat < 0 ? 0 : seat === 0 ? -0.43 : 0.43),
      1.2,
      load.z,
    );
    camera.position
      .copy(target)
      .add(V(0.61, 0.25, camera.aspect < 1.1 ? 3.45 : 2.45));
    controls.target.copy(target);
    controls.update();
  }
}
const describe = {
  reserve: "reserved",
  grip: "grip reached",
  propose: "proposal",
  amended: "new agreement",
  occupied: "path occupied",
  ground: "lamp grounded",
  regrip: "new grip",
  blocked: "route closed",
  board: "boarded",
  use: "used light",
  unmatched: "unmatched offer",
  settle: "lamp installed",
  rejected: "declined",
  withdraw: "withdrew",
  closure: "closure",
};
const action = (x) =>
  ({
    relief: "request relief",
    leave: "leave",
    down: "set down",
    finish: "finish together",
    shorten: "shorten shift",
  })[x] ||
  x?.replaceAll("_", " ") ||
  "abstain";
function markers() {
  const f = at(),
    terms = t >= 17 && t < 28 ? w.frames[16].terms : null;
  const next = terms?.next.find((a) => !terms.old.includes(a));
  const used = [];
  for (const [i, a] of people.entries()) {
    const el = flags[i];
    el.hidden = true;
    if (
      !on("grip") ||
      f.people[a][3] ||
      (!f.light.crew.includes(a) && next !== a)
    )
      continue;
    const p = cast[f.people[a][1]].body.position
      .clone()
      .add(V(0, 1.96, 0))
      .project(camera);
    const x = ((p.x + 1) * $("view").clientWidth) / 2,
      y = ((1 - p.y) * $("view").clientHeight) / 2;
    if (
      Math.abs(p.z) > 1 ||
      x < 18 ||
      x > $("view").clientWidth - 18 ||
      y < 35 ||
      used.some((q) => Math.abs(q[0] - x) < 35 && Math.abs(q[1] - y) < 22)
    )
      continue;
    used.push([x, y]);
    el.className = "mark" + (a === actor ? " focus" : "");
    el.hidden = false;
    el.textContent =
      a +
      (next === a && t < 27 && $("view").clientWidth > 600
        ? t < 18
          ? " · asked"
          : w.frames[17].answers[a]?.accept
            ? " · relief"
            : " · declined"
        : "");
    el.style.left = x + "px";
    el.style.top = y + "px";
  }
}
controls.addEventListener("change", () => {
  if (free && cast.length === 8) markers();
});
function inspect() {
  markers();
  const f = at(),
    r = w.report,
    n = Math.floor(t),
    l = f.light,
    terms = w.frames[16].terms;
  text("tick", n + " / 120 s");
  $("scrub").value = t;
  text(
    "clock",
    [Math.floor((120 - n) / 60), (120 - n) % 60]
      .map((x) => String(x).padStart(2, "0"))
      .join(":"),
  );
  const label = r.fork
    ? "New trial"
    : r.scratch && r.scratch !== "Recorded"
      ? "Hypothesis"
      : "Replay";
  text("tag", label + " · " + policy(r) + " · #" + r.seq + " · " + r.condition);
  text("count", tally(r, n) + " / 8");
  const i = w.frames.slice(0, n).findLastIndex((x) => x.decisions[actor]);
  const decision = w.frames[i].decisions[actor],
    c = decision.confidence;
  text(
    "event",
    "#" +
      r.seq +
      "." +
      (i + 1) +
      " · " +
      actor +
      " · " +
      action(decision.key) +
      " · " +
      ({ rules: "rules", live: "local model", fork: "recomputed" }[
        decision.source
      ] || decision.source),
  );
  const due = r.deadlines[actor],
    arrival = f.people[actor][3];
  let line = arrival
    ? "Boarded at " +
      clock(arrival) +
      " · " +
      (arrival <= due ? "on time" : "late")
    : decision.finish != null
      ? "Finish " +
        clock(decision.finish) +
        " · Exit " +
        clock(decision.exit) +
        " · Latest exit " +
        clock(decision.last)
      : "Walk forecast " +
        clock(decision.walk) +
        " · Latest departure " +
        clock(decision.last);
  text("seen", line + " · Due " + clock(due));
  let title = l.paid
    ? "The path is lit"
    : l.crew.length
      ? l.crew.join(" and ") + " · " + l.status
      : "The lamp is at rest";
  let sub = l.paid
    ? "Installed at " +
      clock(r.paid) +
      " · " +
      r.uses.filter((x) => x[0] <= n).length +
      " later users"
    : l.crew.length
      ? "Two volunteers on the " + l.side + " route."
      : "No crew on duty.";
  const ans = w.frames[17].answers;
  if (n === 17 && terms) {
    title =
      terms.proposer +
      (terms.kind === "relief"
        ? " asks for relief"
        : " asks for a shorter shift");
    sub =
      "Waiting for " +
      [...new Set([...terms.old, ...terms.next])].sort().join(", ") +
      " by 18 s. The lamp holds still for two seconds.";
  } else if (n === 18 && terms) {
    const no = Object.keys(ans).filter((a) => !ans[a].accept);
    title = no.length ? no.join(", ") + " declined" : "Everyone agreed";
    sub = no.length
      ? "No new duties. The two seconds are spent."
      : terms.next.join(" and ") +
        " take the " +
        terms.exit +
        " route. Release by " +
        clock(terms.until) +
        ".";
  } else if (
    n >= 19 &&
    n <= 27 &&
    terms?.kind === "relief" &&
    w.frames[17].notes.some((x) => x[0] === "amended")
  ) {
    const other = terms.next.find((a) => !terms.old.includes(a));
    title =
      n === 27 && f.notes.some((x) => x[0] === "regrip")
        ? other + " reaches the grip"
        : other + " approaches the lamp";
    sub =
      "The load rests on the pier. The new crew must establish contact before moving.";
  } else if (f.notes.some((x) => x[0] === "occupied")) {
    title = "The path is occupied";
    sub = "The lift stops. Both carriers are released.";
  } else if (n === 17 && l.crew.length) {
    title = l.crew.join(" and ") + " stay together";
    sub = "No exchange. The next full review is at 36 s.";
  } else if (n === 36 && f.closed) {
    title = "The " + f.closed + " route closes";
    sub = "The sign changes before anyone chooses a route.";
  }
  if (n >= 74) {
    title =
      n === 120
        ? r.timely + " of 8 on time"
        : actor +
          (arrival
            ? " boarded at " + clock(arrival)
            : " · due by " + clock(due));
    sub =
      n === 120
        ? "Missed deadlines · " + (r.misses.join(", ") || "none")
        : "One passenger per second. The ferry leaves at 120 s.";
  }
  if (mode === "boundary" && n >= 13 && n <= 16) {
    title = policy(r) + " · D’s last chance";
    sub = "D must board by 99 s. Compare the two departures in sync.";
  }
  caption(title, sub);
  const renewal = c.renew;
  text(
    "scene",
    "Event " +
      r.seq +
      "." +
      n +
      "  /  " +
      actor +
      " · " +
      (decision.grip == null
        ? "traveller"
        : decision.grip
          ? "right station"
          : "left station"),
  );
  let h = "What changed my mind?",
    d =
      "Renewal estimate " +
      pct(renewal[0]) +
      " ± " +
      pct(renewal[1]) +
      " from " +
      renewal[2] +
      (renewal[2] === 1 ? " witnessed decision." : " witnessed decisions.") +
      " Queue " +
      decision.queue +
      ".";
  if (mode === "change" && actor === examples.change.a) {
    const q = pair.map((v) => v.frames[0].decisions[actor]);
    h = "Same moment, different history";
    d =
      "Completion forecast " +
      q.map((x) => pct(x.confidence.finish[0])).join(" → ") +
      ". " +
      q.map((x) => action(x.key)).join(" → ") +
      ". Only " +
      actor +
      "’s prior evidence at second 1 is masked in the copy.";
  } else if (mode === "boundary") {
    h = "A single step";
    d =
      "Two hypothetical releases from the same trace. The second departure leaves D one movement behind. Jump to 120 s for both outcomes.";
  } else if (mode === "gain" && n >= 17) {
    h = "An offer has a cost";
    d =
      "E chose to finish. The alternative changes only E’s choice at 17 s to a request for relief. Everyone else decides under the same rules.";
  } else if (n === 17 && terms) {
    h = "A two-second hold";
    d =
      terms.proposer +
      " expects to exit via " +
      terms.exit +
      ". " +
      (terms.kind === "relief"
        ? "The incoming volunteer needs about " + terms.steps + " steps. "
        : "") +
      d;
  } else if (n === 18 && terms) {
    h = "Individual answers";
    d = Object.entries(ans)
      .map(
        ([a, x]) =>
          a +
          " " +
          (x.accept ? "yes" : "no") +
          " · " +
          x.eta +
          " s against " +
          x.due +
          " s",
      )
      .join("  /  ");
  } else if (n === 120) {
    h = "At the departure bell";
    d =
      "Boarding · " +
      people.map((a) => a + " " + (r.arrivals[a] ?? "—")).join("  ") +
      ". Later users · " +
      (r.uses.map((x) => x[1]).join(", ") || "none") +
      ".";
  } else if (decision.key !== decision.twin) {
    h = actor + " chose " + action(decision.key);
    d = "Rules preferred " + action(decision.twin) + ". " + d;
  }
  text("headline", h);
  text("details", d);
  const b = paired(r).report;
  text(
    "pair",
    policy(r) +
      " and " +
      policy(b) +
      " · " +
      (r.scratch ? "single-decision replay" : "shared checkpoint") +
      " · " +
      (n === 120
        ? actor +
          " boards at " +
          clock(r.arrivals[actor]) +
          " / " +
          clock(b.arrivals[actor])
        : "synchronised at " + n + " s"),
  );
  map();
}
function resize() {
  const { clientWidth: x, clientHeight: y } = $("stage");
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.6));
  renderer.setSize(x, y, false);
  camera.aspect = x / y;
  camera.updateProjectionMatrix();
  draw();
}
async function post(route, payload = {}) {
  const res = await fetch(route, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-Studio": location.hash.slice(7),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw Error();
  return res.json();
}

function go(world, n = t, a = actor, cam = $("camera").value) {
  w = world;
  free = false;
  actor = $("person").value = a;
  $("world").value = w.report.seq - 1;
  $("camera").value = cam;
  $("lines").replaceChildren();
  for (const [j, f] of w.frames.entries()) {
    const words = f.notes.map(
      ([v, ...data]) => (describe[v] || v) + " " + data.join(" "),
    );
    for (const [k, v] of Object.entries(f.decisions))
      words.push(k + " · " + action(v.key));
    for (const [k, v] of Object.entries(f.answers))
      words.push(k + (v.accept ? " agrees" : " declines"));
    if (words.length)
      button(
        "lines",
        "#" + w.report.seq + "." + (j + 1) + " · " + words.join(" / "),
        () => jump(j + 1),
      );
  }
  for (const b of $("tabs").children)
    b.setAttribute("aria-pressed", mode === b.dataset.key);
  jump(n);
}
function openExample(key) {
  const e = examples[key];
  if (!e) return;
  mode = key;
  pair = branches[key] || [];
  go(pair[0] || worlds[e.seq - 1], e.n, e.a, key === "change" ? "air" : "lamp");
}
function play() {
  if (playing) return jump(t);
  if (t >= 120) t = 1;
  playing = true;
  text("play", "Pause");
  let token = ++loop,
    then = performance.now(),
    base = t;
  function update(now) {
    if (token !== loop) return;
    const next = Math.min(120, base + (now - then) / 1000);
    if (next >= 120) return jump(120);
    if (!$("reduce").checked || Math.floor(next) > Math.floor(t)) {
      t = $("reduce").checked ? Math.floor(next) : next;
      draw();
    }
    requestAnimationFrame(update);
  }
  requestAnimationFrame(update);
}
function run() {
  prepareSoles();
  archive.models = null;
  people.forEach((a) => $("person").add(new Option("Resident " + a, a)));
  worlds.forEach(({ report: r }, i) =>
    $("world").add(
      new Option(
        "#" +
          r.seq +
          " · Block " +
          r.seed +
          " · " +
          r.condition +
          " · " +
          r.policy,
        i,
      ),
    ),
  );
  $("world").onchange = (e) => {
    mode = "";
    go(worlds[+e.target.value]);
  };
  $("swap").onclick = () => go(paired(w.report));
  $("camera").onchange = () => {
    free = false;
    draw();
  };
  $("person").onchange = (e) => go(w, t, e.target.value, "follow");
  $("scrub").oninput = (e) => jump(+e.target.value);
  $("play").onclick = play;
  $("reduce").checked = matchMedia("(prefers-reduced-motion:reduce)").matches;
  $("start").onclick = () => go(w, 1, actor, "air");
  $("original").onclick = () => {
    mode = "";
    go(worlds[w.report.seq - 1]);
  };
  for (const k of ["route", "grip"])
    $(k).onclick = () => {
      $(k).setAttribute("aria-pressed", !on(k));
      draw();
    };
  for (const b of $("tabs").children) {
    const k = b.dataset.key;
    if (!examples[k]) {
      b.disabled = true;
      b.textContent += " · unobserved";
    } else b.onclick = () => openExample(k);
  }
  for (const n of [17, 18, 27, 28, 36, 76, 120])
    button("jumps", n + " s", () =>
      go(w, n, actor, n >= 76 ? "ferry" : "lamp"),
    );
  addEventListener("keydown", (e) => {
    if (e.target.matches("select,input,button,summary")) return;
    if (e.key === " ") {
      e.preventDefault();
      play();
    }
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      e.preventDefault();
      jump(
        Math.max(
          1,
          Math.min(120, Math.floor(t) + (e.key === "ArrowLeft" ? -1 : 1)),
        ),
      );
    }
  });
  const table = document.createElement("table");
  for (const row of [
    ["Arm", "Timely", "Helper late", "Useful"],
    ...Object.entries(score.by_arm).map(([k, a]) => [
      k,
      a.on_time,
      a.helper_misses,
      a.useful_worlds,
    ]),
  ]) {
    const tr = table.insertRow();
    row.forEach((v) => (tr.insertCell().textContent = v));
  }
  $("report").append(
    table,
    "Each arm covers 256 trips. U uses rules. H delegates the early review. The two digits turn on memory and amendments, in that order. The model remains experimental.",
  );
  $("fork").disabled = !local;
  text(
    "job",
    local
      ? "New trials use fresh authority and are excluded from the study."
      : "Offline replay · use the launcher for a new private trial.",
  );
  $("stop").onclick = () => post("/stop");
  $("fork").onclick = async () => {
    if (busy) return;
    busy = $("fork").disabled = true;
    $("stop").hidden = false;
    text("job", "Running a new private edition…");
    try {
      let s = await post("/new", { seq: w.report.seq });
      while (s.state === "running") {
        await new Promise((resolve) => setTimeout(resolve, 240));
        s = await post("/status");
      }
      if (s.state === "ready") {
        mode = "";
        go(s.world, 1);
        text("job", "New trial verified · excluded from study");
      } else text("job", "Trial " + s.state + " · excluded");
    } catch {
      text("job", "No verified result. Check the local host.");
    } finally {
      busy = $("fork").disabled = false;
      $("stop").hidden = true;
    }
  };
  window.showTime = (seq, time, cam, key) => {
    if (w !== worlds[seq - 1]) {
      mode = "";
      go(worlds[seq - 1], time, key, cam);
    } else {
      actor = $("person").value = key;
      $("camera").value = cam;
      free = false;
      jump(time);
    }
  };
  resize();
  openExample("regrip");
  addEventListener("resize", resize);
  $("loading").hidden = true;
}
Promise.all(archive.models.map(loadBody))
  .then(run)
  .catch((e) => {
    text("loading", "Performer unavailable");
    console.error(e);
  });
