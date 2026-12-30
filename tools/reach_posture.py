"""Offline command line entry for the installed posture auditor."""

import json
from pathlib import Path
from kinetiq.reach_posture import audit


if __name__ == "__main__":
    import sys

    measurements, motion = audit(Path(sys.argv[1]), Path(sys.argv[2]))
    if len(sys.argv) == 4:
        Path(sys.argv[3]).write_text(json.dumps(motion, separators=(",", ":")))
    print(json.dumps(measurements, sort_keys=True))
