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

Studio HTML needs WebGL 2. It is independent of this optional Python renderer.
Mitsuba uses Homebrew LLVM on this machine. The installed PyRender 0.1.45 pins
PyOpenGL 3.1.0, which fails to marshal a texture argument under Python 3.12
on this Mac. Use the tested project-local overlay only for the legacy renderer.
Use pyglet 2.1.19, available in the render extra. From the checkout with an
active virtual environment, run once per new environment

```sh
uv pip install --target .venv/gl PyOpenGL==4.0.0
```

Before the rendering tests on macOS, run

```sh
unset PYOPENGL_PLATFORM
export PYTHONPATH="$PWD/.venv/gl${PYTHONPATH:+:$PYTHONPATH}"
export DRJIT_LIBLLVM_PATH="$(brew --prefix llvm)/lib/libLLVM.dylib"
export TF_NUM_INTRAOP_THREADS=2 TF_NUM_INTEROP_THREADS=1 OMP_NUM_THREADS=2
```

Run from the checkout or a clean working directory. Starting inside
site-packages can put the older pinned dependency ahead of the overlay.
A logged-in graphics session is needed for PyRender. Combining the TensorFlow,
JAX and renderer tests into one interpreter exposed native crashes in the
original build. Separate processes are the verified configuration. A supported
PyRender dependency resolution should replace the overlay before release.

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
tensorflow. Each invocation compares Head and Body neutral vertices against
the underlying NumPy model. This is a consistency check, not an accuracy study.

With Chrome and the Playwright Node module available, run
`node tools/check_site.cjs` to exercise desktop and mobile widths against
the staged pages. This checks renderer controls, research canvases and
Perception video readiness. Playwright is a test-only dependency.
