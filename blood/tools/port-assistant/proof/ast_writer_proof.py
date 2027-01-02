#!/usr/bin/env python3
"""Actual original Writer AST helpers against the production Blood Java AST projection."""
import argparse,collections,hashlib,json,os,random,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('assistant','upstream','blood','cargo','out'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--target',type=Path);p.add_argument('--reuse-oracle',type=Path);p.add_argument('--oracle-only',action='store_true')
a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=False);b=w/'blood';b.mkdir()
def run(argv,**kw):
    r=subprocess.run([str(x) for x in argv],capture_output=True,text=True,timeout=480,**kw)
    if r.returncode:raise RuntimeError(r.stdout[-7000:]+'\n'+r.stderr[-15000:])
    return r
def lit(s):
    return '"'+''.join('\\'+c if c in ('"','\\') else '\\u{'+format(ord(c),'x')+'}' if ord(c)<32 or ord(c)>=127 else '$$' if c=='$' else c for c in s)+'"'
def arr(xs):return '['+','.join(xs)+']'
def u(x):return str(x)+'u64'
def bol(x):return 'true' if x else 'false'
def opt_u(x):return '.None' if x is None else '.Some('+u(x)+')'
def opt_change(x):return '.None' if x is None else '.Some(('+u(x[0])+','+bol(x[1])+'))'
names=['gives','nulls','nullable','gives_null','root','change','changed','declared','leaves'];records={};sources={}
for name in ([] if a.oracle_only else names):
    path='core/src/convert/classes/writer.rs'
    r=json.loads(run([a.assistant,'draft',a.upstream,path,name,'proof.m_'+name]).stdout)
    assert r['draft']['status']=='draft' and r['draft'].get('aggregate_evidence'),(name,r['draft']['issues'])
    records[name]=r;(b/('m_'+name+'.blood')).write_text(r['draft']['blood'])
    for ev in r['draft']['aggregate_evidence']:
        k=(ev['path'],ev['symbol']);assert k not in sources or sources[k]==ev['source'];sources[k]=ev['source']
        assert ev['source'] in (a.upstream/ev['path']).read_text(),k
