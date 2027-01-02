#!/usr/bin/env python3
"""Exact Java formal identities independent from Rust normalized spelling."""
import argparse,json,pathlib,tempfile
from scalar_callback_helpers_differential import (
    IMPORTS,BASE,source,valid,sha,trace_java,trace_rust,sdk_native,
    adapt_sunrise,convert,original,block,
)
from scalar_callback_graph_differential import prior_frames,file_sha
from callback_arity_overloads_differential import new_cases as arity_cases,new_guards as arity_guards,earlier_graphs,earlier_shadow_cases,assert_exact
P=pathlib.Path

def cases_for(rows):
    prior,prior_bad=prior_frames(rows)
    fixed=valid(rows[138])
    # This formerly conservative negative is valid Java. Its two source
    # formal identities are different even though variable() normalizes
    # them to the same Rust suggested spelling.
    former=prior_bad['normalized_collision']
    cases={
      'capture138_full':fixed,
      'former_valid_formal_collision':former,
      'nested_reversed_mutation':source('outer(1,5,client);','private void outer(int maxFPS,int max_f_p_s,Minecraft mc){maxFPS++;leaf(max_f_p_s,maxFPS,mc);mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}private void leaf(int maxFPS,int max_f_p_s,Minecraft mc){max_f_p_s++;mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}'),
      'nested_string_copy':source('outer("a","b",client);','private void outer(String textValue,String text_value,Minecraft mc){textValue+="!";inner(text_value,textValue,mc);mc.player.sendSystemMessage(Component.literal(textValue+":"+text_value));}private void inner(String textValue,String text_value,Minecraft mc){text_value+="?";mc.player.sendSystemMessage(Component.literal(textValue+":"+text_value));}'),
      'key_arg_order_collision':source('say(KEY.consumeClick(),KEY.consumeClick(),client);','static final KeyMapping KEY=new KeyMapping("key.demo.go",GLFW.GLFW_KEY_G,"demo");private void say(boolean clickNow,boolean click_now,Minecraft mc){if(clickNow)mc.player.sendSystemMessage(Component.literal("first"));if(click_now)mc.player.sendSystemMessage(Component.literal("second"));}'),
      'mixed_original_executable':source('client.player.sendSystemMessage(Component.literal("before"));say(1,2,client);client.player.sendSystemMessage(Component.literal("after"));','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}'),
      'prior_private_complete':source('say(1,2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}'),
      'prior_unused_one':source('say(1,2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+maxFPS));}'),
      'prior_unused_both':source('say(1,2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal("hi"));}'),
      'prior_role_collision':source('say(3,client);','private void say(int the_client,Minecraft theClient){theClient.player.sendSystemMessage(Component.literal(""+the_client));}'),
      'prior_reserved_rust_name':source('say(7,8,client);','private void say(int host,int host_,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+host+":"+host_));}'),
      'prior_overloaded':source('say(3,4,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}private void say(Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}'),
      # Exact literal evaluation before independent parameter writes.
      'wrapping_independent':source('say(2147483647,-2147483648,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){maxFPS++;max_f_p_s--;mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}'),
    }
    return fixed,cases

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for flag in ('blood','previous','rust-hopper','rustc','java','capture','cargo','horizon','sunrise','horizon-lock','sunrise-lock','target','output','policy-checker'):
        ap.add_argument('--'+flag,type=P,required=True)
    ap.add_argument('--cli',type=P);ap.add_argument('--policy-cli',type=P)
    a=ap.parse_args()
    rows=list(map(json.loads,a.capture.read_text().splitlines()))
    fixed,cases=cases_for(rows)
    required_prior={'prior_private_complete','prior_unused_one','prior_unused_both','prior_role_collision','prior_reserved_rust_name','prior_overloaded'}
    receipt={'native_binary_sha256':file_sha(a.blood),'previous_binary_sha256':file_sha(a.previous),'original_binary_sha256':file_sha(a.rust_hopper),'cases':{},'prior_frames_exact':[],'prior_frame_guards_exact':[],'prior_frame_raw_exact':[],'prior_graphs_exact':[],'prior_graph_guards_exact':[],'prior_graph_raw_recursive_exact':[],'prior_graph_shadow_exact':[],'prior_arity_exact':[],'prior_arity_guards_exact':[],'prior_arity_neighbor_captures_exact':[],'prior_arity_valid_neighbors_exact':[],'guards_exact':[]}
    if a.cli:receipt['default_cli_binary_sha256']=file_sha(a.cli)
    all_cases=[]
    with tempfile.TemporaryDirectory(prefix='hopper-formal-hygiene-') as d:
      root=P(d)
      prev_frame,prev_frame_bad=prior_frames(rows)
      removed=prev_frame_bad.pop('normalized_collision')
      assert removed==cases['former_valid_formal_collision']
      assert_exact(a,prev_frame,receipt['prior_frames_exact'])
      assert_exact(a,prev_frame_bad,receipt['prior_frame_guards_exact'])
      assert_exact(a,{str(i):{x['path']:x['text'] for x in rows[i]} for i in range(134,139)},receipt['prior_frame_raw_exact'])
      prev_graph,prev_graph_bad,raw145,recursive145=earlier_graphs(rows)
      assert_exact(a,prev_graph,receipt['prior_graphs_exact'],sort=True)
      assert_exact(a,prev_graph_bad,receipt['prior_graph_guards_exact'])
      assert_exact(a,{'raw145':raw145,'recursive145':recursive145},receipt['prior_graph_raw_recursive_exact'])
      assert_exact(a,earlier_shadow_cases(),receipt['prior_graph_shadow_exact'])
      provider,old_arity=arity_cases(rows)
      assert_exact(a,old_arity,receipt['prior_arity_exact'],sort=True)
      assert_exact(a,arity_guards(old_arity,provider),receipt['prior_arity_guards_exact'])
      assert_exact(a,{str(i):{x['path']:x['text'] for x in rows[i]} for i in range(123,128)},receipt['prior_arity_neighbor_captures_exact'])
      assert_exact(a,{str(i):valid(rows[i]) for i in (123,124,126,127)},receipt['prior_arity_valid_neighbors_exact'])
      for name,fs in cases.items():
        fs=dict(sorted(fs.items()))
        old=convert(a.previous,fs);ref=original(a.rust_hopper,root/('original-'+name),fs);new=convert(a.blood,fs)
        print(name,'prior',old['converted'],'original',ref['converted'],'/',ref['statements'],'native',new['converted'],'/',new['statements'],flush=True)
        assert new['converted']==new['statements'] and all('TODO' not in line for line in block(new)),(name,new)
        preserved=old['converted']==old['statements']
        if name in required_prior:assert preserved
        if preserved:
            # Exact old semantic priority: the new lexical frame does not
            # supersede a complete previously proved native source graph.
            assert old==new,(name,'old complete graph changed',old,new)
        else:
            assert new['converted']>old['converted'],(name,old,new)
        assert old['classes']==new['classes'],(name,'class report changed')
        want=trace_java(a,root,name,fs);ids=list(new['key_ids'].values())
        for game in ['horizon','sunrise']:
            assert want==trace_rust(a,root,name+'-'+game,block(new,game),ids,'yes'),(name,game,want,new)
        rec={'canonical_source_order':list(fs),'before':old['converted'],'original':ref['converted'],'original_statements':ref['statements'],'after':new['converted'],'statements':new['statements'],'previous_complete_route_entire_report_exact':preserved,'class_report_unchanged':True,'jvm_native_observations_per_target':len(want),'trace_sha256':sha(want),'trace':want}
        if name=='capture138_full':
            assert ref['converted']==4 and ref['statements']==5 and any('TODO (Java): collide(' in l for l in block(ref)),ref
            separate={**fixed,'Main.java':fixed['Main.java'].replace('collide(first, second, client); ','')}
            partial_want=trace_java(a,root,'capture138-original-partial-only',separate)
            observed=trace_rust(a,root,'capture138-original-partial',block(ref),ids,'no')
            assert partial_want==observed and want.count('chat:30')==8 and observed.count('chat:30')==4,(want,observed)
            rec['original_partial_preserved_observations']=len(observed)
            rec['original_partial_trace']=observed
            rec['original_unsupported_collide_completed_by_jvm_proof']=True
        elif name=='mixed_original_executable':
            before=block(old);after=block(new)
            assert before[0]==after[0] and before[-1]==after[-1] and 'before' in before[0] and 'after' in before[-1],(before,after)
            partial=source('client.player.sendSystemMessage(Component.literal("before"));client.player.sendSystemMessage(Component.literal("after"));','')
            partial_want=trace_java(a,root,'mixed-original-only',partial)
            observed=trace_rust(a,root,'mixed-original-partial',block(ref),ids,'no')
            assert observed==partial_want,(observed,partial_want)
            rec['previous_independent_executable_lines_exact']=True
            rec['original_partial_preserved_observations']=len(observed)
        else:
            # Original Rust explicitly refuses normalized-formal collision.
            # Do not count those supported new callbacks as exact full
            # original Rust equivalence where it retained a Java TODO.
            rec['original_runtime_match']=None
            if ref['statements']>0 and ref['converted']==ref['statements']:
                try:rec['original_runtime_match']=want==trace_rust(a,root,name+'-original',block(ref),ids,'no')
                except RuntimeError:rec['original_runtime_match']=False
        if a.cli:
            cli=original(a.cli,root/('cli-'+name),fs)
            assert block(cli)==block(new) and block(cli,'sunrise')==block(new,'sunrise'),(name,cli,new)
            rec['default_cli_horizon_and_sunrise_hooks_exact']=True
        receipt['cases'][name]=rec;all_cases.append((name,ref,new))
      bad={
        'duplicate_source_formals':source('say(1,2,client);','private void say(int maxFPS,int maxFPS,Minecraft mc){mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'sdk_type_shadow_minecraft':source('say(1,2,client);','private void say(int Minecraft,int minecraft,Minecraft mc){mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'sdk_type_shadow_component':source('say(1,2,client);','private void say(int Component,int component,Minecraft mc){mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'unknown_body':source('say(1,2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){unknown(maxFPS);mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'caller_local_normalized_collision':source('int maxFPS=1;int max_f_p_s=2;say(maxFPS,max_f_p_s,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal(""+maxFPS+":"+max_f_p_s));}'),
        'same_arity_ambiguity':source('say(1,2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal("one"));}private void say(long maxFPS,long max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal("two"));}'),
        'virtual_receiver':{'Main.java':(BASE%('say(1,2,client);','void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal("wrong"));}')).replace('class Main{','public class Main{')},
        'unknown_argument':source('say(unknown(),2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'nullable_client':source('say(1,2,null);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){mc.player.sendSystemMessage(Component.literal("wrong"));}'),
        'recursion':source('say(1,2,client);','private void say(int maxFPS,int max_f_p_s,Minecraft mc){say(maxFPS,max_f_p_s,mc);mc.player.sendSystemMessage(Component.literal("wrong"));}'),
      }
      for name,fs in bad.items():
        old=convert(a.previous,fs);new=convert(a.blood,fs)
        # Other prior AST routes remain independent. A new lexical frame
        # must not appear for invalid source identities or caller locals.
        assert old==new and not any("'hopper_helper_arity_" in line for line in block(new)),(name,old,new)
        receipt['guards_exact'].append({'case':name,'report_sha256':sha(new),'existing_native_todo':any('TODO (Java)' in line for line in block(new)),'new_hygienic_frame_emitted':False})
      receipt['sdk']=sdk_native(a,root,all_cases,adapt_sunrise(a,root,all_cases))
    a.output.write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
