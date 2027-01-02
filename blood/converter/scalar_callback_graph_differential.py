#!/usr/bin/env python3
"""Actual original nested helper capture, exact graph frames, JVM and SDK."""
import argparse,hashlib,json,pathlib,subprocess,tempfile
from scalar_callback_helpers_differential import (
    IMPORTS,EVENT,BASE,source,valid,sha,trace_java,trace_rust,
    sdk_native,adapt_sunrise,STUBS,MODEL,convert,original,block,run,make_files,
)
P=pathlib.Path

def prior_frames(rows):
    """The actual previously verified wave15 cases, not synthesized summaries."""
    r134=valid(rows[134]);r134['Main.java']=r134['Main.java'].replace('void quit() { running = false; }','void quit() { Minecraft.getInstance().player.sendSystemMessage(Component.literal("after")); }')
    r136=valid(rows[136]);r138=valid(rows[138]);r138['Main.java']=r138['Main.java'].replace('collide(first, second, client); ','')
    r137=valid(rows[137]);r137['Main.java']=r137['Main.java'].replace('on(KEY.consumeClick());','on(KEY.consumeClick(),client);').replace('void on(boolean pressed)','void on(boolean pressed,Minecraft client)')
    cases={
      'capture134':r134,'capture136':r136,'capture138_separate':r138,'capture137_key':r137,
      'reversed_mutation':source('int n=1;int times=2;say(times,n,"x");client.player.sendSystemMessage(Component.literal(""+n+times));','void say(int n,int times,String text){times++;if(n>=times)Minecraft.getInstance().player.sendSystemMessage(Component.literal(text+times));}'),
      'early_return':source('boolean skip=true;greet(skip,client,"no");greet(false,client,"yes");client.player.sendSystemMessage(Component.literal("after"));','private void greet(boolean skip,Minecraft mc,String text){if(skip)return;mc.player.sendSystemMessage(Component.literal(text));}'),
      'wrapping_and_unused':source('int n=2147483647;long k=9223372036854775807L;greet(n,k,client,"ok");client.player.sendSystemMessage(Component.literal(""+n+":"+k));','private void greet(int n,long k,Minecraft mc,String text){n++;k++;mc.player.sendSystemMessage(Component.literal(text+":"+n+":"+k));}'),
      'cross_copy':{'Main.java':(BASE%('String s="hello";Helper.say(s,client);client.player.sendSystemMessage(Component.literal(s));','')).replace('package demo;','package demo;import example.Helper;'),'Helper.java':'package example;'+IMPORTS+'public class Helper{public static void say(String s,Minecraft mc){s+="!";mc.player.sendSystemMessage(Component.literal(s));}}'},
      'key_arg_order':source('say(KEY.consumeClick(),KEY.consumeClick(),client);','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");static void say(boolean unused,boolean second,Minecraft mc){if(second)mc.player.sendSystemMessage(Component.literal("two"));}'),
    }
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
        'conflicting_string_import':source('say("x",client);','void say(String a,Minecraft mc){mc.player.sendSystemMessage(Component.literal(a));}')['Main.java'].replace('package demo;','package demo;import other.String;import java.lang.String;'),
        'nullable_string':source('say(null,client);','void say(String a,Minecraft mc){mc.player.sendSystemMessage(Component.literal(a));}')['Main.java'],
    }
    return cases,{k:{'Main.java':v} for k,v in bad.items()}

