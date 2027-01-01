#!/usr/bin/env python3
"""Exact earlier stateful/config reports and previous alias runtime replay."""
import argparse,concurrent.futures,json
from pathlib import Path
from stateful_class_hook_differential import report,digest
from config_alias_hook_regression import cases as stateful_cases,previous_configs
from config_alias_hook_differential import cases as alias_cases,core,PROJ,jvm,rust_run
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("native","backend","prior","prior-backend","rust","oracle","rustc","out"):p.add_argument("--"+key,required=True,type=Path)
    p.add_argument("--java",default="/usr/bin/java");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
    def one(case):
        suite,name,fs=case
        n=report(a.native,a.root,fs);old=report(a.prior,a.root,fs);r=report(a.rust,a.root,fs)
        return {"suite":suite,"case":name,"unchanged_prior":n==old,"prior_exact_original":old==r,"native_exact_original":n==r}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(one,stateful_cases()))
    def cfg(name,src,pos):
        fs=[{"path":k,"text":v} for k,v in sorted(src.items())]
        n=report(a.native,a.root,fs);old=report(a.prior,a.root,fs)
        nc=core(a.backend,a.root,fs);oc=core(a.prior_backend,a.root,fs);r=core(a.oracle,a.root,fs,True)
        return {"case":name,"positive":pos,"unchanged_prior":n==old and nc==oc,"exact_original_core_projection":all(nc[k]==r[k] for k in PROJ),"native_core":nc,"original_core":r}
    persistence=[]
    for name,(src,pos) in previous_configs.items():persistence.append(cfg(name,src,pos))
    aliases=[]
    for name,src,pos in alias_cases():
        row=cfg(name,src,pos)
        if pos:
            j=jvm(a.java,src);n=rust_run(a.rustc,row["native_core"]);r=rust_run(a.rustc,row["original_core"])
            row.update(jvm=j,native_runtime=n,original_runtime=r,native_jvm_equal=j.get("ok") and n.get("ok") and j.get("stdout_sha256")==n.get("stdout_sha256"),
                original_jvm_equal=j.get("ok") and r.get("ok") and j.get("stdout_sha256")==r.get("stdout_sha256"))
        aliases.append(row)
    changed=[(x["suite"],x["case"]) for x in rows if not x["unchanged_prior"]]
    lost=[(x["suite"],x["case"]) for x in rows if x["prior_exact_original"] and not x["native_exact_original"]]
    proof={"native_sha256":digest(a.native),"backend_sha256":digest(a.backend),"prior_sha256":digest(a.prior),
           "prior_stateful_count":len(rows),"prior_stateful_unchanged":sum(x["unchanged_prior"] for x in rows),
           "prior_exact_original":sum(x["prior_exact_original"] for x in rows),"native_exact_original":sum(x["native_exact_original"] for x in rows),
           "changed":changed,"lost_prior_exact":lost,"rows":rows,"previous_persistence":persistence,"previous_alias":aliases}
    a.out.write_text(json.dumps(proof,indent=2)+"\n")
    print({k:v for k,v in proof.items() if k not in ("rows","previous_persistence","previous_alias")},flush=True)
    print("persistence",len(persistence),sum(x["unchanged_prior"] for x in persistence),"alias",len(aliases),sum(x["unchanged_prior"] for x in aliases),flush=True)
    assert not changed and not lost
    assert all(x["unchanged_prior"] and (not x["positive"] or x["exact_original_core_projection"]) for x in persistence+aliases)
    assert all(x["native_jvm_equal"] and x["original_jvm_equal"] for x in aliases if x["positive"])
if __name__=="__main__":main()
