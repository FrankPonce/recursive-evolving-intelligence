//! REI-NATIVE proof of concept (2026-12-19): a native evaluator for REI's kernel (`exnihilo.cosmos.execute`).
//!
//! The Python kernel is the trusted reference and stays unchanged. This module reproduces `execute` exactly:
//! input bounds -> size -> static type inference -> fuel-limited evaluation (fuel_limit() node visits, legacy 256, depth 24, every node
//! output bounded) -> output-kind check, and canonical serialization identical to `cosmos.dump`
//! (json.dumps(sort_keys=True, separators=(',', ':'), allow_nan=False), ensure_ascii, Python float repr).
//! Operators are implemented natively where their semantics are simple and exact; any application whose runtime
//! argument types fall outside a native fast path, and every operator without a native implementation (Unicode text
//! operators, learned library entries installed as Python closures), calls the operator's own Python function.
//! Differential tests against the Python kernel gate every use (native/harness/).
use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyDict, PyFloat, PyInt, PyList, PyString, PyTuple};
use std::collections::HashMap;

mod enumerator;
mod seqops;
mod unicode_tables;

/// A fast non-cryptographic hasher for internal tables (keys are program serializations and ids; no untrusted input).
#[derive(Default, Clone, Copy)]
pub(crate) struct FxHasher(u64);

impl std::hash::Hasher for FxHasher {
    fn write(&mut self, bytes: &[u8]) {
        for chunk in bytes.chunks(8) {
            let mut w = [0u8; 8];
            w[..chunk.len()].copy_from_slice(chunk);
            self.0 = (self.0.rotate_left(5) ^ u64::from_le_bytes(w)).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95);
        }
    }
    fn write_u8(&mut self, x: u8) { self.write_u64(x as u64) }
    fn write_u32(&mut self, x: u32) { self.write_u64(x as u64) }
    fn write_usize(&mut self, x: usize) { self.write_u64(x as u64) }
    fn write_u64(&mut self, x: u64) { self.0 = (self.0.rotate_left(5) ^ x).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95); }
    fn finish(&self) -> u64 { let h = self.0; let h = (h ^ (h >> 33)).wrapping_mul(0xff51_afd7_ed55_8ccd); h ^ (h >> 33) }
}

pub(crate) type FxBuild = std::hash::BuildHasherDefault<FxHasher>;
mod search;
mod pool;
mod nc2;
mod meter;
mod reach;
mod run;
mod text;
mod witness;

const MAX_NODES: usize = 48;
const MAX_DEPTH: usize = 9;
const FIX_MAX: usize = 16;

// ------------------------------------------------------------------------------------------------ limits
// Value and fuel limits, process-wide and read at call time; rei/limits.py sets them together with cosmos's
// (set_limits). Defaults = the legacy-256 profile (cosmos's item, byte, text/key and fuel limits).
use std::sync::atomic::{AtomicI64 as LimI64, AtomicUsize as LimUsize, Ordering::Relaxed as LimOrd};
static LIM_ITEMS: LimUsize = LimUsize::new(256);
static LIM_VALUE_BYTES: LimUsize = LimUsize::new(65536);
static LIM_TEXT: LimUsize = LimUsize::new(8192);
static LIM_FUEL: LimI64 = LimI64::new(256);
static LIM_PRECHECK: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
static LIM_ELEM: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);
#[inline] pub(crate) fn max_items() -> usize { LIM_ITEMS.load(LimOrd) }
#[inline] pub(crate) fn max_value_bytes() -> usize { LIM_VALUE_BYTES.load(LimOrd) }
#[inline] pub(crate) fn max_text() -> usize { LIM_TEXT.load(LimOrd) }
#[inline] pub(crate) fn fuel_limit() -> i64 { LIM_FUEL.load(LimOrd) }
/// cosmos.PRECHECK non-empty: concat and flatten refuse over-limit results before allocating them
#[inline] pub(crate) fn precheck_on() -> bool { LIM_PRECHECK.load(LimOrd) }
/// accounting v8 (cosmos.ELEM_CHARGE): a first-order operator application that succeeds and passes its bound also costs
/// floor(elements touched / 64) visits (top-level lengths of arguments and result); they count as visits and use fuel
#[inline] pub(crate) fn elem_on() -> bool { LIM_ELEM.load(LimOrd) }
#[inline] fn top_len(v: &V) -> usize { match v { V::List(x) => x.len(), V::Rec(m) => m.len(), V::Text(t) => t.chars().count(), _ => 0 } }
/// cosmos.elem_extra (0 when v8 is off); charged to `fuel` (error 'expanded fuel' if it runs out); returns the extra visits
#[inline] pub(crate) fn elem_charge(args: &[V], out: &V, fuel: &mut i64) -> R<i64> {
    if !elem_on() { return Ok(0); }
    let e = ((args.iter().map(top_len).sum::<usize>() + top_len(out)) >> 6) as i64;
    *fuel -= e;
    if *fuel < 0 { return ve("expanded fuel"); }
    Ok(e)
}

/// Sets the value and fuel limits (rei/limits.py). Fuel is at most 65535: compact candidate rows store visits as u16.
#[pyfunction]
#[pyo3(signature = (items, value_bytes, text, fuel, precheck=false, elem_charge=false))]
fn set_limits(items: usize, value_bytes: usize, text: usize, fuel: i64, precheck: bool, elem_charge: bool) -> PyResult<()> {
    if items == 0 || value_bytes == 0 || text == 0 || !(1..=u16::MAX as i64).contains(&fuel) {
        return Err(pyo3::exceptions::PyValueError::new_err("limits out of range"));
    }
    LIM_ITEMS.store(items, LimOrd); LIM_VALUE_BYTES.store(value_bytes, LimOrd);
    LIM_TEXT.store(text, LimOrd); LIM_FUEL.store(fuel, LimOrd); LIM_PRECHECK.store(precheck, LimOrd); LIM_ELEM.store(elem_charge, LimOrd);
    Ok(())
}

/// The active (items, value_bytes, text, fuel, precheck, elem_charge).
#[pyfunction]
fn get_limits() -> (usize, usize, usize, i64, bool, bool) { (max_items(), max_value_bytes(), max_text(), fuel_limit(), precheck_on(), elem_on()) }

// ------------------------------------------------------------------------------------------------ values
#[derive(Clone, Debug)]
enum V {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Text(String),
    List(Vec<V>),
    Rec(OMap<V>),
}

/// An insertion-ordered map: Python dicts keep insertion order, which Python fallbacks iterating a record observe
/// (zip, sorted, list...). Serialization and the sorting operators use `sorted()`.
#[derive(Clone, Debug)]
struct OMap<T>(Vec<(String, T)>);

impl<T> OMap<T> {
    fn new() -> Self { OMap(Vec::new()) }
    fn get(&self, k: &str) -> Option<&T> { self.0.iter().find(|(kk, _)| kk == k).map(|(_, v)| v) }
    fn insert(&mut self, k: String, v: T) {
        if let Some(e) = self.0.iter_mut().find(|(kk, _)| *kk == k) { e.1 = v } else { self.0.push((k, v)) }
    }
    fn entry_or_default(&mut self, k: String) -> &mut T where T: Default {
        let i = match self.0.iter().position(|(kk, _)| *kk == k) {
            Some(i) => i,
            None => { self.0.push((k, T::default())); self.0.len() - 1 }
        };
        &mut self.0[i].1
    }
    fn len(&self) -> usize { self.0.len() }
    fn is_empty(&self) -> bool { self.0.is_empty() }
    fn iter(&self) -> impl Iterator<Item = (&String, &T)> { self.0.iter().map(|(k, v)| (k, v)) }
    fn keys(&self) -> impl Iterator<Item = &String> { self.0.iter().map(|(k, _)| k) }
    fn values(&self) -> impl Iterator<Item = &T> { self.0.iter().map(|(_, v)| v) }
    fn sorted(&self) -> Vec<(&String, &T)> {
        let mut v: Vec<_> = self.iter().collect();
        v.sort_by(|a, b| a.0.cmp(b.0));       // byte order of UTF-8 = code point order (Python's sorted on str)
        v
    }
}

