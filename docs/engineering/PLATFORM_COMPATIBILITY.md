# Platform verification

This is a development matrix. Only the listed runtime combinations have local
evidence. The package requires CPython 3.12 or later. CI targets 3.12 and 3.13.
Subtest counts are excluded from suite totals.

| Environment | Executed | Limits |
| --- | --- | --- |
| macOS 27.3 arm64, Python 3.12.16 | Research groups, SDK, four CPU frameworks, PyRender, Mitsuba, GLR/GMR, independent clean sdist and wheel installs, offline Chrome | One machine and OS version. No Intel or minimum-version certification |
| Same Mac, Python 3.13.18 | Installed wheel, image and agent extras, 59 SDK tests, CLI, real MCP client, synthetic portrait and portable Studio | No full 3.13 research run |
| Ubuntu 24.04.4 ARM64, Python 3.12.3 | Fresh core, installed final wheel, 59 SDK tests, NumPy probes, CLI, GLB, body preview, site build, agent, LiteRT regression and CPU EGL raster | Scope split across two VMs. Large inference exited 137 in 2 GiB, completed in 9 GiB. No Linux-wide scientific suite |
| Windows x86-64, Python 3.12 and 3.13 | Binary-only dependency resolution from Mac for all + dev, 190 packages each | No native runner available locally. Optional PyRender, Windows ACLs, filesystem behavior, model imports and execution remain unverified |
| CUDA, Apple GPU compute, other Linux CPUs | No device parity study | Never infer GPU equivalence from CPU probes or driver registration |

## Graphics decision

Reproduced the macOS failure at glGenTextures with the stock PyRender 0.1.45
pin. PyOpenGL 3.1.0 registered a lazy handler for builtins.CArgObject but
Python's byref object reported _ctypes.CArgObject. The adapter probes for a
handler, then registers PyOpenGL's own CtypesParameterHandler only when
missing on that version. The graphics driver and Shape geometry were
unchanged. No PYTHONPATH overlay, framework swap or Metal rewrite is needed
for the measured Mac. Run on a logged-in display. Existing explicit platform
selection takes precedence. Use [developer setup](../DEVELOPMENT.md) for
FFmpeg and LLVM. Single-process mixed native runtimes remain unsupported.

On Linux without DISPLAY, use Mesa EGL and headless pyglet. The pinned
PyOpenGL lacks OSMesaCreateContextAttribs. An initial X11 import on the bare
VM also lacked XRender. The adapter now selects EGL, surfaceless and pyglet
headless defaults there. On Ubuntu install libegl1, libgl1-mesa-dri,
libegl-mesa0, libgl1 and libglu1-mesa. Run `python tools/check_raster.py`.
The 320 × 320 × 3 CPU smoke image had standard deviation 0.3010. This
checks for a finite nonuniform image. It is a separate test from Mac parity.

On Windows use a short checkout and cache path, individual virtual
environments, and a private NTFS directory for paired hard-link exports.
Install the render extra separately with a native OpenGL driver and desktop.
No forced OSMesa default. The CLI reads image bytes through pathlib for
Unicode paths. Validate native loading, exports and viewport behavior on a
real runner before claiming support. Reproduce dependency selection with

```sh
uv pip compile pyproject.toml --extra all --extra dev --only-binary :all: \
  --python-platform x86_64-pc-windows-msvc --python-version 3.13
```

## CI scope

The six research callers use the [shared matrix](../../.github/workflows/reusable-test.yml).
Each Shape job now includes installed SDK contracts. Linux 3.12 adds four
real-model CPU runs. The [distribution job](../../.github/workflows/distribution.yml)
covers build, installation, website and audit, with costly EGL and portrait
checks on scheduled or manual runs. Shape visualization and Prediction
fitter visualization remain outside the original hosted research groups.
No remote jobs have been started for this branch. Hosted availability,
resource limits, upstream downloads and native library behavior require a
real run. The audit gate currently has an unresolved advisory.
