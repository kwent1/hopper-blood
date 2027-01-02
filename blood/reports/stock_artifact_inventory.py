#!/usr/bin/env python3
"""Inventory archived official-stock source packages, not raw candidates.

Positive proof is the per-directory stock receipt/README and recorded archive
hash, not this inventory alone; it does not rerun stock tools or gameplay.
"""
import argparse
import collections
import hashlib
import json
import pathlib
import zipfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
LEGACY=("autoport/stock-verified","autoport/local-stock-verified","autoport/request-verified")
COMMON={"Cargo.toml","LICENSE","NOTICE-AUTOPORT.json","NOTICE-Hopper.txt","NOTICE-Port.txt","NOTICE-Source-MIT.txt","README.md","src/lib.rs","uses.json"}

def inspect(path,readme):
    data=path.read_bytes();sha=hashlib.sha256(data).hexdigest()
    if sha not in readme:raise ValueError(f"recorded stock archive hash absent: {path.name}")
    target="horizon" if path.suffix==".hmod" else "sunrise"
    expected=COMMON|{target+"-mod.toml"}|({"Cargo.lock"} if target=="horizon" else set())
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        # Exact source-only member allowlist prevents concealed compiled payloads.
        if len(names)!=len(set(names)) or set(names)!=expected or z.testzip() is not None:
            raise ValueError(f"wrong source-only member list/CRC: {path.name}")
        if any(z.getinfo(n).is_dir() for n in names):raise ValueError("directory in source-only archive")
        uses=json.loads(z.read("uses.json"))
        if uses.get("schema")!=(1 if target=="horizon" else 3):raise ValueError("stock uses schema mismatch")
        if not isinstance(uses.get("made_for"),str) or len(uses["made_for"])!=40:raise ValueError("stock uses build missing")
        entries=uses.get("entries")
        if not isinstance(entries,list) or not entries or any(not isinstance(x,dict) or not isinstance(x.get("id"),str) for x in entries):
            raise ValueError("invalid stock uses")
        if len({e["id"] for e in entries})!=len(entries):raise ValueError("duplicate stock use")
    return {"target":target,"bytes":len(data),"sha256":sha,"members":sorted(expected),"stock_schema":uses["schema"],"pinned_build":uses["made_for"],"uses_count":len(entries)}

def inventory(root=ROOT):
    base=root/"blood/artifacts"
    dirs=[p for p in sorted(base.glob("autoport-*")) if p.is_dir()]+[base/p for p in LEGACY]
    out=[];known=set();profiles=collections.Counter()
    for d in dirs:
        readme=(d/"README.md").read_text()
        for p in sorted(d.iterdir()):
            if p.suffix not in (".hmod",".smod"):continue
            row=inspect(p,readme)
            if row["sha256"] in known:raise ValueError("duplicate archived package bytes")
            known.add(row["sha256"])
            variant=any(d==base/p for p in LEGACY)
            row.update(path=str(p.relative_to(root)),archive_evidence=str((d/"README.md").relative_to(root)),historical_workflow_variant=variant)
            profiles[d.name]+=1;out.append(row)
    return {"scope":"Distinct archived source-only outputs with recorded official stock proof. Exact bytes/readme digest and contents checked, no fresh stock execution; not distinct finished mods or gameplay. Excludes raw source candidates and unrelated illustrative/content-only archives.",
            "archive_count":len(out),"targets":dict(sorted(collections.Counter(r["target"] for r in out).items())),
            "recent_profile_archives":sum(not r["historical_workflow_variant"] for r in out),
            "historical_stock_or_workflow_archives":sum(r["historical_workflow_variant"] for r in out),
            "profile_directories":dict(sorted(profiles.items())),"archives":out}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",required=True,type=pathlib.Path);a=p.parse_args()
    result=inventory();a.out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="archives"},indent=2))
if __name__=="__main__":main()
