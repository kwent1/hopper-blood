#!/usr/bin/env python3
"""Compare original retained-code byte scanners and ordered text assembly, including borrowed output."""
import argparse, collections, hashlib, json, os, random, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('assistant','upstream','blood','cargo','out'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--target',type=Path)
p.add_argument('--reuse-oracle',type=Path)
a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=False);b=w/'blood';b.mkdir()
def run(argv,**kw):
    r=subprocess.run([str(x) for x in argv],capture_output=True,text=True,timeout=420,**kw)
    if r.returncode:raise RuntimeError(r.stdout[-5000:]+'\n'+r.stderr[-14000:])
    return r
def lit(s,blood=False):
    return '"'+''.join('\\'+c if c in ('"','\\') else '\\u{'+format(ord(c),'x')+'}' if ord(c)<32 or ord(c)>=127 else '$$' if blood and c=='$' else c for c in s)+'"'
names=['arguments','placed','change_kept','with'];records={};sources={}
for name in names:
    path='core/src/convert/classes/'+('game.rs' if name=='with' else 'writer.rs')
    r=json.loads(run([a.assistant,'draft',a.upstream,path,name,'proof.m_'+name]).stdout)
    assert r['draft']['status']=='draft' and r['draft'].get('aggregate_evidence'),(name,r['draft']['issues'])
    records[name]=r;(b/('m_'+name+'.blood')).write_text(r['draft']['blood'])
    for ev in r['draft']['aggregate_evidence']:
        k=(ev['path'],ev['symbol']);assert k not in sources or sources[k]==ev['source'];sources[k]=ev['source']
        assert ev['source'] in (a.upstream/ev['path']).read_text(),k
rust=w/'rust';rust.mkdir()
for f in ('Cargo.toml','Cargo.lock'):shutil.copy2(a.upstream/f,rust/f)
for d in ('core','cli','server','web'):shutil.copytree(a.upstream/d,rust/d,ignore=shutil.ignore_patterns('target','.git'))
game=rust/'core/src/convert/classes/game.rs'
game.write_text(game.read_text()+'''
#[cfg(test)]
pub(super) fn wave16_with(values:&[(&str,String)],code:&str)->String{with(values,code)}
''')
writer=rust/'core/src/convert/classes/writer.rs'
fixture=r'''
#[cfg(test)]
mod wave16_retained_proof{
use super::*;
use serde_json::{Value as Json,json};
#[test]
fn wave16_retained_oracle(){
    let inputs:Json=serde_json::from_str(include_str!("wave16-inputs.json")).unwrap();
    let mut output=Vec::new();
    for op in inputs.as_array().unwrap(){
        let args=op[1].as_array().unwrap();
        let s=|i:usize|args[i].as_str().unwrap();
        let result=match op[0].as_str().unwrap(){
            "arguments"=>json!(arguments(s(0))),
            "placed"=>json!(placed(s(0))),
            "change_kept"=>json!(change_kept(s(0),s(1))),
            "with"=>{
                let tuples=args[0].as_array().unwrap().iter().map(|v|(v[0].as_str().unwrap(),v[1].as_str().unwrap().to_string())).collect::<Vec<_>>();
                json!(super::super::game::wave16_with(&tuples,s(1)))
            },
            _=>panic!("unknown case")
        };
        output.push(result);
    }
    std::fs::write(std::env::var_os("HOPPER_RETAINED_PROOF_OUT").unwrap(),serde_json::to_vec(&output).unwrap()).unwrap();
}
}
'''
rng=random.Random(0x1616)
ops=[]
def add(n,*args):ops.append((n,list(args)))
# All Rust Unicode whitespace scalars, boundary non-whitespace, and astral UTF8
whitespace=[chr(i) for i in [9,10,11,12,13,32,0x85,0xa0,0x1680,*range(0x2000,0x200b),0x2028,0x2029,0x202f,0x205f,0x3000]]
weird=['','a','β','💛','\x00','\x01','\u200b','\ufeff','\u180e','$','a\nb','\\','"',"'",'(',')','[',']','{','}',',','::','self.']
for x in whitespace+weird:
    for s in [x,x+'a'+x,x+'β,💛'+x,','+x,x+',',x+'["x,y"]'+x+',z',x+'"'+x+'",k']:add('arguments',s)
