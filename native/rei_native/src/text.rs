//! NATIVE-CORE 2a: `cosmos.dump` (json.dumps with sorted keys, compact separators, allow_nan=False) written directly from
//! the Python object, and the property bytes of a value against its targets. Both return None for anything that is not a
//! plain value; Python then does the work itself, with its own result or error: whole numbers beyond i64, non-finite
//! numbers, floats exactly between two texts, subclasses, keys that are not text, lone surrogates, deep nesting (this also ends a list that contains itself).

use super::*;
use pyo3::types::PyBytes;

const DEEP: usize = 64;

fn push_int(i: i64, s: &mut String) {
    let mut buf = [0u8; 20];
    let (mut n, mut at) = (i.unsigned_abs(), buf.len());
    loop {
        at -= 1;
        buf[at] = b'0' + (n % 10) as u8;
        n /= 10;
        if n == 0 { break; }
    }
    if i < 0 { s.push('-'); }
    for b in &buf[at..] { s.push(*b as char); }
}

fn push_text(t: &str, s: &mut String) {
    s.push('"');
    if t.bytes().all(|b| (0x20..0x7f).contains(&b) && b != b'"' && b != b'\\') {
        s.push_str(t);
    } else {
        for c in t.chars() {
            match c {
                '"' => s.push_str("\\\""),
                '\\' => s.push_str("\\\\"),
                '\n' => s.push_str("\\n"),
                '\r' => s.push_str("\\r"),
                '\t' => s.push_str("\\t"),
                '\u{08}' => s.push_str("\\b"),
                '\u{0c}' => s.push_str("\\f"),
                ' '..='~' => s.push(c),
                _ => {
                    let mut two = [0u16; 2];
                    for u in c.encode_utf16(&mut two) {
                        s.push_str("\\u");
                        for shift in [12, 8, 4, 0] {
                            s.push(char::from_digit((*u as u32 >> shift) & 15, 16).unwrap());
                        }
                    }
                }
            }
        }
    }
    s.push('"');
}

/// Can `f` lie exactly halfway between its shortest text and the next number of as many digits? Both are then equally short and
/// equally near. Rust rounds up. Python takes the even digit, but not where that reads back as another number, as for 2^-24. So
/// Python writes these. True also for a few numbers very close to such a tie, never false for one. Below 16 digits there are none:
/// two different numbers of 15 digits never belong to the same float.
fn maybe_tie(f: f64, shown: &str) -> bool {
    let mantissa = shown.split('e').next().unwrap();
    let n = mantissa.bytes().filter(u8::is_ascii_digit).skip_while(|b| *b == b'0').count();
    if n < 16 { return false; }
    let exact = format!("{:.*e}", n + 3, f);                    // four digits more than the shortest text
    let digits: Vec<u8> = exact.split('e').next().unwrap().bytes().filter(u8::is_ascii_digit).collect();
    digits[n..] == *b"5000"
}

/// The text of an exact Python str; None for other types and for lone surrogates.
fn text_of<'a>(o: &'a Bound<'_, PyAny>) -> Option<&'a str> {
    if !o.is_exact_instance_of::<PyString>() { return None; }
    o.downcast::<PyString>().ok()?.to_str().ok()
}

