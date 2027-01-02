// Independent executable proof using the actual pinned SDK Dispatcher
// implementations. The small report builder mirrors the official native
// hosts' serde_json::Map ordering of usage nodes; it does not parse commands.
use serde_json::{Map, Value, json};
use std::io::{self, Read};

fn report(usages: &[Value]) -> Map<String, Value> {
    let mut root = Map::new();
    for usage in usages {
        let words: Vec<_> = usage.as_str().unwrap().split_ascii_whitespace().collect();
        let mut children = &mut root;
        for (i, word) in words.iter().enumerate() {
            let (name, kind) = if let Some(inner) = word.strip_prefix('<') {
                inner.strip_suffix('>').unwrap().split_once(':').unwrap()
            } else {
                (*word, "literal")
            };
            let node = children.entry(name.to_owned()).or_insert_with(|| {
                json!({"kind":kind,"run":false,"children":{}})
            });
            assert_eq!(node["kind"], kind, "conflicting generated usages");
            if i+1==words.len() { node["run"]=true.into(); }
            children=node["children"].as_object_mut().unwrap();
        }
    }
    root
}

fn limits(kind: &str, low: i64, high: i64) -> (i64,i64) {
    if let Some((_,suffix))=kind.split_once('(') {
        let (l,r)=suffix.strip_suffix(')').unwrap().split_once(',').unwrap();
        (if l.is_empty(){low}else{l.parse().unwrap()},if r.is_empty(){high}else{r.parse().unwrap()})
    } else { (low,high) }
}

macro_rules! sdk_parse {
    ($name:ident,$api:ident) => {
        mod $name {
            use super::*;
            use $api::{Arg,ArgType,Dispatcher,Registries};
            fn add(d:&mut Dispatcher,p:usize,children:&Map<String,Value>){
                for (name,node) in children {
                    let kind=node["kind"].as_str().unwrap();
                    let id=if kind=="literal"{d.literal(p,name)}else{
                        let ty=if kind.starts_with("integer"){
                            let (lo,hi)=limits(kind,i32::MIN as i64,i32::MAX as i64);
                            ArgType::Integer{min:lo.try_into().unwrap(),max:hi.try_into().unwrap()}
                        }else if kind.starts_with("long"){
                            let (lo,hi)=limits(kind,i64::MIN,i64::MAX);ArgType::Long{min:lo,max:hi}
                        }else{match kind{"word"=>ArgType::Word,"boolean"=>ArgType::Bool,_=>panic!("unknown fixture kind {kind}")}};
                        d.argument(p,name,ty)
                    };
                    if node["run"]==true {d.executes(id,"probe");}
                    add(d,id,node["children"].as_object().unwrap());
                }
            }
            pub fn parse(root:&Map<String,Value>,lines:&[Value])->Vec<Value>{
                let mut d=Dispatcher::new();add(&mut d,0,root);
                let reg=Registries::default();
                lines.iter().map(|line|{
                    let input=line.as_str().unwrap();
                    let parsed=d.parse(input,&reg);
                    match parsed.executable(){
                        Ok((ctx,_))=>{
                            let args:Vec<_>=ctx.args.iter().map(|arg|{
                                let (kind,value)=match &arg.value{
                                    Arg::Int(n)=>("int",n.to_string()),
                                    Arg::Long(n)=>("long",n.to_string()),
                                    Arg::Str(n)=>("str",n.clone()),
                                    Arg::Bool(n)=>("bool",n.to_string()),
                                    _=>panic!("unexpected actual parser value"),
                                };
                                json!([arg.name,kind,value])
                            }).collect();
                            json!({"input":input,"ok":true,"literals":ctx.literals,"args":args})
                        }
                        Err(_)=>json!({"input":input,"ok":false,"literals":[],"args":[]})
                    }
                }).collect()
            }
        }
    }
}
#[cfg(feature="horizon")]
sdk_parse!(horizon,horizon_command);
#[cfg(feature="sunrise")]
sdk_parse!(sunrise,sunrise_command);
fn main(){
    // Verify the real serde feature combination used by this proof, not
    // assume the key ordering of a generic map implementation.
    let map:Map<String,Value>=serde_json::from_str("{\"name\":1,\"n\":2}").unwrap();
    assert_eq!(map.keys().map(String::as_str).collect::<Vec<_>>(),["n","name"]);
    let mut input=String::new();io::stdin().read_to_string(&mut input).unwrap();
    let cases:Value=serde_json::from_str(&input).unwrap();
    let mut out=Map::new();
    for case in cases.as_array().unwrap(){
        let tree=report(case["usages"].as_array().unwrap());
        let lines=case["inputs"].as_array().unwrap();
        #[cfg(feature="horizon")]
        let rows=horizon::parse(&tree,lines);
        #[cfg(feature="sunrise")]
        let rows=sunrise::parse(&tree,lines);
        out.insert(case["name"].as_str().unwrap().to_owned(),json!(rows));
    }
    println!("{}",Value::Object(out));
}
