#!/usr/bin/env python3
"""Проверяет реальные fixtures tests.rs двумя исполняемыми файлами (не требует сети)."""
import argparse, json, pathlib, re, subprocess, tempfile
p=argparse.ArgumentParser()
p.add_argument("--rust", required=True, type=pathlib.Path)
p.add_argument("--blood", required=True, type=pathlib.Path)
p.add_argument("--upstream", required=True, type=pathlib.Path)
a=p.parse_args()
rust=a.rust.resolve()
blood=a.blood.resolve()
upstream=a.upstream.resolve()
source=(upstream/"core/src/convert/tests.rs").read_text()
cases=[
    "key_loop_in_a_tick","audit_h11_colliding_source_keys_get_distinct_ids",
    "chat_and_null_checks","hud_drawing_and_messages","hud_elements_by_layer",
    "join_and_leave","more_client_rules","neoforge_subscribed_tick",
    "neoforge_add_listener_draws","neoforge_chat_cancel_and_guard","neoforge_hud_layers",
    "an_event_registration_under_a_condition_stays_java",
    "a_command_registration_callback_under_a_condition_stays_java",
    "a_registration_keeps_its_outer_conditions","a_registration_in_a_catch_keeps_the_try",
    "a_shared_registration_guard_is_written_once_per_hook",
]
keys=("hooks","key_defaults","statements","converted","kept","classes")
def project(result, native):
    out={k: result[k] for k in keys}
    if native: out["classes"]=out["classes"]["files"]
    return out
def run(cmd, **kwargs):
    r=subprocess.run(cmd, timeout=20, text=True,capture_output=True,check=True,**kwargs)
    return json.loads(r.stdout)
results={}
for n in cases:
    m=re.search(r'fn '+n+r'\(\) \{\s*let c = run\(r#"(.*?)"#\);', source,re.S)
    if not m: raise RuntimeError("missing fixture "+n)
    with tempfile.TemporaryDirectory(prefix="hopper-converter-parity-") as tmp:
        (pathlib.Path(tmp)/"Test.java").write_text(m[1])
        baseline=project(run([str(rust),"convert",tmp,"--json"],cwd=upstream),False)
        port=project(run([str(blood)],input=json.dumps([{"path":"Test.java","text":m[1]}])),True)
        diff=[k for k in keys if baseline[k]!=port[k]]
        results[n]={"matches":not diff,"differences":diff,"rust_converted":baseline["converted"],"blood_converted":port["converted"]}
print(json.dumps({"exact":sum(r["matches"] for r in results.values()),"total":len(results),"fixtures":results},ensure_ascii=False,indent=2))
