"""Release checks. Run in the checkout after staging _site and building dist."""
from html.parser import HTMLParser
from pathlib import Path
import json
import argparse
import tomllib
import re
import sys
from urllib.parse import urlsplit, unquote
from xml.etree import ElementTree
from zipfile import ZipFile


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == "id":
                self.ids.add(value)
            if key in {"href", "src", "poster"} and value:
                self.links.append(value)


def check(distribution=Path("dist")):
    errors = []
    n = 0
    root = Path.cwd().resolve()
    def validate(target, owner):
        nonlocal n
        url = urlsplit(target)
        if url.scheme or url.netloc:
            return
        n += 1
        dest = (owner.parent / unquote(url.path)).resolve() if url.path else owner.resolve()
        if not dest.is_relative_to(root) or not dest.exists():
            errors.append(f"{owner}: missing {target}")
        elif dest.suffix == ".html" and url.fragment:
            doc = Links()
            doc.feed(dest.read_text(encoding="utf-8"))
            if url.fragment not in doc.ids:
                errors.append(f"{owner}: missing anchor {target}")

    for f in Path("_site").rglob("*.html"):
        doc = Links()
        doc.feed(f.read_text(encoding="utf-8"))
        for link in doc.links:
            validate(link, f)
    for folder in ("docs", "gnm", "assets"):
        if not Path(folder).is_dir():
            errors.append(f"Missing {folder}")
    for f in [*Path(".").glob("*.md"), *Path("docs").rglob("*.md"), *Path("gnm").rglob("*.md")]:
        text = re.sub(r"```.*?```", "", f.read_text(encoding="utf-8"), flags=re.S)
        for link in re.findall(r'\]\(([^)\s]+)\)|<img [^>]*src="([^"]+)"', text):
            validate(next(x for x in link if x), f)
    for book in Path("gnm").rglob("*.ipynb"):
        for cell in json.loads(book.read_text(encoding="utf-8"))["cells"]:
            if cell["cell_type"] == "code":
                code = "".join(line for line in cell["source"] if not line.lstrip().startswith(("!", "%")))
                compile(code, str(book), "exec")
    marks = list(Path("assets/brand").glob("*.svg"))
    if len(marks) != 12:
        errors.append("Incomplete brand set")
    for mark in marks:
        ElementTree.parse(mark)
        if not mark.with_suffix(".png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            errors.append(f"Missing raster for {mark}")
    version = tomllib.loads(Path("pyproject.toml").read_text("utf8"))["project"]["version"]
    wheels = list(distribution.rglob(f"finalverse_kinetiq-{version}-*.whl"))
    if not wheels or not Path("_site/index.html").exists():
        errors.append("Build the wheel and site first")
    for wheel in wheels:
        with ZipFile(wheel) as archive:
            names = set(archive.namelist())
            for path in ("kinetiq/recipe.schema.json", "kinetiq/human.schema.json", "kinetiq/asset.schema.json",
                         "kinetiq/atelier.html", "kinetiq/checkpoints.json", "kinetiq/mcp_server.py", "kinetiq/studio.js", "kinetiq/py.typed",
                         "kinetiq/state.py", "kinetiq/performer.py", "kinetiq/fixtures.json",
                         "kinetiq/world.html", "kinetiq/world.js", "kinetiq/world.py", "kinetiq/lab.py",
                         "kinetiq/sequence.py", "kinetiq/direct.py", "kinetiq/runtime.py",
                         "kinetiq/harbor.py", "kinetiq/harbor.html", "kinetiq/harbor.js",
                         "kinetiq/being.py", "kinetiq/native.py", "kinetiq/residency.py",
                         "kinetiq/creator.html", "kinetiq/creator.js", "kinetiq/creator.py",
                         "kinetiq/embodied.py", "kinetiq/motion.py", "kinetiq/connect.py",
                         "kinetiq/wardrobe.py", "kinetiq/before.html", "kinetiq/before.js",
                         "kinetiq/promise.html", "kinetiq/promise.js", "kinetiq/ward09.js",
                         "kinetiq/forms/river.py", "kinetiq/forms/audit.py", "kinetiq/forms/study.py",
                         "kinetiq/relay/__init__.py", "kinetiq/relay/__main__.py",
                         "kinetiq/relay/bench.py", "kinetiq/relay/service.py",
                         "kinetiq/relay/contact.py", "kinetiq/relay/technique.py",
                         "kinetiq/relay/verify.py",
                         "kinetiq/social/engine.py", "kinetiq/social/audit.py", "kinetiq/social/study.py",
                         "gnm/shape/gnm_numpy.py", "gnm/prediction/predictors/gmr.py"):
                if path not in names:
                    errors.append(f"Missing {path}")
            for f in Path("gnm").rglob("*_test.py"):
                if f.as_posix() not in names:
                    errors.append(f"Missing {f}")
            if not any(name.endswith("licenses/LICENSE") and
                       archive.read(name) == Path("LICENSE").read_bytes() for name in names):
                errors.append("License mismatch")
            for name in names:
                if name.endswith((".tflite", ".ckpt", ".pt", ".pth", ".onnx")) or (
                        name.endswith(".npz") and not name.startswith((
                            "gnm/shape/data/semantic_sampler/", "gnm/prediction/data/fitter/vertex_groups/"))):
                    errors.append(f"Unexpected binary model {name}")
    print(f"Checked {n} local targets, {len(marks)} brand pairs and {len(wheels)} wheels")
    print("\n".join(errors))
    return int(bool(errors))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    sys.exit(check(parser.parse_args().dist))
