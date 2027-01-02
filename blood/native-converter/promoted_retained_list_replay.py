#!/usr/bin/env python3
"""Actual JDK ArrayList and exact emitted stock Kept class + native hook replay."""
import argparse
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
from nested_stateful_class_hook_differential import cases as previous_nested

HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[1]
CAPTURES={220:"108a41d2",221:"b0652b37",222:"6246f13a",223:"3544cdd6"}
IMPORTS="import java.util.List; import java.util.ArrayList; import net.minecraft.network.chat.Component; import net.minecraft.client.KeyMapping; import org.lwjgl.glfw.GLFW; import net.fabricmc.api.ClientModInitializer;"
BODY="static List<String> all=new ArrayList<>(); static void add(String name){all.add(name);} static String last(){return all.get(all.size()-1);}"
CHAT='Names.add("a"); String last=Names.last(); client.player.sendSystemMessage(Component.literal(last));'
N=257
def source(code=CHAT,members=BODY,extra="",imports=IMPORTS):
 return [{"path":"Test.java","text":imports+' import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents; import org.slf4j.Logger; class Main implements ClientModInitializer { static final KeyMapping KEY=new KeyMapping("key.a.go",GLFW.GLFW_KEY_N,"a"); static class Names { '+members+' } '+extra+' public void onInitializeClient(){ClientTickEvents.END_CLIENT_TICK.register(client->{'+code+'});} }'}]
def repair(files):
 added=[];result=[]
 for f in files:
  text=f["text"];prefix=""
  for name in ("java.util.List","java.util.ArrayList","net.minecraft.network.chat.Component","net.minecraft.client.KeyMapping","org.lwjgl.glfw.GLFW","net.fabricmc.api.ClientModInitializer"):
   simple=name.rsplit(".",1)[1]
   if simple in text and "import "+name+";" not in text:
    prefix+="import "+name+";\n";added.append(name)
  result.append({"path":f["path"],"text":prefix+text})
 return result,added

RENAMED=[{"path":"Test.java","text":source()[0]["text"].replace("Names","History").replace("all","values").replace("add(","push(").replace("values.push(","values.add(").replace("last()","recent()")}]
POSITIVE={
 "renamed-class-field-method-identities":(RENAMED,"History","values"),
 "nonempty-dominates-repeat-add-read":(source('Names.add("a"); String last=Names.last(); Names.add(last); client.player.sendSystemMessage(Component.literal(Names.last()));'),"Names","all"),
 "empty-string-pause-short-circuit":(source('Names.add(""); if(Names.last().isEmpty()&&client.isPaused())return;'),"Names","all"),
 "second-literal-ordered-last":(source('Names.add("a"); Names.add("z"); client.player.sendSystemMessage(Component.literal(Names.last()));'),"Names","all"),
}
GUARDS={
 "read-before-add":source('String last=Names.last(); Names.add("a"); client.player.sendSystemMessage(Component.literal(last));'),
 "null-add":source('Names.add(null); String last=Names.last(); client.player.sendSystemMessage(Component.literal(last));'),
 "reference-rebind":source(members=BODY.replace("all.add(name);","all=new ArrayList<>(); all.add(name);")),
 "reference-alias":source(members=BODY.replace("all.add(name);","List<String> alias=all; alias.add(name);")),
 "null-insertion":source(members=BODY.replace("all.add(name);","all.add(null);")),
 "index-not-last":source(members=BODY.replace("all.size()-1","all.size()-2")),
 "external-caller":source(extra='void more(){Names.add("b");}'),
 "outer-field-escape":source(extra="void leak(){Object x=Names.all;}"),
 "reflective-field":source(extra='void reflect(){Names.class.getDeclaredField("all");}'),
 "reflective-string":source(extra='void reflect(){Class.forName("Main$Names");}'),
 "new-owner":source(extra="void create(){new Names();}"),
 "method-reference":source(extra="void methodRef(){other.run(Names::last);}"),
 "second-tick-owner":source(extra='void another(){ClientTickEvents.END_CLIENT_TICK.register(c->{Names.add("b"); c.player.sendSystemMessage(Component.literal(Names.last()));});}'),
 "public-field":source(members=BODY.replace("static List<String>","public static List<String>")),
 "volatile-field":source(members=BODY.replace("static List<String>","static volatile List<String>")),
 "wrong-collection-import":source(imports=IMPORTS.replace("java.util.ArrayList","fake.ArrayList")),
 "extra-clear-method":source(members=BODY+"static void clear(){all.clear();}"),
 "alias-callback-value":source(code='Names.add("a"); String last=Names.last(); unknown(last);'),
}
JAVA={
 "net/fabricmc/api/ClientModInitializer.java":"package net.fabricmc.api; public interface ClientModInitializer{void onInitializeClient();}",
 "net/minecraft/client/KeyMapping.java":"package net.minecraft.client; public class KeyMapping{public KeyMapping(String k,int n,String c){}}",
 "org/lwjgl/glfw/GLFW.java":"package org.lwjgl.glfw; public class GLFW{public static final int GLFW_KEY_N=78;}",
 "org/slf4j/Logger.java":"package org.slf4j; public interface Logger{}",
 "net/minecraft/network/chat/Component.java":"package net.minecraft.network.chat; public class Component {public final String value; private Component(String s){value=s;} public static Component literal(String s){return new Component(s);}}",
 "net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java":"""package net.fabricmc.fabric.api.client.event.lifecycle.v1;
public final class ClientTickEvents {
 public static final Tick END_CLIENT_TICK=new Tick();
 public static final class Tick {private java.util.function.Consumer<Client> cb;
 public void register(java.util.function.Consumer<Client> c){if(cb!=null)throw new IllegalStateException();cb=c;}
 public void fire(Client c){cb.accept(c);}}
 public static final class Client {
  public final Player player=new Player(); private final boolean paused; public int calls;
  public Client(boolean p){paused=p;} public boolean isPaused(){calls++;return paused;}
 }
 public static final class Player {public final java.util.List<String> chat=new java.util.ArrayList<>();
  public void sendSystemMessage(net.minecraft.network.chat.Component c){chat.add(c.value);}}
}"""
}