impl<T> FromIterator<(String, T)> for OMap<T> {
    fn from_iter<I: IntoIterator<Item = (String, T)>>(it: I) -> Self {
        let mut m = OMap::new();
        for (k, v) in it { m.insert(k, v); }
        m
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum K {
    Bool,
    Number,
    Text,
    List,
    Record,
    Null,
    Any,
}

fn kind_of(name: &str) -> K {
    match name {
        "bool" => K::Bool,
        "number" => K::Number,
        "text" => K::Text,
        "list" => K::List,
        "record" => K::Record,
        "null" => K::Null,
        _ => K::Any,
    }
}

fn kind(v: &V) -> K {
    match v {
        V::Bool(_) => K::Bool,
        V::Int(_) | V::Float(_) => K::Number,
        V::Text(_) => K::Text,
        V::List(_) => K::List,
        V::Rec(_) => K::Record,
        V::Null => K::Null,
    }
}

/// An error with the Python exception class it corresponds to.
#[derive(Debug)]
struct E {
    cls: String,
    msg: String,
    /// the original Python exception, when a Python operator raised it (re-raised unchanged)
    py: Option<PyErr>,
}
type R<T> = Result<T, E>;
fn ve<T>(msg: &str) -> R<T> {
    Err(E { cls: "ValueError".into(), msg: msg.into(), py: None })
}

// ------------------------------------------------------------------------------------------------ serialization
/// Where f lies exactly halfway between two texts of this length, Rust rounds up; Python takes the even last digit if that text
/// reads back as f. Below 16 digits there are no such ties.
fn even_on_tie(f: f64, exp: i32, digits: &mut String) {
    let n = digits.len();
    let near = format!("{:.*e}", n + 3, f);
    if !near.split('e').next().unwrap().ends_with("5000") { return; }
    let exact: String = format!("{:.800e}", f).split('e').next().unwrap().chars().filter(|c| *c != '.').collect();   // every digit f has
    if exact.as_bytes()[n] != b'5' || exact.bytes().skip(n + 1).any(|b| b != b'0') { return; }
    let lower = &exact[..n];
    if (lower.as_bytes()[n - 1] - b'0') % 2 == 0 && format!("{}.{}e{}", &lower[..1], &lower[1..], exp).parse::<f64>() == Ok(f) {
        *digits = lower.to_string();
    }
}

fn py_float_repr(f: f64, s: &mut String) {
    // Python repr: shortest round-trip digits; positional if -4 < decpt <= 16, else exponent with sign and >= 2 digits.
    let e = format!("{:e}", f);
    let (neg, body) = if let Some(b) = e.strip_prefix('-') { (true, b) } else { (false, e.as_str()) };
    let (mant, exp) = body.split_once('e').unwrap();
    let exp: i32 = exp.parse().unwrap();
    let mut digits: String = mant.chars().filter(|c| *c != '.').collect();
    if digits.len() >= 16 { even_on_tie(f.abs(), exp, &mut digits); }
    let n = digits.len() as i32;
    let decpt = exp + 1;
    if neg {
        s.push('-');
    }
    if decpt <= -4 || decpt > 16 {
        s.push_str(&digits[..1]);
        if n > 1 {
            s.push('.');
            s.push_str(&digits[1..]);
        }
        s.push('e');
        s.push(if exp < 0 { '-' } else { '+' });
        let a = exp.unsigned_abs();
        if a < 10 {
            s.push('0');
        }
        s.push_str(&a.to_string());
    } else if decpt <= 0 {
        s.push_str("0.");
        for _ in 0..(-decpt) {
            s.push('0');
        }
        s.push_str(&digits);
    } else if decpt >= n {
        s.push_str(&digits);
        for _ in 0..(decpt - n) {
            s.push('0');
        }
        s.push_str(".0");
    } else {
        s.push_str(&digits[..decpt as usize]);
        s.push('.');
        s.push_str(&digits[decpt as usize..]);
    }
}

fn push_json_str(t: &str, s: &mut String) {
    s.push('"');
    for c in t.chars() {
        match c {
            '"' => s.push_str("\\\""),
            '\\' => s.push_str("\\\\"),
            '\n' => s.push_str("\\n"),
            '\r' => s.push_str("\\r"),
            '\t' => s.push_str("\\t"),
            '\u{08}' => s.push_str("\\b"),
            '\u{0c}' => s.push_str("\\f"),
            c if (c as u32) < 0x20 || (c as u32) > 0x7e => {
                let mut buf = [0u16; 2];
                for u in c.encode_utf16(&mut buf) {
                    s.push_str(&format!("\\u{:04x}", u));
                }
            }
            c => s.push(c),
        }
    }
    s.push('"');
}

fn dump_into(v: &V, s: &mut String) -> R<()> {
    match v {
        V::Null => s.push_str("null"),
        V::Bool(b) => s.push_str(if *b { "true" } else { "false" }),
        V::Int(i) => s.push_str(&i.to_string()),
        V::Float(f) => {
            if !f.is_finite() {
                return ve("Out of range float values are not JSON compliant");
            }
            py_float_repr(*f, s)
        }
        V::Text(t) => push_json_str(t, s),
        V::List(xs) => {
            s.push('[');
            for (i, x) in xs.iter().enumerate() {
                if i > 0 {
                    s.push(',');
                }
                dump_into(x, s)?;
            }
            s.push(']');
        }
        V::Rec(m) => {
            s.push('{');
            for (i, (k, x)) in m.sorted().into_iter().enumerate() {
                if i > 0 {
                    s.push(',');
                }
                push_json_str(k, s);
                s.push(':');
                dump_into(x, s)?;
            }
            s.push('}');
        }
    }
    Ok(())
}

fn dump(v: &V) -> R<String> {
    let mut s = String::new();
    dump_into(v, &mut s)?;
    Ok(s)
}

fn bounded(v: &V, depth: usize) -> R<()> {
    if depth > 8 {
        return ve("value depth");
    }
    match v {
        V::Int(i) => {
            if i.unsigned_abs() > 1_000_000_000_000 {
                return ve("numeric bound");
            }
        }
        V::Float(f) => {
            if !(f.abs() <= 1e12) {
                return ve("numeric bound");
            }
        }
        V::Text(t) => {
            if t.chars().count() > max_text() {
                return ve("string bound");
            }
        }
        V::List(xs) => {
            if xs.len() > max_items() {
                return ve("collection bound");
            }
            for x in xs {
                bounded(x, depth + 1)?;
            }
        }
        V::Rec(m) => {
            if m.len() > max_items() {
                return ve("collection bound");
            }
            if m.keys().any(|k| k.chars().count() > max_text()) {
                return ve("record key");
            }
            for x in m.values() {
                bounded(x, depth + 1)?;
            }
        }
        _ => {}
    }
    if depth == 0 && dump(v)?.len() > max_value_bytes() {
        return ve("value bytes");
    }
    Ok(())
}

// ------------------------------------------------------------------------------------------------ Python conversion
fn from_py(o: &Bound<'_, PyAny>) -> R<V> {
    if o.is_none() {
        return Ok(V::Null);
    }
    if o.is_exact_instance_of::<PyBool>() {
        return Ok(V::Bool(o.extract::<bool>().unwrap()));
    }
    if o.is_exact_instance_of::<PyInt>() {
        return match o.extract::<i64>() {
            Ok(i) => Ok(V::Int(i)),
            Err(_) => ve("numeric bound"), // beyond i64 is beyond the kernel's 1e12 bound
        };
    }
    if o.is_exact_instance_of::<PyFloat>() {
        return Ok(V::Float(o.extract::<f64>().unwrap()));
    }
    if let Ok(t) = o.downcast::<PyString>() {
        return Ok(V::Text(t.to_string()));
    }
    if let Ok(l) = o.downcast::<PyList>() {
        let mut xs = Vec::with_capacity(l.len());
        for x in l.iter() {
            xs.push(from_py(&x)?);
        }
        return Ok(V::List(xs));
    }
    if let Ok(d) = o.downcast::<PyDict>() {
        let mut m = OMap::new();
        for (k, x) in d.iter() {
            let k = match k.downcast::<PyString>() {
                Ok(k) => k.to_string(),
                Err(_) => return ve("record key"),
            };
            m.insert(k, from_py(&x)?);
        }
        return Ok(V::Rec(m));
    }
    ve("unsupported value")
}

/// Deep heap bytes owned by a value (capacity-based; the value's own size_of::<V>() not included).
fn heap_bytes(v: &V) -> usize {
    match v {
        V::Text(t) => t.capacity(),
        V::List(x) => x.capacity() * std::mem::size_of::<V>() + x.iter().map(heap_bytes).sum::<usize>(),
        V::Rec(m) => m.0.capacity() * std::mem::size_of::<(String, V)>() + m.0.iter().map(|(k, x)| k.capacity() + heap_bytes(x)).sum::<usize>(),
        _ => 0,
    }
}

fn to_py<'py>(py: Python<'py>, v: &V) -> PyResult<Bound<'py, PyAny>> {
    Ok(match v {
        V::Null => py.None().into_bound(py),
        V::Bool(b) => PyBool::new(py, *b).to_owned().into_any(),
        V::Int(i) => i.into_pyobject(py)?.into_any(),
        V::Float(f) => PyFloat::new(py, *f).into_any(),
        V::Text(t) => PyString::new(py, t).into_any(),
        V::List(xs) => {
            let items: PyResult<Vec<_>> = xs.iter().map(|x| to_py(py, x)).collect();
            PyList::new(py, items?)?.into_any()
        }
        V::Rec(m) => {
            let d = PyDict::new(py);
            for (k, x) in m.iter() {
                d.set_item(k, to_py(py, x)?)?;
            }
            d.into_any()
        }
    })
}

// ------------------------------------------------------------------------------------------------ numeric helpers
fn num(v: &V) -> Option<f64> {
    match v {
        V::Int(i) => Some(*i as f64),
        V::Float(f) => Some(*f),
        _ => None,
    }
}

fn is_num(v: &V) -> bool {
    matches!(v, V::Int(_) | V::Float(_))
}

/// substrates._n: int(v) for a non-bool number with |v| < 1e9, else None.
fn small_n(v: &V) -> Option<i64> {
    match v {
        V::Int(i) if i.unsigned_abs() < 1_000_000_000 => Some(*i),
        V::Float(f) if f.abs() < 1e9 => Some(f.trunc() as i64),
        _ => None,
    }
}

fn py_float_mod(vx: f64, wx: f64) -> f64 {
    let mut m = vx % wx; // C fmod
    if m != 0.0 {
        if (wx < 0.0) != (m < 0.0) {
            m += wx;
        }
    } else {
        m = 0f64.copysign(wx);
    }
    m
}

fn py_float_floordiv(vx: f64, wx: f64) -> f64 {
    let mut m = vx % wx;
    let mut div = (vx - m) / wx;
    if m != 0.0 {
        if (wx < 0.0) != (m < 0.0) {
            m += wx;
            div -= 1.0;
        }
    }
    let _ = m;
    if div != 0.0 {
        let mut fl = div.floor();
        if div - fl > 0.5 {
            fl += 1.0;
        }
        fl
    } else {
        0f64.copysign(vx / wx)
    }
}

/// CPython 3.12 builtin sum() over ints and floats (start 0): exact int mode, then Neumaier-compensated float mode.
fn py_sum_prefixes(xs: &[V]) -> Vec<V> {
    let mut out = Vec::with_capacity(xs.len());
    let mut int_mode = true;
    let mut i_res: i64 = 0;
    let (mut f, mut c) = (0f64, 0f64);
    for x in xs {
        if int_mode {
            match x {
                V::Int(b) => {
                    i_res += *b;
                    out.push(V::Int(i_res));
                    continue;
                }
                V::Float(xf) => {
                    f = i_res as f64 + *xf; // PyNumber_Add(int, float): plain addition
                    c = 0.0;
                    int_mode = false;
                }
                _ => unreachable!(),
            }
        } else {
            let xf = match x {
                V::Int(b) => {
                    // CPython 3.12: an int in float mode is added without compensation (verified: 0 of 200,000 differ)
                    f += *b as f64;
                    let fin = if c != 0.0 && c.is_finite() { f + c } else { f };
                    out.push(V::Float(fin));
                    continue;
                }
                V::Float(xf) => *xf,
                _ => unreachable!(),
            };
            let t = f + xf;
            if f.abs() >= xf.abs() {
                c += (f - t) + xf;
            } else {
                c += (xf - t) + f;
            }
            f = t;
        }
        let fin = if c != 0.0 && c.is_finite() { f + c } else { f };
        out.push(V::Float(fin));
    }
    out
}

fn py_truthy(v: &V) -> bool {
    match v {
        V::Null => false,
        V::Bool(b) => *b,
        V::Int(i) => *i != 0,
        V::Float(f) => *f != 0.0,
        V::Text(t) => !t.is_empty(),
        V::List(xs) => !xs.is_empty(),
        V::Rec(m) => !m.is_empty(),
    }
}

/// Python == on JSON values (True == 1 == 1.0).
fn py_eq(a: &V, b: &V) -> bool {
    let n = |v: &V| -> Option<f64> {
        match v {
            V::Bool(x) => Some(if *x { 1.0 } else { 0.0 }),
            V::Int(i) => Some(*i as f64),
            V::Float(f) => Some(*f),
            _ => None,
        }
    };
    match (a, b) {
        (V::Null, V::Null) => true,
        (V::Text(x), V::Text(y)) => x == y,
        (V::List(x), V::List(y)) => x.len() == y.len() && x.iter().zip(y).all(|(p, q)| py_eq(p, q)),
        (V::Rec(x), V::Rec(y)) => x.len() == y.len() && x.iter().all(|(k, p)| y.get(k).is_some_and(|q| py_eq(p, q))),
        _ => match (n(a), n(b)) {
            (Some(x), Some(y)) => x == y,
            _ => false,
        },
    }
}

fn arith(op: char, a: &V, b: &V) -> Option<R<V>> {
    // None: runtime types outside the native fast path (the caller falls back to Python)
    match (a, b) {
        (V::Int(x), V::Int(y)) => {
            let r = match op {
                '+' => x.checked_add(*y),
                '-' => x.checked_sub(*y),
                _ => x.checked_mul(*y),
            };
            Some(match r {
                Some(v) => Ok(V::Int(v)),
                None => ve("numeric bound"), // |result| > i64 > 1e12: bounded() rejects it in Python too
            })
        }
        _ => {
            let (x, y) = (num(a)?, num(b)?);
            Some(Ok(V::Float(match op {
                '+' => x + y,
                '-' => x - y,
                _ => x * y,
            })))
        }
    }
}

