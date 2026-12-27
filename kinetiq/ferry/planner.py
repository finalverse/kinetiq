"""One isolated, time-bounded call through the owner's local admission controller."""
import json
from pathlib import Path
import subprocess
import sys

from .intent import encode

MODEL = "qwen3:0.6b"
PIN = "7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435"
VERSION = "ferry/1"
WORKER = """
import fabric, json, sys
sys.path.append(str(fabric.ROOT / 'finalverse'))
task = json.loads(input())
try:
    row = fabric.route('resident')
    if row['id'] != task['model'] or row['digest'] != task['pin']:
        raise LookupError
    res = fabric.infer('resident',task['text'],schema=task['schema'],limit=32,keep=12,
                       prompt_version='ferry/1',seconds=12)
    assert res['digest']==task['pin'] and res['model']==task['model']
    print(json.dumps(['live',json.loads(res['text'])]))
except (BlockingIOError, MemoryError):
    print('["deferred",null]')
except (LookupError,PermissionError):
    print('["unavailable",null]')
except TimeoutError:
    print('["timeout",null]')
except Exception:
    print('["rejected",null]')
"""


def request(obs):
    msg = ("Choose your next plan as one adult passenger. You need to board before your own deadline. "
           "Service preference weights benefit to others, but volunteering is optional. "
           "Times are seconds. An offer means carry with a willing partner then walk that route, "
           "or walk it alone if unmatched. Go means travel without helping. Withdraw stops work "
           "and takes the selected route. Keep honors ongoing work. Invite or wait stays here. "
           "Choose one menu ID.\n"+encode(obs.public()).decode())
    return dict(model=MODEL,pin=PIN,text=msg,
                schema=dict(type="object",required=["choose"],additionalProperties=False,
                            properties={"choose":dict(type="string",enum=list(obs.menu()))}))


class Fabric:
    """Reuse a single isolated interpreter. Each admitted request is stateless and individually timed."""
    def __init__(self, directory):
        import textwrap
        header, dispatch = WORKER.split("task = json.loads(input())")
        code = header+'\nfor line in sys.stdin:\n    task=json.loads(line)\n'+textwrap.indent(dispatch,"    ")
        self.p = subprocess.Popen([sys.executable,"-u","-B","-c",code],cwd=directory,
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

    def choose(self, obs):
        import select
        if self.p.poll() is not None:
            return "unavailable",None
        try:
            self.p.stdin.write(encode(request(obs))+b"\n")
            self.p.stdin.flush()
            if not select.select([self.p.stdout],[],[],16)[0]:
                self.close()
                return "timeout",None
            status,answer=json.loads(self.p.stdout.readline(512))
            if status=="live":
                obs.resolve(answer,obs.revision)
                return status,answer
            return (status if status in ("unavailable","deferred","timeout") else "rejected"),None
        except (OSError,ValueError):
            return "rejected",None

    def close(self):
        if self.p.poll() is None:
            self.p.terminate()
            self.p.wait(timeout=4)
        self.p.stdin.close()
        self.p.stdout.close()
