#!/usr/bin/env python3
"""Current-client Runnable helper frames: exact original/JVM inline model/SDK."""
import argparse,hashlib,json,pathlib,tempfile
from scalar_callback_helpers_differential import (
    IMPORTS,EVENT,BASE,STUBS,source,valid,sha,trace_java,trace_rust,sdk_native,
    adapt_sunrise,convert,original,block,
)
from scalar_callback_graph_differential import prior_frames,file_sha
from callback_arity_overloads_differential import assert_exact,earlier_graphs,earlier_shadow_cases,new_cases as arity_cases,new_guards as arity_guards
from callback_formal_hygiene_differential import cases_for as formal_cases
P=pathlib.Path

# The original client_execute contract lowers on the current game's hook
# thread. The JDK model asserts the current client thread before running;
# no deferred/foreign-thread execution is represented or certified.
def inline_java(a,root,name,files):
    key='net/minecraft/client/Minecraft.java';saved=STUBS[key]
    STUBS[key]=saved.replace('public final Player player',
       'private static final Thread CLIENT_THREAD=Thread.currentThread();public void execute(Runnable task){if(Thread.currentThread()!=CLIENT_THREAD)throw new IllegalStateException("not client thread");task.run();}public final Player player')
    try:return trace_java(a,root,name,files)
    finally:STUBS[key]=saved

