#!/usr/bin/env python3
"""Compare the original Rust oracle and Blood port on a deterministic fixture and timed workload."""
import argparse
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import statistics
import subprocess
import time

def compare(rust, blood, outdir):
    records = {}
    for name, exe in (("rust", rust), ("blood", blood)):
        output = subprocess.check_output([exe], text=True)
        (outdir / f"{name}-fixture.tsv").write_text(output)
        records[name] = [s.split("\t") for s in output.splitlines()]
    r, b = records["rust"], records["blood"]
    assert len(r) == len(b)
    counts, fields, labels = Counter(), Counter(), 0
    maxes, nonzero = defaultdict(float), Counter()
    for a, c in zip(r,b):
        assert a[:2] == c[:2] and len(a) == len(c), (a, c)
        kind = a[0]
        counts[kind] += 1
        for j, (x,y) in enumerate(zip(a[2:],c[2:])):
            if kind == "step" and j >= 2:
                assert x == y, (a,c)
                labels += 1
                continue
            x,y = float(x),float(y)
            assert math.isfinite(x) and math.isfinite(y)
            delta = abs(x-y)
            fields[kind] += 1
            if delta:
                nonzero[kind] += 1
            maxes[kind] = max(maxes[kind],delta)
            # Exact for simple time/value fields. Tolerance permits a few f32
            # rounding differences from glam's SIMD quaternion implementation.
            if kind in ("quat","frustum"):
                tol=2e-6
            elif kind=="step" and j<2:
                tol=1e-11*max(1.0,abs(x))
            else:
                tol=0.0
            assert delta<=tol, (kind,j,delta,tol,a,c)
    return {"rows":len(r),"rows_by_kind":dict(counts),"numeric_fields":sum(fields.values()),
            "numeric_fields_by_kind":dict(fields),"exact_labels":labels,"nonzero_fields_by_kind":dict(nonzero),
            "max_abs_error_by_kind":dict(maxes),"tolerances":{"quat_abs":2e-6,"frustum_abs":2e-6,
            "step_relative_or_absolute":1e-11,"other":0.0}}

def measure(rust, blood, repeats, cpu):
    if cpu is not None:
        os.sched_setaffinity(0,{cpu})
    out={"rust":[],"blood":[]}
    checksum=None
    for i in range(repeats):
        pair=[("rust",rust),("blood",blood)]
        if i%2:pair.reverse()
        for name,exe in pair:
            t=time.perf_counter_ns()
            line=subprocess.check_output([exe,"bench"],text=True).strip().split("\t")
            outer=time.perf_counter_ns()-t
            assert line[0]=="bench" and int(line[1])==500000
            v=float(line[3])
            if checksum is None:checksum=v
            assert v==checksum
            out[name].append({"kernel_ns":int(line[2]),"process_ns":outer,"checksum":v})
    result={"affinity_cpu":cpu,"repeats":repeats,"keyframes":513,"timeline_points":513,
            "queries_per_run":500000,"warmup_queries_per_run":20000,"samples":out,
            "equal_checksum":checksum}
    for name,rows in out.items():
        result[name]={}
        for field in ("kernel_ns","process_ns"):
            vals=[row[field] for row in rows]
            result[name][field]={"median":int(statistics.median(vals)),"min":min(vals),"max":max(vals)}
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rust",type=Path);ap.add_argument("blood",type=Path)
    ap.add_argument("--output",type=Path,default=Path("."))
    ap.add_argument("--repeats",type=int,default=11)
    ap.add_argument("--cpu",type=int,default=None)
    opts=ap.parse_args()
    opts.output.mkdir(parents=True,exist_ok=True)
    rust=str(opts.rust.resolve()); blood=str(opts.blood.resolve())
    result={"differential":compare(rust,blood,opts.output),"runtime":measure(rust,blood,opts.repeats,opts.cpu)}
    (opts.output/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="runtime"},indent=2))
    rt=result["runtime"]; print("runtime medians",rt["rust"],rt["blood"])
if __name__=="__main__":main()