rust=w/'rust';rust.mkdir()
for f in ('Cargo.toml','Cargo.lock'):shutil.copy2(a.upstream/f,rust/f)
for d in ('core','cli','server','web'):shutil.copytree(a.upstream/d,rust/d,ignore=shutil.ignore_patterns('target','.git'))
writer=rust/'core/src/convert/classes/writer.rs'
fixture=r'''
#[cfg(test)]
mod wave17_ast_writer{
use super::*;
use crate::convert::parser;
use serde_json::{Value as Json,json};
fn collect<'t>(node:Node<'t>,parent:Option<usize>,field:Option<&str>,out:&mut Vec<Node<'t>>,projection:&mut Vec<Json>)->usize{
    let i=out.len();out.push(node);
    projection.push(json!({"kind":node.kind(),"start":node.start_byte(),"end":node.end_byte(),"parent":parent,"field":field,
        "children":[],"named":node.is_named(),"extra":node.is_extra(),"error":node.is_error(),"missing":node.is_missing(),"has_error":node.has_error()}));
    let mut cursor=node.walk();let mut links=Vec::new();
    if cursor.goto_first_child(){loop{
        links.push(collect(cursor.node(),Some(i),cursor.field_name(),out,projection));
        if !cursor.goto_next_sibling(){break}
    }}
    projection[i]["children"]=json!(links);i
}
#[test]
fn wave17_ast_oracle(){
    let inputs:Vec<String>=serde_json::from_str(include_str!("wave17-inputs.json")).unwrap();
    let mut output=Vec::new();
    for source in inputs{
        let tree=parser().parse(&source,None).unwrap();let mut nodes=Vec::new();let mut projection=Vec::new();collect(tree.root_node(),None,None,&mut nodes,&mut projection);
        let ids=nodes.iter().enumerate().map(|(i,n)|(n.id(),i)).collect::<BTreeMap<_,_>>();
        assert_eq!(ids.len(),nodes.len());
        let ix=|n:Node|ids[&n.id()];
        let mut single=Vec::new();
        for &node in &nodes{
            let ch=change(node,&source).map(|(to,all)|(ix(to),all));
            single.push(json!({"kind":node.kind(),"start":node.start_byte(),"end":node.end_byte(),"parent":node.parent().map(ix),
                "gives":gives(node),"nulls":nulls(node,&source),"root":ix(root(node)),"change":ch,"leaves":leaves(node)}));
        }
        let all=(0..nodes.len()).collect::<Vec<_>>();
        let named=all.iter().copied().filter(|&i|nodes[i].is_named()).collect::<Vec<_>>();
        let reverse=all.iter().copied().rev().collect::<Vec<_>>();
        let odds=all.iter().copied().filter(|&i|i%2==1).collect::<Vec<_>>();
        let returns=all.iter().copied().filter(|&i|nodes[i].kind()=="return_statement").collect::<Vec<_>>();
        let repeated=returns.iter().chain(returns.iter().rev()).copied().collect::<Vec<_>>();
        let sub=vec![all,named,reverse,odds,returns,repeated,vec![]];
        let mut sets=Vec::new();
        for (i,selection) in sub.iter().enumerate(){
            let selected=selection.iter().map(|&n|nodes[n]).collect::<Vec<_>>();
            let sources=[source.as_str(),"é💛x",""];
            let src=sources[if i==3{1}else if i==6{2}else{0}];
            let mut callbacks=Vec::new();
            for mode in 0..4{
                let trace=std::cell::RefCell::new(Vec::new());
                let missing=|s:&str|{trace.borrow_mut().push(s.to_string());match mode{0=>false,1=>true,2=>s=="x"||s=="nullable"||s=="β",_=>trace.borrow().len()==2}};
                let result=gives_null(&selected,src,&missing);
                callbacks.push(json!({"mode":mode,"result":result,"trace":trace.into_inner()}));
            }
            sets.push(json!({"selection":selection,"src":src,"nullable":nullable(&selected,src),"declared":declared(&selected,src),
                "changed_whole":changed(&selected,src,true),"changed_inside":changed(&selected,src,false),"callbacks":callbacks}));
        }
        output.push(json!({"projection":{"path":"Probe.java","text":source,"root":0,"nodes":projection},"source":source,"single":single,"sets":sets}));
    }
    std::fs::write(std::env::var_os("HOPPER_AST_WRITER_OUT").unwrap(),serde_json::to_vec(&output).unwrap()).unwrap();
}
}
'''
rng=random.Random(0x1717)
snippets=[
'', 'class Empty{}',
'class N { Object x=null, y; Object β; Object f(boolean b){ Object z=(b ? /*extra*/ x : (null)); if(z==null) z=new Object(); if(null!=x) x=null; if((y)==null) y=(b?x:null); return (this.x); } }',
'class N { Object f(boolean b){if(b)return x; return this.nullable;} Object g(){return other.x;} Object h(){return null;} Object k(){return ((true)?(false?null:x):y);} }',
'class N { Object f(){return a;return β;return this.x;return this.nullable;return other.x;} }',
'class A { void f(){ a++; ++b; c--; --d; a[0]++; a[(x)][2]=v; (a)[i] += 2; this.field=x; obj.field++; ((a))[0][x]=null; } }',
'class A { void f(){ list.add(x); list.iterator().remove(); list.get(x).clear(); list.get(i).toString(); foo(); this.list.addFirst(x); (list).set(1, x); arr[0].put(k,v); ((obj.field)).sort(); } }',
'class A { void f(Object x,int y){ for(int i:xs){Object x=null;continue;} try{throw e;}catch(Exception e){return;} { { return; } /*end*/ } } }',
'class A { void f(){ while(ok) {break;} if(ok){return;} else{throw e;} { // comment\n } {throw e;/*tail*/} } }',
'class A{Object f(){return true?((null)):x;}void g(){Object a,b=null,c=x; a==null; a!=null; a> null; null == a; a = null; a += null;}}',
'class A{void m(){ list.add(1); list.addAll(1); list.addFirst(1); list.addLast(1); list.append(1); list.clear(); list.compute(1,null); list.computeIfAbsent(1,null); list.delete(1,2); list.deleteCharAt(1); list.insert(1,2); list.merge(1,2,null); list.put(1,2); list.putAll(1); list.putIfAbsent(1,2); list.remove(1); list.removeAll(1); list.removeFirst(); list.removeIf(1); list.removeLast(); list.replaceAll(1); list.retainAll(1); list.reverse(); list.set(1,2); list.setLength(1); list.sort(1); list.contains(1); list.get(1); list.notChange();}}',
'class A { void m(){Object é=null; Object 💛=null; x == ; int y = ; list.(; return ( ; }',
'class A { Object f(){ if (x==null) ; return this.β; } /*💛*/ }',
'class A{void f(){ ((a)).add(x); (a[0]).add(x); fn().add(x); a().b().remove();}}',
'class A { Object f(){ return x; return y; return this.z; return this.x; } }',
'class A { void m(){ for (int x: xs) { } try{ }catch(Exception x){ } } }',
'class A { void m(){ if(x==null){ } if(y==null){ } if(x==null){ } String β=null; } }',
'class A{Object f(){return (/*first*/ null /*last*/);}}',
'class A{void f(){ {return;/*trailing extra*/} {return;{} } }}',
'class A { void f(){ Object x = b ? null : c ? (null) : y; a[b[c]] = x; } }',
]
atoms=['x','null','(null)','((x))','true ? null : y','false ? x : (true ? null : y)','this.x','other.x','β','a[0]','a[b[1]]']
stmts=['x = {e};','int y={e};','if(x == {e}) x=null;','if({e} != y) y=x;','return {e};','list.add({e});','arr[0] = {e};','a[1]++;','continue;','throw e;','{return x;}','/*comment*/']
for i in range(8):
    body=' '.join(rng.choice(stmts).replace('{e}',rng.choice(atoms)) for _ in range(10))
    snippets.append('class Probe'+str(i)+'{Object f(Object x){'+body+'}}')
