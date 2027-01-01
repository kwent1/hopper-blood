#!/usr/bin/env python3
"""Original captured config reads; actual source/JVM, native/original Rust."""
import argparse,json,tempfile,hashlib
from pathlib import Path
from stateful_class_hook_differential import invoke,report,digest,summary
from config_alias_hook_differential import CONFIG,REG_AUTO,ENTRIES,core,PROJ

CONDITIONS=[
    ("stored_direct_bool","config.hideCrosshair"),
    ("qualified_static_owner","Main.config.hideCrosshair"),
    ("direct_registered_holder","AutoConfig.getConfigHolder(ModConfig.class).getConfig().hideCrosshair"),
    ("owned_nested_negated_bool","!config.hud.shown"),
    ("exact_nested_private_getter","config.hud.isBig()"),
    ("bounded_integer_range","config.size > 3"),
    ("enum_choice","config.mode == ModConfig.Mode.LEFT"),
    ("reversed_enum_inequality","ModConfig.Mode.RIGHT != config.mode"),
    ("exact_config_getter","ModConfig.get().hud.shown"),
    ("reversed_range_start","3 < config.size"),
]
def main_source(cond="config.hideCrosshair",guard="if (client.player == null) return;",action='client.player.sendSystemMessage(Component.literal("Hi"));',init="config=ModConfig.get();",event="END_CLIENT_TICK"):
    return f"""package demo;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.minecraft.network.chat.Component;
import me.shedaniel.autoconfig.AutoConfig;
import me.shedaniel.autoconfig.serializer.GsonConfigSerializer;
import org.slf4j.Logger;
public final class Main implements ClientModInitializer {{
 private static ModConfig config;
 static final Logger LOG=null;
 public void onInitializeClient(){{
  AutoConfig.register(ModConfig.class,GsonConfigSerializer::new);
  {init}
  ClientTickEvents.{event}.register(client -> {{
   {guard}
   if ({cond}) {{ {action} }}
  }});
 }}
}}
"""
def files(main=None,cfg=CONFIG):return {"Main.java":main or main_source(),"ModConfig.java":cfg}
def cases():
    for name,cond in CONDITIONS:
        event="START_CLIENT_TICK" if name.endswith("_start") else "END_CLIENT_TICK"
        yield name,files(main_source(cond,event=event)),True,event
    m=main_source()
    for name,fs in [
        ("uninitialized_owner",files(main_source(init=""))),
        ("fresh_wrong_instance",files(main_source(init="config=new ModConfig();"))),
        ("public_config_slot",files(m.replace("private static ModConfig config;","public static ModConfig config;"))),
        ("volatile_config_slot",files(m.replace("private static ModConfig config;","private static volatile ModConfig config;"))),
        ("owner_reassigned",files(m.replace("config=ModConfig.get();","config=ModConfig.get(); config=ModConfig.get();"))),
        ("missing_registration",files(m.replace("AutoConfig.register(ModConfig.class,GsonConfigSerializer::new);",""))),
        ("unknown_serializer",files(m.replace("GsonConfigSerializer::new","CustomSerializer::new"))),
        ("owner_escape",files(m.replace("config=ModConfig.get();","config=ModConfig.get(); foreign(config);"))),
        ("wrong_player_guard",files(main_source(guard="if(client.player!=null)return;"))),
        ("missing_player_guard",files(main_source(guard=""))),
        ("foreign_chat_receiver",files(main_source(action='other.sendSystemMessage(Component.literal("Hi"));'))),
        ("extra_callback_effect",files(main_source(action='client.player.sendSystemMessage(Component.literal("Hi")); foreign();'))),
        ("fake_component_import",files(m.replace("import net.minecraft.network.chat.Component;","import fake.Component;"))),
        ("wrong_holder_class",files(main_source("AutoConfig.getConfigHolder(Other.class).getConfig().hideCrosshair"))),
        ("side_effecting_getter",files(main_source("config.hud.isBig()"),CONFIG.replace("return big;","foreign();return big;"))),
        ("invalid_range",files(main_source("config.size > 3"),CONFIG.replace("min=1,max=20","min=1,max=2"))),
        ("foreign_enum",files(main_source("config.mode == Other.Mode.LEFT"))),
        ("unbounded_integer",files(main_source("config.unbounded > 3"))),
        ("excluded_option",files(main_source("config.secret"))),
        ("unowned_static_option",files(main_source("config.shared"))),
        ("nested_instance_ambiguous",files(main_source("config.hud.shown"),CONFIG.replace("public Hud hud=new Hud();","public Hud hud=new Hud(); public Hud other=new Hud();"))),
        ("nullable_owned_object",files(main_source("config.hud.shown"),CONFIG.replace("public Hud hud=new Hud();","public Hud hud=null;"))),
        ("shadowed_holder_receiver",files(m,CONFIG.replace("public boolean hideCrosshair","public static AutoConfig AutoConfig; public boolean hideCrosshair")))
    ]:yield name,fs,False,"END_CLIENT_TICK"
    for name,src in RAW:
        yield name,src,False,"END_CLIENT_TICK"

