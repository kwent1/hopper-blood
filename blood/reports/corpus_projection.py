"""Exact, typed JSON-field difference projection for original CLI receipts."""
from __future__ import annotations
import collections
import json

def match_value(left, right):
    # Python compares True == 1 and int == float. Preserve the JSON types.
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(match_value(v,right[k]) for k,v in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(match_value(a,b) for a,b in zip(left,right))
    return left == right

def field_differences(original, native):
    if not isinstance(original,dict) or not isinstance(native,dict):
        raise ValueError("original and native reports must be JSON objects")
    missing=sorted(set(original)-set(native))
    additional=sorted(set(native)-set(original))
    changed=sorted(k for k in original.keys() & native.keys() if not match_value(original[k],native[k]))
    return {"missing_fields":missing,"additional_fields":additional,"changed_fields":changed}

def projection_lane(differences, exact_bytes):
    fields=set(differences["missing_fields"]+differences["additional_fields"]+differences["changed_fields"])
    if exact_bytes:
        if fields: raise ValueError("byte-exact results cannot have different fields")
        return "exact"
    if not fields: return "serialization-only"
    if fields <= {"classes"}: return "class-emission"
    if fields <= {"hooks","converted","statements","kept"}: return "hook-emission"
    if fields.isdisjoint({"classes","hooks","converted","statements","kept"}): return "metadata-only"
    return "mixed-projection"

def projection_summary(rows):
    counts=collections.Counter()
    fields=collections.Counter()
    for row in rows:
        proj=row.get("current_projection")
        if proj is None:
            counts["non-report"]+=1
            continue
        counts[proj["lane"]]+=1
        fields.update(set(proj["missing_fields"]+proj["additional_fields"]+proj["changed_fields"]))
    return {"lanes":dict(sorted(counts.items())),"differing_field_counts":dict(sorted(fields.items()))}
