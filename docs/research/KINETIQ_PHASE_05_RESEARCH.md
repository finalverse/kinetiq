# Phase 05 research notes

This design uses public implementation patterns for comparison. No external platform was deployed as part of the trial.

| Evidence | Lesson applied or left open |
| --- | --- |
| [GNM research](https://github.com/google/GNM) and the existing KINETIQ runtime | Shape and motion parameters can be computed independently of an identity authority. Keep a regenerated body distinct from a person. |
| [Generative Agents](https://github.com/joonspk-research/generative_agents) | Per-agent observations make context boundaries important. Keep separate SOULS journals, export only scoped events and test cross-world retention. |
| [Concordia](https://github.com/google-deepmind/concordia) | Separate agent proposals from the process that resolves what happens. A fluent model cannot award itself write privileges. |
| [OpenSimulator](https://github.com/opensim/opensim) | Persistent virtual regions require explicit boundaries. A local shadow checkpoint is insufficient proof of membership in a deployed grid. |
| [W3C DID Core](https://www.w3.org/TR/did-core/) | Credential verification, controllers and identifiers are separate concerns. Session handles and random UUIDs alone cannot establish real-world identity or DID conformance. |
| [Mesa](https://github.com/mesa/mesa) | Keep steps and measurements explicit. Compare controlled copies, separate occupancy from frame rate and count social signals once. |
| [AI Economist](https://github.com/salesforce/ai-economist) | A simulation can compare policies only under explicit budgets and objectives. Test a bounded unit before attempting real incentives. |

The useful gap is continuity between a generated body, a verifiable observation and a revocable world action. Identity federation, per-agent asynchronous planning, authorized shared construction and objective measures for spatial task quality remain open. Local batching needs per-actor queues, cancellation and world-specific redaction. Remote reasoning would require explicit disclosure, retention and transfer policies before an adapter could be enabled.