def trace_java_nullable(a,root,label,fs):
    data={**STUBS,**fs,'demo/Probe.java':'''package demo;
    import net.minecraft.client.KeyMapping;import net.minecraft.client.Minecraft;import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
    public class Probe{ public static void main(String[] a){new Main().init();for(int n:new int[]{0,1,2,3}){
    KeyMapping.prepare(n);Minecraft.getInstance().player = n%2==0?null:new Minecraft.Player();
    System.out.println("tick:"+n);ClientTickEvents.END_CLIENT_TICK.fire();}}}'''}
    data['net/minecraft/client/Minecraft.java']=data['net/minecraft/client/Minecraft.java'].replace('public final Player player','private static final Minecraft INSTANCE=new Minecraft();public static Minecraft getInstance(){return INSTANCE;} public Player player')
    data['net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java']=data['net/fabricmc/fabric/api/client/event/lifecycle/v1/ClientTickEvents.java'].replace('fn.accept(new Minecraft())','fn.accept(Minecraft.getInstance())')
    folder=root/('java-'+label);make_files(folder,data);dest=folder/'out';dest.mkdir()
    run([a.java,'-XX:-UsePerfData','-m','jdk.compiler/com.sun.tools.javac.Main','-d',dest,*[folder/p for p in data]])
    return run([a.java,'-XX:-UsePerfData','-cp',dest,'demo.Probe']).strip().splitlines()

def trace_rust_nullable(a,root,label,lines,ids,checks):
    rs=root/(label+'.rs');exe=root/label
    model=MODEL.replace('struct Host{clicks:','struct Host{present:bool,clicks:').replace('fn new()->Self{Self{clicks:','fn local_player(&self)->Option<()> { self.present.then_some(()) } fn new()->Self{Self{present:true,clicks:')
    rs.write_text(model+'\nfn event(host:&mut Host){\n'+'\n'.join(lines)+'\n}\nfn main(){let mut host=Host::new();for n in [0,1,2,3]{host.present=n%2!=0;host.prepare(n,&'+json.dumps(ids)+');println!("tick:{n}");event(&mut host);}}')
    run([a.rustc,'--edition=2024','-C','overflow-checks='+checks,rs,'-o',exe])
    return run([exe]).strip().splitlines()

