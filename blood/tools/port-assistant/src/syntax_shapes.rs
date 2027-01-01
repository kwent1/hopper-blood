//! Source-proven borrowed class-method index and byte-offset quote scanner.
//! These are focused AST families, never inferred from a familiar symbol alone.
use super::*;

fn named_field<'a>(s: &'a ItemStruct, n: &str) -> Option<&'a Field> {
    let Fields::Named(fs) = &s.fields else { return None };
    let f = fs.named.iter().find(|f| f.ident.as_ref().is_some_and(|i| i == n))?;
    f.attrs.iter().all(doc).then_some(f)
}
fn exact_struct(r: &mut R, from: &str, n: &str) -> Option<(String, ItemStruct)> {
    let (path, item) = r.resolve(from, n, 0)?;
    let Item::Struct(s) = item else { return None };
    if s.ident != n
        || !s.attrs.iter().all(allowed)
        || s.generics.where_clause.is_some()
        || !s.generics.params.iter().all(|p| matches!(p, GenericParam::Lifetime(_)))
    {
        return None;
    }
    Some((path, s))
}
fn original_method(r: &mut R, path: &str, own: &str, name: &str) -> Option<ImplItemFn> {
    let m = r.module(path)?;
    let mut found = vec![];
    for i in &m.items {
        if let Item::Impl(im) = i {
            if !lifetime_impl(im, own) {
                continue;
            }
            for it in &im.items {
                if let ImplItem::Fn(f) = it {
                    if f.sig.ident == name {
                        found.push(f.clone())
                    }
                }
            }
        }
    }
    if found.len() != 1 {
        return None;
    }
    let f = found.pop()?;
    f.attrs.iter().all(doc).then_some(f)
}
fn remember(r: &mut R, path: &str, n: &str, span: Span) -> Option<()> {
    let source = span_text(&r.module(path)?.text, span);
    if source.is_empty() {
        return None;
    }
    r.evidence.insert((path.into(), n.into()), Evidence { path: path.into(), symbol: n.into(), source });
    Some(())
}
pub(super) fn has_method_shape(f: &Function) -> bool {
    let expected: Block = parse_quote!({ self.all.own.classes()[class].has_method(name) });
    let signature: Signature = parse_quote!(fn has_method(&self,class:usize,name:&str)->bool);
    tokens(&f.body) == tokens(&expected) && tokens(&f.sig) == tokens(&signature)
}
fn ref_type(t: &Type, n: &str) -> Option<()> {
    let Type::Reference(r) = t else { return None };
    if r.mutability.is_some() {
        return None;
    }
    let Type::Path(p) = r.elem.as_ref() else { return None };
    if p.qself.is_some() || p.path.segments.len() != 1 || p.path.segments[0].ident != n {
        return None;
    }
    let PathArguments::AngleBracketed(a) = &p.path.segments[0].arguments else { return None };
    if a.args.is_empty() || !a.args.iter().all(|p| matches!(p, GenericArgument::Lifetime(_))) {
        return None;
    }
    Some(())
}
pub(super) fn method_keys_projection(r: &mut R, owner_path: &str, owner: &str, t: &Type) -> Option<A> {
    let (has_path, _) = r.context_methods.get("has_method")?.clone();
    let has = original_method(r, &has_path, owner, "has_method")?;
    let signature: Signature = parse_quote!(fn has_method(&self,class:usize,name:&str)->bool);
    let body: Block = parse_quote!({ self.all.own.classes()[class].has_method(name) });
    if tokens(&has.sig) != tokens(&signature) || tokens(&has.block) != tokens(&body) {
        return None;
    }
    ref_type(t, "All")?;
    let (all_path, all) = exact_struct(r, owner_path, "All")?;
    let own_field = named_field(&all, "own")?;
    ref_type(&own_field.ty, "Own")?;
    let (own_path, own_struct) = exact_struct(r, &all_path, "Own")?;
    let classes = named_field(&own_struct, "classes")?;
    let Type::Path(p) = &classes.ty else { return None };
    if p.path.segments.len() != 1 || p.path.segments[0].ident != "Vec" {
        return None;
    }
    r.unshadowed(&own_path, "Vec")?;
    let PathArguments::AngleBracketed(a) = &p.path.segments[0].arguments else { return None };
    let GenericArgument::Type(Type::Path(p)) = a.args.first()? else { return None };
    if a.args.len() != 1 || p.path.segments.len() != 1 || p.path.segments[0].ident != "Class" {
        return None;
    }
    let PathArguments::AngleBracketed(a) = &p.path.segments[0].arguments else { return None };
    if a.args.len() != 1 || !matches!(a.args.first()?, GenericArgument::Lifetime(_)) {
        return None;
    }
    let (class_path, class) = exact_struct(r, &own_path, "Class")?;
    let methods = named_field(&class, "methods")?;
    let Type::Path(p) = &methods.ty else { return None };
    if p.path.segments.len() != 1 || p.path.segments[0].ident != "BTreeMap" {
        return None;
    }
    let m = r.module(&class_path)?;
    if m.imports.get("BTreeMap")? != &vec!["std".to_string(), "collections".to_string(), "BTreeMap".to_string()] {
        return None;
    }
    let PathArguments::AngleBracketed(a) = &p.path.segments[0].arguments else { return None };
    if a.args.len() != 2 {
        return None;
    }
    let GenericArgument::Type(Type::Reference(key)) = &a.args[0] else { return None };
    if key.mutability.is_some() || !matches!(key.elem.as_ref(),Type::Path(p) if p.path.is_ident("str")) {
        return None;
    }
    let GenericArgument::Type(Type::Path(value)) = &a.args[1] else { return None };
    if value.path.segments.len() != 1 || value.path.segments[0].ident != "Vec" {
        return None;
    }
    let PathArguments::AngleBracketed(v) = &value.path.segments[0].arguments else { return None };
    if v.args.len() != 1
        || !matches!(v.args.first()?,GenericArgument::Type(Type::Path(p)) if p.path.segments.len()==1&&p.path.segments[0].ident=="Node")
    {
        return None;
    }
    if m.imports.get("Node")? != &vec!["tree_sitter".to_string(), "Node".to_string()] {
        return None;
    }
    r.unshadowed(&class_path, "Vec")?;
    let classes = original_method(r, &own_path, "Own", "classes")?;
    let signature: Signature = parse_quote!(fn classes(&self)->&[Class<'t>]);
    let body: Block = parse_quote!({ &self.classes });
    if tokens(&classes.sig) != tokens(&signature) || tokens(&classes.block) != tokens(&body) {
        return None;
    }
    let has_class = original_method(r, &class_path, "Class", "has_method")?;
    let signature: Signature = parse_quote!(fn has_method(&self,name:&str)->bool);
    let body: Block = parse_quote!({ self.methods.contains_key(name) });
    if tokens(&has_class.sig) != tokens(&signature) || tokens(&has_class.block) != tokens(&body) {
        return None;
    }
    remember(r, &all_path, "All", all.span())?;
    remember(r, &own_path, "Own", own_struct.span())?;
    remember(r, &class_path, "Class", class.span())?;
    remember(r, &own_path, "Own::classes", classes.span())?;
    remember(r, &class_path, "Class::has_method", has_class.span())?;
    r.method_keys_projection = true;
    Some(A::Slice(Box::new(A::Set(Box::new(A::Text)))))
}

pub(super) fn quote_scanner(r: &mut R, module: &str, name: &str) -> Option<String> {
    let (path, item) = r.resolve(module, name, 0)?;
    let Item::Fn(f) = item else { return None };
    let mut signature: Signature = parse_quote!(fn end_of_text(code:&str)->Option<usize>);
    signature.ident = f.sig.ident.clone();
    if !f.attrs.iter().all(doc) || tokens(&f.sig) != tokens(&signature) {
        return None;
    }
    let expected: Block = parse_quote!({
        let mut skip = false;
        let mut letters = code.char_indices();
        letters.find_map(|(i, c)| {
            let end = !skip && c == '"';
            skip = !skip && c == '\\';
            end.then_some(i)
        })
    });
    if tokens(&f.block) != tokens(&expected) {
        return None;
    }
    r.unshadowed(&path, "Option")?;
    remember(r, &path, name, f.span())?;
    let helper = "hopper_quote_end_byte";
    r.helpers.insert(
        helper.into(),
        r#"priv fn hopper_quote_end_byte(code:str)->Option<u64>{
    let skip=false
    for (i,c) in code.char_indices(){
        let end=!skip&&c==34u32
        skip=!skip&&c==92u32
        if end{return .Some(i)}
    }
    .None
}"#
        .into(),
    );
    Some(helper.into())
}

// Specialization of a closed formatter loop shape. All branches, including
// malformed widths and extra arguments, are checked against the entire AST;
// only the dependency calls are linked to the resolved aggregate graph.
pub(super) fn formatter_shape(body: &Block) -> bool {
    let expected: Block = parse_quote!({
        let why = "String.format";
        let written = format.code.strip_prefix('"').and_then(|c| c.strip_suffix('"')).ok_or(why)?;
        let (mut out, mut args) = (String::new(), String::new());
        let (mut letters, mut next) = (written.chars(), rest.iter());
        while let Some(c) = letters.next() {
            match c {
                '{' => out += "{{",
                '}' => out += "}}",
                '%' => {
                    let mut width = String::new();
                    let kind = loop {
                        match letters.next().ok_or(why)? {
                            c if c.is_ascii_digit() => width.push(c),
                            c => break c,
                        }
                    };
                    if kind == '%' && width.is_empty() {
                        out.push('%');
                        continue;
                    }
                    let arg = next.next().ok_or(why)?;
                    let padded = width.is_empty() || width.starts_with('0') && width.len() == 2;
                    match kind {
                        's' if width.is_empty() => out += "{}",
                        'd' if arg.ty.is_whole() && width.is_empty() => out += "{}",
                        'd' if arg.ty.is_whole() && padded => out += &format!("{{:{width}}}"),
                        _ => return no(why),
                    }
                    args += &format!(", {}", self.shown(arg)?);
                }
                c => out.push(c),
            }
        }
        if next.next().is_some() {
            return no(why);
        }
        Ok(Ex::atom(format!("format!(\"{out}\"{args})"), Str))
    });
    tokens(body) == tokens(&expected)
}
pub(super) fn formatter(r: &mut R, f: &Function) -> Option<String> {
    let signature: Signature = parse_quote!(fn formatted(&mut self,format:&Ex,rest:&[Ex])->Res<Ex>);
    if !r.method_keys_projection || tokens(&f.sig) != tokens(&signature) || !formatter_shape(&f.body) {
        return None;
    }
    r.error_helper(&f.module, "no")?;
    let owner = f.owner.as_ref()?;
    let (path, fields) = r.context_methods.get("shown")?.clone();
    if fields != BTreeSet::from(["all".to_string()]) {
        return None;
    }
    let shown = r.fn_load(&path, Some(owner), "shown")?;
    r.ensure(&shown)?;
    let ex_path = r.schemas.get("Ex")?.module.clone();
    let atom = r.fn_load(&ex_path, Some("Ex"), "atom")?;
    r.ensure(&atom)?;
    let ty_path = r.schemas.get("Ty")?.module.clone();
    let whole = r.fn_load(&ty_path, Some("Ty"), "is_whole")?;
    r.ensure(&whole)?;
    let shown_name = r.fname(&shown);
    let atom_name = r.fname(&atom);
    let whole_name = r.fname(&whole);
    let template = r#"{
    if format.code.len()<2u64 || !format.code.starts_with("\"") || !format.code.ends_with("\""){return .Err("String.format")}
    let written=format.code[1u64..format.code.len()-1u64].clone()
    let letters:Vec<u32>=[]
    for (_,c) in written.char_indices(){letters.push(c+0u32)}
    let out=""
    let args=""
    let i=0u64
    let next=0u64
    while i<letters.len(){
        let c=letters[i]
        i=i+1u64
        if c==123u32{out.push("{{")}
        else if c==125u32{out.push("}}")}
        else if c==37u32{
            let width=""
            while i<letters.len()&&letters[i]>=48u32&&letters[i]<=57u32{
                width.push(std.text.from_scalar(letters[i]));i=i+1u64
            }
            if i==letters.len(){return .Err("String.format")}
            let kind=letters[i];i=i+1u64
            if kind==37u32&&width.is_empty(){out.push("%");continue}
            if next==rest.len(){return .Err("String.format")}
            let arg=rest[next];next=next+1u64
            let padded=width.is_empty()||(width.starts_with("0")&&width.len()==2u64)
            if kind==115u32&&width.is_empty(){out.push("{}")}
            else if kind==100u32&&WHOLE(arg.ty)&&width.is_empty(){out.push("{}")}
            else if kind==100u32&&WHOLE(arg.ty)&&padded{out.push("{:");out.push(width);out.push("}")}
            else{return .Err("String.format")}
            args.push(", ")
            args.push(SHOWN(hopper_field_all,arg)?)
        }
        else{out.push(std.text.from_scalar(c))}
    }
    if next!=rest.len(){return .Err("String.format")}
    .Ok(ATOM("format!(\"${out}\"${args})",Ty.Str))
}"#;
    Some(template.replace("WHOLE", &whole_name).replace("SHOWN", &shown_name).replace("ATOM", &atom_name))
}