def run(args,**kw):return subprocess.run(args,check=True,capture_output=True,timeout=120,**kw).stdout
def jrun(args,**kw):return json.loads(run(args,**kw))
def write(root,files):
 root.mkdir(exist_ok=True)
 for f in files:
  p=root/f["path"];p.parent.mkdir(parents=True,exist_ok=True);p.write_text(f["text"])
def front(bin,folder,lib,env):return jrun([bin,"convert",folder,"--json","--library",lib],env=env)
FIELDS=("hooks","sunrise","settings","variables","classes","converted","statements","key_defaults","kept")
def java_trace(java,root,name,files,class_name,field):
 dir=root/("java-"+name);write(dir,files)
 for path,src in JAVA.items():write(dir,[{"path":path,"text":src}])
 runner=f"""import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
class Runner {{
 static java.util.List<?> list()throws Exception {{
  var field=Main.{class_name}.class.getDeclaredField("{field}");field.setAccessible(true);
  return (java.util.List<?>)field.get(null);
 }}
 static void observe(int i,boolean paused,int calls,java.util.List<String> chat)throws Exception {{
  var l=list();String last=l.isEmpty()?"<none>":String.valueOf(l.get(l.size()-1));
  System.out.println(i+"|"+paused+"|"+calls+"|"+l.size()+"|"+last+"|"+chat.size()+"|"+String.join(",",chat));
 }}
 public static void main(String[] a)throws Exception {{
  new Main().onInitializeClient();observe(-1,false,0,java.util.List.of());
  for(int i=0;i<{N};i++){{boolean paused=i%7==0||i%13==0;var c=new ClientTickEvents.Client(paused);
   ClientTickEvents.END_CLIENT_TICK.fire(c);observe(i,paused,c.calls,c.player.chat);}}
 }}
}}"""
 write(dir,[{"path":"Runner.java","text":runner}]);dest=dir/"out";dest.mkdir()
 run([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",dest,*sorted(dir.rglob("*.java"))])
 return run([java,"-cp",dest,"Runner"]).decode().splitlines()

def class_mod(report,kept):
 assert len(report["classes"])==1,report
 module,code=report["classes"][0]
 return module,"mod classes {\n"+kept+"\npub mod "+module+" {\n"+code+"\n}\n}\n"
def hook_lines(report,target):
 return report[target].get("client_tick_post",report["hooks"]["client_tick_post"])[0]["lines"]

def rust_trace(rustc,root,name,report,kept,class_name,field,target,opt):
 module,classes=class_mod(report,kept)
 code="\n".join(hook_lines(report,target))
 src=classes+f"""use classes::{module}::{class_name};
use std::cell::Cell;
struct Text(String); impl Text{{fn literal(s:impl Into<String>)->Self{{Self(s.into())}}}}
struct Host{{paused:bool,calls:Cell<i32>,chat:Vec<String>}}
impl Host{{fn is_paused(&self)->bool{{self.calls.set(self.calls.get()+1);self.paused}}fn chat_line(&mut self,t:Text)->Result<(),()>{{self.chat.push(t.0);Ok(())}}}}
fn tick(host:&mut Host){{
{code}
}}
fn observe(i:i32,paused:bool,calls:i32,chat:&[String]){{
 let list={class_name}::{field}().read();
 let last=list.last().map(|x|x.as_str()).unwrap_or("<none>");
 println!("{{}}|{{}}|{{}}|{{}}|{{}}|{{}}|{{}}",i,paused,calls,list.len(),last,chat.len(),chat.join(","));
}}
fn main(){{
 observe(-1,false,0,&[]);
 for i in 0..{N} {{let paused=i%7==0||i%13==0;let mut host=Host{{paused,calls:Cell::new(0),chat:vec![]}};
 tick(&mut host);observe(i,paused,host.calls.get(),&host.chat);}}
}}
"""
 p=root/("rust-"+name+"-"+target+("-opt" if opt else "")+".rs");p.write_text(src)
 binary=p.with_suffix("");args=[rustc,"--edition=2024","--crate-name","list_probe",p,"-o",binary]
 if opt:args.append("-O")
 run(args)
 return run([binary]).decode().splitlines()

def sdk_check(a,root,target,cases,kept):
 sdk=getattr(a,target);lock=getattr(a,target+"_lock")
 folder=root/("sdk-"+target);folder.mkdir();(folder/"src").mkdir()
 (folder/"Cargo.toml").write_text('[package]\nname="hopper-hud-wave-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={package='+json.dumps(target+"-mod-api")+',path='+json.dumps(str(sdk.resolve()))+'}\n')
 shutil.copyfile(lock,folder/"Cargo.lock")
 parts=["#![allow(dead_code,unused_imports,unused_variables)]"]
 for i,(report,_,_,_) in enumerate(cases):
  _,classes=class_mod(report,kept);code="\n".join(hook_lines(report,"hooks" if target=="horizon" else "sunrise"))
  parts.append(f"mod case_{i}{{\n{classes}\nuse mod_api::Text;\nfn hook(host:&mut dyn mod_api::ClientHost){{\n{code}\n}}\n}}")
 source="\n".join(parts);(folder/"src/lib.rs").write_text(source)
 env=dict(os.environ);env["CARGO_TARGET_DIR"]=str(a.target.resolve());env["CARGO_BUILD_JOBS"]="1"
 p=subprocess.run([a.cargo,"check","--offline","--tests"],env=env,cwd=folder,capture_output=True,text=True,timeout=240)
 assert p.returncode==0,(target,p.stderr[-8000:],source)
 return {"cases":len(cases),"actual_sdk_host_typecheck":"passed","sdk_linked_runtime":"not-run","host_source_sha256":hashlib.sha256(source.encode()).hexdigest(),"sdk_manifest_sha256":hashlib.sha256((sdk/"Cargo.toml").read_bytes()).hexdigest()}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for role in ("baseline","baseline_backend","backend","reference","oracle","java","cargo","rustc","horizon","sunrise","horizon_lock","sunrise_lock","target"):
  p.add_argument("--"+role.replace("_","-"),type=pathlib.Path,required=True)
 p.add_argument("--front",type=pathlib.Path);a=p.parse_args()
 cases={name:(files,"positive",c,field,None) for name,(files,c,field) in POSITIVE.items()}
 cases.update({name:(files,"refuse",None,None,None) for name,files in GUARDS.items()})
 captures={}
 for entry in json.loads((HERE/"promoted-retained-list-original.json").read_text()):
  i=entry["row"];files=entry["files"];sha=hashlib.sha256(json.dumps(files).encode()).hexdigest();assert sha.startswith(CAPTURES[i])
  proper,added=repair(files);captures[str(i)]={"raw_sha256":sha,"proper_sha256":hashlib.sha256(json.dumps(proper).encode()).hexdigest(),"genuine_imports_added":added}
  cases[f"original-{i}-raw"]=(files,"refuse",None,None,i)
  cases[f"original-{i}-proper"]=(proper,"positive" if i in (220,221) else "refuse","Names","all",i)
 for name,text,*_ in previous_nested():cases["prior-nested-"+name]=([{"path":"Main.java","text":text}],"prior",None,None,None)
 cases["prior-private-final"]=(source(members=BODY.replace("static List<String>","private static final List<String>")),"prior",None,None,None)
 cases["prior-static-final-no-chat-import"]=(source(members=BODY.replace("static List<String>","static final List<String>"),imports=IMPORTS.replace("import net.minecraft.network.chat.Component;","")),"prior",None,None,None)
 kept=(REPO/"core/src/convert/classes/kept.txt").read_text()
 rows=[];sdk_cases=[]
 with tempfile.TemporaryDirectory(prefix="promoted-retained-list-") as td:
  root=pathlib.Path(td);lib=root/"library";lib.mkdir();env=dict(os.environ);env.pop("HOPPER_BLOOD_NATIVE_CONVERT",None);env["HOPPER_RUST_BIN"]=str(root/"no-fallback")
  for name,(files,mode,c,field,index) in cases.items():
   folder=root/name;write(folder,files);req=json.dumps(files).encode()
   old=front(a.baseline,folder,lib,env);original_cli=front(a.reference,folder,lib,env)
   before=jrun([a.baseline_backend],input=req);before["classes"]=before["classes"]["files"]
   blood=jrun([a.backend],input=req);class_model=blood["classes"];blood["classes"]=class_model["files"]
   stock=jrun([a.oracle,lib],input=req)
   projection={k:blood[k] for k in old};exact=projection==old;core_exact=all(before[k]==blood[k] for k in FIELDS)
   if a.front:assert front(a.front,folder,lib,env)==projection,(name,"default CLI mismatch")
   trace=None;model_runs={};original_runs={};diff=[k for k in FIELDS if stock[k]!=blood[k]]
   if mode=="positive":
    assert not blood["complete"] and blood["converted"]==blood["statements"]>old["converted"] and class_model["keeps"] and class_model["left"]==0,(name,blood)
    trace=java_trace(a.java,root,name,files,c,field)
    for target in ("hooks","sunrise"):
     for opt in (False,True):
      actual=rust_trace(a.rustc,root,name,blood,kept,c,field,target,opt)
      assert actual==trace,(name,target,opt,trace[:4],actual[:4])
      model_runs[f"{target}-{opt}"]=hashlib.sha256("\n".join(actual).encode()).hexdigest()
      if index in (220,221):
       assert stock["converted"]==stock["statements"]==blood["converted"] and diff==["classes"],(name,diff,stock,blood)
       previous=rust_trace(a.rustc,root,name+"-original",stock,kept,c,field,target,opt)
       assert previous==trace,(name,"original",target,opt)
       original_runs[f"{target}-{opt}"]=hashlib.sha256("\n".join(previous).encode()).hexdigest()
    sdk_cases.append((blood,c,field,trace))
   else:assert exact and core_exact,(name,old,projection,before,blood)
   rows.append({"case":name,"mode":mode,"original_capture_row":index,"source_sha256":hashlib.sha256(req).hexdigest(),"baseline":[old["converted"],old["statements"]],"native":[blood["converted"],blood["statements"]],"rust":[stock["converted"],stock["statements"]],"baseline_exact":exact,"core_exact":core_exact,"original_core_differences":diff,"original_cli_exact":original_cli==projection,"jvm_trace_sha256":hashlib.sha256("\n".join(trace).encode()).hexdigest() if trace else None,"jvm_observations":len(trace or []),"jvm_head":trace[:4] if trace else [],"jvm_tail":trace[-4:] if trace else [],"native_recording_runs":model_runs,"original_recording_runs":original_runs})
  sdk={target:sdk_check(a,root,target,sdk_cases,kept) for target in ("horizon","sunrise")}
  hashes={}
  for role in ("baseline","baseline_backend","backend","reference","oracle","front"):
   path=getattr(a,role)
   if path:
    with path.open("rb") as f:hashes[role]=hashlib.file_digest(f,"sha256").hexdigest()
  print(json.dumps({"cases":len(rows),"positive":sum(r["mode"]=="positive" for r in rows),"unchanged_prior":sum(r["mode"]=="prior" for r in rows),"unchanged_guards":sum(r["mode"]=="refuse" for r in rows),"default_cli_replays":len(rows) if a.front else 0,"ticks_per_positive":N,"captures":captures,"kept_source_sha256":hashlib.sha256(kept.encode()).hexdigest(),"sdk":sdk,"binary_sha256":hashes,"rows":rows},indent=2))
if __name__=="__main__":main()
