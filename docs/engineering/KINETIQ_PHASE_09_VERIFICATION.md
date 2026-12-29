# Verifying The Promise at the Crossing

Use a locked development environment. No private assets are required for installed SDK contracts.

```sh
python -m pytest -q tests tools/test_form_art.py
python tools/release.py dist/check09 --python 3.12
python tools/check_release.py --dist dist/check09
uv audit --locked
```

The inventory command also needs the staged documentation site. Repeat installation for 3.13 in a fresh output. Run Shape and Perception with the exclusions in the [previous guide](KINETIQ_PHASE_08_VERIFICATION.md). For the independent native guest build use an authorized compatible Core checkout.

```sh
sh integrations/forms/build.sh "$CORE" dist/river-check
dist/river-check/River --check dist/river-check
dist/river-check/River --verify-resume dist/river-check/rehearsal.json
sh integrations/forms/compatibility.sh "$CORE" dist/river-check "$RIVER_SCENE"
```

The [design](../../studies/forms-1/design.json) pins the inputs. Only the issuing host has the private witnesses, warm books and originals. Use the absolute evidence directory for a read-only cold recount.

```sh
python -B -m tools.forms_verify "$PRIVATE_PHASE9"
python -I -B kinetiq/forms/study.py score studies/forms-1/plan.json "$PRIVATE_PHASE9/verified/results.json"
```

Do not call freeze or campaign on a populated ledger. The operator used one source freeze, one schedule freeze and one campaign. Only for new diagnostic editions use tools.forms_diagnostics, tools.forms_recovery and tools.forms_idea. The latter offers one bounded local style choice outside scoring. STOP in the creative directory discards the answer. Rehearse, undo or discard before confirming. Guest persistence is local to that browser and file origin.

On the original review host, tools.forms_studio assembles the private Review.html with verified Phase 08 and 09 frames, the pinned eight clothed bodies, local Three and GLTFLoader. Run tools/forms_browser.cjs with Playwright and Chrome in a disposable browser profile. Use tools/forms_film.cjs with FFmpeg and an empty film destination. The film is a 73-second silent 3D replay with time-compressed segments. The distribution contains source templates only.
