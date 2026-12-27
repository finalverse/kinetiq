"""KINETIQ World Studio. Private, synthetic and local to one operator."""
import argparse
import base64
from importlib.resources import files
import json
from pathlib import Path
import re
import sqlite3
import webbrowser

from .being import package, verify_package
from .connect import glb
from .creator import loader
from .lab import server
from .native import Bridge
from .performer import Performer
from .residency import ACTIONS, WORLDS, Harbor, Policy
from .runtime import Runtime, write_new
from .state import digest
from .world import vendor


def page(scripts, asset):
    resources = files("kinetiq")
    template = resources.joinpath("harbor.html").read_text("utf8")
    return (template.replace("/* APP */", resources.joinpath("harbor.js").read_text("utf8"))
            .replace("/* LIB */", vendor(scripts)+"\n"+loader(asset).decode("utf8"))).encode()


def take_key(project):
    return digest({k: project[k] for k in ("profile", "cues", "manifest", "garment")})


# Deliberately narrow natural language. A match focuses a review button only.
DIRECTIONS = {
    "enter": r"(enter|join) (the )?(pier|world|inlet)",
    "meet": r"(say hello|greet each other|introduce iris and ren)",
    "design": r"(design|propose|preview) (the )?(pier )?(lights|lamps)",
    "advise": r"(ask|consult) (the )?(local ai|residents)",
    "place": r"(place|approve) (the )?(lamps|trial)",
    "leave": r"leave( the (pier|world|inlet))?",
    "switch-ren": r"switch ren[\x27’]s (body|form)",
    "switch": r"switch iris['’]s (body|form)",
}


def direction(text, plans):
    if not isinstance(text, str) or not 1 <= len(text) <= 100:
        raise ValueError("Use one short direction")
    words = " ".join(text.lower().strip().rstrip(".!").split())
    for action, pattern in DIRECTIONS.items():
        if action in plans and re.fullmatch(pattern, words):
            return action
    raise ValueError("Unknown or unavailable request")


class Studio:
    def __init__(self, host):
        self.host = host
        self.cache = {}

    def view(self):
        state = self.host.snapshot()
        for person in state["people"]:
            p = person.pop("project")
            person.update(key=take_key(p), palette=p["profile"]["palette"], suit=p["garment"])
            person["cognition"] = "Offline" if person["cognition"] == "offline" else "SOULS"
        state["canExport"] = self.host.policy.allows("export", state["world"])
        state["metrics"] = self.host.metrics()
        state["access"] = "read" if self.host.policy.actions <= {"read", "export"} else "operator"
        # Project the result, never the staging blobs, journal references or session handles.
        for person in state["people"]:
            for field in ("id", "selected"):
                del person[field]
        site = state["site"]
        site["records"] = [{"position": row["position"]} for row in site["records"]]
        site.pop("session", None)
        del site["id"]
        return state

    def performance(self, p):
        key = take_key(p)
        if key not in self.cache:
            if len(self.cache) >= 4:
                self.cache.pop(next(iter(self.cache)))
            actor = Runtime(p).initialize(self.host.engine)
            try:
                self.cache[key] = glb(actor)
            finally:
                actor.transition("destroy")
        return self.cache[key]

    def handle(self, path, args):
        if path == "/view" and args == {}:
            return self.view()
        if path == "/suggest" and isinstance(args, dict) and set(args) == {"text"}:
            return {"op": direction(args["text"], self.host.snapshot()["plans"])}
        if path == "/apply" and isinstance(args, dict) and set(args) == {"op", "approval"}:
            if not all(isinstance(v, str) for v in args.values()):
                raise ValueError
            try:
                self.host.apply(args["op"], args["approval"])
            except sqlite3.Error as error:
                raise RuntimeError("Vault unavailable") from error
            return self.view()
        if path in ("/body", "/save") and isinstance(args, dict) and set(args) == {"slot", "key"}:
            state = self.host.snapshot()
            if type(args["slot"]) is not int or args["slot"] not in (0, 1):
                raise ValueError("Invalid resident")
            p = state["people"][args["slot"]]["project"]
            if args["key"] != take_key(p):
                raise PermissionError("Stale preview")
            if path == "/body":
                return {"data": base64.b64encode(self.performance(p)).decode("ascii")}
            self.host.policy.require("export", state["world"])
            folder = self.host.path.parent/"exports"
            folder.mkdir(mode=0o700, exist_ok=True)
            target = folder/("take-"+take_key(p)[:16])
            presets = [package(p, kind) for kind in ("movement", "wardrobe")]
            for preset in presets:
                verify_package(preset, p)
            payload = self.performance(p)
            self.host.policy.require("export", state["world"])
            target.mkdir(mode=0o700, exist_ok=False)
            write_new(target/"Performance.glb", payload)
            write_new(target/"Presets.json", json.dumps(presets, indent=2).encode())
            return {"saved": "exports/"+target.name}
        raise ValueError("Unknown operation")


def handle(studio, path, args):
    try:
        return studio.handle(path, args)
    except sqlite3.Error as e:
        raise RuntimeError("Vault unavailable") from e


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    parser.add_argument("--native", required=True, type=Path)
    parser.add_argument("--loader", required=True, type=Path)
    parser.add_argument("--scripts", type=Path, default=Path("_site/vendor/three"))
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--gateway", type=Path, help="Enable optional local Fabric consultations")
    parser.add_argument("--creator", type=Path, help="Initialize Iris with a Creator project's profile only")
    parser.add_argument("--export", action="store_true", help="Permit saving local review assets")
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument("--one-world", action="store_true")
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args()
    html = page(args.scripts, args.loader)
    engine = Performer(args.cache)
    ops = {"read"} if args.read_only else ACTIONS - {"export", "retire"}
    policy = Policy(["Pier"] if args.one_world else WORLDS, ops | ({"export"} if args.export else set()))
    path = args.directory/"residency.sqlite"
    values = path, policy, Bridge(args.native), engine, args.gateway
    if path.exists():
        if args.creator:
            parser.error("Choose a fresh directory for a new profile")
        host = Harbor(*values)
    else:
        if args.read_only:
            parser.error("No existing edition")
        p = Runtime.restore(args.creator).document["profile"] if args.creator else None
        args.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        host = Harbor.create(*values, profiles=(p, None))
    app, url = server(html, Studio(host), handle=handle, limit=1024)
    with app:
        print("World Studio · private session · Ctrl-C to stop", flush=True)
        if args.no_open or not webbrowser.open(url):
            print(url, flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            policy.revoke()


if __name__ == "__main__":
    main()
