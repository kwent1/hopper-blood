#!/usr/bin/env python3
"""Full original Writer expression graph differential, actual method table and retained context."""
import argparse, hashlib, json, os, random, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('assistant','upstream','blood','cargo','out'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--target',type=Path)
p.add_argument('--reuse-oracle',type=Path)
p.add_argument('--methods',nargs='+',default=['same','shift','shown','has_method','join','formatted'])
a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=False);b=w/'blood';b.mkdir()
def run(argv,**kw):
    r=subprocess.run([str(x) for x in argv],capture_output=True,text=True,timeout=360,**kw)
    if r.returncode:raise RuntimeError(r.stdout[-5000:]+'\n'+r.stderr[-10000:])
    return r
def lit(s,blood=False):
    return '"'+''.join('\\'+c if c in ('"','\\') else '\\u{'+format(ord(c),'x')+'}' if ord(c)<32 or ord(c)>=127 else '$$' if blood and c=='$' else c for c in s)+'"'
names=a.methods
records={};sources={}
for name in names:
    r=json.loads(run([a.assistant,'draft',a.upstream,'core/src/convert/classes/writer.rs','Writer::'+name,'proof.m_'+name]).stdout)
    assert r['draft']['status']=='draft' and r['draft'].get('aggregate_evidence'),(name,r['draft']['issues'])
    records[name]=r;(b/('m_'+name+'.blood')).write_text(r['draft']['blood'])
    for ev in r['draft']['aggregate_evidence']:
        k=(ev['path'],ev['symbol']);assert k not in sources or sources[k]==ev['source'];sources[k]=ev['source']
        assert ev['source'] in (a.upstream/ev['path']).read_text(),k
