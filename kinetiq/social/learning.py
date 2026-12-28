"""Eight independent sequences with matched incremental, frozen, reset and permuted memories."""

from copy import deepcopy
from .campaign import layout
from .session import ACTORS, blank, update, evening
from .vault import HOME, run, encode, exclusive
from .audit import inspect
from . import study


def permute(books):
    other = deepcopy(books)
    for entries in other.values():
        for e in entries.values():
            if e["peer"]:
                e["peer"] = ACTORS[(ACTORS.index(e["peer"]) + 1) % 8]
    return other


def series(rig, root=HOME / "learning", create=False):
    rows = []
    if create:
        root.mkdir(mode=0o700)
    for seed in range(4801, 4809):
        for mode in ("incremental", "frozen", "reset", "permuted"):
            books = blank()
            for day in range(1, 9):
                spec = dict(
                    day=day,
                    scope=seed,
                    arm="U11" if mode != "reset" else "U01",
                    mode=mode,
                    layout=layout(seed, day, rig),
                    shock="east" if day >= 5 else None,
                )
                path = root / str(seed) / mode / str(day)
                view = permute(books) if mode == "permuted" else books
                if create and mode != "permuted":
                    run(path, spec, rig, view)
                if mode == "permuted":
                    from .audit import measure

                    frames, lessons = evening(spec, rig, view)
                    r, details = measure(frames, spec, rig)
                else:
                    r, details, lessons = inspect(path, spec, rig, view)
                    frames = details["frames"]
                losses = []
                for a, pick in frames[0]["picks"].items():
                    if lessons[a]["finish"] is not None:
                        losses.append((pick["view"]["estimates"]["finish"]["p"] - lessons[a]["finish"]) ** 2)
                timely = {
                    a for a, v in r["boarded"].items() if v and v <= spec["layout"]["trips"][a]["deadline"]
                }
                rows.append(
                    dict(
                        seed=seed,
                        mode=mode,
                        day=day,
                        loss=losses,
                        choices={a: v["key"] for a, v in frames[0]["picks"].items()},
                        timely=len(timely),
                        helper_miss=len(set(r["helpers"]) - timely),
                        useful=int(r["useful"]),
                        users=len(details["users"]),
                    )
                )
                if mode in ("incremental", "permuted") or (mode == "frozen" and day == 1):
                    update(books, lessons)
                if day in (3, 6) and mode != "permuted":
                    check = path / "snapshot.json"
                    if create:
                        exclusive(check, encode(books))
                    if books != study.read(check):
                        raise ValueError("Memory drift")
                    books = study.read(check)
    if create:
        exclusive(root / "results.json", encode(rows))
    elif rows != study.read(root / "results.json"):
        raise ValueError("Study A mismatch")
    return rows


if __name__ == "__main__":
    series(study.read(HOME / "rig.json"), create=True)
