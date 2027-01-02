#!/usr/bin/env python3
"""Closed non-final primitive snapshots: actual original capture and JVM/target proof."""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import bounded_collection_replay as common
import retained_primitive_replay as rp
import retained_getter_replay as rg
import local_hygiene_replay as lh

HERE=pathlib.Path(__file__).resolve().parent
def source(fields,code,extra="",imports="import net.minecraft.network.chat.Component;"):
 return [{"path":"Main.java","text":"package demo;import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;"+imports+" class Main {"+fields+extra+" void init(){ClientTickEvents.END_CLIENT_TICK.register(client->{"+code+"});}}"}]

def repair(files):
 result=[];added=[]
 for f in files:
  text=f["text"];prefix=""
  for name in ("net.minecraft.client.KeyMapping","org.lwjgl.glfw.GLFW","net.minecraft.network.chat.Component","net.fabricmc.api.ClientModInitializer"):
   simple=name.rsplit(".",1)[1]
   if simple in text and "import "+name+";" not in text:
    prefix+="import "+name+";\n";added.append(name)
  if prefix and "package " in text:
   at=text.index(";",text.index("package "))+1;text=text[:at]+"\n"+prefix+text[at:]
  else:text=prefix+text
  result.append({"path":f["path"],"text":text})
 return result,added

POSITIVE={
 "closed-default-false-and-independent-chat":(source("static boolean disabled;",'if(disabled)client.player.sendSystemMessage(Component.literal("bad"));client.player.sendSystemMessage(Component.literal(""+disabled));'),[]),
 "closed-width-qualified-owner":(source("static int small=3;static long large=3000000000L;static boolean empty;",'client.player.sendSystemMessage(Component.literal(""+Main.small+"/"+large+"/"+empty));'),[]),
 "closed-condition-and-overflow":(source("static int limit=2147483647;static long total;",'if(limit>0){client.player.sendSystemMessage(Component.literal(""+(limit+1)+"/"+total));}'),[]),
 "closed-default-int-and-long":(source("static int n;static long wide;",'client.player.sendSystemMessage(Component.literal(""+n+"/"+wide));'),[]),
 "closed-readonly-and-actual-mutating-state":(source("static int count;static int limit=2;",'count++;if(count>limit)client.player.sendSystemMessage(Component.literal(""+count));'),[rp.field("count","int")]),
 "closed-literal-boolean-negation":(source("static boolean flag=false;",'if(!flag)client.player.sendSystemMessage(Component.literal("yes"));'),[]),
}
GUARDS={
 "partial-body":source("static boolean on=true;","if(on)unknown();"),
 "other-method-write":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));',"void reset(){on=false;}"),
 "private-kept-boundary":source("private static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));'),
 "public-open-boundary":source("public static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));'),
 "volatile-owner":source("static volatile boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));'),
 "reflection-class-literal":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));',"Object x=Main.class;"),
 "reflective-string-name":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));','void reflect(){unknown("on");}'),
 "shift-assignment":source("static int n=3;",'client.player.sendSystemMessage(Component.literal(""+n));n<<=1;'),
 "unsigned-shift-assignment":source("static int n=3;",'client.player.sendSystemMessage(Component.literal(""+n));n>>>=1;'),
 "unknown-initializer":source("static boolean on=load();",'if(on)client.player.sendSystemMessage(Component.literal("a"));'),
 "other-receiver":source("static boolean on=true;",'if(other.on)client.player.sendSystemMessage(Component.literal("a"));'),
 "captured-read":source("static boolean on=true;",'other.run(()->{if(on)client.player.sendSystemMessage(Component.literal("a"));});'),
 "client-execute-capture":source("static boolean on=true;",'client.execute(()->{if(on)client.player.sendSystemMessage(Component.literal("a"));});'),
 "method-reference-listener":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a")); client.execute(this::more);',"void more(){}"),
 "unresolved-text-import":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));',imports=""),
 "cross-source-reader":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));')+[{"path":"Other.java","text":"package demo;class Other{boolean read(){return Main.on;}}"}],
 "cross-source-writer":source("static boolean on=true;",'if(on)client.player.sendSystemMessage(Component.literal("a"));')+[{"path":"Other.java","text":"package demo;class Other{void reset(){Main.on=false;}}"}],
 "shadow-local-declaration":source("static boolean on=true;",'boolean on=false;if(on)client.player.sendSystemMessage(Component.literal("a"));'),
}
JAVA=dict(lh.JAVA)
JAVA.update({
 "net/fabricmc/api/ClientModInitializer.java":"package net.fabricmc.api;public interface ClientModInitializer{void onInitializeClient();}",
 "org/slf4j/Logger.java":"package org.slf4j;public interface Logger{}",
 "org/lwjgl/glfw/GLFW.java":"package org.lwjgl.glfw;public class GLFW{public static final int GLFW_KEY_N=78;}",
})

