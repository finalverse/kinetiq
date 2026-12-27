"""Versioned references for a privately owned, synthetic pair. No bearer credentials."""
from uuid import uuid4

from .runtime import ID, project
from .state import HASH, TEXT, digest, interval, profile, record, validate

KINDS = ["individual", "consented-representation", "fictional", "synthetic", "agent", "temporary"]
STATES = ["registered", "ready", "active", "resident", "suspended", "departed", "retired"]
REFS = {"type": "array", "items": TEXT, "uniqueItems": True, "maxItems": 8}
BEING = record(schema={"const": "kinetiq.being/1"}, id=ID, category={"enum": KINDS},
               provenance=record(source=TEXT, issuer=TEXT, rights=TEXT), embodiments=REFS,
               selected=ID, cognition=TEXT, memory=REFS, capabilities=REFS, permissions=REFS,
               residency=REFS, relationships=REFS, lifecycle={"enum": STATES})
FORM = record(schema={"const": "kinetiq.embodiment/1"}, id=ID, being=ID,
              anatomy=HASH, manifest=HASH, garment=TEXT, runtime=ID)
VEC = {"type": "array", "items": interval(-1e6, 1e6), "minItems": 3, "maxItems": 3}
RESIDENCY = record(schema={"const": "kinetiq.residency/1"}, being=ID, world=ID,
                   embodiment=ID, entity=ID, position=VEC, frame={"const": "ENU.m"},
                   session=ID, permission=TEXT, snapshot=HASH,
                   entered=interval(1, 10000, "integer"), departed=interval(0, 10000, "integer"),
                   state={"enum": ["resident", "suspended", "departed"]})
CONTRACTS = {"being": BEING, "embodiment": FORM, "residency": RESIDENCY}


def new_id():
    return uuid4().hex


def founder(index, custom=None):
    key = new_id()
    body = profile(seed=(17, 21)[index], shoulders=(-.32, .48)[index],
                   legs=(.3, -.3)[index], palette=("jade", "ember")[index])
    alternate = profile(seed=(63, 42)[index], palette=("cobalt", "jade")[index])
    projects = [project(body if custom is None else profile(**custom)),
                project(alternate, garment="race")]
    forms = [dict(schema="kinetiq.embodiment/1", id=new_id(), being=key, anatomy=p["identity"],
                  manifest=p["manifest"], garment=p["garment"], runtime=p["entity"]) for p in projects]
    being = dict(schema="kinetiq.being/1", id=key, category="synthetic",
                 provenance=dict(source="generated", issuer="private-host", rights="local-review"),
                 embodiments=[f["id"] for f in forms], selected=forms[0]["id"],
                 cognition="offline", memory=[], capabilities=["movement", "acknowledgment"],
                 permissions=["operator-policy/1"], residency=[], relationships=[], lifecycle="registered")
    return dict(being=being, forms=forms, projects=projects)


def resolve(person):
    b = person["being"]
    validate(BEING, b)
    if (b["category"] != "synthetic" or b["provenance"]["rights"] != "local-review"
            or b["embodiments"] != [f["id"] for f in person["forms"]]
            or b["selected"] not in b["embodiments"]):
        raise PermissionError("Unrecognized binding")
    i = b["embodiments"].index(b["selected"])
    f, p = person["forms"][i], person["projects"][i]
    validate(FORM, f)
    if (f["being"], f["runtime"], f["manifest"], f["anatomy"], f["garment"]) != (
            b["id"], p["entity"], p["manifest"], p["identity"], p["garment"]):
        raise ValueError("Embodiment mismatch")
    return i, p


def package(project, kind):
    """A carryable preset without identity, cognitive state, audio or authority."""
    if kind == "wardrobe":
        payload = {"garment": project["garment"], "palette": project["profile"]["palette"]}
    elif kind == "movement":
        payload = {"cues": project["cues"]}
    else:
        raise ValueError("Unsupported package")
    body = dict(schema="kinetiq.preset/1", kind=kind, payload=payload, rights="private-review",
                compatibility=project["manifest"], origin="generated", revocable=True)
    return body | {"checksum": digest(body)}


def verify_package(asset, target):
    """Only locally reproducible presets are admitted. Metadata never grants rights."""
    from .runtime import checked
    expected = package(checked(target), asset["kind"])
    if digest(asset) != digest(expected):
        raise ValueError("Incompatible or altered preset")
    return expected["payload"]