// ------------------------------------------------------------------------------------------------ operators
#[derive(Clone, Copy, Debug)]
enum N {
    Reverse, Unique, Sort, Histogram, Adjacent, Graph, Columns, Flatten, Length, Sum, Delta, Keys, Values, Rows,
    Items, Chars, Render, Abs, Add, Subtract, Concat, Intersect, Pair, Zip, Equal, Cons, Drop, Even, Every2, Fdiv,
    Gt, Head, Ifl, Ifn, Init, K(i64), Last, Max, Min, Mod, Mul, Nsort, Nth, Product, Scan, Single, Snoc, Tail, Take,
    Seq(u8),
}

fn native_op(name: &str) -> Option<N> {
    use N::*;
    Some(match name {
        "reverse" => Reverse, "unique" => Unique, "sort" => Sort, "histogram" => Histogram, "adjacent" => Adjacent,
        "graph" => Graph, "columns" => Columns, "flatten" => Flatten, "length" => Length, "sum" => Sum,
        "delta" => Delta, "keys" => Keys, "values" => Values, "rows" => Rows, "items" => Items, "chars" => Chars,
        "render" => Render, "abs" => Abs, "add" => Add, "subtract" => Subtract, "concat" => Concat,
        "intersect" => Intersect, "pair" => Pair, "zip" => Zip, "equal" => Equal, "d_cons" => Cons, "d_drop" => Drop,
        "d_even" => Even, "d_every2" => Every2, "d_fdiv" => Fdiv, "d_gt" => Gt, "d_head" => Head, "d_ifl" => Ifl,
        "d_ifn" => Ifn, "d_init" => Init, "d_last" => Last, "d_max" => Max, "d_min" => Min, "d_mod" => Mod,
        "d_mul" => Mul, "d_nsort" => Nsort, "d_nth" => Nth, "d_product" => Product, "d_scan" => Scan,
        "d_single" => Single, "d_snoc" => Snoc, "d_tail" => Tail, "d_take" => Take,
        _ => {
            if let Some(i) = seqops::NAMES.iter().position(|n| *n == name) {
                return Some(Seq(i as u8));           // lang-str operators (rei/seqops.py)
            }
            if let Some(d) = name.strip_prefix("d_k") {
                if d.len() == 1 && d.as_bytes()[0].is_ascii_digit() {
                    return Some(K((d.as_bytes()[0] - b'0') as i64));
                }
            }
            return None;
        }
    })
}

fn list(v: &V) -> Option<&Vec<V>> {
    if let V::List(x) = v { Some(x) } else { None }
}
fn rec(v: &V) -> Option<&OMap<V>> {
    if let V::Rec(x) = v { Some(x) } else { None }
}

/// Apply a native operator. Ok(None): the runtime argument types are outside the native fast path (use Python).
fn apply(op: N, a: &[V]) -> R<Option<V>> {
    use N::*;
    macro_rules! L { ($i:expr) => { match list(&a[$i]) { Some(x) => x, None => return Ok(None) } } }
    macro_rules! RC { ($i:expr) => { match rec(&a[$i]) { Some(x) => x, None => return Ok(None) } } }
    if let Seq(i) = op { return seqops::apply_seq(seqops::NAMES[i as usize], a); }
    let out = match op {
        Seq(_) => unreachable!(),
        Reverse => V::List(L!(0).iter().rev().cloned().collect()),
        Unique => {
            let mut seen = std::collections::HashSet::new();
            let mut out = vec![];
            for v in L!(0) {
                if seen.insert(dump(v)?) {
                    out.push(v.clone());
                }
            }
            V::List(out)
        }
        Sort => {
            let mut keyed: Vec<(String, V)> = L!(0).iter().map(|v| Ok((dump(v)?, v.clone()))).collect::<R<_>>()?;
            keyed.sort_by(|p, q| p.0.cmp(&q.0));
            V::List(keyed.into_iter().map(|p| p.1).collect())
        }
        Histogram => {
            let mut m: OMap<V> = OMap::new();
            for v in L!(0) {
                let k = dump(v)?;
                let c = if let Some(V::Int(c)) = m.get(&k) { *c } else { 0 };
                m.insert(k, V::Int(c + 1));
            }
            V::Rec(m)
        }
        Adjacent => {
            let x = L!(0);
            V::List(x.windows(2).map(|w| V::List(vec![w[0].clone(), w[1].clone()])).collect())
        }
        Graph => {
            let x = L!(0);
            let mut g: OMap<Vec<String>> = OMap::new();
            for v in x {
                match v {
                    V::List(e) if e.len() == 2 => {}
                    _ => return ve("edge list required"),
                }
            }
            for v in x {
                let e = list(v).unwrap();
                let (p, q) = (dump(&e[0])?, dump(&e[1])?);
                g.entry_or_default(p).push(q.clone());
                g.entry_or_default(q);
            }
            V::Rec(g.0.into_iter().map(|(k, mut vs)| {
                vs.sort();
                vs.dedup();
                (k, V::List(vs.into_iter().map(V::Text).collect()))
            }).collect())
        }
        Columns => {
            let x = L!(0);
            if !x.iter().all(|v| matches!(v, V::Rec(_))) {
                return ve("record list required");
            }
            let mut keys: Vec<&String> = x.iter().flat_map(|v| rec(v).unwrap().keys()).collect();
            keys.sort();
            keys.dedup();
            V::Rec(keys.into_iter().map(|k| {
                (k.clone(), V::List(x.iter().map(|v| rec(v).unwrap().get(k).cloned().unwrap_or(V::Null)).collect()))
            }).collect())
        }
        Flatten => {
            if precheck_on() {
                let n: usize = L!(0).iter().map(|v| match v { V::List(inner) => inner.len(), _ => 1 }).sum();
                if n > max_items() { return ve("collection bound"); }
            }
            let mut out = vec![];
            for v in L!(0) {
                match v {
                    V::List(inner) => out.extend(inner.iter().cloned()),
                    other => out.push(other.clone()),
                }
            }
            V::List(out)
        }
        Length => V::Int(match &a[0] {
            V::List(x) => x.len() as i64,
            V::Rec(m) => m.len() as i64,
            V::Text(t) => t.chars().count() as i64,
            _ => 1,
        }),
        Sum => {
            let x = L!(0);
            if !x.iter().all(is_num) {
                return ve("numeric list required");
            }
            py_sum_prefixes(x).pop().unwrap_or(V::Int(0))
        }
        Delta => {
            let x = L!(0);
            if !x.iter().all(is_num) {
                return ve("numeric list required");
            }
            let mut out = vec![];
            for w in x.windows(2) {
                match arith('-', &w[1], &w[0]) {
                    Some(r) => out.push(r?),
                    None => return Ok(None),
                }
            }
            V::List(out)
        }
        Keys => V::List(RC!(0).sorted().into_iter().map(|(k, _)| V::Text(k.clone())).collect()),
        Values => V::List(RC!(0).sorted().into_iter().map(|(_, v)| v.clone()).collect()),
        Rows => {
            let m = RC!(0);
            if !m.values().all(|v| matches!(v, V::List(_))) {
                return ve("column record required");
            }
            let mut sizes: Vec<usize> = m.values().map(|v| list(v).unwrap().len()).collect();
            sizes.sort();
            sizes.dedup();
            if sizes.len() > 1 {
                return ve("ragged columns");
            }
            let n = sizes.first().copied().unwrap_or(0);
            V::List((0..n).map(|i| V::Rec(m.iter().map(|(k, v)| (k.clone(), list(v).unwrap()[i].clone())).collect())).collect())
        }
        Items => V::List(RC!(0).sorted().into_iter().map(|(k, v)| V::List(vec![V::Text(k.clone()), v.clone()])).collect()),
        Chars => match &a[0] {
            V::Text(t) => V::List(t.chars().map(|c| V::Text(c.to_string())).collect()),
            _ => return Ok(None),
        },
        Render => V::Text(dump(&a[0])?),
        Abs => match &a[0] {
            V::Int(i) => match i.checked_abs() {
                Some(v) => V::Int(v),
                None => return ve("numeric bound"),
            },
            V::Float(f) => V::Float(f.abs()),
            _ => return Ok(None),
        },
        Add => match arith('+', &a[0], &a[1]) { Some(r) => r?, None => return Ok(None) },
        Subtract => match arith('-', &a[0], &a[1]) { Some(r) => r?, None => return Ok(None) },
        Mul => match arith('*', &a[0], &a[1]) { Some(r) => r?, None => return Ok(None) },
        Concat => {
            let (x, y) = (L!(0), L!(1));
            if precheck_on() && x.len() + y.len() > max_items() { return ve("collection bound"); }
            V::List(x.iter().chain(y.iter()).cloned().collect())
        }
        Intersect => {
            let (x, y) = (L!(0), L!(1));
            let right: std::collections::HashSet<String> = y.iter().map(dump).collect::<R<_>>()?;
            let mut seen = std::collections::HashSet::new();
            let mut out = vec![];
            for v in x {
                let k = dump(v)?;
                if right.contains(&k) && seen.insert(k) {
                    out.push(v.clone());
                }
            }
            V::List(out)
        }
        Pair => V::List(vec![a[0].clone(), a[1].clone()]),
        Zip => {
            let (x, y) = (L!(0), L!(1));
            V::List(x.iter().zip(y.iter()).map(|(p, q)| V::List(vec![p.clone(), q.clone()])).collect())
        }
        Equal => V::Bool(dump(&a[0])? == dump(&a[1])?),
        Cons => {
            let x = L!(1);
            let mut out = Vec::with_capacity(x.len() + 1);
            out.push(a[0].clone());
            out.extend(x.iter().cloned());
            V::List(out)
        }
        Snoc => {
            let mut out = L!(0).clone();
            out.push(a[1].clone());
            V::List(out)
        }
        Single => V::List(vec![a[0].clone()]),
        Drop | Take => {
            let x = L!(0);
            match small_n(&a[1]) {
                None => V::List(x.clone()),
                Some(n) => {
                    let k = (n.max(0) as usize).min(x.len());
                    V::List(if matches!(op, Drop) { x[k..].to_vec() } else { x[..k].to_vec() })
                }
            }
        }
        Even => match &a[0] {
            V::Int(i) => V::Bool(i.rem_euclid(2) == 0),
            V::Float(f) => V::Bool(py_float_mod(*f, 2.0) == 0.0),
            _ => return Ok(None),
        },
        Every2 => V::List(L!(0).iter().step_by(2).cloned().collect()),
        Fdiv => {
            if !is_num(&a[1]) || !is_num(&a[0]) {
                return Ok(None);
            }
            if !py_truthy(&a[1]) {
                return ve("div 0");
            }
            match (&a[0], &a[1]) {
                (V::Int(x), V::Int(y)) => {
                    let (q, r) = (x / y, x % y);
                    V::Int(if r != 0 && ((r < 0) != (*y < 0)) { q - 1 } else { q })
                }
                _ => V::Float(py_float_floordiv(num(&a[0]).unwrap(), num(&a[1]).unwrap())),
            }
        }
        Mod => {
            if !is_num(&a[1]) || !is_num(&a[0]) {
                return Ok(None);
            }
            if !py_truthy(&a[1]) {
                return ve("mod 0");
            }
            match (&a[0], &a[1]) {
                (V::Int(x), V::Int(y)) => {
                    let r = x % y;
                    V::Int(if r != 0 && ((r < 0) != (*y < 0)) { r + y } else { r })
                }
                _ => V::Float(py_float_mod(num(&a[0]).unwrap(), num(&a[1]).unwrap())),
            }
        }
        Gt => match (num(&a[0]), num(&a[1])) {
            (Some(x), Some(y)) => V::Bool(x > y),
            _ => return Ok(None),
        },
        Head | Last => {
            let x = L!(0);
            match if matches!(op, Head) { x.first() } else { x.last() } {
                Some(v) => v.clone(),
                None => return ve("empty"),
            }
        }
        Ifl | Ifn => {
            if py_truthy(&a[0]) { a[1].clone() } else { a[2].clone() }
        }
        Init => {
            let x = L!(0);
            V::List(x[..x.len().saturating_sub(1)].to_vec())
        }
        Tail => {
            let x = L!(0);
            V::List(if x.is_empty() { vec![] } else { x[1..].to_vec() })
        }
        K(k) => V::Int(k),
        Max | Min => {
            let x = L!(0);
            if x.is_empty() {
                return ve("empty");
            }
            if !x.iter().all(|v| small_n(v).is_some()) {
                return ve("numeric list required");
            }
            let mut best = &x[0];
            for v in &x[1..] {
                let (b, c) = (num(best).unwrap(), num(v).unwrap());
                if (matches!(op, Max) && c > b) || (matches!(op, Min) && c < b) {
                    best = v;
                }
            }
            best.clone()
        }
        Nsort => {
            let x = L!(0);
            if !x.iter().all(is_num) {
                return ve("numeric sort needs numbers");
            }
            let mut y = x.clone();
            y.sort_by(|p, q| num(p).unwrap().partial_cmp(&num(q).unwrap()).unwrap());
            V::List(y)
        }
        Nth => {
            let x = L!(0);
            match small_n(&a[1]) {
                Some(n) if !x.is_empty() => x[n.rem_euclid(x.len() as i64) as usize].clone(),
                _ => return ve("nth"),
            }
        }
        Product => {
            let x = L!(0);
            if !x.iter().all(|v| small_n(v).is_some()) {
                return ve("numeric list required");
            }
            let mut acc = V::Int(1);
            for v in x {
                acc = match (&acc, v) {
                    (V::Int(p), V::Int(q)) => match p.checked_mul(*q) {
                        Some(r) => V::Int(r),
                        None => return Ok(None), // exact big-int product: let Python compute it
                    },
                    _ => V::Float(num(&acc).unwrap() * num(v).unwrap()),
                };
            }
            acc
        }
        Scan => {
            let x = L!(0);
            if !x.iter().all(is_num) {
                return ve("numbers required");
            }
            V::List(py_sum_prefixes(x))
        }
    };
    Ok(Some(out))
}

