"""Offline macOS synthetic fixture runner. No arbitrary jobs, scripts or providers."""

import argparse
import os
import signal
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

# Anyone3D d018c7d8. Copy exactly the reviewed bytes into a new private workspace.
SCRIPTS = "baseline fit head head_mesh marks meshy oral run sheet studio surface tripo"
FILES = sorted(
    ["references/prompt.md", "tests/smoke.py", "tests/synthetic_scan.py"]
    + [f"scripts/{name}.py" for name in SCRIPTS.split()]
)
PIN = "aeea977599199cb767498a26279823a1ac14fca75ddb23e43730e5b09f6331e1"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
PROFILE = """(version 1)(allow default)(deny network*)(deny file-write*)
(deny file-read-data (subpath "/Users") (subpath "/Volumes"))
(allow file-read-data (subpath (param "OUT")) (subpath (param "ENV"))
 (literal (param "WORKER")) (literal (param "MODULE")))
(allow file-write* (subpath (param "OUT")) (literal "/dev/null"))"""


def stage(source, work):
    h = sha256()
    for file in FILES:
        item = source / file
        if item.resolve(strict=True) != item or not item.is_file() or item.stat().st_size > 1 << 20:
            raise ValueError("Unsafe fixture path")
        content = item.read_bytes()
        h.update(sha256(content).digest())
        path = work / file
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(content)
    if h.hexdigest() != PIN:
        raise ValueError("Unreviewed Anyone3D variant")


def guard(out, pid, deadline):
    if (out / "CANCEL").exists() or time.monotonic() > deadline:
        raise InterruptedError("Cancelled or timed out")
    table = subprocess.check_output(["/bin/ps", "-axo", "pgid=,rss="], timeout=3)
    rss = sum(
        int(row[1])
        for row in map(bytes.split, table.splitlines())
        if len(row) == 2 and row[0] == str(pid).encode()
    )
    if rss > 4096 * 1024:
        raise MemoryError("Process group RSS exceeded")
    size = 0
    for i, p in enumerate(out.rglob("*")):
        try:
            size += p.lstat().st_size
        except FileNotFoundError:
            continue
        if i > 2048 or size > 512 << 20:
            raise ValueError("Fixture output limit")


def run(source, out):
    if sys.platform != "darwin" or sys.prefix == sys.base_prefix:
        raise RuntimeError("Requires macOS and an isolated Python environment")
    out.mkdir(mode=0o700, exist_ok=False)
    work = out / "offline"
    work.mkdir()
    stage(source, work)
    worker = Path(__file__).resolve().with_name("form_art_blender.py")
    args = [
        "/usr/bin/sandbox-exec",
        "-D",
        f"OUT={out}",
        "-D",
        f"ENV={Path(sys.prefix).resolve()}",
        "-D",
        f"WORKER={worker}",
        "-D",
        f"MODULE={worker.with_name('form_art.py')}",
        "-p",
        PROFILE,
    ]
    env = {
        "HOME": str(out),
        "PATH": "/usr/bin:/bin",
        "TMPDIR": str(out),
        "BLENDER": BLENDER,
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    deadline = time.monotonic() + 300
    smoke = [sys.executable, str(work / "tests/smoke.py"), "--keep", str(out / "fixtures"), "--scan"]
    motion = [
        BLENDER,
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "1",
        "-P",
        str(worker),
        "--",
        str(out / "fixtures/test job"),
        str(out / "playback"),
    ]
    for name, command in [("synthetic", smoke), ("playback", motion)]:
        with (out / f"{name}.log").open("xb") as log:
            p = subprocess.Popen(
                args + command,
                env=env,
                cwd=out,
                start_new_session=True,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
            try:
                while p.poll() is None:
                    guard(out, p.pid, deadline)
                    time.sleep(0.25)
                guard(out, p.pid, deadline)
                if p.returncode:
                    raise RuntimeError(f"Fixture failed, inspect {name}.log")
            finally:
                if p.poll() is None:
                    os.killpg(p.pid, signal.SIGKILL)
                    p.wait()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("out", type=Path)
    opts = cli.parse_args()
    run(opts.source.resolve(strict=True), opts.out.absolute())
