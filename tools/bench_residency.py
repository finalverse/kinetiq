"""Throughput of isolated native steps, excluding body generation, browser and SQLite host."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from time import perf_counter

from kinetiq.being import new_id
from kinetiq.native import Bridge
from kinetiq.residency import edition


def benchmark(path):
    bridge = Bridge(path)

    def isolated(_):
        site = edition()
        site["visits"] = 1
        keys = [new_id(), new_id()]
        for op in ("enter", "meet", "design", "decline", "leave"):
            obs = bridge.step(site, keys, op, op != "leave")
            site.update(tick=obs["tick"], contacts=obs["contacts"])
            if op == "design":
                mesh = obs["design"]["mesh"]
        assert site["contacts"] == 1 and site["tick"] == 5
        return mesh

    results = []
    for concurrency in (1, 2, 4):
        start = perf_counter()
        with ThreadPoolExecutor(concurrency) as pool:
            assert len(set(pool.map(isolated, range(12)))) == 1
        elapsed = perf_counter()-start
        results.append(dict(concurrency=concurrency, editions=12, steps=60,
                            wall=round(elapsed, 3), stepsPerSecond=round(60/elapsed, 2)))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("native")
    print(json.dumps(benchmark(parser.parse_args().native), indent=2))
