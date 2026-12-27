# Last Ferry verification

From the checkout, activate the provisioned environment. Use the environment variables in [the native deployment guide](../architecture/FINALVERSE_CIVILIZATION_INTEGRATION.md) and a separate ignored output directory.

```sh
umask 077
mkdir -p dist/phase6
uv lock --check
python -m pytest -q tests
sh integrations/residency/build.sh dist/phase6/host
python -m tools.check_residency dist/phase5/host
python -m tools.check_residency dist/phase6/host --gateway ../ai-gateway
python -m tools.bench_ferry dist/phase6/host/cohort
```

## Boundaries

```mermaid
flowchart LR
  Actor -->|local menu| Planner
  Planner -->|one scoped action| Host
  Host -->|check| Access
  Host -->|verified pair| Stock
  Host -->|atomic attached transaction| Vault
  Vault -->|signed events| Review
  Host -->|same transaction| Witness
  Host -->|minute projection| Core
```

Core f259980 supplies Civilization OS roster resolution, native clock and individual presence. ANIMA steps each minute. SOULS receives bounded offline observations on submitted frames up to 64 residents. Above that limit the bridge explicitly runs without SOULS. The v2 FVP is a bounded local transport with a complete roster. It grants no WorldLine authority. Coordinates are projected from the host simulator. No shared MutSea changes. Commons and the inspected GENESIS II trial at 4c46a73 use a fixed River cast and mandate. They cannot issue permissions for the new roster.

The two Ed25519 signers are disposable local test issuers. The operator protects the independent root, witness, trusted reducer and clock. Signatures protect the ledger against vault tampering, not a hostile process with the same OS privileges. Keep the native host and both SQLite databases on a reliable local volume with rollback journals. A transaction updates the witness, actor entries, receipts and effect record together. A stale writer must reopen and reconcile. A new process gets no old session grants. A missing witness blocks authenticated replay and writes. Previously exported visual traces can still be inspected as untrusted copies.

The scale probe sends one full native population through 128 minutes, scheduling one bounded task per minute under contention. RSS is the macOS high water mark in bytes. It excludes graphics and LLM work. Reopen time includes signature checks. A service gap of N minutes at saturation is expected. This is not a throughput estimate for N live inference streams.

## Review an existing run without new decisions

Run from the repository root on the issuing Mac. Preserve the original host executable. Build a second host in a new directory for development. Keep the local witness alongside its private keys outside the checkout. The read-only verifier requires the public pin and witness, and never loads signing keys.

```sh
umask 077
source .venv/bin/activate
out=dist/phase6
check=$(mktemp -d "$out/review.XXXXXX")
python -m tools.verify_ferry --root "$out" --output "$check/derived"
python -B "$KIT/ferry_study.py" score studies/last-ferry-1/protocol.json "$check/derived/reconstructed.json"
cmp "$check/derived/reconstructed.json" "$out/primary/results.json"
open "$out/Last Ferry.html"
open "$out/Last Ferry.mp4"
```

Set KIT to the supplied Phase 06 kit folder. The runner uses the kit scorer. The verifier additionally authenticates signatures, external progress, journals, actor choices, receipts, snapshots and native projection counts. It reruns the reducer without the provider, checks position and timestamp eligibility independently and repeats the same path query without visibility gain. The external companion checks the summary. A missing slot blocks certification. The raw summary retains the kit's missing-data bounds. Keep random leases and wall time as authenticated provenance outside the semantic state comparison.

## Private Studio

Double-click `dist/phase6/Open Last Ferry.command` or run `python -m tools.ferry_studio open`. This transient loopback session can start a new isolated trial from the selected opening layout. Only AI trials consult the local gateway. The stop button cancels between bounded calls and leaves the incomplete trial outside the cohort. Control-C closes the worker and server. The HTML alone is offline. The synchronized plot, switch planner button, follow camera, orbit, scrub and event jumps inspect recorded frames. They have no write capabilities.

In this checkout, the reviewed Three r134 files are under `_site/vendor/three` and the checked GLTFLoader is in `dist/phase5/vendor`. Build the private HTML after verification with `python -m tools.ferry_studio build`. The eight clothed GLBs and portable OBJ must match the evaluation assets. The optional film recorder uses Playwright with Chrome and ffmpeg. Run `node tools/ferry_film.cjs` with a new output location for the movie. Its captions are specific to the authenticated first campaign.

## Reproduction on a new development edition

1. Build the host in a fresh ignored directory. Run `python -m kinetiq.ferry.rig HOST ASSETS > rig.json` there using the local model cache. Keep all generated files private.
2. The original schedule, calibration, host digest and eight source hashes live in `studies/last-ferry-1`. Validate the pins with `kinetiq.ferry.run.load`. Use `python -m tools.ferry_study freeze --plan NEW_PLAN --root NEW_ROOT --rig RIG` for a development copy. A new campaign needs fresh evaluation seeds before drawing any further inference.
3. The evaluated command was `python -u -m tools.ferry_study run`. A pre-existing primary directory blocks a repeat. The run can be stopped by creating a STOP marker inside that directory. Never remove a failed slot to run it again.
4. The original verification output was `dist/phase6/verified`. Run `python -m tools.ferry_diagnostics` and `python -m tools.ferry_week` only in a fresh diagnostic edition. The second uses the local gateway. The primary report, extended sweep, crash matrix, service log, scale results and delivery evidence are respectively `primary/summary.json`, `check-sweep/census.json`, `diagnostics.json`, `week.json`, `scale.json` and `delivery.json` under the private root.
