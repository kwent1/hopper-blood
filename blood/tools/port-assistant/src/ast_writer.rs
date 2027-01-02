//! Closed original Java-AST analysis family. A Rust Node is projected onto
//! the pinned existing java_ast.AstFile preorder identity, never guessed
//! from text. The actual AST bridge and dependencies must match.
use super::*;
use aggregate::Evidence;

const WRITER:&str="core/src/convert/classes/writer.rs";
const CLASSES:&str="core/src/convert/classes.rs";
const CONVERT:&str="core/src/convert/mod.rs";
const BRIDGE:&str="blood/java-ast/ast.blood";
const SHAPES:&str=include_str!("ast_writer_shapes.txt");
const AST:&str=include_str!("ast_writer_bridge.txt");

fn find_fn<'a>(items:&'a [Item],name:&str)->Option<&'a ItemFn>{
    let mut found=items.iter().filter_map(|item| match item{Item::Fn(fun) if fun.sig.ident==name=>Some(fun),_=>None});
    let fun=found.next()?;if found.next().is_some()||fun.attrs.iter().any(|a|!a.path().is_ident("doc")){return None}
    Some(fun)
}
fn same(a:&ItemFn,b:&ItemFn)->bool{tokens(&a.sig)==tokens(&b.sig)&&tokens(&a.block)==tokens(&b.block)}
fn ev(path:&str,src:&str,name:&str,span:Span)->Option<Evidence>{
    let source=span_text(src,span);if source.is_empty(){return None}
    Some(Evidence{path:path.into(),symbol:name.into(),source})
}
fn imports(items:&[Item],expected:ItemUse)->Option<&ItemUse>{
    let mut matches=items.iter().filter_map(|i|match i{Item::Use(u) if tokens(u)==tokens(&expected)=>Some(u),_=>None});
    let i=matches.next()?;if matches.next().is_some(){return None}Some(i)
}
fn binding_count(items:&[Item],name:&str)->usize{
    fn imported(t:&UseTree,name:&str)->usize{
        match t{
            UseTree::Path(p)=>imported(&p.tree,name),
            UseTree::Name(n)=>usize::from(n.ident==name),
            UseTree::Rename(n)=>usize::from(n.rename==name),
            UseTree::Group(g)=>g.items.iter().map(|i|imported(i,name)).sum(),
            // A wildcard might alter any resolved path; refuse ambiguity.
            UseTree::Glob(_)=>1000,
        }
    }
    items.iter().map(|i|match i{
        Item::Use(u)=>imported(&u.tree,name),
        Item::Struct(x)=>usize::from(x.ident==name),
        Item::Enum(x)=>usize::from(x.ident==name),
        Item::Type(x)=>usize::from(x.ident==name),
        Item::Fn(x)=>usize::from(x.sig.ident==name),
        Item::Trait(x)=>usize::from(x.ident==name),
        Item::Const(x)=>usize::from(x.ident==name),
        Item::Static(x)=>usize::from(x.ident==name),
        Item::Mod(x)=>usize::from(x.ident==name),
        Item::Macro(x)=>usize::from(x.ident.as_ref().is_some_and(|i|i==name)),
        _=>0,
    }).sum()
}
fn const_item(items:&[Item])->Option<&ItemConst>{
    let mut matches=items.iter().filter_map(|i|match i{Item::Const(c) if c.ident=="CHANGE"=>Some(c),_=>None});
    let i=matches.next()?;if matches.next().is_some()||i.attrs.iter().any(|a|!a.path().is_ident("doc")){return None}Some(i)
}
fn const_eq(a:&ItemConst,b:&ItemConst)->bool{tokens(&a.ty)==tokens(&b.ty)&&tokens(&a.expr)==tokens(&b.expr)}
fn exact_import(ev_out:&mut Vec<Evidence>,items:&[Item],p:&str,s:&str,name:&str,u:ItemUse)->Option<()>{
    let actual=imports(items,u)?;ev_out.push(ev(p,s,name,actual.span())?);Some(())
}
// Only two fixed non-Rust evidence paths are permitted; retain the
// same explicit-root containment and bounded read as the Rust loader.
fn artifact(root:&str,path:&str)->Option<String>{
    if path!=BRIDGE&&path!="Cargo.lock"{return None}
    let base=fs::canonicalize(root).ok()?;
    let p=fs::canonicalize(base.join(path)).ok()?;
    if !p.starts_with(&base){return None}
    bounded(&p).ok()
}
fn dependencies(n:&str)->Option<&'static [&'static str]>{
    Some(match n{
        "gives"=>&["children","inner","gives"],
        "nulls"=>&["children","inner","text","gives","nulls"],
        "nullable"=>&["children","inner","text","gives","nulls","nullable"],
        "gives_null"=>&["children","inner","text","gives","gives_null"],
        "root"=>&["children","inner","root"],
        "change"=>&["children","inner","text","root","CHANGE","change"],
        "changed"=>&["children","inner","text","root","CHANGE","change","changed"],
        "declared"=>&["text","declared"],
        "leaves"=>&["children","leaves"],
        _=>return None,
    })
}
fn lower(name:&str,changes:&[String])->String{
    let field=r#"priv fn hopper_ast_field(f:java_ast.AstFile,n:u64,key:str)->Option<u64>{
    java_ast.child_by_field(f,n,key)
}"#;
    let children=r#"priv fn hopper_ast_children(f:java_ast.AstFile,n:u64)->Vec<u64>{
    let out:Vec<u64>=[]
    for c in f.nodes[n].children{if f.nodes[c].named&&!f.nodes[c].extra{out.push(c)}}
    out
}"#;
    let inner=r#"priv fn hopper_ast_inner(f:java_ast.AstFile,n:u64)->u64{
    let e=n
    while f.nodes[e].kind=="parenthesized_expression"{
        let xs=hopper_ast_children(f,e)
        if xs.len()==0u64{break}
        e=xs[0u64]
    }
    e
}"#;
    let txt=r#"priv fn hopper_ast_range(f:java_ast.AstFile,n:u64,src:str)->(u64,u64){
    let a=f.nodes[n].start
    let b=f.nodes[n].end
    if a>b||b>src.len(){return (0u64,0u64)}
    if a<src.len()&&(src.byte(a)&192u8)==128u8{return (0u64,0u64)}
    if b<src.len()&&(src.byte(b)&192u8)==128u8{return (0u64,0u64)}
    (a,b)
}
priv fn hopper_ast_text(f:java_ast.AstFile,n:u64,src:str)->view str from {src}{
    let (a,b)=hopper_ast_range(f,n,src)
    src[a..b]
}"#;
    let gives=r#"priv fn hopper_ast_gives(f:java_ast.AstFile,n:u64)->bool{
    let e=n
    let pending:Vec<u64>=[e]
    while pending.len()>0u64{
        let .Ok(next)=try pending.pop() else {break}
        e=next
        if f.nodes[e].kind=="null_literal"{return true}
        if f.nodes[e].kind=="ternary_expression"{
            if hopper_ast_field(f,e,"alternative") is .Some(a){pending.push(hopper_ast_inner(f,a))}
            if hopper_ast_field(f,e,"consequence") is .Some(c){pending.push(hopper_ast_inner(f,c))}
        }
    }
    false
}"#;
    let nulls=r#"priv fn hopper_ast_other(f:java_ast.AstFile,up:u64,e:u64,name:str)->bool{
    let .Some(o)=hopper_ast_field(f,up,name) else {return false}
    o!=e&&hopper_ast_gives(f,hopper_ast_inner(f,o))
}
priv fn hopper_ast_nulls(f:java_ast.AstFile,e:u64,src:str)->bool{
    let .Some(up)=f.nodes[e].parent else {return false}
    let k=f.nodes[up].kind
    if k=="binary_expression"{
        let .Some(op)=hopper_ast_field(f,up,"operator") else {return false}
        let code=hopper_ast_text(f,op,src)
        return (code=="=="||code=="!=")&&(hopper_ast_other(f,up,e,"left")||hopper_ast_other(f,up,e,"right"))
    }
    if k=="assignment_expression"{return hopper_ast_other(f,up,e,"right")}
    if k=="variable_declarator"{return hopper_ast_field(f,up,"name")==.Some(e)&&hopper_ast_other(f,up,e,"value")}
    false
}"#;
    let root=r#"priv fn hopper_ast_root(f:java_ast.AstFile,n:u64)->u64{
    let e=n
    loop{
        e=hopper_ast_inner(f,e)
        if f.nodes[e].kind!="array_access"{return e}
        let .Some(array)=hopper_ast_field(f,e,"array") else {return e}
        e=array
    }
}"#;
    let change=r#"priv fn hopper_ast_change_name(s:str)->bool{
    CHANGE_EXPRESSION
}
priv fn hopper_ast_change(f:java_ast.AstFile,n:u64,src:str)->Option<(u64,bool)>{
    let to=0u64
    let k=f.nodes[n].kind
    if k=="assignment_expression"{to=hopper_ast_field(f,n,"left")?}
    else if k=="update_expression"{
        let xs=hopper_ast_children(f,n)
        if xs.len()==0u64{return .None}
        to=xs[0u64]
    }else if k=="method_invocation"{
        let object=hopper_ast_inner(f,hopper_ast_field(f,n,"object")?)
        let m=hopper_ast_field(f,n,"name")?
        if !hopper_ast_change_name(hopper_ast_text(f,m,src)){return .None}
        while f.nodes[object].kind=="method_invocation"{object=hopper_ast_inner(f,hopper_ast_field(f,object,"object")?)}
        return .Some((hopper_ast_root(f,object),false))
    }else{return .None}
    to=hopper_ast_inner(f,to)
    .Some((hopper_ast_root(f,to),f.nodes[to].kind!="array_access"))
}"#;
    let leaves=r#"priv fn hopper_ast_leaves(f:java_ast.AstFile,n:u64)->bool{
    let e=n
    while f.nodes[e].kind=="block"{
        let xs=hopper_ast_children(f,e)
        if xs.len()==0u64{return false}
        e=xs[xs.len()-1u64]
    }
    let k=f.nodes[e].kind
    k=="return_statement"||k=="throw_statement"||k=="continue_statement"||k=="break_statement"
}"#;
    let sort=r#"priv fn hopper_ast_insert(mut seen:std.BTreeMap<str,(u64,u64)>,f:java_ast.AstFile,n:u64,src:str){
    let (a,b)=hopper_ast_range(f,n,src)
    let key=src[a..b].clone()
    if seen.get_cloned(key)==.None{seen.insert(key,(a,b))}
}"#;
    // Directly apply the input lender at the exported function boundary.
    // Current Blood's generic BTreeSet return does not permit nesting a
    // lender view. Preserve exact ordered unique contents as borrowed Vec.
    let set_end=r#"    let out:Vec<view str>=[]
    for key in seen.keys_cloned(){let .Some((a,b))=seen.get_cloned(key) else {continue};out.push(src[a..b])}
    out
}"#;
    let mut code=Vec::<String>::new();let ds=dependencies(name).unwrap();
    if name!="leaves"{code.push(field.into())}
    for (n,c) in [("children",children),("inner",inner),("text",txt),("gives",gives),("nulls",nulls),("root",root),("leaves",leaves)]{
        if ds.contains(&n){code.push(c.into())}
    }
    if ds.contains(&"change"){
        let pred=changes.iter().map(|s|format!("s=={:?}",s)).collect::<Vec<_>>().join("||");
        code.push(change.replace("CHANGE_EXPRESSION",&pred))
    }
    let wrapper=match name{
        "gives"|"leaves"=>format!("pub fn {name}(f:java_ast.AstFile,n:u64)->bool{{hopper_ast_{name}(f,n)}}"),
        "nulls"=>"pub fn nulls(f:java_ast.AstFile,n:u64,src:str)->bool{hopper_ast_nulls(f,n,src)}".into(),
        "root"=>"pub fn root(f:java_ast.AstFile,n:u64)->u64{hopper_ast_root(f,n)}".into(),
        "change"=>"pub fn change(f:java_ast.AstFile,n:u64,src:str)->Option<(u64,bool)>{hopper_ast_change(f,n,src)}".into(),
        "gives_null"=>r#"pub fn gives_null(f:java_ast.AstFile,nodes:[u64],src:str,missing:view str -> bool)->bool{
    for n in nodes{
        if f.nodes[n].kind!="return_statement"{continue}
        for child in hopper_ast_children(f,n){
            let e=hopper_ast_inner(f,child)
            let k=f.nodes[e].kind
            if k=="identifier"{
                if missing(hopper_ast_text(f,e,src)){return true}
            }else if k=="field_access"{
                let raw=hopper_ast_text(f,e,src)
                if raw.starts_with("this.")&&missing(raw[5u64..]){return true}
            }else if hopper_ast_gives(f,e){return true}
        }
    }
    false
}"#.into(),
        "nullable"|"changed"|"declared"=>{
            code.push(sort.into());
            let (extra,body)=match name{
                "nullable"=>("",r#"    for n in nodes{if f.nodes[n].kind=="identifier"&&hopper_ast_nulls(f,n,src){hopper_ast_insert(mut seen,f,n,src)}}"#),
                "changed"=>(",whole:bool",r#"    for n in nodes{
        if hopper_ast_change(f,n,src) is .Some((to,all)){
            if all==whole&&f.nodes[to].kind=="identifier"{hopper_ast_insert(mut seen,f,to,src)}
        }
    }"#),
                _=>("",r#"    for n in nodes{
        let k=f.nodes[n].kind
        if k=="variable_declarator"||k=="enhanced_for_statement"||k=="formal_parameter"||k=="catch_formal_parameter"{
            if hopper_ast_field(f,n,"name") is .Some(to){hopper_ast_insert(mut seen,f,to,src)}
        }
    }"#)
            };
            format!("pub fn {name}(f:java_ast.AstFile,nodes:[u64],src:str{extra})->Vec<view str> from {{src}}{{\n    let seen=std.BTreeMap.new<str,(u64,u64)>()\n{body}\n{set_end}")
        }
        _=>unreachable!()
    };
    code.push(wrapper);code.join("\n\n")
}
pub(super) fn emit(f:&Found,ns:&str)->Option<(String,Vec<Evidence>)>{
    let name=f.sig.ident.to_string();let ds=dependencies(&name)?;
    let(root,path)=f.source_context.as_ref()?;
    if path!=WRITER||f.kind!="function"||f.symbol!=name||f.glob_import||f.attrs.iter().any(|a|!a.path().is_ident("doc")){return None}
    if ["Some","None","Option","matches","Fn","std","str","bool"].iter().any(|x|f.local_names.contains(*x)){return None}
    let original=source(root,WRITER).ok()?;let classes=source(root,CLASSES).ok()?;let convert=source(root,CONVERT).ok()?;
    let w=syn::parse_file(&original).ok()?;let c=syn::parse_file(&classes).ok()?;let m=syn::parse_file(&convert).ok()?;
    let templates=syn::parse_file(SHAPES).ok()?;
    for (items,required) in [
        (&w.items,&["Node","children","inner","text","BTreeSet","CHANGE"][..]),
        (&c.items,&["Node","children","inner"][..]),
        (&m.items,&["Node","text"][..])
    ]{
        if required.iter().any(|n|binding_count(items,n)!=1)||
            ["Some","None","Option","matches","Fn","std","str","bool"].iter().any(|n|binding_count(items,n)!=0){return None}
    }

    // The original dependency import spelling is audited; no alternate Node
    // declaration, shadowed collection or unrelated AST implementation.
    let mut evidence=vec![];
    exact_import(&mut evidence,&w.items,WRITER,&original,"tree_sitter::Node",parse_quote!(use tree_sitter::Node;))?;
    exact_import(&mut evidence,&w.items,WRITER,&original,"super imports",parse_quote!(use super::{All,Array,Bool,Builder,Byte,Double,Enum,Field,Float,Info,Int,Item,List,Long,Map,Maybe,Res,Set,Shape,Short,Str,Ty,Value,all_nodes,children,field_method,inner,link,no,part,variable,};))?;
    exact_import(&mut evidence,&w.items,WRITER,&original,"text import",parse_quote!(use crate::convert::text;))?;
    exact_import(&mut evidence,&w.items,WRITER,&original,"BTreeSet import",parse_quote!(use std::collections::{BTreeMap,BTreeSet};))?;
    exact_import(&mut evidence,&c.items,CLASSES,&classes,"tree_sitter::Node",parse_quote!(use tree_sitter::Node;))?;
    exact_import(&mut evidence,&m.items,CONVERT,&convert,"tree_sitter::Node",parse_quote!(use tree_sitter::{Node,Parser};))?;
    let bridge=artifact(root,BRIDGE)?;if bridge!=AST{return None}
    evidence.push(Evidence{path:BRIDGE.into(),symbol:"production Java AST projection".into(),source:bridge});
    let lock=artifact(root,"Cargo.lock")?;
    for (pkg,ver) in [("tree-sitter","0.25.10"),("tree-sitter-java","0.23.5")]{
        let start=format!("name = \"{pkg}\"\nversion = \"{ver}\"");let mut matches=lock.split("[[package]]").filter(|p|p.contains(&start));let entry=matches.next()?;if matches.next().is_some(){return None}
        evidence.push(Evidence{path:"Cargo.lock".into(),symbol:pkg.into(),source:entry.into()});
    }
    // All called original declarations, including their exact imports, are
    // in explicit source modules. The shape templates are parsed, not name guesses.
    let mut changes=Vec::new();
    for dep in ds{
        if *dep=="CHANGE"{
            let actual=const_item(&w.items)?;let expected=const_item(&templates.items)?;
            if !const_eq(actual,expected){return None}
            let Expr::Reference(r)=&*actual.expr else{return None};
            let Expr::Array(a)=&*r.expr else{return None};
            for e in &a.elems{let Expr::Lit(l)=e else{return None};let Lit::Str(s)=&l.lit else{return None};changes.push(s.value())}
            evidence.push(ev(WRITER,&original,"CHANGE",actual.span())?);
        }else{
            let(p,s,items)=match *dep{"children"|"inner"=>(CLASSES,classes.as_str(),&c.items),"text"=>(CONVERT,convert.as_str(),&m.items),_=>(WRITER,original.as_str(),&w.items)};
            let actual=find_fn(items,dep)?;let expected=find_fn(&templates.items,dep)?;
            if !same(actual,expected){return None}
            if *dep==name&&(tokens(&f.sig)!=tokens(&actual.sig)||tokens(f.body.as_ref()?)!=tokens(&actual.block)){return None}
            evidence.push(ev(p,s,dep,actual.span())?);
        }
    }
    Some((format!("namespace {ns}\n\n// DRAFT only: exact original AST helper {name}; requires valid preorder IDs from pinned java_ast.AstFile and original source lender.\n{}\n",lower(&name,&changes)),evidence))
}

