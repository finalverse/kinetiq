"""Stage KINETIQ with the verified upstream research assets. Never deploy."""
import argparse
import base64
import hashlib
from pathlib import Path
import shutil
import tarfile

DIGEST = "824167e4d7c7bad215e1e32dea1453e6fa331ec7abffc93c59157fc7809bcca0"


def stage(media: Path, output: Path):
    """Stage into a fresh target. Reject a stale or modified media release."""
    with media.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != DIGEST:
            raise ValueError("Media archive differs from the reviewed website-assets release")
        stream.seek(0)
        shutil.copytree("docs", output, ignore=shutil.ignore_patterns("*.md"))
        with tarfile.open(fileobj=stream, mode="r:gz") as archive:
            archive.extractall(output, filter="data")
    # file:// pages cannot load a sibling PNG as a WebGL texture in Chrome.
    # Keep the original lookup for HTTP, embed its bytes only for local use.
    body = output / "body/index.html"
    texture = output / "body/assets/model/edgeflow_body_4k.png"
    data = base64.b64encode(texture.read_bytes()).decode("ascii")
    body.write_text(body.read_text(encoding="utf-8").replace(
        "'./assets/model/edgeflow_body_4k.png'",
        f"location.protocol === 'file:' ? 'data:image/png;base64,{data}' : './assets/model/edgeflow_body_4k.png'"
    ), encoding="utf-8")
    for src in ("kinetiq/studio.js", "assets/brand/favicon.svg", "assets/brand/symbol.svg"):
        if (output / Path(src).name).read_bytes() != Path(src).read_bytes():
            raise ValueError(f"Sync the docs copy of {src}")
    for path in ("body/assets/model/gnm_body_data.js", "head/assets/model/gnm_data.js"):
        if not (output / path).is_file():
            raise ValueError(f"Missing {path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, default=Path("_site"))
    args = parser.parse_args()
    stage(args.archive, args.output)
