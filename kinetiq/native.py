"""Fail-closed host for the isolated Finalverse bridge and optional local Fabric."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from .state import digest, validate, record, interval
from .being import VEC

VOTE = record(choice={"enum": ["trial", "defer"]}, reason={"enum": ["access", "effort", "visibility"]})
ADVISOR = """
import json, fabric, sys
sys.path.append(str(fabric.ROOT / "finalverse"))
data = json.loads(input())
provider = fabric.route("resident")
try:
    row = fabric.infer("resident", data["question"], schema=data["schema"], limit=64,
                       seconds=40, prompt_version="pier/1")
except (MemoryError, BlockingIOError):
    print(json.dumps([None, provider["id"], provider["digest"], None]))
else:
    print(json.dumps([json.loads(row["text"]), row["model"], row["digest"], row["promptSHA256"]]))
"""


def run(command, directory, payload=None, timeout=12):
    try:
        result = subprocess.run(command, input=json.dumps(payload).encode(), cwd=directory,
                                capture_output=True, check=True, timeout=timeout)
        if len(result.stdout) > 32768:
            raise ValueError
        return json.loads(result.stdout)
    except (subprocess.SubprocessError, ValueError, OSError) as e:
        raise RuntimeError("External service rejected the rehearsal") from e


def consult(directory, role, triangles):
    task = ("Check access and visibility" if role == "Surveyor" else "Weigh effort against visibility")
    question = (f"Act as the {role} at a dim pier. {task}. Two edge lamps, {triangles} triangles,"
                " clear central walkway, one simulated work unit available, cost one. Recommend"
                " a reversible trial or deferral with the main reason. You have no write access.")
    vote, model, pin, prompt = run([sys.executable, "-B", "-c", ADVISOR], directory,
                                   dict(question=question, schema=VOTE), 46)
    if vote is None:
        return dict(role=role, model=model, choice="unavailable", reason="scheduler")
    validate(VOTE, vote)
    return vote | dict(role=role, model=model, fingerprint=digest([pin, prompt]))


class Bridge:
    def __init__(self, directory):
        self.directory = Path(directory).resolve(strict=True)

    def step(self, site, keys, operation, present):
        world = site["id"]
        names = {"cell", "town", "region.db", "view.fvp", "lamps.obj",
                 *(f"minds/{world}/{suffix}/memory.jsonl" for suffix in ("1-Iris", "2-Ren"))}
        blobs = site["blobs"]
        with TemporaryDirectory() as staging:
            folder = Path(staging)
            if not blobs.keys() <= names:
                raise ValueError("Unexpected file")
            for key, value in blobs.items():
                path = folder/key
                path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
                path.write_bytes(base64.b64decode(value, validate=True))
            tick = site["tick"] + 1
            reply = run([self.directory/"residence", operation, world, *keys, str(tick),
                         str(int(present)), str(site["visits"])], staging)
            if reply.get("schema") != "kinetiq.native/1" or reply["tick"] != tick:
                raise ValueError("Incompatible native response")
            for position in reply["positions"]:
                validate(VEC, position)
            if len(reply["positions"]) != 2 or reply["contacts"] != site["contacts"] + (operation == "meet"):
                raise ValueError("Observation mismatch")
            if operation == "meet" and reply["gestures"] != [2, 2]:
                raise ValueError("Exchange not accepted")
            if operation == "design":
                design = reply["design"]
                validate(interval(1, 5000, "integer"), design["triangles"])
                validate(interval(.01, 1000), design["area"])
                eye = run([self.directory/"navigation"], staging, design["blockers"])
                validate(VEC, eye)
                design["eye"] = eye
                design["mesh"] = hashlib.sha256((folder/"lamps.obj").read_bytes()).hexdigest()
            for key in names:
                path = folder/key
                if path.is_symlink() or (path.exists() and path.stat().st_size > 262144):
                    raise ValueError("Invalid native checkpoint")
                if path.is_file():
                    blobs[key] = base64.b64encode(path.read_bytes()).decode("ascii")
            if not {"cell", "town", "region.db", "view.fvp"} <= blobs.keys():
                raise ValueError("Missing checkpoint")
            return reply
