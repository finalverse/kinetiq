"""A binding is a projection of authenticated events, separate from resident memory."""

from .contract import binding, recipe, check_action, authorize, activate
from kinetiq.ferry.intent import fingerprint


def recover(trial, actor):
    current = binding(trial.world, actor)
    pending = None
    tick = 0
    for event in trial.events():
        if actor not in event["actions"]:
            continue
        tick = event["tick"]
        pending = event["tx"]
        if event["phase"] == "activate":
            current = activate(current, pending, tick, holding=False)
            pending = None
        elif event["phase"] == "suspend":
            current = dict(current, suspended=True, revision=current["revision"] + 1)
            pending = None
    return current, pending, tick


def change(trial, session, phase, tick, tx=None, *, holding=False):
    a = session.actor
    current, pending, last = recover(trial, a)
    if tick < last or type(tick) != int:
        raise ValueError("Old clock")
    if phase == "stage":
        if (
            pending
            or tick > tx["at"]
            or tx != authorize(current, tx["kind"], current["revision"], tx["at"], "owner")
        ):
            raise ValueError("Conflict")
    elif phase == "activate":
        if not pending and tx and current.get("last") == tx["id"]:
            return current
        if not pending or pending != tx:
            raise ValueError("Uncommitted change")
        activate(current, tx, tick, holding=holding)
    elif phase == "suspend":
        if holding or tx or current.get("suspended"):
            raise ValueError("Set down first")
    elif phase != "cancel" or not pending or pending != tx:
        raise ValueError("Unknown transaction")
    item = dict(kind="decide", phase=phase, tick=tick, plan=fingerprint(tx))
    n = trial.n + 1
    event = dict(n=n, tick=tick, phase=phase, tx=tx, actions={a: item})
    trial.append(event, {a: trial.permit(session, "decide", item, n)}, {})
    return recover(trial, a)[0]


def volunteer(current, distance, visible, free):
    form = recipe(current["kind"])
    for action in ("carry", "couple", "guide", "witness"):
        result = check_action(
            form,
            action,
            load=6 if action in ("carry", "couple") else 0,
            distance=distance,
            visible=visible,
            allowed=free and not current.get("suspended"),
        )
        if result["ok"]:
            return action
    return "refuse"
