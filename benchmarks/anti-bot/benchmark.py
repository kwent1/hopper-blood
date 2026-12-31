#!/usr/bin/env python3
"""Compare only host-free Anti-Bot checks. No server, network traffic or game is started."""
import argparse, json, platform, statistics, subprocess, time
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--rust",required=True)
p.add_argument("--blood",required=True)
p.add_argument("--iterations",type=int,default=100000)
p.add_argument("--repetitions",type=int,default=7)
p.add_argument("--out",default="runtime-results.json")
a=p.parse_args()
bins={"rust":a.rust,"blood":a.blood}
keys=["text_hash_skeleton","names_distance_regex","ip_cidr","rate_state","commands"]
def call(which,n,rounds):
    t=time.perf_counter_ns()
    result=subprocess.run([bins[which],str(n),str(rounds)],capture_output=True,text=True,check=True,timeout=120)
    elapsed=time.perf_counter_ns()-t
    parsed=[]
    for line in result.stdout.splitlines():
        values=list(map(int,line.split()))
        assert len(values)==7, (which,line)
        parsed.append({"round":values[0],"workload_ns":values[1],"digests":dict(zip(keys,values[2:]))})
    assert len(parsed)==rounds, (which,parsed)
    return {"process_wall_ns":elapsed,"rounds":parsed}
def same(r,b):
    assert len(r["rounds"])==len(b["rounds"])
    for x,y in zip(r["rounds"],b["rounds"]):
        assert x["digests"]==y["digests"],(x,y)
corpus=[0,1,2,7,8,16,31,32,33,63,64,127,256,1000,10000,a.iterations]
corpus=sorted(set(corpus))
result={"platform":platform.platform(),"python":platform.python_version(),"workload_iterations":a.iterations,"repetitions":a.repetitions,"corpus":{},"cold_process":[],"warm_process":{}}
for n in corpus:
    r,b=call("rust",n,1),call("blood",n,1)
    same(r,b)
    result["corpus"][str(n)]=r["rounds"][0]["digests"]
    print("parity",n,"all 5 category digests",flush=True)
for k in range(a.repetitions):
    order=("rust","blood") if k%2==0 else ("blood","rust")
    d={x:call(x,a.iterations,1) for x in order}
    same(d["rust"],d["blood"])
    result["cold_process"].append(d)
# Warm = a single process, repeated independent workloads (new state and regex setup per round).
# Exclude the first round from warm medians; this is not a reused game state.
for x in ("blood","rust"):
    result["warm_process"][x]=call(x,a.iterations,a.repetitions+1)
same(result["warm_process"]["rust"],result["warm_process"]["blood"])
result["summary_ms"]={}
for x in bins:
    cold=[v[x]["process_wall_ns"]/1e6 for v in result["cold_process"]]
    warm=[v["workload_ns"]/1e6 for v in result["warm_process"][x]["rounds"][1:]]
    result["summary_ms"][x]={"cold_process_wall_median":statistics.median(cold),"cold_process_wall_min":min(cold),"cold_process_wall_max":max(cold),"warm_workload_median":statistics.median(warm),"warm_workload_min":min(warm),"warm_workload_max":max(warm),"warm_first_round":result["warm_process"][x]["rounds"][0]["workload_ns"]/1e6}
Path(a.out).write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result["summary_ms"],indent=2))
