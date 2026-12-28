# The Second Crossing · 0.7.0.dev0

**Keep the deterministic planner for routine crossings.** With the same observations,
safeguard and route solver, the hybrid delivered 42 fewer timely arrivals and
13 fewer useful projects. The model influenced outcomes in both directions.
A resident's home observation changed one choice in eight applicable transfer
pairs without improving any measured arrival.

[Protocol](../../studies/crossing-1/protocol.md) · [Reproduction](KINETIQ_PHASE_07_VERIFICATION.md)

## What the volunteers did

On the first calm crossing A and D volunteer to carry the light. At 17 s the
forecast gives A just enough time to make the 116 s deadline alone. Two
unscored interventions at 17 and 18 s yield boarding at 116 and 117 s and
seven and six timely passengers. In the recorded run they stay together,
renew at 36 s and install at 37 s. Four other passengers use the light at
38 s. A boards at 97 s and all eight make their deadlines. A warning about
an unlit route would have been a poor reason to force A to abandon the job.

## Historical control and development

The authenticated 32-edition Last Ferry replay agrees with its original
ledger. V1 AI delivered 12/128 timely trips versus utility's 89/128.
Both had 12/16 useful installations, with 28 and 58 later users respectively.
After a 35 s pause, 27/64 profiles fail the straight-line bound and 28/64
fail the gate bound. After two pauses the earliest possible boarding is
128 s. In fixture 601, reversing the first processing order alone cut
invitation visibility from seven to zero. V1 cleared recipients' mail
during dispatch. V2 reads previous mail, stages the whole outgoing set
and expires it after the next decision. Eight tie offsets retain both senders.

The table assigns each historical miss to the action in progress at its first
provably lost window. These are associations. They cannot establish that
an alternative action would have saved the trip.

| V1 policy | Invite | Wait | Travel | Renew | Offer | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AI | 44 | 34 | 25 | 8 | 5 | 116 |
| Utility | 0 | 0 | 31 | 6 | 2 | 39 |

Overlapping AI flags include 48 missing invitations, 26 unmatched offers,
six obstructions and two occupied paths. Utility had 30 unmatched offers
and two obstructions. V1 used penalty-like wait estimates and unequal
precision. In v2 both sides receive the same canonical integer seconds,
including wait cost, deadline, queue estimate, conditional match and exit.
An orphan can take only a previously allowed exit. An explicit refusal stands.

Layouts 701–712 gave these development totals out of 96 per column.

| Policy | Calm | East closed | West closed |
| --- | ---: | ---: | ---: |
| Historical utility and mechanics | 76 | 16 | 64 |
| Earliest immediate trip | 65 | 59 | 39 |
| New twin | 77 | 26 | 62 |

The twin trades individual time for expected shared benefit. The earliest
route rule did substantially better under east closures. On the five live
opening probes, abbreviated historical wording changed five choices,
reversing option order changed two and hiding deadline-related fields
changed five. These small input probes do not measure full-world effects.
Initial capacity deferrals and a development renewal omission were logged
separately and corrected before freezing.

Forecast error is realized earliest boarding after reaching the queue minus
the local estimate. Signed mean and mean absolute error were both zero for
12 unmatched and 12 loop trials, +0.83 and 0.83 s for 12 matched trials
(maximum +5 s). The other comparisons had only one wait and seven
withdrawal fixtures reaching the gate with a usable prediction, all zero.
The rest are censored. Bounds relax obstacles, estimates omit future traffic
and no forecast is authority. A pre-authorized exit is available only on a
provably impossible passive pause. No evaluated proposal triggered it.
The safeguard's benefit is unobserved.

## Frozen study

