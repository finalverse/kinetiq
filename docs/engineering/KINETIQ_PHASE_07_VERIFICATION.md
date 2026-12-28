# Replaying The Second Crossing

Use the project environment on the issuing Mac. Keep the private files,
pinned source, external issuer witnesses and the previous [Last Ferry
environment](KINETIQ_PHASE_06_VERIFICATION.md) intact. The source checkout
contains the study design, tests and empty ledger. Private worlds and model
assets are intentionally absent. Set KIT to the local Phase 07 companion folder.

## Read-only audit of the delivered worlds

Run at the checkout root. Each verification writes to a new directory.
The old verifier also needs the original Last Ferry witnesses.

```sh
umask 077
source .venv/bin/activate
uv lock --check
python -m pytest -q tests
python -I -B "$KIT/audit_last_ferry.py" --repo "$PWD"
python -I -B "$KIT/audit_branches.py"
out=dist/phase7
review=$(mktemp -d "$out/review.XXXXXX")
python -m tools.verify_ferry --root dist/phase6 --output "$review/history"
cmp "$review/history/reconstructed.json" dist/phase6/primary/results.json
python - "$review" <<'PY'
from pathlib import Path
import sys
from kinetiq.crossing.trial import HOME, inputs, study
from kinetiq.crossing.verify import verify
from kinetiq.crossing.transfer import ROOT, Journey, plan, verify_roundtrip
from tools.crossing_review import analyze
target=Path(sys.argv[1])/"check"
verify(HOME,target)
assert study.read(target/"score.json")==study.read(HOME/"primary/score.json")
print(analyze(target)["metrics"])
rig=inputs()[0]["rig"]
rows=plan(rig)
assert study.read(ROOT/"schedule.json")==rows
for i,spec in enumerate(rows,1):
    j=Journey(ROOT/str(i),readonly=True)
    try:
        assert verify_roundtrip(j,spec,rig)==study.read(ROOT/str(i)/"movie.json")
    finally:
        j.close()
PY
python -I -B "$KIT/crossing_study.py" score studies/crossing-1/plan.json "$review/check/verified.json"
```

Compare parsed scores, including all seed contrasts. Report an evidence
gap as incomplete. The verifier rebuilds observations, movement, queue,
contact, route benefit, stock and consent from witnessed trials. It does
not infer the model's private reasoning or independently attest inference
hardware. Trusted local records identify the responding provider.

## Private review

Open `dist/phase7/Second Crossing.html` offline. Follow starts on A's
last unlit departure. Rewind compares unscored alternatives. Cross uses
the recorded Inlet movement and illustrative home portraits. Challenge
opens the paired schedule, including ties. The legacy link opens the
adjacent Phase 06 review. The 70-second MP4 uses the recorded first cohort.

`python -m tools.crossing_studio open` revalidates both studies before
starting a temporary loopback service. Rewind a selected resident at 1,
36 or 76 s. The change is applied only to a copy. The common controller
recomputes future actions. New private trial uses a fresh issuer namespace
and can request local inference for H. Stop cancels between bounded calls.
Control-C stops the worker and server. Exported HTML has no session key.
Use `build` in place of `open` to regenerate the launcher and offline file.
The film recorder `node tools/crossing_film.cjs` requires Chrome,
Playwright, ffmpeg and the authenticated original analysis and review.

## Reproduction history

These are the recorded steps for a fresh, empty study edition only.
Keep old slots immutable. A future evaluation requires new pins and seeds.
Use the [native prerequisites](../architecture/FINALVERSE_CIVILIZATION_INTEGRATION.md),
Three r134 and GLTFLoader from the previous Studio. The local Fabric route
must have the exact model digest in the design. No sibling writes.

1. Build via `sh integrations/residency/build.sh dist/phase7/host`.
   Run `python -m kinetiq.ferry.rig dist/phase7/host dist/phase7/assets`
   to capture the calibration JSON. Check the host and rig against the design.
   Run `python -m tools.check_residency dist/phase7/host --gateway ../ai-gateway`
   and `python -m tools.bench_ferry dist/phase7/host/cohort`.
2. Use `python -m kinetiq.crossing.history` and `python -m tools.crossing_dev`
   for the historical census and unscored live probes. Freeze the exact
   design and controller sources before calling `trial.schedule()` once.
   Review and commit the public empty plan before any scored call.
3. The original runner was `python -u -c 'from kinetiq.crossing.trial import campaign; campaign()'`.
   It creates the primary directory exclusively. A STOP file in that directory
   interrupts collection. Keep all failures. The independent verifier requires
   a complete cohort for a complete verdict. The kit scorer handles bounds.
4. Run `python -m kinetiq.crossing.transfer`, `python -m tools.crossing_exits`
   and `python -m tools.crossing_scale` in separate new diagnostic directories
   under the private output root. The transfer runner exclusively records
   its schedule before any trip. The fault runner intentionally exits its
   child processes. Never reuse occupied slots.
5. After verification to `dist/phase7/verified`, run
   `python -m tools.crossing_review` then `python -m tools.crossing_studio build`.
   The analysis and attempted branches have no world authority.
   Use `python tools/release.py NEW_OUTPUT` for two local builds and
   installed tests. Run `uv audit --locked` independently.
