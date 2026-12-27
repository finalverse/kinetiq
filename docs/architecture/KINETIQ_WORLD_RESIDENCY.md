# World residency v1

`Harbor.create` exclusively creates an operator-private SQLite file. Each of Pier and Inlet contains a separate edition of the Pier fixture. World UUIDs, native snapshots, visits, sessions, bonds, prototypes and allowances are partitioned. Each arrival links a being to a selected embodiment, spatial entity, entry revision, session, grant class and checkpoint digest. A departure closes the session in history. The latest visit is materialized. Counts are scoped to the selected edition.

```mermaid
stateDiagram-v2
  [*] --> registered
  registered --> ready : initialize
  ready --> active : activate
  active --> resident : enter
  resident --> resident : switch or interact
  resident --> suspended : suspend
  suspended --> resident : restore
  resident --> departed : leave
  suspended --> departed : leave
  departed --> resident : reenter or authorized transfer
  departed --> retired : retire
```

An expiring in-process grant covers two synthetic actors together. Issue a fresh policy after restart. Do not deserialize permissions from a project. Present the chosen proposal fingerprint to `apply`. A writer takes a SQLite immediate lock, checks expiry, source and destination, action and prior event, stages a bounded native step privately, samples the body, checks cancellation and grant again, and commits one revision. A stale screen, exception, revoked grant, duplicate writer or bad approval cannot advance the vault. A computed fingerprint is a freshness check. Private operator control supplies authorization.

Spatial axes are east, north, up in metres. Subtract the (8,8,0) local anchor and map (E,N,U) to (E,U,-N) for the renderer. One shadow entity per stable key uses a reversible high-bit change, scoped by edition. The Pier installation stays with its world. Transfer requires departure, grants on both sides and a fresh session. Reset learned cues, audio and cursors. Only intrinsic profile, stable ID, form references and origin persist across the boundary. Re-entering restores the original edition’s contacts. No private journal import.

Use a private encrypted user volume and trusted source and plugin folders. On Windows use account ACLs. The database includes sensitive local native memory in cleartext. Owner-only mode on POSIX and checksums address casual disclosure and damage. They do not defend against a malicious account owner, old backup replay or disk forensics. Stop the host and remove its entire private trial directory including backups to discard. Retirement disables actions while retaining evidence.
