"""Private clip editor and offline GLB player, using the same runtime and assets."""
import argparse
import base64
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
import tarfile
import webbrowser

from .connect import glb
from .embodied import Controller, choreography, proposal
from .lab import server
from .performer import Performer
from .runtime import Runtime, checked, write_new
from .state import digest, identity_key, profile, validate, PROFILE
from .world import vendor

LOADER = "c394264dab5b8dd6cfdd1b4cc3b95261f165454a2e0e67c81dffe8c6648d5a6b"
TARBALL = "d4d7e8b6d30d562218ff60232561eabcc6eda78d29df1c0e331544fc4dcdf9a9"


def loader(path):
    if path.name.endswith(".tgz"):
        if sha256(path.read_bytes()).hexdigest() != TARBALL:
            raise ValueError("Expected three@0.134.0")
        with tarfile.open(path, "r:gz") as package:
            code = package.extractfile("package/examples/js/loaders/GLTFLoader.js").read()
    else:
        code = path.read_bytes()
    if sha256(code).hexdigest() != LOADER:
        raise ValueError("Stage the reviewed GLTFLoader from Three r134")
    return code


def compile_take(r):
    return dict(project=r.document, metrics=r.clip.metrics,
                data=base64.b64encode(glb(r)).decode("ascii"))


def operation(engine, path, args, *, ollama=False):
    if not isinstance(args, dict) or "project" not in args:
        raise ValueError("Missing runtime project")
    doc = checked(args["project"])
    if path == "/restore" and set(args)=={"project"}:
        return compile_take(Runtime(doc).initialize(engine))
    if path == "/edit" and set(args)=={"project","profile","garment","cues","audio"}:
        validate(PROFILE,args["profile"])
        p = profile(**args["profile"])
        edited = dict(doc,profile=p,identity=identity_key(p),revision=doc["revision"]+1,
                      garment=args["garment"],cues=args["cues"],audio=args["audio"],cursor=0)
        return compile_take(Runtime(edited).initialize(engine))
    if path == "/draft" and set(args)=={"project","prompt"}:
        cues = choreography(args["prompt"],ollama=ollama)
        plan = proposal(doc,cues,doc["audio"])
        return dict(plan=plan, approval=digest(plan))
    if path == "/apply" and set(args)=={"project","plan","approval"}:
        if not isinstance(args["plan"],dict):
            raise ValueError("Missing proposal")
        r = Runtime(doc).initialize(engine)
        control = Controller(r,grants=["motion","speech"])
        if args["plan"].get("audio") != doc["audio"]:
            raise PermissionError("Speech changes require a separate user edit")
        control.apply(args["plan"],approval=args["approval"])
        return compile_take(r)
    raise ValueError("Unknown creator operation")


def page(take, scripts, asset, *, ollama=False):
    resources = files("kinetiq")
    html = resources.joinpath("creator.html").read_text("utf8")
    js = resources.joinpath("creator.js").read_text("utf8")
    data = json.dumps(dict(take,ollama=ollama),allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    return html.replace("/*APP*/",js).replace("/*INIT*/",data).replace(
        "/*VENDOR*/",vendor(scripts)+"\n"+loader(asset).decode("utf8")).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loader", type=Path, required=True, help="Three r134 tarball or extracted loader")
    parser.add_argument("--scripts",type=Path,default=Path("_site/vendor/three"))
    parser.add_argument("--project",type=Path)
    parser.add_argument("--cache",type=Path)
    parser.add_argument("--ollama",action="store_true",help="Allow direction text to local Gemma")
    parser.add_argument("--no-open",action="store_true")
    parser.add_argument("--build",type=Path,help="New folder for a private offline review")
    opts = parser.parse_args()
    engine = Performer(opts.cache)
    r = (Runtime.restore(opts.project) if opts.project else Runtime.create()).initialize(engine)
    take = compile_take(r)
    html = page(take,opts.scripts,opts.loader,ollama=opts.ollama)
    if opts.build:
        out = opts.build
        out.mkdir(mode=0o700,exist_ok=False)
        write_new(out/"Preview.html",html)
        write_new(out/"Performance.glb",base64.b64decode(take["data"]))
        write_new(out/"GLTFLoader.js",loader(opts.loader))
        r.save(out/"Performer.json")
        return

    def handle(engine,path,args):
        return operation(engine,path,args,ollama=opts.ollama)

    app,url = server(html,engine,handle=handle,limit=32768)
    with app:
        print("Private KINETIQ Creator. Ctrl-C stops the session.",flush=True)
        if opts.no_open or not webbrowser.open(url):
            print(url,flush=True)
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
