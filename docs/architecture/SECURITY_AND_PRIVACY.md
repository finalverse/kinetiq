# Local data and operator responsibilities

Only process identifiable material with explicit permission covering intended
derivatives, retention and sharing. Use synthetic fixtures for development.
A functioning regressor establishes no rights to a likeness. Avoid impersonation,
identification and sensitive attribute inference.

| Boundary | Enforcement and residual responsibilities |
| --- | --- |
| Operator input | The MCP operator must explicitly grant one local portrait. The operator loader accepts one PNG or JPEG, at most 16 MiB and 12 megapixels. Grant only to trusted local clients. The direct CLI and research APIs assume the caller has already obtained consent. |
| Network | Normal SDK model discovery can download weights on first load. No portrait upload or telemetry is added. Agent inference uses pinned local files only. A host or remote model could still forward tool results. Review client logging and outbound access. |
| Checkpoints | Agent checks byte lengths and SHA-256 against the embedded manifest before native loading. The manifest pins observed local bytes. It is not an upstream signature. Use an operator-controlled read-only cache with no concurrent writers. Direct research loaders support custom files and do not enforce the agent manifest. |
| Tools | Strict schemas, bounded numeric ranges and a 16 KiB serialized argument check after parsing. There is no tool for code execution, arbitrary file reads, network fetch, credential access or model changes. Stdio parsing occurs before application validation. Isolate untrusted clients and apply OS-level memory, input and time limits. |
| Retention | The image, models, handles and job history live in process memory. Terminating the process ends the session. Memory erasure is not guaranteed. The new session directory requests mode 0700. Use a private parent ACL on Windows. Files and caches persist until the operator removes them. Disable session backups where required. |
| Exports | HTML includes geometry and executable viewer code. JSON projects reveal parameters. GLB, NPZ and OBJ may encode likeness. Store all as sensitive data. Receipts exclude raw images and absolute paths. Hard links require a suitable local filesystem. Treat incomplete pairs as uncommitted. Verify trusted receipts before importing. |

The lock audit flagged [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
in Pillow. No fixed version was returned by the scanner. The portrait loader
does not use ImageMath. Keep the audit finding visible until remediated and
retested. The development branch is unsuitable for unattended, untrusted
multi-tenant processing. Use private maintainer reporting for defects and
exclude biometric material from bug reports.

## Phase 03 boundaries

The portable Studio embeds display geometry and reviewed Three scripts.
It requires no server and its content policy blocks network connections.
Downloaded profiles, NPZ files, HTML and OBJ exports are private user data.
Use an operator-owned folder with restrictive permissions. For live review,
--ollama launches an ephemeral loopback HTTP server. The page uses a random
route. API calls require matching Host, Origin, a temporary session header,
JSON and at most 4,096 bytes. The listener exposes only the page and three
actions for proposals, motion evaluation and rehearsal. No open filesystem
route, cross-origin grant, prompt log or arbitrary inference address is
provided. Treat the full temporary URL as sensitive. Close the server and
clear local history and downloads when finished. Browser extensions and
other processes under the same account are within the trust boundary.

Only synthetic design requests belong in the live planner. The local HTTP
client addresses 127.0.0.1 port 11434 directly, caps responses at 64 KiB
and does not auto-install models. Check the local service's logging and
network policy separately. The SDK remote callback requires explicit opt-in
and a trusted adapter. The entire entered text would be disclosed. Neither
Studio nor MCP offers this remote callback.

Use the rehearsal checkpoint, file hashes and existing session job events
for review. A local digest cannot authenticate a malicious issuer. Retain
the minimal aggregate measurements, remove the generated directory and
browser copies when no longer needed, and review backups separately. No
encryption at rest, cross-user access controls, secure erasure or OS sandbox
is provided by this developer preview.
