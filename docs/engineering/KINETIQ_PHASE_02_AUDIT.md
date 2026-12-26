# KINETIQ 0.2 baseline audit

Clean feat/finalverse-kinetiq-rebrand at 44650ab. The only remote was
origin at https://github.com/finalverse/kinetiq.git. No tags. Reviewed
69a73d4 and seven descendants in order, a85c2eb audit, e7c6445 identity,
c7f0c11 SDK and raster, d70bb5a site, fdf16a0 verification, bebb32d
documentation and 44650ab offline staging. Development continues on a new
feat/kinetiq-phase-02 branch. No changes to the reference clone.

## Independent checks before edits

On macOS 27.3 arm64 with the existing 3.12 environment, project-local GL
overlay and LLVM settings in DEVELOPMENT.md, reproduced these checks.

| Command | Observed |
| --- | --- |
| uv pip check | 179 installed packages compatible, overlay outside this resolution |
| python -m pytest tests -q | 28 passed |
| python tools/check_release.py | 308 local targets, 12 brand pairs, one existing wheel |
| python tools/verify_models.py numpy | v4 Head 17821, Body 37105, max neutral error 0 m |
| python -m pytest -q gnm/shape/visualization/render_gnm_parity_test.py | 6 passed plus 12 nested cases |
| node tools/check_site.cjs | All five staged product and research pages at 390 and 1440 px offline |

The 127 research test modules are present. The earlier aggregate is historical.
The unchanged LICENSE includes Apache and adapted tongue notices. Preserve
the original namespace, citations, marks, notices and separate media handling
in [attribution](../ATTRIBUTION.md). No redistribution clearance implied.

## Findings and sequence

1. Nine workflows include Python 3.12/3.13 platform matrices but omit Shape
   visualization. The reusable gate excludes its sibling SDK result. Pages
   is manual. Exercise CPU Linux locally, separate graphics processes and
   compare nonzero batches, devices, derivatives and exports before new features.
2. The default environment installs TensorFlow and Notebook even for a
   NumPy head. PyRender's hard pin requires investigation. No build lock,
   reproducibility check, SBOM or package vulnerability gate. Test isolated
   installed distributions. Align the unpublished version with the requested 0.2.
3. Recipes constrain coefficients but cannot express a motion track. Studio
   blends display vertices and has no reproducible editing session. Distinguish
   interpolating parameters from interpolating meshes. Retain Body preview.
4. The existing discovery document lacks per-operation contracts, resource
   budgets, checkpoint verification, consent gates and job state. Implement
   local tools with host-owned I/O, provenance and no world mutation. Finish
   with runnable examples, failure tests, a browser review and measured limits.
