#!/usr/bin/env python3
"""Replay all nine exact original AST analysis roots through production nullable and mutation helpers."""
import argparse,hashlib,json,os,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('repo','blood','out'):p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args();root=a.repo.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
src=root/'blood/java-ast';receipt=root/'blood/tools/port-assistant/proof/translator-wave17-proof-summary.json'
proof=json.load(open(receipt));actual=proof['actual'];assert len(actual['cases'])==28
for e in actual['original_sources']:
    assert e['source'] in (root/e['path']).read_text(),('original source changed',e['path'],e['symbol'])
for rel,h in actual['native_parser_hashes'].items():
    assert hashlib.sha256((src/rel).read_bytes()).hexdigest()==h,rel
vendors=sorted(f for f in (src/'vendor').rglob('*') if f.is_file());h=hashlib.sha256()
for f in vendors:h.update(str(f.relative_to(src)).encode()+b'\0'+hashlib.sha256(f.read_bytes()).digest())
assert h.hexdigest()==actual['native_parser_vendor_tree_sha256']
def lit(s):
    return '"'+''.join('\\'+c if c in ('"','\\') else '\\u{'+format(ord(c),'x')+'}' if ord(c)<32 or ord(c)>=127 else '$$' if c=='$' else c for c in s)+'"'
def arr(xs):return '['+','.join(xs)+']'
def u(n):return str(n)+'u64'
def opt(x):return '.None' if x is None else '.Some(('+u(x[0])+','+str(x[1]).lower()+'))'
def run(cmd,cwd):
    env=dict(os.environ,BLOOD_JOBS='1',BLOOD_NO_VERDICT_CACHE='1')
    r=subprocess.run([str(x) for x in cmd],cwd=cwd,text=True,capture_output=True,env=env,timeout=480)
    if r.returncode:raise RuntimeError(r.stdout[-6000:]+'\n'+r.stderr[-16000:])
    return {'stdout':r.stdout,'stderr':r.stderr,'command':list(map(str,cmd[1:]))}
vectors={'root':0,'change':0,'changed':0,'declared':0,'gives':0,'nulls':0,'nullable':0,'gives_null':0,'leaves':0};assertions=0
def bol(x):return 'true' if x else 'false'
tests=[]
for i,entry in enumerate(actual['cases']):
    tests += [f'test "production analysis {i}" {{','NATIVE_BEGIN','let source='+lit(entry['source']),
              'let project=std.json.decode<java_ast.AstFile>('+lit(json.dumps(entry['projection'],ensure_ascii=False,separators=(',',':')))+')?','NATIVE_PARSE']
    assertions+=2
    rows=entry['single']
    for name in ('root','change','gives','nulls','leaves'):vectors[name]+=len(rows)
    tests += ['let expected:Vec<(u64,Option<(u64,bool)>,bool,bool,bool)>='+arr('('+','.join((u(r['root']),opt(r['change']),bol(r['gives']),bol(r['nulls']),bol(r['leaves'])))+')' for r in rows),
              'assert f.nodes.len()==expected.len()','for n in 0u64..expected.len(){let (r,c,g,z,l)=expected[n]',
              'assert java_ast.cw_analysis_root(f,n)==r','assert java_ast.cw_analysis_change(f,n,source)==c',
              'assert java_ast.cw_analysis_gives(f,n)==g','assert java_ast.cw_analysis_nulls(f,n,source)==z','assert java_ast.cw_analysis_leaves(f,n)==l','}']
    assertions+=1+5*len(rows)
    for part in entry['sets']:
        tests+=['{','let ids:Vec<u64>='+arr(u(n) for n in part['selection']),'let src='+lit(part['src'])]
        for n,expected,extra in [('changed','changed_whole',',true'),('changed','changed_inside',',false'),('declared','declared',''),('nullable','nullable','')]:
            tests+=['{','let got=java_ast.cw_analysis_'+n+'(f,ids[..],src'+extra+').to_vec_cloned()',
                     'let want:Vec<str>='+arr(lit(x) for x in part[expected]),'assert got==want','}']
            vectors[n]+=1;assertions+=1
        for cb in part['callbacks']:
            mode=cb['mode'];body=['false','true','name=="x"||name=="nullable"||name=="β"','trace.len()==2u64'][mode]
            tests+=['{','let trace:Vec<str>=[]','let got=java_ast.cw_analysis_gives_null(f,ids[..],src,{name=>trace.push(name.to_owned());'+body+'})',
                    'assert got=='+bol(cb['result']),'let want:Vec<str>='+arr(lit(x) for x in cb['trace']),'assert trace==want','}']
            vectors['gives_null']+=1;assertions+=2
        tests.append('}')
    tests+=['NATIVE_END','}']
checks=[]
for mode in ('vm','native'):
    d=out/mode;d.mkdir()
    for f in ('ast.blood','original_ast.blood','class_writer_analysis.blood'):shutil.copy2(src/f,d/f)
    if mode=='native':
        shutil.copy2(src/'parser_shim.c',d/'parser_shim.c');shutil.copytree(src/'vendor',d/'vendor')
        manifest=(src/'package.blood').read_text().replace('name: "hopper.java_ast"','name: "proof"').replace('version: "0.1.0",','version: "0.1.0",entry:"proof.main",toolchain:"0.0.29",')
    else:manifest='Package{name:"proof",version:"0.1.0",entry:"proof.main",toolchain:"0.0.29"}\n'
    (d/'package.blood').write_text(manifest)
    lines=[]
    for line in tests:
        if line=='NATIVE_BEGIN':lines.append('provide {java_ast.ParserC}{' if mode=='native' else '{')
        elif line=='NATIVE_END':lines.append('}')
        elif line=='NATIVE_PARSE':
            if mode=='native':lines+=['let .Ok(f)=java_ast.parse_java("Probe.java",source) else{assert false;return}','assert f==project']
            else:lines.append('let f=project')
        else:lines.append(line)
    (d/'main.blood').write_text('namespace proof.main\npub fn main(){}\n'+'\n'.join(lines)+'\n')
    for cmd in [['--all-errors','check'],['test','--engine',mode]]:
        res=run([a.blood,*cmd],d);res['mode']=mode;checks.append(res);print(mode,cmd,res['stdout'].strip(),flush=True)
result={'scope':'All nine actual original Wave17 full-core Tree-sitter cursor analysis roots, exact source and vendor hashes verified. Actual production class_writer_analysis copied byte-for-byte, original_ast adapters and native C parser unchanged. Native complete original projection equality; VM pure replay. Owned BTreeSet contents and exact original callback order/short-circuit trace compared.',
 'original_receipt':str(receipt.relative_to(root)),'original_receipt_sha256':hashlib.sha256(receipt.read_bytes()).hexdigest(),
 'production_source_sha256':hashlib.sha256((src/'class_writer_analysis.blood').read_bytes()).hexdigest(),
 'vectors_by_function':vectors,'comparison_vectors':sum(vectors.values()),'previous_production_vectors':sum(vectors[n] for n in ('root','change','changed','declared')),'new_nullable_vectors':sum(vectors[n] for n in ('gives','nulls','nullable','gives_null','leaves')),'native_assertions':assertions,'vm_assertions':assertions-2*len(actual['cases']),'checks':checks}
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print(result['comparison_vectors'],'vectors',flush=True)
