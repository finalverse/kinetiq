# Verifying Before You Let Go

Read the [report](KINETIQ_PHASE_08_REPORT.md) and [protocol](../../studies/social-1/protocol.md). The final delivery receipt and experiment are private on the issuing Mac. The repository contains the empty schedule, input digests, synthetic rig parameters and verifier. It contains no live authority. Use a fresh directory for builds. Preserve every original world and external witness.

## Portable checks

From the checkout in the locked development environment run the following. Use Python 3.12 and repeat the contract and installation checks on 3.13.

```sh
uv lock --check
python -B -m pytest -p no:cacheprovider -q tests
python -B -m pytest -p no:cacheprovider --ignore=gnm/shape/visualization -q gnm/shape
python -B -m pytest -p no:cacheprovider --ignore=gnm/prediction/fitter/visualization -q gnm/prediction
python tools/release.py dist/local-08 --python 3.12
python tools/check_release.py --dist dist/local-08
uv audit --locked
```

The two research suites use their full local dependencies. The interactive visualization directories are excluded. Local results were 2,441 Shape passes with 14 skips and 1,321 Perception passes. The package script builds twice and installs both formats. The locked advisory audit is expected to fail until a compatible fix is available. Do not waive it.

## Private replay

Set D to the original absolute evidence directory and K to the unpacked owner kit. These commands can run from a clean clone on the same Mac. The issuer directory must remain available. Do not copy private keys into a clone.

```sh
python -I -B "$K/audit_second_crossing.py" --repo "$PWD" | diff -u "$K/public-probe.json" -
python -I -B "$K/audit_branches.py"
cmp "$K/social_study.py" kinetiq/social/study.py
python -B -m tools.social_validate "$D"
python -I -B "$K/social_study.py" score studies/social-1/plan.json "$D/verified/results.json"
```

The validator reads the six history evenings for each block, checks the precommitted snapshot and validates the full event order against the external execution pin. It checks per-request markers, host-signed receipts, authoritative grants and stock. It separately derives gate admissions from motion, compares a second count from boarding events, resamples intact seeds and verifies sequential and transfer cases. It uses temporary output, makes no model calls and never alters a study slot. Compare its output with recount.json. The kit score is an arithmetic cross-check only.

## Implementation map

- The social memory module scopes evidence to a resident and a block. It uses a prior of mass three, 0.78 decay, a 12-day horizon and a minimum three direct observations for peer weighting. Corrections require the current record. Forgetting removes matching entries in a working copy. The original synthetic study records remain immutable.
- The policy builds a common bounded menu and estimates completion from actual approach, grip station and walking tick. The engine reduces one proposal per reservation. The session collects all choices before applying them. No model can write positions or authorize another participant.
- Vault and audit separate the operator from read-only reconstruction. Campaign freezes the prepared history and runs the exact empty ledger. The local observer exports only event kind, schema and second when all participants opt in.
- Existing ferry and crossing protocols keep their historical suffixes and original files. The Phase 08 suffixes refer to memory and amendments. The GNM reference and sibling projects remain read-only.

## Build record on the authorized host

The build used the existing Core, Storm, SpatialDB, Mutsea, Viewer and gateway interfaces. Native dependency paths follow the [prior guide](KINETIQ_PHASE_07_VERIFICATION.md). These were the one-time development commands. Never rebuild the pinned host or regenerate occupied worlds in place.

```sh
sh integrations/residency/build.sh dist/phase8/host
ctest --test-dir dist/phase8/host/core --output-on-failure
python -m tools.check_residency dist/phase8/host --gateway ../ai-gateway
python -m kinetiq.ferry.rig dist/phase8/host dist/phase8/assets
python -m tools.social_census
python -m tools.social_dev
python -m tools.social_faults
python -m tools.social_scale
python -m tools.bench_ferry dist/phase8/host/cohort
```

The experiment owner merged the immutable design before campaign.freeze, then merged plan.json and empty.json before campaign.campaign. Each primary slot ran once. Session interruption leaves a prefix for inspection. A missing model result cannot be turned into assent. Auxiliary runs used the learning and berth modules on separate roots. The original experiment cannot be launched again from this checkout. A new experiment needs a separate design, disjoint seeds, roots and issuer namespace.

## Review and controls

Open Review.html offline or launch Open Before You Let Go.command from the private directory. The latter starts a loopback-only host. Keep the terminal open until finished, then use Control C. A new trial uses a separate scratch edition. Stop requests cancellation at a safe boundary. The history and adjacent-release examples are precomputed model-free interventions. Switching arms compares a whole evening from the common snapshot. Swap pair changes the 3D view while the maps stay synchronized. Use the timeline or keyboard, open the transcript for event IDs, and select a grip or follow camera. The latest exit is an estimate. The final counts come from verified motion.

The following build paths need local licensed rig assets, existing Three.js files, the earlier loader, Node with Playwright, Chrome and ffmpeg. The film script expects the original study and a fresh destination. Playback itself requires none of the model or authority services.

```sh
python -m tools.social_review
python -m tools.social_studio build
node tools/social_screen.cjs
node tools/social_film.cjs
python -m tools.social_studio open
```

The private receipt records post-merge CI separately from local checks. Reruns of [older Shape](https://github.com/finalverse/kinetiq/actions/runs/52280016819) and [older Perception](https://github.com/finalverse/kinetiq/actions/runs/52280016879) ended with cancelled macOS matrix jobs. No passing hosted result can be inferred from an aggregate job or local test. Do not distribute the private media, assets, model, SQLite databases, receipts, launcher or access URLs.
