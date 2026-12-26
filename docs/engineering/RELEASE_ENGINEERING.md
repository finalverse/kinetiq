# Pre-release procedure

Use a fresh directory and the branch's exact commit. Confirm a clean tree
and record git rev-parse HEAD, platform, Python version and uv version.
The only package version is in pyproject.toml. The SDK exposes installed
metadata. The 0.2.0.dev0 milestone supersedes the unpublished 1.0.0.dev0
placeholder and is lower in package-manager order. Use a fresh environment.

## Build and inspect

On CPython 3.12 with uv 0.13.14 in PATH run

```sh
uv lock --check
uv sync --locked --all-extras --no-editable
uv pip check
python tools/release.py dist/candidate --python 3.12
# After the separate site staging in DEVELOPMENT.md
python tools/check_release.py --dist dist/candidate
(cd dist/candidate && shasum -a 256 -c SHA256SUMS)
uv audit --locked
```

Use a fresh output directory per attempt. On Windows use Get-FileHash with
SHA256. venv activation is optional for the build tool. The verification script
fixes SOURCE_DATE_EPOCH and PYTHONHASHSEED, normalizes sdist metadata,
uses the pinned setuptools backend, builds the wheel from the source archive
and repeats the process. A byte mismatch fails the run. It then installs
each package separately using hashed locked core dependencies, checks imports
and entry points outside the checkout and runs offline SDK contracts. The
test harness installs pytest separately. Two builds on the same host do not
establish cross-host reproducibility.

The generated dependencies.cdx.json is a CycloneDX inventory of the universal
lock with all extras. It includes conditional dependencies. It does not
inventory the OS, GPU driver, external model bytes, site media or the
build machine. The distribution check verifies package resources, all
original test modules, licenses and unexpected checkpoint formats. The
strict audit queries OSV for public dependency identifiers. Never submit
private materials. Review advisories, upgrade and re-lock affected packages,
and rerun the full checks. No advisory is waived here.

## Distribution boundaries

- PyPI is a potential channel for finalverse-kinetiq after namespace,
  ownership and API review. Avoid installing alongside google-gnm in a
  single environment. Keep downloaded model weights external.
- A reviewed GitHub release could carry wheel, sdist, checksums, SBOM,
  versioned contracts, attribution and test evidence. Authenticate provenance
  before trusting digests. Omit generated personal data and model caches.
- The [checkpoint manifest](../../kinetiq/checkpoints.json) pins the tested
  HTTP cache, including separate metadata and model files. Review source
  terms, new digest provenance and scientific drift before changing it.
  Do not silently refresh it or mirror models. Hosted media and Three.js
  carry separate archive checks and notices.

Require a green platform matrix, advisory resolution, rights review and
explicit approval before public release. The release tool never publishes,
tags, pushes or deploys. Keep the last reviewed distributions and environment
for rollback.
