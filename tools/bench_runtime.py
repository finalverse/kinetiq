"""Measure a complete private performance on pinned local checkpoints."""
import argparse
import json
import os
import platform
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

import numpy as np

from kinetiq.assets import motion_package, resolve_motion
from kinetiq.embodied import Controller, choreography, proposal
from kinetiq.human import quality
from kinetiq.motion import envelope, from_wav
from kinetiq.performer import Performer
from kinetiq.runtime import Runtime, Scheduler
from kinetiq.state import digest, profile


def timed(operation, samples=1):
    values = []
    for i in range(samples):
        start = perf_counter()
        result = operation(i)
        values.append(1000*(perf_counter()-start))
    return result, dict(n=samples, p50_ms=float(np.median(values)),
                        p95_ms=float(np.percentile(values, 95)))


def benchmark(folder, audio, ollama):
    report = dict(system=platform.system(), machine=platform.machine(), cpus=os.cpu_count(),
                  python=platform.python_version(), language="ollama" if ollama else "vocabulary")
    engine, report["load"] = timed(lambda _: Performer())
    actor, report["bind"] = timed(lambda _: Runtime.create().initialize(engine))
    prompt = "Wave hello, explain the idea, then nod and listen." if ollama else "wave,present,nod,listen"
    cues, report["direction"] = timed(lambda _: choreography(prompt, ollama=ollama))
    report["actions"] = [c["action"] for c in cues]
    assert report["actions"] == ["wave", "present", "nod", "listen"]
    control = Controller(actor, grants=["inspect","motion","speech","save","export"], directory=folder)
    assert control.discover()["entity"] == actor.document["entity"]
    package = motion_package(cues, origin="local-model" if ollama else "presets")
    expected = digest(package)
    plan = proposal(actor.document, resolve_motion(package,expected=expected), audio)
    # The fixture above is the exact score authorized by this test host.
    control.apply(plan, approval=digest(plan))
    actor.transition("activate")
    actor.advance(1500)
    observed = control.inspect()["state"]
    assert observed["pose"]["action"] == "wave"
    actor.transition("pause")
    key = lambda kind: digest([kind, actor.document])
    path = control.deliver("save", approval=key("save"))
    other = Runtime.restore(path).initialize(engine)
    assert other.sample().state == observed and other.document == actor.document
    report["state_reproduced"] = True
    try:
        control.deliver("export", approval=key("export"), cancelled=lambda: True)
        raise AssertionError("Export ignored cancellation")
    except InterruptedError:
        assert list(folder.iterdir()) == [path]
    glb, report["export"] = timed(lambda _: control.deliver("export", approval=key("export")))
    report["bytes"] = glb.stat().st_size
    assert glb.read_bytes()[:4] == b"glTF"
    report["events"] = [a["event"] for a in control.audit]
    grid = np.linspace(0, actor.duration, 283)
    _, report["pose"] = timed(lambda i: actor.pose(grid[i]), len(grid))
    body = engine.body
    feet = body.vertex_group_indices("feet_bases")
    elbow, hand = map(body.joint_names.index, ("left_elbow", "left_hand"))
    bases, arms, wrist, expressions = [], [], [], []
    for i,t in enumerate(grid):
        s = actor.sample(t)
        assert s.state["identity"] == observed["identity"]
        assert s.state["geometry"]["topology"] == observed["geometry"]["topology"]
        assert s.state["provenance"]["recipe"] == observed["provenance"]["recipe"]
        assert np.isfinite(s.mesh.vertices).all()
        if i%30 == 0:
            assert quality(s.mesh)["tiny_triangles"] == 0
        bases.append(s.mesh.vertices[feet])
        arms.append(np.linalg.norm(s.joints[elbow]-s.joints[hand]))
        wrist.append(s.joints[hand])
        expressions.append(list(s.state["expression"].values()))
    # Engineering excursion bounds for these gestures, in rotation-vector radians.
    limits = {"arm":1.0, "elbow":1.8, "hand":.75, "head":.55, "eye":.2,
              "neck":.22, "spine_2":.12, "spine_3":.12}
    angles = np.stack([actor.pose(t).angles for t in grid])
    peak_angle = np.linalg.norm(angles,axis=2).max(0)
    for name,peak in zip(body.joint_names,peak_angle,strict=True):
        part = name.removeprefix("left_").removeprefix("right_")
        assert peak <= limits.get(part,0), (name,peak)
    report["peak_rotation_rad"] = float(peak_angle.max())
    drift = float(np.linalg.norm(np.array(bases)-bases[0], axis=2).max())
    dt = actor.duration/1000/(len(grid)-1)
    report.update(samples=len(grid), max_foot_drift_m=drift, forearm_range_m=float(np.ptp(arms)),
                  max_wrist_speed_m_s=float(np.linalg.norm(np.diff(wrist,axis=0),axis=1).max()/dt),
                  max_wrist_acceleration_m_s2=float(np.linalg.norm(np.diff(wrist,2,axis=0),axis=1).max()/dt**2),
                  peak_expression=dict(zip(s.state["expression"], np.max(expressions,axis=0).tolist())))
    assert drift < 1e-5 and np.ptp(arms) < 1e-5 and np.min(np.ptp(expressions,axis=0)) > .01
    _, report["sample"] = timed(lambda i: actor.sample(grid[i*2]), 120)
    second = Runtime.create(profile(seed=21)).initialize(engine)
    assert second.document["identity"] != actor.document["identity"]
    # A second identity can adopt the same gesture asset without copying speech.
    relay = Controller(second, grants=["motion"])
    alternate = proposal(second.document, resolve_motion(package,expected=expected))
    relay.apply(alternate,approval=digest(alternate))
    assert second.document["audio"] is None and second.document["cues"] == cues
    second.seek(actor.document["cursor"])
    actor.transition("resume")
    second.transition("activate")
    clock = Scheduler(fps=30,workers=max(4, os.cpu_count() or 1))
    counts = [0,0]

    def tick(i):
        frames = clock.tick([actor,second],33)
        for n,r in enumerate((actor,second)):
            counts[n] += int(r in frames)
        assert actor.document["cursor"] == second.document["cursor"]

    _, report["two_actors"] = timed(tick,90)
    report["sampled"] = counts
    assert min(counts) > 0
    for r in (actor, second, other):
        r.transition("destroy")
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        report["peak_rss_mib"] = peak/(2**20 if platform.system()=="Darwin" else 1024)
    except ImportError:
        report["peak_rss_mib"] = None
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ollama", action="store_true")
    parser.add_argument("--wav", type=Path)
    parser.add_argument("--consent", action="store_true")
    opts = parser.parse_args()
    if opts.wav:
        if not opts.consent or opts.wav.stat().st_size > 5_000_000:
            parser.error("Small authorized PCM fixture and --consent required")
        audio = from_wav(opts.wav.read_bytes(),consent=True,start=3200)
    else:
        pulse = np.repeat(np.array([0, 3000, 8000, 1500, 0], "<i2"),1600)
        audio = envelope(pulse, 8000, consent=True, start=3200)
    with TemporaryDirectory() as tmp:
        print(json.dumps(benchmark(Path(tmp)/"run",audio,opts.ollama), indent=2))
