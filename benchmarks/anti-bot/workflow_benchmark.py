#!/usr/bin/env python3
"""Measure isolated project build/test latency; dependency-download time is excluded."""
import argparse, json, os, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--rust-target",required=True)
p.add_argument("--blood-cache",required=True)
p.add_argument("--out",default="workflow-results.json")
a=p.parse_args()
here=Path(__file__).resolve().parent
for name in (a.rust_target,a.blood_cache):
    if Path(name).exists():
        raise SystemExit("Choose fresh nonexisting cache directories: "+name)
env=os.environ.copy()
env.pop("BLOOD_NO_VERDICT_CACHE",None)
re=dict(env,CARGO_TARGET_DIR=a.rust_target,CARGO_NET_OFFLINE="true")
be=dict(env,BLOOD_CACHE_DIR=a.blood_cache,BLOOD_TOOLCHAIN="local",BLOOD_JOBS="2")
rows=[]
def run(tag,cmd,cwd,e):
    t=time.perf_counter_ns()
    r=subprocess.run(cmd,cwd=cwd,env=e,capture_output=True,text=True,timeout=180)
    elapsed=(time.perf_counter_ns()-t)/1e9
    row={"phase":tag,"argv":cmd,"seconds":elapsed,"exit":r.returncode,"stdout":r.stdout,"stderr":r.stderr}
    rows.append(row)
    print(tag,round(elapsed,4),"exit",r.returncode,flush=True)
    Path(a.out).write_text(json.dumps(rows,indent=2)+"\n")
    if r.returncode!=0: print(r.stdout,r.stderr,flush=True)
    return r.returncode==0
rust=["cargo","test","--offline","--locked","-j","2"]
vm=["blood","test","--engine","vm","--offline"]
native=["blood","test","--engine","native","--offline"]
run("rust cold target / cached registries",rust,here/"rust",re)
run("rust warm target",rust,here/"rust",re)
run("blood dependency preparation (excluded from test timing)",["blood","pkg","fetch"],here/"blood",be)
run("blood cold analysis and verdict cache / VM",vm,here/"blood",be)
run("blood warm VM default verdict cache",vm,here/"blood",be)
run("blood warm VM forced rerun",vm,here/"blood",dict(be,BLOOD_NO_VERDICT_CACHE="1"))
run("blood native first in warm analysis cache",native,here/"blood",be)
run("blood warm native forced rerun",native,here/"blood",dict(be,BLOOD_NO_VERDICT_CACHE="1"))
