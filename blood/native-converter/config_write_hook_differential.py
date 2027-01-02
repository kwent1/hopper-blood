#!/usr/bin/env python3
"""Actual registered config write source, original/native core and JVM/Rust state."""
import argparse,concurrent.futures,json,tempfile
from pathlib import Path
from stateful_class_hook_differential import invoke,report,digest,summary
from config_alias_hook_differential import CONFIG,REG_AUTO,ENTRIES,core,PROJ,cases as alias_cases
from config_read_hook_differential import REG_READ,cases as read_cases
from config_screen_hook_differential import main_source,files,cases as screen_cases
from config_persistence_replay import CASES as persistence_cases

DEFAULT="if(config.hideCrosshair){config.hideCrosshair=false;} config.hud.shown=!config.hud.shown; ModConfig.save();"
def source(body=DEFAULT,init="config=ModConfig.get();"):return files(main_source(body,init))
def cases():
    for name,body,init in [
        ("retained_slot",DEFAULT,"config=ModConfig.get();"),
        ("qualified_retained_slot",DEFAULT.replace("config.","Main.config."),"config=ModConfig.get();"),
        ("unconditional_root","config.hideCrosshair=true; ModConfig.save();","config=ModConfig.get();"),
        ("player_then_retained_slot","if(client.player==null)return; "+DEFAULT,"config=ModConfig.get();"),
        ("config_early_return","if(config.hideCrosshair)return; config.hud.shown = true; ModConfig.save();","config=ModConfig.get();"),
        ("branch_write_and_save","if(config.hideCrosshair){config.hud.shown=true;ModConfig.save();}","config=ModConfig.get();"),
        ("exact_getter_nested","ModConfig.get().hud.shown=!ModConfig.get().hud.shown; ModConfig.save();","config=ModConfig.get();"),
        ("registered_getter_no_slot_init","ModConfig.get().hud.shown=!ModConfig.get().hud.shown; ModConfig.save();",""),
    ]:yield name,source(body,init),True
    m=main_source(DEFAULT)
    for name,fs in [
        ("missing_save",source("config.hud.shown=true;")),
        ("return_after_write",source("config.hud.shown=true; if(config.hideCrosshair)return; ModConfig.save();")),
        ("conditional_only_then_save",source("if(config.hideCrosshair){config.hud.shown=true;} ModConfig.save();")),
        ("write_after_branch_save",source("if(config.hideCrosshair){config.hud.shown=true;ModConfig.save();} config.hud.shown=false;")),
        ("duplicate_save",source("config.hud.shown=true; ModConfig.save(); ModConfig.save();")),
        ("effect_after_save",source("config.hud.shown=true; ModConfig.save(); foreign();")),
        ("effect_before_save",source("config.hud.shown=true; foreign(); ModConfig.save();")),
        ("unknown_rhs",source("config.hud.shown=other(); ModConfig.save();")),
        ("excluded_field",source("config.secret=true; ModConfig.save();")),
        ("unproved_range_write",source("config.size=7; ModConfig.save();")),
        ("unproved_enum_write",source("config.mode=ModConfig.Mode.LEFT; ModConfig.save();")),
        ("nested_owner_replaced",source("config.hud=new ModConfig.Hud(); ModConfig.save();")),
        ("root_owner_replaced",source("config=new ModConfig(); config.hud.shown=true; ModConfig.save();")),
        ("foreign_owner",source("foreignConfig.hud.shown=true; ModConfig.save();")),
        ("unproved_alternative",source("if(config.hideCrosshair){config.hud.shown=true;}else{config.hud.shown=false;} ModConfig.save();")),
        ("uninitialized_slot",source("config.hud.shown=true; ModConfig.save();","")),
        ("malformed_initializer",files(m.replace("config=ModConfig.get();","return config=ModConfig.get();"))),
        ("malformed_registration_return",files(m.replace("ClientTickEvents.END_CLIENT_TICK.register(client ->","return ClientTickEvents.END_CLIENT_TICK.register(client ->"))),
        ("fresh_wrong_instance",files(m.replace("config=ModConfig.get();","config=new ModConfig();"))),
        ("reassigned_slot",files(m.replace("config=ModConfig.get();","config=ModConfig.get();config=ModConfig.get();"))),
        ("volatile_slot",files(m.replace("private static ModConfig config;","private static volatile ModConfig config;"))),
        ("wrong_serializer",files(m.replace("GsonConfigSerializer::new","CustomSerializer::new"))),
        ("fake_config_import",files(m.replace("import me.shedaniel.autoconfig.AutoConfig;","import fake.AutoConfig;"))),
        ("owned_null",files(m,CONFIG.replace("public Hud hud=new Hud();","public Hud hud=null;"))),
        ("observable_save",files(m,CONFIG.replace("AutoConfig.getConfigHolder(ModConfig.class).save();","foreign();AutoConfig.getConfigHolder(ModConfig.class).save();"))),
        ("private_nested",files(m,CONFIG.replace("public boolean shown;","private boolean shown;"))),
        ("save_foreign_class",source("config.hud.shown=true; Other.save();")),
        ("shadowed_holder",files(m,CONFIG.replace("public boolean hideCrosshair","public static AutoConfig AutoConfig; public boolean hideCrosshair"))),
    ]:yield name,fs,False
