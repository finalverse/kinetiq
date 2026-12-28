"""Rebuild private World Studio directly from authenticated journals."""

import argparse
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
from uuid import uuid4
import webbrowser

from kinetiq.creator import loader
from kinetiq.world import vendor
from kinetiq.lab import server
from kinetiq.crossing.trial import (
    HOME,
    Delegate,
    design,
    inputs,
    run,
    specification,
    study,
    encode,
    fingerprint,
)
from kinetiq.crossing.transfer import ROOT, plan, Journey, verify_roundtrip
from kinetiq.crossing.verify import require, verify, inspect
from .crossing_review import analyze, rewind, renderable


def build_data(folder):
    d, p = inputs()
    rig = d["rig"]
    verify(HOME, folder)
    rows = study.read(folder / "verified.json")["runs"]
    score = study.read(folder / "score.json")
    analysis = analyze(folder)
    worlds = []
    for row in rows:
        spec = specification(row, d, p)
        movie = study.read(folder / f"{row['seq']}.json")["frames"]
        world = renderable(spec, rig, movie)
        other = next(
            r
            for r in rows
            if r["seed"] == row["seed"]
            and r["condition"] == row["condition"]
            and r["arm"] == ("H" if row["arm"][0] == "U" else "U") + row["arm"][1]
        )
        world["report"].update(match=other["seq"], seed=1 + (row["seq"] - 1) // 8)
        worlds.append(world)

    def preview(seq, n, a, k, label):
        spec = specification(rows[seq - 1], d, p)
        frames = study.read(folder / f"{seq}.json")["frames"]
        view = renderable(spec, rig, rewind(spec, rig, frames, n, a, k), True)
        view["report"].update(scratch=label, seed=1 + (seq - 1) // 8)
        return view

    examples = []
    h = analysis["heroes"][0]
    early = preview(h["seq"], h["n"], h["a"], h["key"], "Leave now")
    late = preview(h["seq"], h["n"] + 1, h["a"], h["next"], "Wait 1 s")
    examples.append([early, late])
    for sign in (1, -1):
        x = next((x for x in analysis["swaps"] if x["delta"] * sign > 0), None)
        if x:
            examples.append(
                [
                    preview(x["seq"], x["n"], x["a"], x[key], label)
                    for key, label in [("live", "AI choice"), ("other", "Twin choice")]
                ]
            )
        else:
            examples.append([])
    transfers = []
    schedule = plan(rig)
    require(study.read(ROOT / "schedule.json") == schedule, "Changed transfer design")
    for i, spec in enumerate(schedule, 1):
        j = Journey(ROOT / str(i), readonly=True)
        try:
            frames = verify_roundtrip(j, spec, rig)
            view = renderable(spec, rig, frames, True)
            view["report"].update(case=spec["case"], seed=spec["seed"], seq=i, condition="Inlet")
            transfers.append(view)
        finally:
            j.close()
    return dict(
        worlds=worlds,
        transfers=transfers,
        examples=examples,
        hero=h,
        score=score,
        metrics=analysis["metrics"],
        changes=analysis["swaps"],
    )


def assemble(data):
    rig = inputs()[0]["rig"]
    assets = HOME / "assets"
    obj = (assets / "lamp.obj").read_text()
    require(fingerprint(obj) == rig["lamp"]["mesh"], "Lamp mismatch")
    vertices, triangles = [], []
    for line in obj.splitlines():
        tag, *parts = line.split()
        if tag == "v":
            vertices.append(list(map(float, parts)))
        if tag == "f":
            triangles.extend(vertices[int(i) - 1] for i in parts)
    data.update(
        lamp=triangles,
        rig=rig["bodies"],
        models=[b64encode((assets / f"{i}.glb").read_bytes()).decode() for i in range(8)],
    )
    lib = (
        vendor(Path("_site/vendor/three")) + "\n" + loader(Path("dist/phase5/vendor/GLTFLoader.js")).decode()
    )
    # Reuse the signed v1 pier and skinning without editing the old experience.
    base = Path("kinetiq/ferry.js").read_text()
    stage = base[base.index("const renderer=") : base.index("function inspect()")]
    draw = base[base.index("function draw()") : base.index("function select(")]
    draw = draw.replace("sky.position.copy", "crossPortrait();sky.position.copy")
    js = Path("kinetiq/crossing.js").read_text().replace("/*STAGE*/", stage + draw)
    page = Path("kinetiq/crossing.html").read_text().replace("/*ENGINE*/", lib).replace("/*APP*/", js)
    return page.encode().replace(b"/*DATA*/", encode(data).replace(b"<", b"\\u003c"))


class Lane:
    def __init__(self):
        self.stop = threading.Event()
        self.job = None
        self.status = dict(state="idle")
        self.d, self.p = inputs()
        self.rows = study.freeze(self.p)["runs"]

    def source(self, seq):
        require(type(seq) == int and 1 <= seq <= len(self.rows), "Unknown source")
        return specification(self.rows[seq - 1], self.d, self.p)

    def fork(self, seq, n, actor, choice):
        spec = self.source(seq)
        rig = self.d["rig"]
        _, data = inspect(HOME / "primary" / str(seq), spec, rig)
        frames = data["frames"]
        require(type(n) == int and n in (1, 36, 76) and actor in frames[n - 1]["decisions"], "Not strategic")
        baseline = frames[n - 1]["decisions"][actor]["executed"]
        require(baseline and baseline != choice, "Select a different option")
        views = []
        for k in [baseline, choice]:
            result = rewind(spec, rig, frames, n, actor, k)
            view = renderable(spec, rig, result, True)
            view["report"].update(scratch=k, seed=1 + (seq - 1) // 8)
            views.append(view)
        return views

    def start(self, seq):
        require(not self.job or not self.job.is_alive(), "Busy")
        spec = self.source(seq)
        require(design() == self.d, "Changed runtime")
        spec.update(fork=uuid4().hex)
        path = HOME / "scratch" / spec["fork"]
        self.status = dict(state="running")
        self.stop.clear()

        def work():
            model = None
            try:
                if spec["arm"].startswith("H"):
                    model = Delegate("../ai-gateway")
                run(path, spec, self.d["rig"], HOME / "host/cohort", model, self.stop.is_set)
                _, data = inspect(path, spec, self.d["rig"])
                view = renderable(spec, self.d["rig"], data["frames"])
                view["report"].update(fork=True, seed=1 + (seq - 1) // 8, match=seq)
                self.status = dict(state="stopped") if self.stop.is_set() else dict(state="ready", world=view)
            except InterruptedError:
                self.status = dict(state="stopped")
            except Exception:
                self.status = dict(state="unverified")
            finally:
                if model:
                    model.close()

        self.job = threading.Thread(target=work)
        self.job.start()

    def close(self):
        self.stop.set()
        if self.job:
            self.job.join()


def handle(lane, route, data):
    require(type(data) == dict, "Request")
    if route == "/rewind" and set(data) == {"seq", "n", "actor", "choice"}:
        return lane.fork(**data)
    if route == "/new" and set(data) == {"seq"}:
        lane.start(**data)
    elif route == "/stop" and not data:
        lane.stop.set()
    elif route != "/status" or data:
        raise ValueError
    return lane.status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verb", choices=["build", "open"])
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory(dir=HOME) as tmp:
        content = assemble(build_data(Path(tmp) / "replay"))
    if args.verb == "build":
        (HOME / "Second Crossing.html").write_bytes(content)
        launcher = HOME / "Open Second Crossing.command"
        launcher.write_text(
            '#!/bin/zsh\ncd "$(dirname "$0")/../.." || exit 1\numask 077\nexec .venv/bin/python -m tools.crossing_studio open\n'
        )
        launcher.chmod(0o700)
        return
    lane = Lane()
    app, url = server(content, lane, handle=handle, limit=200)
    with app:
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
