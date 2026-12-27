"""Last Ferry review and a separate, operator-started disposable trial lane."""

import argparse
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from uuid import uuid4
import webbrowser

from kinetiq.creator import loader
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.planner import Fabric
from kinetiq.ferry.run import load, run_world, specification, study
from kinetiq.lab import server
from kinetiq.world import vendor
from tools.verify_ferry import ANCHORS, PLAN, census, inspect, require


def assemble(root, validated):
    _, d = load(PLAN)
    worlds = study.read(validated / "replay.json")
    require(len(worlds) == 32, "Incomplete review")
    assets = root / "assets"
    obj = (assets / "lamp.obj").read_text()
    require(fingerprint(obj) == d["rig"]["lamp"]["mesh"], "Foreign lamp")
    vertices, triangles = [], []
    for line in obj.splitlines():
        tag, *tokens = line.split()
        if tag == "v":
            vertices.append(list(map(float, tokens)))
        elif tag == "f":
            triangles.extend(vertices[int(i) - 1] for i in tokens)
    payload = dict(
        worlds=worlds,
        rig=d["rig"]["bodies"],
        lamp=triangles,
        models=[b64encode((assets / f"{i}.glb").read_bytes()).decode() for i in range(8)],
    )
    lib = (
        vendor(Path("_site/vendor/three")) + "\n" + loader(Path("dist/phase5/vendor/GLTFLoader.js")).decode()
    )
    page = Path("kinetiq/ferry.html").read_text()
    page = page.replace("/*ENGINE*/", lib).replace("/*APP*/", Path("kinetiq/ferry.js").read_text())
    return page.encode().replace(b"/*DATA*/", encode(payload).replace(b"<", b"\\u003c"))


class Lane:
    """At most one worker. It can only create a fresh trial from a frozen starting layout."""

    def __init__(self, root):
        self.root = root
        self.stop = threading.Event()
        self.job = None
        self.status = dict(state="idle")

    def start(self, seq):
        if type(seq) != int or not 1 <= seq <= 32 or self.job and self.job.is_alive():
            raise ValueError("Busy or unrecognized world")
        p, d = load(PLAN)
        binary = self.root / "host/cohort"
        require(sha256(binary.read_bytes()).hexdigest() == d["native"], "Wrong host")
        row = study.freeze(p)["runs"][seq - 1]
        spec = specification(row, p, d)
        spec["fork"] = uuid4().hex
        path = self.root / "forks" / spec["fork"]
        self.stop.clear()
        self.status = dict(state="running")

        def run():
            model = None
            try:
                if spec["policy"] == "local_ai":
                    model = Fabric(Path("../ai-gateway"))
                run_world(path, ANCHORS, spec, d["rig"], binary, model, self.stop.is_set)
                _, report, frames, *_ = inspect(path, ANCHORS, spec, d["rig"])
                report.update(seed=row["seed"], condition=row["condition"], fork=True)
                self.status = dict(state="ready", world=dict(report=report, frames=frames))
            except InterruptedError:
                self.status = dict(state="stopped")
            except Exception:
                self.status = dict(state="unverified")
            finally:
                if model:
                    model.close()

        self.job = threading.Thread(target=run)
        self.job.start()

    def close(self):
        self.stop.set()
        if self.job:
            self.job.join()


def handle(lane, route, data):
    if not isinstance(data, dict):
        raise ValueError
    if route == "/new" and set(data) == {"seq"}:
        lane.start(data["seq"])
    elif route == "/stop" and not data:
        lane.stop.set()
    elif route != "/status" or data:
        raise ValueError
    return lane.status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verb", choices=["build", "open"])
    parser.add_argument("--root", type=Path, default=Path("dist/phase6"))
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    root = args.root
    html = root / "Last Ferry.html"
    # Verify from the journals for every launch. An exported trace has no authority.
    with TemporaryDirectory(dir=root) as scratch:
        verified = Path(scratch) / "verified"
        census(root, verified)
        content = assemble(root, verified)
    if args.verb == "build":
        html.write_bytes(content)
        start = root / "Open Last Ferry.command"
        start.write_text(
            '#!/bin/zsh\ncd "$(dirname "$0")/../.." || exit 1\numask 077\n'
            "exec .venv/bin/python -m tools.ferry_studio open\n"
        )
        start.chmod(0o700)
        return
    lane = Lane(root)
    # Never grant an exported HTML file access to the worker.
    app, url = server(content, lane, handle=handle, limit=128)
    with app:
        print("Local review. Press Control-C to stop.", flush=True)
        if args.no_open or not webbrowser.open(url):
            print(url, flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            lane.close()


if __name__ == "__main__":
    main()
