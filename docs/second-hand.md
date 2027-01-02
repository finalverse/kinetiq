# The Second Hand

Rehearse a change of operator between a horizontal haul and a positive lift. Each stage takes a single fitted body. The first worker can stay as a spotter during the lift. Compare the same task with a single driver. Every command here works offline with an installed KINETIQ package.

~~~sh
python -m kinetiq.relay demo --until rest > at-rest.json
python -m kinetiq.relay demo --resume at-rest.json > relay.json
python -m kinetiq.relay verify relay.json
python -m kinetiq.relay inspect relay.json
python -m kinetiq.relay replay relay.json
python -m kinetiq.relay demo --branch withdraw
python -m kinetiq.relay demo --branch solo
~~~

These commands use the synthetic fixture. A new assignment needs fresh answers. Rest and acceptance are the two restart points. The event reader checks the previous event, actors, decisions, clocks, operator inputs, mass, drawing, stage travel, contact and accounting. A hash lets a consumer detect drift relative to a known digest. It confers no authority.

## An integration example

~~~python
from kinetiq.relay import Assignment, Resident, run, verify
from kinetiq.relay.bench import Fixture

task = Assignment("example/1", Resident("Mira", "a"), Resident("Ren", "b"),
                  support=True, rehearsal_s=4)
record = run(task, Fixture())
print(verify(record))
~~~

Use a different task key for each assignment. A support flag describes a declared ground stand in a dry fixture. Set it only for a supported changeover. Unknown support stops the relay. The optional Bench adapter consumes a host-supplied mechanism binding, a local drawing library with its manifest and per-body fits. It never opens a live machine. The two calls end and start respectively on a stationary sled and an aligned hook in separate drawing frames. The host owns the mounting geometry, persistent load, consent renewal, recovery of moving machines and whole-world clearance. There is no simulated suspended handover. The current adapter measures a **positive lift**. It cannot lower a load, demonstrate simultaneous torque, or certify a whole crossing.

Provide calibration keyed by the immutable revision of each body, then by haul or lift. Each entry carries the verified drawing digest, operator (at, shoulder, reach, grip, force, cadence_mhz and stamina) and contact returned by measure. The standing point and lengths are integer millimetres, force and grip are newtons, cadence is millihertz and stamina is seconds. Measure each station with its own geometry. Reuse only fits for identical, independently checked frames. The host must validate source provenance before use. The reader can reconstruct accounting from a record but needs the actual adapter and inputs to recheck simulated physics.

## Rehearse a lesson

For a local authorized synthetic roster in the existing masters format, run the fitting tools independently of any model.

~~~sh
python -m kinetiq.relay fit "$MASTERS" 2 --stand-mm -155 0 810 > observed.json
python -m kinetiq.relay propose observed.json
python -m kinetiq.relay fit "$MASTERS" 2 --stand-mm -155 0 810 --lesson lesson.json
~~~

The last command expects an existing learned record. To create one, supply a loaded local Ollama model and the same local roster. No remote provider is selected and no model is downloaded.

~~~python
import json
from pathlib import Path
from kinetiq import grasp, handle
from kinetiq.relay.contact import Interface, measure
from kinetiq.relay.technique import local, rehearse, remember

def teach(masters, model):
    arm = handle.arm_at(grasp.people(masters)[0], "right", .015)
    start = [-167, 0, 830]
    initial = measure(arm, Interface(), start)
    def fit(action):
        at = [start[0] + action["tangent_mm"], 0, start[2] + action["normal_mm"]]
        return measure(arm, Interface(), at, roll_deg=action["roll_deg"])
    history = rehearse(initial, lambda obs, prev: local(model, obs, prev), fit)
    if history[-1]["accepted"]:
        with Path("lesson.json").open("x") as out:
            json.dump(remember(initial, history), out)
    return history
~~~

Keep each actor's history separate. Only five measured fields and at most one previous proposal and observation go to the local planner. The learner fits a relative margin and a roll angle to a new body. Each proposal is a dry hypothesis. Recheck every gate regardless of the stop reason the model named. A failed or timed-out reply records a deterministic fallback. Charge all attempts to the experiment. Check the history for actual live inference before making an AI claim. The saved rule contains no joint poses or consent. Revision and provenance allow replacement or forgetting by the owning application.

## Measurements and limits

The default crank guide projects the ideal elbow onto the shoulder–wrist intersection circle. A downward palm reference avoids abrupt roll near the upper arc. Pass roll_deg=None only to compare the earlier solver. Each contact trace samples the complete turn at 5 degree intervals plus closure by default. CPU is the default. An optional readback callback receives the packed skin buffer and vertex count and returns float32 positions followed by used weights as in tools/gpu_skin. Missing or invalid samples fail closed.

We require full reach within 0.001 mm IK tolerance and a 5 mm per-frame p95 for each palm strip and pad set. Additional development limits are 8 mm penetration, 1 mm axial slip, 0.01 mm GPU divergence, 90 degrees wrist bend, elbow below 165 degrees and 3 m/s sampled elbow speed at half a turn per second. The local envelope uses a static trunk box and a station exclusion box. Positive separations through 25 mm count as near episodes. These synthetic limits give no physical safety guarantee. World queries and continuous motion between samples remain outside this test.

## Interpreting the wheel study

The archived Phase 14 two-operator condition passed the first operator to both stages. Its second-person label changed the recorded labor and lateness. It cannot estimate the benefit of a working partner. The historical implementation stays available in kinetiq.wheel. The new relay uses a different task and endpoint. Its success counts completed dry lifts with required checks, return commitments and deadline met. A failure still incurs elapsed time and labor. The pooled rate divides successes by all assigned person-minutes, including failed attempts. Zero exposure gives an undefined rate. Compare arms only on matched tasks. A deterministic tie leaves an AI advantage unproven.
