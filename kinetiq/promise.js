const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
let index = 0,
  alternative = null;
const echoBody = new T.Group();
scene.add(echoBody);
const wings = [];
function jewel(color, x, y, z, u, v, d) {
  const part = new T.Mesh(
    new T.SphereGeometry(1, 20, 14),
    new T.MeshStandardMaterial({
      color,
      emissive: color,
      emissiveIntensity: 0.26,
    }),
  );
  part.scale.set(u, v, d);
  part.position.set(x, y, z);
  echoBody.add(part);
  return part;
}
jewel(0x41beac, 0, 0, 0, 0.19, 0.22, 0.31);
for (const side of [-1, 1]) {
  wings.push(jewel(0xa3ffe5, side * 0.29, 0.14, 0, 0.32, 0.048, 0.12));
  jewel(0x133449, side * 0.096, 0.07, 0.254, 0.045, 0.053, 0.04);
}
function fly(f, g) {
  const key = people.find((a) => f.forms[a] === "echo" && !f.people[a][3]);
  echoBody.visible = !!key;
  if (!key) return;
  const pos = mix(f.people[key][0], g.people[key][0]);
  echoBody.position.set(pos[0], 1.18 + 0.08 * Math.sin(t * 4), -pos[1]);
  wings[0].rotation.z = 0.48 * Math.sin(t * 13);
  wings[1].rotation.z = -wings[0].rotation.z;
}
const mint = "#95f5d5",
  amber = "#ffce94",
  coral = "#ff9488";
