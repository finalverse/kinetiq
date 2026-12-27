# Greeting clip and temporal state

At normalized phase t, use p = (1 − cos(2πt))/2. The lift envelope is
wave × (1 − (1 − p)³). Neck and head share the requested yaw 22/78.
The left arm lifts, the elbow flexes and the wrist oscillates with the
envelope. World-aligned axis-angle offsets are converted to the Body
bone frame. OpenXR lip, brow, jaw and bilateral eyelid channels drive the
shared PCA expression basis. The blink peaks at phase 0.375. Lower limbs
stay planted. A modulo phase makes the endpoints identical.

    Profile → bind once → sample(t) → mesh + joints + state
                          ↓
             Sampled wrist speed and loop closure
                          ↓
              Accept, lengthen once or reject

The director samples 25 points inclusive. A sampled speed above 1.8 m/s
triggers one duration adjustment targeting 1.75 m/s, capped at six seconds.
This is a creative pacing rule. It certifies neither continuous velocity
bounds nor biomechanical safety. Rehearsal rejects tiny triangles, out-of-range
height or shoulder span and loop mismatch. The independent benchmark uses
73 points and checks the left forearm length, foot vertices, fast vertices
and identity continuity. See [measurement definitions](../research/KINETIQ_BENCHMARK_FRAMEWORK.md).

Use the normalized phase to transfer the same gesture to a second generated
identity. The 24 display samples loop with linear interpolation. Browser
frame time is capped at 100 ms per draw to avoid jumps after suspension.
There is no learned gait, joint-limit solver, cloth dynamics, dynamic floor
contact or collision guarantee. Retargeting onto other rigs first needs a
joint map, rest-frame conversion and distal end-effector validation.
