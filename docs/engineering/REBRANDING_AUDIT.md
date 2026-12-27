# Engineering audit · Finalverse KINETIQ

## Starting point

Both local clones were clean on main at 69a73d4. The working target is
[finalverse/kinetiq](https://github.com/finalverse/kinetiq). The reference clone
[finalverse/GNM](https://github.com/finalverse/GNM) stays untouched. Both use
their original HTTPS origins. There were 277 commits, one local branch, no local
tags and no releases listed on either fork. The tip split the Head and Body
guides after the v4 Body preview was exposed. This work branches from that tip.

## Inventory and boundaries

- 392 tracked files include 309 Python files, 127 Python test modules, four
  notebooks, six runnable prediction examples, three model cards and nine Actions workflows.
- The google-gnm 3.0.0 setuptools distribution discovers the gnm namespace.
  Its base installs TensorFlow, NumPy, notebook and geometry tooling. Recursive
  extras refer back to its own distribution name. Installing two distributions
  with this namespace could leave a mixed or partially uninstalled package.
- gnm.shape shares GNMBase, array operations, loaders, pose and deformation
  logic across NumPy, TensorFlow, JAX and PyTorch. Head and Body have different
  rotation frames. OpenXR conversion and the semantic sampler have separate
  contracts. Preserve model IDs, imports, file keys and cache layout.
- gnm.prediction combines LiteRT GLR landmarks, GMR regression, detection,
  camera transforms, temporal tracking and a JAX fitter. Retain the six single
  image and video workflows and synthetic media provenance. GLR confidence
  estimates do not establish reconstruction quality for all populations.
- Jupyter, Mitsuba and PyRender coexist with three static browser research
  pages that use JavaScript, media and Three.js. The original Pages job expects
  a missing local release. Upstream google/GNM has website-assets and
  openxr-avatars-v1. Never redirect upstream asset IDs to an empty fork.
- Shape and Perception resolve external artifacts from Hugging Face over
  HTTP, the Hub SDK or Kaggle. Keep caches external. The base checkout
  contains anatomical groups, semantic sampling data, textures and sample media.
- Preserve the Google notices, original paper and author list, Apache text
  and the Salvador Medina MIT component notice. Keep model cards as research
  records. The [Head report](https://arxiv.org/abs/2607.23687), Head limitations
  and Body preview caveats constrain product claims. There is no released
  full-body image fitter here.

## Migration and verification plan

1. Archive the baseline outside the checkout, install all extras on Python
   3.12 and run the original suite. Record missing PyRender and OSMesa separately
   from numerical tests. Existing macOS CI excludes rendering directories.
2. Move distribution and product surfaces together. Introduce a small typed
   kinetiq interface over the same gnm classes. Use a clean environment per
   distribution. Check wheel contents and original import paths.
3. Reuse scientific asset contracts. Make the landing page independent of
   release media. Stage and verify the complete research site separately.
4. Exercise real downloads, forward passes, reconstruction, local inspection,
   CLI envelopes, numerical parity, docs and responsive layouts. Repeat the
   original suite with matching dependencies. No release, deployment or remote
   changes are part of this migration.
