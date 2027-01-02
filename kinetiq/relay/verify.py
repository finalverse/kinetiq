"""Independent event reader. Never calls the execution loop or a model."""

from math import ceil, isfinite

from .service import digest


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify(record, *, expected=None):
    """Verify event order, decisions, identity, metering and service from raw events.

    A caller with an external header digest can additionally pin the run.
    Hash consistency by itself is not an authorization mechanism.
    """
    h = record["header"]
    task, log = h["task"], record["events"]
    digest(record)  # Reject non-finite numbers anywhere in the record.
    parent = digest(h)
    check(expected is None or expected == parent, "unexpected run")
    check(
        h["schema"] == "kinetiq.relay/1"
        and h["backend"] in ("fixture/1", "mechanism/1"),
        "schema",
    )
    lead, second = task["lead"], task["partner"]
    crew = [lead] + ([second] if second else [])
    names = [a["name"] for a in crew]
    check(len(names) == len(set(names)) and not (task["solo"] and second), "crew")
    busy = dict.fromkeys(names, 0)
    last = busy.copy()
    idx = clock = 0

    def take(kind, duration=None, actors=None):
        nonlocal parent, idx, clock
        check(idx < len(log), "truncated " + kind)
        row = log[idx]
        check(
            row["kind"] == kind and row["parent"] == parent and row["start"] == clock,
            "order",
        )
        check(type(row["end"]) is int and row["end"] >= clock, "clock")
        elapsed = row["end"] - clock
        check(duration is None or duration == elapsed, "duration")
        check(row["active"] == (names if actors is None else actors), "phantom labor")
        check(
            row["id"] == digest({k: v for k, v in row.items() if k != "id"}),
            "event digest",
        )
        idx += 1
        clock, parent = row["end"], row["id"]
        for n in row["active"]:
            busy[n] += elapsed
            last[n] = clock
        return row["data"]

    def stage(kind, person, reserve):
        check(idx < len(log), "missing stage")
        fail = log[idx]["kind"] == "unfit"
        data = take("unfit", 0, []) if fail else take(kind)
        f = data["fit"]
        check(data["actor"] == person["name"], "wrong driver")
        if fail:
            check(data["stage"] == kind, "wrong failed stage")
            if f is None:
                return None
        check(
            (f["actor"], f["body"], f["stage"], f["drawing"])
            == (person["name"], person["body"], kind, h["drawings"][kind]),
            "stale fit",
        )
        c = f["contact"]
        if fail:
            check(not c["passed"], "false no-fit")
            return None
        check(
            c["passed"]
            and c["at"] == f["operator"]["at"]
            and c["steps"] >= 36
            and c["clearance"]["minimum_mm"] > 0
            and not c["clearance"]["incursion"]
            and c["short_mm"] <= 0.001
            and c["wrist_deg"] <= 90
            and c["elbow_deg"] < 165
            and c["axial_slip_mm"] <= 1
            and c["elbow_peak_m_s_at_half_hz"] <= 3
            and all(
                c[k]["samples"] > 0
                and c[k]["worst_frame_p95"] <= 5
                and c[k]["deepest"] <= 8
                for k in ("palm", "pad")
            ),
            "contact",
        )
        check(
            (c["source"] == "fixture" and h["backend"] == "fixture/1")
            or (
                h["backend"] == "mechanism/1"
                and (
                    c["source"] == "cpu"
                    or (c["source"] == "metal" and 0 <= c["gpu_delta_mm"] <= 0.01)
                )
            ),
            "source",
        )
        result = data["result"]
        check(
            data["reserve"] == reserve and isfinite(reserve) and 0.15 <= reserve <= 1,
            "reserve",
        )
        op = f["operator"]
        bound = dict(
            op,
            force=round(op["force"] * (0.5 + 0.5 * reserve)),
            cadence_mhz=round(op["cadence_mhz"] * (0.6 + 0.4 * reserve)),
            stamina=round(op["stamina"] * reserve),
        )
        check(result["input"] == bound, "operator input")
        check(result["seconds"] == clock - log[idx - 1]["start"], "lost kernel seconds")
        if h["backend"] == "mechanism/1":
            check(
                result["energy_in_j"] == result["lost_j"] + result["work_out_j"]
                and min(result[k] for k in ("energy_in_j", "work_out_j", "lost_j"))
                >= 0,
                "energy",
            )
        if not result["done"] or result["failure"] != "ok":
            return None
        travel = [task["haul_mm"], 0, 0] if kind == "haul" else [0, task["lift_mm"], 0]
        check(result["travel_mm"] == travel and result["seconds"] > 0, "travel")
        return result

    def outcome():
        invitation = take("invite", 2)
        duration = task["rehearsal_s"]
        budget = (
            duration + 7 + ceil(task["haul_mm"] / 250) + ceil(task["lift_mm"] / 250)
        )
        answers = {
            a["name"]: (
                "decline"
                if not a["agrees"]
                else "depleted"
                if a["reserve"] < 0.15
                else "return"
                if budget + a["return_s"] > a["appointment_s"]
                else "accept"
            )
            for a in crew
        }
        check(invitation == {"estimate_s": budget, "answers": answers}, "consent")
        if not second and not task["solo"]:
            return "absent"
        if set(answers.values()) != {"accept"}:
            return "declined"
        take("rehearse", duration)
        take("approach", 3)
        start = lead["reserve"] - duration / 600
        if start < 0.15:
            return "spent"
        haul = stage("haul", lead, start)
        if haul is None:
            return "haul_failed"
        if task["support"] is not True or haul.get("grounded") is not True:
            return "no_transfer"
        stamina = log[idx - 1]["data"]["fit"]["operator"]["stamina"]
        check(
            take("rest", 1) == {"mass_g": task["mass_g"], "offset_mm": task["haul_mm"]},
            "rest",
        )
        if record["state"] == "rest":
            return "grounded"
        if task["withdraw_at_rest"]:
            return "withdrawn"
        person = second or lead
        reserve = person["reserve"] - duration / 600
        if not second:
            reserve -= haul["seconds"] / stamina
        if (
            reserve < 0.15
            or clock + 1 + ceil(task["lift_mm"] / 250) + person["return_s"]
            > person["appointment_s"]
        ):
            return "unavailable"
        check(take("accept", 1)["actor"] == person["name"], "handoff")
        if record["state"] == "accept":
            return "assigned"
        return "lifted" if stage("lift", person, reserve) else "lift_failed"

    reason = outcome()
    state = {"grounded": "rest", "assigned": "accept"}.get(reason, "finished")
    if state == "finished":
        check(take("stop", 0, [])["reason"] == reason, "wrong stop")
        prev = 0
        away = reason not in {"absent", "declined"}
        for end in sorted({p["return_s"] for p in crew if p["return_s"] and away}):
            take(
                "return", end - prev, [p["name"] for p in crew if p["return_s"] >= end]
            )
            prev = end
    late = {a["name"]: max(0, last[a["name"]] - a["appointment_s"]) for a in crew}
    ok = reason == "lifted" and clock <= task["due_s"] and not any(late.values())
    check(
        idx == len(log) and state == record["state"] and record["reason"] == reason,
        "unexpected events",
    )
    check(
        record["success"] is ok
        and record["late"] == late
        and record["seconds"] == clock
        and record["busy"] == busy
        and record["labor_s"] == sum(busy.values()),
        "wrong summary",
    )
    return {
        "success": ok,
        "labor_s": sum(busy.values()),
        "seconds": clock,
        "reason": reason,
    }


def panel(rows, keys, arms):
    """Require exactly the requested matched opportunities and no hidden replacements."""
    wanted = {(k, a) for k in keys for a in arms}
    check(len(wanted) == len(keys) * len(arms) and wanted, "empty or repeated design")
    seen = set()
    ids = set()
    totals = {a: {"successes": 0, "labor_s": 0, "n": 0} for a in arms}
    for row in rows:
        pair = row["index"], row["method"]
        r = row["result"]
        task_id = r["header"]["task"]["key"]
        check(
            pair in wanted and pair not in seen and task_id not in ids,
            "invalid assignment",
        )
        check(task_id.endswith(f"/{pair[0]}/{pair[1]}"), "wrong assignment label")
        seen.add(pair)
        ids.add(task_id)
        v = verify(r)
        item = totals[pair[1]]
        item["n"] += 1
        item["successes"] += int(v["success"])
        item["labor_s"] += v["labor_s"]
    check(seen == wanted, "missing assignment")
    return totals
