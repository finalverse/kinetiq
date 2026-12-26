# Finalverse KINETIQ · Engineering delivery

**Development build 1.0.0.dev0** on feat/finalverse-kinetiq-rebrand.
The starting point was google-gnm 3.0.0 at 69a73d4. The
[original audit](REBRANDING_AUDIT.md) and [implementation log](IMPLEMENTATION_PROGRESS.md)
record the migration. Main, both origins, existing history and the reference
checkout remain intact. No remote push, release or deployment was performed.

## Delivered

- **Identity.** Human Intelligence, in Motion. Twelve [vector and raster
  pairs](../../assets/brand), including motion mark, wordmarks, avatars,
  app icon and covers. [Usage and palette](../brand/BRAND_GUIDELINES.md).
- **Foundation.** pyproject.toml now builds finalverse-kinetiq and the kinetiq
  entry point. The original gnm namespace still owns the mathematics, models
  and fitting. Shape supports typed native loading. Perception caches LiteRT
  sessions. Mesh carries model or camera coordinates.
- **Interfaces.** The [SDK](../SDK.md) provides validated coefficient recipes,
  discovery, geometry inspection, single-portrait inference and new-file-only
  exports. [Examples](../../examples) and [contract tests](../../tests) ship
  in the checkout. Studio provides local WebGL inspection and two-shape blending.
- **Experience.** Replaced the product homepage with an interactive Head
  study. Updated research subpages, examples, component guides, installation
  links, four notebooks, workflow names and media handling. Pages now uses a
  manual workflow. The previous fork lacked its expected media release.
- **Documentation.** See the [developer guide](../DEVELOPMENT.md),
  [migration](../MIGRATION.md), [attribution](../ATTRIBUTION.md),
  [integration boundaries](../architecture/FINALVERSE_INTEGRATION.md)
  and [roadmap](../ROADMAP.md). See the Git diff from 69a73d4 for the file inventory.

## Verification on Apple Silicon, Python 3.12.16

The baseline ran from a git archive and an isolated installation. The
post-change research runs used the rebuilt wheel from outside the checkout.
The table separates tests from nested subtests. The underlying tests and
assertions were preserved.

| Suite | Baseline | KINETIQ |
| --- | --- | --- |
| Shape excluding visualization | 2,441 passed, 14 skipped | 2,441 passed, 14 skipped, 294 subtests passed |
| Perception including visualizers | 1,540 passed | 1,540 passed, 45 subtests passed |
| Shape Mitsuba files | 75 passed | 75 passed, 23 subtests passed |
| Shape remaining visualization including parity | 152 passed, 66 failures reported | 174 passed and 78 subtests passed, plus 6 parity tests and 12 subtests passed |
| KINETIQ contracts | Absent | 28 passed in checkout and installed wheel |

Final groups total **4,264 passed and 14 skipped**. No subtest is counted
again in this total. The environment included NumPy 2.5.5, TensorFlow 2.22.1,
JAX 0.12.2, PyTorch 2.16.0, LiteRT 2.5.0 and Mitsuba 3.10.0. Warnings
included dtype conversion, deprecations and edge-case numerical inputs.

### Failed runs and recoveries

1. The baseline all/dev install lacked PyRender. Adding PyRender exposed a
   missing OSMesa library. Forcing the Darwin platform allowed collection but
   the offscreen renderer rejected it. The original combined process also
   crashed in a TensorFlow test and later in a combined Shape/Mitsuba run.
   Reruns in separate processes isolated the failures. A single-process run
   remains unverified.
2. The Mac adapter honors explicit platforms and otherwise leaves the native
   context available. The PyPI shader API and the implicit Retina resize needed
   adjustment. Some earlier experiments failed the 99% pixel parity threshold.
   The final version keeps the original tests, model computations and Mitsuba
   sampling. The default PyRender dependency pin still fails on this Mac.
   The verified [overlay](../DEVELOPMENT.md#mac-rendering) uses PyOpenGL 4.0.0
   and pyglet 2.1.19. Running from the site-packages directory can shadow it.
3. A direct archive transfer timed out. A resumed transfer in verified ranges
   matched the published SHA-256. One repeated GMR download stopped partway.
   A previously completed model was reused from cache. The HTTP and Kaggle
   loaders independently loaded Head, Body, GLR Edge and GMR Large.
4. A local browser run exposed blocked file fetches. The local media paths
   were corrected. Intermittent CDN failures on a later run prompted local
   staging of the exact Three.js scripts and license. A camera-space portrait initially appeared inverted.
   Corrected display orientation was visually checked and covered by a test.

### Additional checks

- Head and Body neutral vertices matched the original NumPy evaluation across
  the four backends, maximum absolute difference zero for these two inputs.
  v4 dimensions were 17,821 vertices and 35,324 faces for Head, 37,105 and
  74,000 for Body. OpenXR Head loaded with 68 expression channels.
- The bundled synthetic image produced 729 pixel landmarks and a 17,821-vertex
  regressed mesh. Ran both new examples, custom recipe, inspection and exports.
  Checked OBJ and GLB reload, NPZ data and no-clobber handling.
- Built wheel and source archive. Wheel inventory included all 127 original
  test modules, both namespaces, correct license, inspector and recipe schema.
  No new checkpoint was packaged.
- Chrome exercised eight local pages at widths 390 and 1440, including the
  three original research pages and three generated previews. No horizontal
  document overflow or recorded request failures after fixes. Checked actual
  canvas changes for surface, topology, points, blend and reset. Inspected
  renders visually. The release site was built locally with the original archive.
- Local Pylint on production research code and tests, workflow syntax with
  actionlint, notebook source compilation and local link checks. No remote
  jobs were launched. Browser and command-line checks do not establish
  accessibility certification, scientific accuracy or real-time performance.

## Open items and next candidate

Only the local Mac configuration was exercised. Linux, Windows, Python 3.13,
CUDA hardware, exhaustive external links and remote Actions are unverified.
Notebook cells were syntax-checked, not executed end to end. The product
portions remain a development preview. Body lacks trained pose correctives.
Full-body reconstruction, live resident integration and MCP are future work.

Before a public release candidate, verify naming and package availability,
review asset redistribution, replace the optional Mac dependency workaround,
run the remote platform matrix and repeat native visual checks. The next
candidate should stabilize the small public API and checkpoint manifests
before adding generative capabilities.

## Local review artifacts

The ignored _site directory holds the staged site with the original licensed
media separate from version control. Locally generated camera.html, blend.html
and body.html are standalone Studio examples. The dist directory holds the
wheel, source distribution and a verification directory with logs and neutral
mesh comparisons. The release check examined 308 local targets, all 12 brand
pairs and the wheel. These local outputs are outside the commits.