args=['x,y','(a,b),c','[a,b],{c,d}','"a,b",z','"a\\"b,c",x','"a\\\\",k','"unterminated,x','"β💛,z",y','a,"b,\\",c",d',',,','),x,(,y','[(],k),z','a, (β), k','a,\x00,\x01','(a,[b,{c,d}]),e']
for x in args:add('arguments',x)
atoms=weird+whitespace+args
for i in range(420):
    s=''.join(rng.choice(atoms) for j in range(rng.randrange(0,9)));add('arguments',s)
for x in ['','a','A123','_','.','x._a.9','β','💛','a-b','a b','\x00','0','[]','x\\']:
    for inner in ['', 'a','[a]','a[b[c]]d','β💛','[','[a','a]','[]]','"]["','\x00','[\x01]']:
        add('placed',x+'['+inner+']tailβ');add('placed',x+'['+inner)
for i in range(300):add('placed',''.join(rng.choice(atoms) for j in range(rng.randrange(0,8))))
for x in weird:add('placed',x)
changes=['all.push(x)','all.push(self.x)','all.push(::x)','all.push(\x01x)','all.push(foo::name())','all.push()','all.push( a::b, c )','all.push(a::b,c,d)','all.push(a::b','a::b','a::b)','a::b(','all[x] = self.foo',
         'all[x] = ','all[x] = a::b','all[β] = ::','all[\x01]','all[self.x]','all[self.x] = foo','all[x] = self.a.path()','all[x] = &self.a.path()','all.push(self.x.path())','all.push(&self.x.path())','all.push(self.x.namespace())','all.push(self.x.trim_matches()','all.push(self.x.trim_matches() )',
         'all[x] = self.x.trim_matches(','all[self.x.trim_matches(] = y','all.push(self.x, &self.y.namespace())','all.push("self.x,y")','all.push(self.x,"a\\\"b,c")']
changes=list(dict.fromkeys(changes))
for x in changes+weird:
    for of in ['','hold','β💛','x\x00$']:add('change_kept',of,x)
for i in range(380):
    s=rng.choice(['all[','all.push(','self.','::',''])+''.join(rng.choice(atoms) for j in range(rng.randrange(0,8)))+rng.choice([')','] = x','',')tail'])
    add('change_kept',rng.choice(weird),s)
for i in range(180):
    vals=[(rng.choice(atoms),rng.choice(atoms)) for j in range(i%9)]
    add('with',vals,rng.choice(atoms))
# stable de-duplication
ops=list({json.dumps(x,ensure_ascii=False):x for x in ops}.values())
(writer.parent/'wave16-inputs.json').write_text(json.dumps(ops,ensure_ascii=False))
writer.write_text(writer.read_text()+fixture)
env=dict(os.environ,HOPPER_RETAINED_PROOF_OUT=str(w/'oracle.json'))
if a.target:env['CARGO_TARGET_DIR']=str(a.target)
if a.reuse_oracle:
    for f in [x for x in rust.rglob('*') if x.is_file()]:
        prior=a.reuse_oracle/'rust'/f.relative_to(rust);assert prior.is_file() and prior.read_bytes()==f.read_bytes(),f
    shutil.copy2(a.reuse_oracle/'oracle.json',w/'oracle.json')
    oracle_stdout='Reused successful actual full-core oracle after exact equality of every Rust file and JSON input.'
else:
    proof=run([a.cargo,'test','--offline','--locked','--manifest-path',rust/'Cargo.toml','-p','hopper-core','--features','convert','--lib','wave16_retained_oracle','--','--nocapture'],env=env)
    oracle_stdout=proof.stdout
