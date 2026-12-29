// Browser contract for the private artifact, including the native appearance bridge.
const { chromium } = require("playwright"),
  assert = require("node:assert"),
  path = require("node:path");
const root = path.resolve("dist/phase9");
(async () => {
  const b = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-swiftshader"],
  });
  try {
    const p = await b.newPage({ viewport: { width: 1220, height: 750 } }),
      errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    p.on("request", (r) => {
      if (/^https?:/.test(r.url())) errors.push("network");
    });
    await p.goto("file://" + root + "/Review.html");
    await p.waitForFunction(() => !!window.showScene);
    await p.click("#next");
    assert.match(await p.innerText("#caption"), /0\.000 m/);
    await p.click("#alt");
    assert.match(await p.innerText("#caption"), /76 s/);
    await p.evaluate(() => {
      for (let i = 5; i < 197; i++) showScene(i);
      showScene(32, 4);
    });
    assert(await p.evaluate(() => echoBody.visible));
    await p.click("#avatar");
    await p.waitForSelector("dialog[open]");
    if (await p.isVisible("#idea")) await p.click("#idea");
    await p.fill("#say", "蓝色，飞起来");
    await p.click("#ask");
    const download = p.waitForEvent("download");
    await p.click("#nativeLook");
    await (await download).saveAs(root + "/River-look.json");
    await p.click("#save");
    await p.click("#save");
    console.log(await p.innerText("#notice"));
    await p.click("#close");
    await p.reload();
    await p.waitForFunction(() => !!window.showScene);
    await p.setViewportSize({ width: 390, height: 844 });
    assert(await p.evaluate(() => document.body.scrollWidth <= innerWidth));
    await p.click("#avatar");
    console.log(await p.innerText("#notice"));
    await p.click("#close");
    assert.deepEqual(errors, []);
    console.log(
      "192 previews, branch, native look, mobile, reload, offline passed",
    );
  } finally {
    await b.close();
  }
})();