rust=w/'rust';rust.mkdir()
for f in ('Cargo.toml','Cargo.lock'):shutil.copy2(a.upstream/f,rust/f)
for d in ('core','cli','server','web'):shutil.copytree(a.upstream/d,rust/d,ignore=shutil.ignore_patterns('target','.git'))
own_file=rust/'core/src/convert/own.rs'
own_file.write_text(own_file.read_text()+'''
#[cfg(test)]
pub(super) fn wave14_method_keys(own:&Own<'_>)->Vec<Vec<String>>{
    own.classes.iter().map(|c|c.methods.keys().map(|s|s.to_string()).collect()).collect()
}
''')
writer=rust/'core/src/convert/classes/writer.rs'
fixture=r'''
#[cfg(test)]
mod wave14_expression_proof{
use super::*;
use crate::convert::{parser,own::{Own,Source,wave14_method_keys}};
use super::super::{All,Info,Shape};
use serde_json::{Value as Json,json};
fn ty(t:&Ty)->String {
    use super::super::Ty::*;
    match t {
        Byte=>"Byte".into(),Short=>"Short".into(),Int=>"Int".into(),Long=>"Long".into(),Float=>"Float".into(),Double=>"Double".into(),Bool=>"Bool".into(),Str=>"Str".into(),Builder=>"Builder".into(),
        Enum(n)=>format!("Enum({n})"),Value(n)=>format!("Value({n})"),
        List(x)=>format!("List({})",ty(x)),Array(x)=>format!("Array({})",ty(x)),Set(x)=>format!("Set({})",ty(x)),Map(k,v)=>format!("Map({},{})",ty(k),ty(v)),Maybe(x)=>format!("Maybe({})",ty(x)),Game(g)=>format!("Game({g:?})")
    }
}
    fn decode_ty(v:&serde_json::Value)->Ty{
        let n=v[0].as_str().unwrap();let cs=v[1].as_array().unwrap();
        let b=|i:usize|Box::new(decode_ty(&cs[i]));
        match n{
            "Byte"=>Ty::Byte,"Short"=>Ty::Short,"Int"=>Ty::Int,"Long"=>Ty::Long,"Float"=>Ty::Float,"Double"=>Ty::Double,"Bool"=>Ty::Bool,"Str"=>Ty::Str,"Builder"=>Ty::Builder,
            "Enum"=>Ty::Enum(cs[0][0].as_str().unwrap().parse().unwrap()),"Value"=>Ty::Value(cs[0][0].as_str().unwrap().parse().unwrap()),
            "List"=>Ty::List(b(0)),"Array"=>Ty::Array(b(0)),"Set"=>Ty::Set(b(0)),"Map"=>Ty::Map(b(0),b(1)),"Maybe"=>Ty::Maybe(b(0)),
            "Game"=>Ty::Game(match cs[0][0].as_str().unwrap(){
                "Pos"=>Game::Pos,"Chunk"=>Game::Chunk,"Vec"=>Game::Vec,"Direction"=>Game::Direction,"Id"=>Game::Id,"Text"=>Game::Text,"Graphics"=>Game::Graphics,"Pose"=>Game::Pose,"Font"=>Game::Font,"Client"=>Game::Client,"Window"=>Game::Window,_=>panic!("unknown game")
            }),_=>panic!("unknown type")
        }
    }
fn form(s:&str)->Form{match s{"New"=>Form::New,"Kept"=>Form::Kept,"Lent"=>Form::Lent,"Read"=>Form::Read,_=>panic!("unknown form")}}
fn ex(v:&Json)->Ex{Ex{code:v[0].as_str().unwrap().into(),ty:decode_ty(&v[1]),tight:v[2].as_u64().unwrap() as u8,form:form(v[3].as_str().unwrap()),literal:v[4].as_bool().unwrap()}}
fn rex(r:Res<Ex>)->Json{match r{Ok(x)=>json!({"ok":[x.code,ty(&x.ty),x.tight,format!("{:?}",x.form),x.literal]}),Err(e)=>json!({"err":e})}}
fn rtext(r:Res<String>)->Json{match r{Ok(x)=>json!({"ok":x}),Err(e)=>json!({"err":e})}}
#[test]
fn wave14_expression_oracle(){
    let inputs:Json=serde_json::from_str(include_str!("wave14-inputs.json")).unwrap();
    let first="class Probe { public String toString(){return \"x\";} void alpha(){} }";
    let second="class Other { void beta(){} }";
    let third="class Third { void alpha(){} void gamma(){} public String toString(){return \"y\";} }";
    let files=[
        Source{path:"Probe.java",text:first,tree:parser().parse(first,None).unwrap()},
        Source{path:"Other.java",text:second,tree:parser().parse(second,None).unwrap()},
        Source{path:"Third.java",text:third,tree:parser().parse(third,None).unwrap()},
    ];
    let own=Own::new(&files,vec![Default::default(),Default::default(),Default::default()],&BTreeSet::new());
    let keys=wave14_method_keys(&own);
    assert_eq!(keys.len(),3);
    let infos=(0..keys.len()).map(|_|Info{shape:Shape::Object,record:false,whole:false,plain:true,fields:vec![],methods:vec![],values:vec![]}).collect::<Vec<_>>();
    let all=All{own:&own,classes:infos,methods:vec![]};
    let mut w=Writer::new(&all,0,&[]);
    let mut output=Vec::new();
    for op in inputs["ops"].as_array().unwrap(){
        let ctx=&inputs["contexts"][op[1].as_u64().unwrap() as usize];
        w.vars.clear();w.changed.clear();
        for v in ctx[0].as_array().unwrap(){w.vars.insert(v[0].as_str().unwrap(),Var{rust:v[1].as_str().unwrap().into(),ty:Ty::Game(Game::Text),form:Form::Kept,there:false});}
        w.changed.extend(ctx[1].as_array().unwrap().iter().map(|x|x.as_str().unwrap()));
        let args=op[2].as_array().unwrap();
        let result=match op[0].as_str().unwrap(){
            "same"=>rex(w.same(&ex(&args[0]),&ex(&args[1]))),
            "shift"=>rex(w.shift(args[0].as_str().unwrap(),ex(&args[1]),ex(&args[2]))),
            "shown"=>rtext(w.shown(&ex(&args[0]))),
            "join"=>{let parts=args[0].as_array().unwrap().iter().map(ex).collect::<Vec<_>>();rex(w.join(&parts))},
            "formatted"=>{let rest=args[1].as_array().unwrap().iter().map(ex).collect::<Vec<_>>();rex(w.formatted(&ex(&args[0]),&rest))},
            "has_method"=>json!({"bool":w.has_method(args[0].as_u64().unwrap() as usize,args[1].as_str().unwrap())}),
            _=>panic!("unknown op")
        };
        output.push(result);
    }
    std::fs::write(std::env::var_os("HOPPER_EXPRESSION_PROOF_OUT").unwrap(),serde_json::to_vec(&json!({"keys":keys,"results":output})).unwrap()).unwrap();
}
}
'''
forms=['New','Kept','Lent','Read'];games=['Pos','Chunk','Vec','Direction','Id','Text','Graphics','Pose','Font','Client','Window']
types=['Byte','Short','Int','Long','Float','Double','Bool','Str','Builder','Enum(0)','Value(42)','Enum(18446744073709551615)']+['Game('+g+')' for g in games]+['List(Str)','Array(Int)','Set(Game(Id))','Map(Str,List(Value(9)))','Maybe(Int)','Maybe(Str)','Maybe(Array(Bool))','Maybe(Game(Graphics))','Maybe(Maybe(Map(Enum(1),Set(Short))))']
def parse_ty(s):
    ix=0
    def read():
        nonlocal ix
        st=ix
        while ix<len(s) and s[ix].isalnum():ix+=1
        n=s[st:ix];assert n;children=[]
        if ix<len(s) and s[ix]=='(':
            ix+=1
            while True:
                children.append(read())
                if s[ix]==')':ix+=1;break
                assert s[ix]==',';ix+=1
        return n,children
    t=read();assert ix==len(s);return t
