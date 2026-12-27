# Creator Studio · private experimental build

One editable timeline can drive both browser review and an external animated file. Test offline playback and downloads with networking disabled, then exercise live edits, direction, restore and speech timing without external browser requests.

## Prepare

Install from [the repository](../INSTALLATION.md) in a fresh environment. Stage the verified v4 Head, Body and OpenXR Head in the [operator cache](MCP_INTEGRATION.md). Download the pinned Three r134 archive and use the [website staging instructions](../DEVELOPMENT.md#website) for `_site/vendor/three`. The editor checks the archive or extracted loader, Three library, orbit controls and license against built-in digests.

```sh
npm pack --ignore-scripts --pack-destination /tmp three@0.134.0
python -m kinetiq.creator --loader /tmp/three-0.134.0.tgz
```

The inline player needs WebGL. The CLI opens a private randomized loopback URL. Stop it with Ctrl-C. Avoid sharing the URL, browsing history or logs. Optional `--no-open` prints the session link. Optional `--ollama` sends only a short direction to a local installation of Gemma 4 E2B when you request a proposal. No automatic installation or microphone access occurs.

## Work through a take

1. In Character, choose a pair of seeds and an identity blend. Change leg length and shoulder width. Pick a garment and palette. Apply character to rebind. Held-out face error and the revision appear in the inspector.
2. In Motion, select a clip. Adjust duration, amplitude, smile or head turn. Apply motion, add or remove gestures and scrub at the bottom. The sequence must fit 24 seconds. Use orbit, zoom, wireframe, lighting or three framing presets to inspect the result.
3. For optional voice timing, select the cue where sound begins. Open Voice timing and choose a mono PCM16 WAV you have permission to use. The stored start is absolute. Retiming earlier cues may require reattaching the WAV. Removing timing clears it from the next project. See [privacy details](KINETIQ_COMMUNICATION.md).
4. In Director use `wave, present, nod, listen` in rules mode. In local language mode try “Wave hello, explain the idea, then nod and listen.” Inspect the order and durations. Apply plan replaces the motion score. Edit individual gestures afterward. The planner cannot change identity or grant export.
5. Save project for later, then use Open to rebind the JSON. Keep snapshots before replacing work. Export GLB downloads the current baked animation. Changes are confined to the tab until downloaded.

## Offline review

```sh
python -m kinetiq.creator --loader /tmp/three-0.134.0.tgz --project Performer.json --build take
```

Open `take/Preview.html` locally. The standalone view supports playback, scrubbing, inspection and downloads. It has no editing endpoint. Keep the Three license with any authorized copy. To resume editing, launch the CLI with `--project take/Performer.json --loader take/GLTFLoader.js`. The older Phase 03 Studio remains available.

```text
browser edit → origin / token / request checks → validate document → bind and bake
render old actor ← wait for GLB parse ← new take
                         ↓
              dispose prior GPU resources → switch scene → update timeline
```

The [server](../../kinetiq/lab.py) binds 127.0.0.1 and checks Host, Origin, JSON content type, a per-session header token and a request limit of 32 KiB for Creator. There is one synchronous editor worker. Offline review embeds a complete binary as base64. Creator replaces the entire take on edit. There is no progressive streaming, live remote service, arbitrary rig editing or WebGPU path. Mobile checks use an emulated viewport on the Mac. [Browser tests](../../tools/check_creator.cjs) and [recording](../../tools/record_creator.cjs) are reproducible from the verification guide.
