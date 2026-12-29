"""Opt-in creative rehearsal, separate from evaluation. Only an unbound style reaches the UI."""

from kinetiq.forms.campaign import HOME, Delegate, encode, exclusive, preflight, MODEL, PIN

OPTIONS = {"hover": (0, 44), "soar": (1, 61), "drift": (2, 26)}

if __name__ == "__main__":
    preflight()
    task = dict(
        brief="Keep my blue coat edge and two-pulse greeting. Float above the river and help with the lamp.",
        limits="No grip. Survey a lane or signal a partner.",
        options={"hover": "steady", "soar": "fast survey", "drift": "slow signal"},
    )
    path = HOME / "creative"
    path.mkdir()
    exclusive(path / "request.json", encode(task))
    provider = Delegate("../ai-gateway")
    try:
        source, key = provider.choose(
            encode(task), "Pick one Echo design for the visitor. Return the allowed JSON selection.\n"
        )
        if (path / "STOP").exists():
            raise InterruptedError
        exclusive(path / "receipt.json", encode(dict(source=source, model=MODEL, pin=PIN, key=key)))
        print(source, key)
    finally:
        provider.close()
