"""Bounded transport to one native cell. State is projected from the verified event log."""
from contextlib import AbstractContextManager
from pathlib import Path
import re
import select
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory


class Cell(AbstractContextManager):
    def __init__(self, binary, world, keys):
        if (not 1 <= len(keys) <= 128 or len(set(keys)) != len(keys)
                or not all(re.fullmatch("[a-f0-9]{32}", k) for k in [world, *keys])):
            raise ValueError("Invalid roster")
        self.keys = tuple(keys)
        self.tick = 0
        self.tmp = TemporaryDirectory()
        self.child = Popen([Path(binary).resolve(strict=True)], cwd=self.tmp.name,
                           stdin=PIPE, stdout=PIPE, text=True)
        try:
            header = self.exchange([world, len(keys), *keys])
            if header != ["cohort/2", world, str(len(keys)), str(int(len(keys) <= 64)), *keys]:
                raise ValueError("Roster mismatch")
        except BaseException:
            self.close()
            raise

    def exchange(self, values):
        print(*values, file=self.child.stdin, flush=True)
        if not select.select([self.child.stdout], [], [], 30)[0]:
            raise TimeoutError("Native deadline")
        return self.child.stdout.readline(8192).split()

    def project(self, minute, rows, signal=(0, 0)):
        if minute <= self.tick or len(rows) != len(self.keys):
            raise ValueError("Unexpected tick or count")
        args = [minute, *signal]
        for key, (present, x, y) in zip(self.keys, rows, strict=True):
            if type(present) is not bool or not all(type(z) in (int, float) and abs(z) < 1000 for z in (x, y)):
                raise ValueError("Invalid sample")
            args.extend((key, int(present), x, y))
        if not (len(signal) == 2 and all(type(i) is int and 0 <= i <= len(rows) for i in signal)):
            raise ValueError("Invalid signal")
        result = list(map(int, self.exchange(args)))
        if (len(result) != 6 or result[:3] != [minute, len(rows), sum(r[0] for r in rows)]
                or result[4:] != list(signal) or not 0 < result[3] <= 512+160*len(rows)):
            raise ValueError("Native projection failed")
        self.tick = minute
        return result

    def close(self):
        self.child.stdin.close()
        if self.child.poll() is None:
            self.child.terminate()
        self.child.wait(timeout=5)
        self.child.stdout.close()
        self.tmp.cleanup()

    def __exit__(self, *exc):
        self.close()