def java_trace(java,root,name,files,fields):
 folder=root/("java-"+name);lh.write(folder,files)
 for filename,src in JAVA.items():
  if filename!="Probe.java":lh.write(folder,[{"path":filename,"text":src}])
 package="demo" if "package demo;" in files[0]["text"] else ""
 state='System.out.println("S:"+'+'+"/"+'.join("Main."+f[0] for f in fields)+');' if fields else ''
 probe=(f"package {package};" if package else "")+"""import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
class Probe{public static void main(String[] a)throws Exception{var main=new Main();java.lang.reflect.Method start;
try{start=Main.class.getDeclaredMethod("init");}catch(NoSuchMethodException e){start=Main.class.getDeclaredMethod("onInitializeClient");}
start.invoke(main);for(int i=0;i<3;i++){ClientTickEvents.END_CLIENT_TICK.fire();"""+state+"}}}"
 lh.write(folder,[{"path":"Probe.java","text":probe}]);dest=folder/"out";dest.mkdir()
 common.run([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",dest,*sorted(folder.rglob("*.java"))])
 return common.run([java,"-cp",dest,("demo." if package else "")+"Probe"]).decode().splitlines()

def generated_source(cases,host):
 parts=["#![allow(dead_code,unused_variables,unused_imports,unused_mut,unreachable_code)]"]
 if host:parts.append("use mod_api::Text;")
 else:parts.append(lh.RUST_MODEL)
 for i,(lines,decls,trace,fields) in enumerate(cases):
  code="\n".join(lines);vars_code="\n".join(v[1] for v in decls)
  if host:parts.append(f"mod case_{i}{{use super::*;\n{rp.ATOMIC}\n{vars_code}\nfn hook(host:&mut dyn mod_api::ClientHost){{\n{code}\n}}\n}}")
  else:
   state=",".join(f[1]+".load(Relaxed)" for f in fields);format_s="/".join("{}" for _ in fields)
   observe=f'p.trace.push(format!("S:{format_s}",{state}));' if fields else ""
   parts.append(f"mod case_{i}{{use super::*;\n{rp.ATOMIC}\n{vars_code}\nfn hook(host:&mut Probe){{\n{code}\n}}\n#[test]fn run(){{let mut p=Probe::default();for _ in 0..3{{hook(&mut p);{observe}}}assert_eq!(p.trace,vec!{json.dumps(trace)});}}\n}}")
 return "\n".join(parts)

def rust_runtime(rustc,root,target,cases):
 src=generated_source(cases,False);path=root/("recording-"+target+".rs");path.write_text(src);results={}
 for mode in ("debug","optimized"):
  exe=root/(target+"-"+mode);args=[rustc,"--test","--edition=2024","--crate-name","readonly_snapshot",path,"-o",exe]
  if mode=="optimized":args.append("-O")
  common.run(args);results[mode]=common.run([exe]).decode().strip()
 return {"cases":len(cases),"debug_runtime":"passed","optimized_runtime":"passed","model_source_sha256":hashlib.sha256(src.encode()).hexdigest(),"test_output":results}
def sdk_check(a,root,target,cases):
 sdk=getattr(a,target);lock=getattr(a,target+"_lock")
 folder=root/("sdk-"+target);folder.mkdir();(folder/"src").mkdir()
 (folder/"Cargo.toml").write_text('[package]\nname="hopper-hud-wave-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={package='+json.dumps(target+"-mod-api")+',path='+json.dumps(str(sdk.resolve()))+'}\n')
 shutil.copyfile(lock,folder/"Cargo.lock")
 text=generated_source(cases,True);(folder/"src/lib.rs").write_text(text)
 env=dict(os.environ);env["CARGO_TARGET_DIR"]=str(a.target.resolve());env["CARGO_BUILD_JOBS"]="1"
 p=subprocess.run([a.cargo,"check","--offline","--tests"],env=env,cwd=folder,capture_output=True,text=True,timeout=240)
 assert p.returncode==0,(target,p.stderr[-8000:],text)
 return {"cases":len(cases),"actual_sdk_host_typecheck":"passed","sdk_linked_runtime":"not-run","host_source_sha256":hashlib.sha256(text.encode()).hexdigest(),"sdk_manifest_sha256":hashlib.sha256((sdk/"Cargo.toml").read_bytes()).hexdigest()}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for role in ("baseline","baseline_backend","backend","reference","oracle","java","cargo","rustc","horizon","sunrise","horizon_lock","sunrise_lock","target"):
  p.add_argument("--"+role.replace("_","-"),type=pathlib.Path,required=True)
 p.add_argument("--front",type=pathlib.Path);a=p.parse_args()
 cases={name:(files,"positive",fields) for name,(files,fields) in POSITIVE.items()}
 cases.update({name:(files,"refuse",[]) for name,files in GUARDS.items()})
 raw=json.loads((HERE/"readonly-state-original.json").read_text());sha=hashlib.sha256(json.dumps(raw).encode()).hexdigest();assert sha.startswith("1328a8c21fe3")
 proper,added=repair(raw);cases["original-324-raw"]=(raw,"refuse",[]);cases["original-324-proper"]=(proper,"positive",[])
 for row in json.loads((HERE/"readonly-state-prior.json").read_text()):
  i=row["row"];files=row["files"];cases[f"prior-original-{i}-raw"]=(files,"prior",[])
  cases[f"prior-original-{i}-imports"]=(repair(files)[0],"prior",[])
 for name,files in rg.previous_cases().items():cases["previous-"+name]=(files,"prior",[])
 rows=[];models={"horizon":[],"sunrise":[]}
 with tempfile.TemporaryDirectory(prefix="readonly-state-") as td:
  root=pathlib.Path(td);lib=root/"library";lib.mkdir();env=dict(os.environ);env.pop("HOPPER_BLOOD_NATIVE_CONVERT",None);env["HOPPER_RUST_BIN"]=str(root/"no-fallback")
  for name,(files,mode,fields) in cases.items():
   folder=root/name;lh.write(folder,files);req=json.dumps(files).encode()
   old=common.front(a.baseline,folder,lib,env);stock_cli=common.front(a.reference,folder,lib,env)
   before=common.js([a.baseline_backend],input=req);before["classes"]=before["classes"]["files"]
   stock=common.js([a.oracle,lib],input=req)
   blood=common.js([a.backend],input=req);class_model=blood["classes"];blood["classes"]=class_model["files"]
   projection={k:blood[k] for k in old};exact=projection==old;core_exact=all(before[k]==blood[k] for k in common.FIELDS)
   if a.front:assert common.front(a.front,folder,lib,env)==projection,(name,"default CLI mismatch")
   trace=None;diff=[k for k in common.FIELDS if stock[k]!=blood[k]]
   if mode=="positive":
    assert not blood["complete"] and blood["converted"]==blood["statements"]>old["converted"],(name,old,blood)
    assert sorted(x[0] for x in blood["variables"])==sorted(f[1] for f in fields),(name,blood["variables"])
    assert not class_model["keeps"],(name,class_model)
    trace=java_trace(a.java,root,name,files,fields)
    for target,key in (("horizon","hooks"),("sunrise","sunrise")):
     lines=blood[key].get("client_tick_post",blood["hooks"]["client_tick_post"])[0]["lines"]
     assert not any(l.strip().startswith("// TODO") for l in lines),name
     models[target].append((lines,blood["variables"],trace,fields))
    if name=="original-324-proper":
     assert old["converted"]==stock["converted"]==0 and old["statements"]==stock["statements"]==1
     assert blood["converted"]==blood["statements"]==2 and trace==["a"]*3
   else:assert exact and core_exact,(name,projection,old,blood,before)
   rows.append({"case":name,"mode":mode,"source_sha256":hashlib.sha256(req).hexdigest(),"baseline":[old["converted"],old["statements"]],"native":[blood["converted"],blood["statements"]],"rust":[stock["converted"],stock["statements"]],"baseline_exact":exact,"core_exact":core_exact,"original_differences":diff,"original_cli_exact":stock_cli==projection,"jvm_trace":trace})
  sdk={};runtime={}
  for target in ("horizon","sunrise"):
   sdk[target]=sdk_check(a,root,target,models[target]);runtime[target]=rust_runtime(a.rustc,root,target,models[target])
  hashes={}
  for role in ("baseline","baseline_backend","backend","reference","oracle","front"):
   path=getattr(a,role)
   if path:
    with path.open("rb") as f:hashes[role]=hashlib.file_digest(f,"sha256").hexdigest()
  print(json.dumps({"cases":len(rows),"unique_source_requests":len({r["source_sha256"] for r in rows}),"positive":sum(r["mode"]=="positive" for r in rows),"prior_unchanged":sum(r["mode"]=="prior" for r in rows),"negative_unchanged":sum(r["mode"]=="refuse" for r in rows),"default_cli_replays":len(rows) if a.front else 0,"original_capture_sha256":sha,"proper_import_sha256":hashlib.sha256(json.dumps(proper).encode()).hexdigest(),"genuine_imports_added":added,"sdk":sdk,"recording_runtime":runtime,"binary_sha256":hashes,"rows":rows},indent=2))
if __name__=="__main__":main()
