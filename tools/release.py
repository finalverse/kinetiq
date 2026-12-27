"""Build deterministic artifacts twice and install both. No publish step."""

import argparse
import gzip
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory

EPOCH = 1704067200


def run(*cmd, cwd=None):
    subprocess.run(cmd, cwd=cwd, check=True, env={**os.environ, "SOURCE_DATE_EPOCH": str(EPOCH),
                                              "PYTHONHASHSEED": "0", "PYTHONPATH": ""})


def digest(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def build(target):
    # setuptools writes build time, local uid and gzip filename into sdists.
    with TemporaryDirectory() as tmp:
        run("uv", "build", "--sdist", "--out-dir", tmp)
        source, = Path(tmp).glob("*.tar.gz")
        target.mkdir(parents=True)
        sdist = target / source.name
        with tarfile.open(source) as raw, sdist.open("xb") as handle, \
             gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=EPOCH) as gz, \
             tarfile.open(fileobj=gz, mode="w") as archive:
            for member in sorted(raw, key=lambda m: m.name):
                if member.isfile():
                    info = tarfile.TarInfo(member.name)
                    info.mtime, info.size = EPOCH, member.size
                    archive.addfile(info, raw.extractfile(member))
                elif not member.isdir():
                    raise ValueError("Unexpected link or special file")
        run("uv", "build", "--wheel", sdist, "--out-dir", target)
        wheel, = target.glob("*.whl")
        return {p.name: digest(p) for p in (sdist, wheel)}


def verify(target, python):
    run("uv", "lock", "--check")
    hashes = build(target)
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        if build(work / "repeat") != hashes:
            raise RuntimeError("Package builds differ")
        run("uv", "export", "--locked", "--no-emit-project", "-o", work / "requirements.txt",
            "--quiet")
        shutil.copytree("tests", work / "contracts", ignore=shutil.ignore_patterns("__pycache__"))
        for name in hashes:
            env = work / ("wheel" if name.endswith(".whl") else "source")
            run("uv", "venv", "--python", python, env)
            bin_dir = env / ("Scripts" if os.name == "nt" else "bin")
            exe = bin_dir / ("python.exe" if os.name == "nt" else "python")
            run("uv", "pip", "install", "--python", exe, "--require-hashes", "-r", work / "requirements.txt")
            run("uv", "pip", "install", "--python", exe, "--no-deps", target / name)
            run("uv", "pip", "check", "--python", exe)
            run(exe, "-I", "-c", "import gnm, kinetiq; print(kinetiq.__version__)", cwd=work)
            run(bin_dir / ("kinetiq.exe" if os.name == "nt" else "kinetiq"), "--version", cwd=work)
            run("uv", "pip", "install", "--python", exe, "pytest")
            run(exe, "-I", "-m", "pytest", "-q", "contracts", cwd=work)
    sbom = target / "dependencies.cdx.json"
    run("uv", "export", "--locked", "--all-extras", "--format", "cyclonedx1.5", "-o", sbom, "--quiet")
    hashes[sbom.name] = digest(sbom)
    (target / "SHA256SUMS").write_text("".join(f"{h}  {n}\n" for n, h in hashes.items()), "utf8")
    print(hashes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--python", default="3.12")
    args = parser.parse_args()
    verify(args.output.resolve(), args.python)