(writer.parent/'wave17-inputs.json').write_text(json.dumps(snippets,ensure_ascii=False))
writer.write_text(writer.read_text()+fixture)
env=dict(os.environ,HOPPER_AST_WRITER_OUT=str(w/'oracle.json'),CARGO_BUILD_JOBS='1')
if a.target:env['CARGO_TARGET_DIR']=str(a.target)
if a.reuse_oracle:
    for f in [x for x in rust.rglob('*') if x.is_file()]:
        prior=a.reuse_oracle/'rust'/f.relative_to(rust);assert prior.is_file() and prior.read_bytes()==f.read_bytes(),f
    shutil.copy2(a.reuse_oracle/'oracle.json',w/'oracle.json')
    oracle_stdout='Reused actual successful full-core oracle only after exact equality of every copied source and inputs.'
else:
    r=run([a.cargo,'test','--offline','--locked','--manifest-path',rust/'Cargo.toml','-p','hopper-core','--features','convert','--lib','wave17_ast_oracle','--','--nocapture'],env=env);oracle_stdout=r.stdout
print('original full-core AST oracle passed',flush=True)
if a.oracle_only:raise SystemExit(0)
data=json.load(open(w/'oracle.json'));assert len(data)==len(snippets)
# Real production AST implementation + C sources, exactly copied, not a surrogate DTO.
orig=a.upstream/'blood/java-ast'
for f in ('ast.blood','parser_shim.c'):shutil.copy2(orig/f,b/f)
shutil.copytree(orig/'vendor',b/'vendor')
manifest=(orig/'package.blood').read_text().replace('name: "hopper.java_ast"','name: "proof"').replace('version: "0.1.0",','version: "0.1.0", entry: "proof.main", toolchain: "0.0.29",')
(b/'package.blood').write_text(manifest)
tests=[];vectors=collections.Counter();assertions=0
for i,entry in enumerate(data):
    tests.extend([f'test "actual tree {i}" {{','provide { java_ast.ParserC } {',
        'let source='+lit(entry['source']),'let .Ok(f)=java_ast.parse_java("Probe.java",source) else {assert false;return}',
        'let project=std.json.decode<java_ast.AstFile>('+lit(json.dumps(entry['projection'],ensure_ascii=False,separators=(',',':')))+')?',
        'assert f==project','assert f.nodes.len()=='+u(len(entry['single']))])
    assertions+=3
    single=entry['single']
    # Literal arrays only; the runtime loops execute each original observation against the same real Tree-sitter tree.
    tests.append('let expected:Vec<(str,u64,u64,Option<u64>,bool,bool,u64,Option<(u64,bool)>,bool)>='+arr('('+','.join([lit(n['kind']),u(n['start']),u(n['end']),opt_u(n['parent']),bol(n['gives']),bol(n['nulls']),u(n['root']),opt_change(n['change']),bol(n['leaves'])])+')' for n in single))
    tests += ['for n in 0u64..expected.len(){','let (k,a,b,p,g,z,r,c,l)=expected[n]',
      'assert f.nodes[n].kind==k&&f.nodes[n].start==a&&f.nodes[n].end==b&&f.nodes[n].parent==p',
      'assert proof.m_gives.gives(f,n)==g','assert proof.m_nulls.nulls(f,n,source)==z','assert proof.m_root.root(f,n)==r','assert proof.m_change.change(f,n,source)==c','assert proof.m_leaves.leaves(f,n)==l','}']
    assertions+=6*len(single)
    for n in ('gives','nulls','root','change','leaves'):vectors[n]+=len(single)
    for j,part in enumerate(entry['sets']):
        v=str(j)
        tests+=['{','let ids:Vec<u64>='+arr(u(n) for n in part['selection']),'let src='+lit(part['src'])]
        for name,expected_name,extra in [('nullable','nullable',''),('declared','declared',''),('changed','changed_whole',',true'),('changed','changed_inside',',false')]:
            tests+=['{','let got=proof.m_'+name+'.'+name+'(f,ids[..],src'+extra+')','let want:Vec<str>='+arr(lit(s) for s in part[expected_name]),'assert got.len()==want.len()','for j in 0u64..want.len(){assert got[j]==want[j]}','}']
            vectors[name]+=1;assertions+=1+len(part[expected_name])
        for cb in part['callbacks']:
            mode=cb['mode'];body=['false','true','name=="x"||name=="nullable"||name=="β"','trace.len()==2u64'][mode]
            tests+=['{','let trace:Vec<str>=[]','let result=proof.m_gives_null.gives_null(f,ids[..],src,{name=>trace.push(name.to_owned());'+body+'})',
                'assert result=='+bol(cb['result']),'let want:Vec<str>='+arr(lit(s) for s in cb['trace']),'assert trace==want','}']
            vectors['gives_null']+=1;assertions+=2
        tests.append('}')
    tests+=['}','}']
