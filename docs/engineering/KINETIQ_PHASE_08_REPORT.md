# Before You Let Go · KINETIQ 0.8.0.dev0

**E asked for relief at second 17. D agreed, reached the grip at 27 and lost the path at 28.** In replay 49, D boarded at 117 against a deadline of 109. E never boarded. A second crew installed the lamp at 66, after it could help anyone. In matched replay 56 E chose to finish with F. The lamp was ready at 37. D and G used it one second later. D boarded at 76. Five people met their deadlines, up from two. Changing only E’s choice in the disposable replay recovers the loss. The earliest equivalent model gain is slot 52, with history hidden.

**Keep social model selection experimental.** Deterministic travel with memory and no paid exchange tied the strongest hybrid at 160 timely trips. Enabling the exchange cost rules five timely trips. A successful handoff can leave everybody worse off.

## Where the earlier promise broke

Read-only reconstruction recovered 32 Last Ferry worlds and 128 Second Crossing worlds. The original 40 round trips remain separate. On Phase 07 U1 versus H1, timely trips were 172 versus 130, helpers 65 versus 64, helper misses 19 versus 41, finished lamps 26 versus 10, useful lamps 22 versus 9 and later users 91 versus 54. The guard did not fire. The two hybrid arms recorded 602 live answers and 364 changes.

The per-world census found 16 feasible renewal moments in each hybrid arm. Both withdrew at all 16. The rules continued at all 22 feasible opportunities per arm. In slot 3, changing either partner alone still yielded five timely trips. Changing both yielded eight, with six later users. The interaction was +3. The first individual gain was B in slot 6 and the first loss A in slot 13. These interventions overlap and cannot be added. External interruptions remain distinct. The old calm screen found 120 offers for 32 seats. The latest optimistic opportunity to ask somebody was much earlier than renewal. There were eligible outsiders in 16, 6 and 1 of 16 layouts at seconds 17, 28 and 32 respectively. The old 96/85 forecast at 36 became 97/85 at boarding because the two stances differ and walking resumes after installation. A blanket time offset would have broken D. The old transfer repeated known geometry.

On 64 development layouts the old twin earned 333 timely journeys of 512, earliest arrival 314, U00 332, U01 and U11 324 each, and shuffled memory 326. This is an important limitation on the revised rules. The new comparison asks whether delegation adds value under the same opportunities.

## Frozen comparison

