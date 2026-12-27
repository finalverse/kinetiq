"""Local sessions with bounded memory, independent steps and opaque mesh handles."""
from collections import deque
import hashlib
import json
import os
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Lock
from uuid import uuid4

from jsonschema import Draft202012Validator
import numpy as np

from . import __version__
from .checkpoints import LocalPerception, PINS, local_shape
from .human import compose, quality
from .registry import registry
from .shape import ModelError, VARIANTS
from .studio import preview

TOOLS = {item["id"]: item for item in registry()}


class JobError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode()).hexdigest()


def portrait(path, consent):
    """Operator-only input. Restrict the formats and decode before accepting jobs."""
    if consent is not True:
        raise JobError("denied", "The operator must grant local portrait processing.")
    from PIL import Image
    path = Path(path)
    if not path.is_file() or path.stat().st_size > 16 * 1024**2:
        raise ValueError("Choose a local JPEG or PNG under 16 MiB")
    with Image.open(path, formats=("JPEG", "PNG")) as image:
        if image.width * image.height > 12_000_000 or getattr(image, "n_frames", 1) != 1:
            raise ValueError("Choose one frame up to 12 megapixels")
        return np.array(image.convert("RGB"))


class Session:
    """A trusted caller owns both directories. Create one session per client."""

    def __init__(self, output, *, cache=None, image=None, consent=False):
        self._rgb = None if image is None else portrait(image, consent)
        self._cache = Path(cache or Path.home() / ".cache/gnm").resolve()
        self.directory = Path(output).resolve()
        if self.directory.is_relative_to(self._cache):
            raise ValueError("Keep artifacts outside the model cache")
        self.directory.mkdir(mode=0o700, exist_ok=False)
        self._lock = Lock()
        self._meshes = {}
        self._models = {}
        self._camera = None
        self._files = 0
        self.history = deque(maxlen=128)

    def _model(self, variant):
        if variant not in self._models:
            self._models[variant] = local_shape(self._cache, variant)
        return self._models[variant]

    def _perception(self):
        if self._rgb is None:
            raise JobError("denied", "No portrait granted. Ask the operator for a new session.")
        if self._camera is None:
            self._camera = LocalPerception(self._cache, self._model("head"))
        return self._camera

    def call(self, name, arguments, *, cancelled=lambda: False):
        """Run one checked step. Cooperatively cancel before committing any output."""
        if not self._lock.acquire(blocking=False):
            raise JobError("busy", "Retry after the current step.")
        event = {"job": uuid4().hex, "state": "running"}
        self.history.append(event)
        try:
            if not isinstance(name, str) or name not in TOOLS:
                raise JobError("invalid", "Use a registered tool.")
            event["tool"] = name
            spec = TOOLS[name]
            body = json.dumps(arguments, allow_nan=False).encode()
            if len(body) > 16384:
                raise JobError("limit", "Keep tool arguments within 16384 bytes.")
            args = json.loads(body)
            error = next(Draft202012Validator(spec["inputSchema"]).iter_errors(args), None)
            if error:
                raise JobError("invalid", f"Check {name} input against {error.validator}.")
            event["input_sha256"] = _digest(args)

            def check():
                if cancelled():
                    raise JobError("cancelled", "Step cancelled. Earlier artifacts remain available.")

            check()
            result = self._step(name, args, event, check)
            Draft202012Validator(spec["outputSchema"]).validate(result)
            json.dumps(result, allow_nan=False)
            event["state"] = "completed"
            return result
        except JobError as exc:
            event["state"] = "cancelled" if exc.code == "cancelled" else "failed"
            raise
        except (ValueError, TypeError, RecursionError, OverflowError) as exc:
            raise JobError("invalid", "Check model names, values, frame and portrait quality.") from exc
        except (ImportError, ModelError, OSError, RuntimeError) as exc:
            raise JobError("unavailable", "Check installed extras, pinned cache and output directory.") from exc
        finally:
            if event["state"] == "running":
                event["state"] = "failed"
            self._lock.release()

    def _step(self, name, args, event, check):
        if name == "models":
            return dict(variants=list(VARIANTS), preview=["body"], portrait=self._rgb is not None)
        if name in ("load", "inspect"):
            m = self._model(args["variant"])
            check()
            if name == "load":
                return dict(variant=args["variant"], rotation_frame=m.rotation_frame.value,
                            joints=m.num_joints)
            return dict(identity=list(m.identity_names), expression=list(m.expression_names),
                        joints=list(m.joint_names))
        if name == "analyze":
            points = self._perception().landmarks(self._rgb)
            check()
            return dict(width=self._rgb.shape[1], height=self._rgb.shape[0],
                        landmarks=len(points.image_coordinates[0]))
        if name in ("generate", "reconstruct", "perform", "sequence"):
            if len(self._meshes) >= 8:
                raise JobError("limit", "Eight meshes retained. Start a new session.")
            extras = {}
            if name in ("perform", "sequence"):
                from .performer import Performer
                if not hasattr(self, "_performer"):
                    self._performer = Performer(loader=self._model)
                if name == "sequence":
                    from .runtime import Runtime, project
                    doc = project(args["profile"])
                    actor = Runtime(dict(doc, cues=args["cues"])).initialize(self._performer)
                    sample = actor.sample(args["phase"]*actor.duration)
                else:
                    sample = self._performer.bind(args["profile"]).at(args["phase"])
                if sample.state["validation"]["status"] != "pass":
                    raise JobError("invalid", "Facial registration failed the held-out check.")
                mesh, source, variant = sample.mesh, "generated", "body"
                extras["state"] = sample.state
            elif name == "generate":
                mesh = compose(args, model=self._model(args["variant"]))
                source, variant = "generated", args["variant"]
            else:
                mesh = self._perception().reconstruct(self._rgb)
                source, variant = "reconstructed", "head"
            check()
            handle = uuid4().hex
            info = dict(source=source, variant=variant, preview=variant == "body",
                        version="4.0", units="m", frame=mesh.frame, job=event["job"],
                        input_sha256=event["input_sha256"], checkpoint_manifest_sha256=_digest(PINS))
            self._meshes[handle] = mesh, info
            return dict(mesh=handle, **mesh.summary(), **extras)
        if args["mesh"] not in self._meshes:
            raise JobError("invalid", "Use a mesh returned by this session.")
        mesh, info = self._meshes[args["mesh"]]
        if name == "validate":
            return quality(mesh)
        if name == "evaluate":
            if info["source"] != "reconstructed":
                raise JobError("invalid", "Only a reconstructed Head has a portrait reference.")
            result = self._perception().agreement(self._rgb, mesh)
            check()
            return result
        if name not in ("export", "visualize"):
            raise JobError("invalid", "Unknown operation.")
        if self._files >= 16:
            raise JobError("limit", "Start a new session after 16 exports.")
        ext = args["format"] if name == "export" else "html"
        target = self.directory / (event["job"] + "." + ext)
        receipt = target.with_suffix(".json")
        with TemporaryDirectory(dir=self.directory) as tmp:
            staged = Path(tmp) / target.name
            if ext == "html":
                preview(mesh, staged)
            else:
                mesh.save(staged)
            with staged.open("rb") as stream:
                result = dict(file=target.name, frame=mesh.frame, bytes=staged.stat().st_size,
                              sha256=hashlib.file_digest(stream, "sha256").hexdigest())
            metadata = Path(tmp) / receipt.name
            with metadata.open("x", encoding="utf8") as stream:
                json.dump(dict(schema="kinetiq.asset/1", package=__version__, asset=result,
                               provenance=info), stream, indent=2)
            check()
            # Publish a complete payload first. The receipt is the commit marker.
            os.link(staged, target)
            try:
                os.link(metadata, receipt)
            except OSError:
                target.unlink()
                raise
        self._files += 1
        return result

    def review(self, project=None, *, progress=lambda *_: None, cancelled=lambda: False):
        """Compose or reconstruct, inspect and hand off. Each completed stage is reusable."""
        if project is not None:
            from .human import validate
            validate(project)
        results = {}
        steps = ["load", "generate"] if project is not None else ["analyze", "reconstruct"]
        steps += ["validate"] + (["evaluate"] if project is None else []) + ["visualize", "export"]
        for i, name in enumerate(steps):
            if name == "load":
                args = {"variant": project["variant"]}
            elif name == "generate":
                args = project
            elif name in ("analyze", "reconstruct"):
                args = {}
            else:
                args = {"mesh": results["generate" if project is not None else "reconstruct"]["mesh"]}
                if name == "export":
                    args["format"] = "glb"
            results[name] = self.call(name, args, cancelled=cancelled)
            progress(name, i+1, len(steps))
        return results