def path_summary(p):
    r=summary(p)
    if p.returncode==0:
        r["persisted_paths"]=sum(line.endswith("|true") for line in p.stdout.splitlines())
        r["skipped_paths"]=sum(line.endswith("|false") for line in p.stdout.splitlines())
    return r
def jvm(java,sources):
    runner="""package demo;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import me.shedaniel.autoconfig.AutoConfig;
class Runner {
 public static void main(String[] args){
  new Main().onInitializeClient();
  var holder=AutoConfig.getConfigHolder(ModConfig.class);
  var c=holder.getConfig();
  for(int n=0;n<5001;n++){
   if(n%7==0)c.hideCrosshair=true;else if(n%7==1)c.hideCrosshair=false;
   if(n%11==0)c.hud.shown=false;
   boolean present=n%5!=0;
   int old=holder.saves;
   ClientTickEvents.END_CLIENT_TICK.fire(new ClientTickEvents.Client(present));
   if(holder.saves-old>1)throw new AssertionError("unexpected duplicate save");
   System.out.println(n+"|"+present+"|"+c.hideCrosshair+"|"+c.hud.shown+"|"+c.isBigForTest()+"|"+c.size+"|"+c.mode.ordinal()+"|"+(holder.saves>old));
  }
 }
}
""".replace("c.isBigForTest()","c.hud.isBig()")
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);entries={**sources,"Runner.java":runner,
            "net/fabricmc/api/ClientModInitializer.java":"package net.fabricmc.api;public interface ClientModInitializer{void onInitializeClient();}",
            "net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java":REG_READ,
            "net/minecraft/network/chat/Component.java":"package net.minecraft.network.chat;public final class Component{public final String text;private Component(String t){text=t;}public static Component literal(String t){return new Component(t);}}",
            "org/slf4j/Logger.java":"package org.slf4j;public interface Logger{}",
            "me/shedaniel/autoconfig/ConfigData.java":"package me.shedaniel.autoconfig;public interface ConfigData{}",
            "me/shedaniel/autoconfig/AutoConfig.java":REG_AUTO,
            "me/shedaniel/autoconfig/serializer/GsonConfigSerializer.java":"package me.shedaniel.autoconfig.serializer;public class GsonConfigSerializer<T>{public GsonConfigSerializer(Class<T> cls){}}",
            "me/shedaniel/autoconfig/annotation/Config.java":"package me.shedaniel.autoconfig.annotation;public @interface Config{String name();}",
            "me/shedaniel/autoconfig/annotation/ConfigEntry.java":ENTRIES}
        paths=[]
        for name,text in entries.items():
            f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text);paths.append(f)
        c=invoke([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",root,*paths],root,90)
        return path_summary(c if c.returncode else invoke([java,"-cp",root,"demo.Runner"],root,90))
def rust_run(rustc,raw):
    blocks=raw.get("hooks",{}).get("client_tick_post",[])
    if len(blocks)!=1 or raw["converted"]!=raw["statements"] or any("TODO" in l for l in blocks[0]["lines"]):return {"ok":False}
    hook="\n".join(blocks[0]["lines"])
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);p=root/"main.rs";binary=root/"run"
        p.write_text(f"""const ID:&str="demo";
struct Host{{present:bool,hide:bool,shown:bool,big:bool,size:i32,mode:u32,writes:u32}}
impl Host{{
 fn local_player(&self)->Option<()>{{self.present.then_some(())}}
 fn setting_bool(&self,key:&str)->Option<bool>{{Some(match key{{"hide_crosshair"=>self.hide,"shown"=>self.shown,"big"=>self.big,_=>panic!("unknown setting")}})}}
 fn set_setting(&mut self,id:&str,key:&str,v:&str){{assert_eq!(id,ID);let val=match v{{"true"=>true,"false"=>false,_=>panic!("unknown value")}};match key{{"hide_crosshair"=>self.hide=val,"shown"=>self.shown=val,"big"=>self.big=val,_=>panic!("unknown setting")}};self.writes+=1;}}
}}
fn tick(host:&mut Host){{
{hook}
}}
fn main(){{
 let mut h=Host{{present:true,hide:true,shown:false,big:false,size:5,mode:1,writes:0}};
 for n in 0..5001{{
  if n%7==0{{h.hide=true}}else if n%7==1{{h.hide=false}};if n%11==0{{h.shown=false}};
  h.present=n%5!=0;let old=h.writes;
  tick(&mut h);
  println!("{{n}}|{{}}|{{}}|{{}}|{{}}|{{}}|{{}}|{{}}",h.present,h.hide,h.shown,h.big,h.size,h.mode,h.writes>old);
 }}
}}
""")
        c=invoke([rustc,p,"--edition=2021","-o",binary],root,90)
        return path_summary(c if c.returncode else invoke([binary],root,90))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("native","backend","prior","prior-backend","rust","oracle","rustc","out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--java",default="/usr/bin/java");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);a=p.parse_args()
    native_sha=digest(a.native);backend_sha=digest(a.backend)
    def one(case):
        name,sources,positive=case
        fs=[{"path":k,"text":v} for k,v in sorted(sources.items())]
        n=report(a.native,a.root,fs);o=report(a.prior,a.root,fs);r=report(a.rust,a.root,fs)
        nc=core(a.backend,a.root,fs);oc=core(a.prior_backend,a.root,fs);rc=core(a.oracle,a.root,fs,True)
        row={"case":name,"positive":positive,"source":sources,"native_cli":n,"original_cli":r,"prior_cli":o,
             "native_core":nc,"original_core":rc,"prior_core":oc,"exact_cli":n==r,
             "exact_original_core_projection":all(nc[k]==rc[k] for k in PROJ),"unchanged_prior":n==o and nc==oc}
        if positive:
            j=jvm(a.java,sources);nn=rust_run(a.rustc,nc);rr=rust_run(a.rustc,rc)
            row.update(jvm=j,native_runtime=nn,original_runtime=rr,native_jvm_equal=j.get("ok") and nn.get("ok") and j.get("stdout_sha256")==nn.get("stdout_sha256"),
                       original_jvm_equal=j.get("ok") and rr.get("ok") and j.get("stdout_sha256")==rr.get("stdout_sha256"))
        print(name,n["converted"],row["exact_cli"],row["exact_original_core_projection"],row["unchanged_prior"],row.get("native_jvm_equal"),flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(one,cases()))
    old_cases=([("read",name,src) for name,src,pos,event in read_cases()]+
               [("screen",name,src) for name,src,pos in screen_cases()]+
               [("alias",name,src) for name,src,pos in alias_cases()]+
               [("persistence",name,src) for name,(src,pos) in persistence_cases.items()])
    def older(case):
        family,name,src=case
        fs=[{"path":k,"text":v} for k,v in sorted(src.items())]
        return {"family":family,"case":name,"unchanged":report(a.native,a.root,fs)==report(a.prior,a.root,fs) and core(a.backend,a.root,fs)==core(a.prior_backend,a.root,fs)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:reg=list(pool.map(older,old_cases))
    assert (native_sha,backend_sha)==(digest(a.native),digest(a.backend)),"binary replaced during replay"
    proof={"scope":"Actual complete original/native folder and core output; registered retained boolean config writes and terminal save graph, actual JVM + independently generated Rust state and successful write/save-path observation. No claim of identical disk I/O count, storage failures, arbitrary UI, or gameplay.",
           "native_sha256":native_sha,"backend_sha256":backend_sha,"prior_sha256":digest(a.prior),"oracle_sha256":digest(a.oracle),"rows":rows,"previous_config_reports":reg}
    a.out.write_text(json.dumps(proof,indent=2)+"\n")
    assert all(r["exact_cli"] and r["exact_original_core_projection"] and r["native_jvm_equal"] and r["original_jvm_equal"] and not r["native_core"]["complete"] for r in rows if r["positive"])
    assert all(r["unchanged_prior"] for r in rows if not r["positive"])
    assert all(r["jvm"]["persisted_paths"]>0 and r["jvm"]["skipped_paths"]>0 for r in rows if r["case"] in ("player_then_retained_slot","config_early_return","branch_write_and_save"))
    assert all(r["unchanged"] for r in reg)
if __name__=="__main__":main()