fn abort<T>() -> R<T> {
    Err(E { cls: "__ABORT__".into(), msg: String::new(), py: None })
}

/// True when none of strict-v1's pre-call checks would fire for `name` on `args` (exnihilo/strict.py: _need_num on
/// number-kind arguments, _pre resource bounds, _product_check). Conservative: anything uncertain returns false.
fn strict_ok_first(name: &str, ins: &[K], args: &[V]) -> bool {
    for (a, k) in args.iter().zip(ins) {
        if *k == K::Number && !is_num(a) { return false; }
    }
    let len = |v: &V| -> Option<usize> { if let V::List(x) = v { Some(x.len()) } else { None } };
    match name {
        "concat" => matches!((len(&args[0]), len(&args[1])), (Some(a), Some(b)) if a + b <= max_items()),
        "flatten" => match &args[0] {
            V::List(x) => x.iter().map(|e| len(e).unwrap_or(1)).sum::<usize>() <= max_items(),
            _ => false,
        },
        "d_cons" => matches!(len(&args[1]), Some(n) if n + 1 <= max_items()),
        "d_snoc" => matches!(len(&args[0]), Some(n) if n + 1 <= max_items()),
        "d_mul" => {
            let (a, b) = (num(&args[0]).unwrap(), num(&args[1]).unwrap());
            a == 0.0 || b == 0.0 || a.abs().log10() + b.abs().log10() < 12.0 - 1e-9
        }
        "add" | "subtract" => match (&args[0], &args[1]) {
            (V::Int(a), V::Int(b)) => (a.unsigned_abs() as u128) + (b.unsigned_abs() as u128) <= 2_000_000_000_000,
            _ => num(&args[0]).unwrap().abs() + num(&args[1]).unwrap().abs() <= 2e12,
        },
        "d_product" => match &args[0] {
            V::List(x) => {
                if !x.iter().all(is_num) { return false; }
                if x.iter().any(|v| num(v) == Some(0.0)) || !x.iter().all(|v| matches!(v, V::Int(_))) { return true; }
                let mut acc: i128 = 1;
                for v in x {
                    if let V::Int(i) = v {
                        acc = match acc.checked_mul(*i as i128) { Some(a) => a, None => return false };
                        if acc.unsigned_abs() > 1_000_000_000_000 { return false; }
                    }
                }
                true
            }
            _ => false,
        },
        _ => true,
    }
}

// ------------------------------------------------------------------------------------------------ programs
#[derive(Clone, Copy, Debug)]
enum H { Map, Filter, Mapi, Mapw, Filteri, Filterw, Scan2, Scan2h, Fix }

fn higher_op(name: &str) -> Option<H> {
    Some(match name {
        "h_map" => H::Map, "h_filter" => H::Filter, "e_mapi" => H::Mapi, "e_mapw" => H::Mapw,
        "e_filteri" => H::Filteri, "e_filterw" => H::Filterw, "e_scan2" => H::Scan2, "e_scan2h" => H::Scan2h,
        "e_fix" => H::Fix,
        _ => return None,
    })
}

enum Op {
    Input,
    First { native: Option<N>, py: usize, ins: Vec<K>, out: K },
    Higher { h: Option<HX>, fin: K, fout: K, args: Vec<K>, out: K },
    /// a cosmos `lib` entry (private dependency): its program runs on the argument within the same fuel
    Lib { body: Box<Node>, ins: K, out: K },
    /// cannot be reproduced natively (e.g. a cyclic library): the call aborts to the exact Python path
    Abort,
    Unknown,
}

struct Node {
    op: Op,
    is_ident: bool,
    kids: Vec<Node>,
}

struct Sig {
    ins: Vec<K>,
    out: K,
    native: Option<N>,
    py: usize,
}
struct HSig {
    fin: K,
    fout: K,
    args: Vec<K>,
    out: K,
    h: Option<H>,
    /// every native higher-order operator (positional and substrate ops, folds, numeric, typed row ops)
    hx: Option<HX>,
}

#[pyclass]
struct Kernel {
    ops: HashMap<String, Sig>,
    higher: HashMap<String, HSig>,
    py_fns: Vec<PyObject>,
    names: Vec<String>,
    disable_native: bool,
    /// strict-v1 context: native only where no strict check fires; anything else aborts to the exact Python path
    strict: bool,
    /// node visits of the last execute_one call (counted where the kernel's _meter counts them), read after errors too
    nodes: std::sync::atomic::AtomicU64,
    /// during fits_scan: the work-meter mirror, written back around every Python call (NATIVE-3)
    scan_mirror: std::sync::Mutex<Option<search::Mirror>>,
}

/// size(): reject oversized, deep or malformed trees (any violation is a ValueError in Python).
fn check_size(p: &Bound<'_, PyAny>) -> R<()> {
    let mut count = 0usize;
    let mut stack = vec![(p.clone(), 0usize)];
    while let Some((node, depth)) = stack.pop() {
        count += 1;
        if count > MAX_NODES || depth > MAX_DEPTH {
            return ve("program size/depth");
        }
        let l = match node.downcast::<PyList>() {
            Ok(l) => l.clone(),
            Err(_) => return ve("program shape"),
        };
        if l.is_empty() || !l.get_item(0).map(|h| h.is_instance_of::<PyString>()).unwrap_or(false) {
            return ve("program shape");
        }
        if l.len() > 4 {
            return ve("program arity");
        }
        for i in 1..l.len() {
            stack.push((l.get_item(i).unwrap(), depth + 1));
        }
    }
    Ok(())
}

impl Kernel {
    fn parse(&self, p: &Bound<'_, PyAny>) -> R<Node> {
        let l = p.downcast::<PyList>().map_err(|_| E { cls: "ValueError".into(), msg: "program shape".into(), py: None })?;
        let name: String = l.get_item(0).unwrap().extract().unwrap();
        let kids = (1..l.len()).map(|i| self.parse(&l.get_item(i).unwrap())).collect::<R<Vec<_>>>()?;
        let op = if name == "input" {
            Op::Input
        } else if let Some(s) = self.higher.get(&name) {
            Op::Higher { h: s.hx, fin: s.fin, fout: s.fout, args: s.args.clone(), out: s.out }
        } else if let Some(s) = self.ops.get(&name) {
            Op::First { native: if self.disable_native { None } else { s.native }, py: s.py, ins: s.ins.clone(), out: s.out }
        } else {
            Op::Unknown
        };
        let is_ident = name == "input" && kids.is_empty();
        Ok(Node { op, is_ident, kids })
    }

    /// parse with a cosmos `lib` (resolution order as cosmos: input, HIGHER, lib, OPS)
    fn parse_with(&self, p: &Bound<'_, PyAny>, lib: &HashMap<String, (Py<PyAny>, K, K)>, depth: usize) -> R<Node> {
        let l = p.downcast::<PyList>().map_err(|_| E { cls: "ValueError".into(), msg: "program shape".into(), py: None })?;
        let name: String = l.get_item(0).unwrap().extract().unwrap();
        let kids = (1..l.len()).map(|i| self.parse_with(&l.get_item(i).unwrap(), lib, depth)).collect::<R<Vec<_>>>()?;
        let op = if name == "input" {
            Op::Input
        } else if let Some(s) = self.higher.get(&name) {
            Op::Higher { h: s.hx, fin: s.fin, fout: s.fout, args: s.args.clone(), out: s.out }
        } else if let Some((body, ins, out)) = lib.get(&name) {
            if depth > 32 {
                Op::Abort
            } else {
                let b = Python::with_gil(|py| self.parse_with(body.bind(py), lib, depth + 1))?;
                Op::Lib { body: Box::new(b), ins: *ins, out: *out }
            }
        } else if let Some(s) = self.ops.get(&name) {
            Op::First { native: if self.disable_native { None } else { s.native }, py: s.py, ins: s.ins.clone(), out: s.out }
        } else {
            Op::Unknown
        };
        let is_ident = name == "input" && kids.is_empty();
        Ok(Node { op, is_ident, kids })
    }