print('original full-core retained text oracle passed',flush=True)
results=json.load(open(w/'oracle.json'));assert len(ops)==len(results)
tests=[];cases=[];assertions=0
for i,((name,args),expected) in enumerate(zip(ops,results)):
    ns='proof.m_'+name;v='v'+str(i%24)
    if i%24==0:tests.append('test "retained '+str(i//24)+'" {')
    # Bind input strings so compiler lender checks the exact live original input, not a static literal.
    if name in ('arguments','placed'):
        tests.append('let s'+v+'='+lit(args[0],True))
        tests.append('let '+v+'='+ns+'.'+name+'(s'+v+')')
        if name=='arguments':
            tests.append('assert '+v+'.len()=='+str(len(expected))+'u64');assertions+=1
            for j,s in enumerate(expected):tests.append('assert '+v+'['+str(j)+'u64]=='+lit(s,True));assertions+=1
        elif expected is None:tests.append('assert '+v+' is .None');assertions+=1
        else:
            tests.append('let .Some((a'+v+',b'+v+',c'+v+'))='+v+' else {assert false;return}')
            for n,s in zip('abc',expected):tests.append('assert '+n+v+'=='+lit(s,True));assertions+=1
            assertions+=1
    elif name=='change_kept':
        tests.append('let '+v+'='+ns+'.'+name+'('+','.join(lit(s,True) for s in args)+')')
        if expected is None:tests.append('assert '+v+' is .None')
        else:tests.append('assert '+v+' is .Some(out'+v+') && out'+v+'=='+lit(expected,True))
        assertions+=1
    else:
        tests.append('let in'+v+':Vec<(str,str)>=['+','.join('('+lit(n,True)+','+lit(s,True)+')' for n,s in args[0])+']')
        tests.append('assert '+ns+'.'+name+'(in'+v+'[..],'+lit(args[1],True)+')=='+lit(expected,True));assertions+=1
    cases.append({'function':name,'input':args,'expected':expected})
    if i%24==23 or i==len(ops)-1:tests.append('}')
(b/'main.blood').write_text('namespace proof.main\npub fn main(){}\n'+'\n'.join(tests)+'\n')
(b/'package.blood').write_text('Package{name:"proof",version:"0.1.0",entry:"proof.main",toolchain:"0.0.29"}\n')
checks=[]
for cmd in [['--all-errors','check'],['test','--engine','vm'],['test','--engine','native']]:
    res=run([a.blood,*cmd],cwd=b);print(cmd,res.stdout.strip(),flush=True);checks.append({'command':cmd,'stdout':res.stdout,'stderr':res.stderr})
# Compiler must reject attempts to return either borrowed container past its input lender.
negative=w/'lender_negative';negative.mkdir()
for f in ('package.blood','m_arguments.blood','m_placed.blood'):shutil.copy2(b/f,negative/f)
(negative/'main.blood').write_text('''namespace proof.main
pub fn main(){}
priv fn illegal_arguments()->Vec<view str>{
    let source="a,b".clone()
    proof.m_arguments.arguments(source)
}
priv fn illegal_placed()->Option<(view str,view str,view str)>{
    let source="a[0] = 1".clone()
    proof.m_placed.placed(source)
}
''')
bad=subprocess.run([str(a.blood),'--all-errors','check'],cwd=negative,capture_output=True,text=True,timeout=120)
diagnostic=bad.stdout+'\n'+bad.stderr
assert bad.returncode and diagnostic.count('rejected view_escapes')==2 and all(x in diagnostic for x in ('illegal_arguments','illegal_placed')),diagnostic
(w/'results.json').write_text(json.dumps({'records':records,'original_sources':[{'path':f,'symbol':n,'source':s} for (f,n),s in sources.items()],'scope':'Actual full Rust core private original functions, exact ordered returned strings and Option state; Blood borrowing scanners return views whose lifetime is explicitly tied to the input.','oracle_cargo_stdout':oracle_stdout,'cases':cases,'comparison_vectors':len(ops),'vectors_by_function':dict(collections.Counter(n for n,_ in ops)),'observed_assertions':assertions,'checks':checks,'lender_negative':{'command':['--all-errors','check'],'status':bad.returncode,'stdout':bad.stdout,'stderr':bad.stderr,'expected_refusals':2},'oracle_sha256':hashlib.sha256((w/'oracle.json').read_bytes()).hexdigest()},ensure_ascii=False,separators=(',',':'))+'\n')
print('vectors',len(ops),'assertions',assertions)
