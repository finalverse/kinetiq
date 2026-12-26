# Developer guide

Start with [installation](INSTALLATION.md). For a development checkout use
`python -m pip install -e ".[all,dev,render]"`. Test with public synthetic
fixtures and an isolated cache. Keep model archives, photos and exported
previews out of commits. The first run needs network access.

## Tests and build

Run each group in a fresh Python process. These commands match the local
verification split. The SDK tests use no model downloads.

```sh
python -m pytest -q tests
python -m pytest -q gnm/prediction
python -m pytest -q gnm/shape --ignore=gnm/shape/visualization
python -m pytest -q gnm/shape/visualization/*mitsuba_test.py
python -m pytest -q gnm/shape/visualization/render_gnm_parity_test.py
python -m pytest -q gnm/shape/visualization \
  --ignore=gnm/shape/visualization/gnm_mitsuba_test.py \
  --ignore=gnm/shape/visualization/render_gnm_mitsuba_test.py \
  --ignore=gnm/shape/visualization/render_gnm_parity_test.py
uv build
```

Use the section below **before** renderer tests on a Mac. Inspect warnings,
subtests and skip reasons with pytest -ra. Run the built wheel in a fresh
environment from outside the checkout. Confirm both imports, run the example
scripts, and compare template results with native GNM before changing defaults.
The original lint job covers research code. New SDK tests run from an installed
wheel on Shape CI. Remote CI and Pages have separate permissions.

## Mac rendering

Use a logged-in display for PyRender. No GL overlay is needed. Unset old
PYTHONPATH overrides, install the render extra in a clean environment, and
make LLVM and FFmpeg available for the full suite. The FFmpeg executable
can also come from imageio-ffmpeg on a local test PATH.

```sh
unset PYOPENGL_PLATFORM
export DRJIT_LIBLLVM_PATH="$(brew --prefix llvm)/lib/libLLVM.dylib"
export TF_NUM_INTRAOP_THREADS=2 TF_NUM_INTEROP_THREADS=1 OMP_NUM_THREADS=2
python tools/check_raster.py
```

Use the [verified platform matrix](engineering/PLATFORM_COMPATIBILITY.md)
and [release procedure](engineering/RELEASE_ENGINEERING.md). Run native
framework groups separately to isolate third-party runtime interactions.

## Website

Open docs/index.html directly for Studio and the quick start. The three deep
research pages require the original media release. Download it to a temporary
directory, then stage a new local output directory. The script verifies the
SHA-256 digest before extraction and refuses to merge into an existing target.

```sh
gh release download website-assets --repo google/GNM \
  --pattern gnm-website-media.tar.gz --dir /tmp
npm pack --ignore-scripts --pack-destination /tmp three@0.134.0
python tools/site.py /tmp/gnm-website-media.tar.gz --three /tmp/three-0.134.0.tgz
python tools/check_release.py
python -m http.server 8090 --bind 127.0.0.1 --directory _site
```

Visit [the local preview](http://127.0.0.1:8090/). Double-clicking the staged
index also works. The site build checks the npm archive and original script hashes, then
stages Three.js, OrbitControls and their license for offline review. The staging
script keeps the Body texture usable under file URLs. Perception uses direct
file URLs locally and retains reference-counted streaming over HTTP.

The JavaScript copy in docs must match kinetiq/studio.js. Regenerate the
two-mesh preview with `python -m tools.preview_data` using reviewed v4 weights.
The Pages workflow is manual. Review third-party media before deployment.

## Notebook and backend verification

For local notebooks start `jupyter notebook` in the activated environment with
all extras installed. For Colab upload the reviewed checkout and install it
in a Python 3.12+ kernel first. The notebooks use the installed build so a
remote default branch cannot silently replace local code.

Run `python tools/verify_models.py numpy` and repeat with jax, pytorch and
tensorflow. Each invocation compares Head and Body neutral shapes, seeded nonzero batches and selected derivatives against
the underlying NumPy model. This is a consistency check, not an accuracy study.

With Chrome and the Playwright Node module available, run
`node tools/check_site.cjs` to exercise desktop and mobile widths against
the staged pages. This checks renderer controls, research canvases and
Perception video readiness. Playwright is a test-only dependency.

Run `python -m tools.study_data` from a reviewed checkout to regenerate
docs/atelier.html and docs/expressions.js. Check the site editor or a portable
export with `node tools/check_studio.cjs docs/atelier.html`. An optional second
argument names an existing output directory for screenshots, OBJ and project.

With a browser evidence folder, run `python tools/check_study.py FOLDER`
to compare every exported face and vertex against the full-precision SDK.
The 20 micrometre threshold applies only to that initial preset.
