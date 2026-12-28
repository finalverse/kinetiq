"use strict";
const $ = (id) => document.getElementById(id),
  T = THREE,
  V = (...args) => new T.Vector3(...args);
const { worlds, hero, transfers, examples, changes, score } = archive,
  people = [..."ABCDEFGH"];
const local = location.protocol === "http:" && location.hash.startsWith("#local=");
const policy = (r) => r.scratch || r.policy + (r.fork ? " fresh" : "");
const paired = (r) =>
  r.case
    ? transfers[
        r.seq -
          1 +
          (r.case === "changed"
            ? 1
            : r.case === "changed-none"
              ? -1
              : r.case === "none"
                ? 1
                : r.case === "valid"
                  ? -1
                  : -2)
      ]
    : r.scratch
      ? pair.find((x) => x.report !== r)
      : worlds[r.match - 1];
let w = worlds[hero.seq - 1],
  t = hero.n,
  actor = hero.a,
  playing = false,
  pair = [],
  mode = 0,
  portrait = "",
  primary = w,
  busy = false;
/*STAGE*/
const text = (id, v) => ($(id).textContent = v);
function button(parent, label, act) {
  const el = document.createElement("button");
  el.textContent = label;
  el.onclick = act;
  parent.append(el);
  return el;
}
function caption(title, line) {
  $("caption").replaceChildren(Object.assign(document.createElement("b"), { textContent: title }), line);
}
function crossPortrait() {
  light.visible = !portrait;
  if (!portrait) return;
  cast.forEach(({ body }, i) => (body.visible = i === 1));
  const { body, ring } = cast[1];
  ring.visible = true;
  body.position.set(0, 0, 2);
  body.rotation.y = 0;
  pose(1, 0, false, -1);
  camera.position.set(1, 1.45, camera.aspect < 1.1 ? 6.4 : 5.2);
  camera.lookAt(0, 1, 2);
}
function inspect() {
  const f = at(),
    r = w.report,
    l = f.light,
    sec = Math.floor(t),
    other = paired(r).report;
  text(
    "clock",
    [Math.floor((120 - sec) / 60), (120 - sec) % 60].map((x) => String(x).padStart(2, "0")).join(":"),
  );
  text(
    "tag",
    (r.scratch ? "Scratch" : r.case ? "Transfer" : r.fork ? "Private trial" : "Replay " + r.seq) +
      " · " +
      policy(r) +
      " · " +
      r.condition,
  );
  text("tick", sec + " / 120 s");
  $("scrub").value = t;
  text("count", tally(r, t) + " / 8");
  text(
    "pair",
    r.case
      ? r.case + " vs " + other.case + " · same clock"
      : r.scratch
        ? "Two scratch futures · common continuation"
        : r.fork
          ? "New trial vs original"
          : "U = rules · H = hybrid · 1 = safeguard on",
  );
  const j = w.frames.slice(0, sec).findLastIndex((x) => x.decisions[actor]);
  const d = w.frames[j].decisions[actor],
    m = f.forecast[actor] || w.frames[j].forecast[actor];
  const who = d.guarded
    ? "Safeguard"
    : d.source === "rules"
      ? "Rules"
      : d.source === "live"
        ? "Local AI"
        : d.source;
  text(
    "event",
    actor + " · " + who + " at " + (j + 1) + " s · " + (d.executed || "abstain").replaceAll("_", " "),
  );
  const arrival = f.people[actor][3],
    due = r.deadlines[actor];
  text(
    "seen",
    "Due " +
      due +
      " s · " +
      (arrival
        ? "boarded " + arrival + " s"
        : l.crew.includes(actor)
          ? "on crew"
          : f.people[actor][2] || "at pier") +
      (m && !arrival
        ? " · " +
          m.signs +
          " signals · " +
          (m.release
            ? "release by " + m.release + " s"
            : j === 75
              ? "final decision"
              : m.pause
                ? "pause → earliest " + m.pause + " s"
                : "no further window")
        : ""),
  );
  let title = l.paid
    ? "Light installed on the " + l.side + " route"
    : l.crew.length
      ? l.crew.join(" + ") + " · " + l.status
      : "Beacon at rest";
  let line = l.paid
    ? "One unit charged · " + r.uses.filter((u) => u[0] <= sec).length + " later users"
    : "No stock charged";
  if (m && !arrival && f.forecast[actor]) {
    const slack = due - m.eta;
    if (l.crew.includes(actor))
      title =
        slack === 0
          ? "When should I let go?"
          : slack < 0
            ? "The unaided exit now looks late"
            : slack + " s of estimated slack";
    line =
      actor +
      " · leave by " +
      m.last +
      " s → board ≈ " +
      m.eta +
      " s · due " +
      due +
      " s · forecast excludes future traffic";
  }
  if (m?.pause > due && j + 1 === sec && sec !== 76 && m.eta <= due)
    line += " · waiting until " + (sec === 1 ? 36 : 76) + " s leaves no route before " + m.pause + " s";
  if (f.closed) line += " · " + f.closed + " closed";
  if (sec === 120) {
    title = tally(r, sec) + " on time · " + r.misses.length + " missed";
    line =
      (r.paid ? "Lamp installed at " + r.paid + " s" : "Lamp unfinished") +
      " · " +
      r.uses.length +
      " later users";
  }
  if (on("grip"))
    line =
      f.contact === null
        ? "No active grip"
        : "Peak hand error " + (1000 * f.contact).toFixed(3) + " mm · 18 samples";
  if (portrait) {
    title = portrait === "Pier" ? "A · before departure" : "A · home again";
    line = "Form 1 · 322 mm shoulders · illustrative portrait from the local mapping";
  }
  caption(title, line);
  map();
}
function jumpTo(sec, a = actor, cam = "lamp") {
  portrait = "";
  actor = $("person").value = a;
  $("camera").value = cam;
  free = false;
  jump(sec);
}
function go(q, sec = t, a = actor, cam = $("camera").value) {
  w = q;
  const r = q.report;
  if (!r.scratch && !r.case && !r.fork) primary = w;
  $("world").value = worlds.indexOf(primary);
  $("jumps").replaceChildren();
  for (const [label, n, key] of [
    ["Start", 1],
    ["Shock", r.condition !== "calm" && !r.case ? 36 : 0],
    ["Install", r.paid],
    ["Use", r.uses[0]?.[0], r.uses[0]?.[1]],
    ["End", 120],
  ]) {
    if (n)
      button($("jumps"), label, () =>
        jumpTo(n, key || actor, label === "End" ? "ferry" : key ? "follow" : "lamp"),
      );
  }
  jumpTo(sec, a, cam);
  panel();
}
function compare(views, n, a) {
  pair = views;
  mode = 1;
  primary = worlds[views[0].report.seq - 1];
  go(views[0], n, a, "lamp");
}
function row() {
  const el = document.createElement("div");
  el.className = "row";
  $("special").append(el);
  return el;
}
function panel() {
  const s = $("special"),
    r = w.report;
  [...$("tabs").children].forEach((el, i) => el.setAttribute("aria-pressed", String(i === mode)));
  $("fork").disabled = busy || !local || !!(r.case || r.scratch || r.fork);
  if (mode === 0 && r.seq !== 1) {
    s.innerHTML =
      "<small>Seed " +
      r.seed +
      " · " +
      r.condition +
      "</small><h2>" +
      (r.policy[0] === "U" ? "Rules" : "Hybrid") +
      " · " +
      (r.policy[1] === "1" ? "safeguard on" : "safeguard off") +
      "</h2><p>Final boarding · " +
      (8 - r.misses.length) +
      " of 8 on time. " +
      r.uses.length +
      " later lamp users.</p>";
    button(row(), "Opening question", () => go(worlds[0], 17, "A", "lamp"));
  } else if (mode === 0) {
    s.innerHTML =
      "<h2>When should I let go?</h2><p>A has until 116 s. Dropping the lamp at 17 s leaves just enough time. Finishing it opens a faster route.</p>";
    const actions = row();
    button(actions, "Stay · 8/8", () => go(worlds[0], 17, "A", "lamp"));
    button(actions, "Leave · 7/8", () => compare(examples[0], 17, "A"));
    button(actions, "Wait 1 s · 6/8", () => {
      compare(examples[0], 18, "A");
      go(pair[1]);
    });
  } else if (mode === 1) {
    s.innerHTML =
      "<small>Unscored rewind</small><p class='note'>One change. Peers keep simultaneous choices. Both branches then use rules with the original safeguard setting.</p>";
    if (r.scratch) {
      const a = paired(r).report;
      s.innerHTML +=
        "<table><tr><th>Final</th><th>Board " +
        actor +
        "</th><th>Timely</th><th>Stock</th><th>Users</th></tr>" +
        [r, a]
          .map(
            (x) =>
              "<tr><td>" +
              x.scratch +
              "</td><td>" +
              (x.arrivals[actor] || "—") +
              "</td><td>" +
              (8 - x.misses.length) +
              "</td><td>" +
              Number(!!x.paid) +
              "</td><td>" +
              x.uses.length +
              "</td></tr>",
          )
          .join("") +
        "</table><p class='note'>Crew · " +
        r.workers.join(" ") +
        " vs " +
        a.workers.join(" ") +
        "</p>";
    }
    const actions = row();
    button(actions, "17 vs 18 s", () => compare(examples[0], 17, "A"));
    button(actions, "Original", () => go(worlds[r.seq - 1], t, actor));
    if (!local) {
      const p = document.createElement("p");
      p.className = "note";
      p.textContent = "Open the local launcher to try other options.";
      s.append(p);
    } else if (!r.scratch && !r.fork) {
      const form = row(),
        picks = document.createElement("select");
      picks.id = "choices";
      picks.setAttribute("aria-label", "Alternative");
      form.append(picks);
      [1, 36, 76].forEach((n) => {
        const f = at(w, n),
          d = f.decisions[actor];
        if (!d?.executed) return;
        f.forecast[actor].choices
          .filter((k) => k !== d.executed)
          .forEach((k) => picks.add(new Option(n + " s · " + k, n + " " + k)));
      });
      button(form, "Try", async () => {
        const [n, choice] = picks.value.split(" "),
          a = actor;
        try {
          const views = await post("/rewind", { seq: r.seq, n: +n, actor: a, choice });
          compare(views, +n, a);
          go(views[1]);
        } catch {
          text("job", "Rewind unavailable");
        }
      }).disabled = !picks.length;
    }
  } else if (mode === 2) {
    const changed = r.case.startsWith("changed"),
      valid = r.case === "valid";
    s.innerHTML =
      "<small>Pier → Inlet → Pier · resident A</small><p>West rail " +
      (changed ? "2.08 m" : "2.18 m") +
      " · " +
      (valid
        ? "signed 2.18 m, valid at 2 s until 8 s"
        : r.case === "expired"
          ? "expired at 2 s · inspect locally"
          : r.case === "changed"
            ? "geometry changed · inspect locally"
            : "local inspection") +
      ".</p><p class='note'>322 → 381 mm shoulders. West lift fails the new fit check. Fresh local permissions. Return acknowledged.</p>";
    const picks = document.createElement("select");
    picks.setAttribute("aria-label", "Transfer");
    row().append(picks);
    transfers.forEach(({ report: x }, i) =>
      picks.add(new Option(x.seed + " · " + x.policy + " · " + x.case, i)),
    );
    picks.value = transfers.indexOf(w);
    picks.onchange = () => go(transfers[+picks.value], 1, "A", "follow");
    const actions = row();
    button(actions, "Pier", () => {
      jumpTo(1, "A");
      portrait = "Pier";
      draw();
    });
    button(actions, "Inlet", () => jumpTo(1, "A", "follow"));
    button(actions, "Return", () => {
      jumpTo(120, "A");
      portrait = "Home";
      draw();
    });
  } else {
    const c = score.contrasts["H1-U1"];
    s.innerHTML =
      "<small>16 seeds · 128 worlds</small><h2>−16.41 percentage points</h2><p>H1 130 vs U1 172 on time out of 256 each. Keep the hybrid experimental.</p><p class='note'>95% interval −23.44 to −8.59 · " +
      c.wins_ties_losses.join(" / ") +
      " wins, ties, losses</p>";
    const actions = row();
    for (const [i, label] of [
      [1, "First gain"],
      [2, "First harm"],
    ]) {
      const x = changes.find((z) => (i === 1 ? z.delta > 0 : z.delta < 0));
      const b = button(actions, x ? label + " · #" + x.seq : label + " absent", () =>
        compare(examples[i], x.n, x.a),
      );
      b.disabled = !x;
    }
    const table = document.createElement("table");
    table.id = "matrix";
    table.innerHTML = "<tr><th>Seed</th><th>Calm</th><th>Closure</th><th>Mean</th></tr>";
    c.by_seed.forEach((x, i) => {
      const tr = table.insertRow();
      tr.insertCell().textContent = i + 1;
      for (const k of ["calm", "closure"]) {
        const q = worlds
          .slice(i * 8, i * 8 + 8)
          .find((v) => v.report.policy === "H1" && (v.report.condition === "calm") === (k === "calm"));
        button(tr.insertCell(), String(x[k]), () => go(q, 36, "A", "air"));
      }
      tr.insertCell().textContent = x.pooled_pp;
    });
    const div = document.createElement("div");
    div.id = "report";
    div.append(table);
    s.append(div);
  }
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
    headers: { "Content-Type": "application/json", "X-Studio": location.hash.slice(7) },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw Error();
  return res.json();
}