def file_sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('blood','previous','rust-hopper','rustc','java','capture','cargo','horizon','sunrise','horizon-lock','sunrise-lock','target','output','policy-checker'):
        ap.add_argument('--'+flag,type=P,required=True)
    ap.add_argument('--cli',type=P);ap.add_argument('--policy-cli',type=P)
    a=ap.parse_args()
    rows=list(map(json.loads,a.capture.read_text().splitlines()))
    recursive_raw={x['path']:x['text'] for x in rows[145]}
    recursive=valid(rows[145])
    assert ' a(client); return; }' in recursive['Main.java']
    acyclic={**recursive,'Main.java':recursive['Main.java'].replace(' a(client); return; }',' return; }')}
    typed_body='private void outer(Minecraft mc,int n,String text){if(mc.player==null)return;inner(n,text,mc);mc.player.sendSystemMessage(Component.literal(text+n));}private void inner(int n,String text,Minecraft mc){n++;if(n>2)return;mc.player.sendSystemMessage(Component.literal(text+n));}'
    typed_calls='outer(client,1,"lo");outer(client,2,"hi");client.player.sendSystemMessage(Component.literal("after"));'
    cross_body=typed_body.replace('private void outer','public static void outer').replace('private void inner','private static void inner')
    cross_calls=typed_calls.replace('outer(','Helper.outer(')
    chain_main=(BASE%('Helper.outer(client,1,"go");Helper.outer(client,2,"stop");','')).replace('package demo;','package demo;import example.Helper;')
    chain_helper='package example;import other.Leaf;'+IMPORTS+'public class Helper{public static void outer(Minecraft mc,int n,String text){if(n==1){Leaf.say(n,text,mc);Leaf.say(n+1,text,mc);}else Leaf.say(n,text,mc);}}'
    chain_leaf='package other;'+IMPORTS+'public class Leaf{public static void say(int n,String text,Minecraft mc){n++;mc.player.sendSystemMessage(Component.literal(text+n));}}'
    cases={
      'acyclic_capture145':acyclic,
      'typed_same':source(typed_calls,typed_body),
      'typed_imported':{'Main.java':(BASE%(cross_calls,'')).replace('package demo;','package demo;import demo.util.Helper;'),'Helper.java':'package demo.util;'+IMPORTS+'public class Helper{'+cross_body+'}'},
      'cross_three_way_branch':{'Main.java':chain_main,'Helper.java':chain_helper,'Leaf.java':chain_leaf},
      'repeated_diamond':source('outer(client,1,"a");','private void outer(Minecraft mc,int n,String text){first(n,text,mc);second(n,text,mc);mc.player.sendSystemMessage(Component.literal(text+n));}private void first(int val,String caption,Minecraft owner){leaf(owner,val,caption);}private void second(int val,String caption,Minecraft owner){leaf(owner,val+1,caption);}private void leaf(Minecraft mc,int number,String label){number++;label+="!";mc.player.sendSystemMessage(Component.literal(label+number));}'),
      'key_frame_forward':source('outer(KEY.consumeClick(),KEY.consumeClick(),client);','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");private void outer(boolean one,boolean two,Minecraft mc){if(one)leaf(two,mc);else leaf(false,mc);}private void leaf(boolean pressed,Minecraft mc){if(pressed)mc.player.sendSystemMessage(Component.literal("both"));}'),
      'nested_reversed_mutable':source('outer(1,2,client);','private void outer(int n,int times,Minecraft mc){times++;leaf(times,n,mc);mc.player.sendSystemMessage(Component.literal(""+n+":"+times));}private void leaf(int n,int times,Minecraft mc){times++;mc.player.sendSystemMessage(Component.literal(""+n+":"+times));}'),
    }
    refs={'acyclic_capture145','typed_same','typed_imported'}
    receipt={'native_binary_sha256':file_sha(a.blood),'previous_binary_sha256':file_sha(a.previous),'original_binary_sha256':file_sha(a.rust_hopper),'cases':{},'refusals':[],'prior_frames_exact':[],'prior_guards_exact':[]}
    if a.cli:receipt['default_cli_binary_sha256']=file_sha(a.cli)
    all_cases=[]
    with tempfile.TemporaryDirectory(prefix='hopper-scalar-callback-graph-') as d:
      root=P(d)
      # Raw capture remains unchanged; proper-import recursion is a valid
      # Java graph but not an acyclic safe port. Never execute that loop.
      old=convert(a.previous,recursive_raw);new=convert(a.blood,recursive_raw)
      assert old==new and new['converted']==0,(old,new)
      receipt['raw_original_capture145']={'input_sha256':sha(rows[145]),'report_sha256':sha(new),'entire_report_unchanged':True}
      old=convert(a.previous,recursive);new=convert(a.blood,recursive)
      ref=original(a.rust_hopper,root/'recursive-reference',recursive)
      assert old==new and new['converted']==0 and ref['converted']<ref['statements'],(old,new,ref)
      receipt['valid_recursive_capture145']={'native_entire_report_unchanged':True,'native_converted':new['converted'],'original_converted':ref['converted'],'original_statements':ref['statements'],'runtime':'not-executed-recursion'}
      prior,prior_bad=prior_frames(rows)
      for name,fs in prior.items():
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new,(name,old,new)
        receipt['prior_frames_exact'].append({'case':name,'report_sha256':sha(new)})
      for name,fs in prior_bad.items():
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new,(name,old,new)
        receipt['prior_guards_exact'].append({'case':name,'report_sha256':sha(new)})
      provider='package other;'+IMPORTS+'public class Helper{public static void isPaused(){leaf();}private static void leaf(){Minecraft.getInstance().player.sendSystemMessage(Component.literal("WRONG"));}public static void outer(int n,Minecraft mc){inner(n,mc);}private static void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("WRONG"));}}'
      lambda_shadow=(BASE%('Helper.isPaused();','')).replace('package demo;','package demo;import other.Helper;').replace('client->{','Helper->{')
      generic_shadow=(BASE%('Helper.outer(1,client);','')).replace('package demo;','package demo;import other.Helper;').replace('void init(){','void init(){Other<Integer> Helper=new Other<>();')
      actual='package demo;'+IMPORTS+'class Other<T>{void outer(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("REAL"));}}'
      anonymous='package demo;'+EVENT+IMPORTS+'class Main{void init(){Runnable r=new Runnable(){public void run(){ClientTickEvents.END_CLIENT_TICK.register(client->{outer(1,client);});}void outer(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("REAL"));}};r.run();}private void outer(int n,Minecraft mc){inner(n,mc);}private void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("WRONG"));}}'
      shadow_checks={
       'callback_class_name_parameter':{'Main.java':lambda_shadow,'Helper.java':provider},
       'generic_local_class_receiver':{'Main.java':generic_shadow,'Helper.java':provider,'Other.java':actual},
       'anonymous_lexical_owner':{'Main.java':anonymous},
      }
      receipt['valid_shadow_receivers_unchanged']=[]
      stub_key='net/minecraft/client/Minecraft.java';saved_stub=STUBS[stub_key]
      # Minecraft.isPaused is a real method; its ignored return must not
      # dispatch to an unrelated imported class named like the lambda arg.
      STUBS[stub_key]=saved_stub.replace('public final Player player','public boolean isPaused(){return false;}public final Player player')
      try:
        for name,fs in shadow_checks.items():
          old=convert(a.previous,fs);new=convert(a.blood,fs)
          assert old==new and not any('WRONG' in line and 'TODO' not in line for blocks in new['hooks'].values() for b in blocks for line in b['lines']),(name,old,new)
          actual_trace=trace_java(a,root,name,fs)
          assert all('WRONG' not in line for line in actual_trace),actual_trace
          if name!='callback_class_name_parameter':assert actual_trace.count('chat:REAL')==4,actual_trace
          receipt['valid_shadow_receivers_unchanged'].append({'case':name,'report_sha256':sha(new),'actual_jvm_trace':actual_trace})
      finally:STUBS[stub_key]=saved_stub
      for name,fs in cases.items():
        # The actual folder converter sorts paths. Compare the same ordered
        # inputs to its app backend because graph source indices are exact.
        fs=dict(sorted(fs.items()))
        old=convert(a.previous,fs);ref=original(a.rust_hopper,root/('original-'+name),fs);new=convert(a.blood,fs)
        print(name,'prior',old['converted'],'original',ref['converted'],'native',new['converted'],'/',new['statements'],flush=True)
        assert new['converted']==new['statements'] and new['converted']>old['converted'] and all('TODO' not in line for line in block(new)),(name,new)
        java_trace=trace_java_nullable if name=='acyclic_capture145' else trace_java
        rust_trace=trace_rust_nullable if name=='acyclic_capture145' else trace_rust
        want=java_trace(a,root,name,fs);ids=list(new['key_ids'].values())
        for game in ['horizon','sunrise']:
            assert want==rust_trace(a,root,name+'-'+game,block(new,game),ids,'yes'),(name,game,want,new)
        if name in refs:
            assert ref['converted']==ref['statements'],(name,ref)
            assert want==rust_trace(a,root,name+'-original',block(ref),ids,'no'),(name,ref,want)
        elif ref['converted']==ref['statements'] and ref['statements']>0:
            try:
                if want==rust_trace(a,root,name+'-original',block(ref),ids,'no'):refs.add(name)
            except RuntimeError:pass
        rec={'canonical_source_order':list(fs),'before':old['converted'],'original':ref['converted'],'original_statements':ref['statements'],'after':new['converted'],'statements':new['statements'],'jvm_native_observations_per_target':len(want),'original_runtime_match':name in refs,'trace_sha256':sha(want),'trace':want}
        if a.cli:
            cli=original(a.cli,root/('cli-'+name),fs)
            assert block(cli)==block(new) and block(cli,'sunrise')==block(new,'sunrise'),(name,cli,new)
            rec['default_cli_horizon_and_sunrise_hooks_exact']=True
        if name=='cross_three_way_branch':
            permuted=dict(reversed(list(fs.items())))
            perm=convert(a.blood,permuted)
            assert perm['converted']==perm['statements']==new['statements']
            for game in ['horizon','sunrise']:
                assert want==rust_trace(a,root,name+'-permuted-'+game,block(perm,game),ids,'yes')
            rec['permuted_source_order_runtime_match']=True
            rec['permuted_source_order_observations_per_target']=len(want)
            rec['permuted_source_order_hook_text_exact']=block(perm)==block(new)
        receipt['cases'][name]=rec;all_cases.append((name,ref,new))
      good='private void outer(int n,Minecraft mc){inner(n,mc);}private void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'
      bad={
        'direct_cycle':source('outer(1,client);',good.replace('inner(n,mc);','outer(n,mc);')),
        'mutual_cycle':source('outer(1,client);',good.replace('mc.player.sendSystemMessage','outer(n,mc);mc.player.sendSystemMessage')),
        'hidden_false_cycle':source('outer(1,client);',good.replace('mc.player.sendSystemMessage','if(false)outer(n,mc);mc.player.sendSystemMessage')),
        'unknown_child':source('outer(1,client);',good.replace('inner(n,mc);','unknown(n,mc);')),
        'unknown_arg':source('outer(1,client);',good.replace('inner(n,mc);','inner(unknown(),mc);')),
        'nullable_client':source('outer(1,client);',good.replace('inner(n,mc);','inner(n,null);')),
        'overloaded_child':source('outer(1,client);',good.replace('private void inner','private void inner(long n,Minecraft mc){}private void inner')),
        'mutable_client':source('outer(1,client);',good.replace('mc.player.sendSystemMessage','mc=null;mc.player.sendSystemMessage')),
        'dynamic_receiver':source('outer(1,client);',good.replace('inner(n,mc);','new Main().inner(n,mc);')),
        'depth_bound':source('m0(1,client);',''.join(f'private void m{i}(int n,Minecraft mc){{m{i+1}(n,mc);}}' for i in range(9))+'private void m9(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("last"));}'),
        'edge_fan_bound':source('f0(1,client);',''.join(f'private void f{i}(int n,Minecraft mc){{'+f'f{i+1}(n,mc);'*3+'}' for i in range(4))+'private void f4(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("last"));}'),
        'external_initializer':{**cases['cross_three_way_branch'],'Leaf.java':chain_leaf.replace('public class Leaf{','public class Leaf{static{System.out.println("init");}')},
        'external_private':{**cases['cross_three_way_branch'],'Leaf.java':chain_leaf.replace('public static void say','private static void say')},
        'wrong_child_import':{**cases['cross_three_way_branch'],'Helper.java':chain_helper.replace('import other.Leaf;','import wrong.Leaf;')},
        'duplicate_target':{**cases['cross_three_way_branch'],'OtherLeaf.java':chain_leaf},
        'parameter_key_shadow':source('outer(false,client);','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");private void outer(boolean KEY,Minecraft mc){leaf(KEY.consumeClick(),mc);}private void leaf(boolean ok,Minecraft mc){if(ok)mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'qualified_parameter_key_shadow':source('outer(client);','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");private void outer(Minecraft Main){leaf(Main.KEY.consumeClick(),Main);}private void leaf(boolean ok,Minecraft mc){if(ok)mc.player.sendSystemMessage(Component.literal("WRONG"));}'),
      }
      for name,fs in bad.items():
        new=convert(a.blood,fs)
        assert any('TODO (Java)' in line for line in block(new)) and not any('hopper_helper_' in line for line in block(new)),(name,new)
        receipt['refusals'].append(name)
      receipt['sdk']=sdk_native(a,root,all_cases,adapt_sunrise(a,root,all_cases))
    a.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
