#!/usr/bin/env python3
"""Index existing exact draft proofs against the current application ledger.

This is a review queue, not production promotion. It references previously
executed original/native receipts and verifies literal Rust source identity.
"""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PROOF=ROOT/"blood/tools/port-assistant/proof"

def read(p):return json.loads(p.read_text())
def digest(b):return hashlib.sha256(b).hexdigest()

def records(proof):
    initial=read(proof/"actual-drafts.json")
    for item in initial:
        yield item["ledger_id"], item["source"], "actual-verify-results.json", "actual-drafts.json"
    item=read(proof/"extended-proof-summary.json")["new_actual_function"]
    yield item["ledger_id"],item["source"],"extended-proof-summary.json","extended-proof-summary.json"
    for n,field in [(2,"new_drafts"),(3,"new_drafts"),(4,"additional_drafts")]:
        name=f"translator-wave{n}-proof-summary.json"
        for item in read(proof/name)[field]:
            yield item["ledger_id"],item["source"],name,name
    name="translator-wave5-proof-summary.json"
    for item in read(proof/name)["actual"]["source_and_vectors"]:
        yield item["function"],item["rust_source"],name,name
    for path in sorted(proof.glob("translator-wave*-proof-summary.json"),key=lambda p:int(p.name.partition("-wave")[2].split("-")[0])):
        n=int(path.name.partition("-wave")[2].split("-")[0])
        if n<6:continue
        for item in read(path)["actual"]["records"].values():
            yield item["ledger_id"],item["source"],path.name,path.name

def make_queue(root=ROOT,proof=PROOF):
    inv=root/"blood/reports/function-inventory.tsv"
    with inv.open(newline="") as f:
        ledger={}
        for r in csv.DictReader(f,delimiter="\t"):
            key=r["rust_file"]+"::"+r["rust_symbol"]
            if key in ledger:raise ValueError(f"duplicate ledger identity: {key}")
            ledger[key]=r
    observed={}
    for ident,source,proof_file,source_file in records(proof):
        if ident not in ledger:raise ValueError(f"missing original audit identity: {ident}")
        row=ledger[ident];literal=(root/row["rust_file"]).read_text()
        if not source or literal.count(source)!=1:raise ValueError(f"original source bytes differ or are ambiguous: {ident}")
        existing=observed.get(ident)
        if existing and existing["original_source_sha256"]!=digest(source.encode()):
            raise ValueError(f"conflicting complete draft original: {ident}")
        observed[ident]={
            "rust_file":row["rust_file"],"rust_symbol":row["rust_symbol"],
            "status":row["status"],"native_file":row["blood_file"],"native_symbol":row["blood_symbol"],
            "application_evidence":row["evidence"],
            "draft_proof":str((proof/proof_file).relative_to(root)),
            "draft_source_receipt":str((proof/source_file).relative_to(root)),
            "proof_sha256":digest((proof/proof_file).read_bytes()),
            "original_source_sha256":digest(source.encode()),
        }
    pending=[r for r in observed.values() if r["status"]!="implemented-tested"]
    lanes=collections.defaultdict(list)
    for x in sorted(pending,key=lambda p:(p["rust_file"],p["rust_symbol"])):
        lanes[x["rust_file"]].append(x)
    return {"scope":"Existing executed exact original-source draft proof references; literal source checked against current checkout, NOT production parity or automatic promotion. Integrate compatible native symbols only with original and application runtime, prior guards and full regression proof.",
            "ledger_sha256":digest(inv.read_bytes()),"unique_verified_draft_sources":len(observed),
            "pending_draft_count":len(pending),"already_implemented_tested":len(observed)-len(pending),
            "groups":[{"rust_file":name,"pending":len(group),"functions":group} for name,group in sorted(lanes.items(),key=lambda kv:(-len(kv[1]),kv[0]))]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    d=make_queue();a.out.write_text(json.dumps(d,indent=2)+"\n")
    print(json.dumps({k:v for k,v in d.items() if k!="groups"},indent=2))
if __name__=="__main__":main()
