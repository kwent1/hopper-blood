#!/usr/bin/env python3
"""Full original closed Writer operator/assignment graph differential with mutable output line comparison."""
import argparse, hashlib, json, os, random, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for k in ('assistant','upstream','blood','cargo','out'):p.add_argument('--'+k,type=Path,required=True)
p.add_argument('--target',type=Path)
p.add_argument('--reuse-oracle',type=Path)
p.add_argument('--methods',nargs='+',default=['operate','combined','combine_kept','combine','text'])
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
    path='core/src/convert/classes/'+('game.rs' if name=='text' else 'writer.rs')
    r=json.loads(run([a.assistant,'draft',a.upstream,path,'Writer::'+name,'proof.m_'+name]).stdout)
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
pub(super) fn wave15_method_keys(own:&Own<'_>)->Vec<Vec<String>>{
    own.classes.iter().map(|c|c.methods.keys().map(|s|s.to_string()).collect()).collect()
}
''')
writer=rust/'core/src/convert/classes/writer.rs'
fixture=r'''
#[cfg(test)]
mod wave15_operator_proof{
use super::*;
use crate::convert::{parser,own::{Own,Source,wave15_method_keys}};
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
fn state(w:&Writer<'_,'_,'_>)->Json{
    json!({"vars":w.vars.iter().map(|(n,v)|json!([n,v.rust,ty(&v.ty),format!("{:?}",v.form),v.there])).collect::<Vec<_>>(),"assigned":w.assigned,"changed":w.changed,
    "wraps":w.wraps,"left":w.left,"constructor":w.constructor,"outside":w.outside,"alone":w.alone,"missing":w.missing,
    "loops":w.loops,"this":w.this,"gives":w.gives.as_ref().map(ty),"needs":format!("{:?}",w.needs),"hook":w.hook.is_some()})
}
#[test]
fn wave15_operator_oracle(){
    let inputs:Json=serde_json::from_str(include_str!("wave15-inputs.json")).unwrap();
    let first="class Probe { public String toString(){return \"x\";} void alpha(){} }";
    let second="class Other { void beta(){} }";
    let third="class Third { void alpha(){} void gamma(){} public String toString(){return \"y\";} }";
    let files=[
        Source{path:"Probe.java",text:first,tree:parser().parse(first,None).unwrap()},
        Source{path:"Other.java",text:second,tree:parser().parse(second,None).unwrap()},
        Source{path:"Third.java",text:third,tree:parser().parse(third,None).unwrap()},
    ];
    let own=Own::new(&files,vec![Default::default(),Default::default(),Default::default()],&BTreeSet::new());
    let keys=wave15_method_keys(&own);assert_eq!(keys.len(),3);
    let infos=(0..keys.len()).map(|_|Info{shape:Shape::Object,record:false,whole:false,plain:true,fields:vec![],methods:vec![],values:vec![]}).collect::<Vec<_>>();
    let all=All{own:&own,classes:infos,methods:vec![]};
    let mut w=Writer::new(&all,0,&[]);
    let mut output=Vec::new();
    for op in inputs["ops"].as_array().unwrap(){
        let ctx=&inputs["contexts"][op[1].as_u64().unwrap() as usize];
        w.vars.clear();w.changed.clear();
        for v in ctx[0].as_array().unwrap(){w.vars.insert(v[0].as_str().unwrap(),Var{rust:v[1].as_str().unwrap().into(),ty:Ty::Game(Game::Text),form:Form::Kept,there:false});}
        w.changed.extend(ctx[1].as_array().unwrap().iter().map(|x|x.as_str().unwrap()));
        w.wraps=ctx[2].as_bool().unwrap();
        let args=op[2].as_array().unwrap();let before=state(&w);
        let result=match op[0].as_str().unwrap(){
            "operate"=>rex(w.operate(args[0].as_str().unwrap(),ex(&args[1]),ex(&args[2]))),
            "combined"=>rex(w.combined(&ex(&args[1]),args[0].as_str().unwrap(),ex(&args[2]))),
            "combine_kept"|"combine"=>{
                let mut lines=args[3].as_array().unwrap().iter().map(|x|x.as_str().unwrap().to_string()).collect::<Vec<_>>();
                let r=if op[0].as_str().unwrap()=="combine_kept"{w.combine_kept(args[4].as_str().unwrap(),ex(&args[1]),args[0].as_str().unwrap(),ex(&args[2]),&mut lines)}else{w.combine(ex(&args[1]),args[0].as_str().unwrap(),ex(&args[2]),&mut lines)};
                let status=match r{Ok(())=>json!({"ok":true}),Err(e)=>json!({"err":e})};
                json!({"status":status,"lines":lines})
            },
            "text"=>rtext(w.text(&ex(&args[0]))),
            _=>panic!("unknown op")
        };
        assert_eq!(state(&w),before,"unexpected actual context mutation");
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



contexts=[([],[],False),([],[],True),([("a","x"),("z","text")],["a"],False),([("a","x"),("z","text")],["z"],True),([("a","x"),("z","text")],["missing"],False)]
rng=random.Random(0xA151)
text=['','x','text','!v','(a+b)','a as i32','0','1','31','32','63','64','4294967295','4294967296','+31','-1','000032','0x7f','127','128','-128','32768','1.0','1_0',' 1','１','β','💛','a\nb','\x00','$foo','"quoted"','"a{b}"','format!("a{}", x)','format!("β{}")','"unclosed']
types=[t for t in types if '18446744073709551615' not in t]+['Enum(1)','Enum(2)','Maybe(Enum(1))','Maybe(Bool)','Maybe(Byte)','Maybe(Long)','Maybe(Double)']
ops=[]
operators=['&&','||','+','-','*','/','%','&','|','^','<<','>>','>>>','<','>','<=','>=','==','!=','other','']
def make(i,t=None,c=None):
    return (rng.choice(text) if c is None else c,rng.choice(types) if t is None else t,[0,1,14,15,19,20,21,255][i%8],forms[i%4],bool(i//4%2))
def encode(e):
    code,t,tight,form,literal=e;return [code,parse_ty(t),tight,form,literal]
def bex(e,ns):
    code,t,tight,form,literal=e
    return ns+'.Ex{code:'+lit(code,True)+',ty:'+ty_code(t,ns)+',tight:'+str(tight)+'u8,form:'+ns+'.Form.'+form+',literal:'+str(literal).lower()+'}'
numeric=['Byte','Short','Int','Long','Float','Double','Maybe(Int)','Maybe(Byte)','Maybe(Long)','Maybe(Double)']
for op in operators:
    for i in range(64):
        t=numeric[i%len(numeric)] if i<36 else types[(i*3)%len(types)]
        u=numeric[(i*7)%len(numeric)] if i<36 else types[(i*5+3)%len(types)]
        if i%5==0:t=u='Bool'
        if i%7==0:t='Str'
        if i%11==0:u='Maybe(Str)'
        if i%13==0:t=u='Game(Direction)'
        a0=make(i,t,text[(i*3+len(op))%len(text)])
        b0=make(i+3,u,text[(i*7)%len(text)])
        if i%8==0:b0=('31',u,20,'New',True)
        case=[op,a0,b0]
        if 'operate' in names:ops.append(('operate',i%len(contexts),case))
        if 'combined' in names and i%3==0:ops.append(('combined',(i+1)%len(contexts),case))
        if i%4==0:
            lines=['sentinel '+str(i),'β'] if i%2==0 else []
            for n in ('combine','combine_kept'):
                if n in names:ops.append((n,(i+2)%len(contexts),case+[lines,'holder'+str(i%3)]))
# Explicit text join with weird already-formatted expressions and original
# nullable/copy/wrap boundary branches not left to random sampling.
for j in range(48):
    a0=(text[j%len(text)],['Str','Maybe(Str)','Maybe(Int)','Int','Game(Text)','Enum(1)'][j%6],20,forms[j%4],bool(j%2))
    b0=(text[(j*3+1)%len(text)],['Str','Int','Double','Maybe(Bool)','Enum(0)','Maybe(Str)'][j%6],15,forms[(j+1)%4],bool(j//2%2))
    for n in ('operate','combined','combine','combine_kept'):
        if n in names:ops.append((n,j%len(contexts),['+',a0,b0]+([['keep'],'of'+str(j)] if n in ('combine','combine_kept') else [])))
if 'text' in names:
    for i,t in enumerate(types):
        for j in range(8):ops.append(('text',(i+j)%len(contexts),[make(j,t,text[(i*2+j)%len(text)])]))
encoded=[]
for n,c,args in ops:
    if n=='text':e=[encode(args[0])]
    else:e=[args[0],encode(args[1]),encode(args[2])]+args[3:]
    encoded.append([n,c,e])
(writer.parent/'wave15-inputs.json').write_text(json.dumps({'contexts':contexts,'ops':encoded},ensure_ascii=False))
writer.write_text(writer.read_text()+fixture)
env=dict(os.environ,HOPPER_EXPRESSION_PROOF_OUT=str(w/'oracle.json'))
if a.target:env['CARGO_TARGET_DIR']=str(a.target)
if a.reuse_oracle:
    old=a.reuse_oracle
    for f in [p for p in rust.rglob('*') if p.is_file()]:
        prior=old/'rust'/f.relative_to(rust);assert prior.is_file() and prior.read_bytes()==f.read_bytes(),f
    shutil.copy2(old/'oracle.json',w/'oracle.json')
    oracle_cargo_stdout='Reused successful actual full-core oracle only after byte-identical source workspace, private fixture and input comparison.'
else:
    proof=run([a.cargo,'test','--offline','--locked','--manifest-path',rust/'Cargo.toml','-p','hopper-core','--features','convert','--lib','wave15_operator_oracle','--','--nocapture'],env=env)
    oracle_cargo_stdout=proof.stdout
print('original full-core operator oracle passed',flush=True)
oracle=json.load(open(w/'oracle.json'));keys=oracle['keys'];results=oracle['results'];assert len(results)==len(ops)
tests=[];cases=[];assertions=0
for n in names:
    ns='proof.m_'+n
    tests.append('priv fn context_'+n+'(c:u64)->(std.BTreeSet<str>,std.BTreeMap<str,'+ns+'.Var>,bool){')
    tests.append('let changed=std.BTreeSet.new<str>();let vars=std.BTreeMap.new<str,'+ns+'.Var>();let wraps=false')
    for i,(entries,changed,wraps) in enumerate(contexts):
        tests.append('if c=='+str(i)+'u64{')
        for k in changed:tests.append('changed.insert('+lit(k,True)+')')
        for k,v in entries:tests.append('vars.insert('+lit(k,True)+','+ns+'.Var{rust:'+lit(v,True)+',ty:'+ty_code('Game(Text)',ns)+',form:'+ns+'.Form.Kept,there:false})')
        tests.append('wraps='+str(wraps).lower()+'}')
    tests.append('(changed,vars,wraps)}')
tests.append('priv fn actual_keys()->Vec<std.BTreeSet<str>>{let rows:Vec<std.BTreeSet<str>>=[]')
for names_ in keys:
    tests.append('{let r=std.BTreeSet.new<str>()')
    for name in names_:tests.append('r.insert('+lit(name,True)+')')
    tests.append('rows.push(r)}')
tests.append('rows}')
for i,((name,c,args),expected) in enumerate(zip(ops,results)):
    ns='proof.m_'+name;v='v'+str(i%24)
    if i%24==0:tests.append('test "operator '+str(i//24)+'" {')
    tests.append('    let (changed'+v+',vars'+v+',wraps'+v+')=context_'+name+'('+str(c)+'u64)')
    tests.append('    let keys'+v+'=actual_keys()')
    params=['keys'+v,'changed'+v,'vars'+v]
    if name!='text':params.append('wraps'+v)
    if name=='text':params.append(bex(args[0],ns))
    elif name=='operate':params += [lit(args[0],True),bex(args[1],ns),bex(args[2],ns)]
    elif name=='combined':params += [bex(args[1],ns),lit(args[0],True),bex(args[2],ns)]
    elif name=='combine':params += [bex(args[1],ns),lit(args[0],True),bex(args[2],ns)]
    elif name=='combine_kept':params += [lit(args[4],True),bex(args[1],ns),lit(args[0],True),bex(args[2],ns)]
    else:raise ValueError(name)
    if name in ('combine','combine_kept'):
        tests.append('    let lines'+v+':Vec<str>=['+','.join(lit(s,True) for s in args[3])+']')
        params.append('mut lines'+v)
    tests.append('    let '+v+'='+ns+'.'+name+'('+','.join(params)+')')
    if name in ('combine','combine_kept'):
        status=expected['status'];lines=expected['lines']
        if 'ok' in status:tests.append('    assert '+v+' is .Ok(_)');assertions+=1
        else:tests.append('    assert '+v+' is .Err(out'+v+') && out'+v+'=='+lit(status['err'],True));assertions+=1
        tests.append('    assert lines'+v+'.len()=='+str(len(lines))+'u64');assertions+=1
        for j,line in enumerate(lines):tests.append('    assert lines'+v+'['+str(j)+'u64]=='+lit(line,True));assertions+=1
    elif 'ok' in expected and name in ('operate','combined'):
        code,t,tight,form,literal=expected['ok'];x='e'+v
        tests.append('    let .Ok('+x+')='+v+' else {assert false;return}')
        tests += ['    assert '+x+'.code=='+lit(code,True),'    assert '+x+'.ty=='+ty_code(t,ns),'    assert '+x+'.tight=='+str(tight)+'u8','    assert '+x+'.form=='+ns+'.Form.'+form,'    assert '+x+'.literal=='+str(literal).lower()];assertions+=6
    else:
        tag='ok' if 'ok' in expected else 'err';tests.append('    assert '+v+' is .'+tag.capitalize()+'(out'+v+') && out'+v+'=='+lit(expected[tag],True));assertions+=1
    cases.append({'method':name,'context':c,'input':args,'expected':expected})
    if i%24==23 or i==len(ops)-1:tests.append('}')
(b/'main.blood').write_text('namespace proof.main\npub fn main() {}\n'+'\n'.join(tests)+'\n')
(b/'package.blood').write_text('Package{name:"proof",version:"0.1.0",entry:"proof.main",toolchain:"0.0.29"}\n')
checks=[]
for cmd in [['--all-errors','check'],['test','--engine','vm'],['test','--engine','native']]:
    res=run([a.blood,*cmd],cwd=b);print(cmd,res.stdout.strip(),flush=True);checks.append({'command':cmd,'stdout':res.stdout,'stderr':res.stderr})
(w/'results.json').write_text(json.dumps({'records':records,'original_sources':[{'path':f,'symbol':n,'source':s} for (f,n),s in sources.items()],'scope':'Full original core, actual Writer/Own and real tree-sitter class method table projection, original immutable context asserted unchanged even on errors. Exact mutable output lines and returned expressions compared.','contexts':contexts,'original_method_keys':keys,'oracle_cargo_stdout':oracle_cargo_stdout,'cases':cases,'comparison_vectors':len(ops),'observed_assertions':assertions,'checks':checks,'oracle_sha256':hashlib.sha256((w/'oracle.json').read_bytes()).hexdigest()},ensure_ascii=False,separators=(',',':'))+'\n')
print('vectors',len(ops),'assertions',assertions)
