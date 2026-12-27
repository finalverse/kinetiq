"""Synthetic arithmetic and protocol tests only. No claimed KINETIQ run data."""
import collections
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from kinetiq.ferry import study as f


def h(s):
    return hashlib.sha256(str(s).encode()).hexdigest()


class TestStudy(unittest.TestCase):
    def setUp(self):
        self.p = f.plan()
        self.p["design_sha256"] = h("test only")
        for b in self.p["blocks"]:
            b.update(initial_sha256=h(("start", b["seed"])), deadlines=f.by_actor(80))
        self.r = f.freeze(self.p)
        self.rows = self.r["runs"]

    def make_complete(self):
        for x in self.rows:
            x.update(status="complete", end_tick=120, integrity="checked", evidence_sha256=h(x["seq"]))
            n = 4
            if x["policy"] == "local_ai":
                x.update(attempts=f.by_actor(3), accepted=f.by_actor(2))
                n += 1 if x["condition"] == "calm" else -1
            x["arrivals"] = {k: 80 if i < n else 81 for i, k in enumerate(f.RESIDENTS)}

    def invalid(self):
        with self.assertRaises(ValueError):
            f.score(self.p, self.r)

    def test_balanced_order(self):
        for i in range(4):
            arms = collections.Counter(tuple(b["order"][i].values()) for b in self.p["blocks"])
            self.assertEqual(arms, {k: 2 for k in f.ARMS})
        self.assertEqual(sum(b["closure_side"] == "west" for b in self.p["blocks"]), 4)
        self.assertEqual(len(self.rows), 32)

    def test_inclusive_deadline_and_differences(self):
        self.make_complete()
        out = f.score(self.p, self.r)
        self.assertEqual(out["model_attempts"], 384)
        self.assertEqual(out["accepted_model_choices"], 256)
        self.assertEqual(out["contrasts"]["calm"]["mean_delta_pp"], 12.5)
        self.assertEqual(out["contrasts"]["closure"]["losses"], 8)
        self.assertEqual(out["closure_minus_calm_delta_pp"], -25)
        self.assertEqual(out["trip_bounds"]["calm/utility"]["minimum_verified_on_time"], 32)

    def test_no_ai_choices_is_visible(self):
        self.make_complete()
        for x in self.rows:
            x.update(attempts=f.by_actor(0), accepted=f.by_actor(0))
        out = f.score(self.p, self.r)
        self.assertEqual(out["accepted_model_choices"], 0)
        self.assertEqual(out["live_choice_coverage"][0]["actors_with_accepted_choice"], 0)

    def test_incomplete_study(self):
        out = f.score(self.p, self.r)
        self.assertNotIn("contrasts", out)
        self.assertEqual(out["trip_bounds"]["closure/utility"]["upper_including_unknown"], 64)

    def test_process_loss_retains_denominator(self):
        self.make_complete()
        self.rows[0].update(status="interrupted", end_tick=91)
        out = f.score(self.p, self.r)
        self.assertEqual(len(out["unresolved"]), 1)
        self.assertEqual(out["trip_bounds"]["calm/utility"]["scheduled_trips"], 64)
        self.assertEqual(out["trip_bounds"]["calm/utility"]["upper_including_unknown"], 36)
        self.assertNotIn("contrasts", out)

    def test_failed_integrity(self):
        self.make_complete()
        self.rows[0]["integrity"] = "failed"
        self.assertEqual(f.score(self.p, self.r)["verified_worlds"], 31)

    def test_dropped_world(self):
        self.rows.pop()
        self.invalid()

    def test_swap_rows(self):
        self.rows.reverse()
        self.invalid()

    def test_unexpected_fields(self):
        self.rows[0]["private_prompt"] = "canary"
        self.invalid()

    def test_changed_deadlines(self):
        self.p["blocks"][0]["deadlines"]["A"] += 1
        self.invalid()

    def test_reused_evidence(self):
        self.make_complete()
        self.rows[1]["evidence_sha256"] = self.rows[0]["evidence_sha256"]
        self.invalid()

    def test_actor_coverage(self):
        self.make_complete()
        self.rows[1]["arrivals"].pop("A")
        self.invalid()

    def test_wrong_initial_state(self):
        self.rows[1]["initial_sha256"] = h("different")
        self.invalid()

    def test_after_end_or_bool(self):
        for tick in [121, True, 0, 1.5]:
            self.make_complete()
            self.rows[1]["arrivals"]["B"] = tick
            self.invalid()

    def test_mixed_controller(self):
        for field in ("overrides", "fallback_choices"):
            self.make_complete()
            self.rows[1][field] = 1
            self.invalid()
            self.rows[1][field] = 0

    def test_excess_calls_or_choices(self):
        for n, a in ((4, 0), (2, 3), (True, 1)):
            self.make_complete()
            self.rows[1]["attempts"]["C"] = n
            self.rows[1]["accepted"]["C"] = a
            self.invalid()

    def test_utility_model_invocation(self):
        self.make_complete()
        self.rows[0]["attempts"]["A"] = 1
        self.invalid()

    def test_duplicate_key_and_nonfinite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            for sample in ('{"a":1,"a":2}', '{"a":NaN}'):
                path.write_text(sample)
                with self.assertRaises(ValueError):
                    f.read(path)

    def test_cli_and_template(self):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            self.assertEqual(f.main(["plan"]), 0)
        self.assertEqual(json.loads(buf.getvalue()), f.read(Path(__file__).with_name("protocol.template.json")))
        with tempfile.TemporaryDirectory() as tmp:
            p, r = str(Path(tmp)/"p"), str(Path(tmp)/"r")
            Path(p).write_text(json.dumps(self.p))
            with contextlib.redirect_stdout(io.StringIO()) as stream:
                self.assertEqual(f.main(["freeze", p]), 0)
            Path(r).write_text(stream.getvalue())
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(f.main(["score", p, r]), 2)
                self.make_complete()
                Path(r).write_text(json.dumps(self.r))
                self.assertEqual(f.main(["score", p, r]), 0)


if __name__ == "__main__":
    unittest.main()
