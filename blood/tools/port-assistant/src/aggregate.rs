//! Closed aggregate drafts: resolve actual named records, algebraic enum
//! variants, and their local/imported methods. No dynamic calls or trait guesses.
use super::*;

#[derive(Clone, Debug, PartialEq, Eq)]
enum A {
    Text,
    Bool,
    U8,
    U64,
    Named(String),
    Boxed(Box<A>),
    Unit,
}
impl A {
    fn blood(&self) -> String {
        match self {
            A::Text => "str".into(),
            A::Bool => "bool".into(),
            A::U8 => "u8".into(),
            A::U64 => "u64".into(),
            A::Named(n) => n.clone(),
            A::Boxed(a) => format!("Box<{}>", a.blood()),
            A::Unit => "()".into(),
        }
    }
    fn scalar(&self) -> bool {
        matches!(self, A::Text | A::Bool | A::U8 | A::U64)
    }
}
#[derive(Clone)]
struct V {
    code: String,
    k: A,
    owned: bool,
}
impl V {
    fn new(code: impl Into<String>, k: A) -> Self {
        Self { code: code.into(), k, owned: true }
    }
}
#[derive(Clone)]
struct Param {
    n: String,
    k: A,
    by_move: bool,
    mutable: bool,
}
#[derive(Clone)]
struct Function {
    module: String,
    owner: Option<String>,
    sig: Signature,
    body: Block,
    params: Vec<Param>,
    ret: A,
    src: String,
}
#[derive(Clone)]
enum Shape {
    Record(BTreeMap<String, A>),
    Enum(BTreeMap<String, Vec<A>>),
}
#[derive(Clone)]
struct Schema {
    module: String,
    shape: Shape,
    copy: bool,
    eq: bool,
    src: String,
    text: String,
}
#[derive(Serialize, Clone)]
pub(super) struct Evidence {
    pub path: String,
    pub symbol: String,
    pub source: String,
}
#[derive(Clone)]
struct Module {
    text: String,
    items: Vec<Item>,
    imports: BTreeMap<String, Vec<String>>,
}
fn doc(a: &Attribute) -> bool {
    a.path().is_ident("doc")
}
fn allowed(a: &Attribute) -> bool {
    doc(a) || a.path().is_ident("derive")
}
fn split_use(t: &UseTree, prefix: Vec<String>, out: &mut BTreeMap<String, Vec<Vec<String>>>, glob: &mut bool) {
    match t {
        UseTree::Path(p) => {
            let mut pre = prefix;
            pre.push(p.ident.to_string());
            split_use(&p.tree, pre, out, glob)
        }
        UseTree::Group(g) => {
            for t in &g.items {
                split_use(t, prefix.clone(), out, glob)
            }
        }
        UseTree::Name(n) => {
            let mut pre = prefix;
            let name = n.ident.to_string();
            if name == "self" {
                if let Some(n) = pre.last().cloned() {
                    out.entry(n).or_default().push(pre)
                }
            } else {
                pre.push(name.clone());
                out.entry(name).or_default().push(pre)
            }
        }
        UseTree::Rename(n) => {
            let mut pre = prefix;
            pre.push(n.ident.to_string());
            out.entry(n.rename.to_string()).or_default().push(pre)
        }
        UseTree::Glob(_) => *glob = true,
    }
}
fn moddir(path: &str) -> Option<std::path::PathBuf> {
    let p = Path::new(path);
    let par = p.parent()?;
    if matches!(p.file_name()?.to_str()?, "mod.rs" | "lib.rs" | "main.rs") {
        Some(par.to_owned())
    } else {
        Some(par.join(p.file_stem()?))
    }
}
struct R {
    root: String,
    modules: BTreeMap<String, Module>,
    schemas: BTreeMap<String, Schema>,
    busy: BTreeMap<String, String>,
    functions: BTreeMap<String, Function>,
    rendered: BTreeMap<String, String>,
    rendering: BTreeSet<String>,
    root_fn: String,
}
impl R {
    fn module(&mut self, path: &str) -> Option<Module> {
        if let Some(m) = self.modules.get(path) {
            return Some(m.clone());
        }
        if self.modules.len() > 16 {
            return None;
        }
        let text = source(&self.root, path).ok()?;
        let parsed = syn::parse_file(&text).ok()?;
        if !parsed.attrs.iter().all(doc) {
            return None;
        }
        let mut im = BTreeMap::new();
        let mut glob = false;
        for i in &parsed.items {
            if let Item::Use(u) = i {
                if u.attrs.iter().all(doc) && u.leading_colon.is_none() {
                    split_use(&u.tree, vec![], &mut im, &mut glob)
                } else {
                    return None;
                }
            }
        }
        if glob || im.values().any(|v| v.len() != 1) {
            return None;
        }
        let imports = im.into_iter().map(|(n, v)| (n, v.into_iter().next().unwrap())).collect();
        let m = Module { text, items: parsed.items, imports };
        self.modules.insert(path.into(), m.clone());
        Some(m)
    }
    fn module_at(&self, dir: &Path) -> Option<String> {
        let a = dir.with_extension("rs");
        let b = dir.join("mod.rs");
        let found = [a, b].into_iter().filter(|p| Path::new(&self.root).join(p).is_file()).collect::<Vec<_>>();
        if found.len() != 1 {
            return None;
        };
        let x = found[0].to_str()?.to_owned();
        safe_rel(&x).ok()?;
        Some(x)
    }
    // Resolve type names from their actual defining module, following explicit
    // non-conditional module and re-export paths. Reject ambiguous names.
    fn resolve(&mut self, module: &str, name: &str, depth: usize) -> Option<(String, Item)> {
        if depth > 6 {
            return None;
        }
        let m = self.module(module)?;
        let defs = m
            .items
            .iter()
            .filter(|i| match i {
                Item::Struct(x) => x.ident == name,
                Item::Enum(x) => x.ident == name,
                _ => false,
            })
            .cloned()
            .collect::<Vec<_>>();
        if defs.len() == 1 && !m.imports.contains_key(name) {
            return Some((module.into(), defs[0].clone()));
        }
        if !defs.is_empty() {
            return None;
        }
        let imp = m.imports.get(name)?;
        if imp.len() < 2 {
            return None;
        }
        let mut base = moddir(module)?;
        let mut i = 0;
        match imp[0].as_str() {
            "super" => {
                while i + 1 < imp.len() && imp[i] == "super" {
                    if !base.pop() {
                        return None;
                    };
                    i += 1
                }
            }
            "self" => i = 1,
            _ => {}
        }
        // Path segments must be real module declarations (no rewriting aliases
        // into filenames based merely on the final type name).
        let mut cur = if i > 0 && imp[0] == "self" {
            module.into()
        } else if i > 0 {
            self.module_at(&base)?
        } else {
            module.into()
        };
        for seg in &imp[i..imp.len() - 1] {
            let parent = self.module(&cur)?;
            if !parent
                .items
                .iter()
                .any(|x| matches!(x,Item::Mod(m) if m.ident==seg.as_str()&&m.content.is_none()&&m.attrs.iter().all(doc)))
            {
                return None;
            }
            base.push(seg);
            cur = self.module_at(&base)?;
        }
        self.resolve(&cur, imp.last()?, depth + 1)
    }
    fn variant_import(&mut self, module: &str, variant: &str, owner: &str, depth: usize) -> Option<()> {
        if depth > 6 {
            return None;
        }
        let m = self.module(module)?;
        let imp = m.imports.get(variant)?;
        if imp.len() == 2 && imp[0] == owner && imp[1] == variant {
            let (defined, _) = self.resolve(module, owner, 0)?;
            return (self.schemas.get(owner)?.module == defined).then_some(());
        }
        if imp.last()?.as_str() != variant {
            return None;
        }
        let mut base = moddir(module)?;
        let mut i = 0;
        if imp.first()?.as_str() == "super" {
            while i + 1 < imp.len() && imp[i] == "super" {
                if !base.pop() {
                    return None;
                }
                i += 1
            }
        } else if imp.first()?.as_str() == "self" {
            i = 1
        } else {
            return None;
        }
        let mut cur = if imp[0] == "self" { module.into() } else { self.module_at(&base)? };
        for seg in &imp[i..imp.len() - 1] {
            let m = self.module(&cur)?;
            if !m
                .items
                .iter()
                .any(|it| matches!(it,Item::Mod(m) if m.ident==seg.as_str()&&m.content.is_none()&&m.attrs.iter().all(doc)))
            {
                return None;
            }
            base.push(seg);
            cur = self.module_at(&base)?;
        }
        self.variant_import(&cur, variant, owner, depth + 1)
    }
    fn unshadowed(&mut self, module: &str, n: &str) -> Option<()> {
        let m = self.module(module)?;
        if m.imports.contains_key(n)
            || m.items.iter().any(|i| match i {
                Item::Struct(x) => x.ident == n,
                Item::Enum(x) => x.ident == n,
                Item::Type(x) => x.ident == n,
                Item::Trait(x) => x.ident == n,
                Item::Mod(x) => x.ident == n,
                _ => false,
            })
        {
            None
        } else {
            Some(())
        }
    }
    fn kind(&mut self, module: &str, t: &Type, owner: Option<&str>) -> Option<A> {
        match t {
            Type::Reference(r) if r.mutability.is_none() => self.kind(module, &r.elem, owner),
            Type::Tuple(t) if t.elems.is_empty() => Some(A::Unit),
            Type::ImplTrait(t) => {
                // Explicit adapter: caller performs original Into<String>
                // coercion. Arbitrary trait code is never synthesized.
                if t.bounds.len() != 1 {
                    return None;
                }
                let TypeParamBound::Trait(tr) = t.bounds.first()? else { return None };
                if tr.modifier != TraitBoundModifier::None || tr.lifetimes.is_some() {
                    return None;
                }
                let seg = tr.path.segments.first()?;
                if tr.path.segments.len() != 1 || seg.ident != "Into" {
                    return None;
                }
                self.unshadowed(module, "Into")?;
                self.unshadowed(module, "String")?;
                let PathArguments::AngleBracketed(a) = &seg.arguments else { return None };
                if a.args.len() != 1
                    || !matches!(a.args.first()?,GenericArgument::Type(Type::Path(p)) if p.path.is_ident("String"))
                {
                    return None;
                }
                Some(A::Text)
            }
            Type::Path(p) if p.qself.is_none() && p.path.leading_colon.is_none() && p.path.segments.len() == 1 => {
                let s = p.path.segments.first()?;
                let n = s.ident.to_string();
                if n == "Box" {
                    self.unshadowed(module, "Box")?;
                    let PathArguments::AngleBracketed(a) = &s.arguments else { return None };
                    if a.args.len() != 1 {
                        return None;
                    }
                    let GenericArgument::Type(t) = a.args.first()? else { return None };
                    return Some(A::Boxed(Box::new(self.kind(module, t, owner)?)));
                }
                if !s.arguments.is_none() {
                    return None;
                }
                match n.as_str() {
                    "String" | "str" => {
                        self.unshadowed(module, &n)?;
                        Some(A::Text)
                    }
                    "bool" => Some(A::Bool),
                    "u8" => Some(A::U8),
                    "usize" | "u64" => Some(A::U64),
                    "Self" => Some(A::Named(owner?.into())),
                    _ => {
                        self.schema(module, &n)?;
                        Some(A::Named(n))
                    }
                }
            }
            _ => None,
        }
    }
    fn schema(&mut self, module: &str, n: &str) -> Option<()> {
        let (defined, item) = self.resolve(module, n, 0)?;
        // Renamed imports cannot change nominal identity.
        let id = match &item {
            Item::Struct(s) => s.ident.to_string(),
            Item::Enum(s) => s.ident.to_string(),
            _ => return None,
        };
        if id != n || !n.as_bytes().first()?.is_ascii_uppercase() {
            return None;
        }
        if let Some(s) = self.schemas.get(n) {
            return (s.module == defined).then_some(());
        }
        if let Some(p) = self.busy.get(n) {
            return (p == &defined).then_some(());
        }
        if self.schemas.len() + self.busy.len() > 12 {
            return None;
        }
        let m = self.module(&defined)?;
        let (attrs, generics) = match &item {
            Item::Struct(s) => (&s.attrs, &s.generics),
            Item::Enum(e) => (&e.attrs, &e.generics),
            _ => return None,
        };
        if !generics.params.is_empty() || generics.where_clause.is_some() || !attrs.iter().all(allowed) {
            return None;
        }
        let mut derives = BTreeSet::new();
        for a in attrs.iter().filter(|a| a.path().is_ident("derive")) {
            for p in a.parse_args_with(Punctuated::<syn::Path, Token![,]>::parse_terminated).ok()? {
                if p.segments.len() != 1 {
                    return None;
                }
                let v = p.segments[0].ident.to_string();
                if !["Debug", "Clone", "Copy", "PartialEq", "Eq", "PartialOrd", "Ord"].contains(&v.as_str()) {
                    return None;
                };
                derives.insert(v);
            }
        }
        if !derives.contains("Clone") {
            return None;
        }
        for i in &m.items {
            if let Item::Impl(im) = i {
                if matches!(im.self_ty.as_ref(),Type::Path(p) if p.path.is_ident(n)) {
                    if im.trait_.is_some() {
                        return None;
                    }
                    if !im.attrs.iter().all(doc) || !im.generics.params.is_empty() || im.generics.where_clause.is_some() {
                        return None;
                    }
                }
            }
        }
        let copy = derives.contains("Copy");
        let eq = derives.contains("Eq") && derives.contains("PartialEq");
        self.busy.insert(n.into(), defined.clone());
        let prefix = match (copy, eq) {
            (true, true) => "@derive(Copy,Eq)\n",
            (true, false) => "@derive(Copy)\n",
            (false, true) => "@derive(Eq)\n",
            _ => "",
        };
        let (shape, text) = match &item {
            Item::Struct(s) => {
                let Fields::Named(fs) = &s.fields else { return None };
                let mut fields = BTreeMap::new();
                let mut render = vec![];
                for f in &fs.named {
                    if !f.attrs.iter().all(doc) || matches!(f.ty, Type::Reference(_)) {
                        return None;
                    }
                    let k = self.kind(&defined, &f.ty, Some(n))?;
                    let name = f.ident.as_ref()?.to_string();
                    if ident(&name) != name {
                        return None;
                    }
                    fields.insert(name.clone(), k.clone());
                    render.push(format!("pub {name}:{}", k.blood()));
                }
                (Shape::Record(fields), format!("{prefix}pub struct {n} {{ {} }}", render.join(", ")))
            }
            Item::Enum(e) => {
                let mut variants = BTreeMap::new();
                let mut render = vec![];
                for v in &e.variants {
                    if v.discriminant.is_some() || !v.attrs.iter().all(doc) {
                        return None;
                    }
                    let name = v.ident.to_string();
                    let mut fields = vec![];
                    match &v.fields {
                        Fields::Unit => {}
                        Fields::Unnamed(fs) => {
                            for f in &fs.unnamed {
                                if !f.attrs.iter().all(doc) || matches!(f.ty, Type::Reference(_)) {
                                    return None;
                                }
                                fields.push(self.kind(&defined, &f.ty, Some(n))?)
                            }
                        }
                        _ => return None,
                    }
                    render.push(if fields.is_empty() {
                        name.clone()
                    } else {
                        format!("{name}({})", fields.iter().map(A::blood).collect::<Vec<_>>().join(", "))
                    });
                    variants.insert(name, fields);
                }
                (Shape::Enum(variants), format!("{prefix}pub enum {n} {{ {} }}", render.join(", ")))
            }
            _ => return None,
        };
        self.busy.remove(n);
        self.schemas.insert(n.into(), Schema { module: defined, shape, copy, eq, src: span_text(&m.text, item.span()), text });
        Some(())
    }
    fn copy(&self, k: &A) -> bool {
        match k {
            A::Bool | A::U8 | A::U64 | A::Unit => true,
            A::Named(n) => self.schemas.get(n).is_some_and(|s| s.copy),
            _ => false,
        }
    }
    fn fname(&self, key: &str) -> String {
        if key == self.root_fn {
            key.rsplit("::").next().unwrap().into()
        } else {
            format!("hopper_{}", key.replace("::", "_").to_ascii_lowercase())
        }
    }
    fn fn_load(&mut self, module: &str, own: Option<&str>, name: &str) -> Option<String> {
        let key = own.map(|o| format!("{o}::{name}")).unwrap_or_else(|| format!("free::{name}"));
        if let Some(f) = self.functions.get(&key) {
            return (f.module == module).then_some(key);
        }
        if self.functions.len() > 32 {
            return None;
        }
        let m = self.module(module)?;
        let mut candidates = vec![];
        for i in &m.items {
            match i {
                Item::Impl(im)
                    if own.is_some()
                        && im.trait_.is_none()
                        && matches!(im.self_ty.as_ref(),Type::Path(p) if p.path.is_ident(own.unwrap())) =>
                {
                    if !im.attrs.iter().all(doc) || !im.generics.params.is_empty() || im.generics.where_clause.is_some() {
                        return None;
                    }
                    for it in &im.items {
                        if let ImplItem::Fn(f) = it {
                            if f.sig.ident == name {
                                candidates.push((f.attrs.clone(), f.sig.clone(), f.block.clone(), span_text(&m.text, f.span())))
                            }
                        }
                    }
                }
                Item::Fn(f) if own.is_none() && f.sig.ident == name => {
                    candidates.push((f.attrs.clone(), f.sig.clone(), *f.block.clone(), span_text(&m.text, f.span())))
                }
                _ => {}
            }
        }
        if candidates.len() != 1 {
            return None;
        }
        let (attrs, sig, body, src) = candidates.pop()?;
        if !attrs.iter().all(doc)
            || sig.asyncness.is_some()
            || sig.constness.is_some()
            || sig.unsafety.is_some()
            || sig.abi.is_some()
            || !sig.generics.params.is_empty()
            || sig.generics.where_clause.is_some()
            || sig.variadic.is_some()
        {
            return None;
        }
        let mut params = vec![];
        for p in &sig.inputs {
            match p {
                FnArg::Receiver(r) if r.colon_token.is_none() && !(r.reference.is_some() && r.mutability.is_some()) => params
                    .push(Param {
                        n: "self".into(),
                        k: A::Named(own?.into()),
                        by_move: r.reference.is_none(),
                        mutable: r.mutability.is_some(),
                    }),
                FnArg::Typed(t) => {
                    let Pat::Ident(p) = t.pat.as_ref() else { return None };
                    if p.by_ref.is_some() || p.subpat.is_some() {
                        return None;
                    }
                    let k = self.kind(module, &t.ty, own)?;
                    if p.ident.to_string().starts_with("hopper_") {
                        return None;
                    }
                    params.push(Param {
                        n: p.ident.to_string(),
                        k,
                        by_move: !matches!(t.ty.as_ref(), Type::Reference(_)),
                        mutable: p.mutability.is_some(),
                    })
                }
                _ => return None,
            }
        }
        let ret = match &sig.output {
            ReturnType::Default => A::Unit,
            ReturnType::Type(_, t) => self.kind(module, t, own)?,
        };
        if matches!(&sig.output,ReturnType::Type(_,t) if matches!(t.as_ref(),Type::Reference(r) if !matches!(r.elem.as_ref(),Type::Path(p) if p.path.is_ident("str")) || r.lifetime.as_ref().is_none_or(|lt| lt.ident!="static")))
        {
            return None;
        }
        self.functions
            .insert(key.clone(), Function { module: module.into(), owner: own.map(str::to_string), sig, body, params, ret, src });
        Some(key)
    }
    fn ensure(&mut self, key: &str) -> Option<()> {
        if self.rendered.contains_key(key) || self.rendering.contains(key) {
            return Some(());
        }
        self.rendering.insert(key.into());
        let f = self.functions.get(key)?.clone();
        let mut env = BTreeMap::new();
        let mut args = vec![];
        for p in &f.params {
            let n = var(&p.n);
            let prefix = if p.by_move && !self.copy(&p.k) {
                "move "
            } else if p.mutable {
                "mut "
            } else {
                ""
            };
            args.push(format!("{prefix}{n}:{}", p.k.blood()));
            env.insert(p.n.clone(), Binding { k: p.k.clone(), owned: p.by_move, mutable: p.mutable, code: n });
        }
        let mut lower = L { r: self, f: &f, env };
        let body = lower.block(&f.body, &f.ret)?;
        let name = lower.r.fname(key);
        let ret = if f.ret == A::Unit { String::new() } else { format!(" -> {}", f.ret.blood()) };
        let code = format!("pub fn {name}({}){ret} {body}", args.join(", "));
        lower.r.rendered.insert(key.into(), code);
        lower.r.rendering.remove(key);
        Some(())
    }
}
fn var(n: &str) -> String {
    if n == "self" { "hopper_self".into() } else { ident(n) }
}
#[derive(Clone)]
struct Binding {
    k: A,
    owned: bool,
    mutable: bool,
    code: String,
}
struct L<'a> {
    r: &'a mut R,
    f: &'a Function,
    env: BTreeMap<String, Binding>,
}
impl<'a> L<'a> {
    fn read(&mut self, e: &Expr, k: &A) -> Option<V> {
        let v = self.expr(e, Some(k))?;
        (v.k == *k).then_some(v)
    }
    fn autoderef(&self, mut v: V) -> V {
        while let A::Boxed(k) = v.k {
            v.code = format!("{}.view()", v.code);
            v.k = *k;
            v.owned = false
        }
        v
    }
    fn call(&mut self, key: String, vals: Vec<V>) -> Option<V> {
        let f = self.r.functions.get(&key)?.clone();
        if f.params.len() != vals.len() {
            return None;
        }
        let mut args = vec![];
        for (v, p) in vals.into_iter().zip(&f.params) {
            if v.k != p.k {
                return None;
            }
            let prefix = if p.by_move && !self.r.copy(&p.k) {
                if !v.owned {
                    return None;
                };
                "move "
            } else {
                ""
            };
            // Blood's move qualifier is used only on actual places; an owned
            // temporary already transfers to the by-move parameter.
            let prefix = if v.code.contains('(') || v.code.starts_with('"') || v.code.contains('{') { "" } else { prefix };
            args.push(format!("{prefix}{}", v.code));
        }
        self.r.ensure(&key)?;
        Some(V::new(format!("{}({})", self.r.fname(&key), args.join(", ")), f.ret))
    }
    fn variant(&mut self, path: &syn::Path, expected: Option<&A>) -> Option<(String, String, Vec<A>)> {
        let n = path.segments.last()?.ident.to_string();
        if path.segments.iter().any(|s| !s.arguments.is_none()) {
            return None;
        }
        let owner = if path.segments.len() == 2 {
            path.segments.first()?.ident.to_string()
        } else if path.segments.len() == 1 {
            let A::Named(t) = expected? else { return None };
            self.r.variant_import(&self.f.module, &n, t, 0)?;
            t.clone()
        } else {
            return None;
        };
        self.r.schema(&self.f.module, &owner)?;
        let Shape::Enum(v) = &self.r.schemas.get(&owner)?.shape else { return None };
        let ks = v.get(&n)?.clone();
        Some((owner, n, ks))
    }
    fn literal(&self, l: &Lit, expected: Option<&A>) -> Option<V> {
        Some(match l {
            Lit::Str(s) => V::new(bstr(&s.value()), A::Text),
            Lit::Char(c) => V::new(bstr(&c.value().to_string()), A::Text),
            Lit::Bool(b) => V::new(b.value.to_string(), A::Bool),
            Lit::Int(i) => {
                let k = match i.suffix() {
                    "u8" => A::U8,
                    "usize" | "u64" => A::U64,
                    "" => expected?.clone(),
                    _ => return None,
                };
                if !matches!(k, A::U8 | A::U64) {
                    return None;
                }
                let x = i.base10_parse::<u64>().ok()?;
                if k == A::U8 && x > 255 {
                    return None;
                }
                V::new(format!("{x}{}", k.blood()), k)
            }
            _ => return None,
        })
    }
    fn path(&mut self, p: &ExprPath, expected: Option<&A>) -> Option<V> {
        if p.qself.is_some() {
            return None;
        }
        if p.path.segments.len() == 1 {
            let n = p.path.segments[0].ident.to_string();
            if let Some(b) = self.env.get(&n) {
                return Some(V { code: b.code.clone(), k: b.k.clone(), owned: b.owned || self.r.copy(&b.k) });
            }
            let m = self.r.module(&self.f.module)?;
            let cs = m
                .items
                .iter()
                .filter_map(|i| match i {
                    Item::Const(c) if c.ident == n => Some(c),
                    _ => None,
                })
                .collect::<Vec<_>>();
            if cs.len() == 1 && !m.imports.contains_key(&n) && cs[0].attrs.iter().all(doc) {
                let k = self.r.kind(&self.f.module, &cs[0].ty, self.f.owner.as_deref())?;
                let Expr::Lit(l) = cs[0].expr.as_ref() else { return None };
                let v = self.literal(&l.lit, Some(&k))?;
                if v.k != k {
                    return None;
                }
                return Some(v);
            }
        }
        let (o, n, ks) = self.variant(&p.path, expected)?;
        if !ks.is_empty() {
            return None;
        };
        Some(V::new(format!("{o}.{n}"), A::Named(o)))
    }
    fn condition(&mut self, e: &Expr) -> Option<String> {
        Some(self.read(e, &A::Bool)?.code)
    }
    fn expr(&mut self, e: &Expr, expected: Option<&A>) -> Option<V> {
        match e {
            Expr::Path(p) => self.path(p, expected),
            Expr::Lit(l) => self.literal(&l.lit, expected),
            Expr::Paren(p) => self.expr(&p.expr, expected).map(|mut v| {
                v.code = format!("({})", v.code);
                v
            }),
            Expr::Group(p) => self.expr(&p.expr, expected),
            Expr::Reference(r) if r.mutability.is_none() => self.expr(&r.expr, expected).map(|mut v| {
                v.owned = false;
                v
            }),
            Expr::Field(f) => {
                let v = self.expr(&f.base, None)?;
                let v = self.autoderef(v);
                let A::Named(n) = &v.k else { return None };
                let Shape::Record(fields) = &self.r.schemas.get(n)?.shape else { return None };
                let Member::Named(n) = &f.member else { return None };
                let k = fields.get(&n.to_string())?.clone();
                Some(V { code: format!("{}.{}", v.code, n), owned: v.owned || self.r.copy(&k), k })
            }
            Expr::Unary(u) => match u.op {
                UnOp::Not(_) => Some(V::new(format!("!({})", self.read(&u.expr, &A::Bool)?.code), A::Bool)),
                UnOp::Deref(_) => {
                    let mut v = self.expr(&u.expr, None)?;
                    if let A::Boxed(k) = v.k {
                        v.k = *k;
                        v.code = format!("{}.view()", v.code)
                    } else if v.owned
                        && !matches!(u.expr.as_ref(),Expr::Path(p) if p.path.segments.len()==1&&self.env.get(&p.path.segments[0].ident.to_string()).is_some_and(|b|!b.owned))
                    {
                        return None;
                    }
                    v.owned = self.r.copy(&v.k);
                    Some(v)
                }
                _ => None,
            },
            Expr::Binary(b) => {
                let op = match b.op {
                    BinOp::And(_) => "&&",
                    BinOp::Or(_) => "||",
                    BinOp::Eq(_) => "==",
                    BinOp::Ne(_) => "!=",
                    BinOp::Lt(_) => "<",
                    BinOp::Le(_) => "<=",
                    BinOp::Gt(_) => ">",
                    BinOp::Ge(_) => ">=",
                    _ => return None,
                };
                let (l, r) = if op == "&&" || op == "||" {
                    (self.read(&b.left, &A::Bool)?, self.read(&b.right, &A::Bool)?)
                } else {
                    let l = self.expr(&b.left, None)?;
                    let r = self.read(&b.right, &l.k)?;
                    if !l.k.scalar()
                        && !matches!(&l.k,A::Named(n) if ["==","!="].contains(&op)&&self.r.schemas.get(n).is_some_and(|s|s.eq))
                    {
                        return None;
                    };
                    (l, r)
                };
                Some(V::new(format!("({} {op} {})", l.code, r.code), A::Bool))
            }
            Expr::MethodCall(m) => {
                if m.turbofish.is_some() {
                    return None;
                }
                let v = self.expr(&m.receiver, None)?;
                let method = m.method.to_string();
                if method == "clone" && matches!(v.k, A::Boxed(_)) {
                    return None;
                }
                let v = self.autoderef(v);
                match (method.as_str(), &v.k, m.args.len()) {
                    ("clone", _, 0) => {
                        return Some(V::new(
                            format!("{}.{}()", v.code, if v.code.contains(".view()") { "to_owned" } else { "clone" }),
                            v.k,
                        ));
                    }
                    ("into", &A::Text, 0) => {
                        return Some(if v.owned { v } else { V::new(format!("{}.clone()", v.code), A::Text) });
                    }
                    ("to_string", &A::Text, 0) => return Some(V::new(format!("{}.clone()", v.code), A::Text)),
                    ("starts_with" | "ends_with" | "contains", &A::Text, 1) => {
                        let a = self.read(m.args.first()?, &A::Text)?;
                        return Some(V::new(format!("{}.{method}({})", v.code, a.code), A::Bool));
                    }
                    ("is_empty", &A::Text, 0) => return Some(V::new(format!("{}.is_empty()", v.code), A::Bool)),
                    _ => {}
                }
                let A::Named(n) = &v.k else { return None };
                let module = self.r.schemas.get(n)?.module.clone();
                let key = self.r.fn_load(&module, Some(n), &method)?;
                let def = self.r.functions.get(&key)?.clone();
                if def.params.first()?.n != "self" || def.params.len() != m.args.len() + 1 {
                    return None;
                }
                let mut vals = vec![v];
                for (arg, p) in m.args.iter().zip(def.params.iter().skip(1)) {
                    vals.push(self.read(arg, &p.k)?)
                }
                self.call(key, vals)
            }
            Expr::Call(c) => {
                let Expr::Path(p) = c.func.as_ref() else { return None };
                let s = &p.path.segments;
                if s.iter().any(|s| !s.arguments.is_none()) {
                    return None;
                }
                if s.len() == 2 && s[0].ident == "String" && s[1].ident == "new" && c.args.is_empty() {
                    self.r.unshadowed(&self.f.module, "String")?;
                    return Some(V::new("\"\"", A::Text));
                }
                if let Some((o, n, ks)) = self.variant(&p.path, expected) {
                    if ks.len() != c.args.len() {
                        return None;
                    }
                    let args =
                        c.args.iter().zip(ks.iter()).map(|(a, k)| self.read(a, k).map(|v| v.code)).collect::<Option<Vec<_>>>()?;
                    return Some(V::new(format!("{o}.{n}({})", args.join(", ")), A::Named(o)));
                }
                let key = if s.len() == 2 {
                    let own = if s[0].ident == "Self" { self.f.owner.clone()? } else { s[0].ident.to_string() };
                    self.r.schema(&self.f.module, &own)?;
                    let module = self.r.schemas.get(&own)?.module.clone();
                    self.r.fn_load(&module, Some(&own), &s[1].ident.to_string())?
                } else if s.len() == 1 {
                    self.r.fn_load(&self.f.module, None, &s[0].ident.to_string())?
                } else {
                    return None;
                };
                let def = self.r.functions.get(&key)?.clone();
                if def.params.len() != c.args.len() {
                    return None;
                }
                let vals = c.args.iter().zip(&def.params).map(|(a, p)| self.read(a, &p.k)).collect::<Option<Vec<_>>>()?;
                self.call(key, vals)
            }
            Expr::Struct(s) => {
                if s.qself.is_some() || s.path.segments.len() != 1 {
                    return None;
                }
                let n = if s.path.is_ident("Self") { self.f.owner.clone()? } else { s.path.segments[0].ident.to_string() };
                self.r.schema(&self.f.module, &n)?;
                let Shape::Record(fields) = self.r.schemas.get(&n)?.shape.clone() else { return None };
                let mut found = BTreeSet::new();
                let mut out = vec![];
                for f in &s.fields {
                    let Member::Named(name) = &f.member else { return None };
                    let name = name.to_string();
                    if !found.insert(name.clone()) {
                        return None;
                    };
                    let k = fields.get(&name)?;
                    let v = self.read(&f.expr, k)?;
                    if !v.owned && !self.r.copy(k) {
                        return None;
                    };
                    out.push(format!("{name}: {}", v.code))
                }
                if let Some(rest) = &s.rest {
                    let v = self.read(rest, &A::Named(n.clone()))?;
                    if !v.owned {
                        return None;
                    };
                    out.push(format!("..{}", v.code))
                } else if fields.len() != found.len() {
                    return None;
                }
                Some(V::new(format!("{n} {{ {} }}", out.join(", ")), A::Named(n)))
            }
            Expr::If(i) => {
                let cond = self.condition(&i.cond)?;
                let k = expected?.clone();
                let then = self.block(&i.then_branch, &k)?;
                let other = if let Some((_, e)) = &i.else_branch {
                    let v = self.read(e, &k)?;
                    format!(
                        " else {}",
                        if matches!(e.as_ref(), Expr::Block(_) | Expr::If(_)) { v.code } else { format!("{{ {} }}", v.code) }
                    )
                } else {
                    if k != A::Unit {
                        return None;
                    };
                    String::new()
                };
                Some(V::new(format!("if {cond} {then}{other}"), k))
            }
            Expr::Block(b) => {
                let k = expected?.clone();
                Some(V::new(self.block(&b.block, &k)?, k))
            }
            Expr::Match(m) => {
                let v = self.expr(&m.expr, None)?;
                let v = self.autoderef(v);
                if v.owned && !self.r.copy(&v.k) {
                    return None;
                }
                let k = expected?.clone();
                let mut arms = vec![];
                for a in &m.arms {
                    if !a.attrs.is_empty() {
                        return None;
                    }
                    let save = self.env.clone();
                    let pat = self.pattern(&a.pat, &v.k)?;
                    let guard = if let Some((_, g)) = &a.guard { format!(" if {}", self.condition(g)?) } else { String::new() };
                    let body = self.read(&a.body, &k)?.code;
                    self.env = save;
                    arms.push(format!("{pat}{guard} => {body}"));
                }
                Some(V::new(format!("match {} {{ {} }}", v.code, arms.join(", ")), k))
            }
            Expr::Macro(m) => self.mac(&m.mac, expected),
            Expr::Return(r) => {
                let k = self.f.ret.clone();
                let v = self.read(r.expr.as_ref()?, &k)?;
                Some(V::new(format!("return {}", v.code), expected.cloned().unwrap_or(A::Unit)))
            }
            Expr::Assign(a) => {
                let root = match a.left.as_ref() {
                    Expr::Path(p) if p.path.segments.len() == 1 => p.path.segments[0].ident.to_string(),
                    Expr::Field(f) => match f.base.as_ref() {
                        Expr::Path(p) if p.path.segments.len() == 1 => p.path.segments[0].ident.to_string(),
                        _ => return None,
                    },
                    _ => return None,
                };
                if !self.env.get(&root)?.mutable {
                    return None;
                }
                let l = self.expr(&a.left, None)?;
                let v = self.read(&a.right, &l.k)?;
                if !v.owned && !self.r.copy(&v.k) {
                    return None;
                }
                Some(V::new(format!("{} = {}", l.code, v.code), A::Unit))
            }
            _ => None,
        }
    }
    fn pattern(&mut self, p: &Pat, k: &A) -> Option<String> {
        match p {
            Pat::Wild(_) => Some("_".into()),
            Pat::Ident(i) if i.mutability.is_none() && i.by_ref.is_none() && i.subpat.is_none() => {
                let n = i.ident.to_string();
                if n.starts_with("hopper_") {
                    return None;
                }
                if let Some((o, n, ks)) = self.variant(&parse_quote!(#i), Some(k)) {
                    if ks.is_empty() {
                        return Some(format!("{o}.{n}"));
                    }
                    return None;
                }
                // Uppercase unqualified names must be a resolved unit variant.
                if n.as_bytes().first()?.is_ascii_uppercase() {
                    return None;
                }
                if self.env.contains_key(&n) {
                    return None;
                }
                self.env.insert(n.clone(), Binding { k: k.clone(), owned: false, mutable: false, code: var(&n) });
                Some(var(&n))
            }
            Pat::Path(p) => {
                let (o, n, ks) = self.variant(&p.path, Some(k))?;
                if !ks.is_empty() || *k != A::Named(o.clone()) {
                    return None;
                };
                Some(format!("{o}.{n}"))
            }
            Pat::TupleStruct(p) => {
                let (o, n, ks) = self.variant(&p.path, Some(k))?;
                if *k != A::Named(o.clone()) {
                    return None;
                }
                if p.elems.len() == 1 && matches!(p.elems.first()?, Pat::Rest(_)) {
                    return Some(format!("{o}.{n}({})", vec!["_"; ks.len()].join(", ")));
                }
                if ks.len() != p.elems.len() {
                    return None;
                }
                let ps = p.elems.iter().zip(&ks).map(|(p, k)| self.pattern(p, k)).collect::<Option<Vec<_>>>()?;
                Some(format!("{o}.{n}({})", ps.join(", ")))
            }
            Pat::Or(o) => {
                let before = self.env.clone();
                let mut ps = vec![];
                let mut after: Option<BTreeMap<String, Binding>> = None;
                for p in &o.cases {
                    self.env = before.clone();
                    ps.push(self.pattern(p, k)?);
                    if let Some(a) = &after {
                        if a.len() != self.env.len()
                            || a.iter().any(|(n, b)| self.env.get(n).is_none_or(|x| x.k != b.k || x.code != b.code))
                        {
                            return None;
                        }
                    } else {
                        after = Some(self.env.clone())
                    }
                }
                self.env = after?;
                Some(ps.join(" | "))
            }
            _ => None,
        }
    }
    fn mac(&mut self, m: &Macro, expected: Option<&A>) -> Option<V> {
        if m.path.is_ident("format") {
            let a = Punctuated::<Expr, Token![,]>::parse_terminated.parse2(m.tokens.clone()).ok()?;
            let Expr::Lit(l) = a.first()? else { return None };
            let Lit::Str(s) = &l.lit else { return None };
            let mut it = s.value().chars().collect::<Vec<_>>().into_iter().peekable();
            let mut out = String::from("\"");
            let mut pos = 1;
            while let Some(c) = it.next() {
                if c == '{' {
                    if it.peek() == Some(&'{') {
                        it.next();
                        out.push('{');
                        continue;
                    }
                    let mut key = String::new();
                    loop {
                        let c = it.next()?;
                        if c == '}' {
                            break;
                        }
                        key.push(c)
                    }
                    let v = if key.is_empty() {
                        let a = a.iter().nth(pos)?;
                        pos += 1;
                        self.expr(a, None)?
                    } else {
                        if key.is_empty() || !key.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'_') {
                            return None;
                        }
                        let p: syn::Ident = syn::parse_str(&key).ok()?;
                        let e: Expr = parse_quote!(#p);
                        self.expr(&e, None)?
                    };
                    if !v.k.scalar() {
                        return None;
                    }
                    out.push_str(&format!("${{{}}}", v.code));
                } else if c == '}' {
                    if it.next() != Some('}') {
                        return None;
                    }
                    out.push('}')
                } else {
                    let b = bstr(&c.to_string());
                    out.push_str(&b[1..b.len() - 1])
                }
            }
            if pos != a.len() {
                return None;
            }
            out.push('"');
            return Some(V::new(out, A::Text));
        }
        if m.path.is_ident("matches") {
            let parse = |p: syn::parse::ParseStream| -> syn::Result<(Expr, Pat, Option<Expr>)> {
                let e = p.parse::<Expr>()?;
                p.parse::<Token![,]>()?;
                let pat = Pat::parse_multi_with_leading_vert(p)?;
                let g = if p.peek(Token![if]) {
                    p.parse::<Token![if]>()?;
                    Some(p.parse::<Expr>()?)
                } else {
                    None
                };
                if p.peek(Token![,]) {
                    p.parse::<Token![,]>()?;
                }
                if !p.is_empty() {
                    return Err(p.error("trailing tokens"));
                }
                Ok((e, pat, g))
            };
            let (e, p, g) = parse.parse2(m.tokens.clone()).ok()?;
            let v = self.expr(&e, None)?;
            let v = self.autoderef(v);
            let save = self.env.clone();
            let p = self.pattern(&p, &v.k)?;
            let guard = if let Some(g) = g { format!(" if {}", self.condition(&g)?) } else { String::new() };
            self.env = save;
            return Some(V::new(format!("(match {} {{ {p}{guard} => true, _ => false }})", v.code), A::Bool));
        }
        let _ = expected;
        None
    }
    fn block(&mut self, b: &Block, expected: &A) -> Option<String> {
        let save = self.env.clone();
        let mut out = vec![];
        for (i, s) in b.stmts.iter().enumerate() {
            let last = i + 1 == b.stmts.len();
            match s {
                Stmt::Local(l) => {
                    if !l.attrs.is_empty() {
                        return None;
                    };
                    let init = l.init.as_ref()?;
                    if let Pat::Ident(p) = &l.pat {
                        if p.by_ref.is_some() || p.subpat.is_some() || init.diverge.is_some() {
                            return None;
                        }
                        let n = p.ident.to_string();
                        if n.starts_with("hopper_") {
                            return None;
                        }
                        let mut code = var(&n);
                        if self.env.contains_key(&n) {
                            code = format!("hopper_shadow_{}", n);
                            if self.env.values().any(|b| b.code == code) {
                                return None;
                            }
                        }
                        let v = self.expr(&init.expr, None).or_else(|| self.expr(&init.expr, Some(&A::Text)))?;
                        if !v.owned && !self.r.copy(&v.k) {
                            return None;
                        }
                        self.env.insert(
                            n.clone(),
                            Binding { k: v.k.clone(), owned: true, mutable: p.mutability.is_some(), code: code.clone() },
                        );
                        out.push(format!("let {} = {}", code, v.code));
                    } else {
                        let (_, diverge) = init.diverge.as_ref()?;
                        let v = self.expr(&init.expr, None)?;
                        let pre = self.env.clone();
                        if v.owned && !self.r.copy(&v.k) {
                            return None;
                        }
                        let p = self.pattern(&l.pat, &v.k)?;
                        let post = self.env.clone();
                        self.env = pre;
                        let e = self.read(diverge, &A::Unit)?;
                        self.env = post;
                        out.push(format!("let {p} = {} else {}", v.code, e.code));
                    }
                }
                Stmt::Expr(e, semi) => {
                    let k = if last && semi.is_none() { expected } else { &A::Unit };
                    let v = self.read(e, k)?;
                    if last && semi.is_none() && k != &A::Unit && !v.owned && !self.r.copy(k) {
                        return None;
                    }
                    out.push(v.code)
                }
                _ => return None,
            }
        }
        if b.stmts.is_empty() && expected != &A::Unit {
            return None;
        }
        self.env = save;
        Some(format!("{{\n    {}\n}}", out.join("\n    ")))
    }
}
pub(super) fn emit(f: &Found, ns: &str) -> Option<(String, Vec<Evidence>)> {
    if f.kind != "method" || f.symbol.matches("::").count() != 1 {
        return None;
    }
    let (root, module) = f.source_context.as_ref()?;
    let (owner, name) = f.symbol.split_once("::")?;
    let local = f.local_structs.get(owner)?;
    if !local.attrs.iter().any(|a| {
        a.path().is_ident("derive")
            && a.parse_args_with(Punctuated::<syn::Path, Token![,]>::parse_terminated)
                .ok()
                .is_some_and(|ps| ps.iter().any(|p| p.is_ident("Clone")))
    }) {
        return None;
    }
    if !local.generics.params.is_empty() {
        return None;
    }
    let key = f.symbol.clone();
    let mut r = R {
        root: root.clone(),
        modules: BTreeMap::new(),
        schemas: BTreeMap::new(),
        busy: BTreeMap::new(),
        functions: BTreeMap::new(),
        rendered: BTreeMap::new(),
        rendering: BTreeSet::new(),
        root_fn: key.clone(),
    };
    r.schema(module, owner)?;
    if r.schemas.get(owner)?.module != *module {
        return None;
    }
    // Focus closed record owners, not prior enum-only drafts.
    if !matches!(r.schemas.get(owner)?.shape, Shape::Record(_)) {
        return None;
    }
    let k = r.fn_load(module, Some(owner), name)?;
    let actual = r.functions.get(&k)?;
    if tokens(&actual.sig) != tokens(&f.sig) || tokens(&actual.body) != tokens(f.body.as_ref()?) {
        return None;
    }
    r.ensure(&key)?;
    if !r.busy.is_empty() || !r.rendering.is_empty() {
        return None;
    }
    let mut names = BTreeSet::new();
    if r.rendered.keys().any(|n| !names.insert(r.fname(n))) {
        return None;
    }
    let mut ev = vec![];
    let mut code = format!(
        "namespace {ns}\n\n// DRAFT only: closed aggregate {}; verify conversion boundaries, ownership and recursion.\n",
        f.symbol
    );
    for (n, s) in &r.schemas {
        code.push_str(&s.text);
        code.push('\n');
        ev.push(Evidence { path: s.module.clone(), symbol: n.clone(), source: s.src.clone() });
    }
    for (n, s) in &r.rendered {
        code.push_str(s);
        code.push('\n');
        let f = r.functions.get(n)?;
        ev.push(Evidence {
            path: f.module.clone(),
            symbol: if let Some(o) = &f.owner { format!("{o}::{}", f.sig.ident) } else { f.sig.ident.to_string() },
            source: f.src.clone(),
        });
    }
    Some((code, ev))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::atomic::{AtomicU64, Ordering};
    static SERIAL: AtomicU64 = AtomicU64::new(0);
    fn fixture(src: &str, name: &str) -> Option<(String, Vec<Evidence>)> {
        let root = std::env::temp_dir().join(format!(
            "hopper-aggregate-test-{}-{}",
            std::process::id(),
            SERIAL.fetch_add(1, Ordering::Relaxed)
        ));
        std::fs::create_dir(&root).unwrap();
        std::fs::write(root.join("lib.rs"), src).unwrap();
        let parsed = parse_context(src, root.to_str().unwrap(), "lib.rs").unwrap();
        let item = parsed.iter().find(|f| f.symbol == name).unwrap();
        let result = emit(item, "proof.fixture");
        std::fs::remove_dir_all(root).unwrap();
        result
    }
    #[test]
    fn closed_record_constructor_update_and_dependency() {
        let source = r#"#[derive(Clone,Debug)] struct A{code:String,flag:bool}
            impl A {
                fn new(code:impl Into<String>)->Self{Self{code:code.into(),flag:false}}
                fn update(code:impl Into<String>)->Self{A{flag:true,..Self::new(code)}}
            }"#;
        let (code, ev) = fixture(source, "A::update").unwrap();
        assert!(code.contains("pub struct A") && code.contains("hopper_a_new") && ev.iter().any(|e| e.symbol == "A::new"));
    }
    #[test]
    fn exact_recursive_variants_and_direct_methods() {
        let source = r#"#[derive(Clone,PartialEq,Eq)] enum T{A,B(Box<T>)}
            use T::{A,B};
            impl T{fn text(&self)->String{match self{A=>"a".into(),B(t)=>format!("<{}>",t.text())}}}
            #[derive(Clone)] struct P{v:T}
            impl P{fn display(&self)->String{self.v.text()}}"#;
        let (code, ev) = fixture(source, "P::display").unwrap();
        assert!(code.contains("Box<T>") && code.contains("hopper_t_text") && ev.iter().any(|e| e.symbol == "T::text"));
    }
    #[test]
    fn refuses_unresolved_effects_and_nonstandard_conversion() {
        for src in [
            r#"#[derive(Clone)] struct A{v:String} impl A{fn a(&self)->String{foreign::read()}}"#,
            r#"trait Into<T>{} #[derive(Clone)] struct A{v:String} impl A{fn a(v:impl Into<String>)->Self{Self{v:v.into()}}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl A{fn a(&self)->&str{&self.v}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl Drop for A{fn drop(&mut self){}} impl A{fn a(&self)->String{self.v.clone()}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl A{fn a(&mut self)->String{self.v.clone()}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl A{#[cfg(test)] fn h(&self)->String{self.v.clone()} fn a(&self)->String{self.h()}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl A{fn a(&self)->String{self.v}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl A{fn a(&self,hopper_self:String)->String{hopper_self}}"#,
            r#"#[derive(Clone)] struct A{v:String} impl A{fn a(&self)->String{let hopper_shadow_v=self.v.clone();hopper_shadow_v}}"#,
            r#"#[derive(Clone)] struct A{v:Unknown} impl A{fn a(&self)->bool{true}}"#,
            r#"#[derive(Clone)] struct A{v:Box<String>} impl A{fn a(&self)->Box<String>{self.v.clone()}}"#,
        ] {
            assert!(fixture(src, "A::a").is_none(), "accepted unsupported: {src}")
        }
    }
}
