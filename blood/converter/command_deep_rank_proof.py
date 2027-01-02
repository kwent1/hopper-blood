#!/usr/bin/env python3
"""Exact deeper equal-depth Brigadier path ranking, real JDK and generated Rust.

The pinned host source and lock files establish lexical sibling insertion
and stable ranking. The SDK APIs are actually typechecked. The separate
stock parser executable remains unverified; the Rust recording host is
fed the actual JDK-resolved invocation, not a substitute stock parser.
"""
import argparse,hashlib,json,os,pathlib,re,tempfile
import command_typed_dispatch_proof as p
import command_delegation_proof as shared
import command_constant_requirements_proof as avail
import command_success_returns_proof as prior
ROOT=pathlib.Path(__file__).resolve().parents[2]
RAW=json.loads((ROOT/'blood/converter/command-deep-rank-raw-217-218.json').read_text())
T=(ROOT/'blood/converter/command_deep_rank_tests.blood').read_text()
PREFIX=T.split('priv fn cdr_source(body:str)->str{\n    "')[1].split('"\n}')[0]
def src(body):return PREFIX.replace('$body',body)
def body(name):return T.split(f'priv fn cdr_{name}()->str{{\n    r#"')[1].split('"#\n}')[0]
def correct(i):
    text=RAW[str(i)]['text'].replace('class A {','class Demo {')
    text=re.sub(r'(?<![.\w])(literal|argument)\(',lambda m:'ClientCommands.'+m.group(1)+'(',text)
    return ('import net.fabricmc.fabric.api.client.command.v2.ClientCommands; import net.fabricmc.fabric.api.client.command.v2.FabricClientCommandSource; import com.mojang.brigadier.arguments.IntegerArgumentType; import com.mojang.brigadier.arguments.StringArgumentType; '+text)
