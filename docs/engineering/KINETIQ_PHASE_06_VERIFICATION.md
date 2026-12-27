# Last Ferry verification

From the checkout, activate the provisioned environment. Use the environment variables in [the native deployment guide](../architecture/FINALVERSE_CIVILIZATION_INTEGRATION.md) and a separate ignored output directory.

```sh
umask 077
mkdir -p dist/phase6
uv lock --check
python -m pytest -q tests
sh integrations/residency/build.sh dist/phase6/host
python -m tools.check_residency dist/phase5/host
python -m tools.check_residency dist/phase6/host --gateway ../ai-gateway
python -m tools.bench_ferry dist/phase6/host/cohort
```

## Boundaries

```mermaid
flowchart LR
  Actor -->|local menu| Planner
  Planner -->|one scoped action| Host
  Host -->|check| Access
  Host -->|verified pair| Stock
  Host -->|atomic attached transaction| Vault
  Vault -->|signed events| Review
  Host -->|same transaction| Witness
  Host -->|minute projection| Core
```

Core f259980 supplies Civilization OS roster resolution, native clock and individual presence. ANIMA steps each minute. SOULS receives bounded offline observations on submitted frames up to 64 residents. Above that limit the bridge explicitly runs without SOULS. The v2 FVP is a bounded local transport with a complete roster. It grants no WorldLine authority. Coordinates are projected from the host simulator. No shared MutSea changes. Commons and the inspected GENESIS II trial at 4c46a73 use a fixed River cast and mandate. They cannot issue permissions for the new roster.

The two Ed25519 signers are disposable local test issuers. The operator protects the independent root, witness, trusted reducer and clock. Signatures protect the ledger against vault tampering, not a hostile process with the same OS privileges. Keep the native host and both SQLite databases on a reliable local volume with rollback journals. A transaction updates the witness, actor entries, receipts and effect record together. A stale writer must reopen and reconcile. A new process gets no old session grants. A missing witness blocks authenticated replay and writes. Previously exported visual traces can still be inspected as untrusted copies.

The scale probe sends one full native population through 128 minutes, scheduling one bounded task per minute under contention. RSS is the macOS high water mark in bytes. It excludes graphics and LLM work. Reopen time includes signature checks. A service gap of N minutes at saturation is expected. This is not a throughput estimate for N live inference streams.