/// Appends the JSON text of `o`; None: Python must do it.
fn write(o: &Bound<'_, PyAny>, depth: usize, key: bool, s: &mut String) -> Option<()> {
    if o.is_exact_instance_of::<PyInt>() {
        push_int(o.extract::<i64>().ok()?, s);
    } else if o.is_exact_instance_of::<PyString>() {
        push_text(text_of(o)?, s);
    } else if o.is_exact_instance_of::<PyList>() {
        if depth >= DEEP { return None; }
        s.push('[');
        for (i, x) in o.downcast::<PyList>().ok()?.iter().enumerate() {
            if i > 0 { s.push(','); }
            write(&x, depth + 1, key, s)?;
        }
        s.push(']');
    } else if o.is_exact_instance_of::<PyBool>() {
        s.push_str(if o.extract::<bool>().ok()? { "true" } else { "false" });
    } else if o.is_exact_instance_of::<PyFloat>() {
        let f = o.extract::<f64>().ok()?;
        if !f.is_finite() { return None; }
        let f = if key {
            let r = key_decimal(f)?;
            if r.abs() < 1e15 && r == r.trunc() { push_int(r as i64, s); return Some(()); }
            r
        } else { f };
        let at = s.len();
        py_float_repr(f, s);
        if maybe_tie(f, &s[at..]) { return None; }
    } else if o.is_none() {
        s.push_str("null");
    } else if o.is_exact_instance_of::<PyTuple>() {
        if depth >= DEEP { return None; }
        s.push('[');
        for (i, x) in o.downcast::<PyTuple>().ok()?.iter().enumerate() {
            if i > 0 { s.push(','); }
            write(&x, depth + 1, key, s)?;
        }
        s.push(']');
    } else if o.is_exact_instance_of::<PyDict>() {
        if depth >= DEEP { return None; }
        let mut items: Vec<(String, Bound<'_, PyAny>)> = Vec::new();
        for (k, x) in o.downcast::<PyDict>().ok()?.iter() {
            items.push((text_of(&k)?.to_owned(), x));
        }
        items.sort_by(|a, b| a.0.cmp(&b.0));              // UTF-8 order is code point order, as Python sorts text
        s.push('{');
        for (i, (k, x)) in items.iter().enumerate() {
            if i > 0 { s.push(','); }
            push_text(k, s);
            s.push(':');
            write(x, depth + 1, key, s)?;
        }
        s.push('}');
    } else {
        return None;
    }
    Some(())
}

/// cosmos.dump(x), or None when Python must do it.
pub(crate) fn text(x: &Bound<'_, PyAny>) -> Option<String> {
    let mut s = String::with_capacity(96);
    write(x, 0, false, &mut s)?;
    Some(s)
}

/// A decimal as rei/decimals.py's lookup key rounds it: 9 places, or 10 significant digits from 1 up. None where the dropped digits may be an
/// exact half (Rust and Python can round those differently): Python must do it.
fn key_decimal(f: f64) -> Option<f64> {
    let (short, long, keep) = if f.abs() >= 1.0 { (format!("{:.9e}", f), format!("{:.40e}", f), 10) } else { (format!("{:.9}", f), format!("{:.40}", f), 10) };
    let digits: Vec<u8> = long.split('e').next().unwrap().bytes().filter(u8::is_ascii_digit).collect();
    if digits[keep] == b'5' && digits[keep + 1..].iter().all(|d| *d == b'0') { return None; }
    short.parse().ok()
}

/// rei.decimals.key(x): the JSON text with rounded decimals; None: Python must do it.
#[pyfunction]
pub(crate) fn key_text<'py>(py: Python<'py>, x: &Bound<'py, PyAny>) -> Option<Bound<'py, PyString>> {
    let mut s = String::new();
    write(x, 0, true, &mut s)?;
    Some(PyString::new(py, &s))
}

#[pyfunction]
pub(crate) fn dump_text<'py>(py: Python<'py>, x: &Bound<'py, PyAny>) -> Option<Bound<'py, PyString>> {
    Some(PyString::new(py, &text(x)?))
}

/// A plain value whose native property byte is certainly Python's; None: Python must do it.
fn plain(o: &Bound<'_, PyAny>, depth: usize) -> Option<V> {
    if o.is_exact_instance_of::<PyInt>() {
        let i = o.extract::<i64>().ok()?;
        if i.unsigned_abs() > 1 << 53 { return None; }    // `near` compares exact whole numbers in Python
        return Some(V::Int(i));
    }
    if o.is_exact_instance_of::<PyString>() { return Some(V::Text(text_of(o)?.to_owned())); }
    if o.is_exact_instance_of::<PyBool>() { return Some(V::Bool(o.extract::<bool>().ok()?)); }
    if o.is_exact_instance_of::<PyFloat>() {
        let f = o.extract::<f64>().ok()?;
        return if f.is_finite() { Some(V::Float(f)) } else { None };
    }
    if o.is_none() { return Some(V::Null); }
    if depth >= DEEP { return None; }
    if o.is_exact_instance_of::<PyList>() {
        let l = o.downcast::<PyList>().ok()?;
        let mut xs = Vec::with_capacity(l.len());
        for x in l.iter() { xs.push(plain(&x, depth + 1)?); }
        return Some(V::List(xs));
    }
    if o.is_exact_instance_of::<PyDict>() {
        let mut m = OMap::new();
        for (k, x) in o.downcast::<PyDict>().ok()?.iter() { m.insert(text_of(&k)?.to_owned(), plain(&x, depth + 1)?); }
        return Some(V::Rec(m));
    }
    None
}

/// bytes(value_pool.props_py(v, t) for v, t in zip(vals, targets)), or None when Python must do it.
#[pyfunction]
pub(crate) fn prop_bytes<'py>(py: Python<'py>, vals: &Bound<'py, PyAny>, targets: &Bound<'py, PyAny>) -> Option<Bound<'py, PyBytes>> {
    if !vals.is_exact_instance_of::<PyList>() || !targets.is_exact_instance_of::<PyList>() { return None; }
    let (vs, ts) = (vals.downcast::<PyList>().ok()?, targets.downcast::<PyList>().ok()?);
    let mut out = Vec::with_capacity(vs.len().min(ts.len()));
    for (v, t) in vs.iter().zip(ts.iter()) {
        let v = plain(&v, 0)?;
        let t = if t.is_none() { None } else { Some(plain(&t, 0)?) };
        out.push(pool::props(Some(&v), t.as_ref()));
    }
    Some(PyBytes::new(py, &out))
}
