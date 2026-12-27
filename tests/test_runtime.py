import io
from types import SimpleNamespace
import wave

import numpy as np
import pytest

from kinetiq.embodied import Controller, choreography, proposal
from kinetiq.motion import cue, direct, envelope, from_wav
from kinetiq.runtime import Runtime, Scheduler, project
from kinetiq.state import digest


class Fake:
    def bind(self, p):
        return SimpleNamespace(metrics=dict(height_m=1.75, shoulder_span_m=.35,
                                            heldout_mm=2, baseline_mm=4))


def start():
    return Runtime.create().initialize(Fake())


def test_transitions(tmp_path):
    r = Runtime.create()
    with pytest.raises(RuntimeError):
        r.transition("activate")
    r.initialize(Fake()).transition("activate")
    r.advance(3300)
    assert r.events[-1]["event"] == "cue_end"
    r.transition("pause")
    r.advance(30)
    saved = tmp_path/"private.json"
    r.save(saved)
    assert Runtime.restore(saved).document == r.document
    with pytest.raises(FileExistsError):
        r.save(saved)
    r.transition("resume")
    r.advance(50000)
    assert r.status == "paused" and r.events[-1]["event"] == "complete"
    r.transition("unload")
    r.initialize(Fake())
    r.transition("destroy")
    with pytest.raises(RuntimeError):
        r.save(saved)


def test_clock_independence():
    doc = dict(project(), loop=True)
    a,b = (Runtime(doc).initialize(Fake()) for _ in range(2))
    for r in (a,b):
        r.transition("activate")
    for ms in (50, 160, 3400, 27000):
        a.advance(ms)
    b.advance(30610)
    assert a.document == b.document and a.events == b.events


@pytest.mark.parametrize("patch", [dict(cursor=-1),dict(cursor=10000),dict(grant=True),
                                    dict(identity="0"*64),dict(manifest="0"*64),dict(schema="latest"),
                                    dict(cues=[]),dict(cues=[cue("wave",6000)]*5)])
def test_contract(patch):
    with pytest.raises(ValueError):
        Runtime(project() | patch)


def test_agent(tmp_path):
    r = start()
    plan = proposal(r.document, choreography("present, nod"))
    allowed = Controller(r, grants=["motion","save"], directory=tmp_path/"private")
    with pytest.raises(PermissionError):
        Controller(r).apply(plan, approval=digest(plan))
    with pytest.raises(PermissionError):
        allowed.apply(plan, approval="no")
    with pytest.raises(InterruptedError):
        allowed.apply(plan, approval=digest(plan), cancelled=lambda: True)
    with pytest.raises(PermissionError):
        allowed.apply(plan | dict(target="0"*32), approval=digest(plan))
    allowed.apply(plan, approval=digest(plan))
    with pytest.raises(PermissionError):
        allowed.apply(plan, approval=digest(plan))
    assert r.document["revision"] == 1
    path = allowed.deliver("save", approval=digest(["save",r.document]))
    assert Runtime.restore(path).document == r.document
    with pytest.raises(PermissionError):
        allowed.deliver("export",approval=digest(["export",r.document]))


def test_audio():
    pcm = np.zeros(8000, dtype="<i2")
    pcm[1600:4000] = 8000
    with pytest.raises(PermissionError):
        envelope(pcm, 8000)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1,2,8000,0,"NONE","NONE"))
        out.writeframes(pcm.tobytes())
    with pytest.raises(PermissionError):
        from_wav(buf.getvalue())
    audio = from_wav(buf.getvalue(), consent=True)
    assert audio == envelope(pcm, 8000, consent=True)
    assert audio["levels"][7] == 255 and audio["levels"][19] == 0
    r = start()
    plan = proposal(r.document, [cue("present")], audio)
    with pytest.raises(PermissionError):
        Controller(r, grants=["motion"]).apply(plan, approval=digest(plan))
    with pytest.raises(ValueError):
        proposal(r.document, [cue("present")], dict(audio,start=2400))


def test_scheduler():
    entities = [start(), start()]
    for r in entities:
        r.transition("activate")
        r.sample = lambda: None
    sched = Scheduler(fps=120, workers=4)
    assert set(sched.tick(entities,20)) != set(sched.tick(entities,20))
    assert all(r.document["cursor"] == 40 for r in entities)
    with pytest.raises(ValueError):
        sched.tick(entities*2, 20)


def test_neutral_joins():
    names = ["spine_2","spine_3","head","neck"]+[s+"_"+n for n in ("eye","arm","elbow","hand")
                                                 for s in ("left","right")]
    cues = choreography("wave, nod, listen")
    for t in (0, 3000, 4800, 6700):
        sample = direct(names, cues, t)
        assert np.allclose(sample.angles, direct(names, cues, 0).angles)
        assert not sample.face.any()


def test_local_voice_adapter_is_gated_before_use():
    from kinetiq.motion import from_provider
    calls = []

    def adapter():
        calls.append(True)
        return np.zeros(8000, dtype="<i2"), 8000

    with pytest.raises(PermissionError):
        from_provider(adapter)
    assert not calls
    assert from_provider(adapter,consent=True)["levels"] == [0]*26
    assert len(calls) == 1


def test_portable_motion_requires_compatible_pin():
    from kinetiq.assets import motion_package, resolve_motion
    cues = choreography("wave, listen")
    package = motion_package(cues,origin="authored")
    entry = resolve_motion(package,expected=digest(package))
    entry.pop()
    assert package["cues"] == cues
    with pytest.raises(ValueError):
        resolve_motion(package,expected="0"*64)
    for patch in [dict(requires={}),dict(license="public"),dict(audio={}),dict(cue_digest="0"*64),
                  dict(cues=[cue("wave",6000)]*6),dict(shell="bad")]:
        with pytest.raises(ValueError):
            resolve_motion(package | patch,expected=digest(package | patch))


def test_discovery_is_scoped():
    r = start()
    with pytest.raises(PermissionError):
        Controller(r).discover()
    info = Controller(r,grants=["inspect"]).discover()
    assert info["entity"] == r.document["entity"] and "profile" not in info
    assert info["capabilities"] == ["inspect"]
