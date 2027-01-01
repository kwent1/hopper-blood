#!/usr/bin/env python3
"""Fail closed when an actual original converter replay regresses.

Compare two receipts generated with original_converter_corpus.py. This gate
only checks recorded evidence consistency; it does not certify Java semantics,
all original declarations, SDK admission or gameplay.
"""
import argparse
import json
import pathlib
import sys

def rows(receipt):
    result={}
    for r in receipt["rows"]:
        key=r["input_sha256"]
        if key in result: raise ValueError("duplicate receipt input")
        result[key]=r
    return result

def compare(before,after):
    problems=[]
    a,b=rows(before),rows(after)
    if before.get("capture_sha256") != after.get("capture_sha256"):problems.append("capture digest mismatch")
    previous=before.get("binary_sha256",{})
    current=after.get("binary_sha256",{})
    if not previous.get("rust") or previous.get("rust")!=current.get("rust"):problems.append("original binary digest mismatch")
    if not previous.get("blood") or previous.get("blood")!=current.get("previous"):problems.append("previous native binary digest mismatch")
    if not current.get("blood"):problems.append("current native binary digest missing")
    if a.keys()!=b.keys():problems.append("capture input identities changed")
    for name,receipt,table in [("before",before,a),("after",after,b)]:
        if receipt.get("replayed")!=len(table) or receipt.get("input_count")!=len(table):problems.append(f"{name}: incomplete replay")
        if receipt.get("timeouts") or receipt.get("duplicate_paths"):problems.append(f"{name}: timeouts or duplicate paths")
        if receipt.get("current_exact")!=sum(r.get("current_exact") is True for r in table.values()):problems.append(f"{name}: exact count mismatch")
        if any(type(r.get("current_exact")) is not bool for r in table.values()):problems.append(f"{name}: malformed exact field")
    reg=[]
    improvements=[]
    for key in sorted(a.keys() & b.keys()):
        p,q=a[key],b[key]
        reason=[]
        if p.get("status") is None or q.get("status") is None or len(p["status"])!=3 or len(q["status"])!=3: reason.append("malformed process status")
        elif len(set(q["status"]))!=1 or p["status"][0]!=q["status"][0]:reason.append("original/native exit mismatch")
        if p.get("files")!=q.get("files"):reason.append("file count changed")
        if p.get("current_exact")!=q.get("previous_exact"):reason.append("previous exact value inconsistent")
        if p.get("current_exact") and not q.get("current_exact"):reason.append("prior exact lost")
        if p.get("non_json_or_failure")!=q.get("non_json_or_failure"):reason.append("JSON/failure shape changed")
        for x in ("converted","class_files"):
            orig="original_"+x
            native="current_"+x
            prev="previous_"+x
            if p.get("non_json_or_failure") or q.get("non_json_or_failure"):continue
            if any(type(v) is not int or v<0 for v in (p.get(orig),q.get(orig),p.get(native),q.get(native),q.get(prev))):
                reason.append(f"malformed {x} count");continue
            if p[orig]!=q[orig]:reason.append(f"original {x} count changed")
            if p[native]!=q[prev]:reason.append(f"previous {x} count inconsistent")
            if q[native]<p[native]:reason.append(f"native {x} count lower")
        if reason:reg.append({"input_sha256":key,"reasons":reason})
        if q.get("current_exact") and not p.get("current_exact"):improvements.append(key)
    return {"scope":"Recorded original-converter corpus regression gate; not complete semantic/gameplay parity.",
            "capture_sha256":after.get("capture_sha256"),"inputs":len(b),
            "previous_exact":before.get("current_exact"),"current_exact":after.get("current_exact"),
            "new_exact":improvements,"receipt_errors":problems,"regressions":reg,
            "pass":not problems and not reg}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--before",required=True,type=pathlib.Path);p.add_argument("--after",required=True,type=pathlib.Path);p.add_argument("--out",type=pathlib.Path)
    a=p.parse_args()
    try:r=compare(json.loads(a.before.read_text()),json.loads(a.after.read_text()))
    except (ValueError,TypeError,KeyError) as e: r={"pass":False,"receipt_errors":[str(e)]}
    result=json.dumps(r,indent=2)+"\n"
    if a.out:a.out.write_text(result)
    print(result,end="")
    return 0 if r["pass"] else 1
if __name__=="__main__":sys.exit(main())
