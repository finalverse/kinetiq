"""One shared native edition at each tier. No rendering, rig evaluation or inference."""
import argparse
import json
from pathlib import Path
import resource
import statistics
import tempfile
import time
from uuid import uuid4

from kinetiq.ferry.cell import Cell
from kinetiq.ferry.ledger import Trial
from kinetiq.ferry.intent import rotation


def measure(binary, size):
    actors = [uuid4().hex for _ in range(size)]
    rows = [(True, i, 0) for i in range(size)]
    ticks, last, gaps = [], [0]*size, []
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder)
        t = Trial.create(path/"trial", path/"anchors", actors, {})
        with Cell(binary, t.world, actors) as cell:
            for n in range(1, 129):
                start = time.perf_counter()
                # One scheduled task per tick during overload. The full population is observed.
                who = rotation(size, n)[0]
                gaps.append(n-last[who])
                last[who] = n
                rows[who] = (True, who, n/100)
                projection = cell.project(n, rows)
                t.append(dict(n=n, actions={}, native=projection, slot=who), {}, {})
                ticks.append(1000*(time.perf_counter()-start))
        t.close()
        start = time.perf_counter()
        restored = Trial(path/"trial", path/"anchors", readonly=True)
        duration = time.perf_counter()-start
        assert restored.n == 128 and min(last) and max(gaps) == size
        restored.close()
        return dict(population=size, souls=size<=64, service_gap=max(gaps), vault_bytes=(path/"trial/world").stat().st_size,
                    p50_tick_ms=statistics.median(ticks), total_ms=sum(ticks), p95_tick_ms=statistics.quantiles(ticks,n=100)[94], missed_1s=sum(ms>1000 for ms in ticks),
                    recovery_ms=duration*1000, peak_host=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    peak_child=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary")
    args = parser.parse_args()
    print(json.dumps([measure(args.binary,n) for n in (8,32,128)], indent=2))