The [engine](https://github.com/finalverse/kinetiq/pull/9) precedes the
[plan](https://github.com/finalverse/kinetiq/pull/10), evaluated at
`ab2868657f3109803696588a0178833554da0229`.
Design SHA-256 `e7e819ae2ec5c5cad6341cb2b45dd63ff8b2e4688c8a69eaf67b9b4f31b32140`.
Schedule digest `1c2a703422ba2ca47ef3656e03b28b164e1782248d37461d457ed42aaa790dc1`.
The signed local issuer records cover all 128 slots and 1,024 trips.
Offline reconstruction and the supplied external scorer agree. No rerolls
or missing worlds. Each of the four arms has 32 worlds of eight adults.

| Observation | U0 | H0 | U1 | H1 |
| --- | ---: | ---: | ---: | ---: |
| Timely / 256 | 172 | 130 | 172 | 130 |
| Calm / 128 | 107 | 86 | 107 | 86 |
| Closure / 128 | 65 | 44 | 65 | 44 |
| Never boarded | 34 | 41 | 34 | 41 |
| Total late seconds among boarders | 635 | 1149 | 635 | 1149 |
| Helpers | 65 | 64 | 65 | 64 |
| Helper misses | 19 | 41 | 19 | 41 |
| Completed lamps | 26 | 10 | 26 | 10 |
| Useful lamps | 22 | 9 | 22 | 9 |
| Distinct later users summed across editions | 91 | 54 | 91 | 54 |
| Voluntary crew withdrawals | 0 | 16 | 0 | 16 |
| Closure / occupancy breaks | 6 / 1 | 4 / 2 | 6 / 1 | 4 / 2 |
| Unmatched offers | 179 | 115 | 179 | 115 |
| Live answers / changed executions | 0 / 0 | 301 / 182 | 0 / 0 | 301 / 182 |
| Sum of trial wall times, seconds | 2.80 | 96.20 | 2.80 | 94.95 |

U is the deterministic twin, H delegates eligible choices to local
`qwen3:0.6b`. Suffix 1 enables a separate safeguard. The primary H1−U1
is **−16.40625 percentage points** with paired 95% interval
**[−23.4375, −8.59375]**. Both conditions give −16.40625.
Whole-seed bootstrap, 10,000 resamples, random seed 7007. Two wins,
one tie and 13 losses. Omitting any single seed gives −18.75 to −15.42.
H0−U0 is also −16.40625. U1−U0, H1−H0 and the interaction are zero.
Each row below corresponds to the same ordered block in the
[frozen schedule](../../studies/crossing-1/plan.json).

| Block | Calm pp | Closure pp | Mean pp |
| --- | ---: | ---: | ---: |
| 1 | -37.5 | -12.5 | -25 |
| 2 | 50 | -37.5 | 6.25 |
| 3 | -37.5 | -25 | -31.25 |
| 4 | 12.5 | -25 | -6.25 |
| 5 | 0 | 0 | 0 |
| 6 | -12.5 | -37.5 | -25 |
| 7 | -12.5 | 0 | -6.25 |
| 8 | -37.5 | -12.5 | -25 |
| 9 | -37.5 | -25 | -31.25 |
| 10 | 12.5 | 25 | 18.75 |
| 11 | 0 | -25 | -12.5 |
| 12 | -12.5 | -12.5 | -12.5 |
| 13 | -37.5 | -12.5 | -25 |
| 14 | -37.5 | -25 | -31.25 |
| 15 | -37.5 | -12.5 | -25 |
| 16 | -37.5 | -25 | -31.25 |

The worst mean is −31.25 in blocks 3, 9, 14 and 16. The best is
+18.75 in block 10. Across the four arms 24 trips boarded exactly on
deadline, 28 one second early and 22 one second late. The maximum
observed gate delay among boarders was eight seconds. No explicit stop,
passive lost window, rescue intervention, abstention or model fallback
occurred. The three strategic windows were 35 and 40 s apart. Subsequent
motion used the selected plan. A model response is never a work permit.

### Attribution and cost

All 602 admitted requests returned live, with 364 changed executions.
The first difference is B at second 1 in slot 2, east instead of west,
with no net change in timely trips under a common continuation. Across
the 364 paired single-choice interventions there are 48 gains, 32 losses
and 284 ties. Slot 6, B at 1 s, is the first gain, eight versus seven.
Slot 13, A at 1 s, is the first harm, zero versus one. Each pair keeps
other simultaneous choices fixed then uses the twin on both paths.
These interacting substitutions cannot be added into an estimate of
whole-controller benefit. The full hybrid lost the primary comparison.

Median and p95 request times were 284.4 and 357.8 ms. Model service
totalled 183.0 s. H1 consumed 92.15 s more trial wall time than U1.
Cost per additional timely trip is undefined because there was no gain.
The campaign clock spanned about 448 s including shared model capacity
waits, verification and startup. No remote fallback or automatic retry.
The historical change from 12/128 is confounded by the simulator, inputs,
eligibility and different layouts.

## The second world

A local registry maps a synthetic resident to new edition-local keys. Departure
suspends control before acceptance. Acknowledgment never resurrects a
consumed ticket. Consent to a public measurement carries no right to a
job. The destination checks issuer, scope, units, audience, evidence head,
geometry and time and recomputes fit. A source peer receives two native
updates while the traveller is away. This is a bounded local handoff.

Four disjoint layouts 871–874 × two controllers × five cases yielded
40 authenticated returns. The first three cases share geometry. The two
changed cases use the same narrowed rail with and without a claim.
The only valid-vs-absent execution difference was H1 on 871, choosing
direct east travel instead of offering east. Both board at 88 s, three
seconds late. Contact and boarding were unchanged in all eight pairs.
Eight expired and eight incompatible observations were rejected. All
20 focal AI requests were live. No transfer benefit was established.
A 322 mm shoulder span fits the original 2.18 m paired lift, but the
new 381 mm span does not. The 2.08 m variant excludes both. An old
clearance decision would be unsafe. Walking remains available.

## Reliability, scale and limits

- All ten process deaths recovered twice. Six exercise reservation,
  carry and settlement, four straddle departure and acceptance. Only a
  completed settlement survives loss of its acknowledgment. The desk
  can remain suspended. Reopening a stale writer, reusing a revoked ticket,
  losing the witness or introducing a foreign destination fails closed.
- Replay found no extra stock charge, unauthorized placement, false usage,
  unauthorized journey or observed private transfer. These tests assume
  an honest host and protected local witnesses. Production federation
  and hostile-host resistance remain unverified.
- 62,928 contact samples gave a maximum hand error of 0.0545 mm
  (slot 128, second 32). Minimum measured proxy clearance was
  11.2195 mm (slot 121, second 18). Browser sampling checked 248
  hand transforms. These checks cover the load, carriers and bystanders
  during contact. Cloth, arbitrary meshes and crowd collision outside the
  interaction remain open.
- Native scheduling p95 for 8, 32 and 128 was 1.37, 1.03 and 1.16 ms,
  with saturated service gaps of 8, 32 and 128 minutes. SOULS caps at 64.
  Its 128-person adapter mode is disabled. The separate 16-person probe
  generated 960 poses and 16 GLBs, p95 0.235 ms for posing and projection,
  excluding mesh export, rendering and inference. The scored worlds use
  eight bodies. Daily projections spanning 10,080 simulated minutes
  matched after two cold starts and 8,640 minutes of replay. This measures
  seven daily samples, not continuous movement.
- Core a9f5ae1 supplies roster resolution and native clocks. ANIMA and
  SOULS consume projections. The inspected Commons and TITAN-17 River
  Voices roster cannot issue for these identities. Storm 65b2edb,
  SpatialDB 800cb75, MutSea de544bd and Viewer 7e33a14792 were
  inspected without changing sibling code. The private viewer renders
  the calibrated GNM bodies in WebGL. No production WorldLine grant.
- Offline and local Studio, cancellation, shutdown and the 70 s silent
  film were checked in desktop Chrome and a 390 px mobile viewport.
  Physical phone testing and professional visual assessment remain open.

## Source and release

[Audit](https://github.com/finalverse/kinetiq/pull/8) · [Engine](https://github.com/finalverse/kinetiq/pull/9) · [Cohort](https://github.com/finalverse/kinetiq/pull/10) · [Handoff](https://github.com/finalverse/kinetiq/pull/11)

All historical tips were already ancestors of the reference baseline.
The private delivery ledger records the final review URL, per-tip
disposition and actual CI at the integrated SHA. The second attempts at
[Shape](https://github.com/finalverse/kinetiq/actions/runs/52147980885)
and [Perception](https://github.com/finalverse/kinetiq/actions/runs/52147980803)
left three cancelled Mac matrix entries and a passing Shape 3.13.
Abandoned matrices do not provide a test result. The handoff revision
also exposed a real test-only checkout path dependency on Linux and
Windows. The final fixture embeds calibrated width classes to run against
an installed wheel without the study directory. No CI gate was removed.

Package release remains blocked. Locked Pillow 13.0.0 was affected by
[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
with no fixed version on the checked feed. Keep Body, CUDA, data and
derivative rights, naming, redistribution and external issuers open.
Source review grants no right to redistribute private review material.
