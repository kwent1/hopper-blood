//! Exact AST shapes for retained-code byte scanners and ordered text
//! assembly. Outputs from borrowing scanners retain the original input
//! lender (Vec<view str> and Option<tuple views>), not owned substitutes.
use super::*;
use aggregate::Evidence;

fn signature(f:&Signature, mut expected:Signature)->bool{
    expected.ident=f.ident.clone();
    tokens(f)==tokens(&expected)
}
fn body_eq(body:&Block,expected:Block)->bool{tokens(body)==tokens(&expected)}
fn remember(f:&Found,n:&str,span:Span)->Option<Evidence>{
    let(root,path)=f.source_context.as_ref()?;
    let s=source(root,path).ok()?;let text=span_text(&s,span);
    if text.is_empty(){return None}
    Some(Evidence{path:path.clone(),symbol:n.into(),source:text})
}
fn sibling(f:&Found,n:&str)->Option<ItemFn>{
    let fun=f.local_functions.get(n)?.clone();
    if !fun.attrs.iter().all(|a|a.path().is_ident("doc")){return None}
    Some(fun)
}
fn quote_shape(sig:&Signature,b:&Block)->bool{
    signature(sig,parse_quote!(fn end_of_text(code:&str)->Option<usize>))&&body_eq(b,parse_quote!({
        let mut skip=false;
        let mut letters=code.char_indices();
        letters.find_map(|(i,c)|{
            let end=!skip&&c=='"';
            skip=!skip&&c=='\\';
            end.then_some(i)
        })
    }))
}
fn arguments_shape(sig:&Signature,b:&Block)->bool{
    signature(sig,parse_quote!(fn arguments(code:&str)->Vec<&str>))&&body_eq(b,parse_quote!({
        let (mut out,mut open,mut start,mut skip)=(Vec::new(),0,0,0);
        for (i,c) in code.char_indices(){
            if i<skip{continue;}
            match c{
                '"'=>skip=i+2+end_of_text(&code[i+1..]).unwrap_or(code.len()),
                '('|'['|'{' => open+=1,
                ')'|']'|'}' => open-=1,
                ',' if open==0=>{
                    out.push(code[start..i].trim());
                    start=i+1;
                }
                _=>{}
            }
        }
        out.push(code[start..].trim());
        out
    }))
}
fn placed_shape(sig:&Signature,b:&Block)->bool{
    signature(sig,parse_quote!(fn placed(line:&str)->Option<(&str,&str,&str)>))&&body_eq(b,parse_quote!({
        let (list,rest)=line.split_once('[')?;
        if !list.chars().all(|c|c.is_ascii_alphanumeric()||matches!(c,'_'|'.')){return None;}
        let mut open=1;
        let end=rest.find(|c|{
            open+=i32::from(c=='[')-i32::from(c==']');
            open==0
        })?;
        Some((list,&rest[..end],&rest[end+1..]))
    }))
}
fn change_shape(sig:&Signature,b:&Block)->bool{
    signature(sig,parse_quote!(fn change_kept(of:&str,change:&str)->Option<String>))&&body_eq(b,syn::parse_str(r#"{
        let calls=|code:&str|code.contains("::")||code.contains('\u{1}')||code.contains("self.");
        if !calls(change){return Some(format!("{of}.change(|all| {change});"));}
        let (call,args)=match change.strip_prefix("all["){
            Some(set)=>{
                let (at,value)=set.split_once("] = ")?;
                ("all[a] = b".to_string(),vec![at,value])
            }
            None=>{
                let (name,args)=change.split_once('(')?;
                let args=arguments(args.strip_suffix(')')?);
                (format!("{name}({})",["a","b"].get(..args.len())?.join(", ")),args)
            }
        };
        if args.iter().any(|a|!a.starts_with('&')&&[".trim_matches(",".namespace()",".path()"].iter().any(|n|a.ends_with(n))){return None;}
        let lets:String=["a","b"].iter().zip(args).map(|(name,arg)|format!("    let {name} = {arg};\n")).collect();
        Some(format!("{{\n{lets}    {of}.change(|all| {call});\n}}"))
    }"#).expect("constant Rust AST template"))
}
fn with_shape(sig:&Signature,b:&Block)->bool{
    signature(sig,parse_quote!(fn with(values:&[(&str,String)],code:&str)->String))&&body_eq(b,parse_quote!({
        let lets:String=match values{
            [(name,value)]=>format!("let {name} = {value};"),
            _=>{
                let (names,values):(Many<&str>,Many<&str>)=values.iter().map(|(n,v)|(*n,v.as_str())).unzip();
                format!("let ({}) = ({});",names.join(", "),values.join(", "))
            }
        };
        format!("{{ {lets} {code} }}")
    }))
}
fn quote(name:&str)->String{
    r#"priv fn NAME(code:str)->Option<u64>{
    let skip=false
    for (i,c) in code.char_indices(){
        let end=!skip&&c==34u32
        skip=!skip&&c==92u32
        if end{return .Some(i)}
    }
    .None
}"#.replace("NAME",name)
}
fn trim()->String{
    // The Unicode whitespace predicate comes from the pinned actual Rust
    // compiler, not an ASCII-only trim or a stale separate Unicode table.
    let mut values=vec![];
    for n in 0..=0x10ffffu32{
        if char::from_u32(n).is_some_and(char::is_whitespace){values.push(format!("c=={n}u32"))}
    }
    format!(r#"priv fn hopper_retained_trim(s:str)->view str from {{s}}{{
    let lo=0u64
    let hi=0u64
    let seen=false
    for (i,c) in s.char_indices(){{
        if !({}){{
            if !seen{{lo=i;seen=true}}
            hi=i+if c<128u32{{1u64}}else if c<2048u32{{2u64}}else if c<65536u32{{3u64}}else{{4u64}}
        }}
    }}
    if seen{{s[lo..hi]}}else{{s[..0u64]}}
}}"#,values.join("||"))
}
fn arguments(name:&str,public:&str)->String{
    r#"VIS fn NAME(code:str)->Vec<view str> from {code}{
    let out:Vec<view str>=[]
    let open=0i32
    let start=0u64
    let skip=0u64
    for (i,c) in code.char_indices(){
        if i<skip{continue}
        if c==34u32{skip=i+2u64+(hopper_retained_quote(code[i+1u64..])??code.len())}
        else if c==40u32||c==91u32||c==123u32{open=open+1i32}
        else if c==41u32||c==93u32||c==125u32{open=open-1i32}
        else if c==44u32&&open==0i32{out.push(hopper_retained_trim(code[start..i]));start=i+1u64}
    }
    out.push(hopper_retained_trim(code[start..]))
    out
}"#.replace("NAME",name).replace("VIS",public)
}
fn placed(name:&str)->String{
    r#"pub fn NAME(line:str)->Option<(view str,view str,view str)> from {line}{
    let at=std.text.find_sub_in(line,0u64,line.len(),"[")?
    let list=line[..at]
    for (_,c) in list.char_indices(){
        if !((c>=48u32&&c<=57u32)||(c>=65u32&&c<=90u32)||(c>=97u32&&c<=122u32)||c==95u32||c==46u32){return .None}
    }
    let open=1i32
    let start=at+1u64
    for (i,c) in line[start..].char_indices(){
        if c==91u32{open=open+1i32}
        else if c==93u32{open=open-1i32}
        if open==0i32{let end=start+i;return .Some((line[..at],line[start..end],line[end+1u64..]))}
    }
    .None
}"#.replace("NAME",name)
}
fn change(name:&str)->String{
    r#"priv fn hopper_kept_finish(of:str,call:str,args:Vec<view str>)->Option<str>{
    let lets=""
    for i in 0u64..args.len(){
        let a=args[i]
        if !a.starts_with("&")&&(a.ends_with(".trim_matches(")||a.ends_with(".namespace()")||a.ends_with(".path()")){return .None}
        let n=if i==0u64{"a"}else{"b"}
        lets.push("    let ${n} = ${a};\n")
    }
    .Some("{\n${lets}    ${of}.change(|all| ${call});\n}")
}
pub fn NAME(of:str,change:str)->Option<str>{
    if !(change.contains("::")||change.contains("\u{1}")||change.contains("self.")){return .Some("${of}.change(|all| ${change});")}
    if change.starts_with("all["){
        let at=std.text.find_sub_in(change,4u64,change.len(),"] = ")?
        let args:Vec<view str>=[]
        args.push(change[4u64..at]);args.push(change[at+4u64..])
        return hopper_kept_finish(of,"all[a] = b",args)
    }
    let open=std.text.find_sub_in(change,0u64,change.len(),"(")?
    if !change.ends_with(")")||open+1u64>change.len()-1u64{return .None}
    // Internal owned adapter only: the public result is an owned string.
    let body=change[open+1u64..change.len()-1u64].clone()
    let args=hopper_retained_arguments(body)
    if args.len()>2u64{return .None}
    let names=if args.len()==0u64{""}else if args.len()==1u64{"a"}else{"a, b"}
    let call="${change[..open]}(${names})"
    hopper_kept_finish(of,call,args)
}"#.replace("NAME",name)
}
fn with_values(name:&str)->String{
    r#"pub fn NAME(values:[(str,str)],code:str)->str{
    let lets=if values.len()==1u64{
        let (n,v)=values[0u64]
        "let ${n} = ${v};"
    }else{
        let names=""
        let vals=""
        for i in 0u64..values.len(){
            let (n,v)=values[i]
            if i>0u64{names.push(", ");vals.push(", ")}
            names.push(n);vals.push(v)
        }
        "let (${names}) = (${vals});"
    }
    "{ ${lets} ${code} }"
}"#.replace("NAME",name)
}
pub(super) fn emit(f:&Found,ns:&str)->Option<(String,Vec<Evidence>)>{
    if f.kind!="function"||f.symbol.contains("::")||f.glob_import||f.source_context.is_none()||f.sig.asyncness.is_some()||f.sig.constness.is_some()||f.sig.unsafety.is_some()||f.sig.abi.is_some()||f.sig.variadic.is_some()||!f.sig.generics.params.is_empty()||f.sig.generics.where_clause.is_some()||f.attrs.iter().any(|a|!a.path().is_ident("doc")){return None}
    let name=ident(&f.sig.ident.to_string());let b=f.body.as_ref()?;
    if ["String","Vec","Option","Some","None","usize","i32","char","std","str","format","vec","matches","end_of_text","arguments"].iter().any(|n|f.local_names.contains(*n)&&!(*n=="Vec"&&with_shape(&f.sig,b))){return None}
    let mut evidence=vec![remember(f,&f.symbol,f.span)?];
    let code=if arguments_shape(&f.sig,b){
        let q=sibling(f,"end_of_text")?;if !quote_shape(&q.sig,&q.block){return None}
        evidence.push(remember(f,"end_of_text",q.span())?);
        format!("{}\n{}\n{}",quote("hopper_retained_quote"),trim(),arguments(&name,"pub"))
    }else if placed_shape(&f.sig,b){
        placed(&name)
    }else if change_shape(&f.sig,b){
        let q=sibling(f,"end_of_text")?;if !quote_shape(&q.sig,&q.block){return None}
        let args=sibling(f,"arguments")?;if !arguments_shape(&args.sig,&args.block){return None}
        evidence.push(remember(f,"end_of_text",q.span())?);evidence.push(remember(f,"arguments",args.span())?);
        format!("{}\n{}\n{}\n{}",quote("hopper_retained_quote"),trim(),arguments("hopper_retained_arguments","priv"),change(&name))
    }else if with_shape(&f.sig,b){
        let expected:ItemUse=parse_quote!(use std::vec::Vec as Many;);
        let mut imports=f.local_items.iter().filter_map(|i|match i{Item::Use(u) if tokens(u)==tokens(&expected)=>Some(u),_=>None});
        let imported=imports.next()?;if imports.next().is_some(){return None}
        evidence.push(remember(f,"Many alias",imported.span())?);
        with_values(&name)
    }else{return None};
    Some((format!("namespace {ns}\n\n// DRAFT only: source-proven retained text and byte-index scanner {}; verify input lender and effects.\n{code}\n",f.symbol),evidence))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU64, Ordering};
    static SERIAL: AtomicU64 = AtomicU64::new(0);
    fn fixture(src:&str,name:&str)->Option<(String,Vec<Evidence>)>{
        let root=std::env::temp_dir().join(format!("hopper-retained-test-{}-{}",std::process::id(),SERIAL.fetch_add(1,Ordering::Relaxed)));
        std::fs::create_dir(&root).unwrap();
        std::fs::write(root.join("lib.rs"),src).unwrap();
        let parsed=parse_context(src,root.to_str().unwrap(),"lib.rs").unwrap();
        let item=parsed.iter().find(|f|f.symbol==name).unwrap();
        let result=emit(item,"proof.fixture");
        std::fs::remove_dir_all(root).unwrap();
        result
    }
    const SCANNER:&str=r#"
