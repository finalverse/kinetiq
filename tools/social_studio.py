"""Build a private portable review or serve disposable trials on a loopback host."""

import argparse
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import webbrowser
from uuid import uuid4
from kinetiq.creator import loader
from kinetiq.world import vendor
from kinetiq.lab import server
from kinetiq.social.campaign import HOME, design, inputs, verify, study, inspect, Delegate, run, digest
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.crossing.verify import require
from .social_review import context, result, fork, analyze


def render(spec, frames, label=None):
    # Allowlist. No per-peer estimates, history records, evidence IDs or tokens.
    movie = []
    for e in frames:
        f = e["frame"]
        decisions = {}
        for a, r in e["picks"].items():
            v = r["view"]
            view = {
                k: v[k]
                for k in ("last", "walk", "release", "finish", "exit", "queue", "done", "grip", "approach")
                if k in v
            }
            view["confidence"] = {
                k: [q["p"], q["sd"], q["n"]]
                for k, q in v["estimates"].items()
                if k in ("finish", "renew", "selected")
            }
            decisions[a] = dict(
                view, source="fork" if r.get("fork") else r["source"], key=r["key"], twin=r["twin"]
            )
        terms = e["terms"]
        movie.append(
            dict(
                people=f["people"],
                light=f["light"],
                closed=f["closed"],
                notes=f["notes"],
                contact=max(f["contact"], default=None),
                decisions=decisions,
                terms={
                    k: terms[k] for k in ("old", "next", "kind", "proposer", "by", "exit", "steps", "until")
                }
                if terms
                else None,
                answers={a: {k: b[k] for k in ("accept", "eta", "due")} for a, b in e["answers"].items()},
            )
        )
    report = result(spec, frames)
    report.update(seed=1 + (spec["seq"] - 1) // 16, scratch=label)
    return dict(report=report, frames=movie)


def build_data(root):
    d, p = inputs()
    verify(HOME / "primary", root)
    rows = study.read(root / "results.json")["runs"]
    analysis = analyze(root)
    examples = analysis["examples"]
    worlds = []
    rig = d["rig"]
    for r in rows:
        spec, books = context(r, p, rig)
        movie = study.read(root / f"{r['seq']}.json")["frames"]
        view = render(spec, movie)
        peer = next(
            x
            for x in rows
            if x["seed"] == r["seed"]
            and x["condition"] == r["condition"]
            and x["arm"][1:] == r["arm"][1:]
            and x["arm"] != r["arm"]
        )
        view["report"]["match"] = peer["seq"]
        worlds.append(view)
    branches = {}
    for name in ("gain", "harm", "boundary", "change", "memory"):
        if name not in examples:
            continue
        e = examples[name]
        n, seq, a = e["n"], e["seq"], e["a"]
        spec, books = context(rows[seq - 1], p, rig)
        movie = study.read(root / f"{seq}.json")["frames"]
        if name == "boundary":
            pair = [
                render(spec, fork(spec, rig, books, movie, i, a, "drop"), f"Exit {i}s") for i in (n, n + 1)
            ]
        else:
            mask = name in ("change", "memory")
            alt = fork(spec, rig, books, movie, n, a, "mask" if mask else "swap", e.get("alternative"))
            pair = [render(spec, movie, "Recorded"), render(spec, alt, "No past" if mask else "Twin")]
        branches[name] = pair
    return dict(
        worlds=worlds,
        examples=examples,
        branches=branches,
        score=study.read(root / "score.json"),
        hero=examples.get("regrip", examples["memory"]),
    )


def assemble(data):
    rig = inputs()[0]["rig"]
    assets = HOME / "assets"
    require(all(digest(assets / k) == v for k, v in inputs()[0]["assets"].items()), "Asset mismatch")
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
    draw = draw.replace(
        'i!==-1&&l.status!=="approach"', 'i!==-1&&l.status!=="approach"&&(t%1===0||g.light.crew[i]===a)'
    )
    require(draw.count("pose(id,t,") == 1, "Changed rig adapter")
    draw = draw.replace("pose(id,t,", "groundedPose(id,t,")
    draw = draw.replace("sky.position.copy", "crossPortrait();sky.position.copy")
    js = Path("kinetiq/before.js").read_text().replace("/*STAGE*/", stage + draw)
    page = Path("kinetiq/before.html").read_text().replace("/*ENGINE*/", lib).replace("/*APP*/", js)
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
        return context(self.rows[seq - 1], self.p, self.d["rig"])

    def start(self, seq):
        require(not self.job or not self.job.is_alive(), "Busy")
        spec, books = self.source(seq)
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
                run(path, spec, self.d["rig"], books, model, cancel=self.stop.is_set)
                _, data, _ = inspect(path, spec, self.d["rig"], books)
                view = render(spec, data["frames"])
                view["report"].update(fork=True, seed=1 + (seq - 1) // 16, match=seq)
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

    target = HOME / "Review.html"
    if args.verb == "build":
        with TemporaryDirectory(dir=HOME) as tmp:
            content = assemble(build_data(Path(tmp) / "replay"))
        target.write_bytes(content)
        (HOME / "review.sha256").write_text(digest(target))
        launcher = HOME / "Open Before You Let Go.command"
        launcher.write_text(
            '#!/bin/zsh\ncd "$(dirname "$0")/../.." || exit 1\numask 077\nexec .venv/bin/python -m tools.social_studio open\n'
        )
        launcher.chmod(0o700)
        return
    require(digest(target) == (HOME / "review.sha256").read_text(), "Rebuild review")
    content = target.read_bytes()
    (HOME / "scratch").mkdir(exist_ok=True)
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
