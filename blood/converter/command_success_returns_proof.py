#!/usr/bin/env python3
"""Exact successful early Brigadier command exits.
Actual official Brigadier JDK + emitted Rust runtime + pinned SDK source.
The separate local lookalike constant returns Java zero and must not be
reported as native success; historical unresolved raw simple-return
compatibility is explicitly retained, not a source-valid claim.
"""
import argparse,hashlib,json,pathlib,re,tempfile
import command_typed_dispatch_proof as p
import command_delegation_proof as shared
import command_rich_reference_proof as prior_rich
ROOT=pathlib.Path(__file__).resolve().parents[2]
TESTS=(ROOT/'blood/converter/command_success_returns_tests.blood').read_text()
PREFIX=TESTS.split('priv fn csr_source(tree:str,helpers:str="")->str{\n    "')[1].split('"\n}')[0]
def raw(name):return TESTS.split(f'priv fn csr_{name}()->str{{\n    r#"')[1].split('"#\n}')[0]
def source(tree,helpers=''):return PREFIX.replace('$tree',tree).replace('$helpers',helpers)
NESTED=r'''ClientCommands.literal("nested").then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.argument("flag",BoolArgumentType.bool()).executes(c->{
      int n=IntegerArgumentType.getInteger(c,"n");
      if(n>0){if(BoolArgumentType.getBool(c,"flag")){int doubled=n*2;c.getSource().sendFeedback(Component.literal("double="+doubled));return Command.SINGLE_SUCCESS;}
        c.getSource().sendFeedback(Component.literal("positive"));}
      c.getSource().sendFeedback(Component.literal("done="+n));return 1;
    })))'''
def method_tree(entry):return f'ClientCommands.literal("ref").then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes({entry}))'
EARLY_INPUTS=['early -3','early 0','early 3','early -2147483648','early 2147483647','early -2147483649','early +1','early  1','early x','early','early 1 extra']
REF_INPUTS=['ref -1','ref 0','ref 1','ref 2147483647','ref -2147483648','ref 2147483648','ref +1','ref','ref x']
RICH_EARLY=prior_rich.RICH.replace('if(name.length()>2)source.sendFeedback(Component.literal("long"));','if(name.length()>2)return 1;')
CASES={
 'early':(source(raw('early')),EARLY_INPUTS),
 'early_constant':(source(raw('early').replace('return 1;','return Command.SINGLE_SUCCESS;')),EARLY_INPUTS),
 'both':(source(raw('both')),['both true','both false','both TRUE','both yes','both','both true extra','both  true']),
 'reference':(source(method_tree('this::done'),raw('helper')),REF_INPUTS),
 'terminal_wrapper':(source(method_tree('ctx->{return this.done(ctx);}'),raw('helper')),REF_INPUTS),
 'nested':(source(NESTED),['nested -3 true','nested 0 false','nested 2 false','nested 2 true','nested 2147483647 true','nested 2147483647 false','nested -2147483648 true','nested 2147483648 false','nested 1 yes','nested 1','nested 1 true extra','nested  1 true']),
 'previous_rich_guard':(RICH_EARLY,['report 3 true "long name"','report 2 true "😀x"','report 1 true "😀"','report -1 true a','report 2147483647 true "long"','report -2147483648 false "x"','report 0 false ""','report 3 false "a b"','report +1 true a','report 2147483648 true a','report 3 true','report  2 true a'])
}
p.ORIGINAL_VALID.update({
 'early':{'early -3','early 0','early 3','early -2147483648','early 2147483647'},
 'early_constant':{'early -3','early 0','early 3','early -2147483648','early 2147483647'},
 'both':{'both true','both false'},
 'reference':{'ref -1','ref 0','ref 1','ref 2147483647','ref -2147483648'},
 'terminal_wrapper':{'ref -1','ref 0','ref 1','ref 2147483647','ref -2147483648'},
 'nested':{'nested -3 true','nested 0 false','nested 2 false','nested 2 true'}
})
GUARDS={
 'early_zero':source(raw('early').replace('return 1;','return 0;')),
 'early_argument_result':source(raw('early').replace('return 1;','return n;')),
 'unreachable_suffix':source(raw('early').replace('return 1;}','return 1;unknown(c);}')),
 'unknown_effect_before_success':source(raw('early').replace('return 1;}','unknown(c);return 1;}')),
 'ignored_helper_early':source(method_tree('ctx->{done(ctx);return done(ctx);}'),raw('helper')),
 'unimported_nested_constant':source(raw('both')).replace('import com.mojang.brigadier.Command;',''),
 'wrong_nested_constant_import':source(raw('both')).replace('import com.mojang.brigadier.Command;','import other.Command;'),
 'missing_typed_success_branch':source('ClientCommands.literal("early").then(ClientCommands.argument("n",IntegerArgumentType.integer()).executes(c->{if(IntegerArgumentType.getInteger(c,"n")<0)return 1;return 1;})).then(ClientCommands.argument("other",StringArgumentType.word()).executes(c->{unknown(c);return 1;}))'),
 'prior_non_success_guard':RICH_EARLY.replace('if(name.length()>2)return 1;','if(name.length()>2)return 0;')
}
FAKE=source('ClientCommands.literal("fake").executes(c->{return Command.SINGLE_SUCCESS;})','static final class Command { static final int SINGLE_SUCCESS=0; }')
WRONG_SIMPLE=source('ClientCommands.literal("fake").executes(c->{return Command.SINGLE_SUCCESS;})').replace('import com.mojang.brigadier.Command;','import other.Command;')
IMPLICIT=source('ClientCommands.literal("one").executes(c->Command.SINGLE_SUCCESS)')
def fake_result(java,brigadier,d):
    # Reuse the real Brigadier Java harness, but record the actual result
    # instead of enforcing its usual valid-command SINGLE_SUCCESS contract.
    src=re.sub(r'\bimport\s+[\w.]+\s*;','',FAKE)
    code=p.JAVA.replace('int result=dispatcher.execute(parsed);if(result!=1)throw new AssertionError(result);','int result=dispatcher.execute(parsed);if(result!=1){System.out.println("result="+result);continue;}')
    code=code[:code.index('record Component')]+code[code.index('class Main {'):]+code[code.index('record Component'):code.index('class Main {')]+src
    file=d/'FakeMain.java';file.write_text(code)
    result=p.run([java,'-XX:-UsePerfData','--class-path',brigadier,file,'fake']).strip()
    assert result=='result=0',result
    return 0
