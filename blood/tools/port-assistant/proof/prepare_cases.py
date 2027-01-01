#!/usr/bin/env python3
"""Generate independent compiler/differential fixture from actual original Rust AST drafts.

No accepted Blood draft is manually rewritten. Rust oracle uses exact original
function source emitted by the AST extractor, isolated modules and literal constants.
Test input/output glue is generated, not used in production.
"""
import argparse,json,pathlib,subprocess
p=argparse.ArgumentParser();p.add_argument('--assistant',type=pathlib.Path,required=True);p.add_argument('--upstream',type=pathlib.Path,required=True);p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();w=a.out;w.mkdir(parents=True,exist_ok=False);b=w/'blood';b.mkdir();r=w/'rust';(r/'src').mkdir(parents=True)
selected=[
 ('core/src/mod_page.rs','project_url',['str'],[['a'],['x y'],['é/汉$'],['']]),
 ('core/src/mod_page.rs','file_url',['str'],[['abc'],['a?x=y'],[''],['λ']]),
 ('core/src/limits.rs','cost',['usize'],[[0],[1],[65536],[2**64-65]]),
 ('core/src/lib.rs','is_number',['str'],[[''],['0'],['12'],['01'],['-1'],['1.0'],['١٢'],['123\n']]),
 ('core/src/lib.rs','counted',['usize','str','str'],[[0,'one','many'],[1,'single','many'],[2,'a','b'],[999,'一','多$']]),
 ('core/src/generate.rs','link',['str','str'],[['Title',''],['Name','https://example.com/x'],['λ$','x)y']]),
 ('core/src/generate.rs','owner',['str'],[['BlockPart'],['BlockEntityPart'],['ItemPart'],['MenuPart'],['FluidPart'],['MobEffectPart'],['Other'],['']]),
 ('core/src/convert/java.rs','widened',['String'],[['x'],['a + b'],[''],['λ x']]),
 ('core/src/convert/commands.rs','parse',['str'],[['integer'],['boolean'],['number'],['other'],['']]),
 ('core/src/convert/classes.rs','link',['usize'],[[0],[1],[99]]),
 ('core/src/convert/classes/writer.rs','in_condition',['String'],[['x'],['if { x }'],['abc { def'],['λ$']]),
 ('core/src/convert/classes/game.rs','each',['str'],[['x'],['a + b'],['λ$'],['']]),
 ('server/src/roadmap.rs','escape',['str'],[['<>&"'],['already &amp;'],['λ$'],[''],['a\nb']]),
 ('server/src/roadmap.rs','kind',['str'],[['done'],['next'],['all-the-time'],['maybe-later'],['not-planned'],['unknown']]),
 ('core/src/mod_page.rs','game_ok',['str'],[['26.4.1'],['26.3-pre-1'],[''],['λ'],['a b'],['x'*32],['x'*33],['._-']]),
]
cases=[];records=[];rmods=[];arms=[];barms=[]
for i,(path,symbol,types,inputs) in enumerate(selected):
 ns=f'proof.f{i}';q=subprocess.run([a.assistant,'draft',a.upstream,path,symbol,ns],text=True,capture_output=True,check=True);rec=json.loads(q.stdout);assert rec['draft']['status']=='draft',rec['draft'];assert rec['source'] and rec['signature'];records.append(rec);(b/f'f{i}.blood').write_text(rec['draft']['blood'])
 fname=symbol.split('::')[-1];constant='const API: &str = "https://api.modrinth.com/v2";\n' if symbol in ('project_url','file_url') else ''
 rargs=[];bargs=[]
 for j,ty in enumerate(types):
  expr=f'args[{j}]'
  rargs.append(expr+'.as_u64().unwrap() as usize' if ty=='usize' else expr+'.as_str().unwrap().to_owned()' if ty=='String' else expr+'.as_str().unwrap()')
  bargs.append(f'(c.args[{j}].as_u64() ?? 0u64)' if ty=='usize' else f'(c.args[{j}].as_str() ?? "")')
 rmods.append(f'mod f{i} {{ {constant}{rec["source"]}\npub fn run(args:&[serde_json::Value])->serde_json::Value {{ serde_json::json!({fname}({", ".join(rargs)})) }} }}')
 arms.append(f'{i} => f{i}::run(args)');barms.append(f'{i}u64 => std.json.encode({ns}.{fname}({", ".join(bargs)}))')
 cases.extend({'id':i,'ledger_id':rec['ledger_id'],'args':x} for x in inputs)
(r/'src/main.rs').write_text('\n'.join(rmods)+'\nfn main(){use std::io::Read;let mut s=String::new();std::io::stdin().read_to_string(&mut s).unwrap();let input:serde_json::Value=serde_json::from_str(&s).unwrap();let out=input.as_array().unwrap().iter().map(|c|{let args=c["args"].as_array().unwrap();match c["id"].as_u64().unwrap(){'+','.join(arms)+',_=>panic!("unknown case")}}).collect::<Vec<_>>();println!("{}",serde_json::json!(out));}\n')
(r/'Cargo.toml').write_text('[package]\nname="assistant-rust-oracle"\nversion="0.1.0"\nedition="2024"\n[dependencies]\nserde_json="=1.0.157"\n')
(b/'package.blood').write_text('Package{name:"proof",version:"0.1.0",entry:"proof.main",toolchain:"0.0.29"}\n')
(b/'main.blood').write_text('''namespace proof
@derive(std.Json)
struct Case{id:u64,ledger_id:str,args:Vec<std.json.Value>}
pub fn main()->u8 needs {std.sys.Stdio}{
    try {let input=std.sys.Stdio.read_all_bytes(1048576u64)?;let cases=std.json.decode<Vec<Case>>(input.to_str()?)?;let out:Vec<std.json.Value>=[];for c in cases{let raw=match c.id{'''+',\n'.join(barms)+''',_=>"null"};out.push(std.json.decode<std.json.Value>(raw)?)};std.sys.Stdio.write_out(std.json.encode(out))?;0u8}catch{_=>1u8}
}
test "actual generated draft smoke"{assert proof.f2.cost(0u64)==64u64;assert proof.f3.is_number("01");assert !proof.f3.is_number("١");assert proof.f13.kind("all-the-time")=="always"}
''')
(w/'cases.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n');(w/'drafts.json').write_text(json.dumps(records,indent=2)+'\n');print('drafts',len(records),'cases',len(cases))
