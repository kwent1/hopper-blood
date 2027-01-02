#!/usr/bin/env python3
"""Exact original callback arity selection with source-closed fixed families."""
import argparse,hashlib,json,pathlib,tempfile
from scalar_callback_helpers_differential import (
    IMPORTS,EVENT,BASE,source,valid,sha,trace_java,trace_rust,sdk_native,
    adapt_sunrise,convert,original,block,
)
from scalar_callback_graph_differential import prior_frames,file_sha
P=pathlib.Path

def earlier_graphs(rows):
    raw={x['path']:x['text'] for x in rows[145]}
    recursive=valid(rows[145])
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
    good='private void outer(int n,Minecraft mc){inner(n,mc);}private void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'
    bad={
        'direct_cycle':source('outer(1,client);',good.replace('inner(n,mc);','outer(n,mc);')),
        'mutual_cycle':source('outer(1,client);',good.replace('mc.player.sendSystemMessage','outer(n,mc);mc.player.sendSystemMessage')),
        'hidden_false_cycle':source('outer(1,client);',good.replace('mc.player.sendSystemMessage','if(false)outer(n,mc);mc.player.sendSystemMessage')),
        'unknown_child':source('outer(1,client);',good.replace('inner(n,mc);','unknown(n,mc);')),
        'unknown_arg':source('outer(1,client);',good.replace('inner(n,mc);','inner(unknown(),mc);')),
        'nullable_client':source('outer(1,client);',good.replace('inner(n,mc);','inner(n,null);')),
        # This old graph guard used two SAME-arity overloads, both still
        # intentionally refused by the new distinct-arity family.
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
    return cases,bad,raw,recursive

def earlier_shadow_cases():
    provider='package other;'+IMPORTS+'public class Helper{public static void isPaused(){leaf();}private static void leaf(){Minecraft.getInstance().player.sendSystemMessage(Component.literal("WRONG"));}public static void outer(int n,Minecraft mc){inner(n,mc);}private static void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("WRONG"));}}'
    lambda_shadow=(BASE%('Helper.isPaused();','')).replace('package demo;','package demo;import other.Helper;').replace('client->{','Helper->{')
    generic_shadow=(BASE%('Helper.outer(1,client);','')).replace('package demo;','package demo;import other.Helper;').replace('void init(){','void init(){Other<Integer> Helper=new Other<>();')
    actual='package demo;'+IMPORTS+'class Other<T>{void outer(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("REAL"));}}'
    anonymous='package demo;'+EVENT+IMPORTS+'class Main{void init(){Runnable r=new Runnable(){public void run(){ClientTickEvents.END_CLIENT_TICK.register(client->{outer(1,client);});}void outer(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("REAL"));}};r.run();}private void outer(int n,Minecraft mc){inner(n,mc);}private void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("WRONG"));}}'
    return {
       'callback_class_name_parameter':{'Main.java':lambda_shadow,'Helper.java':provider},
       'generic_local_class_receiver':{'Main.java':generic_shadow,'Helper.java':provider,'Other.java':actual},
       'anonymous_lexical_owner':{'Main.java':anonymous},
    }

def assert_exact(a,items,records,sort=False):
    for name,fs in items.items():
        if sort:fs=dict(sorted(fs.items()))
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new,(name,old,new)
        records.append({'case':name,'report_sha256':sha(new)})

def new_cases(rows):
    provider='package example;'+IMPORTS+'public class Helper{public static void run(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}public static void run(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("two:"+n));}public static int run(int a,int b,int c){return a+b+c;}}'
    cases={
      'capture125':valid(rows[125]),
      'typed_private_static':source('this.greet(client,7);Main.give(2,client);','private void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}private void greet(Minecraft mc,int n){mc.player.sendSystemMessage(Component.literal("two:"+n));}private static void give(Minecraft mc){mc.player.sendSystemMessage(Component.literal("zero"));}private static void give(int n,Minecraft mc){n++;mc.player.sendSystemMessage(Component.literal("give:"+n));}'),
      'cross_file':{'Main.java':(BASE%('Helper.run(client);Helper.run(2,client);','')).replace('package demo;','package demo;import example.Helper;'),'Helper.java':provider},
      'nested_arity_graph':source('outer(2,"hi",client);','private void outer(int n,String text,Minecraft mc){inner(mc);inner(n,text,mc);mc.player.sendSystemMessage(Component.literal(text+n));}private void inner(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}private void inner(int n,String text,Minecraft mc){n++;mc.player.sendSystemMessage(Component.literal(text+n));}'),
      'other_arity_ambiguous':source('greet(client);','private void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}private void greet(Minecraft mc,int n){mc.player.sendSystemMessage(Component.literal("int"));}private void greet(Minecraft mc,String n){mc.player.sendSystemMessage(Component.literal("str"));}'),
      'zero_arity':source('greet();greet(client);','private void greet(){Minecraft.getInstance().player.sendSystemMessage(Component.literal("zero"));}private void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}'),
      'primitive_widening':source('greet(1,client);greet(9223372036854775807L,client);','private void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}private void greet(long n,Minecraft mc){n++;mc.player.sendSystemMessage(Component.literal(""+n));}'),
    }
    return provider,cases

def new_guards(cases,provider):
    one='private void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}'
    siblings={
      'same_arity_object':'private void greet(Object mc){}',
      'varargs_competitor':'private void greet(Minecraft mc,int... more){}',
      'generic_sibling':'private <T> void greet(Minecraft mc,T more){}',
      'annotated_sibling':'@Deprecated private void greet(Minecraft mc,int n){}',
      'throws_sibling':'private void greet(Minecraft mc,int n) throws Exception{}',
      'duplicate_canonical_sibling':'private void greet(Minecraft mc,int n){}private void greet(net.minecraft.client.Minecraft mc,int n){}',
      'native_sibling':'private native void greet(Minecraft mc,int n);',
      'array_sibling':'private void greet(Minecraft mc,int[] a){}',
      'reserved_parameter':'private void greet(Minecraft mc,int if){}',
      'duplicate_parameter':'private void greet(Minecraft mc,int mc){}',
      'unknown_type_signature':'private void greet(Minecraft mc,Unknown n){}',
    }
    bad={k:source('greet(client);',one+v) for k,v in siblings.items()}
    bad.update({
      'selected_same_arity':source('greet(client,1);',one+'private void greet(Minecraft mc,int n){}private void greet(Minecraft mc,String n){}'),
      'virtual_receiver':{'Main.java':(BASE%('greet(client);','void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}void greet(Minecraft mc,int n){}')).replace('class Main{','public class Main{')},
      'unknown_argument':source('greet(unknown(),client);',one+'private void greet(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'),
      'nullable_client':source('greet(1,null);',one+'private void greet(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'),
      'external_initializer':{**cases['cross_file'],'Helper.java':provider.replace('public class Helper{','public class Helper{static{System.out.println("init");}')},
      'wrong_import':{**cases['cross_file'],'Main.java':cases['cross_file']['Main.java'].replace('import example.Helper;','import wrong.Helper;')},
      'duplicate_owner':{**cases['cross_file'],'DuplicateHelper.java':provider},
      'private_selected_cross':{**cases['cross_file'],'Main.java':cases['cross_file']['Main.java'].replace('Helper.run(client);',''),'Helper.java':provider.replace('public static void run(int n','private static void run(int n')},
      'instance_selected_as_class':{**cases['cross_file'],'Main.java':cases['cross_file']['Main.java'].replace('Helper.run(client);',''),'Helper.java':provider.replace('public static void run(int n','public void run(int n')},
      'nested_selected_same_arity':source('outer(1,client);','private void outer(int n,Minecraft mc){inner(n,mc);}private void inner(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("int"));}private void inner(long n,Minecraft mc){mc.player.sendSystemMessage(Component.literal("long"));}private void inner(Minecraft mc){}'),
    })
    return bad

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('blood','previous','rust-hopper','rustc','java','capture','cargo','horizon','sunrise','horizon-lock','sunrise-lock','target','output','policy-checker'):
        ap.add_argument('--'+flag,type=P,required=True)
    ap.add_argument('--cli',type=P);ap.add_argument('--policy-cli',type=P)
    a=ap.parse_args()
    rows=list(map(json.loads,a.capture.read_text().splitlines()))
    receipt={'native_binary_sha256':file_sha(a.blood),'previous_binary_sha256':file_sha(a.previous),'original_binary_sha256':file_sha(a.rust_hopper),'raw_neighbor_captures_exact':[],'proper_neighbor_controls_exact':[],'prior_frames_exact':[],'prior_frame_guards_exact':[],'prior_frame_raw_exact':[],'prior_graphs_exact':[],'prior_graph_guards_exact':[],'prior_graph_raw_recursive_exact':[],'prior_graph_shadow_exact':[],'cases':{},'refusals':[],'legacy_guard_admissions_unchanged':[],'guard_reports_exact':[]}
    if a.cli:receipt['default_cli_binary_sha256']=file_sha(a.cli)
    provider,cases=new_cases(rows)
    all_cases=[];refs={'capture125','typed_private_static','cross_file','nested_arity_graph','other_arity_ambiguous','zero_arity','primitive_widening'}
    with tempfile.TemporaryDirectory(prefix='hopper-callback-arity-') as d:
      root=P(d)
      for i in range(123,128):
        fs={x['path']:x['text'] for x in rows[i]}
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new,(i,old,new)
        receipt['raw_neighbor_captures_exact'].append({'row':i,'input_sha256':sha(rows[i]),'report_sha256':sha(new)})
      for i in (123,124,126,127):
        fs=valid(rows[i]);old=convert(a.previous,fs);new=convert(a.blood,fs);ref=original(a.rust_hopper,root/f'neighbor-{i}',fs)
        assert old==new and ref['converted']==new['converted'],(i,old,new,ref)
        rec={'row':i,'report_sha256':sha(new),'original_converted':ref['converted'],'native_converted':new['converted']}
        if i==123:
            # The captured Object overload dereferences a non-existent
            # Object.player. Repair only that unselected sibling's body
            # to obtain valid Java; ambiguity by arity still must refuse.
            fixed={**fs,'Main.java':fs['Main.java'].replace('void greet(Object client) { client.player.sendSystemMessage(Component.literal("Hi")); }','void greet(Object client) { }')}
            assert fixed!=fs
            before=convert(a.previous,fixed);after=convert(a.blood,fixed);valid_ref=original(a.rust_hopper,root/'neighbor-123-valid',fixed)
            assert before==after and after['converted']==valid_ref['converted']==0
            want=trace_java(a,root,'valid-same-arity',fixed);assert want.count('chat:Hi')==4
            rec['valid_unselected_body_derivative_report_sha256']=sha(after)
            rec['valid_unselected_body_derivative_jvm_trace']=want
        else:
            want=trace_java(a,root,f'valid-neighbor-{i}',fs);assert want.count('chat:Hi')==4
            rec['actual_jvm_trace']=want
            if i==127:
                for game in ['horizon','sunrise']:
                    assert want==trace_rust(a,root,f'valid-neighbor-{i}-{game}',block(new,game),list(new['key_ids'].values()),'yes')
                assert want==trace_rust(a,root,f'valid-neighbor-{i}-original',block(ref),list(new['key_ids'].values()),'no')
                rec['preserved_jvm_original_native_runtime']=True
        receipt['proper_neighbor_controls_exact'].append(rec)
      prev_frame,prev_frame_bad=prior_frames(rows);prev_graph,prev_graph_bad,raw,recursive=earlier_graphs(rows)
      assert_exact(a,prev_frame,receipt['prior_frames_exact'])
      assert_exact(a,prev_frame_bad,receipt['prior_frame_guards_exact'])
      assert_exact(a,{str(i):{x['path']:x['text'] for x in rows[i]} for i in range(134,139)},receipt['prior_frame_raw_exact'])
      assert_exact(a,prev_graph,receipt['prior_graphs_exact'],sort=True)
      assert_exact(a,prev_graph_bad,receipt['prior_graph_guards_exact'])
      assert_exact(a,{'raw145':raw,'recursive145':recursive},receipt['prior_graph_raw_recursive_exact'])
      assert_exact(a,earlier_shadow_cases(),receipt['prior_graph_shadow_exact'])
      for name,fs in cases.items():
        fs=dict(sorted(fs.items()))
        old=convert(a.previous,fs);ref=original(a.rust_hopper,root/('original-'+name),fs);new=convert(a.blood,fs)
        print(name,'prior',old['converted'],'original',ref['converted'],'native',new['converted'],'/',new['statements'],flush=True)
        assert new['converted']==new['statements'] and all('TODO' not in line for line in block(new)),(name,new)
        if old['converted']==old['statements']:
            # Complete AST-owned routes must keep their entire old report,
            # not merely equivalent new helper code with different labels.
            assert old==new,(name,'previous complete native route changed',old,new)
        else:
            assert new['converted']>old['converted'],(name,old,new)
        assert old['classes']==new['classes'],(name,'class output unexpectedly changed')
        want=trace_java(a,root,name,fs);ids=list(new['key_ids'].values())
        for game in ['horizon','sunrise']:
            assert want==trace_rust(a,root,name+'-'+game,block(new,game),ids,'yes'),(name,game,want,new)
        if name in refs:
            assert ref['converted']==ref['statements'],(name,ref)
            assert want==trace_rust(a,root,name+'-original',block(ref),ids,'no'),(name,ref,want)
        elif ref['converted']==ref['statements'] and ref['statements']>0:
            try:
                if want==trace_rust(a,root,name+'-original',block(ref),ids,'no'):refs.add(name)
            except RuntimeError:pass
        rec={'canonical_source_order':list(fs),'before':old['converted'],'original':ref['converted'],'original_statements':ref['statements'],'after':new['converted'],'statements':new['statements'],'class_report_unchanged':True,'previous_complete_route_entire_report_exact':old['converted']==old['statements'],'jvm_native_observations_per_target':len(want),'original_runtime_match':name in refs,'trace_sha256':sha(want),'trace':want}
        if a.cli:
            cli=original(a.cli,root/('cli-'+name),fs)
            assert block(cli)==block(new) and block(cli,'sunrise')==block(new,'sunrise'),(name,cli,new)
            rec['default_cli_horizon_and_sunrise_hooks_exact']=True
        receipt['cases'][name]=rec;all_cases.append((name,ref,new))
      bad=new_guards(cases,provider)
      for name,fs in bad.items():
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        # All these families are excluded from the new lexical arity route.
        # The already-established AST graph may have admitted some fixed
        # calls despite an unsupported sibling; retain that prior behavior
        # exactly rather than mislabeling it as a new native refusal.
        assert old==new and not any('hopper_helper_' in line for line in block(new)),(name,old,new)
        receipt['guard_reports_exact'].append({'case':name,'report_sha256':sha(new),'new_arity_frame_emitted':False})
        if any('TODO (Java)' in line for line in block(new)):
            receipt['refusals'].append(name)
        else:
            assert old['converted']==old['statements']>0,(name,old)
            receipt['legacy_guard_admissions_unchanged'].append({'case':name,'report_sha256':sha(new),'previous_converted':old['converted'],'native_converted':new['converted'],'note':'Existing semantic route, not newly admitted by the fixed-arity frame.'})
      receipt['sdk']=sdk_native(a,root,all_cases,adapt_sunrise(a,root,all_cases))
    a.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