    fn infer(&self, n: &Node, k: K, depth: usize) -> R<K> {
        if depth > MAX_DEPTH {
            return ve("program shape/depth");
        }
        match &n.op {
            Op::Input => {
                if !n.kids.is_empty() {
                    return ve("input arity");
                }
                Ok(k)
            }
            Op::Higher { fin, fout, args, out, .. } => {
                if n.kids.len() != args.len() + 1 {
                    return ve("operator arity");
                }
                let bt = self.infer(&n.kids[0], *fin, depth + 1)?;
                if bt != *fout && bt != K::Any && *fout != K::Any {
                    return ve("function type");
                }
                for (x, expected) in n.kids[1..].iter().zip(args) {
                    let actual = self.infer(x, k, depth + 1)?;
                    if *expected != K::Any && *expected != actual {
                        return ve("type mismatch");
                    }
                }
                Ok(*out)
            }
            Op::First { ins, out, .. } => {
                if n.kids.len() != ins.len() {
                    return ve("operator arity");
                }
                for (x, expected) in n.kids.iter().zip(ins) {
                    let actual = self.infer(x, k, depth + 1)?;
                    if *expected != K::Any && *expected != actual {
                        return ve("type mismatch");
                    }
                }
                Ok(*out)
            }
            Op::Lib { ins, out, .. } => {
                if n.kids.len() != 1 {
                    return ve("operator arity");
                }
                let actual = self.infer(&n.kids[0], k, depth + 1)?;
                if *ins != K::Any && *ins != actual {
                    return ve("type mismatch");
                }
                Ok(*out)
            }
            Op::Abort => abort(),
            Op::Unknown => ve("unknown operator"),
        }
    }

    fn call_py(&self, py: Python<'_>, idx: usize, args: &[V]) -> R<V> {
        let conv: PyResult<Vec<Bound<'_, PyAny>>> = args.iter().map(|a| to_py(py, a)).collect();
        let conv = conv.map_err(|e| E { cls: "RuntimeError".into(), msg: e.to_string(), py: None })?;
        let t = PyTuple::new(py, conv).map_err(|e| E { cls: "RuntimeError".into(), msg: e.to_string(), py: None })?;
        // inside fits_scan the meter's counters live in the mirror: write them back for the Python call, read them after
        // (taken out meanwhile, so a nested native call cannot write a stale copy)
        let taken = self.scan_mirror.lock().unwrap().take();
        if let Some(m) = &taken { m.store(py).map_err(|e| E { cls: "RuntimeError".into(), msg: e.to_string(), py: Some(e) })?; }
        let res = self.py_fns[idx].bind(py).call1(t);
        if let Some(mut m) = taken {
            m.load(py).map_err(|e| E { cls: "RuntimeError".into(), msg: e.to_string(), py: Some(e) })?;
            *self.scan_mirror.lock().unwrap() = Some(m);
        }
        match res {
            Ok(r) => from_py(&r),
            Err(e) => Err(E { cls: e.get_type(py).name().map(|s| s.to_string()).unwrap_or_default(), msg: e.to_string(), py: Some(e) }),
        }
    }

    fn ev(&self, py: Python<'_>, t: &Node, v: &V, depth: usize, fuel: &mut i64) -> R<V> {
        *fuel -= 1;
        if *fuel < 0 || depth > 24 {
            return ve("expanded fuel");
        }
        self.nodes.fetch_add(1, std::sync::atomic::Ordering::Relaxed);
        if t.is_ident {
            return Ok(v.clone());
        }
        match &t.op {
            Op::Higher { h, fin, fout, .. } => {
                let args = t.kids[1..].iter().map(|a| self.ev(py, a, v, depth + 1, fuel)).collect::<R<Vec<_>>>()?;
                let f = &t.kids[0];
                if self.strict && *fin == K::Number {
                    // strict _wrap_higher: _need_num on every element before the run
                    match &args[0] { V::List(xs) if xs.iter().all(is_num) => {}, _ => return abort() }
                }
                let out = if self.strict {
                    let fout = *fout;
                    let mut checked = |e: V, fu: &mut i64| -> R<V> {
                        let r = self.ev(py, f, &e, depth + 1, fu)?;
                        let ok = match fout { K::Number => is_num(&r), K::Bool => matches!(r, V::Bool(_)), _ => true };
                        if ok { Ok(r) } else { abort() }
                    };
                    run_hx(h.unwrap(), &args, fuel, &mut checked)?
                } else {
                    self.run_higher(py, h.unwrap(), f, &args, depth, fuel)?
                };
                bounded(&out, 0)?;
                Ok(out)
            }
            Op::First { native, py: idx, ins, out: out_k } => {
                let args = t.kids.iter().map(|a| self.ev(py, a, v, depth + 1, fuel)).collect::<R<Vec<_>>>()?;
                if self.strict {
                    // strict _wrap: argument, resource and product checks, then the original, then the result check;
                    // a check that would fire (or a Python-only operator) aborts before any side effect
                    if !strict_ok_first(&self.names[*idx], ins, &args) { return abort(); }
                    let out = match native {
                        Some(op) => match apply(*op, &args)? { Some(o) => o, None => return abort() },
                        None => return abort(),
                    };
                    if *out_k == K::Number && !is_num(&out) { return abort(); }
                    bounded(&out, 0)?;
                    let e = elem_charge(&args, &out, fuel)?;
                    self.nodes.fetch_add(e as u64, std::sync::atomic::Ordering::Relaxed);
                    return Ok(out);
                }
                let out = match native {
                    Some(op) => match apply(*op, &args)? {
                        Some(o) => o,
                        None => self.call_py(py, *idx, &args)?,
                    },
                    None => self.call_py(py, *idx, &args)?,
                };
                bounded(&out, 0)?;
                let e = elem_charge(&args, &out, fuel)?;
                self.nodes.fetch_add(e as u64, std::sync::atomic::Ordering::Relaxed);
                Ok(out)
            }
            Op::Lib { body, .. } => {
                let args = t.kids.iter().map(|a| self.ev(py, a, v, depth + 1, fuel)).collect::<R<Vec<_>>>()?;
                let out = self.ev(py, body, &args[0], depth + 1, fuel)?;
                bounded(&out, 0)?;
                Ok(out)
            }
            Op::Abort => abort(),
            Op::Input => unreachable!(), // ['input', x] is rejected by infer
            Op::Unknown => ve("unknown operator"),
        }
    }

    fn run_higher(&self, py: Python<'_>, h: HX, f: &Node, args: &[V], depth: usize, fuel: &mut i64) -> R<V> {
        let mut call = |e: V, fuel: &mut i64| self.ev(py, f, &e, depth + 1, fuel);
        run_hx(h, args, fuel, &mut call)
    }
}

/// The higher-order operators' run functions (exnihilo.positional / substrates), with the body applied by `call`.
fn run_h(h: H, args: &[V], fuel: &mut i64, call: &mut dyn FnMut(V, &mut i64) -> R<V>) -> R<V> {
    {
        let x = match &args[0] {
            V::List(x) => x.clone(),
            // a non-list reaching a higher-order operator (only through a library entry whose declared kind is not its
            // runtime kind): Python's behaviour depends on the type (TypeError, iterating text or record keys); abort
            _ => return abort(),
        };
        let bnum = |v: V| -> R<V> {
            match &v {
                V::Int(i) if i.unsigned_abs() as f64 <= 1e12 => Ok(v),
                V::Float(fl) if fl.abs() <= 1e12 => Ok(v),
                _ => ve("bounded number required"),
            }
        };
        let bbool = |v: V| -> R<bool> {
            match v {
                V::Bool(b) => Ok(b),
                _ => ve("predicate must return a bool"),
            }
        };
        let win = |i: usize| -> V {
            let p = if i > 0 { x[i - 1].clone() } else { x[i].clone() };
            let q = if i + 1 < x.len() { x[i + 1].clone() } else { x[i].clone() };
            V::List(vec![p, x[i].clone(), q])
        };
        let pair = |v: V| -> R<(V, V)> {
            match v {
                V::List(p) if p.len() == 2 => Ok((bnum(p[0].clone())?, bnum(p[1].clone())?)),
                _ => ve("scan2 step must return two numbers"),
            }
        };
        Ok(match h {
            H::Map => V::List(x.iter().map(|e| call(e.clone(), fuel)).collect::<R<Vec<_>>>()?),
            H::Filter => {
                let mut out = vec![];
                for e in &x {
                    if matches!(call(e.clone(), fuel)?, V::Bool(true)) {
                        out.push(e.clone());
                    }
                }
                V::List(out)
            }
            H::Mapi => V::List((0..x.len()).map(|i| bnum(call(V::List(vec![V::Int(i as i64), x[i].clone()]), fuel)?)).collect::<R<Vec<_>>>()?),
            H::Mapw => V::List((0..x.len()).map(|i| bnum(call(win(i), fuel)?)).collect::<R<Vec<_>>>()?),
            H::Filteri => {
                let mut out = vec![];
                for i in 0..x.len() {
                    if bbool(call(V::List(vec![V::Int(i as i64), x[i].clone()]), fuel)?)? {
                        out.push(x[i].clone());
                    }
                }
                V::List(out)
            }
            H::Filterw => {
                let mut out = vec![];
                for i in 0..x.len() {
                    if bbool(call(win(i), fuel)?)? {
                        out.push(x[i].clone());
                    }
                }
                V::List(out)
            }
            H::Scan2 => {
                let (mut s0, mut s1) = (V::Int(0), V::Int(0));
                let mut out = vec![];
                for e in &x {
                    let (a, b) = pair(call(V::List(vec![s0.clone(), s1.clone(), e.clone()]), fuel)?)?;
                    s0 = a;
                    s1 = b;
                    out.push(s0.clone());
                }
                V::List(out)
            }
            H::Scan2h => {
                if x.is_empty() {
                    return ve("scan2h of an empty list");
                }
                let first = bnum(x[0].clone())?;
                let (mut s0, mut s1) = (first.clone(), first);
                let mut out = vec![s0.clone()];
                for e in &x[1..] {
                    let (a, b) = pair(call(V::List(vec![s0.clone(), s1.clone(), e.clone()]), fuel)?)?;
                    s0 = a;
                    s1 = b;
                    out.push(s0.clone());
                }
                V::List(out)
            }
            H::Fix => {
                let mut cur = V::List(x);
                for _ in 0..FIX_MAX {
                    let nxt = call(cur.clone(), fuel)?;
                    if !matches!(nxt, V::List(_)) {
                        return ve("fix body must return a list");
                    }
                    if py_eq(&nxt, &cur) {
                        return Ok(cur);
                    }
                    cur = nxt;
                }
                return ve("fixed point not reached");
            }
        })
    }
}

// ---------------------------------------------- the higher-order operators of REI-best's context (NATIVE-2)
#[derive(Clone, Copy, Debug)]
enum HX {
    Base(H),
    Emap,
    Emapn,
    Efilter,
    Fold0,
    Reduce,
    Scan0,
    Fold2,
    Fold2h,
}

fn hx_of(name: &str) -> Option<HX> {
    if let Some(h) = higher_op(name) {
        return Some(HX::Base(h));
    }
    Some(match name {
        "e_map" => HX::Emap, "e_mapn" => HX::Emapn, "e_filter" => HX::Efilter, "e_fold0" => HX::Fold0,
        "e_reduce" => HX::Reduce, "e_scan0" => HX::Scan0, "e_fold2" => HX::Fold2, "e_fold2h" => HX::Fold2h,
        _ => return None,
    })
}

fn fnum(v: &V) -> bool {
    // folds/numeric _num: type in (int, float) and not abs(v) > 1e12
    match v {
        V::Int(i) => i.unsigned_abs() <= 1_000_000_000_000,
        V::Float(f) => !(f.abs() > 1e12),
        _ => false,
    }
}

