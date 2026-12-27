"""Plan, rehearse and approve bounded synthetic performer edits."""
import argparse
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import numpy as np

from . import __version__, quality
from .checkpoints import PINS
from .registry import registry
from .state import PROFILE, digest, identity_key, profile, validate

VOCAB = {
    "smile": {"smile": .95}, "neutral": {"smile": 0}, "wave": {"wave": 1},
    "still arms": {"wave": 0}, "turn left": {"turn": 25}, "turn right": {"turn": -25},
    "face forward": {"turn": 0}, "slow": {"seconds": 5}, "fast": {"seconds": 2},
    "jade": {"palette": "jade"}, "ember": {"palette": "ember"}, "cobalt": {"palette": "cobalt"},
    "taller": {"legs": .8}, "shorter": {"legs": -.8}, "broader shoulders": {"shoulders": .75},
    "blend halfway": {"mix": .5}
}
INTENT = dict(type="object", additionalProperties=False, required=["actions"],
              properties=dict(actions=dict(type="array", minItems=1, maxItems=10, uniqueItems=True,
                                           items={"enum": list(VOCAB)})))
GRAPH = [["plan", "bind"], ["bind", "sample"], ["sample", "inspect"],
         ["inspect", "approve"], ["approve", "export"]]
OLLAMA = "gemma4:e2b"


def local_language(prompt, schema, feedback, *, vocabulary=None):
    """Only a fixed local model. No redirects, proxy, auto-pull or tool grants."""
    instruction = ("Choose only expressly requested edits to a synthetic avatar. Return JSON "
                   "with actions from " + ", ".join(VOCAB) + ". " + feedback)
    if vocabulary:
        instruction = ("Direct a digital performer. Return an ordered JSON array of action strings. "
                       "Greeting means wave. Explaining or speaking means present. Agree means nod. "
                       "Attending means listen. Preserve order and omit unrequested actions. Choose from "
                       + ", ".join(vocabulary))
    body = dict(model=OLLAMA, format=schema, stream=False, think=False,
                options=dict(temperature=0, seed=17, num_predict=180),
                messages=[dict(role="system", content=instruction),
                          dict(role="user", content=prompt)])
    client = HTTPConnection("127.0.0.1", 11434, timeout=45)
    try:
        client.request("POST", "/api/chat", json.dumps(body), {"Content-Type": "application/json"})
        response = client.getresponse()
        data = response.read(65537)
        if response.status != 200 or len(data) > 65536:
            raise RuntimeError("Check the local model and Ollama")
        return json.loads(json.loads(data)["message"]["content"])
    finally:
        client.close()


def vocabulary(prompt, schema, feedback):
    # Fail closed on unparsed text, including negation.
    text = prompt.lower().strip(" .!")
    actions = re.split(r"\s*(?:,|\band\b|\bthen\b)\s*", text)
    return {"actions": actions}


def interpret(prompt, *, model="vocabulary", locked=True, base=None, remote=None,
              allow_remote=False, cancelled=lambda: False):
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 320:
        raise ValueError("Provide a short synthetic design request")
    adapter = {"vocabulary": vocabulary, "ollama": local_language}.get(model)
    if model == "remote":
        if allow_remote is not True or not callable(remote):
            raise PermissionError("Remote text processing requires an operator grant and adapter")
        adapter = remote
    if not adapter:
        raise ValueError("Unknown adapter")
    current = profile() if base is None else base
    validate(PROFILE, current)
    current = profile(**current)
    feedback = ""
    for attempt in (1, 2):
        if cancelled():
            raise InterruptedError
        try:
            intent = adapter(prompt, INTENT, feedback)
            validate(INTENT, intent)
            edit = {}
            for action in intent["actions"]:
                patch = VOCAB[action]
                if edit.keys() & patch.keys():
                    raise ValueError("Conflicting instructions")
                edit.update(patch)
            p = profile(**(current | edit))
            if locked and identity_key(p) != identity_key(current):
                raise PermissionError("Requested change would alter the locked identity")
            if cancelled():
                raise InterruptedError
            return p, dict(model=OLLAMA if model == "ollama" else model, attempts=attempt,
                           actions=intent["actions"], changes={k: [current[k], v] for k, v in edit.items()})
        except (ValueError, TypeError, KeyError):
            if attempt == 2 or adapter is vocabulary:
                raise ValueError("Use one supported action per control") from None
            feedback = "Retry. Use one valid action per control and no other fields."


