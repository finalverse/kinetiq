"""Continuous gesture, gaze and facial channels evaluated on a millisecond clock."""
from dataclasses import dataclass
from hashlib import sha256
import io
import wave

import numpy as np

from .state import HASH, UNIT, interval, record, validate

ACTIONS = ("wave", "present", "nod", "listen")
CUE = record(action={"enum": list(ACTIONS)}, ms=interval(1200, 6000, "integer"),
             amount=UNIT, smile=UNIT, yaw=interval(-35, 35))
SEQUENCE = {"type": "array", "items": CUE, "minItems": 1, "maxItems": 8}
ENVELOPE = record(source=HASH, start=interval(0, 24000, "integer"),
                  levels={"type": "array", "minItems": 2, "maxItems": 601,
                          "items": interval(0, 255, "integer")})
MORPHS = ("Smile", "Blink", "Jaw", "Brows", "Round")


def cue(action, ms=2400, *, amount=.8, smile=.55, yaw=0):
    result = dict(action=action, ms=ms, amount=amount, smile=smile, yaw=yaw)
    validate(CUE, result)
    return result


def score(p):
    return [cue("wave", round(p["seconds"]*1000), amount=p["wave"], smile=p["smile"], yaw=p["turn"]),
            cue("present", 2800, smile=.25, yaw=-18), cue("nod", 1800, smile=.45, yaw=6),
            cue("listen", 1800, amount=.6, smile=.15, yaw=9)]


def envelope(samples, rate, *, consent=False, start=0):
    """PCM service boundary. Emit only a 25 Hz amplitude curve and source digest."""
    if consent is not True:
        raise PermissionError("Local audio analysis requires a grant")
    samples = np.asarray(samples)
    if (type(rate) is not int or not 8000 <= rate <= 96000 or samples.ndim != 1
            or samples.dtype != np.int16 or not rate//20 <= len(samples) <= rate*24):
        raise ValueError("Use 50 ms to 24 s of mono signed 16-bit PCM")
    signal = samples.astype(float)/32768
    n = (len(signal)*25+rate-1)//rate
    rms = np.array([np.sqrt(np.mean(signal[i*rate//25:(i+1)*rate//25]**2)) for i in range(n)])
    peak = max(.04, float(np.percentile(rms, 90))-.005)
    levels = np.round(255*np.sqrt(np.clip((rms-.005)/peak, 0, 1))).astype(int)
    levels[0] = 0
    result = dict(source=sha256(rate.to_bytes(4, "little")+samples.astype("<i2").tobytes()).hexdigest(),
                  start=start, levels=[*levels.tolist(), 0])
    validate(ENVELOPE, result)
    return result


def from_provider(provider, *, consent=False, start=0):
    """Invoke a trusted, zero-argument local adapter returning mono PCM16 and Hz."""
    if consent is not True:
        raise PermissionError("Consent required before requesting audio")
    pcm, rate = provider()
    return envelope(pcm, rate, consent=True, start=start)


def from_wav(data, *, consent=False, start=0):
    if consent is not True:
        raise PermissionError("Acknowledge local use of the recording")
    if len(data) > 5_000_000:
        raise ValueError("WAV exceeds budget")
    try:
        with wave.open(io.BytesIO(data), "rb") as src:
            if src.getnchannels() != 1 or src.getsampwidth() != 2:
                raise ValueError("Use mono PCM16 WAV")
            size, rate = src.getnframes(), src.getframerate()
            pcm = src.readframes(size)
            if len(pcm) != size*2:
                raise ValueError("Incomplete PCM")
    except (wave.Error, EOFError) as error:
        raise ValueError("Invalid WAV") from error
    return envelope(np.frombuffer(pcm, "<i2"), rate, consent=consent, start=start)


def length(cues):
    return int(sum(c["ms"] for c in cues))


def locate(cues, ms):
    for index, item in enumerate(cues):
        if ms < item["ms"] or index == len(cues)-1:
            return index, ms/item["ms"]
        ms -= item["ms"]


@dataclass(frozen=True)
class Pose:
    index: int
    angles: np.ndarray
    face: np.ndarray
    gaze: float


def coefficients(engine):
    """Five named OpenXR combinations in the shared v4 expression basis."""
    x = engine.xr
    groups = [
        {"lip_corner_puller": .83, "cheek_raiser": .24},
        {"eyes_closed": 1.},
        {"jaw_drop": .52, "lower_lip_depressor": .2},
        {"inner_brow_raiser": .4, "outer_brow_raiser": .28},
        {"lip_pucker": .48, "lip_funneler": .25},
    ]
    channels = np.zeros((len(groups), x.expression_dim), "f4")
    for row, group in zip(channels, groups):
        for prefix, value in group.items():
            for i, name in enumerate(x.expression_names):
                if name == prefix or name.startswith(prefix+"_"):
                    row[i] = value
    return engine.convert(channels)


def direct(names, cues, ms, audio=None):
    """No solver state or random frame increments. Neutral endpoints join exactly."""
    index, phase = locate(cues, ms)
    c = cues[index]
    action = c["action"]
    u = float(phase)
    t = 2*np.pi*u
    pulse = .5-.5*np.cos(t)
    ease = pulse*pulse*(3-2*pulse)
    lift = (1-(1-ease)**2)*c["amount"]
    yaw = np.radians(c["yaw"])*ease
    nod = lift*(.17-.13*np.cos(2*t)) if action == "nod" else .04*np.sin(t)*ease
    gaze = np.radians(c["yaw"])*.28*np.sin(t)*pulse
    angles = np.zeros((len(names), 3), np.float32)

    def set_joint(name, x=0., y=0., z=0.):
        angles[names.index(name)] = x, y, z

    set_joint("spine_2", -.025*ease, .12*yaw)
    set_joint("spine_3", .04*nod, .10*yaw)
    set_joint("neck", .32*nod, .2*yaw)
    set_joint("head", .68*nod, .58*yaw, (.13 if action == "listen" else .03)*lift)
    for side in ("left", "right"):
        set_joint(side+"_eye", 0, gaze)
    wave_amount = lift if action == "wave" else 0.
    reach = lift if action == "present" else 0.
    set_joint("left_arm", -.08-.09*wave_amount, -.18*wave_amount, -.54+1.08*wave_amount)
    set_joint("left_elbow", -.16, 0, 1.72*wave_amount)
    set_joint("left_hand", 0, .3*wave_amount, .32*wave_amount*np.sin(4*t))
    set_joint("right_arm", -.08-.42*reach, .18*reach, .54-.36*reach)
    set_joint("right_elbow", -.16-.91*reach, .18*reach, -.25*reach)
    set_joint("right_hand", .12*reach, -.65*reach, -.15*reach)
    blink = max(0., 1-((u-.68)*c["ms"]/98)**2)**2
    level = 0.
    if audio:
        k = (ms-audio["start"])/40
        if 0 <= k < len(audio["levels"])-1:
            i = int(k)
            level = ((1-k+i)*audio["levels"][i]+(k-i)*audio["levels"][i+1])/255
    face = np.array([ease*c["smile"]*(1-.38*level), blink, level,
                     lift*(.9 if action == "listen" else .55), level**2*.67], np.float32)
    return Pose(index, angles, face, float(gaze))