/// run functions of the higher-order operators; `call` applies the element function (strict-checked by the caller)
fn run_hx(h: HX, args: &[V], fuel: &mut i64, call: &mut dyn FnMut(V, &mut i64) -> R<V>) -> R<V> {
    let x = match h {
        HX::Base(b) => return run_h(b, args, fuel, call),
        _ => match &args[0] { V::List(x) => x.clone(), _ => return abort() },
    };
    let need_row = |e: &V| -> R<()> { if matches!(e, V::List(_)) { Ok(()) } else { ve("row element required") } };
    let state = |v: V| -> R<(V, V)> {
        match v {
            V::List(p) if p.len() == 2 => {
                if !fnum(&p[0]) || !fnum(&p[1]) { return ve("bounded number required"); }
                Ok((p[0].clone(), p[1].clone()))
            }
            _ => ve("fold2 step must return two numbers"),
        }
    };
    Ok(match h {
        HX::Emap => {
            let mut out = Vec::with_capacity(x.len());
            for e in &x { need_row(e)?; out.push(call(e.clone(), fuel)?); }
            V::List(out)
        }
        HX::Emapn => {
            let mut out = Vec::with_capacity(x.len());
            for e in &x {
                need_row(e)?;
                let v = call(e.clone(), fuel)?;
                if !is_num(&v) { return ve("row body must return a number"); }
                out.push(v);
            }
            V::List(out)
        }
        HX::Efilter => {
            let mut out = vec![];
            for e in &x { need_row(e)?; if matches!(call(e.clone(), fuel)?, V::Bool(true)) { out.push(e.clone()); } }
            V::List(out)
        }
        HX::Fold0 | HX::Scan0 => {
            let mut acc = V::Int(0);
            let mut out = vec![];
            for e in &x {
                let r = call(V::List(vec![acc.clone(), e.clone()]), fuel)?;
                if !fnum(&r) { return ve("fold step must return a bounded number"); }
                acc = r;
                if matches!(h, HX::Scan0) { out.push(acc.clone()); }
            }
            if matches!(h, HX::Scan0) { V::List(out) } else { acc }
        }
        HX::Reduce => {
            if x.is_empty() { return ve("reduce of an empty list"); }
            let mut acc = x[0].clone();
            for e in &x[1..] {
                let r = call(V::List(vec![acc.clone(), e.clone()]), fuel)?;
                if !fnum(&r) { return ve("fold step must return a bounded number"); }
                acc = r;
            }
            acc
        }
        HX::Fold2 | HX::Fold2h => {
            let (mut s0, mut s1, rest): (V, V, &[V]) = if matches!(h, HX::Fold2) {
                (V::Int(0), V::Int(0), &x[..])
            } else {
                if x.is_empty() { return ve("fold2h of an empty list"); }
                if !fnum(&x[0]) { return ve("bounded number required"); }
                (x[0].clone(), x[0].clone(), &x[1..])
            };
            for e in rest {
                let (a, b) = state(call(V::List(vec![s0.clone(), s1.clone(), e.clone()]), fuel)?)?;
                s0 = a; s1 = b;
            }
            V::List(vec![s0, s1])
        }
        HX::Base(_) => unreachable!(),
    })
}

impl Kernel {
    fn execute(&self, py: Python<'_>, p: &Bound<'_, PyAny>, node: &R<Node>, x: &R<V>) -> R<V> {
        let x = match x {
            Ok(x) => x,
            Err(e) => return Err(E { cls: e.cls.clone(), msg: e.msg.clone(), py: None }),
        };
        bounded(x, 0)?;
        check_size(p)?;
        let node = match node {
            Ok(n) => n,
            Err(e) => return Err(E { cls: e.cls.clone(), msg: e.msg.clone(), py: None }),
        };
        let expected = self.infer(node, kind(x), 0)?;
        let mut fuel: i64 = fuel_limit();
        let out = self.ev(py, node, x, 0, &mut fuel)?;
        if kind(&out) != expected {
            return ve("output type");
        }
        Ok(out)
    }
}

#[pymethods]
impl Kernel {
    /// Snapshot the operator tables: `ops` = cosmos.OPS ({name: (input kinds, output kind, function)}), `higher` =
    /// cosmos.HIGHER ({name: (fin, fout, arg kinds, output kind, run)}). `disable_native=True` routes every first-order
    /// operator through Python (isolates the evaluator's own speed and correctness).
    #[new]
    #[pyo3(signature = (ops, higher, disable_native=false, python_only=None, strict=false))]
    fn new(ops: &Bound<'_, PyDict>, higher: &Bound<'_, PyDict>, disable_native: bool, python_only: Option<Vec<String>>, strict: bool) -> PyResult<Self> {
        let python_only: std::collections::HashSet<String> = python_only.unwrap_or_default().into_iter().collect();
        let mut k = Kernel { ops: HashMap::new(), higher: HashMap::new(), py_fns: vec![], names: vec![], disable_native, strict, nodes: std::sync::atomic::AtomicU64::new(0), scan_mirror: std::sync::Mutex::new(None) };
        for (name, sig) in ops.iter() {
            let name: String = name.extract()?;
            let sig = sig.downcast::<PyTuple>()?;
            let ins: Vec<K> = sig.get_item(0)?.downcast::<PyTuple>()?.iter().map(|s| kind_of(&s.extract::<String>().unwrap())).collect();
            let out = kind_of(&sig.get_item(1)?.extract::<String>()?);
            k.py_fns.push(sig.get_item(2)?.unbind());
            k.names.push(name.clone());
            let native = if python_only.contains(&name) { None } else { native_op(&name) };
            k.ops.insert(name.clone(), Sig { ins, out, native, py: k.py_fns.len() - 1 });
        }
        for (name, sig) in higher.iter() {
            let name: String = name.extract()?;
            let sig = sig.downcast::<PyTuple>()?;
            let args: Vec<K> = sig.get_item(2)?.downcast::<PyTuple>()?.iter().map(|s| kind_of(&s.extract::<String>().unwrap())).collect();
            let h = higher_op(&name);
            let hx = hx_of(&name);
            if hx.is_none() {
                return Err(PyRuntimeError::new_err(format!("no native implementation of higher-order operator {name}")));
            }
            k.higher.insert(name, HSig { fin: kind_of(&sig.get_item(0)?.extract::<String>()?),
                fout: kind_of(&sig.get_item(1)?.extract::<String>()?), args, out: kind_of(&sig.get_item(3)?.extract::<String>()?), h, hx });
        }
        Ok(k)
    }

