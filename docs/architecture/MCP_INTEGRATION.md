# Local MCP integration

Install `python -m pip install ".[agent,image]"` in a fresh environment.
Use the [official MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
with its locked v1 stdio transport. No TCP endpoint is created.

1. As operator, populate the default HTTP cache with `kinetiq inspect head`,
   `kinetiq inspect openxr_head`, `kinetiq inspect body` and, for portrait
   access, `python examples/portrait.py` in a fresh output location with the
   correct path to the example. Review the [manifest](../../kinetiq/checkpoints.json).
2. Run `python examples/agent.py agent-review` from the repo. It starts an
   actual child process, initializes, lists tools, tests path rejection and
   submits the OpenXR project. Check the local HTML, GLB and their receipts.
3. Configure a trusted host with the installed executable and operator-selected
   **new** output directory. Every restart needs a fresh directory. Example for
   clients supporting a local command configuration follows.

```json
{
  "mcpServers": {
    "kinetiq": {
      "command": "/absolute/path/to/.venv/bin/kinetiq-mcp",
      "args": ["--output", "/absolute/private/path/session-001"]
    }
  }
}
```

Use the Scripts executable on Windows. The default cache is ~/.cache/gnm.
The optional --cache argument selects a root containing models/v4_0 and
prediction/v4_0. Agent loaders ignore remote source options and never
bootstrap missing weights. Mount the cache read-only. The operator may
supply --portrait with one authorized local file and --consent for analysis,
reconstruction and local geometry exports. Omit both for shape-only sessions.

The client can call models with {}, then inspect with
`{"variant":"openxr_head"}`. Send the contents of [blend.json](../../examples/blend.json)
directly to generate. Pass the returned handle as the mesh field of validate
and visualize, or combine it with format glb, obj or npz for export. The
server returns a relative filename and digest. Only the host resolves it.
See [execution semantics](AGENTIC_ARCHITECTURE.md) and
[privacy boundaries](SECURITY_AND_PRIVACY.md).
