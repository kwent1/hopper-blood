#!/usr/bin/env python3
"""Exact terminal sibling dispatch: official Brigadier JVM and both actual
pinned command Dispatcher parsers, generated Rust runtime + SDK source.
The parser helper mirrors the actual SDK native report-map insertion order,
not an invented command parser. Build it using the included .rs source and
the official command crates (see --help / documentation).
"""
import argparse,hashlib,json,pathlib,re,tempfile
import command_typed_dispatch_proof as p
ROOT=pathlib.Path(__file__).resolve().parents[2]
TESTS=(ROOT/'blood/converter/command_terminal_order_tests.blood').read_text()
PREFIX=TESTS.split('priv fn cto_source(tree:str)->str{\n    "')[1].split('"\n}')[0]
def tree(name):return TESTS.split(f'priv fn cto_{name}()->str{{\n    r#"')[1].split('"#\n}')[0]
def source(t):return PREFIX.replace('$tree',t)
# Java recording harness provides actual ClientCommands bridge; static
# imports become the exact qualified methods before JDK execution only.
def java_source(src):
    return re.sub(r'\b(?<!\.)literal\(', 'ClientCommands.literal(',re.sub(r'\b(?<!\.)argument\(', 'ClientCommands.argument(',src.replace('import static net.fabricmc.fabric.api.client.command.v2.ClientCommands.literal;','').replace('import static net.fabricmc.fabric.api.client.command.v2.ClientCommands.argument;','')))
PREFIX_TREE=r'''literal("zone").then(argument("where",StringArgumentType.word())
       .then(argument("n",IntegerArgumentType.integer(1,9)).executes(c->{c.getSource().sendFeedback(Component.literal("int"));return 1;}))
       .then(argument("name",StringArgumentType.word()).executes(c->{c.getSource().sendFeedback(Component.literal("word"));return 1;})))'''
CASES={
 'int_first':(source(tree('int_first')),['home 1','home 9','home 0','home 10','home -1','home +1','home 01','home 1.2','home abc','home list','home List','home list extra','home','home  1','home 1 extra','home "abc"','home -','home 2147483648','home a+b','home 1 ']),
 'word_first':(source(tree('word_first')),['alias 1','alias 9','alias 0','alias 10','alias -1','alias +1','alias 01','alias 1.2','alias abc','alias list','alias List','alias list extra','alias','alias  1','alias 1 extra','alias "abc"','alias 2147483648','alias a+b']),
 'ranges':(source(tree('ranges')),['range -10','range -1','range 0','range 10','range -11','range 11','range +1','range -0','range 0001','range 1.2','range','range abc','range 1 extra','range  1']),
 'wide':(source(tree('wide')),['wide -2147483648','wide -2147483649','wide 2147483647','wide 2147483648','wide 9223372036854775807','wide 9223372036854775808','wide 0002147483648','wide 0','wide +1','wide 1.2','wide','wide  1']),
 'prefix':(source(PREFIX_TREE),['zone city 1','zone city 9','zone city 0','zone city 10','zone city +1','zone city 01','zone city abc','zone city 1.2','zone city','zone city  1','zone city "abc"','zone "city" 1','zone city 1 extra'])
}
p.ORIGINAL_VALID.update({'int_first':{'home 1','home 9','home abc','home list','home 01'},'word_first':{'alias 1','alias 9','alias abc','alias list','alias 01'},'ranges':{'range -10','range -1'},'wide':{'wide 2147483648','wide 9223372036854775807'}})
GUARDS={
 'mismatched':source(tree('word_first').replace('"num"','"n"')),
 'intersect':source(tree('ranges').replace('0,10','-1,10')),
 'greedy':source(tree('int_first').replace('StringArgumentType.word()','StringArgumentType.greedyString()')),
 'deeper':source(r'''literal("zone").then(argument("a",IntegerArgumentType.integer()).then(literal("one").executes(c->{return 1;}))).then(argument("b",StringArgumentType.word()).then(literal("two").executes(c->{return 1;})))'''),
 'unknown':source(tree('int_first').replace('c.getSource().sendFeedback(Component.literal("word="+StringArgumentType.getString(c,"name")));','unknown(c);')),
}
RAW_356='\nimport net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;\nclass A {\n    void init() {\n        ClientCommandRegistrationCallback.EVENT.register((dispatcher, access) -> dispatcher.register(literal("home")\n            .then(argument("name", StringArgumentType.word()).executes(context -> { return 1; }))\n            .then(argument("n", IntegerArgumentType.integer(1, 9)).executes(context -> { return 1; }))\n            .then(literal("list").executes(context -> { return 1; }))));\n    }\n}'
def usages(r):
    return re.findall(r'event\.commands\.push\(Command::new\("([^"]+)"\)\);',p.lines(r,'register_client_commands'))