def cases_for(rows):
    capture=valid(rows[122])
    block_capture={**capture,'Main.java':capture['Main.java'].replace('() -> greet(client)','() -> { greet(client); }')}
    assert block_capture!=capture
    cases={
      'capture122_expression':capture,
      'capture122_block_previous':block_capture,
      'plain_expression_client':source('client.execute(()->greet(client));','private void greet(Minecraft mc){mc.player.sendSystemMessage(Component.literal("Hi"));}'),
      'scalar_expression':source('client.execute(()->greet(1,client));','private void greet(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'),
      'block_captured_copy':source('int n=7;client.execute(() -> { greet(n,client); });client.player.sendSystemMessage(Component.literal("after:"+n));','private void greet(int n,Minecraft mc){if(n==0)return;n++;mc.player.sendSystemMessage(Component.literal("inside:"+n));}'),
      'direct_expression_chat':source('client.execute(()->client.player.sendSystemMessage(Component.literal("inline")));',''),
      'nested_execute_graph':source('client.execute(()->{client.execute(()->outer(client,1));client.player.sendSystemMessage(Component.literal("inner-after"));});client.player.sendSystemMessage(Component.literal("outer-after"));','private void outer(Minecraft mc,int n){leaf(n,mc);mc.player.sendSystemMessage(Component.literal("parent:"+n));}private void leaf(int n,Minecraft mc){if(n==1)return;mc.player.sendSystemMessage(Component.literal("leaf"));}'),
      'nonterminal_helper_return':source('client.execute(()->greet(false,client));client.player.sendSystemMessage(Component.literal("after"));','private void greet(boolean ok,Minecraft mc){if(!ok)return;mc.player.sendSystemMessage(Component.literal("bad"));}'),
      'string_graph_capture':source('String text="a";client.execute(()->outer(text,client));client.player.sendSystemMessage(Component.literal(text));','private void outer(String text,Minecraft mc){text+="!";inner(text,mc);mc.player.sendSystemMessage(Component.literal(text));}private void inner(String text,Minecraft mc){text+="?";mc.player.sendSystemMessage(Component.literal(text));}'),
      'key_order_expression':source('client.execute(()->greet(KEY.consumeClick(),KEY.consumeClick(),client));','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");private void greet(boolean first,boolean second,Minecraft mc){if(first)mc.player.sendSystemMessage(Component.literal("first"));if(second)mc.player.sendSystemMessage(Component.literal("second"));}'),
      'block_mixed_previous':source('client.execute(()->{client.player.sendSystemMessage(Component.literal("pre"));greet(1,client);});','private void greet(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'),
    }
    return cases

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('blood','previous','rust-hopper','rustc','java','capture','cargo','horizon','sunrise','horizon-lock','sunrise-lock','target','output','policy-checker'):
        ap.add_argument('--'+flag,type=P,required=True)
    ap.add_argument('--cli',type=P);ap.add_argument('--policy-cli',type=P)
    a=ap.parse_args();rows=list(map(json.loads,a.capture.read_text().splitlines()))
    cases=cases_for(rows)
    receipt={'scope':'Exact directly registered Fabric client tick Runnable helper scopes and the original inline current-client contract. JDK inline model asserts the thread; no arbitrary scheduling or actual game runtime claim.','native_binary_sha256':file_sha(a.blood),'previous_binary_sha256':file_sha(a.previous),'original_binary_sha256':file_sha(a.rust_hopper),'cases':{},'raw_execute_exact':[],'prior_frames_exact':[],'prior_frame_guards_exact':[],'prior_graphs_exact':[],'prior_graph_guards_exact':[],'prior_arity_exact':[],'prior_arity_guards_exact':[],'prior_formal_exact':[],'guards':[]}
    if a.cli:receipt['default_cli_binary_sha256']=file_sha(a.cli)
    all_cases=[];refs={'capture122_expression','capture122_block_previous','plain_expression_client','scalar_expression','block_captured_copy','direct_expression_chat','nested_execute_graph','nonterminal_helper_return','block_mixed_previous'}
    with tempfile.TemporaryDirectory(prefix='hopper-execute-helper-') as d:
      root=P(d)
      for i in [122,200,259,260,290,308]:
        fs={x['path']:x['text'] for x in rows[i]};old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new,(i,old,new)
        receipt['raw_execute_exact'].append({'row':i,'source_sha256':sha(rows[i]),'report_sha256':sha(new)})
      old_frames,old_frame_bad=prior_frames(rows);old_frame_bad.pop('normalized_collision')
      old_graph,old_graph_bad,_,_=earlier_graphs(rows);provider,old_arity=arity_cases(rows);_,old_formals=formal_cases(rows)
      assert_exact(a,old_frames,receipt['prior_frames_exact'])
      assert_exact(a,old_frame_bad,receipt['prior_frame_guards_exact'])
      assert_exact(a,old_graph,receipt['prior_graphs_exact'],sort=True)
      assert_exact(a,old_graph_bad,receipt['prior_graph_guards_exact'])
      assert_exact(a,old_arity,receipt['prior_arity_exact'],sort=True)
      assert_exact(a,arity_guards(old_arity,provider),receipt['prior_arity_guards_exact'])
      assert_exact(a,old_formals,receipt['prior_formal_exact'],sort=True)
      for name,fs in cases.items():
        fs=dict(sorted(fs.items()))
        old=convert(a.previous,fs);new=convert(a.blood,fs);ref=original(a.rust_hopper,root/('original-'+name),fs)
        print(name,'prior',old['converted'],'original',ref['converted'],'/',ref['statements'],'native',new['converted'],'/',new['statements'],flush=True)
        assert new['converted']==new['statements'] and all('TODO' not in line for line in block(new)),(name,new)
        preserved=old['converted']==old['statements']
        if name=='capture122_block_previous':assert preserved
        if preserved:assert old==new,(name,old,new)
        else:assert new['converted']>old['converted'],(name,old,new)
        j=inline_java(a,root,name,fs);ids=list(new['key_ids'].values())
        for game in ['horizon','sunrise']:
            assert j==trace_rust(a,root,name+'-'+game,block(new,game),ids,'yes'),(name,game,j,new)
        if name in refs:
            assert ref['converted']==ref['statements'],(name,ref)
            assert j==trace_rust(a,root,name+'-original',block(ref),ids,'no'),(name,j,ref)
        elif ref['converted']==ref['statements'] and ref['statements']>0:
            try:
                if j==trace_rust(a,root,name+'-original',block(ref),ids,'no'):refs.add(name)
            except RuntimeError:pass
        rec={'before':old['converted'],'after':new['converted'],'statements':new['statements'],'original':ref['converted'],'original_statements':ref['statements'],'previous_complete_route_entire_report_exact':preserved,'jvm_native_observations_per_target':len(j),'original_runtime_match':name in refs,'trace':j,'trace_sha256':sha(j)}
        if name=='block_mixed_previous':
            prior=block(old);later=block(new)
            assert prior[1]==later[1] and 'pre' in prior[1],(prior,later)
            rec['old_independent_executable_line_exact']=True
        if a.cli:
            cli=original(a.cli,root/('cli-'+name),fs)
            assert block(cli)==block(new) and block(cli,'sunrise')==block(new,'sunrise'),(name,cli,new)
            rec['default_cli_horizon_sunrise_hooks_exact']=True
        receipt['cases'][name]=rec;all_cases.append((name,ref,new))
      helper='private void greet(int n,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+n));}'
      good=source('client.execute(()->greet(1,client));',helper)['Main.java']
      bad={
        'arbitrary_worker':source('worker.execute(()->greet(1,client));',helper),
        'parameterized_lambda':source('client.execute(x->greet(1,client));',helper),
        'unknown_expression':source('client.execute(()->unknown());',helper),
        'unknown_direct_method':source('client.execute(()->client.stop());',helper),
        'mutable_capture_before':source('int n=1;n++;client.execute(()->greet(n,client));',helper),
        'mutable_capture_after':source('int n=1;client.execute(()->greet(n,client));n++;',helper),
        'unknown_in_block':source('client.execute(()->{unknown();greet(1,client);});',helper),
        'lambda_local_unproved':source('client.execute(()->{int n=1;greet(n,client);});',helper),
        'wrong_event_import':{'Main.java':good.replace('import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;','import other.ClientTickEvents;')},
        'wrong_component_import':{'Main.java':good.replace('import net.minecraft.network.chat.Component;','import other.Component;')},
        'unproved_client_alias':source('Minecraft mc=unknown();mc.execute(()->greet(1,mc));',helper),
        'expression_assignment':source('int n=1;client.execute(()->n++);',helper),
        'method_reference_unproved_route':{'Main.java':good.replace('void init(){ClientTickEvents.END_CLIENT_TICK.register(client->{client.execute(()->greet(1,client));});}','void init(){ClientTickEvents.END_CLIENT_TICK.register(this::tick);}private void tick(Minecraft client){client.execute(()->greet(1,client));}')},
        'worker_valid_inline_model':source('worker.execute(()->greet(1,client));','private final java.util.concurrent.Executor worker=Runnable::run;'+helper),
      }
      for name,fs in bad.items():
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        assert old==new and not any('hopper_helper_' in line for blocks in new['hooks'].values() for b in blocks for line in b['lines']),(name,old,new)
        rec={'case':name,'report_sha256':sha(new),'existing_native_todo':any('TODO (Java)' in line for blocks in new['hooks'].values() for b in blocks for line in b['lines']),'new_execute_helper_emitted':False}
        if name=='worker_valid_inline_model':
            rec['valid_java_inline_worker_trace']=inline_java(a,root,name,fs)
            assert rec['valid_java_inline_worker_trace'].count('chat:1')==4
        receipt['guards'].append(rec)
      receipt['sdk']=sdk_native(a,root,all_cases,adapt_sunrise(a,root,all_cases))
    a.output.write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
