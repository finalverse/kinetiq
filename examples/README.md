# Six local workflows

Use a fresh checkout and install from the repository root. The examples below
use a POSIX shell. For PowerShell use the [installation guide](../docs/INSTALLATION.md).
Choose new output names on each run. Public model downloads happen on the
first trusted SDK load. Agent sessions are offline.

```sh
python -m pip install ".[image,agent]"

# 1. Inspect a parametric Head
kinetiq inspect head --names
kinetiq run --preview head.html --output head.npz < examples/head.json

# 2. Pose a full Body preview and examine it from the side
kinetiq inspect body --names
kinetiq run --preview body.html --output body.glb < examples/body.json

# 3. Recover a camera-space head from the bundled synthetic image
python examples/portrait.py

# 4. Blend two identities, smile and turn the head
kinetiq run --output blended.glb --preview blended.html < examples/blend.json
python examples/studio.py studio.html

# 5. Build two meshes with NumPy and the Python SDK
python examples/shape.py

# 6. Launch a local MCP server, discover tools and run a validated workflow
python examples/agent.py agent-review
python examples/review.py portrait-review
```

Use the default HTTP cache for this sequence. Step 6 needs steps 3 and 4
to have populated the pinned checkpoint cache. To inspect the handoff, call
`kinetiq.assets.inspect_asset` with a trusted JSON receipt path. Do not
upload portraits, session receipts or derived geometry to public issues.