REG_READ="""package net.fabricmc.fabric.api.client.event.lifecycle.v1;
import java.util.*;
import java.util.function.Consumer;
import net.minecraft.network.chat.Component;
public final class ClientTickEvents {
 public static class Player {
  public final List<String> messages=new ArrayList<>();
  public void sendSystemMessage(Component text){messages.add(text.text);}
 }
 public static class Client {
  public final Player player;
  public Client(boolean present){player=present?new Player():null;}
 }
 public static class Event {
  Consumer<Client> listener;
  public void register(Consumer<Client> callback){if(listener!=null)throw new IllegalStateException("duplicate");listener=callback;}
  public void fire(Client c){if(listener==null)throw new IllegalStateException("missing");listener.accept(c);}
 }
 public static final Event END_CLIENT_TICK=new Event(),START_CLIENT_TICK=new Event();
}
"""
def jvm(java,sources,event):
    runner=f"""package demo;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import me.shedaniel.autoconfig.AutoConfig;
class Runner {{
 public static void main(String[] args)throws Exception {{
  new Main().onInitializeClient();
  ModConfig c=ModConfig.get();
  var bigField=ModConfig.Hud.class.getDeclaredField("big");bigField.setAccessible(true);
  for(int n=0;n<5001;n++){{
   c.hideCrosshair=n%3==0;c.hud.shown=n%5<2;bigField.setBoolean(c.hud,n%7<3);c.size=n%20+1;c.mode=ModConfig.Mode.values()[n%3];
   boolean present=n%11!=0;
   var client=new ClientTickEvents.Client(present);ClientTickEvents.{event}.fire(client);
   int count=present?client.player.messages.size():0;
   String text=present?String.join(",",client.player.messages):"";
   System.out.println(n+"|"+present+"|"+c.hideCrosshair+"|"+c.hud.shown+"|"+c.hud.isBig()+"|"+c.size+"|"+c.mode.ordinal()+"|"+count+"|"+text);
  }}
  if(AutoConfig.getConfigHolder(ModConfig.class).saves!=0)throw new AssertionError("unexpected Java save");
 }}
}}
"""
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);entries={**sources,"Runner.java":runner,
            "net/fabricmc/api/ClientModInitializer.java":"package net.fabricmc.api; public interface ClientModInitializer {void onInitializeClient();}",
            "net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java":REG_READ,
            "net/minecraft/network/chat/Component.java":"package net.minecraft.network.chat; public final class Component {public final String text; private Component(String t){text=t;} public static Component literal(String t){return new Component(t);} }",
            "org/slf4j/Logger.java":"package org.slf4j;public interface Logger{}",
            "me/shedaniel/autoconfig/ConfigData.java":"package me.shedaniel.autoconfig; public interface ConfigData{}",
            "me/shedaniel/autoconfig/AutoConfig.java":REG_AUTO,
            "me/shedaniel/autoconfig/serializer/GsonConfigSerializer.java":"package me.shedaniel.autoconfig.serializer; public class GsonConfigSerializer<T>{public GsonConfigSerializer(Class<T> cls){}}",
            "me/shedaniel/autoconfig/annotation/Config.java":"package me.shedaniel.autoconfig.annotation; public @interface Config{String name();}",
            "me/shedaniel/autoconfig/annotation/ConfigEntry.java":ENTRIES}
        paths=[]
        for name,text in entries.items():
            f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text);paths.append(f)
        c=invoke([java,"-m","jdk.compiler/com.sun.tools.javac.Main","-d",root,*paths],root,90)
        if c.returncode:return summary(c)
        return summary(invoke([java,"-cp",root,"demo.Runner"],root,90))
