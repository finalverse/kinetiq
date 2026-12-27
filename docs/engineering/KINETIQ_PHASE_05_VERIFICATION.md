# Phase 05 verification

## Reproduce

Run these from an activated development environment after [building the native targets](../architecture/FINALVERSE_CIVILIZATION_INTEGRATION.md).

```sh
uv lock --check
python -m pytest -q tests
python -m tools.check_residency dist/phase5/host
python -m tools.check_residency dist/phase5/host --gateway ../ai-gateway
python -m tools.bench_residency dist/phase5/host
python tools/release.py dist/phase5/packages
python tools/check_release.py --dist dist/phase5/packages
uv audit --locked
```

The SDK tests have no production model dependency. The bridge and release checks require separate local prerequisites. The audit is expected to fail until the [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) has a compatible fix. Keep the lock audit active. Source merges do not authorize a release.

## Evidence on the development Mac

- Before changes, 95 portable contracts passed. Shape passed 2,441 with 14 skips. Prediction passed 1,540. GPU coverage was incomplete. The original 31-commit chain remained intact after [PR 1](https://github.com/finalverse/kinetiq/pull/1).
- The Core Release build passed 13 tests. [PR 2](https://github.com/finalverse/kinetiq/pull/2) passed 104 portable tests locally, on the merged tree and from rebuilt packages. The Studio increment passed 109. Boundary tests use explicit fixtures. The integrated trial uses the actual model cache, external libraries and Swift helper.
- Two residents, separate native processes, 21 committed revisions on the treatment branch. The paired control declined the same 48-triangle design. Invalid approval, concurrent replay, cancellation after work, damaged storage, wrong binding, child failure, revocation, advisory attempts and denied export tested.
- In one warm run, entry took 55.98 ms, the three greetings took 50.63–59.71 ms, design took 57.81–59.77 ms, placement took 11.72 ms and two local qwen3:0.6b advisory requests together took 2,380.72 ms. Both advised deferral over access. The trial deliberately tested an operator override. A separate run returned two scheduler deferrals without an inference result.
- That process used 0.931 CPU seconds during measured host work, a peak host RSS of 1,132.75 MiB including initialization and a 139,264-byte vault. CPU time excludes child processes and model service. Storage excludes GLBs. No WAN service used in the offline trial. Network byte counts and GPU utilization were not instrumented.
- Native bridge only, 12 isolated pairs per configuration, five steps per pair. At one, two and four workers the observed rates were 74, 134 and 231 steps/s in one sweep. This excludes Python actor sampling, the outer SQLite transaction and drawing. It does not establish crowd or distributed performance.
- Chrome WebGL at 1370 × 860 and 390 × 844 checked entry, a direction with no mutation, contact, review, advice, placement, reload, inspection, export, both switches, suspension, restoration and travel. No reported page errors or mobile horizontal overflow. The final run’s sampled browser counters ranged from 46 to 60 fps. This is an interactive smoke check, not a sustained native rendering benchmark. The stored GLB had 88 joints and one take.

## Recovery and remaining work

Use `dist/phase5` for local screenshots and aggregate JSON. Keep snapshots, model caches, native artifacts, credentials and any recorded media out of Git. The checks require the native ABI revisions in the ecosystem audit. Rebuild and re-run after an owner update. The source release gate remains open while hosted jobs, audit and product eligibility require follow-up.