fn end_of_text(code:&str)->Option<usize>{
    let mut skip=false;
    let mut letters=code.char_indices();
    letters.find_map(|(i,c)|{let end=!skip&&c=='"';skip=!skip&&c=='\\';end.then_some(i)})
}
fn arguments(code:&str)->Vec<&str>{
    let (mut out,mut open,mut start,mut skip)=(Vec::new(),0,0,0);
    for (i,c) in code.char_indices(){
        if i<skip{continue;}
        match c{
            '"'=>skip=i+2+end_of_text(&code[i+1..]).unwrap_or(code.len()),
            '('|'['|'{'=>open+=1,
            ')'|']'|'}'=>open-=1,
            ',' if open==0=>{out.push(code[start..i].trim());start=i+1;}
            _=>{}
        }
    }
    out.push(code[start..].trim());
    out
}"#;
    const WITH:&str=r#"use std::vec::Vec as Many;
fn with(values:&[(&str,String)],code:&str)->String{
    let lets:String=match values{
        [(name,value)]=>format!("let {name} = {value};"),
        _=>{
            let (names,values):(Many<&str>,Many<&str>)=values.iter().map(|(n,v)|(*n,v.as_str())).unzip();
            format!("let ({}) = ({});",names.join(", "),values.join(", "))
        }
    };
    format!("{{ {lets} {code} }}")
}"#;
    #[test]
    fn scanner_requires_exact_sibling_and_input_lender(){
        let (output,evidence)=fixture(SCANNER,"arguments").unwrap();
        assert!(output.contains("Vec<view str> from {code}")&&output.contains("hopper_retained_trim"));
        assert_eq!(evidence.len(),2);
        for unsafe_shape in [
            SCANNER.replace("skip=!skip","skip=skip"),
            SCANNER.replace("i+2+end_of_text","i+1+end_of_text"),
            SCANNER.replace(".trim()",".trim_end()"),
            SCANNER.replace("if open==0","if open==1"),
            SCANNER.replace("fn end_of_text","#[cfg(windows)] fn end_of_text"),
            format!("use ambiguous::*;{SCANNER}"),
            format!("type Vec<T>=std::collections::VecDeque<T>;{SCANNER}"),
            format!("use other::end_of_text;{SCANNER}"),
        ]{
            assert!(fixture(&unsafe_shape,"arguments").is_none(),"unverified scanner shape admitted: {unsafe_shape}");
        }
    }
    #[test]
    fn with_requires_exact_standard_alias_and_no_shadow_macros(){
        let (output,evidence)=fixture(WITH,"with").unwrap();
        assert!(output.contains("values:[(str,str)]"));
        assert!(evidence.iter().any(|e|e.symbol=="Many alias"));
        for unsafe_shape in [
            WITH.replace("use std::vec::Vec as Many;","type Many<T>=std::vec::Vec<T>;"),
            WITH.replace("use std::vec::Vec as Many;","use other::Vec as Many;"),
            WITH.replace("names.join", "values.join"),
            format!("macro_rules! format {{($($t:tt)*)=>{{String::new()}};}} {WITH}"),
            format!("use other::String;{WITH}"),
        ]{
            assert!(fixture(&unsafe_shape,"with").is_none(),"unverified assembly shape admitted: {unsafe_shape}");
        }
    }
}
