"""Synthetic integration test. Automatic approvals stay inside a disposable directory."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from kinetiq.direct import deliver, interpret, rehearse
from kinetiq.performer import Performer, array_hash
from kinetiq.state import STATE, digest, validate


def expect_rejection(error, action):
    try:
        action()
    except error:
        return
    raise AssertionError(f"Expected rejection with {error.__name__}")


def run(root):
    engine = Performer()
    p, _ = interpret("wave, fast and cobalt")
    checkpoint = rehearse(engine, p)
    assert len(checkpoint["repairs"]) == 1 and checkpoint["wrist_m_s"] <= 1.8
    approved = digest(checkpoint)
    output = root / "take"
    expect_rejection(PermissionError, lambda: deliver(engine, checkpoint, "stale", output))
    altered = dict(checkpoint, frame_set="0"*64)
    expect_rejection(PermissionError, lambda: deliver(engine, altered, digest(altered), output))
    # Cancel after the staged bytes exist and before rename.
    expect_rejection(InterruptedError, lambda: deliver(
        engine, checkpoint, approved, output, cancelled=lambda: any(root.iterdir())))
    assert not list(root.iterdir())
    deliver(engine, checkpoint, approved, output)
    expect_rejection(FileExistsError, lambda: deliver(engine, checkpoint, approved, output))
    manifest = json.loads((output/"manifest.json").read_text())
    assert set(manifest) == {"state.json", "profile.json", "checkpoint.json", "pose.npz"}
    for filename, expected in manifest.items():
        assert sha256((output/filename).read_bytes()).hexdigest() == expected
    state = json.loads((output/"state.json").read_text())
    validate(STATE, state)
    assert checkpoint["identity"] == state["identity"]
    with np.load(output/"pose.npz", allow_pickle=False) as data:
        assert array_hash(data["vertices"], "<f4") == state["geometry"]["positions"]
        assert array_hash(data["faces"], "<u4") == state["geometry"]["topology"]
    print("Passed repair, rejection, cancellation, replay, overwrite and geometry checks")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        run(Path(folder))
