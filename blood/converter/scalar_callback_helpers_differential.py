#!/usr/bin/env python3
"""Actual original callback captures, checked frame effects and JVM/SDK proofs."""
import argparse,hashlib,json,pathlib,tempfile,subprocess,os,shutil
from key_class_helpers_differential import IMPORTS,STUBS,MODEL,convert,original,block,run,make_files,sunrise_generated
P=pathlib.Path
EVENT='import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;'
BASE='package demo;'+EVENT+IMPORTS+'class Main{void init(){ClientTickEvents.END_CLIENT_TICK.register(client->{%s});}%s}'
def source(call,methods):return {'Main.java':BASE%(call,methods)}
def valid(row):return {r['path']:r['text'].replace('package demo;','package demo;'+IMPORTS) for r in row}
def hooks(src):
    return block(src)
def sha(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def trace_java(a,root,label,fs):
    data={**STUBS,**fs,'demo/Probe.java':'''package demo;import net.minecraft.client.KeyMapping;import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;public class Probe{public static void main(String[] a){new Main().init();for(int n:new int[]{0,1,2,3}){KeyMapping.prepare(n);System.out.println("tick:"+n);ClientTickEvents.END_CLIENT_TICK.fire();}}}'''}
    # Static Minecraft.getInstance is the exact same modeled client instance.
    data['net/minecraft/client/Minecraft.java']=data['net/minecraft/client/Minecraft.java'].replace('public final Player player','private static final Minecraft INSTANCE=new Minecraft();public static Minecraft getInstance(){return INSTANCE;} public final Player player')
    folder=root/('java-'+label);make_files(folder,data);dest=folder/'out';dest.mkdir()
    run([a.java,'-XX:-UsePerfData','-m','jdk.compiler/com.sun.tools.javac.Main','-d',dest,*[folder/p for p in data]])
    return run([a.java,'-XX:-UsePerfData','-cp',dest,'demo.Probe']).strip().splitlines()
def trace_rust(a,root,label,lines,ids,checks):
    rs=root/(label+'.rs');exe=root/label
    model=MODEL.replace('fn new()->Self','fn local_player(&self)->Option<()> {Some(())} fn new()->Self',1)
    rs.write_text(model+'\nfn event(host:&mut Host){\n'+'\n'.join(lines)+'\n}\nfn main(){let mut host=Host::new();for n in [0,1,2,3]{host.prepare(n,&'+json.dumps(ids)+');println!("tick:{n}");event(&mut host);}}')
    run([a.rustc,'--edition=2024','-C','overflow-checks='+checks,rs,'-o',exe])
    return run([exe]).strip().splitlines()
def adapt_sunrise(a,root,cases):
    return sunrise_generated(a,root,cases)
def sdk_native(a,root,cases,adapted):
    reports={}
    for game,project,lock in [('horizon',a.horizon,a.horizon_lock),('sunrise',a.sunrise,a.sunrise_lock)]:
        folder=root/('sdk-'+game);folder.mkdir();(folder/'src').mkdir()
        (folder/'Cargo.toml').write_text('[package]\nname="hopper-hud-wave-proof"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={package='+json.dumps(game+'-mod-api')+',path='+json.dumps(str(project.resolve()))+'}\n')
        shutil.copyfile(lock,folder/'Cargo.lock')
        parts=['#![allow(unused)]\nuse mod_api::Text;\nconst ID:&str="demomod";']
        for i,(label,_,new) in enumerate(cases):
            lines=adapted[(label,'native')] if game=='sunrise' else block(new,game)
            parts.append(f'fn native_{i}(host:&mut dyn mod_api::ClientHost){{\n'+'\n'.join(lines)+'\n}')
        data='\n'.join(parts);(folder/'src/lib.rs').write_text(data)
        env=dict(os.environ);env['CARGO_TARGET_DIR']=str(a.target.resolve())
        check=subprocess.run([str(a.cargo),'check','--offline','--locked','--tests'],cwd=folder,env=env,capture_output=True,text=True,timeout=300)
        assert check.returncode==0,(game,check.stderr[-9000:],data)
        reports[game]={'actual_sdk_typecheck':'passed','native_hooks':len(cases),'sdk_manifest_sha256':hashlib.sha256((project/'Cargo.toml').read_bytes()).hexdigest(),'generated_source_sha256':hashlib.sha256(data.encode()).hexdigest(),'sdk_runtime':'not-run'}
    return reports

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('blood','previous','rust-hopper','rustc','java','capture','cargo','horizon','sunrise','horizon-lock','sunrise-lock','target','output','policy-checker'):
        ap.add_argument('--'+flag,type=P,required=True)
    ap.add_argument('--cli',type=P);ap.add_argument('--policy-cli',type=P)
    a=ap.parse_args()
    rows=list(map(json.loads,a.capture.read_text().splitlines()))
    # Only repair missing source imports and actual invalid undeclared running
    # or client field. Retain the original corrected call/frame structures.
    row134=valid(rows[134]);row134['Main.java']=row134['Main.java'].replace('void quit() { running = false; }','void quit() { Minecraft.getInstance().player.sendSystemMessage(Component.literal("after")); }')
    row136=valid(rows[136])
    row138=valid(rows[138]);row138['Main.java']=row138['Main.java'].replace('collide(first, second, client); ','')
    row137=valid(rows[137]);row137['Main.java']=row137['Main.java'].replace('on(KEY.consumeClick());','on(KEY.consumeClick(),client);').replace('void on(boolean pressed)','void on(boolean pressed,Minecraft client)')
    cases={
      'capture134':row134,'capture136':row136,'capture138_separate':row138,'capture137_key':row137,
      'reversed_mutation':source('int n=1;int times=2;say(times,n,"x");client.player.sendSystemMessage(Component.literal(""+n+times));','void say(int n,int times,String text){times++;if(n>=times)Minecraft.getInstance().player.sendSystemMessage(Component.literal(text+times));}'),
      'early_return':source('boolean skip=true;greet(skip,client,"no");greet(false,client,"yes");client.player.sendSystemMessage(Component.literal("after"));','private void greet(boolean skip,Minecraft mc,String text){if(skip)return;mc.player.sendSystemMessage(Component.literal(text));}'),
      'wrapping_and_unused':source('int n=2147483647;long k=9223372036854775807L;greet(n,k,client,"ok");client.player.sendSystemMessage(Component.literal(""+n+":"+k));','private void greet(int n,long k,Minecraft mc,String text){n++;k++;mc.player.sendSystemMessage(Component.literal(text+":"+n+":"+k));}'),
      'cross_copy':{'Main.java':(BASE%('String s="hello";Helper.say(s,client);client.player.sendSystemMessage(Component.literal(s));','')).replace('package demo;','package demo;import example.Helper;'),'Helper.java':'package example;'+IMPORTS+'public class Helper{public static void say(String s,Minecraft mc){s+="!";mc.player.sendSystemMessage(Component.literal(s));}}'},
      'key_arg_order':source('say(KEY.consumeClick(),KEY.consumeClick(),client);','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");static void say(boolean unused,boolean second,Minecraft mc){if(second)mc.player.sendSystemMessage(Component.literal("two"));}'),
    }
    refs={'capture134','capture138_separate'}
    receipt={'native_binary_sha256':hashlib.sha256(a.blood.read_bytes()).hexdigest(),'original_binary_sha256':hashlib.sha256(a.rust_hopper.read_bytes()).hexdigest(),'raw_captures_unchanged':[],'cases':{},'refusals':[]};all_cases=[]
    if a.cli:receipt['default_cli_binary_sha256']=hashlib.sha256(a.cli.read_bytes()).hexdigest()
    with tempfile.TemporaryDirectory(prefix='hopper-scalar-frame-') as d:
      root=P(d)
      for i in range(134,139):
        fs={r['path']:r['text'] for r in rows[i]};old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new,(i,hooks(old),hooks(new))
        receipt['raw_captures_unchanged'].append({'row':i,'sha256':sha(rows[i]),'entire_report_unchanged':True,'report_sha256':sha(new)})
      for name,fs in cases.items():
        old=convert(a.previous,fs);ref=original(a.rust_hopper,root/('original-'+name),fs);new=convert(a.blood,fs)
        print(name,'prior',old['converted'],'ref',ref['converted'],'native',new['converted'],'/',new['statements'],flush=True)
        assert new['converted']==new['statements'] and new['converted']>old['converted'] and all('TODO' not in line for line in hooks(new)),(name,new)
        want=trace_java(a,root,name,fs)
        ids=list(new['key_ids'].values())
        # All native canonical target hooks are exercised before target SDK adaptation.
        for game in ['horizon','sunrise']:
            lines=block(new,game);assert want==trace_rust(a,root,name+'-'+game,lines,ids,'yes'),(name,game,want,lines)
        if name in refs:
            assert ref['converted']==ref['statements'],(name,ref)
            assert want==trace_rust(a,root,name+'-original',hooks(ref),ids,'no'),(name,ref)
        else:
            # Some extensions have different original output or original TODO.
            # Only count original observations if its entire hook also matches.
            if ref['converted']==ref['statements'] and ref['statements']>0:
                try:
                    original_trace=trace_rust(a,root,name+'-original',hooks(ref),ids,'no')
                    if want==original_trace:refs.add(name)
                except (RuntimeError,subprocess.CalledProcessError):pass
        all_cases.append((name,ref,new))
        record={'before':old['converted'],'original':ref['converted'],'after':new['converted'],'statements':new['statements'],'jvm_native_observations_per_target':len(want),'original_runtime_match':name in refs,'trace_sha256':sha(want),'trace':want}
        if a.cli:
            cli=original(a.cli,root/('cli-'+name),fs)
            assert hooks(cli)==hooks(new) and block(cli,"sunrise")==block(new,"sunrise"),(name,cli,new)
            record["default_cli_horizon_and_sunrise_hooks_exact"]=True
        receipt['cases'][name]=record
      good=source('int a=2;say(a,client);','void say(int a,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+a));}')['Main.java']
      bad={
       'unimported':good.replace('import net.minecraft.client.Minecraft;',''),
       'shadow_component':good.replace('import net.minecraft.network.chat.Component;','import other.Component;'),
       'unknown_argument':good.replace('say(a,client)','say(unknown(),client)'),
       'nullable':good.replace('say(a,client)','say(null,client)'),
       'virtual':good.replace('class Main{','public class Main{'),
       'overload':good.replace('void say(int a','void say(long a,Minecraft mc){}void say(int a'),
       'field_write':good.replace('mc.player.sendSystemMessage','this.count++;mc.player.sendSystemMessage'),
       'recursive':good.replace('mc.player.sendSystemMessage','say(a,mc);mc.player.sendSystemMessage'),
       'normalized_collision':source('say(1,2,client);','void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+maxFPS+max_f_p_s));}')['Main.java'],
       'caller_string_shadow':good.replace('class Main{','class String{}class Main{'),
       'final_write':good.replace('void say(int a','void say(final int a').replace('mc.player.sendSystemMessage','a++;mc.player.sendSystemMessage'),
       'conflicting_string_import':source('say(\"x\",client);','void say(String a,Minecraft mc){mc.player.sendSystemMessage(Component.literal(a));}')['Main.java'].replace('package demo;','package demo;import other.String;import java.lang.String;'),
       'nullable_string':source('say(null,client);','void say(String a,Minecraft mc){mc.player.sendSystemMessage(Component.literal(a));}')['Main.java'],
      }
      for name,src in bad.items():
        new=convert(a.blood,{'Main.java':src})
        assert any('TODO (Java)' in line for line in hooks(new)) and not any('hopper_helper_' in line for line in hooks(new)),(name,new)
        receipt['refusals'].append(name)
      adapted=adapt_sunrise(a,root,all_cases)
      receipt['sdk']=sdk_native(a,root,all_cases,adapted)
    a.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
