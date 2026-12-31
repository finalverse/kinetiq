# The First Shared Load · KINETIQ 13

Written after development on seeds 361 to 384 and before any of the seeds 401 to 448 was run.

Two synthetic adults who may never have worked together take a litter from a rack, along a street, over a gap, down onto a deck that moves, and into a cradle. The question is whether a short rehearsal does more for them than the same time spent resting.

**Bodies.** Twelve. Six are private synthetic meshes. Six more are made from the same topology by changing bone lengths and girth. Every length, the enclosed volume, the forefoot and the palm surface are measured on the skinned mesh and listed in `kinetiq/carriers.json`. Grip strength is authored by a draw that sees no length and no look. The second six keep the hands of the first six. No mesh is in this repository.

**Trials.** Seeds 401 to 448, two loads each, five conditions, 480 trials. Load 0 is light and open, so its surface can run over the edge. Load 1 is heavy and closed. The pair is always one adult from each community. Weights, street, grade, gap, deck, starting mismatch, tiredness, deadlines, appointments and willingness are drawn before a condition is known and shared by all five.

| Condition | What happens before the lift |
|---|---|
| strangers | Nothing. They lift at once |
| rehearsal | Three short lifts of the empty litter, nine steps each |
| pause | The same number of seconds, resting |
| familiar | The state after 240 shared steps and five regrips on an earlier day, at no cost now |
| home_method | The rehearsal, and the newcomer keeps their own step |

**What a rehearsal can change.** Each shared step closes 5.5 percent of the difference between the two step lengths, for whoever is willing to change. Each time the litter stands on its legs, a regrip halves the difference in grip height, with 6 mm of error. The same laws hold during the real carry. A pause gives back strength. Nothing in the model knows whether two people have met.

**What decides a trial.** Hips rise and fall by step squared over eight leg lengths. Two unequal steps drift in and out of phase and tilt the load. An open pot answers at its own 1.75 hertz, close to a walking step. When the surface nears the edge both slow down. A hand at 42 percent of its strength lasts about 80 seconds, after which the litter is put on its legs. A refusal, for any reason or none, leaves the load on the rack and counts as not installed.

**Primary.** Rehearsal minus equal pause on timely safe installation, all assigned trials. Whole seeds are resampled 10,000 times with seed 20261231, both loads together. The other contrasts are descriptive. Support interruptions, effort, waiting bystanders and lateness for both workers' next appointments are reported for every condition whatever the primary shows.

**Hands.** For real trials of the same seeds the palms of both carriers are placed on the poles with all skin weights, and the distance from skin to pole is taken for every vertex of a strip that was chosen at rest. The gate is 5 mm at the 95th percentile. An arm that is too short leaves the pole and is counted.

**Constants.** The constants in `RULES` were chosen for physical plausibility, and the street, the weights and the surface model were changed on the development seeds until strangers neither always succeeded nor always failed. The rehearsal contrast on the development seeds was near zero when they were fixed.

This is a rehearsal of invented bodies. It is not a study of human ergonomics.
