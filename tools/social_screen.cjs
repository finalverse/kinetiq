// End-to-end desktop, phone, offline replay, loopback cancellation and grip checks.
const { chromium } = require("playwright"),
  assert = require("node:assert/strict"),
  path = require("node:path"),
  { spawn } = require("node:child_process"),
  { once } = require("node:events"),
  { pathToFileURL } = require("node:url"),
  net = require("node:net");
const home = path.resolve("dist/phase8");
async function open(page, url) {
  await page.goto(url);
  await page.waitForFunction(() => typeof window.showTime === "function");
}
async function check() {
  const b = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-swiftshader"],
  });
  const errors = [];
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 900 } });
    p.on("pageerror", (e) => errors.push(e.message));
    const act = (sel) => p.click(sel);
    await open(p, pathToFileURL(path.join(home, "Review.html")).href);
    await p.screenshot({ path: path.join(home, "Opening.png") });
    assert(await p.isDisabled("#fork"));
    // Re-scan every rendered vertex, independently of the sparse support cache.
    const foot = await p.evaluate(() => {
      let error = 0,
        samples = 0;
      for (let i = 0; i < 8; i++) {
        const { body } = cast[i];
        const meshes = [];
        body.traverse((m) => {
          if (m.isSkinnedMesh) meshes.push(m);
        });
        for (let s = 0; s < 33; s++) {
          const time = ((2 * Math.PI * s) / 32 + 4 * Math.PI - i) / 5.9;
          groundedPose(i, time, s > 0, (s % 3) - 1);
          body.updateMatrixWorld(true);
          let floor = Infinity;
          for (const m of meshes) {
            m.skeleton.update();
            const pos = m.geometry.attributes.position,
              v = V();
            for (let j = 0; j < pos.count; j++) {
              v.fromBufferAttribute(pos, j);
              if (m.applyBoneTransform) m.applyBoneTransform(j, v);
              else m.boneTransform(j, v);
              floor = Math.min(floor, v.applyMatrix4(m.matrixWorld).y);
            }
          }
          samples++;
          error = Math.max(error, Math.abs(floor));
        }
      }
      draw();
      return { error, samples };
    });
    console.log("support height", foot);
    assert(foot.samples === 264 && foot.error < 0.001);
    await p.selectOption("#camera", "hands");
    await p.screenshot({ path: path.join(home, "Hands.png") });
    for (const [key, expected] of Object.entries({
      gain: 2,
      boundary: 5,
      change: 6,
      refusal: 4,
      regrip: 5,
    })) {
      await act('[data-key="' + key + '"]');
      await act("#swap");
      assert.equal(await p.evaluate(() => w.report.timely), expected);
      await act("#swap");
      await p.evaluate(() => jump(120));
    }
    await p.evaluate(() => document.activeElement.blur());
    await p.keyboard.press("ArrowLeft");
    assert.equal(await p.evaluate(() => t), 119);
    const frames = await p.evaluate(async () => {
      const c = [];
      for (let i = 0; i < 43; i++) {
        await new Promise((r) => requestAnimationFrame(r));
        let start = performance.now();
        showTime(49, 16 + i / 4, "lamp", "E");
        const gl = renderer.getContext();
        gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
        c.push(performance.now() - start);
      }
      c.sort((a, b) => a - b);
      return { p50: c[21], p95: c[40], worlds: worlds.length };
    });
    assert.equal(frames.worlds, 256);
    console.log("render milliseconds", frames);
    await p.setViewportSize({ width: 390, height: 844 });
    await p.evaluate(() => openExample("regrip"));
    await p.waitForTimeout(200);
    await p.screenshot({ path: path.join(home, "Phone.png") });
    assert.equal(await p.evaluate(() => document.body.scrollWidth), 390);
    await p.setViewportSize({ width: 1360, height: 820 });
    const child = spawn(
      "python",
      ["-m", "tools.social_studio", "open", "--no-open"],
      { stdio: ["ignore", "pipe", "inherit"] },
    );
    const done = once(child, "exit");
    let url;
    try {
      const line = await Promise.race([
        once(child.stdout, "data"),
        done.then(() => {
          throw Error("Host exited");
        }),
      ]);
      url = new URL(line[0].toString().trim());
      assert.equal(url.hostname, "127.0.0.1");
      await open(p, url.href);
      await act("#swap");
      await act("#fork");
      await act("#stop");
      await p.waitForFunction(() => $("job").textContent.includes("stopped"));
      await act("#swap");
      await act("#fork");
      await p.waitForFunction(() => w.report.fork === true);
      assert.equal(await p.evaluate(() => w.report.timely), 2);
      console.log("stopped and verified a fresh edition");
      const pose = await p.evaluate(() => {
        const errors = [],
          feet = [],
          payload = [];
        for (const q of worlds) {
          const seen = new Set();
          for (let n = 1; n <= 120; n++) {
            const f = at(q, n);
            if (!f.contact || !f.light.crew.length) continue;
            const id = f.light.crew.join("");
            if (seen.has(id)) continue;
            seen.add(id);
            showTime(q.report.seq, n, "lamp", "A");
            for (const [i, a] of f.light.crew.entries()) {
              const b = cast[f.people[a][1]].bones;
              errors.push(
                b[(i ? "left" : "right") + "_hand_middle_1"]
                  .getWorldPosition(V())
                  .distanceTo(grips.children[i].getWorldPosition(V())),
              );
              feet.push(
                Math.min(
                  ...["left_foot", "right_foot"].map(
                    (k) => b[k].getWorldPosition(V()).y,
                  ),
                ),
              );
              payload.push(
                light.position.distanceTo(
                  V(f.light.pos[0], 0, -f.light.pos[1]),
                ),
              );
            }
          }
        }
        return {
          count: errors.length,
          max: Math.max(...errors),
          ankle: [Math.min(...feet), Math.max(...feet)],
          payload: Math.max(...payload),
        };
      });
      console.log(pose);
      assert(
        pose.count >= 512 &&
          pose.max < 0.05 &&
          pose.ankle[0] > 0 &&
          pose.ankle[1] < 0.12 &&
          pose.payload < 1e-6,
      );
      assert.deepEqual(errors, []);
    } finally {
      child.kill("SIGINT");
      assert.equal((await done)[0], 0);
    }
    await new Promise((resolve, reject) => {
      const socket = net.connect(+url.port, "127.0.0.1", () => {
        socket.destroy();
        reject(Error("Still open"));
      });
      socket.once("error", (err) =>
        err.code === "ECONNREFUSED" ? resolve() : reject(err),
      );
    });
    console.log("Host closed");
  } finally {
    await b.close();
  }
}
check().catch((e) => {
  console.error(e.name, e.message.split("http")[0].slice(0, 180));
  process.exitCode = 1;
});
