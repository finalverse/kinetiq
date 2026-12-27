"""KINETIQ command line. JSON results on stdout, diagnostics on stderr."""

import argparse
import json
from pathlib import Path
import sys

from . import __version__, capabilities, compose, execute, load_shape, ModelError, Perception
from . import PerceptionConfig, preview, ShapeConfig
from .shape import SOURCES, VARIANTS


def parser():
    """Build the local command interface."""
    cli = argparse.ArgumentParser(prog="kinetiq", description="Finalverse KINETIQ")
    cli.add_argument("--version", action="version", version=__version__)
    cli.add_argument("--source", choices=SOURCES, default="http")
    cli.add_argument("--cache-dir", type=Path)
    tasks = cli.add_subparsers(dest="task", required=True)
    tasks.add_parser("capabilities", help="Print capabilities and recipe schema offline")
    inspect = tasks.add_parser("inspect", help="Read the v4 model specification")
    inspect.add_argument("variant", choices=VARIANTS)
    inspect.add_argument("--names", action="store_true")
    run = tasks.add_parser("run", help="Evaluate a Shape recipe on stdin")
    portrait = tasks.add_parser("reconstruct", help="Regress one head from a local portrait")
    portrait.add_argument("image", type=Path)
    for task in (run, portrait):
        task.add_argument("--output", type=Path, help="New .obj, .glb or .npz file")
        task.add_argument("--preview", type=Path, help="New Studio .html file")
    return cli


def _run(args):
    options = dict(source=args.source, cache_dir=args.cache_dir)
    if args.task == "capabilities":
        return capabilities()
    if args.task == "inspect":
        model = load_shape(ShapeConfig(variant=args.variant, **options))
        result = {"variant": args.variant, "major": 4, "vertices": len(model.template_vertex_positions),
                  "triangles": len(model.triangles), "joints": model.num_joints,
                  "identity": model.identity_dim, "expression": model.expression_dim,
                  "rotation_frame": model.rotation_frame.value}
        if args.names:
            result.update(identity_names=list(model.identity_names),
                          expression_names=list(model.expression_names), joint_names=list(model.joint_names))
        return result
    for path, extensions in ((args.output, (".obj", ".glb", ".npz")), (args.preview, (".html",))):
        if path and (path.suffix.lower() not in extensions or path.exists() or not path.parent.is_dir()):
            raise ValueError(f"Choose a new {extensions} file in an existing directory")
    if args.task == "run":
        data = sys.stdin.read(16385)
        if len(data) > 16384:
            raise ValueError("Recipe exceeds 16384 characters")
        project = json.loads(data)
        if isinstance(project, dict) and project.get("schema") == "kinetiq.human/1":
            mesh = compose(project, **options)
        else:
            mesh = execute(project, **options)
    else:
        try:
            import cv2
        except ImportError as exc:
            raise ModelError("Install the image extra to reconstruct portraits.") from exc
        import numpy as np

        if not args.image.is_file() or not 0 < args.image.stat().st_size <= 16 * 1024**2:
            raise ValueError("Use a nonempty local portrait up to 16 MiB")
        try:
            # Read with pathlib so non-ASCII Windows paths survive the native boundary.
            data = np.frombuffer(args.image.read_bytes(), np.uint8)
            bgr = cv2.imdecode(data, cv2.IMREAD_COLOR)
            if bgr is None or bgr.shape[0] * bgr.shape[1] > 12_000_000:
                raise ValueError("Choose a readable portrait up to 12 megapixels")
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        except cv2.error as exc:
            raise ValueError("Could not decode portrait") from exc
        mesh = Perception(PerceptionConfig(**options)).reconstruct(rgb)
    if args.output:
        mesh.save(args.output)
    if args.preview:
        preview(mesh, args.preview)
    return {"schema": "kinetiq.mesh/1", "task": args.task, **mesh.summary()}


def main(argv=None):
    """Return process status without exposing model data in diagnostics."""
    args = parser().parse_args(argv)
    try:
        print(json.dumps(_run(args), allow_nan=False))
    except (ModelError, ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)}), file=sys.stderr)
        return 1
    return 0
