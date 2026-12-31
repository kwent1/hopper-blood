#!/usr/bin/env python3
"""Small pure logic measurements only; no game or SDK times. Linux-local."""
import argparse, json, os, pathlib, statistics, subprocess, tempfile, time

p=argparse.ArgumentParser()
p.add_argument("--blood",default="blood")
p.add_argument("--cargo",default="cargo")
p.add_argument("--scratch",required=True,type=pathlib.Path)
p.add_argument("--samples",default=5,type=int)
p.add_argument("--output",type=pathlib.Path,default=pathlib.Path("timings.json"))
args=p.parse_args()
root=pathlib.Path(__file__).resolve().parent
base_env=os.environ.copy()
base_env.update(BLOOD_TOOLCHAIN="local",BLOOD_JOBS="2",BLOOD_NO_VERDICT_CACHE="1",CARGO_BUILD_JOBS="2")
args.scratch.mkdir(parents=True,exist_ok=True)
def run(cmd, cwd, env, verify=None):
    start=time.perf_counter()
    r=subprocess.run(cmd, cwd=cwd, env=env, text=True,capture_output=True,check=True,timeout=120)
    elapsed=(time.perf_counter()-start)*1000
    if verify and verify not in r.stdout+r.stderr:
        raise RuntimeError("expected test execution not seen: "+r.stdout+r.stderr)
    return round(elapsed,3)
def measure(name, command, cwd, var, verify=None):
    cold=[]; warm=[]
    for i in range(args.samples):
        with tempfile.TemporaryDirectory(dir=args.scratch,prefix="pulse-"+name+"-") as cache:
            env=base_env|{var:cache}
            cold.append(run(command,cwd,env,verify))
            warm.append(run(command,cwd,env,verify))
    return {"cold_ms":cold,"warm_ms":warm,"cold_median_ms":statistics.median(cold),"warm_median_ms":statistics.median(warm)}
result={}
result["blood_check"]=measure("bcheck",[args.blood,"check"],root/"logic","BLOOD_CACHE_DIR")
result["rust_check"]=measure("rcheck",[args.cargo,"check","--locked","--offline","--release"],root/"rust-proof","CARGO_TARGET_DIR")
result["blood_vm_test"]=measure("bvm",[args.blood,"test","--engine","vm"],root/"logic","BLOOD_CACHE_DIR","executed=3 passed=3")
result["blood_native_release_test"]=measure("bnative",[args.blood,"test","--engine","native","--release"],root/"logic","BLOOD_CACHE_DIR","executed=3 passed=3")
result["rust_native_release_test"]=measure("rtest",[args.cargo,"test","--locked","--offline","--release"],root/"rust-proof","CARGO_TARGET_DIR","3 passed; 0 failed")
meta={"samples":args.samples,"units":"milliseconds, process wall clock", "note":"Fresh build/store directory per cold run; paired repeated command for warm run. OS page cache remains warm; compiler startup included. All test runs execute 3 tests, Blood verdict caching disabled. Blood VM is not a native compiler comparison. Pure micro-project only, no dependency download, source translation, SDK/game build, or game launch.", "results":result}
args.output.write_text(json.dumps(meta,indent=2)+"\n")
print(json.dumps(meta,indent=2))