function diagram(f) {
  const c = $("plan").getContext("2d"),
    [x, y] = f.light.pos;
  c.fillStyle = "#0b181c";
  c.fillRect(0, 0, 640, 288);
  const project = ([a, b]) => [320 + (a - x) * 80, 144 - (b - y) * 80];
  function circle(p, r, k, stroke = false) {
    c.beginPath();
    c.arc(...project(p), r * 80, 0, Math.PI * 2);
    c.fillStyle = c.strokeStyle = k;
    c.lineWidth = 3;
    stroke ? c.stroke() : c.fill();
  }
  function line(p, q, k, dash = []) {
    c.beginPath();
    c.moveTo(...project(p));
    c.lineTo(...project(q));
    c.strokeStyle = k;
    c.setLineDash(dash);
    c.lineWidth = 4;
    c.stroke();
    c.setLineDash([]);
  }
  for (let i = -4; i <= 4; i++) {
    line([x + i, y - 2], [x + i, y + 2], "#15292e");
    line([x - 4, y + i], [x + 4, y + i], "#15292e");
  }
  circle([x, y], 0.87, "#efb86634");
  circle([x, y], 0.87, "#d2a266", true);
  circle([x, y], 0.17, amber);
  const conflict = !index && t >= 18 && t < 29;
  for (const a of people) {
    const p = f.people[a][0],
      k = a === actor ? mint : conflict && a === "D" ? coral : "#c8dedc";
    const end = at(w, t + 2).people[a][0];
    line(p, end, k, [6, 6]);
    line(at(w, t - 2).people[a][0], p, k);
    circle(p, 0.31, k + "38");
    circle(p, 0.31, k, true);
    c.fillStyle = k;
    c.font = "bold 23px system-ui";
    c.fillText(
      a,
      project(p)[0] - 9,
      project(p)[1] + (a === "D" && conflict ? 9 : -31),
    );
  }
  if (conflict) {
    const e = f.people.E[0];
    line(e, [1.532559, 5.28726], coral, [8, 5]);
    line(e, [e[0] - 1.24, e[1]], mint, [5, 7]);
  }
  c.fillStyle = "#08191bf0";
  c.fillRect(0, 246, 640, 42);
  c.fillStyle = "#d2e8df";
  c.font = "21px system-ui";
  c.fillText(
    conflict
      ? "Coral   blocked exit      Mint   lateral preview"
      : "Solid   traveled      Dotted   next two seconds",
    18,
    275,
  );
}
function inspect() {
  const r = w.report,
    f = at(),
    n = Math.floor(t),
    a = f.people[actor],
    due = r.deadlines[actor],
    responsible = f.after.join(" + ");
  text("tick", n + " / 120 s");
  $("scrub").value = n;
  const occupied = index === 0 && n >= 18 && n <= 28;
  const gap = Math.hypot(...f.people.D[0].map((v, i) => v - f.people.E[0][i]));
  let title = f.light.paid
    ? "Lamp installed"
    : responsible
      ? responsible + " on duty"
      : "Lamp at rest";
  let line =
    (f.light.paid
      ? "The stand supports the lamp. "
      : f.support === "ground"
        ? "The pier supports the lamp. "
        : "The carriers support the lamp. ") +
    (a[3]
      ? actor + " boarded at " + a[3] + " s."
      : actor + " has " + Math.max(0, due - n) + " s left.");
  const win = f.window[actor];
  if (win != null) line += " Last estimated exit at " + win + " s.";
  if (occupied) {
    title = "D and E · " + gap.toFixed(3) + " m apart";
    line =
      "E’s first step cuts through the lamp’s space. D is still approaching the same grip.";
  }
  if (index === 0 && n === 27)
    line =
      "Both travelers occupy exactly the same spot. The lamp never moved with this pair.";
  if (index === 0 && n === 28)
    line = "The old controller stopped the lift one tick too late.";
  if (index === 1 && n >= 17) {
    title = "E stays with F";
    line =
      "D takes the ferry at 76 s instead of 117 s. Five arrive on time instead of two.";
  }
  if (index === 2 && n >= 9) {
    [title, line] =
      n < 10
        ? ["F asks for relief", "A new helper must still reach the ferry."]
        : n < 22
          ? [
              "B agrees to take over",
              "F steps outward. The lamp rests on the pier while B approaches.",
            ]
          : n < 25
            ? ["A and B find their grips", "Contact is only the first test."]
            : n < 51
              ? [
                  "The new pair is moving",
                  "The lamp advances under A and B’s control.",
                ]
              : n < 52
                ? ["The lamp reaches the stand", "A and B install it together."]
                : [
                    "C and E use the light",
                    "E makes the ferry. C still misses the deadline.",
                  ];
    if (n >= 106) line = "B boards at 106 s, with one second to spare.";
  }
  if (index === 3 && n >= 36) {
    title = "East closes";
    line = "The new team moved the lamp but had to set it down.";
  }
  if (index === 188 && n >= 10) {
    title = "B chooses to finish";
    line = "H boards at 96 s, one second late. Compare the other choice.";
  }
  if (index === 208 && n >= 10) {
    title = "The request is declined";
    line =
      "The two-second hold changes the queue. H boards at 95 s, just in time.";
  }
  if (f.forms[actor] === "echo")
    line += " " + actor + " can signal but cannot grip.";
  caption(title, line);
  text(
    "title",
    responsible
      ? "Duty · " + responsible
      : "Support · " + (f.light.paid ? "Stand" : "Pier"),
  );
  text(
    "desc",
    occupied
      ? "Step to second 27 to see the overlap. A sideways exit would clear the grip."
      : actor +
          "’s deadline is " +
          due +
          " s. " +
          (a[3]
            ? "Boarded at " + a[3] + " s."
            : a[2]
              ? "Heading " + a[2] + "."
              : "On the pier.") +
          (f.picks[actor]
            ? " Choice · " + (f.picks[actor][1] || "no response")
            : ""),
  );
  text(
    "out",
    tally(r, n) + " on time so far   ·   " + r.timely + " of 8 by the end",
  );
  diagram(f);
  const used = [];
  for (const [i, a] of people.entries()) {
    const m = flags[i],
      b = f.forms[a] === "echo" ? echoBody : cast[f.people[a][1]].body;
    const v = b.position
      .clone()
      .add(V(0, b === echoBody ? 0.6 : 2, 0))
      .project(camera);
    const sx = ((v.x + 1) * $("view").clientWidth) / 2,
      sy = ((1 - v.y) * $("view").clientHeight) / 2;
    m.hidden =
      !b.visible ||
      Math.abs(v.z) > 1 ||
      sy < 84 ||
      sx < 20 ||
      used.some(([x, y]) => Math.abs(sx - x) < 36 && Math.abs(sy - y) < 21);
    if (!m.hidden) {
      used.push([sx, sy]);
      m.textContent =
        occupied && gap < 0.01 && ["D", "E"].includes(a) ? "D + E" : a;
      m.style.left = sx + "px";
      m.style.top = sy + "px";
      m.style.color = actor === a ? mint : "white";
    }
  }
}
function chooseScene(i, time, person, view = "lamp") {
  index = i;
  w = worlds[i];
  const r = w.report;
  $("world").value = i;
  $("camera").value = view;
  $("person").value = actor = person || r.who;
  free = false;
  alternative =
    i === 0
      ? 1
      : i === 1
        ? 0
        : i === 2
          ? 3
          : i === 3
            ? 2
            : i === 4
              ? 2
              : (r.alt ??
                (i >= 197
                  ? worlds.findIndex((x) => x.report.alt === i)
                  : worlds.findIndex(
                      (x) =>
                        x.report.block === r.block &&
                        x.report.form === r.form &&
                        x.report.condition === r.condition &&
                        x.report.policy === (r.policy === "A" ? "B" : "A"),
                    )));
  text(
    "alt",
    i === 0
      ? "What if E stays?"
      : i === 1
        ? "Return to the overlap"
        : i === 2
          ? "See the closure"
          : i === 3 || i === 4
            ? "Follow the volunteer"
            : r.alt
              ? "Try the rules-only choice"
              : i >= 197
                ? "Return to original"
                : "Compare with " + worlds[alternative].report.policy,
  );
  text(
    "mode",
    i < 5
      ? r.title.split(" · ")[0]
      : i >= 197
        ? "Hypothetical branch"
        : "Matched study  /  " + r.seq + " of 192",
  );
  text(
    "timeline",
    people
      .map(
        (a) =>
          a + "  ·  " + (r.arrivals[a] || "—") + " / " + r.deadlines[a] + " s",
      )
      .join("\n") +
      "\n\n" +
      w.frames
        .flatMap((x, i) => x.notes.map((u) => i + 1 + " s   " + u.join(" ")))
        .join("\n"),
  );
  jump(time || r.focus);
}
function animate() {
  if (playing) {
    jump(t);
    return;
  }
  if (t >= 120) jump(1);
  playing = true;
  text("play", "Pause");
  const key = ++loop,
    base = t,
    start = performance.now();
  function frame(time) {
    if (!playing || key !== loop) return;
    const next = Math.min(120, base + (time - start) / 1000);
    t = reduced ? Math.floor(next) : next;
    if (!index && base < 27 && t >= 27) {
      jump(27);
      return;
    }
    if (t >= 120) {
      jump(120);
      return;
    }
    draw();
    requestAnimationFrame(frame);
  }
  requestAnimationFrame(frame);
}
function resize() {
  const s = $("stage");
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
  renderer.setSize(s.clientWidth, s.clientHeight, false);
  camera.aspect = s.clientWidth / s.clientHeight;
  camera.updateProjectionMatrix();
  draw();
}
function start() {
  prepareSoles();
  worlds.forEach((v, i) => $("world").add(new Option(v.report.title, i)));
  people.forEach((a) => $("person").add(new Option("Traveler " + a, a)));
  $("world").onchange = (e) => chooseScene(+e.target.value);
  $("avatar").onclick = () => {
    jump(t);
    window.openWardrobe();
  };
  $("alt").onclick = () =>
    chooseScene(alternative, index === 0 ? 17 : index === 1 ? 26 : undefined);
  $("person").onchange = (e) => {
    actor = e.target.value;
    free = false;
    draw();
  };
  $("camera").onchange = () => {
    free = false;
    draw();
  };
  for (const id of ["route", "grip"])
    $(id).onclick = () => {
      $(id).setAttribute("aria-pressed", String(!on(id)));
      draw();
    };
  $("play").onclick = animate;
  $("scrub").oninput = (e) => jump(+e.target.value);
  $("back").onclick = () => jump(Math.max(1, Math.floor(t) - 1));
  $("next").onclick = () => jump(Math.min(120, Math.floor(t) + 1));
  for (const [i, label] of [
    [0, "Overlap"],
    [2, "Volunteer"],
    [3, "Closure"],
    [42, "Refusal"],
    [188, "Model choice"],
    [4, "Control"],
  ])
    button("chapters", label, () => chooseScene(i));
  addEventListener("keydown", (e) => {
    if ($("ward09") || e.target.matches("select,input,button")) return;
    if ([" ", "ArrowRight", "ArrowLeft"].includes(e.key)) {
      e.preventDefault();
      if (e.key === " ") animate();
      else $(e.key === "ArrowLeft" ? "back" : "next").click();
    }
  });
  addEventListener("resize", resize);
  window.showScene = chooseScene;
  chooseScene(0);
  resize();
  $("loading").hidden = true;
}
Promise.all(archive.models.map(loadBody))
  .then(start)
  .catch((e) => {
    text("loading", "Unable to load the cast");
    console.error(e);
  });