def discover(cache):
    required = [k for k in PINS if k.startswith("models/")]
    return dict(capability=next(x["id"] for x in registry() if x["id"] == "perform"),
                missing=[k for k in required if not (cache/k).is_file()],
                models=required, integrity="verified on load", hardware="CPU", graph=GRAPH)


def rehearse(engine, params, *, cancelled=lambda: False):
    """A reproducible checkpoint covers the sampled geometry and any repair."""
    validate(PROFILE, params)
    p = profile(**params)
    repairs = []
    for attempt in range(2):
        if cancelled():
            raise InterruptedError
        clip = engine.bind(p)
        poses, wrist = [], []
        for phase in np.linspace(0, 1, 25):
            if cancelled():
                raise InterruptedError
            sample = clip.at(float(phase))
            check = quality(sample.mesh)
            if (sample.state["validation"]["status"] != "pass" or check["tiny_triangles"]
                    or not 1.3 < clip.metrics["height_m"] < 2.15
                    or not .20 < clip.metrics["shoulder_span_m"] < .58):
                raise ValueError("Geometry outside preview limits")
            poses.append(sample.state["geometry"]["positions"])
            wrist.append(sample.joints[engine.body.joint_names.index("left_hand")])
        speed = float(np.linalg.norm(np.diff(wrist, axis=0), axis=1).max()*24/p["seconds"])
        if poses[0] != poses[-1]:
            raise ValueError("Open loop")
        if speed <= 1.8:
            checkpoint = dict(schema="kinetiq.rehearsal/1", package=__version__, profile=p,
                              model=digest(PINS), graph=GRAPH, identity=identity_key(p),
                              frame_set=digest(poses), samples=len(poses), wrist_m_s=speed,
                              metrics=clip.metrics, repairs=repairs)
            return checkpoint
        repairs.append(dict(reason="wrist speed", before_s=p["seconds"], measured_m_s=speed))
        p["seconds"] = min(6., round(p["seconds"]*speed/1.75, 3))
    raise ValueError("Motion still exceeds the preview limit")


def deliver(engine, checkpoint, approval, output, *, cancelled=lambda: False):
    """Recompute from the reviewed input. Never execute a saved graph or trust its paths."""
    validate(PROFILE, checkpoint["profile"])
    if not isinstance(approval, str) or digest(checkpoint) != approval:
        raise PermissionError("Approve this exact checkpoint before export")
    regenerated = rehearse(engine, checkpoint["profile"], cancelled=cancelled)
    if regenerated["repairs"] or regenerated != {**checkpoint, "repairs": []}:
        raise PermissionError("Rehearsal changed. Review the new sample set.")
    output = Path(output)
    if output.is_symlink() or output.exists():
        raise FileExistsError(output)
    sample = engine.bind(checkpoint["profile"]).at(.5)
    with TemporaryDirectory(dir=output.parent) as tmp:
        directory = Path(tmp)
        sample.mesh.save(directory/"pose.npz")
        for name, data in (("checkpoint", checkpoint), ("state", sample.state),
                           ("profile", checkpoint["profile"])):
            (directory/f"{name}.json").write_text(json.dumps(data, indent=2, allow_nan=False))
        receipt = {f.name: sha256(f.read_bytes()).hexdigest() for f in directory.iterdir()}
        (directory/"manifest.json").write_text(json.dumps(receipt, indent=2))
        if cancelled():
            raise InterruptedError
        directory.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home()/".cache/gnm")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text")
    group.add_argument("--profile", type=Path)
    group.add_argument("--resume", type=Path)
    parser.add_argument("--ollama", action="store_true")
    parser.add_argument("--change-identity", action="store_true")
    parser.add_argument("--approve")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    requirements = discover(args.cache)
    if requirements["missing"]:
        parser.error(str(requirements))
    from .performer import Performer
    engine = Performer(args.cache)
    data = args.resume or args.profile
    if data and (data.stat().st_size > 16384 or data.is_symlink() or not data.is_file()):
        parser.error("Select a regular local JSON file under 16 KiB")
    if args.resume:
        deliver(engine, json.loads(args.resume.read_text()), args.approve, args.out)
        return
    if args.profile:
        p = json.loads(args.profile.read_text())
    else:
        p, explanation = interpret(args.text, model="ollama" if args.ollama else "vocabulary",
                                   locked=not args.change_identity)
        print(json.dumps(explanation))
    checkpoint = rehearse(engine, p)
    with args.out.open("x") as stream:
        json.dump(checkpoint, stream, indent=2)
    print(json.dumps(dict(checkpoint=checkpoint, approval=digest(checkpoint))))


if __name__ == "__main__":
    main()