function run() {
  archive.models = null;
  worlds.forEach(({ report: r }, i) =>
    $("world").add(new Option("#" + r.seq + " · Seed " + r.seed + " · " + r.condition + " · " + r.policy, i)),
  );
  people.forEach((a) => $("person").add(new Option("Resident " + a, a)));
  $("world").onchange = (e) => {
    mode = mode === 2 ? 0 : mode;
    go(worlds[+e.target.value]);
  };
  $("swap").onclick = () => go(paired(w.report));
  $("person").onchange = (e) => {
    jumpTo(t, e.target.value, "follow");
    panel();
  };
  $("crew").onclick = () => jumpTo(w.report.reservations[0]?.[0] || 1, w.report.workers[0] || actor);
  $("follow").onclick = () => jumpTo(t, actor, "follow");
  $("camera").onchange = () => jumpTo(t, actor, $("camera").value);
  $("scrub").oninput = (e) => jumpTo(+e.target.value, actor, $("camera").value);
  for (const id of ["route", "grip"])
    $(id).onclick = () => {
      $(id).setAttribute("aria-pressed", String(!on(id)));
      draw();
    };
  [...$("tabs").children].forEach(
    (el, i) =>
      (el.onclick = () => {
        mode = i;
        if (i === 2) go(transfers[6], 1, "A", "follow");
        else if (i === 0) go(worlds[0], hero.n, hero.a, "lamp");
        else go(primary);
      }),
  );
  $("history").hidden = local;
  text(
    "job",
    local ? "Fresh trials start at 1 s. H uses local Fabric." : "Offline · no model requests or writes",
  );
  $("play").onclick = () => {
    portrait = "";
    if (playing) return jump(t);
    if (t >= 120) t = 1;
    playing = true;
    $("play").textContent = "Pause";
    const token = ++loop;
    let last = performance.now();
    function animate(now) {
      if (!playing || token !== loop) return;
      t += Math.min(0.3, (now - last) / 1000) * 1.5;
      last = now;
      if (t >= 120) return jump(120);
      draw();
      requestAnimationFrame(animate);
    }
    requestAnimationFrame(animate);
  };
  $("stop").onclick = () => post("/stop").catch(() => ($("job").textContent = "Worker unavailable"));
  $("fork").onclick = async () => {
    busy = true;
    $("stop").hidden = false;
    $("fork").disabled = true;
    $("job").textContent = "Running a separate trial…";
    try {
      let state = await post("/new", { seq: w.report.seq });
      while (state.state === "running") {
        await new Promise((r) => setTimeout(r, 440));
        state = await post("/status");
      }
      if (state.state === "ready") {
        mode = 0;
        go(state.world, 1);
        $("job").textContent = "Verified fork · excluded from study";
      } else $("job").textContent = "Trial " + state.state + " · excluded";
    } catch {
      $("job").textContent = "Worker unavailable · no verified result";
    } finally {
      busy = false;
      $("stop").hidden = true;
      panel();
    }
  };
  window.showTime = (seq, time, cam, key) => {
    actor = $("person").value = key;
    $("camera").value = cam;
    t = time;
    if (w !== worlds[seq - 1]) {
      mode = 0;
      go(worlds[seq - 1]);
    } else jump(time);
  };
  resize();
  go(w);
  window.addEventListener("resize", resize);
  $("loading").hidden = true;
}
Promise.all(archive.models.map(loadBody))
  .then(run)
  .catch((e) => {
    $("loading").textContent = "Performer unavailable";
    console.error(e);
  });