ZONE='ClientCommands.literal("zone").then(ClientCommands.argument("a",IntegerArgumentType.integer()).then(ClientCommands.literal("one").executes(c->{return 1;}))).then(ClientCommands.argument("b",StringArgumentType.word()).then(ClientCommands.literal("two").executes(c->{return 1;})))'
ZONE_REVERSED='ClientCommands.literal("zone").then(ClientCommands.argument("b",StringArgumentType.word()).then(ClientCommands.literal("two").executes(c->{return 1;}))).then(ClientCommands.argument("a",IntegerArgumentType.integer()).then(ClientCommands.literal("one").executes(c->{return 1;})))'
PREFIX_TREE='ClientCommands.literal("zone").then(ClientCommands.argument("where",StringArgumentType.word()).then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.literal("one").executes(c->{c.getSource().sendFeedback(Component.literal("int"));return 1;}))).then(ClientCommands.argument("name",StringArgumentType.word()).then(ClientCommands.literal("two").executes(c->{c.getSource().sendFeedback(Component.literal("word"));return 1;}))))'
RANGES='ClientCommands.literal("range").then(ClientCommands.argument("a",IntegerArgumentType.integer(-2,-1)).then(ClientCommands.literal("one").executes(c->{c.getSource().sendFeedback(Component.literal("a"));return 1;}))).then(ClientCommands.argument("b",IntegerArgumentType.integer(0,2)).then(ClientCommands.literal("two").executes(c->{c.getSource().sendFeedback(Component.literal("b"));return 1;})))'
REVERSE='ClientCommands.literal("a").then(ClientCommands.argument("name",StringArgumentType.word()).then(ClientCommands.literal("b").executes(c->{c.getSource().sendFeedback(Component.literal("word-literal"));return 1;}))).then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.argument("name",StringArgumentType.word()).executes(c->{c.getSource().sendFeedback(Component.literal("int-word"));return 1;})))'
PAIR_INPUT=['a 1 b','a 1 2','a x b','a x 2','a +1 b','a 2147483648 b','a -2147483648 b','a -2147483649 b','a 01 b','a -0 b','a 1.5 b','a  1','a  b','a 1','a','a 1 x extra','a 1 b ','A 1 b','a x "b"','a x 😀']
THREE_INPUT=['a 1 b','a 1 2','a x b','a x 2','a +1 b','a +1 2','a 2147483648 2','a -2147483649 2','a -2147483648 2','a 2147483647 2','a 1 2147483648','a 01 2','a 1.5 2','a  2','a 1  b','a x +2','a x 2 extra','a 1','a','A 1 b','a 1 b ']
CASES={
 'raw217':(correct(217),PAIR_INPUT),
 'raw218':(correct(218),THREE_INPUT),
 'pair':(src(body('pair')),PAIR_INPUT),
 'three':(src(body('three')),THREE_INPUT),
 'zone':(src(f'd.register({ZONE});'),['zone 1 one','zone 1 two','zone x one','zone x two','zone +1 one','zone +1 two','zone 2147483648 two','zone  2','zone 1','zone 1 two trailing','zone 1 two ']),
 'prefix':(src(f'd.register({PREFIX_TREE});'),['zone x 1 one','zone x 1 two','zone x +1 two','zone x foo two','zone x foo one','zone x 2147483648 two','zone x 1','zone 1','zone  x two','zone x 1 one extra']),
 'ranges':(src(f'd.register({RANGES});'),['range -2 one','range -1 one','range 0 two','range 2 two','range -3 one','range 3 two','range 0 one','range -1 two','range +1 two','range 1.5 two','range','range 1 two extra'])
}
p.ORIGINAL_VALID.update({
 'raw217':{'a 1 b','a 1 2','a x b','a -2147483648 b','a 01 b','a -0 b'},
 'raw218':{'a 1 b','a 1 2','a x 2','a -2147483648 2','a 2147483647 2','a 1 2147483648','a 01 2'},
 'pair':{'a 1 b','a 1 2','a x b','a -2147483648 b','a 01 b','a -0 b'},
 'three':{'a 1 b','a 1 2','a x 2','a -2147483648 2','a 2147483647 2','a 1 2147483648','a 01 2'},
 'zone':{'zone 1 one','zone 1 two','zone x two'},
 'prefix':{'zone x 1 one','zone x 1 two','zone x foo two'},
 'ranges':{'range -2 one','range -1 one','range 0 two','range 2 two'},
})
GUARDS={
 'reverse_overlapping':src(f'd.register({REVERSE});'),
 'reverse_disjoint_suffix':src(f'd.register({ZONE_REVERSED});'),
 'same_word':src(body('pair').replace('IntegerArgumentType.integer()','StringArgumentType.word()')),
 'overlapping_numeric':src(f'd.register({RANGES.replace("-2,-1","-2,1")});'),
 'wrong_key':src(body('three').replace('argument("name",StringArgumentType.word()).then(ClientCommands.argument("n",IntegerArgumentType.integer())','argument("n",StringArgumentType.word()).then(ClientCommands.argument("value",IntegerArgumentType.integer())')),
 'normalized_name':src(body('pair').replace('"n"','"NValue"')),
 'greedy':src(body('pair').replace('StringArgumentType.word()','StringArgumentType.greedyString()')),
 'quoted':src(body('pair').replace('StringArgumentType.word()','StringArgumentType.string()')),
 'unknown_handler':src(body('pair').replace('c.getSource().sendFeedback(Component.literal("word-literal"));','unknown(c);')),
 'unequal_depth':src('d.register(ClientCommands.literal("a").then(ClientCommands.argument("n",IntegerArgumentType.integer()).then(ClientCommands.literal("one").executes(c->{return 1;}))).then(ClientCommands.argument("name",StringArgumentType.word()).executes(c->{return 1;})));'),
 'unproved_requires':src(body('pair').replace('literal("a")','literal("a").requires(s->unknown(s))')),
 'prior_literal_requires':src(body('pair').replace('literal("a")','literal("a").requires(s->true)')),
 'unknown_builder':src(body('pair')).replace('net.fabricmc.fabric.api.client.command.v2.ClientCommands','other.ClientCommands'),
 'unicode':src(body('pair')).replace('void init(){','void init(){/* \\u0061 */'),
}
SPLIT=src(body('pair')).replace('});}}','});ClientCommandRegistrationCallback.EVENT.register((d,a)->{d.register(ClientCommands.literal("a").then(ClientCommands.literal("1").then(ClientCommands.literal("b").executes(c->{reserved(c);return 1;}))));});} private void reserved(com.mojang.brigadier.context.CommandContext<FabricClientCommandSource> c){c.getSource().sendFeedback(Component.literal("later"));}}')
GUARDS['split_callback']=SPLIT
GUARDS['static_event_alias']=src(body('pair')).replace('ClientCommandRegistrationCallback.EVENT.register','EVENT.register').replace('import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;','import static net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback.EVENT;')
UPPER=src(body('three').replace('literal("a")','literal("A")'))
def sdk_source(root,target):
    root=pathlib.Path(root)
    main=root/'crates'/f'{target}-command/src/lib.rs'
    args=root/'crates'/f'{target}-command/src/args.rs'
    host=(root/'crates/horizon-client/src/game/modding/native_server/command_tree.rs' if target=='horizon' else root/'crates/sunrise-gameplay-common/src/game/modding/native_server.rs')
    lock=root/'Cargo.lock'
    m=main.read_text();a=args.read_text();h=host.read_text();l=lock.read_text()
    assert 'usage.split_whitespace().enumerate()' in h and 'Map<String, Value>' in h and 'for (name, node) in children' in h
    assert 'Some(&l) => vec![l]' in m and 'None => arguments' in m and '(p.can_read(), !p.errors.is_empty(), !p.is_valid())' in m
    assert 'MAX_PARSE_DEPTH: usize = 128' in m and 'fn read_int(' in m and 'fn read_unquoted_string(' in m
    assert 'ArgType::Word => Arg::Str(reader.read_unquoted_string().to_owned())' in a and 'ArgType::Integer { min, max }' in a
    serde=re.search(r'\[\[package\]\]\nname = "serde_json"\n.*?(?=\n\[\[package\]\]|\Z)',l,re.S)
    assert serde and '"indexmap"' not in serde.group(),serde
    preserve=[]
    for toml in root.rglob('Cargo.toml'):
        if toml.is_file() and 'preserve_order' in toml.read_text():preserve.append(str(toml.relative_to(root)))
    assert not preserve,preserve
    needles={host:['usage.split_whitespace().enumerate()','Map<String, Value>','for (name, node) in children'],main:['MAX_PARSE_DEPTH: usize = 128','Some(&l) => vec![l]','potentials.sort_by_key(|p| (p.can_read(), !p.errors.is_empty(), !p.is_valid()))','fn read_int(','fn read_unquoted_string('],args:['ArgType::Integer { min, max }','ArgType::Word => Arg::Str(reader.read_unquoted_string().to_owned())']}
    result={}
    for path,checks in needles.items():
        lines=path.read_text().splitlines()
        result[str(path.relative_to(root))]={'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'anchors':{needle:[i+1 for i,line in enumerate(lines) if needle in line] for needle in checks}}
    version=re.search(r'version = "([^"]+)"',serde.group()).group(1)
    result['Cargo.lock']={'sha256':hashlib.sha256(lock.read_bytes()).hexdigest(),'serde_json_version':version,'serde_json_no_indexmap':True,'no_preserve_order_manifest_feature':True}
    home=pathlib.Path(os.environ.get('CARGO_HOME',pathlib.Path.home()/'.cargo'))
    candidates=list((home/'registry/src').glob(f'*/serde_json-{version}/src/map.rs'))
    if candidates:
        dep=candidates[0];lines=dep.read_text().splitlines()
        anchors=[i+1 for i,line in enumerate(lines) if 'type MapImpl' in line and 'BTreeMap' in line]
        assert anchors and all('not(feature = "preserve_order")' in lines[i-2] for i in anchors),(version,anchors)
        result['serde_json/src/map.rs']={'version':version,'sha256':hashlib.sha256(dep.read_bytes()).hexdigest(),'default_btreemap_anchors':anchors}
    else:result['serde_json/src/map.rs']={'version':version,'exact_registry_source_cached':False,'lock_and_sdk_manifest_order_evidence':True}
    return result
def old_counterexample(tag,report,checks):
    hook=p.lines(report,'command')
    # Record actual original outcomes, not expected Java results. Expected
    # previous legacy outcomes are then independently asserted in Rust.
    rows=','.join(f'({p.rs_string(line)},{str(ok).lower()},{p.rs_vec(messages)})' for line,ok,messages in checks)
    return f'''mod old_{tag}{{use super::*;fn run(host:&mut Host,event:&mut Event)->Flow{{{hook}\nFlow::Continue}}
    pub fn probe(){{for (line,ok,messages) in [{rows}]{{let mut host=Host{{input:None,messages:vec![],parses:std::cell::Cell::new(0)}};let flow=run(&mut host,&mut Event{{command:line}});assert_eq!(flow==Flow::Cancel,ok,"old counterexample {{line}}");assert_eq!(host.messages,messages,"old counterexample {{line}}");}}}}}}'''
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('blood','prior','cli','prior-cli','rust-hopper','rustc','java','brigadier','cargo','sdk-horizon','sdk-sunrise'):ap.add_argument('--'+arg,required=True,type=pathlib.Path)
    a=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='hopper-deep-rank-') as td:
        d=pathlib.Path(td);results={};mods=[];calls=[];reports={};old_reports={};java_count=0;native_count=0;old_count=0;cli_count=0
        for tag,(source,queries) in CASES.items():
            n=p.native(a.blood,source);old=p.native(a.prior,source);o=p.original(a.rust_hopper,source,d/f'old-{tag}')
            assert n['converted']==n['statements']>0 and old['converted']==0,(tag,n,old)
            h=p.lines(n,'command');s=p.lines(n,'register_client_commands','sunrise')
            assert 'client_command_invocation(event.command)' in h and 'executes_client(' in s and 'TODO' not in h and 'TODO' not in s,(tag,n)
            assert avail.projection(avail.cli(a.cli,source,d/f'cli-{tag}'))==avail.projection(n)
            assert avail.projection(avail.cli(a.prior_cli,source,d/f'prior-cli-{tag}'))==avail.projection(old)
            cli_count+=2
            rows=p.java_results(a.java,a.brigadier,d,source,queries);java_count+=len(rows)
            mods.append(p.fixture_module(tag,n,rows));native_count+=len(rows)+2;calls.append(tag+'::probe();')
            om,count=p.old_module(tag,o,rows)
            if om:mods.append(om);calls.append(f'old_{tag}::probe();');old_count+=count
            reports[tag]=n;old_reports[tag]=o
            results[tag]={'native':[n['converted'],n['statements']],'prior':[old['converted'],old['statements']],'original':[o['converted'],o['statements']],'original_valid_runtime_checks':count,'java_queries':rows}
        by=lambda tag:{r['input']:r for r in results[tag]['java_queries']}
        assert by('pair')['a 1 b']['messages']==['int-word'] and by('pair')['a x b']['messages']==['word-literal']
        assert by('three')['a 1 b']['messages']==['int-literal'] and by('three')['a 1 2']['messages']==['int-word'] and by('three')['a x 2']['messages']==['word-int']
        # Actual original raw matcher mistakes +1 or out-of-i32 tokens for
        # the int branch and collapses an empty word separated by spaces.
        mismatch=[]
        for tag,checks in {
            'pair':[('a +1 b',True,['int-word']),('a 2147483648 b',True,['int-word'])],
            'three':[('a 2147483648 2',True,['int-word']),('a +1 2',True,['int-word']),('a  2',False,[])],
        }.items():
            mods.append(old_counterexample(tag+'_mismatch',old_reports[tag],checks));calls.append(f'old_{tag}_mismatch::probe();')
            for query,ok,msg in checks:
                expected=by(tag)[query]
                assert (expected['ok'],expected['messages'])!=(ok,msg),(tag,query,expected)
                mismatch.append({'fixture':tag,'input':query,'java_ok':expected['ok'],'java_messages':expected['messages'],'actual_original_ok':ok,'actual_original_messages':msg})
        completions={}
        for tag,expected in {
            'raw217':{'':'a','a 1 ':'','a x ':'b','a x b':'','a 2147483648 ':'b'},
            'raw218':{'':'a','a 1 ':'b','a x ':'','a 2147483648 ':'','a 1 b':''},
            'zone':{'':'zone','zone 1 ':'one','zone x ':'two','zone 1 one':''},
            'prefix':{'zone x 1 ':'one','zone x foo ':'two','zone x ':'','zone x 1 one':''},
        }.items():completions[tag]=avail.java_availability(a.java,a.brigadier,d,CASES[tag][0],expected)
        guards={}
        for tag,source in GUARDS.items():
            n=p.native(a.blood,source);assert n['converted']==0 and not p.lines(n,'command'),(tag,n)
            assert avail.projection(avail.cli(a.cli,source,d/f'guard-cli-{tag}'))==avail.projection(n),(tag,n)
            guards[tag]='affected root remains inert'
        multis={}
        for tag,other,expected in [
            ('unknown_source',src('d.register(ClientCommands.literal("a").then(ClientCommands.literal("1").then(ClientCommands.literal("b").executes(c->{unknown(c);return 1;}))));').replace('class Demo','class Other'),0),
            ('unrelated_legacy',src('d.register(ClientCommands.literal("safe").executes(c->{return 1;}));').replace('class Demo','class Other'),2),
            ('unlexed_source','class Other { void broken() {',0),
        ]:
            sources=[{'path':'Demo.java','text':src(body('pair'))},{'path':'Other.java','text':other}]
            n=json.loads(p.run([a.blood],data=json.dumps(sources)))
            folder=d/f'multi-{tag}';folder.mkdir()
            for item in sources:(folder/item['path']).write_text(item['text'])
            cli=json.loads(p.run([a.cli,'convert-native',folder,'--json']))
            assert avail.projection(cli)==avail.projection(n) and n['converted']==expected and 'int-word' not in p.lines(n,'command') and 'client_command_invocation(' not in p.lines(n,'command'),(tag,n,cli)
            multis[tag]={'converted':n['converted'],'deep_route_inert':True,'cli_backend_exact_projection':True}
        # A disjoint final language alone does not preserve suggestions:
        # reversing earlier argument-child discovery changes the partial
        # parse's selected parent and completion.
        completions['reverse_disjoint_suffix']=avail.java_availability(a.java,a.brigadier,d,GUARDS['reverse_disjoint_suffix'],{'zone 1 ':'two','zone x ':'two'})
        reversed_rows=p.java_results(a.java,a.brigadier,d,GUARDS['reverse_overlapping'],['a 1 b','a x b','a 1 2'])
        assert reversed_rows[0]['messages']==['word-literal'] and reversed_rows[2]['messages']==['int-word']
        split_rows=p.java_results(a.java,a.brigadier,d,SPLIT,['a 1 b','a 2 b','a x b','a 1 2'])
        assert split_rows[0]['messages']==['later'] and split_rows[1]['messages']==['int-word'] and split_rows[2]['messages']==['word-literal'] and not split_rows[3]['ok'],split_rows
        unequal_rows=p.java_results(a.java,a.brigadier,d,GUARDS['unequal_depth'],['a 1','a x','a 1 one','a x one'])
        assert [r['ok'] for r in unequal_rows]==[False,True,True,False],unequal_rows

        raw={}
        for index,item in RAW.items():
            source=item['text'];n=p.native(a.blood,source);prev=p.native(a.prior,source);o=p.original(a.rust_hopper,source,d/f'raw-{index}')
            assert n==prev and n['converted']==0,(index,n,prev)
            assert avail.projection(avail.cli(a.cli,source,d/f'raw-cli-{index}'))==avail.projection(n)
            assert avail.projection(avail.cli(a.prior_cli,source,d/f'raw-prior-cli-{index}'))==avail.projection(prev)
            raw[index]={'raw_report_exact':True,'prior_final_cli_backend_exact':True,'native':[n['converted'],n['statements']],'original':[o['converted'],o['statements']],'source_sha256':hashlib.sha256(source.encode()).hexdigest(),'valid_source_corrected_separately':True}
        up=p.native(a.blood,UPPER);assert up['converted']==up['statements']>0 and 'uppercase literals' in p.lines(up,'register_client_commands','sunrise') and 'executes_client(' not in p.lines(up,'register_client_commands','sunrise')
        uq=p.java_results(a.java,a.brigadier,d,UPPER,['A 1 b','A 1 2','A x 2','a 1 b','A x b']);mods.append(shared.special_module('upper',up,uq,False));calls.append('upper::probe();');reports['upper']=up
        rs=d/'native.rs';exe=d/'native';rs.write_text(p.MOCK+'\n'+'\n'.join(mods)+'\nfn main(){'+''.join(calls)+'}')
        p.run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',exe]);counts=[int(x) for x in p.run([exe]).splitlines()];assert counts==[len(v[1])+2 for v in CASES.values()],counts
        sdk={}
        for target in ('horizon','sunrise'):
            sdkroot=getattr(a,'sdk_'+target).resolve()
            source_evidence=sdk_source(sdkroot,target)
            crate=d/f'sdk-{target}';(crate/'src').mkdir(parents=True);path=sdkroot/'crates'/f'{target}-mod-api'
            (crate/'Cargo.toml').write_text(f'[package]\nname="hopper-deep-rank-check"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{target}-mod-api",path="{path}"}}\n')
            modules=[p.sdk_module(tag,n,target) for tag,n in reports.items() if tag!='upper' or target=='horizon']
            if target=='sunrise':modules.append("mod upper {use mod_api::RegisterClientCommandsEvent; pub fn register(event:&mut RegisterClientCommandsEvent<'_>){\n"+p.lines(up,'register_client_commands','sunrise')+"\n}\n}")
            (crate/'src/lib.rs').write_text('#![allow(unused,dead_code)]\n'+'\n'.join(modules))
            p.run([a.cargo,'check','--offline','--manifest-path',crate/'Cargo.toml'],cwd=crate,timeout=450)
            sdk[target]={'source_typecheck':'passed','fixture_modules':len(reports),'pinned_source_evidence':source_evidence,'independent_stock_parser_executable':'not verified'}
        print(json.dumps({'base':'wave18','converter_sha256':hashlib.sha256(a.blood.read_bytes()).hexdigest(),'cli_sha256':hashlib.sha256(a.cli.read_bytes()).hexdigest(),'prior_sha256':hashlib.sha256(a.prior.read_bytes()).hexdigest(),'prior_cli_sha256':hashlib.sha256(a.prior_cli.read_bytes()).hexdigest(),'official_brigadier_fixture_queries':java_count+len(uq),'official_brigadier_order_guard_queries':len(reversed_rows),'actual_cross_callback_reservation_queries':split_rows,'actual_unequal_depth_guard_queries':unequal_rows,'official_brigadier_completion_queries':completions,'horizon_native_runtime_checks':native_count+len(uq),'sunrise_native_runtime_checks':native_count,'sunrise_uppercase_absence_checks':len(uq),'prior_final_cli_backend_projection_checks':cli_count,'original_valid_runtime_checks':old_count,'actual_original_runtime_counterexamples':mismatch,'fixtures':results,'guards':guards,'guard_cli_projection_checks':len(guards),'multi_source_guards':multis,'raw_original_captures':raw,'sdk':sdk,'scope':'Actual official Brigadier JDK parse, completion and callback execution; source doubles for Fabric/Text. Generated Rust receives actual parsed typed invocation. Pinned host map ordering, parser stable comparator, exact primitive reader and SDK source typecheck; no independent stock parser executable, live-game, arbitrary error-text/completion, or package claim.'},indent=2,ensure_ascii=False))
if __name__=='__main__':main()
