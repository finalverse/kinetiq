# Conditional synthetic performer

A profile describes a reproducible path through existing shape priors.
[Performer.bind](../../kinetiq/performer.py) draws 64 independent standard
normal values scaled by 0.86 with PCG64 and clips to ±2. It linearly mixes
two sampled vectors. The first 40 drive Head, the remaining 24 drive Body.
The registered facial solve then conditions the Body on the generated Head.
Means and variance along an interpolated path need not match the sampling
distribution. No learned joint distribution is asserted.

| Input | Meaning | Side effect |
| --- | --- | --- |
| seed, target, mix | Integer endpoints and interpolation in [0,1] | Changes synthetic identity when the underlying path position changes |
| legs | Signed control in [-1,1] | Applies up to ±0.095 to bilateral knee and foot skeletal parameters |
| shoulders | Signed control in [-1,1] | Applies up to ±0.16 to bilateral arm offsets |
| smile, turn, wave, seconds | Expression amplitude, yaw in degrees, lift and duration | Preserves the bind identity |
| palette | Jade, ember or cobalt | Keeps all native positions identical |

Identity lock is the default for language edits in the CLI. Explicit profile
authoring can change identity. The Studio plan states when edited controls
change it. No appearance or morphology is extracted from reference people.

## Two rendering paths

The native evaluator produces an indexed surface on demand. Studio compiles
24 samples per endpoint, a sparse smile delta, and neutral finite differences
for legs and shoulders. Positions use signed 16-bit storage at 14,000 counts/m
before interpolation. The suit smooths the midsection for display. A shader
uses rest coordinates for stable panels and facial features through motion.
Compare places a fixed reference on the left and edits on the right. Both
share the expression and suit. Display interpolation can differ from
native evaluation, especially at the shoulders. OBJ freezes the displayed
surface in model coordinates without colors. The JSON profile re-enters
the native evaluator and omits viewport settings and the playhead.

The generated offline file contains no checkpoint weights. Rebuild with a
fresh output filename, optionally passing --profile to change the two seeds,
base controls or pose. The live lab recompiles the two tracks on an approved
turn or wave change. Face mode follows the eye centroid. The existing Phase
02 Studio remains available for individual Head control and reconstruction
inspection.
