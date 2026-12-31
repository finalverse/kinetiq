# KINETIQ 13 · The First Shared Load

**A short rehearsal did not earn back its time.** It beat the same time spent resting by 4.2 points on timely safe installation, with an interval from 2.1 points worse to 10.4 better, so the [primary comparison](../../studies/shared-load-1/protocol.md) is not established. Two strangers who simply lifted at once did better than both, by 16.7 and 20.8 points.

480 trials, seeds 401 to 448, two loads each, five conditions. Every trial that was assigned is counted, refusals included. The protocol and the code were committed at `4cf8693` before the first evaluation seed ran, and nothing was changed after.

| Condition | Timely and safe | Installed | Refused | Spilled | Litter put down, per trial | Bystanders waited, s | Workers late next |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Strangers, no rehearsal | 65.6% | 75.0% | 19 | 5 | 0.89 | 131 | 18 |
| Short rehearsal | 49.0% | 71.9% | 27 | 0 | 0.71 | 163 | 31 |
| Equal pause | 44.8% | 66.7% | 27 | 5 | 0.52 | 164 | 34 |
| Familiar pair | 69.8% | 80.2% | 19 | 0 | 0.88 | 120 | 15 |
| Newcomer keeps the home method | 45.8% | 70.8% | 27 | 1 | 0.84 | 169 | 33 |

| Contrast, points | Estimate | 95% interval |
| --- | ---: | --- |
| **Rehearsal minus equal pause (primary)** | **+4.2** | **−2.1 to +10.4** |
| Rehearsal minus no rehearsal | −16.7 | −26.0 to −7.3 |
| Equal pause minus no rehearsal | −20.8 | −30.2 to −12.5 |
| Familiar minus rehearsal | +20.8 | +12.5 to +29.2 |
| Home method minus rehearsal | −3.1 | −7.3 to 0.0 |

## What happened

- **Rehearsal did the thing it can do.** None of the rehearsed pairs spilled an open load. The strangers and the rested pairs each lost five.
- **It cost 36 seconds that somebody else was counting on.** Eight more trials were refused because a carrier would have missed their own next appointment, more bystanders waited, and 31 workers were late afterwards against 18.
- **Rest helped where rehearsal could not.** On heavy loads the rested pairs did better than the rehearsed ones, 39.6 against 35.4 percent. On open loads it was the other way round, 50.0 against 62.5 percent.
- **Keeping the home method cost little here.** The other carrier closed most of the difference. That is a hidden charge on the person who adapts, and the model does not price it.

## Hands on the skinned mesh

The palms of both carriers were put on the poles in 12,826 sampled frames of the same 96 assignments, using every skin weight of the private runtime meshes. The strip of palm that bears the pole was chosen at rest, before any pole was placed.

| Measure | Result | Gate |
| --- | ---: | ---: |
| Skin to pole, 95th percentile, 7.4 million samples | 2.61 mm | 5 mm |
| Skin to pole, worst vertex | 4.79 mm | reported |
| Sliding along the pole | 0 mm | none visible |
| Frames without support | 0 | 0 |
| Frames where an arm was too short | 0 | reported |
| Finger pads sinking into the pole, worst | 9.5 mm | reported, open |

The surface was evaluated on a CPU with linear blend skinning, on the same files the native scene loads. It was not read back from a GPU. The fingers close by three hinges each and still sink into the pole by up to 9.5 mm, mostly the middle finger. The hand rolls about the pole by up to 0.8 mm between frames half a second apart.

## Twelve bodies

Six private synthetic meshes and six more adults with other bone lengths and girth, made from the same topology. The second six keep the hands of the first six. Lengths, enclosed volume, forefoot and palm fit are measured. Grip strength is authored by a draw that sees no length and no look. The earlier eight-row table in `kinetiq/reach.py` is unchanged.

## A body that arrives somewhere else

`kinetiq/visit.py` lets a body move between two authorities that share no record. The arriving claim can be read and changes no limit. Each dock measures for itself, and a carrier is cleared only after a load was seated there. Moving the person exactly once belongs to the hosts.

An agreement to lift names two measured bodies and one load. Each carrier answers alone. A displaced grip, another hand, another partner or another load voids it, and both are asked again under the new limits. This agreement was added after the study and was not part of its trials.

## Limits

This is a rehearsal of invented bodies with authored strength. It is not a study of ergonomics and says nothing about real workers. Constants were fixed on 24 development seeds. Finger contact, GPU readback and visual approval remain open.

## Pillow

[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) still has no fixed release. Pillow 13.0.0 is the newest version on PyPI and the advisory lists no fixed version. The lock file therefore stays where it is and `uv audit --locked` still fails, on purpose. The flaw is reached only through `ImageMath`, which nothing in this repository uses, and `tests/test_image_dependency.py` now keeps it that way.

## Reproduce

```sh
python -m pytest -q tests/test_shared.py tests/test_visit.py tests/test_image_dependency.py
python -m kinetiq.shared
python -m kinetiq.shared contact "$PRIVATE_MESHES"   # needs the private runtime meshes
```
