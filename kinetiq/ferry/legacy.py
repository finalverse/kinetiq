"""Read v1 from an operator-selected copy. No transfer of consent, journals or rights."""
from contextlib import closing
from pathlib import Path
import sqlite3

from ..residency import read
from .intent import encode


def migrate_copy(source, destination, policy):
    source, destination = Path(source), Path(destination)
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 8_000_000:
        raise ValueError("Expected a closed local v1 vault")
    with closing(sqlite3.connect(source.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        data = read(db)
    world = data["world"]
    policy.require("read", world)
    policy.require("export", world)
    site = data["sites"][world]
    report = dict(schema="kinetiq.legacy-review/2", source=data["schema"], revision=len(data["events"]),
                  state=data["state"], world=world, contacts=site["contacts"], status=site["status"],
                  tick=site["tick"], occupancy=sum(r["state"] == "resident" for r in site["records"]),
                  positions=[r["position"] for r in site["records"]])
    from ..runtime import write_new
    write_new(destination, encode(report))
    return report
