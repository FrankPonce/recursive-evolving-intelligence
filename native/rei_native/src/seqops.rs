//! lang-str's sequence and string operators (rei/seqops.py, interface v0), natively. Same values, same error classes
//! and messages, same Python equality (`==`, with seqops' rule that a bool equals only a bool at the top level).
//! Unicode properties come from tables generated from CPython (tools/gen_unicode.py -> unicode_tables.rs).
use super::*;
use crate::unicode_tables as U;

fn in_ranges(t: &[(u32, u32)], c: u32) -> bool {
    match t.binary_search_by(|&(lo, hi)| if c < lo { std::cmp::Ordering::Greater } else if c > hi { std::cmp::Ordering::Less } else { std::cmp::Ordering::Equal }) {
        Ok(_) => true, Err(_) => false,
    }
}
fn mapped(t: &[(u32, u32)], c: u32) -> u32 { match t.binary_search_by_key(&c, |&(a, _)| a) { Ok(i) => t[i].1, Err(_) => c } }
fn is_space(c: u32) -> bool { in_ranges(U::SPACE, c) }

/// Python `a == b` on kernel values (bool is an int there: True == 1 == 1.0 inside containers).
pub(crate) fn py_eq(a: &V, b: &V) -> bool {
    fn n(v: &V) -> Option<f64> { match v { V::Int(i) => Some(*i as f64), V::Float(f) => Some(*f), V::Bool(b) => Some(*b as i64 as f64), _ => None } }
    match (a, b) {
        (V::Null, V::Null) => true,
        (V::Int(x), V::Int(y)) => x == y,
        (V::Bool(x), V::Bool(y)) => x == y,
        (V::Text(x), V::Text(y)) => x == y,
        (V::List(x), V::List(y)) => x.len() == y.len() && x.iter().zip(y).all(|(p, q)| py_eq(p, q)),
        (V::Rec(x), V::Rec(y)) => x.len() == y.len() && x.iter().all(|(k, v)| y.get(k).map_or(false, |w| py_eq(v, w))),
        _ => match (n(a), n(b)) { (Some(x), Some(y)) => x == y, _ => false },
    }
}

/// seqops._same: a bool equals only a bool; otherwise Python ==.
fn same(a: &V, b: &V) -> bool {
    if matches!(a, V::Bool(_)) || matches!(b, V::Bool(_)) {
        matches!((a, b), (V::Bool(x), V::Bool(y)) if x == y)
    } else { py_eq(a, b) }
}

fn seq(x: &V) -> R<&Vec<V>> { match x { V::List(v) => Ok(v), _ => ve("sequence required") } }
fn rows(x: &V) -> R<&Vec<V>> { match x { V::List(v) if v.iter().all(|r| matches!(r, V::List(_))) => Ok(v), _ => ve("rows required") } }
fn code(c: &V) -> R<u32> { match c { V::Int(i) if (0..=0x10FFFF).contains(i) => Ok(*i as u32), _ => ve("char code required") } }
fn codes(s: &V) -> R<Vec<u32>> {
    let v = match s { V::List(v) => v, _ => return ve("char codes required") };
    v.iter().map(code).collect()
}
fn ints(cs: impl Iterator<Item = u32>) -> V { V::List(cs.map(|c| V::Int(c as i64)).collect()) }

/// int(s) on code points (CPython 3.12: non-ASCII spaces -> ' ', non-ASCII decimal digits -> ASCII, then base-10
/// parsing with ASCII whitespace around, an optional sign, single underscores between digits). None: ValueError.
fn parse_int(cs: &[u32]) -> Option<Result<i64, ()>> {
    let mut b: Vec<u8> = Vec::with_capacity(cs.len());
    for &c in cs {
        if c < 127 { b.push(c as u8); }
        else if is_space(c) { b.push(b' '); }
        else { match U::DECIMAL.binary_search_by_key(&c, |&(a, _)| a) { Ok(i) => b.push(b'0' + U::DECIMAL[i].1 as u8), Err(_) => return None } }
    }
    let sp = |x: u8| matches!(x, b' ' | b'\t' | b'\n' | 0x0b | 0x0c | b'\r');
    let mut i = 0;
    while i < b.len() && sp(b[i]) { i += 1; }
    let mut neg = false;
    if i < b.len() && (b[i] == b'+' || b[i] == b'-') { neg = b[i] == b'-'; i += 1; }
    if i < b.len() && b[i] == b'_' { return None; }
    let (mut digits, mut prev, mut acc, mut big) = (0usize, 0u8, 0i128, false);
    while i < b.len() && (b[i].is_ascii_digit() || b[i] == b'_') {
        if b[i] == b'_' { if prev == b'_' { return None; } }
        else {
            digits += 1;
            if !big { acc = acc * 10 + (b[i] - b'0') as i128; if acc > 1_000_000_000_000_000_000 { big = true; } }
        }
        prev = b[i]; i += 1;
    }
    if prev == b'_' || digits == 0 { return None; }
    while i < b.len() && sp(b[i]) { i += 1; }
    if i != b.len() { return None; }
    if big { return Some(Err(())); }
    Some(Ok(if neg { -(acc as i64) } else { acc as i64 }))
}