#[cfg(test)]
mod tests{
    use super::*;
    use std::sync::atomic::{AtomicU64,Ordering};
    static NEXT:AtomicU64=AtomicU64::new(0);
    fn setup()->(std::path::PathBuf,String,String,String){
        let root=std::env::temp_dir().join(format!("hopper-ast-writer-{}-{}",std::process::id(),NEXT.fetch_add(1,Ordering::Relaxed)));
        let mut writer=r#"use tree_sitter::Node; use std::collections::{BTreeMap,BTreeSet};use crate::convert::text;
use super::{All,Array,Bool,Builder,Byte,Double,Enum,Field,Float,Info,Int,Item,List,Long,Map,Maybe,Res,Set,Shape,Short,Str,Ty,Value,all_nodes,children,field_method,inner,link,no,part,variable,};"#.to_owned();
        let (roots,rest)=SHAPES.split_once("\n\nfn children").unwrap();
        let (class_fns,rest)=rest.split_once("\n\nfn text").unwrap();
        let (text_fn,const_src)=rest.split_once("\n\nconst CHANGE").unwrap();
        writer.push_str("\n");writer.push_str(roots);writer.push_str("\nconst CHANGE");writer.push_str(const_src);
        let classes=format!("use tree_sitter::Node;\nfn children{class_fns}");
        let convert=format!("use tree_sitter::{{Node,Parser}};\nfn text{text_fn}");
        (root,writer,classes,convert)
    }
    fn fixture(root:&Path,writer:&str,classes:&str,convert:&str,bridge:&str,lock:&str,name:&str)->Option<(String,Vec<Evidence>)>{
        for (path,src) in [(WRITER,writer),(CLASSES,classes),(CONVERT,convert),(BRIDGE,bridge),("Cargo.lock",lock)]{
            let p=root.join(path);fs::create_dir_all(p.parent().unwrap()).unwrap();fs::write(p,src).unwrap();
        }
        let parsed=parse_context(writer,root.to_str().unwrap(),WRITER).unwrap();
        let f=parsed.iter().find(|f|f.symbol==name).unwrap();
        emit(f,"proof.fixture")
    }
    const LOCK:&str="[[package]]\nname = \"tree-sitter\"\nversion = \"0.25.10\"\n[[package]]\nname = \"tree-sitter-java\"\nversion = \"0.23.5\"\n";
    #[test]
    fn exact_ast_graph_and_source_lender(){
        let (r,w,c,m)=setup();
        for n in ["gives","nulls","nullable","gives_null","root","change","changed","declared","leaves"]{
            let (out,ev)=fixture(&r,&w,&c,&m,AST,LOCK,n).unwrap_or_else(||panic!("missing {n}"));
            assert!(out.contains("java_ast.AstFile"));
            assert!(ev.iter().any(|e|e.path==BRIDGE));
            if ["nullable","changed","declared"].contains(&n){assert!(out.contains("Vec<view str> from {src}"))}
            if n=="gives_null"{assert!(out.contains("missing:view str -> bool"))}
        }
        fs::remove_dir_all(r).unwrap();
    }
    #[test]
    fn refuses_modified_dependency_projection_and_shadow(){
        let (r,w,c,m)=setup();
        let tests=[
            (w.replace("use tree_sitter::Node","use other::Node"),c.clone(),m.clone(),AST.into(),LOCK.into(),"gives"),
            (format!("struct Node;{w}"),c.clone(),m.clone(),AST.into(),LOCK.into(),"gives"),
            (w.replace("null_literal","other"),c.clone(),m.clone(),AST.into(),LOCK.into(),"nulls"),
            (w.replace("\"addAll\"","\"other\""),c.clone(),m.clone(),AST.into(),LOCK.into(),"change"),
            (w.clone(),c.replace("is_extra","is_named"),m.clone(),AST.into(),LOCK.into(),"gives"),
            (w.clone(),c.clone(),m.replace("unwrap_or","unwrap_or_else"),AST.into(),LOCK.into(),"declared"),
            (w.clone(),c.clone(),m.clone(),AST.replace("pub extra: bool","pub extra: u64"),LOCK.into(),"gives"),
            (w.clone(),c.clone(),m.clone(),AST.into(),LOCK.replace("0.23.5","0.23.6"),"gives"),
        ];
        for (w,c,m,bridge,lock,name) in tests{assert!(fixture(&r,&w,&c,&m,&bridge,&lock,name).is_none(),"unverified graph {name}")}
        fs::remove_dir_all(r).unwrap();
    }
}
