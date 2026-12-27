"""Exercise the real native pair in two counterfactual branches, retaining only counts."""
import argparse
import json
from pathlib import Path
import resource
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

from kinetiq.native import Bridge
from kinetiq.performer import Performer
from kinetiq.residency import ACTIONS, Harbor, Policy, WORLDS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("native", type=Path)
    parser.add_argument("--gateway", type=Path)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    engine = Performer(args.cache)
    common = (Bridge(args.native), engine, args.gateway)
    timings = {}
    cpu = process_time()

    def session(path):
        return Harbor(path, Policy(WORLDS, ACTIONS), *common)

    def step(host, actions):
        for op in actions.split():
            approval = host.snapshot()["plans"][op]
            start = perf_counter()
            state = host.apply(op, approval)
            timings.setdefault(op, []).append(round((perf_counter()-start)*1000, 2))
        return state

    with TemporaryDirectory() as root:
        a, b = Path(root)/"a", Path(root)/"b"
        h = Harbor.create(a, Policy(WORLDS, ACTIONS), *common)
        entry = step(h, "initialize activate enter")
        copyfile(a, b)
        b.chmod(0o600)
        exchange = step(h, "meet")
        assert [p["pose"] for p in exchange["people"]] == ["nod", "nod"]
        assert exchange["site"]["contacts"] == 1
        first = step(h, "design")
        control = session(b)
        second = step(control, "meet design")
        assert first["site"]["design"] == second["site"]["design"]
        assert first["site"]["mesh"] == second["site"]["mesh"]
        step(control, "decline")
        if args.gateway:
            step(h, "advise")
        step(h, "place")
        h = session(a)
        trial = step(h, "inspect")
        assert trial["site"]["mesh"] == first["site"]["mesh"]
        assert "mesh" not in control.snapshot()["site"]
        result = dict(trial=h.metrics(), control=control.metrics(),
                      advice=trial["site"]["votes"], design=trial["site"]["design"])
        assert result["control"]["trials"] == 0 and result["trial"]["trials"] == 1
        changed = step(h, "suspend restore switch")
        assert changed["people"][0]["selected"] != entry["people"][0]["selected"]
        assert changed["people"][0]["id"] == entry["people"][0]["id"]
        other = step(h, "leave transfer")
        assert other["site"]["contacts"] == 0 and other["site"]["status"] == "empty"
        assert other["site"]["id"] != entry["site"]["id"]
        assert other["people"][0]["selected"] == changed["people"][0]["selected"]
        back = step(session(a), "meet leave transfer")
        assert back["site"]["session"] != entry["site"]["session"]
        assert back["site"]["contacts"] == 1 and back["site"]["mesh"] == first["site"]["mesh"]
        final = step(session(a), "inspect remove leave retire")
        assert not final["plans"] and "mesh" not in final["site"]
        result.update(timings_ms=timings, host_cpu_s=round(process_time()-cpu, 3),
                      peak_host_mib=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss /
                                          (1048576 if sys.platform == "darwin" else 1024), 2),
                      bytes=a.stat().st_size, final_revision=final["revision"])
        print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