def ty_code(s,ns=None):
    def f(t):
        n,cs=t;q=ns+'.Ty.' if ns else 'Ty::'
        box=lambda k:('Box.new<'+ns+'.Ty>('+f(k)+')') if ns else ('Box::new('+f(k)+')')
        if n in ('Enum','Value'):return q+n+'('+cs[0][0]+('u64' if ns else 'usize')+')'
        if n=='Game':return q+n+'('+((ns+'.Game.') if ns else 'Game::')+cs[0][0]+')'
        if n in ('List','Array','Set','Maybe','Map'):return q+n+'('+','.join(box(k) for k in cs)+')'
        assert not cs;return q+n
    return f(parse_ty(s))


contexts=[([],[]),([("a","x"),("z","text")],["a"]),([("a","x"),("z","text")],["z"]),([("a","x"),("z","text")],["missing"])]
rng=random.Random(0x5E014)
text=['','x','text','!v','(a+b)','a as i32','0','1','31','32','33','63','64','65','4294967295','4294967296','+31','-1','000032','-0','+','0x1','1_0',' 1','1 ','１','1.0','β','💛','a\n','\x00','$foo']
types=types+['Enum(1)','Enum(2)','Value(1)','Value(2)','Maybe(Enum(1))']
def make(i,t=None,c=None):
    return (rng.choice(text) if c is None else c,rng.choice(types) if t is None else t,[0,1,14,15,19,20,21,255][i%8],forms[i%4],bool(i//4%2))
def encode(e):
    code,t,tight,form,literal=e;return [code,parse_ty(t),tight,form,literal]
def bex(e,ns):
    code,t,tight,form,literal=e
    return ns+'.Ex{code:'+lit(code,True)+',ty:'+ty_code(t,ns)+',tight:'+str(tight)+'u8,form:'+ns+'.Form.'+form+',literal:'+str(literal).lower()+'}'
ops=[]
if 'same' in names:
    for i,t in enumerate(types):
        for j,u in enumerate(types):
            ops.append(('same',(i+j)%len(contexts),[make(i+j,t,text[(i*3+j)%len(text)]),make(i+j+3,u,text[(i+j*5)%len(text)])]))
        for j in range(8):ops.append(('same',j%len(contexts),[make(j,t,'x'),make(j+3,t,'text')]))
if 'shift' in names:
    for i,t in enumerate(['Byte','Short','Int','Long','Float','Double','Bool','Str','Game(Text)','Maybe(Int)']):
        for j,c in enumerate(text):
            for op in ['<<','>>','>>>','other']:
                ops.append(('shift',(i+j)%len(contexts),[op,make(i+j,t,'a as i32' if j%3==0 else 'x'),(c,types[(i+j)%len(types)],15,forms[i%4],True)]))
            if j%3==0:ops.append(('shift',i%len(contexts),['>>>',make(i,t),make(j,t,c)]))
if 'shown' in names:
    for i,t in enumerate(types):
        if t=='Enum(18446744073709551615)' or t=='Value(42)':continue
        # only actual original valid class index domain for Enum.
        for j in range(8):ops.append(('shown',j%len(contexts),[make(j,t,text[(i+j)%len(text)])]))
if 'has_method' in names:
    for i in range(3):
        for n in ['toString','alpha','beta','gamma','missing','','α','tostring']:ops.append(('has_method',0,[i,n]))
if 'join' in names:
    texts=['""','"alpha"','"a{b}"','"β💛"','"percent%quote"','"a\\b"','"unclosed','format!("a{} {}", x,y)','format!("a\\"{}", x)','format!("β{}")','format!("missing', 'format!("a\"b", z)','format!("a\\\"b", x)','format!("")','format!("x", f())','x','!v',['"a"'][0]]
    ops.append(('join',0,[[]]))
    for i,code in enumerate(texts):
        for form in forms:
            for tight in (0,20):
                e=(code,'Str',tight,form,False)
                ops += [('join',0,[[e]]),('join',0,[[e,('5','Int',20,'New',True),('"tail"','Str',20,'Lent',False)]])]
    for i,t in enumerate(['Byte','Short','Int','Long','Float','Double','Bool','Str','Builder','Enum(0)','Enum(1)','Enum(2)','Maybe(Str)','Maybe(Int)','Game(Id)','Game(Text)','List(Str)']):
        for j in range(6):
            ops.append(('join',0,[[make(j,t,text[(i+j)%len(text)]),('"end{ }"','Str',20,'Lent',False)]]))
    for i in range(80):
        parts=[make(i+j,rng.choice(['Str','Int','Long','Float','Enum(0)','Enum(1)','Maybe(Str)','Game(Id)']),rng.choice(texts)) for j in range(i%6)]
        ops.append(('join',0,[parts]))
if 'formatted' in names:
    formats=['','"','""','"%s"','"%d"','"%01d"','"%09d"','"%00d"','"%9d"','"%1s"','"%0s"','"%d %s"','"%s:%d"','"%%"','"%10%"','"%"','"%0"','"%q"','"{x}"','"β💛%s"','"%d%%"','"%% %s"','"x%d y"','"%"bad','"%%%"','"{}%03d"','"a%f"','"\x00%s"','"é%d"','"literal"','"%999d"']
    args=[[],[('x','Str',20,'Lent',False)],[('5','Int',20,'New',True)],[('5','Long',20,'New',True)],[('3.5','Float',20,'New',True)],[('id','Game(Id)',20,'New',False)],[('v','Enum(0)',20,'New',False)],[('v','Enum(1)',20,'New',False)],[('null','Maybe(Str)',20,'Lent',False)],[('a','Str',15,'Kept',False),('2','Short',20,'New',True)],[('1','Byte',20,'New',True),('b','Str',20,'Lent',False)]]
    for i,f in enumerate(formats):
        for j,rest in enumerate(args):
            ops.append(('formatted',0,[(f,'Str',20 if i%2==0 else 15,forms[j%4],False),rest]))
encoded=[]
for n,c,args in ops:
    if n=='same':e=[encode(args[0]),encode(args[1])]
    elif n=='shift':e=[args[0],encode(args[1]),encode(args[2])]
    elif n=='shown':e=[encode(args[0])]
    elif n=='has_method':e=args
    elif n=='join':e=[[encode(x) for x in args[0]]]
    elif n=='formatted':e=[encode(args[0]),[encode(x) for x in args[1]]]
    else:raise ValueError(n)
    encoded.append([n,c,e])
(writer.parent/'wave14-inputs.json').write_text(json.dumps({'contexts':contexts,'ops':encoded},ensure_ascii=False))
writer.write_text(writer.read_text()+fixture)
env=dict(os.environ,HOPPER_EXPRESSION_PROOF_OUT=str(w/'oracle.json'))
if a.target:env['CARGO_TARGET_DIR']=str(a.target)
if a.reuse_oracle:
    old=a.reuse_oracle
    # A previously completed original test may be reused only for identical
    # source tree, lockfile, private fixture and exact input bytes.
    for f in [p for p in rust.rglob('*') if p.is_file()]:
        prior=old/'rust'/f.relative_to(rust)
        assert prior.is_file() and prior.read_bytes()==f.read_bytes(),f
    shutil.copy2(old/'oracle.json',w/'oracle.json')
    oracle_cargo_stdout='Reused successful actual original full-core oracle after byte-identical copied source workspace and generated fixture/input comparison.'
else:
    proof=run([a.cargo,'test','--offline','--locked','--manifest-path',rust/'Cargo.toml','-p','hopper-core','--features','convert','--lib','wave14_expression_oracle','--','--nocapture'],env=env)
    oracle_cargo_stdout=proof.stdout
print('original full-core expression oracle passed',flush=True)
oracle=json.load(open(w/'oracle.json'));keys=oracle['keys'];results=oracle['results'];assert len(results)==len(ops)
tests=[];cases=[];assertions=0
for n in ('same','shift'):
    if n not in names:continue
    ns='proof.m_'+n
    tests.append('priv fn context_'+n+'(c:u64)->(std.BTreeSet<str>,std.BTreeMap<str,'+ns+'.Var>){')
    tests.append('let changed=std.BTreeSet.new<str>();let vars=std.BTreeMap.new<str,'+ns+'.Var>()')
    for i,(entries,changed) in enumerate(contexts):
        tests.append('if c=='+str(i)+'u64{')
        for k in changed:tests.append('changed.insert('+lit(k,True)+')')
        for k,v in entries:tests.append('vars.insert('+lit(k,True)+','+ns+'.Var{rust:'+lit(v,True)+',ty:'+ty_code('Game(Text)',ns)+',form:'+ns+'.Form.Kept,there:false})')
        tests.append('}')
    tests.append('(changed,vars)}')
tests.append('priv fn actual_keys()->Vec<std.BTreeSet<str>>{let rows:Vec<std.BTreeSet<str>>=[]')
for names_ in keys:
    tests.append('{let r=std.BTreeSet.new<str>()')
    for name in names_:tests.append('r.insert('+lit(name,True)+')')
    tests.append('rows.push(r)}')
tests.append('rows}')
for i,((name,c,args),expected) in enumerate(zip(ops,results)):
    ns='proof.m_'+name;v='v'+str(i%32)
    if i%32==0:tests.append('test "expression '+str(i//32)+'" {')
    if name in ('same','shift'):
        tests.append('    let (changed'+v+',vars'+v+')=context_'+name+'('+str(c)+'u64)')
        params=['changed'+v,'vars'+v]
        if name=='same':params += [bex(args[0],ns),bex(args[1],ns)]
        else:params += [lit(args[0],True),bex(args[1],ns),bex(args[2],ns)]
    else:
        tests.append('    let keys'+v+'=actual_keys()');params=['keys'+v]
        if name=='shown':params.append(bex(args[0],ns))
        elif name=='has_method':params += [str(args[0])+'u64',lit(args[1],True)]
        elif name in ('join','formatted'):
            items='parts'+v;values=args[0] if name=='join' else args[1]
            tests.append('    let '+items+':Vec<'+ns+'.Ex>=['+','.join(bex(x,ns) for x in values)+']')
            if name=='formatted':params.append(bex(args[0],ns))
            params.append(items)
        else:raise ValueError(name)
    tests.append('    let '+v+'='+ns+'.'+name+'('+','.join(params)+')')
    if 'ok' in expected and name in ('same','shift','join','formatted'):
        code,t,tight,form,literal=expected['ok'];x='e'+v
        tests.append('    let .Ok('+x+')='+v+' else {assert false;return}')
        tests += ['    assert '+x+'.code=='+lit(code,True),'    assert '+x+'.ty=='+ty_code(t,ns),'    assert '+x+'.tight=='+str(tight)+'u8','    assert '+x+'.form=='+ns+'.Form.'+form,'    assert '+x+'.literal=='+str(literal).lower()];assertions+=6
    elif 'bool' in expected:tests.append('    assert '+v+'=='+str(expected['bool']).lower());assertions+=1
    else:
        tag='ok' if 'ok' in expected else 'err';tests.append('    assert '+v+' is .'+tag.capitalize()+'(out'+v+') && out'+v+'=='+lit(expected[tag],True));assertions+=1
    cases.append({'method':name,'context':c,'input':args,'expected':expected})
    if i%32==31 or i==len(ops)-1:tests.append('}')
(b/'main.blood').write_text('namespace proof.main\npub fn main() {}\n'+'\n'.join(tests)+'\n')
(b/'package.blood').write_text('Package{name:"proof",version:"0.1.0",entry:"proof.main",toolchain:"0.0.29"}\n')
checks=[]
for cmd in [['--all-errors','check'],['test','--engine','vm'],['test','--engine','native']]:
    res=run([a.blood,*cmd],cwd=b);print(cmd,res.stdout.strip(),flush=True);checks.append({'command':cmd,'stdout':res.stdout,'stderr':res.stderr})
(w/'results.json').write_text(json.dumps({'records':records,'original_sources':[{'path':f,'symbol':n,'source':s} for (f,n),s in sources.items()],'scope':'Full original core, actual Writer/Own and real tree-sitter class method table projection.','contexts':contexts,'original_method_keys':keys,'oracle_cargo_stdout':oracle_cargo_stdout,'cases':cases,'comparison_vectors':len(ops),'observed_assertions':assertions,'checks':checks,'oracle_sha256':hashlib.sha256((w/'oracle.json').read_bytes()).hexdigest()},ensure_ascii=False,separators=(',',':'))+'\n')
print('vectors',len(ops),'assertions',assertions)
