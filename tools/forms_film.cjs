// Private silent review. Each sample is a new 3D render from the checked trajectory.
const { chromium } = require("playwright"),
  fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert"),
  { spawn } = require("node:child_process"),
  { once } = require("node:events");
const root = path.resolve("dist/phase9"),
  fps = 12;
const shots = [
  [
    5,
    0,
    16,
    21,
    "E",
    "lamp",
    "The Promise at the Crossing",
    "E asks for relief. The lamp must stay supported.",
  ],
  [
    6,
    0,
    21,
    27,
    "E",
    "lamp",
    "Two people, one grip",
    "D approaches while E’s exit remains blocked.",
  ],
  [
    4,
    0,
    27,
    27,
    "E",
    "lamp",
    "27 s    /    No space left",
    "The old handoff put D and E at the same point.",
  ],
  [
    6,
    1,
    17,
    37,
    "E",
    "lamp",
    "What if E stays?",
    "D boards at 76 s instead of 117 s. Five arrive in time instead of two.",
  ],
  [
    5,
    2,
    6,
    11,
    "F",
    "lamp",
    "A separate learning trial",
    "F asks for relief. A, B and F agree.",
  ],
  [
    7,
    2,
    11,
    22,
    "B",
    "lamp",
    "First, step clear",
    "The pier supports the lamp as B approaches.",
  ],
  [
    6,
    2,
    22,
    28,
    "B",
    "lamp",
    "Contact becomes movement",
    "At 25 s the lamp advances with A and B.",
  ],
  [
    7,
    2,
    28,
    51,
    "B",
    "lamp",
    "Together to the stand",
    "A and B complete the installation at 51 s.",
  ],
  [
    5,
    2,
    52,
    57,
    "E",
    "follow",
    "A shorter journey",
    "C and E benefit. Only E makes the deadline.",
  ],
  [
    5,
    2,
    102,
    107,
    "B",
    "ferry",
    "One second to spare",
    "B boards at 106 s, just before the deadline.",
  ],
  [
    6,
    188,
    8,
    14,
    "B",
    "lamp",
    "World 184    /    Local model",
    "B continues carrying. H boards a second late.",
  ],
  [
    5,
    208,
    92,
    97,
    "H",
    "ferry",
    "What if B asks?",
    "The request fails, but the delay lets H board at 95 s.",
  ],
  [
    6,
    2,
    51,
    51,
    "A",
    "lamp",
    "One useful handoff in the learning study",
    "No accepted handoff in 192 primary trials. Keep the original controller.",
  ],
];
(async () => {
  const b = await chromium.launch({
    channel: "chrome",
    headless: true,
    args: ["--enable-unsafe-swiftshader"],
  });
  let enc;
  try {
    const p = await b.newPage({ viewport: { width: 1280, height: 720 } });
    await p.goto("file://" + root + "/Review.html");
    await p.waitForFunction(() => !!window.showScene);
    await p.addStyleTag({
      content:
        "main{display:block;height:100vh}article,#stage{height:100vh}aside,footer,header,nav{display:none}",
    });
    await p.evaluate(() => {
      resize();
      window.film = document.createElement("canvas");
      film.width = 1280;
      film.height = 720;
    });
    enc = spawn(
      "ffmpeg",
      [
        "-hide_banner",
        "-loglevel",
        "error",
        "-n",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        String(fps),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "16",
        "-movflags",
        "+faststart",
        root + "/Promise.mp4",
      ],
      { stdio: ["pipe", "inherit", "inherit"] },
    );
    for (const s of shots) {
      for (let j = 0; j < s[0] * fps; j++) {
        const uri = await p.evaluate(
          ([s, j, fps]) => {
            const [seconds, i, from, to, a, cam, title, line] = s;
            const tick = from + ((to - from) * j) / (seconds * fps - 1);
            if (!j) showScene(i, tick, a, cam);
            else {
              t = tick;
              draw();
            }
            const ctx = film.getContext("2d");
            ctx.drawImage($("view"), 0, 0, 1280, 720);
            const g = ctx.createLinearGradient(0, 462, 0, 720);
            g.addColorStop(0, "rgba(6,19,22,0)");
            g.addColorStop(1, "rgba(5,16,22,.98)");
            ctx.fillStyle = g;
            ctx.fillRect(0, 462, 1280, 258);
            ctx.fillStyle = "#082326e0";
            ctx.fillRect(42, 36, 690, 48);
            ctx.fillStyle = "#9befd8";
            ctx.font = "600 18px system-ui";
            ctx.fillText(
              "KINETIQ    /    " +
                w.report.title.toUpperCase() +
                "    ·    " +
                Math.floor(t) +
                " s",
              60,
              68,
            );
            ctx.fillStyle = "#ffda9e";
            ctx.font = "44px Georgia";
            ctx.fillText(title, 52, 612, 1170);
            ctx.fillStyle = "white";
            ctx.font = "26px system-ui";
            ctx.fillText(line, 52, 664, 1180);
            return film.toDataURL("image/jpeg", 0.94).split(",")[1];
          },
          [s, j, fps],
        );
        if (!enc.stdin.write(Buffer.from(uri, "base64")))
          await once(enc.stdin, "drain");
      }
      console.log(s[6]);
    }
    const finished = once(enc, "close");
    enc.stdin.end();
    assert.equal((await finished)[0], 0);
  } finally {
    if (enc && !enc.stdin.writableEnded) enc.kill();
    await b.close();
  }
})();