    /// cosmos.execute(p, x, {}) for one program and input. Returns (True, value, nodes) or (False, exception, nodes):
    /// the exception is of the same class (the original object when a Python operator raised it); nodes are the node
    /// visits counted where the kernel's _meter counts them. Re-entrant (a learned abstraction may call back into it).
    #[pyo3(signature = (p, x, lib=None))]
    fn execute_one<'py>(&self, py: Python<'py>, p: &Bound<'py, PyAny>, x: &Bound<'py, PyAny>, lib: Option<&Bound<'py, PyDict>>) -> PyResult<(u8, Bound<'py, PyAny>, u64)> {
        use std::sync::atomic::Ordering::Relaxed;
        let mut lm: HashMap<String, (Py<PyAny>, K, K)> = HashMap::new();
        if let Some(d) = lib {
            for (k, v) in d.iter() {
                let v = v.downcast::<PyDict>()?;
                let prog = v.get_item("program")?.ok_or_else(|| PyRuntimeError::new_err("lib entry without program"))?;
                let ik = kind_of(&v.get_item("input_kind")?.map(|s| s.extract::<String>()).transpose()?.unwrap_or_default());
                let ok = kind_of(&v.get_item("output_kind")?.map(|s| s.extract::<String>()).transpose()?.unwrap_or_default());
                lm.insert(k.extract()?, (prog.unbind(), ik, ok));
            }
        }
        let saved = self.nodes.swap(0, Relaxed);
        let node = match check_size(p) { Ok(()) => if lm.is_empty() { self.parse(p) } else { self.parse_with(p, &lm, 0) }, Err(e) => Err(e) };
        let xv = from_py(x);
        let r = self.execute(py, p, &node, &xv);
        let mine = self.nodes.swap(saved, Relaxed);
        match r {
            Ok(v) => Ok((0, to_py(py, &v)?, mine)),
            Err(e) if e.cls == "__ABORT__" => Ok((2, py.None().into_bound(py), mine)),
            Err(e) => {
                let exc = match e.py {
                    Some(err) => err.into_value(py).into_bound(py).into_any(),
                    None => py.import("builtins")?.getattr(e.cls.as_str())?.call1((e.msg,))?,
                };
                Ok((1, exc, mine))
            }
        }
    }

    /// NATIVE-3 batch fit scan: `next(i for i, p in enumerate(programs[start:]) if fits(p, cases))` where fits is
    /// rei.solver._fits (`all(dump(execute(p, x, {})) == out_dump)`, ERR -> False), each execute charged as work mode's
    /// execute charges it: 'executions' (checked), then on the native-kernel path (native_path) exec_native and the node
    /// visits, on the Python counting path exec_python first; every charge with the allowance check. One call per scan.
    /// Returns (index of the first fitting program or None, exhausted counter or None).
    #[pyo3(signature = (programs, cases, start=0, meter=None, native_path=true))]
    fn fits_scan<'py>(&self, py: Python<'py>, programs: &Bound<'py, PyList>, cases: Vec<(Bound<'py, PyAny>, String)>, start: usize,
                      meter: search::MeterArg<'py>, native_path: bool) -> PyResult<(Option<usize>, Option<String>)> {
        use std::sync::atomic::Ordering::Relaxed;
        let m = search::Mirror::from_arg(py, meter)?;
        let on = m.on;
        *self.scan_mirror.lock().unwrap() = Some(m);
        let xs: Vec<R<V>> = cases.iter().map(|(x, _)| from_py(x)).collect();
        let charge = |k: usize, n: i64| -> Result<(), usize> {
            let mut g = self.scan_mirror.lock().unwrap();
            match g.as_mut().unwrap().charge(k, n) { Ok(()) => Ok(()), Err(search::Stop::Exh(k)) => Err(k), Err(search::Stop::Py(_)) => Ok(()) }
        };
        let bump = |native: bool| {
            if on { let mut g = self.scan_mirror.lock().unwrap(); let mm = g.as_mut().unwrap(); if native { mm.en += 1 } else { mm.ep += 1 } }
        };
        let mut out: PyResult<(Option<usize>, Option<String>)> = Ok((None, None));
        'outer: for i in start..programs.len() {
            let p = programs.get_item(i)?;
            let node = match check_size(&p) { Ok(()) => self.parse(&p), Err(e) => Err(e) };
            let mut fit = true;
            for (ci, (_, want)) in cases.iter().enumerate() {
                if let Err(k) = charge(search::C_EXE, 1) { out = Ok((None, Some(search::stop_label(k)))); break 'outer; }
                if !native_path { bump(false); }
                let saved = self.nodes.swap(0, Relaxed);
                let r = self.execute(py, &p, &node, &xs[ci]);
                let n = self.nodes.swap(saved, Relaxed);
                if let Err(e) = &r { if e.cls == "__ABORT__" { out = Err(PyRuntimeError::new_err("fits_scan: a runtime type outside the native semantics")); break 'outer; } }
                if native_path { bump(true); }
                if let Err(k) = charge(search::C_VIS, n as i64) { out = Ok((None, Some(search::stop_label(k)))); break 'outer; }
                match r {
                    Ok(v) => { if dump(&v).map(|d| d != *want).unwrap_or(true) { fit = false; break; } }
                    Err(e) => {
                        use pyo3::exceptions::*;
                        let caught = match &e.py {
                            Some(err) => err.is_instance_of::<PyValueError>(py) || err.is_instance_of::<PyTypeError>(py) || err.is_instance_of::<PyKeyError>(py)
                                || err.is_instance_of::<PyOverflowError>(py) || err.is_instance_of::<PyRecursionError>(py) || err.is_instance_of::<PyZeroDivisionError>(py)
                                || err.is_instance_of::<PyIndexError>(py) || err.is_instance_of::<PyMemoryError>(py),
                            None => ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError", "ZeroDivisionError", "IndexError", "MemoryError"].contains(&e.cls.as_str()),
                        };
                        if caught { fit = false; break; }
                        out = Err(match e.py { Some(err) => err, None => PyRuntimeError::new_err(format!("{}: {}", e.cls, e.msg)) });
                        break 'outer;
                    }
                }
            }
            if fit { out = Ok((Some(i), None)); break; }
        }
        let m = self.scan_mirror.lock().unwrap().take();
        if let Some(m) = m { m.store(py)?; }
        out
    }

    /// NATIVE-3 port 2 (deduce): run `p` on each input as rei.deduce.run does (one metered execute per input, in order;
    /// the first error of deduce's ERR classes returns None), every execute charged as work mode's execute.
    /// Returns (outputs or None, stop label or None).
    #[pyo3(signature = (p, xs, meter=None, native_path=true))]
    fn deduce_run<'py>(&self, py: Python<'py>, p: &Bound<'py, PyAny>, xs: &Bound<'py, PyList>, meter: search::MeterArg<'py>,
                       native_path: bool) -> PyResult<(Option<Vec<Bound<'py, PyAny>>>, Option<String>)> {
        self.scan_begin(py, meter)?;
        let node = match check_size(p) { Ok(()) => self.parse(p), Err(e) => Err(e) };
        let mut outs = vec![];
        let mut res: PyResult<(Option<Vec<Bound<'py, PyAny>>>, Option<String>)> = Ok((None, None));
        let mut done = true;
        for x in xs.iter() {
            match self.exec_metered(py, p, &node, &from_py(&x), native_path) {
                Err(stop) => { res = stop.map(|l| (None, Some(l))); done = false; break; }
                Ok(Ok(v)) => outs.push(to_py(py, &v)?),
                Ok(Err(e)) => match deduce_err(py, e) { Ok(()) => { done = false; break; } Err(err) => { res = Err(err); done = false; break; } },
            }
        }
        if done { res = Ok((Some(outs), None)); }
        self.scan_end(py)?;
        res
    }

    /// deduce's kept/dropped predicate loop: for p in preds[start:]: the clock read (deadline), then
    /// all((execute(p, x) is True) == k for x, k in items) (short-circuit; deduce's ERR -> next p).
    /// Returns (index of the first p that holds, 'deadline' | stop label | None).
    #[pyo3(signature = (preds, items, start, deadline, clock, meter=None, native_path=true))]
    fn deduce_label_scan<'py>(&self, py: Python<'py>, preds: &Bound<'py, PyList>, items: Vec<(Bound<'py, PyAny>, bool)>, start: usize,
                              deadline: f64, clock: u8, meter: search::MeterArg<'py>, native_path: bool) -> PyResult<(Option<usize>, Option<String>)> {
        self.scan_begin(py, meter)?;
        let t0 = std::time::Instant::now();
        let xs: Vec<(R<V>, bool)> = items.iter().map(|(x, k)| (from_py(x), *k)).collect();
        let mut res: PyResult<(Option<usize>, Option<String>)> = Ok((None, None));
        'outer: for i in start..preds.len() {
            match self.clock_past(clock, deadline, t0) { Err(l) => { res = Ok((None, Some(l))); break; } Ok(true) => { res = Ok((None, Some("deadline".into()))); break; } Ok(false) => {} }
            let p = preds.get_item(i)?;
            let node = match check_size(&p) { Ok(()) => self.parse(&p), Err(e) => Err(e) };
            let mut holds = true;
            for (x, k) in &xs {
                match self.exec_metered(py, &p, &node, x, native_path) {
                    Err(stop) => { res = stop.map(|l| (None, Some(l))); break 'outer; }
                    Ok(Ok(v)) => { if matches!(v, V::Bool(true)) != *k { holds = false; break; } }
                    Ok(Err(e)) => match deduce_err(py, e) { Ok(()) => { holds = false; break; } Err(err) => { res = Err(err); break 'outer; } },
                }
            }
            if holds { res = Ok((Some(i), None)); break; }
        }
        self.scan_end(py)?;
        res
    }

    /// deduce's filter-map predicate loop: for p in preds[start:]: the clock read (deadline), then
    /// ks = [[x for x in m if execute(p, x) is True] for m in mids] (every element; deduce's ERR -> next p); the first p
    /// whose ks match out_lens in length and drop something is returned with its ks.
    /// Returns (index or None, ks or None, 'deadline' | stop label | None).
    #[pyo3(signature = (preds, mids, out_lens, start, deadline, clock, meter=None, native_path=true))]
    fn deduce_filter_scan<'py>(&self, py: Python<'py>, preds: &Bound<'py, PyList>, mids: &Bound<'py, PyList>, out_lens: Vec<usize>, start: usize,
                               deadline: f64, clock: u8, meter: search::MeterArg<'py>, native_path: bool)
                               -> PyResult<(Option<usize>, Option<Vec<Vec<Bound<'py, PyAny>>>>, Option<String>)> {
        self.scan_begin(py, meter)?;
        let t0 = std::time::Instant::now();
        let mut ms: Vec<Vec<(Bound<'py, PyAny>, R<V>)>> = vec![];
        for m in mids.iter() { ms.push(m.downcast::<PyList>()?.iter().map(|x| { let v = from_py(&x); (x, v) }).collect()); }
        let mut res: PyResult<(Option<usize>, Option<Vec<Vec<Bound<'py, PyAny>>>>, Option<String>)> = Ok((None, None, None));
        'outer: for i in start..preds.len() {
            match self.clock_past(clock, deadline, t0) { Err(l) => { res = Ok((None, None, Some(l))); break; } Ok(true) => { res = Ok((None, None, Some("deadline".into()))); break; } Ok(false) => {} }
            let p = preds.get_item(i)?;
            let node = match check_size(&p) { Ok(()) => self.parse(&p), Err(e) => Err(e) };
            let mut ks: Vec<Vec<Bound<'py, PyAny>>> = vec![];
            let mut failed = false;
            for m in &ms {
                let mut kept = vec![];
                for (xo, x) in m {
                    match self.exec_metered(py, &p, &node, x, native_path) {
                        Err(stop) => { res = stop.map(|l| (None, None, Some(l))); break 'outer; }
                        Ok(Ok(v)) => { if matches!(v, V::Bool(true)) { kept.push(xo.clone()); } }
                        Ok(Err(e)) => match deduce_err(py, e) { Ok(()) => { failed = true; break; } Err(err) => { res = Err(err); break 'outer; } },
                    }
                }
                if failed { break; }
                ks.push(kept);
            }
            if failed { continue; }
            let lens_ok = ks.len() == out_lens.len() && ks.iter().zip(&out_lens).all(|(k, o)| k.len() == *o);
            let drops = ks.iter().zip(&ms).any(|(k, m)| k.len() < m.len());
            if lens_ok && drops { res = Ok((Some(i), Some(ks), None)); break; }
        }
        self.scan_end(py)?;
        res
    }

    /// Operators without a native implementation (they run through their Python functions).
    fn python_ops(&self) -> Vec<String> {
        let mut v: Vec<String> = self.ops.iter().filter(|(_, s)| s.native.is_none()).map(|(n, _)| n.clone()).collect();
        v.sort();
        v
    }

    /// For each program, for each input: (dump(output), None) or (None, exception class name), as
    /// `[cosmos.dump(cosmos.execute(p, x, {})) ...]` with errors caught.
    fn execute_dumps(&self, py: Python<'_>, programs: &Bound<'_, PyList>, inputs: &Bound<'_, PyList>) -> PyResult<Vec<Vec<(Option<String>, Option<String>)>>> {
        let xs: Vec<R<V>> = inputs.iter().map(|x| from_py(&x)).collect();
        let mut out = Vec::with_capacity(programs.len());
        for p in programs.iter() {
            let node = match check_size(&p) {
                Ok(()) => self.parse(&p),
                Err(e) => Err(e),
            };
            let mut row = Vec::with_capacity(xs.len());
            for x in &xs {
                row.push(match self.execute(py, &p, &node, x).and_then(|v| dump(&v)) {
                    Ok(s) => (Some(s), None),
                    Err(e) => (None, Some(e.cls)),
                });
            }
            out.push(row);
        }
        Ok(out)
    }

    /// Same as execute_dumps for one (program, input) pair per row: `pairs` = [[program, input], ...].
    fn execute_pairs(&self, py: Python<'_>, pairs: &Bound<'_, PyList>) -> PyResult<Vec<(Option<String>, Option<String>)>> {
        let mut out = Vec::with_capacity(pairs.len());
        for pair in pairs.iter() {
            let pair = pair.downcast::<PyList>()?;
            let (p, x) = (pair.get_item(0)?, pair.get_item(1)?);
            let node = match check_size(&p) {
                Ok(()) => self.parse(&p),
                Err(e) => Err(e),
            };
            let xv = from_py(&x);
            out.push(match self.execute(py, &p, &node, &xv).and_then(|v| dump(&v)) {
                Ok(s) => (Some(s), None),
                Err(e) => (None, Some(e.cls)),
            });
        }
        Ok(out)
    }

    /// cosmos.dump of a value (serialization test).
    fn dump(&self, x: &Bound<'_, PyAny>) -> PyResult<String> {
        let v = from_py(x).map_err(|e| PyRuntimeError::new_err(e.msg))?;
        dump(&v).map_err(|e| PyRuntimeError::new_err(e.msg))
    }
}

// ------------------------------------------------------------------------------------------------ allocation counting
// MEM-NATIVE-1: an opt-in counting allocator (cargo feature `alloc-stats`); production builds use the system allocator.
#[cfg(feature = "alloc-stats")]
mod alloc_counter {
    use std::alloc::{GlobalAlloc, Layout, System};
    use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
    pub static ALLOCS: AtomicU64 = AtomicU64::new(0);
    pub static FREES: AtomicU64 = AtomicU64::new(0);
    pub static LIVE: AtomicU64 = AtomicU64::new(0);
    pub static PEAK: AtomicU64 = AtomicU64::new(0);
    pub struct Counting;
    unsafe impl GlobalAlloc for Counting {
        unsafe fn alloc(&self, l: Layout) -> *mut u8 {
            let p = System.alloc(l);
            if !p.is_null() {
                ALLOCS.fetch_add(1, Relaxed);
                let live = LIVE.fetch_add(l.size() as u64, Relaxed) + l.size() as u64;
                PEAK.fetch_max(live, Relaxed);
            }
            p
        }
        unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
            FREES.fetch_add(1, Relaxed); LIVE.fetch_sub(l.size() as u64, Relaxed); System.dealloc(p, l)
        }
        unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
            let q = System.realloc(p, l, n);
            if !q.is_null() {
                ALLOCS.fetch_add(1, Relaxed);
                if n >= l.size() {
                    let live = LIVE.fetch_add((n - l.size()) as u64, Relaxed) + (n - l.size()) as u64; PEAK.fetch_max(live, Relaxed);
                } else { LIVE.fetch_sub((l.size() - n) as u64, Relaxed); }
            }
            q
        }
    }
    #[global_allocator]
    static GLOBAL: Counting = Counting;
}

/// Meter.seconds()'s division as the native mirror computes it (tests: equal to Python's int / int at any magnitude).
#[pyfunction]
fn units_to_seconds(units: i128, scale: i128) -> f64 {
    search::div_round(units, scale)
}

/// (allocations, frees, live bytes, peak live bytes, reset peak) of the native heap; None without the alloc-stats feature
#[pyfunction]
#[pyo3(signature = (reset_peak=false))]
fn alloc_stats(reset_peak: bool) -> Option<(u64, u64, u64, u64)> {
    #[cfg(feature = "alloc-stats")]
    {
        use std::sync::atomic::Ordering::Relaxed;
        use alloc_counter::*;
        let out = (ALLOCS.load(Relaxed), FREES.load(Relaxed), LIVE.load(Relaxed), PEAK.load(Relaxed));
        if reset_peak { PEAK.store(LIVE.load(Relaxed), Relaxed); }
        return Some(out);
    }
    #[cfg(not(feature = "alloc-stats"))]
    { let _ = reset_peak; None }
}

/// deduce's ERR (no MemoryError): Ok(()) = caught (skip), Err(exception to raise)
fn deduce_err(py: Python<'_>, e: E) -> PyResult<()> {
    use pyo3::exceptions::*;
    if e.cls == "__ABORT__" { return Err(PyRuntimeError::new_err("native deduce: a runtime type outside the native semantics")); }
    let caught = match &e.py {
        Some(err) => err.is_instance_of::<PyValueError>(py) || err.is_instance_of::<PyTypeError>(py) || err.is_instance_of::<PyKeyError>(py)
            || err.is_instance_of::<PyOverflowError>(py) || err.is_instance_of::<PyRecursionError>(py) || err.is_instance_of::<PyZeroDivisionError>(py)
            || err.is_instance_of::<PyIndexError>(py),
        None => ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError", "ZeroDivisionError", "IndexError"].contains(&e.cls.as_str()),
    };
    if caught { Ok(()) } else { Err(match e.py { Some(err) => err, None => PyRuntimeError::new_err(format!("{}: {}", e.cls, e.msg)) }) }
}

impl Kernel {
    fn scan_begin(&self, py: Python<'_>, meter: search::MeterArg<'_>) -> PyResult<()> {
        let m = search::Mirror::from_arg(py, meter)?;
        *self.scan_mirror.lock().unwrap() = Some(m);
        Ok(())
    }

    fn scan_end(&self, py: Python<'_>) -> PyResult<()> {
        let m = self.scan_mirror.lock().unwrap().take();
        if let Some(m) = m { m.store(py)?; }
        Ok(())
    }

    /// One execute as work mode's execute runs it: 'executions' (checked), then on the native-kernel path exec_native and
    /// the node visits, on the Python counting path exec_python first; Err(Some(label)) when the allowance runs out,
    /// Err(None) never. Ok(result of the evaluation).
    fn exec_metered(&self, py: Python<'_>, p: &Bound<'_, PyAny>, node: &R<Node>, x: &R<V>, native_path: bool) -> Result<R<V>, PyResult<String>> {
        self.exec_metered_py(py, p, node, x, native_path, None)
    }

    /// exec_metered with strict-v1 support: in strict mode the kernel never calls Python (a would-be strict rejection or a
    /// Python-only operator aborts), so the evaluation is pure: it runs first, and without an abort the charges follow in
    /// work mode's order (no charge happens during it, so every check sees the same state); on an abort the module's own
    /// execute binding `py_exec(p, x)` runs the call, charging everything itself (its kernel attempt aborts again; then the
    /// exact Python path with strict-v1's side effects).
    fn exec_metered_py(&self, py: Python<'_>, p: &Bound<'_, PyAny>, node: &R<Node>, x: &R<V>, native_path: bool,
                       py_exec: Option<&Bound<'_, PyAny>>) -> Result<R<V>, PyResult<String>> {
        use std::sync::atomic::Ordering::Relaxed;
        if self.strict {
            let pe = match py_exec { Some(f) => f, None => return Err(Err(PyRuntimeError::new_err("strict mode needs the execute binding"))) };
            let saved = self.nodes.swap(0, Relaxed);
            let r = self.execute(py, p, node, x);
            let n = self.nodes.swap(saved, Relaxed);
            if matches!(&r, Err(e) if e.cls == "__ABORT__") {
                let xo = match x { Ok(v) => match to_py(py, v) { Ok(o) => o, Err(e) => return Err(Err(e)) }, Err(_) => return Err(Err(PyRuntimeError::new_err("input not representable"))) };
                let taken = self.scan_mirror.lock().unwrap().take();
                if let Some(m) = &taken { if let Err(e) = m.store(py) { return Err(Err(e)); } }
                let res = pe.call1((p.clone(), xo, PyDict::new(py)));
                if let Some(mut m) = taken { if let Err(e) = m.load(py) { return Err(Err(e)); } *self.scan_mirror.lock().unwrap() = Some(m); }
                return Ok(match res {
                    Ok(v) => from_py(&v),
                    Err(e) => Err(E { cls: e.get_type(py).name().map(|s| s.to_string()).unwrap_or_default(), msg: e.to_string(), py: Some(e) }),
                });
            }
            let charge = |k: usize, n: i64| -> Result<(), String> {
                let mut g = self.scan_mirror.lock().unwrap();
                match g.as_mut().unwrap().charge(k, n) { Ok(()) => Ok(()), Err(search::Stop::Exh(k)) => Err(search::stop_label(k)), Err(search::Stop::Py(_)) => Ok(()) }
            };
            charge(search::C_EXE, 1).map_err(Ok)?;
            { let mut g = self.scan_mirror.lock().unwrap(); let mm = g.as_mut().unwrap(); if mm.on { if native_path { mm.en += 1 } else { mm.ep += 1 } } }
            charge(search::C_VIS, n as i64).map_err(Ok)?;
            return Ok(r);
        }
        let charge = |k: usize, n: i64| -> Result<(), String> {
            let mut g = self.scan_mirror.lock().unwrap();
            match g.as_mut().unwrap().charge(k, n) { Ok(()) => Ok(()), Err(search::Stop::Exh(k)) => Err(search::stop_label(k)), Err(search::Stop::Py(_)) => Ok(()) }
        };
        let bump = |native: bool| {
            let mut g = self.scan_mirror.lock().unwrap(); let mm = g.as_mut().unwrap();
            if mm.on { if native { mm.en += 1 } else { mm.ep += 1 } }
        };
        charge(search::C_EXE, 1).map_err(Ok)?;
        if !native_path { bump(false); }
        let saved = self.nodes.swap(0, Relaxed);
        let r = self.execute(py, p, node, x);
        let n = self.nodes.swap(saved, Relaxed);
        if native_path { bump(true); }
        charge(search::C_VIS, n as i64).map_err(Ok)?;
        Ok(r)
    }

    /// The stage module's `time.perf_counter() > deadline`: clock 0 = real (no charge), 1 = real + a 'structural' charge,
    /// 2 = virtual (work units) + a 'structural' charge. deadline: virtual seconds (2) or remaining real seconds (0, 1).
    fn clock_past(&self, clock: u8, deadline: f64, t0: std::time::Instant) -> Result<bool, String> {
        if clock >= 1 {
            let mut g = self.scan_mirror.lock().unwrap();
            let mm = g.as_mut().unwrap();
            if let Err(search::Stop::Exh(k)) = mm.charge(search::C_STRUCT, 1) { return Err(search::stop_label(k)); }
            if clock == 2 { return Ok(mm.seconds() > deadline); }
        }
        Ok(t0.elapsed().as_secs_f64() > deadline)
    }
}

/// The Unicode version of the string operators' tables (generated from CPython; rei/native_exec.py compares it).
#[pyfunction]
fn unicode_version() -> &'static str { unicode_tables::UNIDATA_VERSION }

/// One lang-str operator applied natively (tests: native/harness/seqops_equiv.py): its value, or the ValueError it raises.
#[pyfunction]
fn seqop<'py>(py: Python<'py>, name: &str, args: Vec<Bound<'py, PyAny>>) -> PyResult<Bound<'py, PyAny>> {
    let vs: Vec<V> = match args.iter().map(from_py).collect::<R<Vec<V>>>() { Ok(v) => v, Err(e) => return Err(pyo3::exceptions::PyValueError::new_err(e.msg)) };
    match seqops::apply_seq(name, &vs) {
        Ok(Some(v)) => to_py(py, &v),
        Ok(None) => Err(PyRuntimeError::new_err(format!("not a native lang-str operator: {name}"))),
        Err(e) => Err(pyo3::exceptions::PyValueError::new_err(e.msg)),
    }
}

/// Returns the crate version (toolchain smoke test).
#[pyfunction]
fn version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

/// Hash of the Rust sources this extension was built from (build.rs; rei/runinfo.py compares it with the tree's).
#[pyfunction]
fn source_hash() -> &'static str {
    env!("REI_SOURCE_HASH")
}

#[pymodule]
fn rei_native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(version, m)?)?;
    m.add_function(wrap_pyfunction!(source_hash, m)?)?;
    m.add_function(wrap_pyfunction!(set_limits, m)?)?;
    m.add_function(wrap_pyfunction!(unicode_version, m)?)?;
    m.add_function(wrap_pyfunction!(seqop, m)?)?;
    m.add_function(wrap_pyfunction!(get_limits, m)?)?;
    m.add_function(wrap_pyfunction!(alloc_stats, m)?)?;
    m.add_function(wrap_pyfunction!(units_to_seconds, m)?)?;
    m.add_function(wrap_pyfunction!(reach::concept_reach, m)?)?;
    m.add_function(wrap_pyfunction!(text::dump_text, m)?)?;
    m.add_function(wrap_pyfunction!(text::key_text, m)?)?;
    m.add_function(wrap_pyfunction!(run::same_value, m)?)?;
    m.add_function(wrap_pyfunction!(run::run_execute, m)?)?;
    m.add_function(wrap_pyfunction!(run::run_all, m)?)?;
    m.add_function(wrap_pyfunction!(run::run_fits, m)?)?;
    m.add_function(wrap_pyfunction!(run::run_first_fit, m)?)?;
    m.add_function(wrap_pyfunction!(text::prop_bytes, m)?)?;
    m.add_class::<reach::ReachResult>()?;
    m.add_class::<witness::WitnessScanner>()?;
    m.add_class::<Kernel>()?;
    m.add_class::<nc2::Nc2>()?;
    m.add_class::<meter::MeterCore>()?;
    m.add_function(wrap_pyfunction!(nc2::nc2_sum, m)?)?;
    m.add_function(wrap_pyfunction!(nc2::nc2_exp, m)?)?;
    m.add_class::<enumerator::Enumerator>()?;
    m.add_class::<search::Search>()?;
    Ok(())
}
