#!/usr/bin/env python3
"""Cold/warm test-loop timing: original Rust tests versus corresponding Blood tests."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import tempfile
import time
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scratch",type=Path,required=True,help="Directory for an isolated source copy")
    ap.add_argument("--cache-root",type=Path,required=True,help="Directory outside the source checkout for fresh build caches")
    ap.add_argument("--warm-repeats",type=int,default=5)
    args=ap.parse_args()
    root=Path(__file__).resolve().parent
    work=Path(tempfile.mkdtemp(prefix="replay-author-",dir=args.scratch))
    for d in ("rust","blood","upstream"):shutil.copytree(root/d,work/d)
    caches=Path(tempfile.mkdtemp(prefix="replay-author-cache-",dir=args.cache_root))
    common=os.environ.copy()
    common["BLOOD_JOBS"]="2"
    common["CARGO_BUILD_JOBS"]="2"
    common["BLOOD_CPU"]="x86-64-v3"
    common["RUSTFLAGS"]="-C target-cpu=x86-64-v3"
    common["BLOOD_TOOLCHAIN"]="local"
    common["BLOOD_CACHE_DIR"]=str(caches/"blood-cache")
    common["CARGO_TARGET_DIR"]=str(caches/"rust-target")
    common["BLOOD_NO_VERDICT_CACHE"]="1"
    commands={"rust":["cargo","test","--release","--locked","--offline"],"blood":["blood","test","--release","--engine","native","--offline"]}
    records={"cold":{"rust":[],"blood":[]},"warm":{"rust":[],"blood":[]},"after_edit":{"rust":[],"blood":[]},"restore":{"rust":[],"blood":[]}}
    def run(kind,name,i):
        start=time.perf_counter_ns()
        p=subprocess.run(commands[name],cwd=work/name,env=common,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        took=time.perf_counter_ns()-start
        (root/f"test-{kind}-{name}-{i}.log").write_text(p.stdout)
        assert p.returncode==0,p.stdout
        if name=="rust":assert "10 passed; 0 failed" in p.stdout,p.stdout
        else:assert "picked=10 executed=10 passed=10 failed=0 skipped=0 refused=0" in p.stdout,p.stdout
        records[kind][name].append(took)
        print(kind,name,i,round(took/1e9,3),flush=True)
    run("cold","rust",0);run("cold","blood",0)
    for i in range(args.warm_repeats):
        for name in ("rust","blood") if i%2==0 else ("blood","rust"):run("warm",name,i)
    files=[work/"upstream"/"values.rs",work/"blood"/"values.blood"]
    originals=[f.read_text() for f in files]
    for f,s in zip(files,originals):
        assert s.count("MIN_SPEED")==2
        if f.suffix==".rs":n=s.replace("MIN_SPEED: f64 = 0.01;","MIN_SPEED: f64 = 0.011;")
        else:n=s.replace("MIN_SPEED:f64=0.01","MIN_SPEED:f64=0.011")
        assert n!=s
        f.write_text(n)
    run("after_edit","blood",0);run("after_edit","rust",0)
    for f,s in zip(files,originals):f.write_text(s)
    run("restore","rust",0);run("restore","blood",0)
    summarized={k:{n:{"median_ns":int(statistics.median(vals)),"min_ns":min(vals),"max_ns":max(vals),"samples_ns":vals} for n,vals in langs.items()} for k,langs in records.items()}
    result={"method":"Release builds, empty target/cache for cold, dependencies fetched in advance, two build workers, actual tests on every run, no Blood verdict-cache reuse. Changed MIN_SPEED 0.01 to 0.011 in temporary copies and restored; no upstream source edits.","command":commands,"timings":summarized}
    (root/"author-tests.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
