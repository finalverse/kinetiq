# Runtime verification · 0.4.0.dev0

The primary evidence is from one Apple Silicon Mac running macOS 27.3 with 12 logical CPUs, 32 GiB, Python 3.12.16 and the operator's local v4 cache. Private output lives in `dist/phase4` in the working checkout and stays out of version control. The test character is generated. A synthesized local speech fixture supplied timing only. No microphone, portrait or external voice provider was used.

## Runtime and interaction

[Benchmark](../../tools/bench_runtime.py) on the local Gemma path with the same four gestures as the reviewed take. The benchmark starts the envelope at 3.2 s. The reviewed project places it on the second cue at 3.0 s. The default benchmark substitutes a non-speech PCM fixture and the deterministic vocabulary.

| Path | Observations | Median | p95 |
| --- | ---: | ---: | ---: |
| Load models and construct solver | 1 | 617.11 ms | — |
| Bind first actor | 1 | 13.06 ms | — |
| Gemma 4 E2B, local request | 1 | 6,167.68 ms | — |
| First baked export, PNG included | 1 | 1,571.34 ms | — |
| Pose only | 283 | 0.0098 ms | 0.0112 ms |
| One native sample with state and geometry | 120 | 3.93 ms | 4.59 ms |
| Two active actors, shared engine, 33 ms clock steps | 90 | 7.65 ms | 8.40 ms |

Each actor received all 90 samples. Peak RSS of the Python process in this run was 1,131.8 MiB including export and atlas construction. It excludes Ollama, Blender and Chrome. A separate default run reached 1,457.7 MiB. Single observations describe that run only. An earlier two-actor test measured 9.77 ms p95. CPU sample times exclude display and GPU work. Buffering a full 6,959,880-byte GLB costs additional memory. Neither streaming nor sustained real-time performance is established.

The local planner returned wave, present, nod and listen in order. The trusted host checked the exact preset sequence before applying it. It observed wave at 1.5 s, paused, saved and reproduced the complete sampled state on a new runtime. A cancelled export left no new artifact. A separate approval produced a real GLB. A second actor received the same private movement package with its own identity and no speech. The stdio child discovered twelve MCP tools, rejected a path argument and sampled present at phase 0.5.

## Motion and external integration

| Check | Result |
| --- | --- |
| Native score, 283 points including endpoints | Identity, topology and recipe stable. No nonfinite positions. Zero tiny triangles at each area probe |
| Feet and forearm | 0 m peak foot drift. 1.49 × 10⁻⁷ m forearm length range |
| Left wrist and joint ranges | Peak speed 1.647 m/s, second finite difference 7.217 m/s², largest control rotation 1.642 rad. Within the [fixture bounds](../architecture/KINETIQ_MOTION.md) |
| Peak facial weights | Smile 0.85, Blink 0.999, Jaw 1, Brows 0.72, Round 0.67 |
| Character fit | Default held-out error 5.232 → 4.476 mm on the registered face mask |
| Garments | Four paired identities, both cuts and all six material combinations passed [independence checks](../research/KINETIQ_CLOTHING_RESEARCH.md) |
| glTF validator 2.0.0-dev.3.10 | Zero errors, warnings, hints or informational findings |
| Blender 5.3.1 | 88 bones, 38,984 seam-split vertices, 74,000 triangles, five animated shape keys and one textured material |
| Frames 0, 45, 61, 103, 120, 149, 202, 245, 282 | Max symmetric nearest-vertex distance 0.000716 mm versus the same dressed derivative. Maximum facial weight error 0 |
| Installed wheel replay | Recompiled the private project from an isolated core-only installation. GLB bytes identical to the reviewed file |

A sub-micrometre transfer result measures floating-point agreement on these poses. It cannot establish anatomical accuracy. The face registration result is a different metric. The first import exposed a 7.81 mm helper-joint error. Visual checks also found UV collisions, a hand color artifact, mouth lining intrusion and clipped feet. The fixes are in the exporter, display derivative and Blender camera. See [transfer limits](../architecture/KINETIQ_CONNECT.md).

## Browser

Headless Chrome through Playwright 1.66.1, 2.2 s observation per viewport. Ready time is navigation to the loaded player. Live numbers exclude server startup. Rates measure animation frame callbacks during playback. GPU completion was not instrumented.

| Mode | 1400 × 921 | 390 × 846 |
| --- | --- | --- |
| Offline | 176 ms, 60.1 callbacks/s | 113 ms, 60.0 callbacks/s |
| Live | 191 ms, 60.0 callbacks/s | 119 ms, 60.0 callbacks/s |

Checked width, timeline fit, animation pixel change, seek, downloads, three camera views and wireframe toggle. The live desktop path edited a gesture, inserted and removed a cue, switched wardrobe, blend and proportions, applied the reviewed Gemma proposal, restored the original JSON and attached and removed a WAV. No browser errors or unexpected HTTP origins were observed. The older Studio passed offline checks at 1390 and 390 px. The silent 1440 × 900 review film contains 282 frames from the actual WebGL player. Four cue frames and the Cycles still were inspected.

## Reproduce

Start with [installation](../INSTALLATION.md), [cache preparation](../architecture/MCP_INTEGRATION.md) and [Creator assets](../architecture/KINETIQ_STUDIO.md). Use fresh output paths. The examples assume a POSIX shell, the activated environment, Node, Chrome, Playwright, the glTF validator and optional FFmpeg. External checks do not run inside the portable test suite.

```sh
uv lock --check
python -m pytest -q tests
python tools/check_rehearsal.py
python tools/bench_world.py
python tools/bench_runtime.py
python tools/check_wardrobe.py
python examples/agent.py new-mcp-session
python -m kinetiq.creator --loader /tmp/three-0.134.0.tgz --build take
node tools/check_creator.cjs take/Preview.html
node -e 'require("gltf-validator").validateBytes(new Uint8Array(require("fs").readFileSync("take/Performance.glb"))).then(r=>{console.log(r.issues);process.exitCode=r.issues.messages.length?1:0})'
node tools/record_creator.cjs take/Preview.html | ffmpeg -n -f image2pipe -framerate 30 -vcodec mjpeg -i - -pix_fmt yuv420p -c:v libx264 -crf 16 -movflags +faststart review.mp4
python tools/release.py dist/check312
python tools/release.py dist/check313 --python 3.13
python tools/check_release.py --dist dist/check312
```

For the reviewed path add `--project` with the private JSON when building. Run [Blender verification](../architecture/KINETIQ_CONNECT.md) on that file. To test real inference run `python tools/bench_runtime.py --ollama` with the local model installed. Supply `--wav authorized.wav --consent` only for a licensed fixture that fits the remaining time. For the live browser test start Creator with `--no-open --ollama` and the four-cue project, then set CREATOR_URL privately in a second shell, optionally TEST_WAV, and run `node tools/check_creator.cjs -`. Avoid recording the private URL. Stop the server afterward.

[Prior suite commands](KINETIQ_PHASE_03_REPORT.md#verification) still apply. Run native backends in separate processes, set the LLVM shared library for Mitsuba and limit CPU threads when reproducing on this Mac. See the [release register](KINETIQ_PHASE_04_AUDIT.md) for untested platforms and dependencies.
