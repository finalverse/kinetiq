# KINETIQ Motion · experimental

**Hypothesis.** An editable gesture score with analytic transitions can preserve a character across pauses and arbitrary frame rates. Test equal poses at joins, less than 0.01 mm of foot and forearm drift and fixed topology through a 9.4 s take.

```text
cue list → locate by elapsed time → normalized phase → eased pose
                                     ↓                   ↓
voice level → named facial controls → PCA expression     control rotations
                                     ↓                   ↓
                             bind-space displacement → v4 deformation
                                                        ↓
                                         native sample or baked tracks
```

[Motion](../../kinetiq/motion.py) accepts one to eight adjacent gestures, each 1,200–6,000 ms, up to 24 s combined. Wave lifts the left arm and rotates the wrist. Present opens the right arm. Nod coordinates head and neck. Listen tilts the head and raises the brows. Each cue has amount and smile in [0,1] and yaw in ±35 degrees. Authoritative control rotations use rotation vectors in radians. The legs remain planted. There is no locomotion, learned motion prior or collision solver.

For phase u, the pulse is sin²(πu). Smoothstep on that pulse gives a zero-velocity return. An accent at 68% closes the eyes over a 196 ms window. Eye rotation anticipates and releases a turn. Voice timing can continue across a neutral body join. [Communication](KINETIQ_COMMUNICATION.md) gives the exact facial channels.

Native sampling applies the v4 expression conversion and control rotations. [Connect](KINETIQ_CONNECT.md) bakes a 30 Hz grid plus every cue end, with full deformation transforms and position morphs. Scrubbing is deterministic at each time. Interpolation between exported keys is approximate.

## Evaluation

[Portable tests](../../tests/test_runtime.py) compare irregular advances with one accumulated step and check neutral joins. [Instrumented checks](../../tools/bench_runtime.py) use all 283 samples, including both ends. Measure identity and topology invariance, surface finiteness, feet-base displacement, left elbow-to-wrist length, first and second finite differences of wrist position and the five facial ranges. Check triangle areas every 30 samples.

The benchmark enforces rotation-vector magnitude limits of 1.8 rad for elbows, 1 for arms, 0.75 for hands, 0.55 for head, 0.22 for neck, 0.2 for eyes, 0.12 for the animated spine segments and zero elsewhere. These are fixture regression limits. Human joint physiology, aesthetic timing and contact quality require independent references. [Results](../engineering/KINETIQ_RUNTIME_VERIFICATION.md) and [learned alternatives](../research/KINETIQ_PHASE_04_RESEARCH.md) remain separate.
