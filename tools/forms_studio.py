"""Read-only River review. Build from the verified editions without provider or world writes."""

from pathlib import Path
from base64 import b64encode
from kinetiq.creator import loader
from kinetiq.world import vendor
from kinetiq.forms.campaign import HOME, inputs, study, digest, inspect, spec_for
from kinetiq.forms.session import evening, blank
from kinetiq.forms.controls import demo, control
from kinetiq.ferry.intent import fingerprint, encode
from kinetiq.crossing.verify import require
from .social_review import result, fork, sample


def movie(spec, frames, title, focus, who):
    report = result(spec, frames)
    report.update(title=title, focus=focus, who=who)
    out = []
    for e in frames:
        f = e["frame"]
        out.append(
            dict(
                people=f["people"],
                light=f["light"],
                closed=f["closed"],
                forms=f.get("forms", {}),
                after=f["after"],
                support="ground" if not f["contact"] or f["after_status"] == "approach" else "hands",
                notes=[v[:2] if v[0] == "activate" else v for v in f["notes"]],
                picks={a: [v["source"], v["key"]] for a, v in e["picks"].items()},
                window={a: v["last"] for a, v in e.get("windows", {}).items()},
            )
        )
    return dict(report=report, frames=out)


def lesson(seed, day, kind, rig):
    from kinetiq.forms.session import update

    books = blank()
    for d in range(1, day + 1):
        path = HOME / "lessons" / str(seed) / str(d) / kind
        spec = study.read(path / "spec.json")["initial"]["spec"]
        row, data, l = inspect(path, spec, rig, books)
        if kind == "updating" or kind == "frozen" and d == 1:
            update(books, l)
    return spec, data["frames"], row


def build_data():
    d, p = inputs()
    rig = d["rig"]
    src = HOME.parent / "phase8"
    spec = study.read(src / "primary/49/spec.json")["initial"]["spec"]
    books = study.read(src / "warm/3/checkpoint.json")["books"]
    old = study.read(HOME / "old8/49.json")["frames"]
    hypothetical = fork(spec, rig, books, old, 17, "E", "swap", "finish")
    worlds = [
        movie(spec, old, "History · The occupied grip", 26, "E"),
        movie(spec, hypothetical, "What if · E stays", 17, "E"),
    ]
    assert [w["report"]["timely"] for w in worlds] == [2, 5]
    outcomes = []
    for seed, day, kind, title, focus, actor in [
        (6504, 2, "updating", "Learning study · A volunteer", 9, "F"),
        (6504, 5, "frozen", "Learning study · The closure", 36, "E"),
    ]:
        s, f, r = lesson(seed, day, kind, rig)
        worlds.append(movie(s, f, title, focus, actor))
    worlds.append(movie(dict(control(rig), seq=0), demo(rig), "Engineered · Clear exit", 12, "E"))
    rows = study.read(HOME / "verified/results.json")["runs"]
    ms = []
    margins = []
    answers = []
    examples = {}
    forks = []
    for r in rows:
        n = r["seq"]
        i = (n - 1) // 12
        path = HOME / "primary" / str(n)
        spec = spec_for(r, p["blocks"][i], rig, (HOME / "evaluated.sha").read_text().strip())
        books = study.read(HOME / "warm" / str(i) / "checkpoint.json")["books"]
        check, data, _ = inspect(path, spec, rig, books)
        require(all(r[k] == v for k, v in check.items()), "Row drift")
        f = data["frames"]
        require(data == study.read(HOME / "verified" / f"{n}.json"), "Movement drift")
        margins.extend(v for v, n0 in data["margins"])
        focus = next((e for e in f if e["n"] > 1 and e["n"] <= 17 and e["picks"]), f[0])
        a = next(iter(focus["picks"]))
        name = f"{n:03}  ·  {r['arm']}  /  {r['traffic']}  /  {r['form']}"
        item = movie(spec, f, name, focus["n"], a)
        item["report"].update(form=r["form"], block=i)
        worlds.append(item)
        for e in f:
            if e["answers"]:
                answers.append([n, [a for a, v in e["answers"].items() if not v["accept"]]])
                examples.setdefault("refusal", n)
            if any(v[0] == "occupied" for v in e["frame"]["notes"]):
                examples.setdefault("blocked", n)
            for actor, v in e["picks"].items():
                if v["source"] == "live":
                    ms.append(v["ms"])
                if not v["changed"]:
                    continue

                def substitute(a, raw):
                    q = e["picks"][a]
                    return "live", q["twin"] if a == actor else q["key"], 0

                alt, _ = evening(spec, rig, books, substitute)
                require(all(x["frame"] == y["frame"] for x, y in zip(f[: e["n"] - 1], alt)), "Prefix")
                twin = movie(spec, alt, f"What if · {n} / {actor} chooses {v['twin']}", e["n"], actor)
                item["report"].update(alt=5 + len(rows) + len(forks), who=actor)
                forks.append(twin)
                delta = item["report"]["timely"] - twin["report"]["timely"]
                examples.setdefault("gain" if delta > 0 else "harm" if delta < 0 else "tie", n)
                outcomes.append(
                    [
                        n,
                        actor,
                        v["key"],
                        v["twin"],
                        delta,
                        item["report"]["misses"],
                        twin["report"]["misses"],
                    ]
                )
    stats = dict(
        calls=sample(ms),
        queue_s=sample([study.read(x) for x in (HOME / "primary").glob("queue-*")]),
        minimum=min(margins),
        refusals=answers,
        changed=outcomes,
        examples=examples,
    )
    (HOME / "review-stats.json").write_bytes(encode(stats))
    return dict(worlds=worlds + forks, examples=examples, hero=dict(seq=1, a="E", n=26))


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
        vendor(Path("_site/vendor/three"))
        + "\n"
        + loader(Path("dist/phase5/vendor/GLTFLoader.js")).decode()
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
    draw = draw.replace("body.visible=!arrived;", "body.visible=!arrived && f.forms[a]!=='echo';")
    draw = draw.replace("light.position.set(load", "fly(f,g);light.position.set(load")
    legacy = Path("kinetiq/before.js").read_text()
    legacy = legacy[: legacy.index("const describe")].replace("/*STAGE*/", stage + draw)
    from .forms_idea import OPTIONS, PIN

    receipt = HOME / "creative/receipt.json"
    if receipt.exists() and not (receipt.parent / "STOP").exists():
        idea = study.read(receipt)
        if idea["pin"] == PIN and idea["source"] == "live":
            data["idea"] = OPTIONS[idea["key"]]

    js = legacy + Path("kinetiq/ward09.js").read_text() + "\n" + Path("kinetiq/promise.js").read_text()
    page = Path("kinetiq/promise.html").read_text().replace("/*ENGINE*/", lib).replace("/*APP*/", js)
    return page.encode().replace(b"/*DATA*/", encode(data).replace(b"<", b"\\u003c"))


if __name__ == "__main__":
    (HOME / "Review.html").write_bytes(assemble(build_data()))