/// Ok(None) never happens here (every argument type is handled); the result goes through the caller's bound check.
pub(crate) fn apply_seq(name: &str, a: &[V]) -> R<Option<V>> {
    let out = match name {
        "d_runs" => {
            let mut out: Vec<Vec<V>> = vec![];
            for e in seq(&a[0])? {
                match out.last_mut() { Some(r) if same(r.last().unwrap(), e) => r.push(e.clone()), _ => out.push(vec![e.clone()]) }
            }
            V::List(out.into_iter().map(V::List).collect())
        }
        "d_member" => V::Bool(seq(&a[0])?.iter().any(|e| same(e, &a[1]))),
        "d_count" => V::Int(seq(&a[0])?.iter().filter(|e| same(e, &a[1])).count() as i64),
        "d_remove" => V::List(seq(&a[0])?.iter().filter(|e| !same(e, &a[1])).cloned().collect()),
        "d_split" => {
            let (xs, sep) = (seq(&a[0])?, seq(&a[1])?);
            if sep.is_empty() { return ve("empty separator"); }
            let (mut out, mut cur, mut i, k) = (vec![], vec![], 0usize, sep.len());
            while i < xs.len() {
                if i + k <= xs.len() && (0..k).all(|j| same(&xs[i + j], &sep[j])) { out.push(V::List(std::mem::take(&mut cur))); i += k; }
                else { cur.push(xs[i].clone()); i += 1; }
            }
            out.push(V::List(cur));
            V::List(out)
        }
        "d_join" => {
            let (rs, sep) = (rows(&a[0])?, seq(&a[1])?);
            let total: usize = rs.iter().map(|r| list(r).unwrap().len()).sum::<usize>() + sep.len() * rs.len().saturating_sub(1);
            if total > max_items() { return ve("collection bound"); }
            let mut out = Vec::with_capacity(total);
            for (i, r) in rs.iter().enumerate() { if i > 0 { out.extend(sep.iter().cloned()); } out.extend(list(r).unwrap().iter().cloned()); }
            V::List(out)
        }
        "d_rhead" => match &a[0] { V::List(x) if !x.is_empty() && matches!(x[0], V::List(_)) => x[0].clone(), _ => return ve("row required") },
        "d_rlast" => match &a[0] { V::List(x) if !x.is_empty() && matches!(x[x.len() - 1], V::List(_)) => x[x.len() - 1].clone(), _ => return ve("row required") },
        "d_cdigit" => V::Bool(in_ranges(U::DIGIT, code(&a[0])?)),
        "d_calpha" => V::Bool(in_ranges(U::ALPHA, code(&a[0])?)),
        "d_cupper" => V::Bool(in_ranges(U::UPPER, code(&a[0])?)),
        "d_clower" => V::Bool(in_ranges(U::LOWER, code(&a[0])?)),
        "d_cspace" => V::Bool(is_space(code(&a[0])?)),
        "d_cup" => V::Int(mapped(U::TO_UPPER, code(&a[0])?) as i64),
        "d_clow" => V::Int(mapped(U::TO_LOWER, code(&a[0])?) as i64),
        "d_cswap" => V::Int(mapped(U::TO_SWAP, code(&a[0])?) as i64),
        "d_words" => {
            let cs = codes(&a[0])?;
            let mut out = vec![]; let mut cur: Vec<u32> = vec![];
            for c in cs { if is_space(c) { if !cur.is_empty() { out.push(ints(cur.drain(..))); } } else { cur.push(c); } }
            if !cur.is_empty() { out.push(ints(cur.into_iter())); }
            V::List(out)
        }
        "d_parse" => {
            let cs = codes(&a[0])?;
            if cs.len() > 40 { return ve("int parse"); }
            match parse_int(&cs) { None => return ve("int parse"), Some(Err(())) => return ve("numeric bound"), Some(Ok(n)) => V::Int(n) }
        }
        "d_fmt" => {
            let s = match &a[0] {
                V::Int(i) => i.to_string(),
                V::Float(f) if f.is_finite() => { let mut s = String::new(); py_float_repr(*f, &mut s); s }
                V::Float(f) => (if f.is_nan() { "nan" } else if *f > 0.0 { "inf" } else { "-inf" }).to_string(),
                _ => return ve("number required"),
            };
            ints(s.chars().map(|c| c as u32))
        }
        "d_ksp" => V::List(vec![V::Int(32)]),
        _ => return Ok(None),
    };
    Ok(Some(out))
}

pub(crate) const NAMES: &[&str] = &["d_runs", "d_member", "d_count", "d_remove", "d_split", "d_join", "d_rhead", "d_rlast",
    "d_cdigit", "d_calpha", "d_cupper", "d_clower", "d_cspace", "d_cup", "d_clow", "d_cswap", "d_words", "d_parse",
    "d_fmt", "d_ksp"];
