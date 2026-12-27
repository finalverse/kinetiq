# Communication and voice timing · experimental

A single millisecond clock can coordinate expression, gesture and a local audio performance without storing a recording. The test target is zero jaw drive during silence, a measurable response during an authorized pulse and exact preservation of timing through a project reload.

```text
trusted PCM adapter ─┐
mono PCM16 WAV ──────┴→ consent → 25 Hz amplitude → start + levels + source hash
                                                            ↓
reviewed cue list → actor clock → active cue + phase → five facial weights
                          ↓                                 ↓
                  optional local audio             mesh and pose events
```

The common communication event is a [cue](../../kinetiq/motion.py) on a scored timeline. A plan targets an actor and carries one optional envelope in absolute milliseconds. Interaction state comes from the active gesture, cursor, revision and lifecycle events. The host can observe cue completion and propose a response. Speech text and conversation memory stay outside this runtime.

## Provider boundary

```python
from kinetiq.motion import from_provider, from_wav

def time_local_response(read_authorized_pcm, *, consent):
    return from_provider(read_authorized_pcm, consent=consent, start=1200)

def time_local_file(wav_bytes, *, consent):
    return from_wav(wav_bytes, consent=consent, start=1200)
```

The trusted callback returns a one-dimensional signed int16 array and a sample rate. The callback is invoked only after a true consent flag. A local TTS adapter may implement that interface if licensed. No speech service or voice cloning is installed. WAV input is capped at 5 MB. Both paths accept 8–96 kHz and 50 ms to 24 s. The complete timing curve must fit the score.

Each 40 ms window contributes an RMS level with a 0.005 floor, a 90th-percentile reference and square-root compression to 0–255. The endpoints are zero. Linear interpolation drives Jaw, Round and a reduction in Smile. Blink and Brows are independently timed. Named OpenXR combinations are converted to the v4 PCA basis. Jaw is an expression. There is no tracked mandible. Loudness cannot distinguish phonemes. Quantization, plosives and background noise can produce mismatches.

Creator analyzes a user-selected authorized WAV inside the tab. Only the envelope and digest go to the loopback editor. Browser playback attempts to correct drift above 60 ms. A restored project animates silently until audio is reattached. The GLB includes facial curves. It contains no audio stream. Timing and source hashes can still be identifying. Use synthetic fixtures for tests and remove timing before sharing a project. [Tests](../../tests/test_runtime.py) cover consent, silence, provider gating and timeline overflow. Audio device latency and perceptual lip sync have no acceptance result.
