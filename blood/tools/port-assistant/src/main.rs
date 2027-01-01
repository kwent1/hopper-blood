//! Development-only, fail-closed Rust AST inventory and Blood draft assistant.
//! Not a production transpiler; no writes, fetches, or automatic edits.
use proc_macro2::Span;
use quote::ToTokens;
use serde::Serialize;
use serde_json::{Value, json};
use std::result::Result;
use std::{
    collections::{BTreeMap, BTreeSet},
    env, fs,
    io::{Read, Write},
    path::{Component, Path},
    process::{Command, Output, Stdio},
    thread,
    time::{Duration, Instant},
};
use syn::{
    parse::Parser,
    punctuated::Punctuated,
    spanned::Spanned,
    token::Comma,
    visit::{self, Visit},
    *,
};
const MAX_SOURCE: usize = 8 * 1024 * 1024;
fn tokens(t: &impl ToTokens) -> String {
    t.to_token_stream().to_string()
}
fn span_text(src: &str, span: Span) -> String {
    let lines: Vec<&str> = src.split_inclusive('\n').collect();
    let at = |p: proc_macro2::LineColumn| -> Option<usize> {
        if p.line == lines.len() + 1 && p.column == 0 && src.ends_with('\n') {
            return Some(src.len());
        }
        if p.line == 0 || p.line > lines.len() {
            return None;
        }
        let l = lines[p.line - 1];
        let base = lines[..p.line - 1].iter().map(|x| x.len()).sum::<usize>();
        let column = if p.column == l.chars().count() {
            Some(l.len())
        } else {
            l.char_indices().nth(p.column).map(|(i, _)| i)
        };
        column.map(|i| base + i)
    };
    match (at(span.start()), at(span.end())) {
        (Some(a), Some(b)) if a <= b => src.get(a..b).unwrap_or_default().into(),
        _ => String::new(),
    }
}
#[derive(Serialize, Clone)]
struct Issue {
    line: usize,
    column: usize,
    construct: String,
    message: String,
}
fn issue(span: Span, construct: &str, message: impl Into<String>) -> Issue {
    let p = span.start();
    Issue {
        line: p.line,
        column: p.column,
        construct: construct.into(),
        message: message.into(),
    }
}
#[derive(Serialize, Default)]
struct Dependencies {
    calls: BTreeSet<String>,
    methods: BTreeSet<String>,
    macros: BTreeSet<String>,
    type_paths: BTreeSet<String>,
    value_paths: BTreeSet<String>,
}
impl<'a> Visit<'a> for Dependencies {
    fn visit_expr_call(&mut self, e: &'a ExprCall) {
        if let Expr::Path(p) = &*e.func {
            self.calls.insert(tokens(&p.path));
        } else {
            self.calls.insert("<dynamic call>".into());
        }
        visit::visit_expr_call(self, e)
    }
    fn visit_expr_method_call(&mut self, e: &'a ExprMethodCall) {
        self.methods.insert(e.method.to_string());
        visit::visit_expr_method_call(self, e)
    }
    fn visit_macro(&mut self, m: &'a Macro) {
        self.macros.insert(tokens(&m.path));
        visit::visit_macro(self, m)
    }
    fn visit_type_path(&mut self, t: &'a TypePath) {
        self.type_paths.insert(tokens(&t.path));
        visit::visit_type_path(self, t)
    }
    fn visit_expr_path(&mut self, p: &'a ExprPath) {
        self.value_paths.insert(tokens(&p.path));
        visit::visit_expr_path(self, p)
    }
}
#[derive(Clone)]
struct Found {
    symbol: String,
    kind: String,
    sig: Signature,
    body: Option<Block>,
    span: Span,
    attrs: Vec<Attribute>,
    constants: BTreeMap<String, Expr>,
}
fn last_path(p: &syn::Path) -> String {
    p.segments
        .last()
        .map(|s| s.ident.to_string())
        .unwrap_or_default()
}
fn owner(ty: &Type) -> String {
    match ty {
        Type::Path(p) => last_path(&p.path),
        _ => tokens(ty),
    }
}
fn collect(items: &[Item], prefix: &str, inherited: &BTreeMap<String, Expr>, out: &mut Vec<Found>) {
    let mut constants = inherited.clone();
    for i in items {
        if let Item::Const(c) = i {
            constants.insert(c.ident.to_string(), (*c.expr).clone());
        }
    }
    let qualify = |s: &str| {
        if prefix.is_empty() {
            s.to_owned()
        } else {
            format!("{prefix}::{s}")
        }
    };
    for i in items {
        match i {
            Item::Fn(f) => out.push(Found {
                symbol: qualify(&f.sig.ident.to_string()),
                kind: "function".into(),
                sig: f.sig.clone(),
                body: Some((*f.block).clone()),
                span: f.span(),
                attrs: f.attrs.clone(),
                constants: constants.clone(),
            }),
            Item::Impl(im) => {
                let o = if let Some((_, path, _)) = &im.trait_ {
                    format!("<{} as {}>", tokens(&im.self_ty), tokens(path))
                } else {
                    owner(&im.self_ty)
                };
                for m in &im.items {
                    if let ImplItem::Fn(f) = m {
                        out.push(Found {
                            symbol: qualify(&format!("{o}::{}", f.sig.ident)),
                            kind: if im.trait_.is_some() {
                                "trait_impl_method"
                            } else {
                                "method"
                            }
                            .into(),
                            sig: f.sig.clone(),
                            body: Some(f.block.clone()),
                            span: f.span(),
                            attrs: f.attrs.clone(),
                            constants: constants.clone(),
                        });
                    }
                }
            }
            Item::Trait(tr) => {
                for m in &tr.items {
                    if let TraitItem::Fn(f) = m {
                        out.push(Found {
                            symbol: qualify(&format!("{}::{}", tr.ident, f.sig.ident)),
                            kind: "trait_method".into(),
                            sig: f.sig.clone(),
                            body: f.default.clone(),
                            span: f.span(),
                            attrs: f.attrs.clone(),
                            constants: constants.clone(),
                        });
                    }
                }
            }
            Item::Mod(m) => {
                if let Some((_, items)) = &m.content {
                    collect(items, &qualify(&m.ident.to_string()), &constants, out)
                }
            }
            _ => {}
        }
    }
}
fn parse(src: &str) -> Result<Vec<Found>, String> {
    let f = syn::parse_file(src).map_err(|e| format!("Rust parse failed: {e}"))?;
    let mut all = vec![];
    collect(&f.items, "", &BTreeMap::new(), &mut all);
    Ok(all)
}
#[derive(Clone, Copy, PartialEq, Eq)]
enum K {
    Str,
    Num,
    Bool,
    Char,
    Byte,
    Vec,
    Other,
}
#[derive(Clone)]
struct Ty {
    blood: String,
    k: K,
}
fn ty(t: &Type) -> Result<Ty, Issue> {
    let make = |b: &str, k| Ok(Ty { blood: b.into(), k });
    match t {
        Type::Reference(r) if r.mutability.is_none() => ty(&r.elem),
        Type::Path(p) if p.qself.is_none() => {
            let name = last_path(&p.path);
            match name.as_str() {
                "str" | "String" => make("str", K::Str),
                "bool" => make("bool", K::Bool),
                "usize" => make("u64", K::Num),
                "isize" => make("i64", K::Num),
                "u8" => make("u8", K::Byte),
                "u16" | "u32" | "u64" | "i8" | "i16" | "i32" | "i64" | "f32" | "f64" => {
                    make(&name, K::Num)
                }
                "char" => make("u32", K::Char),
                "Option" | "Vec" => {
                    let seg = p.path.segments.last().unwrap();
                    let PathArguments::AngleBracketed(a) = &seg.arguments else {
                        return Err(issue(t.span(), "type", "Missing generic element type"));
                    };
                    let args = a
                        .args
                        .iter()
                        .filter_map(|x| {
                            if let GenericArgument::Type(t) = x {
                                Some(t)
                            } else {
                                None
                            }
                        })
                        .collect::<Vec<_>>();
                    if args.len() != 1 {
                        return Err(issue(t.span(), "type", "Expected one generic element"));
                    }
                    let e = ty(args[0])?;
                    make(
                        &format!("{name}<{}>", e.blood),
                        if name == "Vec" { K::Vec } else { K::Other },
                    )
                }
                _ => Err(issue(
                    t.span(),
                    "type",
                    format!("No proven Blood type mapping for `{}`", tokens(t)),
                )),
            }
        }
        Type::Slice(s) => {
            let e = ty(&s.elem)?;
            make(&format!("[{}]", e.blood), K::Vec)
        }
        Type::Tuple(t) if t.elems.is_empty() => make("()", K::Other),
        _ => Err(issue(
            t.span(),
            "type",
            format!("Unsupported type `{}`", tokens(t)),
        )),
    }
}
fn bstr(s: &str) -> String {
    let mut out = String::from("\"");
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '$' => out.push_str("$$"),
            c if c.is_control() => out.push_str(&format!("\\u{{{:x}}}", c as u32)),
            c => out.push(c),
        }
    }
    out.push('"');
    out
}
fn ident(s: &str) -> String {
    let s = s.strip_prefix("r#").unwrap_or(s);
    if [
        "fn",
        "type",
        "match",
        "let",
        "move",
        "pub",
        "mut",
        "priv",
        "as",
        "return",
        "self",
        "loop",
        "while",
        "for",
        "in",
        "else",
        "if",
        "continue",
        "break",
        "fail",
        "try",
        "catch",
        "needs",
        "fails",
        "namespace",
    ]
    .contains(&s)
    {
        format!("{s}_rust")
    } else {
        s.to_owned()
    }
}
fn safe_widen(a: &str, b: &str) -> bool {
    let rank = |x: &str| match x {
        "u8" => Some((0, 8)),
        "u16" => Some((0, 16)),
        "u32" => Some((0, 32)),
        "u64" => Some((0, 64)),
        "i8" => Some((1, 8)),
        "i16" => Some((1, 16)),
        "i32" => Some((1, 32)),
        "i64" => Some((1, 64)),
        "f32" => Some((2, 32)),
        "f64" => Some((2, 64)),
        _ => None,
    };
    matches!((rank(a),rank(b)),(Some((x,n)),Some((y,m))) if x==y&&n<m)
}
struct E {
    env: BTreeMap<String, K>,
    types: BTreeMap<String, String>,
    constants: BTreeMap<String, Expr>,
    issues: Vec<Issue>,
    locals: BTreeSet<String>,
}
impl E {
    fn reject(&mut self, span: Span, what: &str, why: impl Into<String>) -> String {
        self.issues.push(issue(span, what, why));
        "<REFUSED>".into()
    }
    fn infer(&self, e: &Expr) -> K {
        match e {
            Expr::Lit(l) => match l.lit {
                Lit::Str(_) => K::Str,
                Lit::Bool(_) => K::Bool,
                Lit::Char(_) => K::Char,
                Lit::Byte(_) => K::Byte,
                Lit::Int(_) | Lit::Float(_) => K::Num,
                Lit::ByteStr(_) => K::Vec,
                _ => K::Other,
            },
            Expr::Path(p) => {
                let n = last_path(&p.path);
                self.env
                    .get(&n)
                    .copied()
                    .or_else(|| {
                        self.constants.get(&n).and_then(|x| {
                            if matches!(x, Expr::Lit(_)) {
                                Some(self.infer(x))
                            } else {
                                None
                            }
                        })
                    })
                    .unwrap_or(K::Other)
            }
            Expr::MethodCall(m) => match m.method.to_string().as_str() {
                "len" => K::Num,
                "is_empty"
                | "contains"
                | "starts_with"
                | "ends_with"
                | "eq_ignore_ascii_case"
                | "is_ascii_lowercase"
                | "is_ascii_uppercase"
                | "is_ascii_digit"
                | "is_ascii_alphanumeric"
                | "is_ascii"
                | "is_some"
                | "is_none" => K::Bool,
                "trim" | "trim_start" | "trim_end" | "to_ascii_lowercase"
                | "to_ascii_uppercase" | "to_string" | "to_owned" | "clone" | "replace"
                | "as_str" => self.infer(&m.receiver),
                _ => K::Other,
            },
            Expr::Macro(m) if last_path(&m.mac.path) == "format" => K::Str,
            Expr::Paren(p) => self.infer(&p.expr),
            Expr::Group(p) => self.infer(&p.expr),
            Expr::Reference(r) => self.infer(&r.expr),
            Expr::Binary(b) => match b.op {
                BinOp::Eq(_)
                | BinOp::Ne(_)
                | BinOp::Lt(_)
                | BinOp::Le(_)
                | BinOp::Gt(_)
                | BinOp::Ge(_)
                | BinOp::And(_)
                | BinOp::Or(_) => K::Bool,
                _ => self.infer(&b.left),
            },
            _ => K::Other,
        }
    }
    fn expr(&mut self, e: &Expr) -> String {
        match e {
            Expr::Lit(l) => match &l.lit {
                Lit::Str(s) => bstr(&s.value()),
                Lit::Bool(b) => b.value.to_string(),
                Lit::Int(n) => {
                    let suf = n.suffix();
                    let text = n.to_string();
                    if suf == "usize" {
                        format!("{}u64", &text[..text.len() - suf.len()])
                    } else if suf == "isize" {
                        format!("{}i64", &text[..text.len() - suf.len()])
                    } else {
                        text
                    }
                }
                Lit::Float(n) => n.to_string(),
                Lit::Char(c) => format!("{}u32", c.value() as u32),
                Lit::Byte(c) => format!("{}u8", c.value()),
                Lit::ByteStr(s) => format!(
                    "[{}]",
                    s.value()
                        .iter()
                        .map(|x| format!("{x}u8"))
                        .collect::<Vec<_>>()
                        .join(", ")
                ),
                _ => self.reject(e.span(), "literal", "Unsupported Rust literal"),
            },
            Expr::Path(p) if p.qself.is_none() => {
                let n = last_path(&p.path);
                if p.path.segments.len() == 1 {
                    if self.env.contains_key(&n) {
                        ident(&n)
                    } else if let Some(c) = self.constants.get(&n).cloned() {
                        if matches!(c, Expr::Lit(_)) {
                            self.expr(&c)
                        } else {
                            self.reject(
                                e.span(),
                                "constant",
                                "Nonliteral constant requires reviewed mapping",
                            )
                        }
                    } else if n == "None" {
                        ".None".into()
                    } else {
                        self.reject(e.span(), "path", format!("Unresolved value `{n}`"))
                    }
                } else {
                    self.reject(
                        e.span(),
                        "path",
                        format!("Unresolved qualified value `{}`", tokens(&p.path)),
                    )
                }
            }
            Expr::Paren(p) => format!("({})", self.expr(&p.expr)),
            Expr::Group(g) => self.expr(&g.expr),
            Expr::Reference(r) if r.mutability.is_none() => self.expr(&r.expr),
            Expr::Unary(u) => {
                let op =
                    match u.op {
                        UnOp::Not(_) => "!",
                        UnOp::Neg(_) => "-",
                        _ => return self.reject(
                            e.span(),
                            "unary",
                            "Dereference and other unary operators require ownership/type proof",
                        ),
                    };
                format!("({op}{})", self.expr(&u.expr))
            }
            Expr::Binary(b) => {
                let op = tokens(&b.op);
                if [
                    "+", "-", "*", "/", "%", "&&", "||", "==", "!=", "<", ">", "<=", ">=", "&",
                    "|", "^", "<<", ">>", "+=", "-=", "*=", "/=", "%=",
                ]
                .contains(&op.as_str())
                {
                    if op == "+"
                        && (self.infer(&b.left) == K::Str || self.infer(&b.right) == K::Str)
                    {
                        return self.reject(
                            e.span(),
                            "binary",
                            "String addition requires explicit ownership and interpolation mapping",
                        );
                    }
                    format!("({} {op} {})", self.expr(&b.left), self.expr(&b.right))
                } else {
                    self.reject(e.span(), "binary", format!("Unmapped operator `{op}`"))
                }
            }
            Expr::Assign(a) => format!("{} = {}", self.expr(&a.left), self.expr(&a.right)),
            Expr::If(i) => {
                let c = self.expr(&i.cond);
                let body = self.block(&i.then_branch);
                let suffix = if let Some((_, e)) = &i.else_branch {
                    format!(" else {}", self.expr(e))
                } else {
                    "".into()
                };
                format!("if {c} {body}{suffix}")
            }
            Expr::Block(b) => self.block(&b.block),
            Expr::Return(r) => {
                if let Some(v) = &r.expr {
                    format!("return {}", self.expr(v))
                } else {
                    "return".into()
                }
            }
            Expr::MethodCall(m) => self.method(m),
            Expr::Macro(m) => self.mac(&m.mac),
            Expr::Call(c) => {
                if let Expr::Path(p) = &*c.func {
                    let n = last_path(&p.path);
                    if p.path.segments.len() == 1 && n == "Some" && c.args.len() == 1 {
                        return format!(".Some({})", self.expr(&c.args[0]));
                    }
                }
                self.reject(
                    e.span(),
                    "call",
                    format!(
                        "Unresolved function call `{}`; map dependency before drafting",
                        tokens(&c.func)
                    ),
                )
            }
            Expr::Match(m) => {
                let subject = self.expr(&m.expr);
                let mut arms = Vec::new();
                for a in &m.arms {
                    if a.guard.is_some() {
                        return self.reject(
                            a.span(),
                            "match",
                            "Guarded match requires explicit review",
                        );
                    };
                    let p = self.pattern(&a.pat);
                    let v = self.expr(&a.body);
                    arms.push(format!("{p} => {v}"))
                }
                format!("match {subject} {{ {} }}", arms.join(", "))
            }
            Expr::Cast(c) => {
                let t = match ty(&c.ty) {
                    Ok(t) => t,
                    Err(i) => {
                        self.issues.push(i);
                        return "<REFUSED>".into();
                    }
                };
                let from = if let Expr::Path(p) = &*c.expr {
                    self.types.get(&last_path(&p.path)).cloned()
                } else {
                    None
                };
                if from.as_deref() == Some(&t.blood) {
                    self.expr(&c.expr)
                } else if from.as_ref().is_some_and(|f| safe_widen(f, &t.blood)) {
                    format!("({}).to_{}()", self.expr(&c.expr), t.blood)
                } else {
                    self.reject(e.span(),"cast","Only identical-width mapped types or proven widening primitive casts are drafted; narrowing/unknown casts require review")
                }
            }
            _ => self.reject(
                e.span(),
                "expression",
                format!(
                    "No proven draft rule for `{}`",
                    tokens(e).chars().take(160).collect::<String>()
                ),
            ),
        }
    }
    fn pattern(&mut self, p: &Pat) -> String {
        match p {
            Pat::Wild(_) => "_".into(),
            Pat::Lit(l) => self.expr(&Expr::Lit(l.clone())),
            Pat::Or(o) => o
                .cases
                .iter()
                .map(|p| self.pattern(p))
                .collect::<Vec<_>>()
                .join(" | "),
            Pat::Path(p) if last_path(&p.path) == "None" => ".None".into(),
            _ => self.reject(
                p.span(),
                "pattern",
                format!("Unmapped match pattern `{}`", tokens(p)),
            ),
        }
    }
    fn method(&mut self, m: &ExprMethodCall) -> String {
        let name = m.method.to_string();
        let k = self.infer(&m.receiver);
        if matches!(name.as_str(), "all" | "any") && m.args.len() == 1 {
            if let Expr::MethodCall(it) = &*m.receiver {
                if it.args.is_empty() && matches!(it.method.to_string().as_str(), "chars" | "bytes")
                {
                    if let Expr::Closure(cl) = &m.args[0] {
                        if cl.inputs.len() == 1 {
                            if let Pat::Ident(v) = &cl.inputs[0] {
                                let src = self.expr(&it.receiver);
                                let old = self.env.insert(
                                    v.ident.to_string(),
                                    if it.method == "chars" {
                                        K::Char
                                    } else {
                                        K::Byte
                                    },
                                );
                                let old_ty = self.types.insert(
                                    v.ident.to_string(),
                                    if it.method == "chars" {
                                        "u32".into()
                                    } else {
                                        "u8".into()
                                    },
                                );
                                let pred = self.expr(&cl.body);
                                if let Some(k) = old {
                                    self.env.insert(v.ident.to_string(), k);
                                } else {
                                    self.env.remove(&v.ident.to_string());
                                }
                                if let Some(t) = old_ty {
                                    self.types.insert(v.ident.to_string(), t);
                                } else {
                                    self.types.remove(&v.ident.to_string());
                                }
                                let seq = if it.method == "chars" {
                                    format!("({src}).chars()")
                                } else {
                                    format!("std.bytes.of_str({src})")
                                };
                                let var = ident(&v.ident.to_string());
                                return if name == "all" {
                                    format!(
                                        "(for {var} in {seq} {{ if !({pred}) {{ break false }} }} else {{ true }})"
                                    )
                                } else {
                                    format!(
                                        "(for {var} in {seq} {{ if {pred} {{ break true }} }} else {{ false }})"
                                    )
                                };
                            }
                        }
                    }
                }
            }
        }
        let r = self.expr(&m.receiver);
        let args = m
            .args
            .iter()
            .map(|x| {
                if k == K::Str
                    && matches!(
                        name.as_str(),
                        "contains" | "starts_with" | "ends_with" | "replace"
                    )
                {
                    if let Expr::Lit(l) = x {
                        if let Lit::Char(c) = &l.lit {
                            return bstr(&c.value().to_string());
                        }
                    }
                    self.expr(x)
                } else {
                    self.expr(x)
                }
            })
            .collect::<Vec<_>>();
        let ar = args.join(", ");
        let n = args.len();
        match (name.as_str(), k, n) {
            ("len" | "is_empty", K::Str | K::Vec, 0) => format!("({r}).{name}()"),
            ("starts_with" | "ends_with" | "contains", K::Str, 1) => {
                if self.infer(&m.args[0]) == K::Char && !matches!(&m.args[0], Expr::Lit(_)) {
                    format!("({r}).{name}(std.text.from_scalar({ar}))")
                } else {
                    format!("({r}).{name}({ar})")
                }
            }
            ("replace", K::Str, 2) => format!("({r}).replace({ar})"),
            ("trim" | "trim_start" | "trim_end", K::Str, 0) => format!("({r}).{name}()"),
            ("clone" | "to_string" | "to_owned" | "as_str", K::Str, 0) => format!("({r}).clone()"),
            ("to_ascii_lowercase", K::Str, 0) => format!("std.text.ascii_lower_str({r})"),
            ("to_ascii_uppercase", K::Str, 0) => format!("std.text.ascii_upper_str({r})"),
            ("eq_ignore_ascii_case", K::Str, 1) => {
                format!("(std.text.ascii_lower_str({r}) == std.text.ascii_lower_str({ar}))")
            }
            (
                "is_ascii_lowercase"
                | "is_ascii_uppercase"
                | "is_ascii_digit"
                | "is_ascii_alphanumeric"
                | "is_ascii_alphabetic"
                | "is_ascii_hexdigit"
                | "is_ascii_whitespace",
                K::Byte | K::Char,
                0,
            ) => {
                let f = match name.as_str() {
                    "is_ascii_lowercase" => "is_ascii_lower",
                    "is_ascii_uppercase" => "is_ascii_upper",
                    "is_ascii_alphanumeric" => "is_ascii_alnum",
                    "is_ascii_alphabetic" => "is_ascii_alpha",
                    "is_ascii_whitespace" => "is_ascii_space",
                    x => x,
                };
                if k == K::Char {
                    format!("(({r}) < 128u32 && std.text.{f}(({r}).to_u8()))")
                } else {
                    format!("std.text.{f}({r})")
                }
            }
            ("is_some", K::Other, 0) => format!("({r} is .Some)"),
            ("is_none", K::Other, 0) => format!("({r} is .None)"),
            ("min" | "max", K::Num | K::Byte, 1) => format!("std.num.{name}({r}, {ar})"),
            _ => self.reject(
                m.span(),
                "method",
                format!("No proven mapping for `{name}` on inferred receiver; review dependency"),
            ),
        }
    }
    fn mac(&mut self, m: &Macro) -> String {
        let name = last_path(&m.path);
        if name == "format" {
            let parser = Punctuated::<Expr, Comma>::parse_terminated;
            let Ok(a) = parser.parse2(m.tokens.clone()) else {
                return self.reject(m.span(), "macro", "Malformed format arguments");
            };
            let Some(Expr::Lit(l)) = a.first() else {
                return self.reject(m.span(), "macro", "Dynamic format string");
            };
            let Lit::Str(s) = &l.lit else {
                return self.reject(m.span(), "macro", "Nonliteral format string");
            };
            let format_text = s.value();
            let mut fmt = format_text.chars().peekable();
            let mut out = String::from("\"");
            let mut pos = 1;
            while let Some(c) = fmt.next() {
                if c == '{' {
                    if fmt.peek() == Some(&'{') {
                        fmt.next();
                        out.push('{');
                        continue;
                    }
                    let mut key = String::new();
                    for x in fmt.by_ref() {
                        if x == '}' {
                            break;
                        }
                        key.push(x)
                    }
                    let value = if key.is_empty() {
                        if pos >= a.len() {
                            return self.reject(m.span(), "format", "Missing positional argument");
                        }
                        let v = self.expr(&a[pos]);
                        pos += 1;
                        v
                    } else if key.chars().all(|c| c.is_ascii_alphanumeric() || c == '_')
                        && key.chars().next().is_some_and(|c| !c.is_ascii_digit())
                    {
                        if self.env.contains_key(&key) {
                            ident(&key)
                        } else if let Some(x) = self.constants.get(&key).cloned() {
                            self.expr(&x)
                        } else {
                            return self.reject(
                                m.span(),
                                "format",
                                format!("Unresolved format capture {key}"),
                            );
                        }
                    } else {
                        return self.reject(
                            m.span(),
                            "format",
                            format!("Format specifier `{key}` requires review"),
                        );
                    };
                    out.push_str("${");
                    out.push_str(&value);
                    out.push('}');
                } else if c == '}' && fmt.peek() == Some(&'}') {
                    fmt.next();
                    out.push('}')
                } else {
                    let e = bstr(&c.to_string());
                    out.push_str(&e[1..e.len() - 1])
                }
            }
            if pos != a.len() {
                return self.reject(
                    m.span(),
                    "format",
                    "Unused or named explicit format arguments require review",
                );
            };
            out.push('"');
            out
        } else if name == "matches" {
            let parser = |input: syn::parse::ParseStream| -> syn::Result<(Expr, Pat)> {
                let e = input.parse::<Expr>()?;
                input.parse::<Token![,]>()?;
                let p = Pat::parse_multi_with_leading_vert(input)?;
                if input.peek(Token![,]) {
                    input.parse::<Token![,]>()?;
                }
                if !input.is_empty() {
                    return Err(input.error("Guarded/nonliteral matches! requires review"));
                }
                Ok((e, p))
            };
            match parser.parse2(m.tokens.clone()) {
                Ok((v, p)) => format!(
                    "(match {} {{ {} => true, _ => false }})",
                    self.expr(&v),
                    self.pattern(&p)
                ),
                Err(_) => self.reject(m.span(), "macro", "Unsupported matches! pattern/guard"),
            }
        } else {
            self.reject(
                m.span(),
                "macro",
                format!("Macro `{name}` requires explicit expansion/review"),
            )
        }
    }
    fn block(&mut self, b: &Block) -> String {
        let mut lines = Vec::new();
        for st in &b.stmts {
            match st {
                Stmt::Local(l) => {
                    let (p, t) = match &l.pat {
                        Pat::Ident(p) => (p, None),
                        Pat::Type(p) => {
                            if let Pat::Ident(i) = &*p.pat {
                                (i, Some(&*p.ty))
                            } else {
                                lines.push(self.reject(
                                    l.span(),
                                    "let",
                                    "Only identifier bindings drafted",
                                ));
                                continue;
                            }
                        }
                        _ => {
                            lines.push(self.reject(
                                l.span(),
                                "let",
                                "Destructuring/let-else needs ownership review",
                            ));
                            continue;
                        }
                    };
                    let Some(init) = &l.init else {
                        lines.push(self.reject(l.span(), "let", "Uninitialized local"));
                        continue;
                    };
                    if init.diverge.is_some() {
                        lines.push(self.reject(l.span(), "let", "let-else not drafted"));
                        continue;
                    }
                    let k = self.infer(&init.expr);
                    let expr = self.expr(&init.expr);
                    let name = p.ident.to_string();
                    let annotation = if let Some(t) = t {
                        match ty(t) {
                            Ok(v) => {
                                self.env.insert(name.clone(), v.k);
                                self.types.insert(name.clone(), v.blood.clone());
                                format!(": {}", v.blood)
                            }
                            Err(i) => {
                                self.issues.push(i);
                                "".into()
                            }
                        }
                    } else {
                        self.env.insert(name.clone(), k);
                        "".into()
                    };
                    self.locals.insert(name.clone());
                    lines.push(format!("let {}{annotation} = {expr}", ident(&name)))
                }
                Stmt::Expr(e, semi) => {
                    let v = self.expr(e);
                    lines.push(
                        if semi.is_some() && !matches!(e, Expr::If(_) | Expr::Block(_)) {
                            format!("{v};")
                        } else {
                            v
                        },
                    )
                }
                Stmt::Macro(m) => lines.push(self.mac(&m.mac)),
                _ => lines.push(self.reject(
                    st.span(),
                    "statement",
                    "Nested declarations require manual review",
                )),
            }
        }
        format!(
            "{{\n{}\n}}",
            lines
                .iter()
                .map(|x| x
                    .lines()
                    .map(|l| format!("    {l}"))
                    .collect::<Vec<_>>()
                    .join("\n"))
                .collect::<Vec<_>>()
                .join("\n")
        )
    }
}
#[derive(Serialize)]
struct Draft {
    status: String,
    blood: Option<String>,
    issues: Vec<Issue>,
    assumptions: Vec<String>,
}
fn draft(f: &Found, namespace: &str) -> Draft {
    let mut e = E {
        env: BTreeMap::new(),
        types: BTreeMap::new(),
        constants: f.constants.clone(),
        issues: vec![],
        locals: BTreeSet::new(),
    };
    let mut args = vec![];
    if f.attrs
        .iter()
        .any(|a| a.path().is_ident("cfg") || a.path().is_ident("cfg_attr"))
    {
        e.issues.push(issue(
            f.span,
            "cfg",
            "Conditional Rust declaration: select target configuration explicitly before porting",
        ))
    }
    if f.sig.asyncness.is_some()
        || f.sig.unsafety.is_some()
        || f.sig.abi.is_some()
        || !f.sig.generics.params.is_empty()
        || f.sig.variadic.is_some()
    {
        e.issues.push(issue(
            f.sig.span(),
            "signature",
            "Async/unsafe/extern/generic/variadic signatures require manual effect/ABI mapping",
        ))
    }
    for a in &f.sig.inputs {
        match a {
            FnArg::Typed(t) => {
                if let Pat::Ident(p) = &*t.pat {
                    if p.mutability.is_some() || p.by_ref.is_some() {
                        e.issues.push(issue(
                            p.span(),
                            "parameter",
                            "Mutable/ref parameter ownership requires manual review",
                        ));
                        continue;
                    }
                    match ty(&t.ty) {
                        Ok(v) => {
                            let n = p.ident.to_string();
                            args.push(format!("{}: {}", ident(&n), v.blood));
                            e.env.insert(n.clone(), v.k);
                            e.types.insert(n, v.blood);
                        }
                        Err(i) => e.issues.push(i),
                    }
                } else {
                    e.issues
                        .push(issue(t.span(), "parameter", "Destructured parameter"))
                }
            }
            FnArg::Receiver(r) => e.issues.push(issue(
                r.span(),
                "receiver",
                "Rust self receiver and ownership not automatically mapped",
            )),
        }
    }
    let ret = match &f.sig.output {
        ReturnType::Default => String::new(),
        ReturnType::Type(_, t) => match ty(t) {
            Ok(v) if v.blood == "()" => String::new(),
            Ok(v) => format!(" -> {}", v.blood),
            Err(i) => {
                e.issues.push(i);
                String::new()
            }
        },
    };
    let body = if let Some(b) = &f.body {
        e.block(b)
    } else {
        e.reject(f.span, "body", "No implementation body")
    };
    let name = ident(&f.sig.ident.to_string());
    let code = if e.issues.is_empty() {
        Some(format!(
            "namespace {namespace}\n\n// DRAFT only: {}. Review ownership, effects and differential tests.\npub fn {name}({}){ret} {body}\n",
            f.symbol,
            args.join(", ")
        ))
    } else {
        None
    };
    Draft{status:if code.is_some(){"draft"}else{"refused"}.into(),blood:code,issues:e.issues,assumptions:vec!["Syntactic subset only; no Rust typechecking, lifetime/trait or macro resolution".into(),"usize/isize mapped to 64-bit; integer overflow, panic and Unicode semantics require differential tests".into(),"No generated code is applied or considered parity until reviewed and compiler-tested".into()]}
}
#[derive(Serialize)]
struct Record {
    ledger_id: String,
    rust_file: String,
    rust_symbol: String,
    kind: String,
    start_line: usize,
    end_line: usize,
    signature: String,
    declaration: String,
    body: Option<String>,
    source: String,
    attributes: Vec<String>,
    dependencies: Dependencies,
    draft: Option<Draft>,
}
fn record(src: &str, path: &str, f: &Found, ns: Option<&str>) -> Record {
    let mut d = Dependencies::default();
    d.visit_signature(&f.sig);
    if let Some(b) = &f.body {
        d.visit_block(b)
    }
    let source = span_text(src, f.span);
    let body = f.body.as_ref().map(|b| span_text(src, b.span()));
    let declaration = body
        .as_ref()
        .and_then(|b| source.strip_suffix(b))
        .unwrap_or(&source)
        .to_owned();
    Record {
        ledger_id: format!("{path}::{}", f.symbol),
        rust_file: path.into(),
        rust_symbol: f.symbol.clone(),
        kind: f.kind.clone(),
        start_line: f.span.start().line,
        end_line: f.span.end().line,
        signature: span_text(src, f.sig.span()),
        declaration,
        body,
        source,
        attributes: f.attrs.iter().map(tokens).collect(),
        dependencies: d,
        draft: ns.map(|n| draft(f, n)),
    }
}
fn safe_rel(s: &str) -> Result<(), String> {
    let p = Path::new(s);
    if s.is_empty()
        || p.is_absolute()
        || p.components().any(|x| !matches!(x, Component::Normal(_)))
        || !s.ends_with(".rs")
    {
        return Err("Expected a relative .rs path under the explicit root".into());
    }
    Ok(())
}
fn bounded(path: &Path) -> Result<String, String> {
    let meta = fs::metadata(path).map_err(|e| e.to_string())?;
    if !meta.is_file() || meta.len() > MAX_SOURCE as u64 {
        return Err("Source exceeds 8 MiB or is not regular".into());
    }
    let mut v = Vec::new();
    fs::File::open(path)
        .map_err(|e| e.to_string())?
        .take((MAX_SOURCE + 1) as u64)
        .read_to_end(&mut v)
        .map_err(|e| e.to_string())?;
    if v.len() > MAX_SOURCE {
        return Err("Source grew beyond 8 MiB".into());
    }
    String::from_utf8(v).map_err(|e| e.to_string())
}
fn source(root: &str, path: &str) -> Result<String, String> {
    safe_rel(path)?;
    let base = fs::canonicalize(root).map_err(|e| e.to_string())?;
    let p = fs::canonicalize(base.join(path)).map_err(|e| e.to_string())?;
    if !p.starts_with(&base) {
        return Err("Source resolves outside explicit root".into());
    }
    bounded(&p)
}
// Explicit local subprocesses only: bounded capture + timeout, no shell.
// On timeout kill the direct child; do not claim process-group supervision.
fn capture(
    cmd: &mut Command,
    input: Option<Vec<u8>>,
    cap: usize,
    seconds: u64,
) -> Result<Output, String> {
    cmd.stdin(if input.is_some() {
        Stdio::piped()
    } else {
        Stdio::null()
    })
    .stdout(Stdio::piped())
    .stderr(Stdio::piped());
    let mut child = cmd.spawn().map_err(|e| e.to_string())?;
    let stdout = child.stdout.take().ok_or("no child stdout")?;
    let stderr = child.stderr.take().ok_or("no child stderr")?;
    let reader = move |mut pipe: Box<dyn Read + Send>| -> Result<Vec<u8>, String> {
        let mut out = vec![];
        pipe.by_ref()
            .take((cap + 1) as u64)
            .read_to_end(&mut out)
            .map_err(|e| e.to_string())?;
        if out.len() > cap {
            Err("Child output exceeded capture cap".into())
        } else {
            Ok(out)
        }
    };
    let a = thread::spawn(move || reader(Box::new(stdout)));
    let err_reader = move || -> Result<Vec<u8>, String> {
        let mut pipe = stderr;
        let mut out = vec![];
        pipe.by_ref()
            .take((cap + 1) as u64)
            .read_to_end(&mut out)
            .map_err(|e| e.to_string())?;
        if out.len() > cap {
            Err("Child error output exceeded capture cap".into())
        } else {
            Ok(out)
        }
    };
    let b = thread::spawn(err_reader);
    let writer = input.map(|bytes| {
        let mut pipe = child.stdin.take().expect("piped stdin");
        thread::spawn(move || pipe.write_all(&bytes).map_err(|e| e.to_string()))
    });
    let deadline = Instant::now() + Duration::from_secs(seconds);
    let status = loop {
        if let Some(s) = child.try_wait().map_err(|e| e.to_string())? {
            break s;
        }
        if Instant::now() >= deadline {
            let _ = child.kill();
            let _ = child.wait();
            return Err(format!("Child exceeded {seconds}s timeout"));
        }
        thread::sleep(Duration::from_millis(10))
    };
    if let Some(w) = writer {
        w.join().map_err(|_| "stdin writer panicked")??
    }
    // A hostile descendant could retain a pipe; caller-selected programs are
    // trusted local dev tools. Bound the direct child and wait for readers.
    let stdout = a.join().map_err(|_| "stdout reader panicked")??;
    let stderr = b.join().map_err(|_| "stderr reader panicked")??;
    Ok(Output {
        status,
        stdout,
        stderr,
    })
}
fn git(root: &str, args: &[&str]) -> Result<Vec<u8>, String> {
    let mut cmd = Command::new("git");
    cmd.arg("-C")
        .arg(root)
        .arg("--literal-pathspecs")
        .args(args)
        .env("GIT_OPTIONAL_LOCKS", "0")
        .env("GIT_NO_LAZY_FETCH", "1")
        .env("GIT_TERMINAL_PROMPT", "0");
    let out = capture(&mut cmd, None, MAX_SOURCE * 8, 30)?;
    if !out.status.success() {
        return Err(String::from_utf8_lossy(&out.stderr).trim().into());
    }
    Ok(out.stdout)
}
fn commit(root: &str, reference: &str) -> Result<String, String> {
    if reference.is_empty() || reference.starts_with('-') {
        return Err("Invalid explicit local ref".into());
    }
    let q = format!("{reference}^{{commit}}");
    let s = String::from_utf8(git(
        root,
        &["rev-parse", "--verify", "--end-of-options", &q],
    )?)
    .map_err(|e| e.to_string())?
    .trim()
    .to_owned();
    if s.len() < 40 || !s.bytes().all(|c| c.is_ascii_hexdigit()) {
        return Err("Ref did not resolve to a local commit".into());
    }
    Ok(s)
}
fn git_source(root: &str, hash: &str, path: &str) -> Result<Option<String>, String> {
    let listed = git(root, &["ls-tree", "-z", hash, "--", path])?;
    if listed.is_empty() {
        return Ok(None);
    }
    let spec = format!("{hash}:{path}");
    if git(root, &["cat-file", "-t", &spec])? != b"blob\n" {
        return Err("Changed source is not a blob".into());
    }
    let v = git(root, &["cat-file", "blob", &spec])?;
    if v.len() > MAX_SOURCE {
        return Err("Old/new source exceeds 8 MiB".into());
    }
    Ok(Some(String::from_utf8(v).map_err(|e| e.to_string())?))
}
fn diff(root: &str, old: &str, new: &str, prefix: &str) -> Result<Value, String> {
    let p = Path::new(prefix);
    if p.is_absolute() || p.components().any(|x| !matches!(x, Component::Normal(_))) {
        return Err("Expected relative repository prefix".into());
    }
    let a = commit(root, old)?;
    let b = commit(root, new)?;
    let files = git(
        root,
        &[
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-renames",
            "--name-only",
            "-z",
            &a,
            &b,
            "--",
            prefix,
        ],
    )?;
    let mut changes = vec![];
    let mut changed_rust_files = Vec::new();
    for path in files.split(|x| *x == 0).filter(|x| !x.is_empty()) {
        let p = std::str::from_utf8(path).map_err(|e| e.to_string())?;
        if !p.ends_with(".rs") {
            continue;
        }
        safe_rel(p)?;
        changed_rust_files.push(p.to_owned());
        let old = git_source(root, &a, p)?;
        let new = git_source(root, &b, p)?;
        let get = |s: &Option<String>| -> Result<BTreeMap<String, Record>, String> {
            if let Some(s) = s {
                let mut out = BTreeMap::new();
                for f in parse(s)? {
                    let symbol = f.symbol.clone();
                    if out.insert(symbol.clone(), record(s, p, &f, None)).is_some() {
                        return Err(format!(
                            "Ambiguous duplicate symbol in {p}: {symbol}; inspect cfg-qualified declarations"
                        ));
                    }
                }
                Ok(out)
            } else {
                Ok(BTreeMap::new())
            }
        };
        let lhs = get(&old)?;
        let rhs = get(&new)?;
        let keys = lhs.keys().chain(rhs.keys()).collect::<BTreeSet<_>>();
        for k in keys {
            match (lhs.get(k), rhs.get(k)) {
                (Some(x), Some(y)) if x.source != y.source => {
                    changes.push(json!({"kind":"modified","ledger_id":y.ledger_id,"old":x,"new":y}))
                }
                (None, Some(y)) => {
                    changes.push(json!({"kind":"added","ledger_id":y.ledger_id,"new":y}))
                }
                (Some(x), None) => {
                    changes.push(json!({"kind":"removed","ledger_id":x.ledger_id,"old":x}))
                }
                _ => {}
            }
        }
    }
    Ok(
        json!({"old_commit":a,"new_commit":b,"read_only":true,"changed_rust_files":changed_rust_files,"changes":changes,"limitations":"Function-source changes only; constants, types, macros and configuration may change behavior without a function-source diff."}),
    )
}
fn run_json(exe: &str, args: &[String], input: &Value) -> Result<Value, String> {
    if !Path::new(exe).is_absolute() {
        return Err("Oracle executable must be an absolute local path".into());
    }
    let bytes = serde_json::to_vec(input).map_err(|e| e.to_string())?;
    if bytes.len() > MAX_SOURCE {
        return Err("Case payload too large".into());
    }
    let mut cmd = Command::new(exe);
    cmd.args(args);
    let o = capture(&mut cmd, Some(bytes), MAX_SOURCE, 30)?;
    if !o.status.success() {
        return Err(format!(
            "Oracle exit {:?}: {}",
            o.status.code(),
            String::from_utf8_lossy(&o.stderr)
                .chars()
                .take(2048)
                .collect::<String>()
        ));
    }
    serde_json::from_slice(&o.stdout).map_err(|e| format!("Invalid JSON oracle output: {e}"))
}
fn verify(
    blood: &str,
    workspace: &str,
    rust: &str,
    other: &str,
    cases: &str,
) -> Result<Value, String> {
    if !Path::new(blood).is_absolute() {
        return Err("Blood compiler must be an absolute local path".into());
    }
    let mut checks = vec![];
    for args in [
        &["--json", "--frozen", "check"][..],
        &["--json", "--frozen", "test", "--engine", "vm"][..],
        &["--json", "--frozen", "test", "--engine", "native"][..],
    ] {
        let mut cmd = Command::new(blood);
        cmd.args(args).current_dir(workspace).env("BLOOD_JOBS", "1");
        let o = capture(&mut cmd, None, MAX_SOURCE * 2, 180)?;
        let ok = o.status.success();
        checks.push(json!({"command":args,"exit":o.status.code(),"stdout":String::from_utf8_lossy(&o.stdout),"stderr":String::from_utf8_lossy(&o.stderr)}));
        if !ok {
            return Ok(json!({"status":"compiler_refused","checks":checks,"cases":[]}));
        }
    }
    let input: Value =
        serde_json::from_str(&bounded(Path::new(cases))?).map_err(|e| e.to_string())?;
    let a = run_json(rust, &[], &input)?;
    let b = run_json(other, &[], &input)?;
    Ok(
        json!({"status":if a==b{"differential_equal"}else{"differential_mismatch"},"checks":checks,"cases_input":input,"rust":a,"blood":b,"review_required":true}),
    )
}
fn real_main() -> Result<(), String> {
    let a: Vec<String> = env::args().skip(1).collect();
    let value=match a.as_slice(){[mode,root,path]if mode=="inventory"=>{let s=source(root,path)?;json!(parse(&s)?.iter().map(|f|record(&s,path,f,None)).collect::<Vec<_>>())},[mode,root,path,namespace]if mode=="draft-all"=>{validate_ns(namespace)?;let s=source(root,path)?;json!(parse(&s)?.iter().map(|f|record(&s,path,f,Some(namespace))).collect::<Vec<_>>())},[mode,root,path,symbol,namespace]if mode=="draft"=>{validate_ns(namespace)?;let s=source(root,path)?;let f=parse(&s)?;let matches=f.iter().filter(|f|f.symbol==*symbol).collect::<Vec<_>>();if matches.len()!=1{return Err(format!("Expected unique exact symbol, found {}",matches.len()))}json!(record(&s,path,matches[0],Some(namespace)))},[mode,root,old,new,prefix]if mode=="diff"=>diff(root,old,new,prefix)?,[mode,blood,ws,rust,other,cases]if mode=="verify"=>verify(blood,ws,rust,other,cases)?,_=>return Err("Usage: hopper-port-assistant inventory ROOT FILE.rs | draft-all ROOT FILE.rs NAMESPACE | draft ROOT FILE.rs SYMBOL NAMESPACE | diff REPO OLD_REF NEW_REF PREFIX | verify ABS_BLOOD WORKSPACE ABS_RUST_ORACLE ABS_BLOOD_ORACLE CASES.json".into())};
    println!(
        "{}",
        serde_json::to_string_pretty(&value).map_err(|e| e.to_string())?
    );
    if a.first().is_some_and(|x| x == "verify") && value["status"] != "differential_equal" {
        std::process::exit(2)
    }
    Ok(())
}
fn validate_ns(s: &str) -> Result<(), String> {
    if s.split('.').any(|x| {
        x.is_empty()
            || !x.as_bytes()[0].is_ascii_alphabetic()
            || !x.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
    }) {
        Err("Invalid Blood namespace".into())
    } else {
        Ok(())
    }
}
fn main() {
    if let Err(e) = real_main() {
        eprintln!("{}", json!({"status":"error","message":e}));
        std::process::exit(1)
    }
}
