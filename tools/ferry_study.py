"""Immutable Last Ferry cohort. Destinations must be new owner-private directories."""
import argparse
import json
from pathlib import Path
from kinetiq.ferry.run import prepare, campaign, load


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation",choices=("freeze","run"))
    parser.add_argument("--root",type=Path,default=Path("dist/phase6"))
    parser.add_argument("--plan",type=Path,default=Path("studies/last-ferry-1"))
    parser.add_argument("--gateway",type=Path,default=Path("../ai-gateway"))
    parser.add_argument("--rig",type=Path)
    args=parser.parse_args()
    binary=args.root/"host/cohort"
    if args.operation=="freeze":
        args.plan.mkdir(parents=True)
        prepare(json.loads(args.rig.read_bytes()),args.plan,binary)
        print(load(args.plan)[0]["design_sha256"])
    else:
        campaign(args.plan,args.root/"primary",Path.home()/".kinetiq-test-issuers",binary,args.gateway)


if __name__=="__main__":
    main()