def projections(rows):return [{k:r[k] for k in ('input','ok','literals','args')} for r in rows]
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for arg in ('blood','prior','rust-hopper','rustc','java','brigadier','cargo','sdk-horizon','sdk-sunrise'):
        ap.add_argument('--'+arg,required=True,type=pathlib.Path)
    for target in ('horizon','sunrise'):
        ap.add_argument('--parser-'+target,type=pathlib.Path,help='Actual command_terminal_parser.rs executable built against that pinned SDK parser and official workspace allocator patch')
    a=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix='hopper-wave15-order-proof-') as td:
        d=pathlib.Path(td);results={};modules=[];calls=[];actual={};old_count=0;inputs=[];java_count=0
        for tag,(src,queries) in CASES.items():
            n=p.native(a.blood,src);oldn=p.native(a.prior,src);o=p.original(a.rust_hopper,src,d/f'old-{tag}')
            assert n['converted']==n['statements']>0 and 'client_command_invocation(' in p.lines(n,'command') and 'TODO' not in p.lines(n,'register_client_commands','sunrise'),(tag,n)
            assert 'client_command_invocation(' not in p.lines(oldn,'command'),(tag,oldn)
            rows=p.java_results(a.java,a.brigadier,d,java_source(src),queries);java_count+=len(rows)
            inputs.append({'name':tag,'usages':usages(n),'inputs':queries})
            modules.append(p.fixture_module(tag,n,rows));calls.append(f'{tag}::probe();');actual[tag]=n
            om,count=p.old_module(tag,o,rows)
            if om:modules.append(om);calls.append(f'old_{tag}::probe();');old_count+=count
            results[tag]={'native':[n['converted'],n['statements']],'prior':[oldn['converted'],oldn['statements']],'prior_sunrise_executable': 'executes_client(' in p.lines(oldn,'register_client_commands','sunrise'),'original':[o['converted'],o['statements']],'original_valid_runtime_checks':count,'usages':usages(n),'java_queries':rows}
        guards={}
        for tag,src in GUARDS.items():
            n=p.native(a.blood,src);prev=p.native(a.prior,src)
            assert 'client_command_invocation(' not in p.lines(n,'command'),(tag,n)
            assert n['converted']==prev['converted'],(tag,n,prev)
            guards[tag]={'legacy_converted':n['converted'],'typed_inert':True,'sunrise_active':'executes_client(' in p.lines(n,'register_client_commands','sunrise')}
        # Replay exact raw original capture 356 and its corrected source.
        raw_now=p.native(a.blood,RAW_356);raw_prior=p.native(a.prior,RAW_356);raw_old=p.original(a.rust_hopper,RAW_356,d/'raw-356')
        assert raw_now['converted']==raw_prior['converted']==0
        corrected=RAW_356.replace('class A','class Demo')
        corrected=('import static net.fabricmc.fabric.api.client.command.v2.ClientCommands.literal;\n'
                   'import static net.fabricmc.fabric.api.client.command.v2.ClientCommands.argument;\n'
                   'import com.mojang.brigadier.arguments.StringArgumentType;\n'
                   'import com.mojang.brigadier.arguments.IntegerArgumentType;\n')+corrected
        cn=p.native(a.blood,corrected);cp=p.native(a.prior,corrected);co=p.original(a.rust_hopper,corrected,d/'corrected-356')
        assert cn==cp and cn['converted']==cn['statements']==7 and 'client_command_invocation(' not in p.lines(cn,'command')
        assert 'executes_client(' not in p.lines(cn,'register_client_commands','sunrise')
        mismatch_queries=['home 1','home 01','home 10','home list']
        mismatch_java=p.java_results(a.java,a.brigadier,d,java_source(corrected),mismatch_queries)
        mismatch_usages=['home <name:word>','home <n:integer(1,9)>','home list']
        inputs.append({'name':'mismatch_counterfactual','usages':mismatch_usages,'inputs':mismatch_queries})
        raw_receipt={'source_sha256':hashlib.sha256(RAW_356.encode()).hexdigest(),'raw_native':raw_now['converted'],'raw_original':raw_old['converted'],'corrected_native':[cn['converted'],cn['statements']],'corrected_original':[co['converted'],co['statements']],'corrected_prior_exact':True,'corrected_sunrise':'TODO (report-map order differs)','java_queries':mismatch_java}
        parser_receipt={'executed':False,'reason':'Actual SDK command parser executable not supplied; no target-parser parity claim.'}
        if a.parser_horizon and a.parser_sunrise:
            sdk_rows={}
            for target in ('horizon','sunrise'):
                observed=json.loads(p.run([getattr(a,'parser_'+target)],data=json.dumps(inputs),timeout=180))
                for tag,rows in observed.items():sdk_rows.setdefault(tag,{})[target]=rows
            for tag,r in results.items():
                expected=projections(r['java_queries'])
                for target in ('horizon','sunrise'):
                    observed=sdk_rows[tag][target]
                    assert observed==expected,(tag,target,[(x,y) for x,y in zip(observed,expected) if x!=y])
            for target in ('horizon','sunrise'):
                obs=sdk_rows['mismatch_counterfactual'][target];j=projections(mismatch_java)
                assert obs[0]['args']!=j[0]['args'] and obs[1]['args']!=j[1]['args'] and obs[2:]==j[2:],(target,obs,j)
            parser_receipt={'executed':True,'matched_per_target':java_count,'parser_binary_sha256':{target:hashlib.sha256(getattr(a,'parser_'+target).read_bytes()).hexdigest() for target in ('horizon','sunrise')},'actual_order_mismatch_counterfactual':{'java':projections(mismatch_java),'sdk':sdk_rows['mismatch_counterfactual']},'source':'actual SDK Dispatcher crates, native host report-map lexical insertion mirrored without reimplementing reader/dispatch'}
        rs=d/'native.rs';exe=d/'native';rs.write_text(p.MOCK+'\n'+'\n'.join(modules)+'\nfn main(){'+''.join(calls)+'}')
        p.run([a.rustc,'--edition=2024','-C','overflow-checks=yes',rs,'-o',exe]);counts=[int(x) for x in p.run([exe]).splitlines()]
        assert counts==[len(v[1])+2 for v in CASES.values()],counts
        sdk={}
        for target in ('horizon','sunrise'):
            crate=d/f'sdk-{target}';(crate/'src').mkdir(parents=True);path=getattr(a,'sdk_'+target).resolve()/'crates'/f'{target}-mod-api'
            (crate/'Cargo.toml').write_text(f'[package]\nname="hopper-terminal-order-sdk"\nversion="0.0.0"\nedition="2024"\n[workspace]\n[dependencies]\nmod_api={{package="{target}-mod-api",path="{path}"}}\n')
            (crate/'src/lib.rs').write_text('#![allow(unused,dead_code)]\n'+'\n'.join(p.sdk_module(tag,r,target) for tag,r in actual.items()))
            p.run([a.cargo,'check','--offline','--manifest-path',crate/'Cargo.toml'],cwd=crate,timeout=450)
            sdk[target]={'pinned_source_typecheck':'passed','fixture_modules':len(actual)}
        print(json.dumps({'base':'wave14','converter_sha256':hashlib.sha256(a.blood.read_bytes()).hexdigest(),'prior_sha256':hashlib.sha256(a.prior.read_bytes()).hexdigest(),'original_sha256':hashlib.sha256(a.rust_hopper.read_bytes()).hexdigest(),'actual_brigadier_queries':java_count,'native_runtime_checks_per_target':sum(counts),'original_valid_runtime_checks':old_count,'actual_sdk_parser':parser_receipt,'parser_inputs':inputs,'raw_original_capture_356':raw_receipt,'fixtures':results,'guards':guards,'sdk':sdk,'scope':'Actual official Brigadier JDK parser/actions; emitted Rust consumes same typed invocation. If supplied, actual pinned SDK dispatcher independently checks parsed paths/arguments with report-map insertion order. SDK source typecheck is not live game, stock packaging or Fabric loading. Original executable compared on valid overlapping-domain controls only.'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
