// Local only. Run after verification with Playwright, Chrome and ffmpeg available.
const { chromium } = require("playwright"),
  { spawnSync } = require("node:child_process");
const fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert");
const root = path.resolve("dist/phase8"),
  dir = fs.mkdtempSync(path.join(root, "capture-"));
const data = JSON.parse(fs.readFileSync(path.join(root, "analysis.json")));
const scores = JSON.parse(
  fs.readFileSync(path.join(root, "verified/score.json")),
);
const hero = data.examples.regrip.seq,
  other = hero + 7,
  refusal = data.examples.refusal.seq;
const rows = JSON.parse(
  fs.readFileSync(path.join(root, "verified/results.json")),
).runs;
assert.equal(hero, 49);
assert.equal(other, 56);
assert.equal(refusal, 209);
assert.deepEqual(
  [rows[hero - 1].boarded.D, rows[other - 1].boarded.D],
  [117, 76],
);
assert.deepEqual(
  [scores.by_arm.U11.on_time, scores.by_arm.H11.on_time],
  [155, 160],
);
const shots = [
  [
    6,
    hero,
    17,
    17,
    "hands",
    "E",
    "Before You Let Go",
    "E and F hold one lamp. At second 17, E asks for relief.",
  ],
  [
    5,
    hero,
    10,
    16.9,
    "lamp",
    "E",
    "The east pier",
    "Eight passengers have eight different deadlines. D needs to board by 109 s.",
  ],
  [
    5,
    hero,
    17,
    18,
    "lamp",
    "E",
    "A two-second pause",
    "D can approach only after all three people agree.",
  ],
  [
    5,
    hero,
    18,
    18,
    "lamp",
    "D",
    "Three yeses",
    "D expects to board at 101 s. That leaves eight seconds to spare.",
  ],
  [
    7,
    hero,
    19,
    27,
    "lamp",
    "D",
    "A new pair of hands",
    "D walks back. The lamp stays on the pier while D takes E’s place.",
  ],
  [
    5,
    hero,
    28,
    28,
    "lamp",
    "D",
    "One second later",
    "The way is occupied. The crew releases the lamp before the next lift.",
  ],
  [
    5,
    hero,
    43,
    66,
    "air",
    "D",
    "A second attempt",
    "E and D eventually install the light at 66 s. No later passenger uses it.",
  ],
  [
    5,
    hero,
    113,
    118,
    "ferry",
    "D",
    "D boards too late",
    "D arrives at 117 s. E never boards. Just two passengers meet their deadlines.",
  ],
  [
    6,
    other,
    17,
    17,
    "hands",
    "E",
    "Back to the same instant",
    "In the matched evening, the local model chooses to keep carrying with F.",
  ],
  [
    6,
    other,
    18,
    37,
    "lamp",
    "E",
    "The lamp is ready at 37 s",
    "No handoff. The two carriers finish the job together.",
  ],
  [
    5,
    other,
    38,
    44,
    "follow",
    "D",
    "Two people use the light",
    "D and G both reach the lit section at second 38.",
  ],
  [
    5,
    other,
    73,
    78,
    "ferry",
    "D",
    "D boards at 76 s",
    "Five of eight passengers are on time. Three more than on the first crossing.",
  ],
  [
    6,
    refusal,
    18,
    18,
    "lamp",
    "F",
    "Sometimes no is the right answer",
    "On a different evening, E declines a shift. Expected boarding at 107 s misses a deadline of 83 s.",
  ],
  [
    7,
    other,
    120,
    120,
    "air",
    "D",
    "256 evenings later",
    "The hybrid reached 160 timely trips against 155. Rules with memory alone also reached 160.",
  ],
];
(async () => {
  const browser = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-swiftshader"],
  });
  const fps = 20;
  let i = 0;
  try {
    const p = await browser.newPage({ viewport: { width: 1440, height: 810 } });
    await p.goto(
      require("node:url").pathToFileURL(path.join(root, "Review.html")).href,
    );
    await p.waitForFunction(() => !!window.showTime);
    await p.addStyleTag({
      content:
        "footer,#forks,#jumps,#tabs,#special,#controls .row,details,#swap,#world{display:none} #stage{height:744px} #caption{max-width:92%;font-size:19px;padding:19px 24px}#caption b{font-size:32px} #event,#seen{font-size:17px} aside{gap:16px;max-height:744px}",
    });
    await p.evaluate(() => resize());
    for (const [length, seq, first, last, cam, key, heading, line] of shots) {
      for (let j = 0; j < length * fps; j++) {
        const name = path.join(dir, String(i++).padStart(5, "0") + ".jpg");
        if (j > 0 && last === first) {
          fs.copyFileSync(
            path.join(dir, String(i - 2).padStart(5, "0") + ".jpg"),
            name,
          );
          continue;
        }
        const time = first + ((last - first) * j) / (length * fps - 1);
        await p.evaluate(
          ({ seq, time, cam, key, heading, line }) => {
            showTime(seq, time, cam, key);
            $("caption").replaceChildren(
              Object.assign(document.createElement("b"), {
                textContent: heading,
              }),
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
      path.join(root, "Before You Let Go.mp4"),
    ],
    { stdio: "inherit" },
  );
  assert.equal(result.status, 0);
  for (let j = 0; j < i; j++)
    fs.unlinkSync(path.join(dir, String(j).padStart(5, "0") + ".jpg"));
  fs.rmdirSync(dir);
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
