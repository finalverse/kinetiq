// Local only. Run after verification with Playwright, Chrome and ffmpeg available.
const { chromium } = require("playwright"),
  { spawnSync } = require("node:child_process");
const fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert");
const root = path.resolve("dist/phase7"),
  dir = fs.mkdtempSync(path.join(root, "capture-"));
const data = JSON.parse(fs.readFileSync(path.join(root, "analysis.json")));
assert.equal(data.heroes[0].n, 17);
const scores = JSON.parse(fs.readFileSync(path.join(root, "verified/score.json")));
assert.deepEqual([scores.by_arm.U1.on_time, scores.by_arm.H1.on_time], [172, 130]);
const shots = [
  [
    5,
    1,
    1,
    10,
    "lamp",
    "A",
    "One light. Eight deadlines.",
    "A and D volunteer for the east route. The ferry leaves at 120 seconds.",
  ],
  [
    6,
    1,
    10,
    17,
    "lamp",
    "A",
    "When should I let go?",
    "A must board by 116 s. The unaided exit forecast is running out.",
  ],
  [
    5,
    1,
    17,
    17,
    "lamp",
    "A",
    "The last second to leave",
    "A scratch replay puts A on board at 116 s if they leave now. One second later means a miss.",
  ],
  [
    6,
    1,
    17,
    35.9,
    "lamp",
    "A",
    "They stay together",
    "In the recorded crossing, both carriers keep going. The lamp could shorten the journey.",
  ],
  [
    4,
    1,
    36,
    38,
    "lamp",
    "A",
    "The east route lights up",
    "A and D renew. One unit of stock is charged at 37 s.",
  ],
  [
    6,
    1,
    38,
    48,
    "follow",
    "E",
    "Four people use the new light",
    "E, F, G and H pass through. The route estimate for E drops by 22 seconds.",
  ],
  [
    5,
    1,
    94,
    99,
    "ferry",
    "A",
    "A boards at 97 seconds",
    "Everyone makes it. A beats the deadline by 19 seconds.",
  ],
  [
    6,
    3,
    9,
    27,
    "lamp",
    "B",
    "A different partner",
    "Same layout. The local model pairs A with B. A deadline safeguard is available.",
  ],
  [5, 3, 34, 39, "lamp", "B", "The crew lets go", "The agreement ends at 36 seconds. No lamp is installed."],
  [5, 3, 120, 120, "ferry", "B", "Five make their deadlines", "A never boards. B and F arrive late."],
  [
    5,
    4,
    120,
    120,
    "air",
    "A",
    "The matched rules trial",
    "All eight make it here. Neither controller needed a safeguard intervention.",
  ],
  [
    6,
    5,
    31,
    41,
    "follow",
    "B",
    "What if the west route closes?",
    "The closure is announced at 36 s. B and C lose their path.",
  ],
  [
    6,
    5,
    120,
    120,
    "air",
    "B",
    "128 worlds · 16 paired seeds",
    "With safeguards, rules finished 172 of 256 trips on time. The hybrid finished 130. Keep it experimental.",
  ],
];
(async () => {
  const browser = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-swiftshader"],
  });
  const fps = 12;
  let i = 0;
  try {
    const p = await browser.newPage({ viewport: { width: 1440, height: 810 } });
    await p.goto(require("node:url").pathToFileURL(path.join(root, "Second Crossing.html")).href);
    await p.waitForFunction(() => !!window.showTime);
    await p.addStyleTag({
      content:
        "footer,#forks,#jumps,#tabs,#special,#controls .row{display:none} #stage{height:744px} #caption{max-width:92%;font-size:19px;padding:19px 24px}#caption b{font-size:32px} #event,#seen{font-size:17px} aside{gap:24px;max-height:744px}",
    });
    await p.evaluate(() => resize());
    for (const [length, seq, first, last, cam, key, heading, line] of shots) {
      for (let j = 0; j < length * fps; j++) {
        const name = path.join(dir, String(i++).padStart(5, "0") + ".jpg");
        if (j > 0 && last === first) {
          fs.copyFileSync(path.join(dir, String(i - 2).padStart(5, "0") + ".jpg"), name);
          continue;
        }
        const time = first + ((last - first) * j) / (length * fps - 1);
        await p.evaluate(
          ({ seq, time, cam, key, heading, line }) => {
            showTime(seq, time, cam, key);
            $("caption").replaceChildren(
              Object.assign(document.createElement("b"), { textContent: heading }),
              line,
            );
          },
          { seq, time, cam, key, heading, line },
        );
        await p.screenshot({ path: name, type: "jpeg", quality: 93 });
      }
      console.log(i, seq, heading);
    }
  } finally {
    await browser.close();
  }
  const result = spawnSync(
    "ffmpeg",
    [
      "-nostdin",
      "-v",
      "error",
      "-framerate",
      String(fps),
      "-i",
      path.join(dir, "%05d.jpg"),
      "-an",
      "-c:v",
      "libx264",
      "-crf",
      "17",
      "-pix_fmt",
      "yuv420p",
      "-movflags",
      "+faststart",
      path.join(root, "Second Crossing.mp4"),
    ],
    { stdio: "inherit" },
  );
  assert.equal(result.status, 0);
  for (let j = 0; j < i; j++) fs.unlinkSync(path.join(dir, String(j).padStart(5, "0") + ".jpg"));
  fs.rmdirSync(dir);
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