def corrected_raw(src):
    extra='''import net.fabricmc.fabric.api.client.command.v2.ClientCommands;
import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource;
import com.mojang.brigadier.Command;
import com.mojang.brigadier.context.CommandContext;
import net.minecraft.network.chat.Component;
'''
    return extra+src.replace('class Calls','class Demo').replace('int hello(CommandContext context)','private int hello(CommandContext<FabricClientCommandSource> context)').replace('Text.literal','Component.literal')
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('blood','prior','rust-hopper','rustc','java','brigadier','cargo','sdk-horizon','sdk-sunrise'):
        ap.add_argument('--'+arg,required=True,type=pathlib.Path)
    a=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='hopper-early-success-proof-') as td:
        d=pathlib.Path(td);results={};actual={};mods=[];calls=[];java_count=0;old_count=0
        for tag,(src,queries) in CASES.items():
            n=p.native(a.blood,src);prior=p.native(a.prior,src);o=p.original(a.rust_hopper,src,d/f'old-{tag}')
            h=p.lines(n,'command');s=p.lines(n,'register_client_commands','sunrise')
            assert n['converted']==n['statements']>0 and 'client_command_invocation(' in h and h.count('return Flow::Cancel;')>=2 and 'return Some(1);' in s and 'Flow::Cancel' not in s and 'TODO' not in s,(tag,n)
            assert prior['converted']==0,(tag,prior)
            rows=p.java_results(a.java,a.brigadier,d,src,queries);java_count+=len(rows);mods.append(p.fixture_module(tag,n,rows));calls.append(f'{tag}::probe();');actual[tag]=n
            om,count=p.old_module(tag,o,rows)
            if om:mods.append(om);calls.append(f'old_{tag}::probe();');old_count+=count
            results[tag]={'native':[n['converted'],n['statements']],'prior':[prior['converted'],prior['statements']],'original':[o['converted'],o['statements']],'original_valid_runtime_checks':count,'java_queries':rows}
        assert results['early']['java_queries'][0]['messages']==['negative'] and results['early']['java_queries'][1]['messages']==['ok=0']
        assert results['both']['java_queries'][0]['messages']==['yes'] and results['both']['java_queries'][1]['messages']==['no']
        assert results['nested']['java_queries'][4]['messages']==['double=-2']
        assert results['nested']['java_queries'][2]['messages']==['positive','done=2']
        guards={}
        for tag,src in GUARDS.items():
            n=p.native(a.blood,src);assert n['converted']==0 and not p.lines(n,'command'),(tag,n)
            guards[tag]='affected registration remains inert'
        fake=fake_result(a.java,a.brigadier,d);oldfake=p.native(a.prior,FAKE);newfake=p.native(a.blood,FAKE)
        assert oldfake['converted']==2 and 'Some(1)' in p.lines(oldfake,'register_client_commands','sunrise') and newfake['converted']==0 and not p.lines(newfake,'command')
        wrong=p.native(a.blood,WRONG_SIMPLE);assert wrong['converted']==0 and not p.lines(wrong,'command')
        authority={'actual_java_lookalike_result':fake,'prior_native_falsely_emitted_success':oldfake['converted'],'current_native_shadowed_constant_refused':newfake['converted'],'wrong_import_refused':True}
        raw_input=json.loads((ROOT/'blood/converter/command-success-raw-172.json').read_text())['text']
        rn=p.native(a.blood,raw_input);rp=p.native(a.prior,raw_input);ro=p.original(a.rust_hopper,raw_input,d/'raw-172')
        assert rn==rp and rn['converted']==2 and rn['statements']==2,(rn,rp)
        fixed=corrected_raw(raw_input);cf=p.native(a.blood,fixed);co=p.original(a.rust_hopper,fixed,d/'corrected-172')
        assert cf['converted']==cf['statements']==2 and co['converted']==co['statements']==2 and p.lines(cf,'command')==p.lines(co,'command')
        rows=p.java_results(a.java,a.brigadier,d,fixed,['a','a extra','A','no']);java_count+=len(rows);mods.append(shared.special_module('corrected_raw',cf,rows));calls.append('corrected_raw::probe();');actual['corrected_raw']=cf
        p.ORIGINAL_VALID['corrected_raw']={'a'}
        om,count=p.old_module('corrected_raw',co,rows);mods.append(om);calls.append('old_corrected_raw::probe();');old_count+=count
        raw_receipt={'source_sha256':hashlib.sha256(raw_input.encode()).hexdigest(),'raw_native_and_prior_exact':True,'raw_native':[rn['converted'],rn['statements']],'original':[ro['converted'],ro['statements']],'raw_status':'historical unresolved simple-return compatibility preserved, not valid source proof','corrected_native':[cf['converted'],cf['statements']],'corrected_java_queries':rows}
        implicit=p.native(a.blood,IMPLICIT);prev=p.native(a.prior,IMPLICIT)
        assert implicit['converted']==implicit['statements']==2 and prev['converted']==0,(implicit,prev)
        ir=p.java_results(a.java,a.brigadier,d,IMPLICIT,['one','one extra','ONE','no']);java_count+=len(ir);mods.append(shared.special_module('implicit',implicit,ir));calls.append('implicit::probe();');actual['implicit']=implicit
        upper=source(raw('early').replace('"early"','"Early"'));up=p.native(a.blood,upper)
        assert up['converted']==up['statements']>0 and 'uppercase literals' in p.lines(up,'register_client_commands','sunrise') and 'executes_client(' not in p.lines(up,'register_client_commands','sunrise')
        uq=p.java_results(a.java,a.brigadier,d,upper,['Early -1','Early 1','early 1','Early nope']);java_count+=len(uq);mods.append(shared.special_module('upper',up,uq,False));calls.append('upper::probe();');actual['upper']=up
        rs=d/'native.rs';exe=d/'native';rs.write_text(p.MOCK+'\n'+'\n'.join(mods)+'\nfn main(){'+''.join(calls)+'}')
        p.run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',exe]);counts=[int(x) for x in p.run([exe]).splitlines()]
        assert counts==[len(v[1])+2 for v in CASES.values()],counts
        sdk={}
        for target in ('horizon','sunrise'):
            crate=d/f'sdk-{target}';(crate/'src').mkdir(parents=True);path=getattr(a,'sdk_'+target).resolve()/'crates'/f'{target}-mod-api'
            (crate/'Cargo.toml').write_text(f'[package]\nname="hopper-early-success-check"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{target}-mod-api",path="{path}"}}\n')
            modules=[]
            for tag,n in actual.items():
                if tag=='upper' and target=='sunrise':modules.append("mod upper {use mod_api::RegisterClientCommandsEvent; pub fn register(event:&mut RegisterClientCommandsEvent<'_>){\n"+p.lines(n,'register_client_commands','sunrise')+"\n}\n}")
                else:modules.append(p.sdk_module(tag,n,target))
            (crate/'src/lib.rs').write_text('#![allow(unused,dead_code)]\n'+'\n'.join(modules))
            p.run([a.cargo,'check','--offline','--manifest-path',crate/'Cargo.toml'],cwd=crate,timeout=450)
            sdk[target]={'source_typecheck':'passed','fixture_modules':len(actual)}
        print(json.dumps({'base':'wave16','converter_sha256':hashlib.sha256(a.blood.read_bytes()).hexdigest(),'prior_sha256':hashlib.sha256(a.prior.read_bytes()).hexdigest(),'official_brigadier_queries':java_count,'horizon_native_runtime_checks':sum(counts)+12,'sunrise_native_runtime_checks':sum(counts)+8,'sunrise_uppercase_omission_checks':4,'actual_java_invalid_authority_counterexample':1,'original_valid_runtime_checks':old_count,'fixtures':results,'guards':guards,'constant_authority':authority,'raw_original_capture_172':raw_receipt,'implicit_constant':{'prior':prev['converted'],'native':implicit['converted'],'java_queries':ir},'upper':{'native':[up['converted'],up['statements']],'java_queries':uq,'sunrise':'whole root omitted'},'sdk':sdk,'scope':'Actual official Brigadier JDK parses and executes complete source callbacks, including early SINGLE_SUCCESS and both terminal branches; Fabric source/Text are recording doubles. Actual emitted Rust receives typed invocation and preserves feedback/early exit order; source checked against both pinned SDK APIs. Original executed on valid supported controls. No arbitrary non-success result, game dispatcher/parser execution or live mod packaging claim. Legacy raw omitted-import simple result preserved separately, never authorized as new typed early path.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
