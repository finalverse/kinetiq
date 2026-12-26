# Install Finalverse KINETIQ

Use a fresh virtual environment in this checkout. The distribution contains
both the KINETIQ SDK and the original research namespace. Keep any existing
google-gnm environment separate. This is a local development build.
After review, the intended source remote is https://github.com/finalverse/kinetiq.

### macOS and Linux

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
kinetiq capabilities
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install .
kinetiq capabilities
Get-Content -Raw examples/head.json | kinetiq run --preview head.html
```

### Choose your components

| Install target | Includes |
| --- | --- |
| `.` | SDK, NumPy, mesh export and WebGL 2 Studio |
| `.[tensorflow]` or `.[notebooks]` | TensorFlow Shape and OpenXR mapper, or Jupyter widgets |
| `.[agent]` | Local stdio MCP tools. Add image for portraits |
| `.[image]` | Single-portrait GLR/GMR with headless OpenCV and LiteRT |
| `.[jax]` or `.[pytorch]` | Native JAX or PyTorch Shape |
| `.[perception]` | Alias of predict, including LiteRT GLR/GMR and JAX fitting |
| `.[predict-all]` | Prediction and Mitsuba visualization |
| `.[shape-all]` | Four Shape frameworks and Mitsuba |
| `.[all,dev]` | Combined research packages, tests and download helpers |
| `.[render]` | Optional research PyRender frontend. See the [Mac setup](DEVELOPMENT.md) |

Use `python -m pip install ".[image]"` for a portrait. Unquoted brackets
can trigger shell globbing. For editable development add `-e`. Studio exports
do not require a display server or PyRender. See the
[advanced renderer and video prerequisites](../gnm/prediction/README.md)
for LLVM and FFmpeg.

### Checkpoint policy

`kinetiq capabilities` works offline. `kinetiq inspect head` fetches the v4
model on first use through the original Google Hugging Face endpoint. The
Body preview and OpenXR Head are separate downloads. Allow several GB for
the GMR model and a separate copy per source. For Kaggle install kagglehub
and pass `kinetiq --source kaggle inspect body`. Kaggle manages its own storage.
The huggingface source can use huggingface-hub. No access tokens are required
by KINETIQ itself.

HTTP defaults under the home directory are `.cache/gnm/models` for Shape and
`.cache/gnm/prediction` for Perception. XDG_CACHE_HOME relocates the cache.
Set GNM_CACHE_DIR to a common root to keep Shape there and Perception under
its prediction subdirectory. GNM_PREDICTION_CACHE_DIR overrides that subdirectory
for legacy loaders. The SDK's explicit cache_dir or global CLI --cache-dir
takes priority over environment defaults. Never commit the cache.

After a failed download check quota, internet access, source terms and file
integrity. Preserve good weights. For manual, trusted files see the
[Shape custom loader](../gnm/shape/README.md) and
[local prediction directory format](../gnm/prediction/README.md).
Pin your own artifact digests for offline reproduction. HTTP upstream
locations may change. Avoid accepting file paths or credentials from a model.

The [agent](architecture/MCP_INTEGRATION.md) reads a separate explicit cache
layout and verifies the [pinned manifest](../kinetiq/checkpoints.json).
Review [platform limitations](engineering/PLATFORM_COMPATIBILITY.md) before
deploying. Use one OpenCV provider per environment. This fork uses headless
OpenCV for numerical workloads and the browser for interactive viewing.