(b/'main.blood').write_text('namespace proof.main\npub fn main(){}\n'+'\n'.join(tests)+'\n')
# VM cannot execute extern C host effects. Replay the exact original
# Tree-sitter cursor projection in the actual AstFile layout; native also
# independently parses the same input and checks the entire projection.
v=w/'vm';v.mkdir()
for f in b.glob('*.blood'):
    if f.name not in ('main.blood','package.blood'):shutil.copy2(f,v/f.name)
(v/'package.blood').write_text('Package{name:"proof",version:"0.1.0",entry:"proof.main",toolchain:"0.0.29"}\n')
pure=[]
for line in tests:
    if line=='provide { java_ast.ParserC } {':pure.append('{')
    elif line.startswith('let .Ok(f)=java_ast.parse_java'):continue
    elif line=='assert f==project':pure.append('let f=project')
    else:pure.append(line)
(v/'main.blood').write_text('namespace proof.main\npub fn main(){}\n'+'\n'.join(pure)+'\n')
checks=[]
for directory,cmd in [(b,['--all-errors','check']),(v,['--all-errors','check']),(v,['test','--engine','vm']),(b,['test','--engine','native'])]:
    r=run([a.blood,*cmd],cwd=directory);print(directory.name,cmd,r.stdout.strip(),flush=True);checks.append({'directory':directory.name,'command':cmd,'stdout':r.stdout,'stderr':r.stderr})
# The three source-name containers must not escape the actual input lender.
negative=w/'lender_negative';negative.mkdir()
for f in ('package.blood','ast.blood','m_nullable.blood','m_changed.blood','m_declared.blood'):shutil.copy2(v/f,negative/f)
(negative/'main.blood').write_text('''namespace proof.main
pub fn main(){}
priv fn illegal_nullable(f:java_ast.AstFile,ids:[u64])->Vec<view str>{
    let source="x".clone()
    proof.m_nullable.nullable(f,ids,source)
}
priv fn illegal_changed(f:java_ast.AstFile,ids:[u64])->Vec<view str>{
    let source="x".clone()
    proof.m_changed.changed(f,ids,source,true)
}
priv fn illegal_declared(f:java_ast.AstFile,ids:[u64])->Vec<view str>{
    let source="x".clone()
    proof.m_declared.declared(f,ids,source)
}
''')
bad=subprocess.run([str(a.blood),'--all-errors','check'],cwd=negative,capture_output=True,text=True,timeout=120)
diagnostic=bad.stdout+'\n'+bad.stderr
assert bad.returncode and diagnostic.count('rejected view_escapes')==3 and all(x in diagnostic for x in ('illegal_nullable','illegal_changed','illegal_declared')),diagnostic
(w/'results.json').write_text(json.dumps({'records':records,'original_sources':[{'path':f,'symbol':n,'source':s} for (f,n),s in sources.items()],'scope':'Full original core private Writer AST helper calls; actual production Blood Tree-sitter C bridge parsed the same Java and compared each preorder identity/output; source-lender sets retain borrowed views; callback returns and exact invocation trace compared.','oracle_cargo_stdout':oracle_stdout,'cases':data,'comparison_vectors':sum(vectors.values()),'vectors_by_function':dict(vectors),'observed_assertions':assertions,'vm_observed_assertions':assertions-2*len(data),'checks':checks,'lender_negative':{'command':['--all-errors','check'],'status':bad.returncode,'stdout':bad.stdout,'stderr':bad.stderr,'expected_refusals':3},'oracle_sha256':hashlib.sha256((w/'oracle.json').read_bytes()).hexdigest()},ensure_ascii=False,separators=(',',':'))+'\n')
print('vectors',sum(vectors.values()),'assertions',assertions)