def rust_run(rustc,raw,event):
    hook_name="client_tick_pre" if event=="START_CLIENT_TICK" else "client_tick_post"
    blocks=raw.get("hooks",{}).get(hook_name,[])
    if len(blocks)!=1 or raw["converted"]!=raw["statements"] or any("TODO" in l for l in blocks[0]["lines"]):
        return {"ok":False,"error":"Incomplete Horizon hook"}
    hook="\n".join(blocks[0]["lines"])
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);p=root/"main.rs";binary=root/"run"
        p.write_text(f"""struct Text(String);
impl Text{{fn literal(text:&str)->Self{{Self(text.to_string())}}}}
struct Host{{present:bool,hide:bool,shown:bool,big:bool,size:i32,mode:u32,messages:Vec<String>}}
impl Host{{
 fn local_player(&self)->Option<()>{{if self.present{{Some(())}}else{{None}}}}
 fn setting_bool(&self,key:&str)->Option<bool>{{match key{{"hide_crosshair"=>Some(self.hide),"shown"=>Some(self.shown),"big"=>Some(self.big),_=>panic!("unexpected bool setting")}}}}
 fn setting_f64(&self,key:&str)->Option<f64>{{assert_eq!(key,"size");Some(self.size as f64)}}
 fn setting_choice(&self,key:&str)->Option<u32>{{assert_eq!(key,"mode");Some(self.mode)}}
 fn chat_line(&mut self,t:Text)->Result<(),()>{{assert!(self.present);self.messages.push(t.0);Ok(())}}
}}
fn tick(host:&mut Host){{{hook}}}
fn main(){{
 for n in 0..5001 {{
  let mut host=Host{{present:n%11!=0,hide:n%3==0,shown:n%5<2,big:n%7<3,size:n%20+1,mode:(n%3) as u32,messages:Vec::new()}};
  tick(&mut host);
  println!("{{n}}|{{}}|{{}}|{{}}|{{}}|{{}}|{{}}|{{}}|{{}}",host.present,host.hide,host.shown,host.big,host.size,host.mode,host.messages.len(),host.messages.join(","));
 }}
}}
""")
        b=invoke([rustc,p,"--edition=2021","-o",binary],root,90)
        if b.returncode:return summary(b)
        return summary(invoke([binary],root,90))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("native","backend","prior","prior-backend","rust","oracle","rustc","out"):p.add_argument("--"+k,required=True,type=Path)
    p.add_argument("--java",default="/usr/bin/java");p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    a=p.parse_args();rows=[]
    for name,sources,positive,event in cases():
        fs=[{"path":k,"text":v} for k,v in sorted(sources.items())]
        native=report(a.native,a.root,fs);prior=report(a.prior,a.root,fs);orig=report(a.rust,a.root,fs)
        now=core(a.backend,a.root,fs);old=core(a.prior_backend,a.root,fs);reference=core(a.oracle,a.root,fs,True)
        row={"case":name,"positive":positive,"event":event,"source":sources,"native_cli":native,"original_cli":orig,"prior_cli":prior,
             "native_core":now,"original_core":reference,"prior_core":old,"exact_cli":native==orig,
             "exact_original_core_projection":all(now[k]==reference[k] for k in PROJ),"unchanged_prior":native==prior and now==old}
        if positive:
            j=jvm(a.java,sources,event);n=rust_run(a.rustc,now,event);r=rust_run(a.rustc,reference,event)
            row.update(jvm=j,native_runtime=n,original_runtime=r,native_jvm_equal=j.get("ok") and n.get("ok") and j.get("stdout_sha256")==n.get("stdout_sha256"),
                original_jvm_equal=j.get("ok") and r.get("ok") and j.get("stdout_sha256")==r.get("stdout_sha256"))
        rows.append(row)
        print(name,native["converted"],row["exact_cli"],row["exact_original_core_projection"],row["unchanged_prior"],row.get("native_jvm_equal"),flush=True)
    proof={"scope":"Actual original and native full core/default CLI read-only config field/method ownership, actual JVM with minimal standard API stubs/generated Rust observed chat output and settings state, stock Horizon and explicit Sunrise TODO projection",
           "native_sha256":digest(a.native),"backend_sha256":digest(a.backend),"prior_sha256":digest(a.prior),"oracle_sha256":digest(a.oracle),"rows":rows}
    a.out.write_text(json.dumps(proof,indent=2)+"\n")
    assert all(r["exact_cli"] and r["exact_original_core_projection"] and r["native_jvm_equal"] and r["original_jvm_equal"] and not r["native_core"]["complete"] for r in rows if r["positive"])
    assert all(r["unchanged_prior"] for r in rows if not r["positive"])

RAW=[('raw_capture_ed3558e25c', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (config.hideCrosshair) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_625fa6dca0', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (Main.config.hideCrosshair) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_a4d5d589bc', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (AutoConfig.getConfigHolder(ModConfig.class).getConfig().hideCrosshair) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_fcd47234c5', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (!config.hud.shown) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_6610e962da', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (config.hud.isBig()) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_b1e5ca1189', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (config.size > 3) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_e17cde4905', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (config.mode == ModConfig.Mode.LEFT) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'}), ('raw_capture_7acf23d7b3', {'F0.java': 'package demo;\nimport net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;\nclass Main {\n    static ModConfig config;\n    static final Logger LOG = null;\n    void init() { ClientTickEvents.END_CLIENT_TICK.register(client -> { if (ModConfig.Mode.RIGHT != config.mode) { client.player.sendSystemMessage(Component.literal("Hi")); } }); }\n}', 'F1.java': 'package demo;\n\n@Config(name = "demo")\npublic class ModConfig implements ConfigData {\n    public boolean hideCrosshair = true;\n    @ConfigEntry.BoundedDiscrete(min = 1, max = 20) public int size = 5;\n    public int unbounded = 3;\n    public Mode mode = Mode.RIGHT;\n    @ConfigEntry.Gui.Excluded public boolean secret;\n    public transient boolean now;\n    public static boolean shared;\n    @ConfigEntry.Gui.CollapsibleObject public Hud hud = new Hud();\n    public enum Mode { LEFT, RIGHT, IN_THE_MIDDLE; }\n    public static class Hud { public boolean shown; private boolean big = false; public boolean isBig() { return big; } }\n    public static ModConfig get() { return AutoConfig.getConfigHolder(ModConfig.class).getConfig(); }\n    public static void save() { AutoConfig.getConfigHolder(ModConfig.class).save(); }\n}'})]
if __name__=="__main__":main()