[Protocol](../../studies/social-1/protocol.md) · [Evaluated commit](https://github.com/finalverse/kinetiq/commit/f5f937d65050c9ccdc7ce4d1fbc17a220f88f219) · [Verification](KINETIQ_PHASE_08_VERIFICATION.md)

One common checkpoint per seed followed six unscored evenings. All 96 warm-ups and 256 held-out worlds replayed. The 2,048 passenger denominator includes every failure to board. Each row below covers 32 worlds and 256 passengers. U uses rules. H asks the local Qwen3 0.6B model through Fabric at one early decision per active carrier. Digits denote prior evidence and the paid exchange, in that order. Later use requires movement that benefits a non-builder.

| Arm | Timely | Helpers | Helper misses | Installed | Useful | Later users | Unboarded | Late seconds¹ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| U00 |153|64|25|27|24|52|34|1391|
| U01 |150|66|28|26|23|50|35|1405|
| U10 |160|64|27|28|24|42|28|1319|
| U11 |155|66|30|27|23|40|29|1337|
| H00 |153|64|25|27|24|52|34|1391|
| H01 |153|64|25|27|24|52|34|1391|
| H10 |160|64|27|28|24|42|28|1319|
| H11 |160|64|27|28|24|42|28|1319|

¹ Total positive delay past the deadline, scoring a non-arrival at second 121.

**H11 minus U11 was +1.953125 percentage points** with a 95% paired interval of 0 to 4.6875. Sixteen intact blocks, 10,000 percentile samples, random seed 8008. The block effects in schedule order were 0, 0, 0, +18.75, 0, 0, 0, 0, 0, 0, 0, 0, 0, +12.5, 0, 0. Two wins, 14 ties, no losses and worst effect zero. Omitting block 4 gives +0.8333, omitting 14 gives +1.25 and omitting any other gives +2.0833. The five-point requirement and positive lower endpoint both fail. Participation fell by two helper appearances. All 256 requests completed live without fallback. Only 12 choices changed, six each in H01 and H11. Isolating the twelve changes gave four net gains and eight ties. No net harm was observed by the declared rule. This does not exclude individual harm.

| Contrast, points | Calm | Closure | Both |
|---|---:|---:|---:|
| H11 − U11 |3.125|0.781|1.953|
| U11 − U01 |−0.781|4.688|1.953|
| U11 − U10 |−3.125|−0.781|−1.953|
| U11 − U00 |−3.125|4.688|0.781|
| H11 − H01 |0|5.469|2.734|
| H11 − H10 |0|0|0|
| H11 − H00 |0|5.469|2.734|
| H11 − U00 |0|5.469|2.734|
| U interaction |−0.781|−0.781|−0.781|
| H interaction |0|0|0|

All secondary contrasts are exploratory. The signs for deterministic memory and combined treatment reversed under closure. Across arms, there were 12 exchanges, costing 24 simulated seconds, eight refusals and four accepted relief requests. All four reached the grip and encountered an occupied path. These are related treatment forks. None proves a useful relief. Slot 209 gives the first deadline-based refusal. E faced 107 against 83. The controlled shorter-shift test releases both at 25. No such live shortening was observed. In two hypothetical exits in slot 1, D leaving at 14 boards at 99, while leaving at 15 boards at 100, one second too late. Neither branch lights the path.

## Prediction and adaptation

We scored paired historical and empty forecasts on the same observed labels. Missing labels were censored. Repeated forks are correlated. The private analysis breaks out zero, one to two and three or more prior labels. Lower Brier loss is better.

| Label | Observed | Missing | Empty | History |
|---|---:|---:|---:|---:|
| Public match |1488|560|0.28839|0.24655|
| Selection |1488|560|0.23522|0.23804|
| Renewal |312|1736|0.04000|0.02917|
| Relief request |512|1536|0.02875|0.03275|
| Timely completion by builder |514|1534|0.26673|0.28184|

Match and renewal improved, with renewal positive in every observed case. This cannot demonstrate discrimination between reliable and unreliable partners. Completion, relief and selection worsened. Peer rotation did not improve or degrade these predictions. Prefer pooling. Chosen numeric arrival forecasts across 5,648 decisions had mean signed error −0.52 s and absolute error 3.17 s. Conditional offer timing uses the corresponding observed branch. Missing arrivals and non-arrival actions are excluded. At 17, median estimated remaining exit time was already −5.5 s. Early warning often came too late.

**Learning A.** Eight new blocks, eight evenings each, 192 witnessed runs and 64 non-authoritative permutations. Books reloaded after days three and six. East closure began on day five. Daily timely counts were 50/49/48/46 then 29/21/32/31 with incremental updates, 50/49/49/46 then 28/19/29/29 frozen after day one, and 50/48/49/47 then 28/19/29/28 with reset. Five blocks differed in initial actions immediately on day five against each control. A change that early may reflect earlier experience. The closure had yet to be posted.

In block 4801, F’s offer went unmatched on day six. The next selection estimate fell from 0.25 to 0.20234. F took the loop and boarded at 99. Omitting only that latest observation caused an east bid, no boarding for F, and three timely journeys instead of six. Both controls also achieved three. In post-change evenings incremental / frozen / reset delivered 113 / 105 / 104 timely, 53 / 55 / 56 helper misses, 6 / 4 / 4 useful worlds and 11 / 8 / 8 users. Four-day paired net benefits per seed were +1.50 [0.50, 2.75] versus frozen and +1.75 [0.75, 2.875] versus reset. Timely gains were +1 [0.25, 1.75] and +1.125 [0.5, 1.875]. Component intervals are in the local analysis. The prespecified net test passes in this small synthetic regime. Rotated peer labels reproduced the aggregate outcomes. Evidence supports updating pooled decisions, with no demonstrated need to rate individuals.

**Learning B.** All 48 local round trips finished on time. Twelve focal requests completed live. Only two forms fit the shortcut. For fitting forms, informative evidence removed six seconds of checking under rules, improving boarding from 75 to 74 and 88 to 82. The invalidated old east reading on 5803 could have sent the resident along a slower route. The checked west choice boarded at 82. With the current delay clearly visible, the model nevertheless chose east at 110, sacrificing 28 seconds. It also chose west at 91 when east took 74 in 5801. Expired, irrelevant and superseded claims were excluded, eight each. No timetable benefit from model interpretation was established.

## Engineering verdict

- **Agency and continuity.** Simultaneous offers, independent assent, refusals, two-tick holds and voluntary release worked. Fifteen process-death probes retained one outcome per effect. Uncertain primary slots are terminal. Recovery inspects the last witnessed prefix and never resends a request. Local transfers resolve a single controlling presence. Transfer is between two local editions.
- **Evidence and privacy.** The verifier checks signed receipts and witnesses, replays decisions and recounts motion, capacity and later use. The separate arithmetic check agrees. Both are implementer self-review. The Mac account controls local issuers. Provider receipts attest what the host recorded. No external attestation, human review or production deployment is claimed. Consent-gated public events have a local consumer only.
- **Physical and visual scope.** Shared native projection at 60 and 120 s. KINETIQ simulates one-second steps between projections. The private browser interpolates original clothed rigs. Across 516 sampled rendered grips, maximum hand landmark error was 0.028 mm and payload root mismatch zero. A mesh-based vertical correction reduced sampled shoe height error from up to 31.1 mm to below 0.7 mm over 264 poses. A lower-spine adjustment kept the grip fixed while the pelvis moved. Swept minimum margin was 18.9 mm. This validates the modeled contacts, with full sole pressure, continuous foot locking and load dynamics still open. The preview is stylized.
- **Scale.** Apple M6. Eight active residents per opening. Median / p95 wall time per evening was 327 / 758 ms including inference. Model service took 298 / 385 ms. Preceding serialized service was 126 / 361 ms, a queue proxy excluding internal Fabric timing. Separate 32-body stress produced 1,920 poses across 60 updates in 27.30 ms, median / p95 0.424 / 0.562 ms. Peak process RSS grew from 89.7 to 1,560 MB including mesh exports. The 128-person scheduler exercised 128 ticks in 140 ms at 1.08 / 1.33 ms, with no missed one-second tick. It schedules one task per tick. Browser checks on a 1440 by 900 headless Chrome viewport took about 4 ms per median sampled redraw with forced pixel readback, excluding display refresh.
- **Release blocked.** [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) affected locked Pillow 13.0.0 with no supported fix at review. The audit remains enabled. Hosted macOS cancellations differ from local passes. Body asset rights, CUDA validation, external issuer independence and redistribution remain open. No private content or release tags accompany source.

**Phase 09.** Offer a departure warning before the last feasible exit and check the approaching volunteer’s swept lane before asking. Compare against U10 on a new schedule. Measure avoided disruption and non-builder use before adding another model decision.
