//! Native bottom-up enumerator: an exact counterpart of `exnihilo.schedule.ResumableEnumerator` (one world, no
//! macros, unit operator costs, prune 'novelty') under PULSAR's accelerated profile (M1 child_outputs: a candidate is
//! evaluated from its children's cached per-input values and charged their cached node visits).
//!
//! Same generation order (unary ops by name; binary ops by name with a split; ternary; higher-order ops by name with
//! pool element functions), same pruning (size > max_size or depth > 9, `redundant`), same evaluation and fuel
//! accounting, same observational-equivalence keys, same level rules, same trial records, same stop rule (target key
//! equal, then a full fit check on the visible cases). Budgets are counts of generated candidates (deterministic).
//! Programs are hash-consed into an arena; Python makes one call per search slice.
use super::*;
use std::collections::HashMap as Map;

const UNDEF_DUMP: &str = "{\"__undefined__\":true}";
const CAUGHT: [&str; 5] = ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError"];

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum AOp {
    Input,
    First(u32),  // index into Enum.first
    Higher(u32), // index into Enum.higher
}

struct ANode {
    op: AOp,
    kids: Vec<u32>,
    size: usize,
    depth: usize,
    render_root: bool,
}

struct FirstOp {
    name: String,
    ins: Vec<K>,
    out: K,
    native: Option<N>,
    py: usize,
}

struct HigherOp {
    name: String,
    fin: K,
    fout: K,
    args: Vec<K>,
    out: K,
    h: HX,      // base (h_map, ...) or REI-best's typed row operators (e_map, e_mapn, e_filter: LANG-STR installs them)
}

/// cached values of a kept program: per input, Some(value) or None (ERRV), and node visits
struct Cache {
    vals: Vec<CV>,
    visits: Vec<i64>,
}

/// A cached value in compact form (SEQ-MEM): the value tree serialized into one byte buffer (tags, zigzag varints for
/// integers, raw f64 bits, UTF-8 text, record entries in insertion order). A V costs 32 bytes per element (plus a heap
/// block per nested list); small integers here cost 1-2 bytes. Decoding gives back the identical V.
enum CV { Err, Enc(Box<[u8]>) }

fn put_uv(out: &mut Vec<u8>, mut x: u64) {
    loop { let b = (x & 0x7f) as u8; x >>= 7; if x == 0 { out.push(b); return; } out.push(b | 0x80); }
}
fn get_uv(b: &[u8], p: &mut usize) -> u64 {
    let (mut x, mut s) = (0u64, 0u32);
    loop { let c = b[*p]; *p += 1; x |= ((c & 0x7f) as u64) << s; if c & 0x80 == 0 { return x; } s += 7; }
}
fn enc_v(v: &V, out: &mut Vec<u8>) {
    match v {
        V::Null => out.push(0),
        V::Bool(false) => out.push(1),
        V::Bool(true) => out.push(2),
        V::Int(i) => { out.push(3); put_uv(out, ((*i << 1) ^ (*i >> 63)) as u64); }
        V::Float(f) => { out.push(4); out.extend_from_slice(&f.to_bits().to_le_bytes()); }
        V::Text(t) => { out.push(5); put_uv(out, t.len() as u64); out.extend_from_slice(t.as_bytes()); }
        V::List(xs) if xs.iter().all(|x| matches!(x, V::Int(_))) => {      // flat integer list: no per-element tags
            out.push(8); put_uv(out, xs.len() as u64);
            for x in xs { if let V::Int(i) = x { put_uv(out, ((*i << 1) ^ (*i >> 63)) as u64); } }
        }
        V::List(xs) => { out.push(6); put_uv(out, xs.len() as u64); for x in xs { enc_v(x, out); } }
        V::Rec(m) => {
            out.push(7); put_uv(out, m.len() as u64);
            for (k, x) in m.iter() { put_uv(out, k.len() as u64); out.extend_from_slice(k.as_bytes()); enc_v(x, out); }
        }
    }
}
fn dec_v(b: &[u8], p: &mut usize) -> V {
    let t = b[*p]; *p += 1;
    match t {
        0 => V::Null, 1 => V::Bool(false), 2 => V::Bool(true),
        3 => { let z = get_uv(b, p); V::Int(((z >> 1) as i64) ^ -((z & 1) as i64)) }
        4 => { let mut a = [0u8; 8]; a.copy_from_slice(&b[*p..*p + 8]); *p += 8; V::Float(f64::from_bits(u64::from_le_bytes(a))) }
        5 => { let n = get_uv(b, p) as usize; let s = std::str::from_utf8(&b[*p..*p + n]).expect("utf8").to_string(); *p += n; V::Text(s) }
        6 => { let n = get_uv(b, p) as usize; let mut xs = Vec::with_capacity(n); for _ in 0..n { xs.push(dec_v(b, p)); } V::List(xs) }
        8 => {
            let n = get_uv(b, p) as usize; let mut xs = Vec::with_capacity(n);
            for _ in 0..n {
                let c = b[*p];
                let z = if c & 0x80 == 0 { *p += 1; c as u64 } else { get_uv(b, p) };   // one-byte fast path
                xs.push(V::Int(((z >> 1) as i64) ^ -((z & 1) as i64)));
            }
            V::List(xs)
        }
        _ => {
            let n = get_uv(b, p) as usize; let mut m = OMap::new();
            for _ in 0..n {
                let k = get_uv(b, p) as usize; let key = std::str::from_utf8(&b[*p..*p + k]).expect("utf8").to_string(); *p += k;
                let x = dec_v(b, p); m.0.push((key, x));
            }
            V::Rec(m)
        }
    }
}

impl CV {
    fn enc(v: Option<V>) -> CV {
        match v { None => CV::Err, Some(v) => { let mut out = Vec::new(); enc_v(&v, &mut out); CV::Enc(out.into_boxed_slice()) } }
    }
    fn get(&self) -> Option<V> {
        match self { CV::Err => None, CV::Enc(b) => { let mut p = 0; Some(dec_v(b, &mut p)) } }
    }
    fn is_err(&self) -> bool { matches!(self, CV::Err) }
    fn bytes(&self) -> usize { match self { CV::Err => 0, CV::Enc(b) => b.len() } }
}

struct Gen {
    lvl: usize,
    phase: u8,
    oi: usize,
    a: usize,
    b: usize,
    i: usize,
    j: usize,
    l: usize,
}

#[pyclass(unsendable)]
pub struct Enumerator {
    kernel: Kernel,
    first: Vec<FirstOp>,
    higher: Vec<HigherOp>,
    unary: Vec<u32>,
    binary: Vec<u32>,
    ternary: Vec<u32>,
    arena: Vec<ANode>,
    cons: Map<(AOp, Vec<u32>), u32>,
    /// PULSAR M1 cache entries by arena id (None = not cached)
    cache: Vec<Option<Cache>>,
    levels: Vec<Vec<(u32, K)>>,
    /// the seen behaviour keys with their levels (Python's `seen[r]` and `level_of[r]`, always updated together)
    level_of: std::collections::HashMap<String, usize, crate::FxBuild>,
    pools: Map<(K, K), Vec<(u32, usize)>>,
    xs: Vec<V>,
    xs_ok: Vec<bool>,
    xs_kind: Vec<K>,
    wk: K,
    max_size: usize,
    #[pyo3(get)]
    generated: u64,
    #[pyo3(get)]
    n: u64,
    #[pyo3(get)]
    done: usize,
    #[pyo3(get)]
    cur: usize,
    gen: Option<Gen>,
    trials: Vec<(u64, u32, bool, bool)>,
    ykey: Option<String>,
    cases: Vec<(V, String)>,
    found: Option<u32>,
    #[pyo3(get)]
    fallback_calls: u64,
    #[pyo3(get)]
    native_calls: u64,
    /// node visits charged over all evaluated candidates and inputs (PULSAR M1 rule; errors charge 0)
    #[pyo3(get)]
    visits_total: u64,
    /// kept programs in cache-insertion order (Python's `_vc` dict order: IDENT, then every kept or relocated program)
    kept_order: Vec<u32>,
    /// search._CappedMini: stop when the executed count reaches `cap` (at _observe: before the candidate is kept)
    cap: Option<u64>,
    capped: bool,
    /// strict-v1 table: a would-be rejection runs the operator's Python strict wrapper (exact side effects and raise)
    strict: bool,
}

fn kname(k: K) -> &'static str {
    match k {
        K::Bool => "bool", K::Number => "number", K::Text => "text", K::List => "list", K::Record => "record",
        K::Null => "null", K::Any => "*",
    }
}

fn accepts(expected: K, actual: K) -> bool {
    expected == K::Any || expected == actual
}

impl Enumerator {
    fn intern(&mut self, op: AOp, kids: Vec<u32>, render_root: bool) -> u32 {
        if let Some(id) = self.cons.get(&(op, kids.clone())) {
            return *id;
        }
        let size = 1 + kids.iter().map(|k| self.arena[*k as usize].size).sum::<usize>();
        let depth = kids.iter().map(|k| self.arena[*k as usize].depth + 1).max().unwrap_or(0);
        let id = self.arena.len() as u32;
        self.arena.push(ANode { op, kids: kids.clone(), size, depth, render_root });
        self.cons.insert((op, kids), id);
        id
    }

    /// Parse a Python program into the arena (pool element functions); unknown operators are rejected.
    fn intern_py(&mut self, p: &Bound<'_, PyAny>, names: &Map<String, AOp>) -> PyResult<u32> {
        let l = p.downcast::<PyList>()?;
        let name: String = l.get_item(0)?.extract()?;
        let mut kids = vec![];
        for i in 1..l.len() {
            kids.push(self.intern_py(&l.get_item(i)?, names)?);
        }
        let op = if name == "input" && kids.is_empty() {
            AOp::Input
        } else {
            *names.get(&name).ok_or_else(|| PyRuntimeError::new_err(format!("unknown operator in pool: {name}")))?
        };
        Ok(self.intern(op, kids, name == "render"))
    }

    fn to_py_prog<'py>(&self, py: Python<'py>, id: u32) -> PyResult<Bound<'py, PyAny>> {
        let n = &self.arena[id as usize];
        let name = match n.op {
            AOp::Input => "input".to_string(),
            AOp::First(i) => self.first[i as usize].name.clone(),
            AOp::Higher(i) => self.higher[i as usize].name.clone(),
        };
        let mut items: Vec<Bound<'py, PyAny>> = vec![PyString::new(py, &name).into_any()];
        for k in &n.kids {
            items.push(self.to_py_prog(py, *k)?);
        }
        Ok(PyList::new(py, items)?.into_any())
    }

    fn level(&self, l: usize) -> &[(u32, K)] {
        self.levels.get(l).map(|v| v.as_slice()).unwrap_or(&[])
    }

    /// Next candidate of the current level in Python's generation order: (op, kids).
    fn next_cand(&mut self) -> Option<(AOp, Vec<u32>)> {
        let g = self.gen.as_mut().unwrap();
        let lvl = g.lvl;
        loop {
            let g = self.gen.as_mut().unwrap();
            match g.phase {
                0 => {
                    if g.oi >= self.unary.len() { g.phase = 1; g.oi = 0; g.a = 0; g.i = 0; g.j = 0; continue; }
                    let op = self.unary[g.oi];
                    let src = self.levels.get(lvl - 1).map(|v| v.len()).unwrap_or(0);
                    if g.i >= src { g.oi += 1; g.i = 0; continue; }
                    let (p, k) = self.levels[lvl - 1][g.i];
                    g.i += 1;
                    if accepts(self.first[op as usize].ins[0], k) { return Some((AOp::First(op), vec![p])); }
                }
                1 => {
                    if g.oi >= self.binary.len() { g.phase = 2; g.oi = 0; g.a = 0; g.b = 0; g.i = 0; g.j = 0; g.l = 0; continue; }
                    let op = self.binary[g.oi];
                    let rest = lvl - 1;
                    if g.a >= rest { g.oi += 1; g.a = 0; g.i = 0; g.j = 0; continue; }
                    let (a, i, j) = (g.a, g.i, g.j);
                    let lp = self.level(a);
                    if i >= lp.len() { let g = self.gen.as_mut().unwrap(); g.a += 1; g.i = 0; g.j = 0; continue; }
                    let (p, k) = lp[i];
                    if !accepts(self.first[op as usize].ins[0], k) { let g = self.gen.as_mut().unwrap(); g.i += 1; g.j = 0; continue; }
                    let lq = self.level(rest - a);
                    if j >= lq.len() { let g = self.gen.as_mut().unwrap(); g.i += 1; g.j = 0; continue; }
                    let (q, k2) = lq[j];
                    self.gen.as_mut().unwrap().j += 1;
                    if accepts(self.first[op as usize].ins[1], k2) { return Some((AOp::First(op), vec![p, q])); }
                }
                2 => {
                    if g.oi >= self.ternary.len() { g.phase = 3; g.oi = 0; g.i = 0; g.j = 0; continue; }
                    let op = self.ternary[g.oi];
                    let rest = lvl - 1;
                    // Python: for a in range(rest): for b in range(rest - a): c = rest - a - b   (so c >= 1)
                    if g.a >= rest { g.oi += 1; g.a = 0; g.b = 0; g.i = 0; g.j = 0; g.l = 0; continue; }
                    if g.b >= rest - g.a { g.a += 1; g.b = 0; g.i = 0; g.j = 0; g.l = 0; continue; }
                    let (a, b, i, j, l) = (g.a, g.b, g.i, g.j, g.l);
                    let c = rest - a - b;
                    let ins = &self.first[op as usize].ins;
                    let lp = self.level(a);
                    if i >= lp.len() { let g = self.gen.as_mut().unwrap(); g.b += 1; g.i = 0; g.j = 0; g.l = 0; continue; }
                    let (p, k) = lp[i];
                    if !accepts(ins[0], k) { let g = self.gen.as_mut().unwrap(); g.i += 1; g.j = 0; g.l = 0; continue; }
                    let lq = self.level(b);
                    if j >= lq.len() { let g = self.gen.as_mut().unwrap(); g.i += 1; g.j = 0; g.l = 0; continue; }
                    let (q, k2) = lq[j];
                    if !accepts(ins[1], k2) { let g = self.gen.as_mut().unwrap(); g.j += 1; g.l = 0; continue; }
                    let lu = self.level(c);
                    if l >= lu.len() { let g = self.gen.as_mut().unwrap(); g.j += 1; g.l = 0; continue; }
                    let (u, k3) = lu[l];
                    self.gen.as_mut().unwrap().l += 1;
                    if accepts(ins[2], k3) { return Some((AOp::First(op), vec![p, q, u])); }
                }
                3 => {
                    if g.oi >= self.higher.len() { return None; }
                    let hop = &self.higher[g.oi];
                    let empty = vec![];
                    let pool = self.pools.get(&(hop.fin, hop.fout)).unwrap_or(&empty);
                    if g.a >= pool.len() { g.oi += 1; g.a = 0; g.i = 0; continue; }
                    let (f, fo) = pool[g.a];
                    if lvl < 1 + fo { g.a += 1; g.i = 0; continue; }
                    let rest = lvl - 1 - fo;
                    let src_len = self.levels.get(rest).map(|v| v.len()).unwrap_or(0);
                    if g.i >= src_len { g.a += 1; g.i = 0; continue; }
                    let (p, k) = self.levels[rest][g.i];
                    let (oi, arg0) = (g.oi, hop.args[0]);
                    g.i += 1;
                    if accepts(arg0, k) { return Some((AOp::Higher(oi as u32), vec![f, p])); }
                }
                _ => return None,
            }
        }
    }

    /// cosmos.infer of a candidate (op over arena children) for input kind k; None if it raises.
    fn infer_id(&self, op: AOp, kids: &[u32], k: K, depth: usize) -> Option<K> {
        if depth > MAX_DEPTH { return None; }
        match op {
            AOp::Input => if kids.is_empty() { Some(k) } else { None },
            AOp::First(i) => {
                let f = &self.first[i as usize];
                if kids.len() != f.ins.len() { return None; }
                for (c, e) in kids.iter().zip(&f.ins) {
                    let n = &self.arena[*c as usize];
                    let a = self.infer_id(n.op, &n.kids, k, depth + 1)?;
                    if !accepts(*e, a) { return None; }
                }
                Some(f.out)
            }
            AOp::Higher(i) => {
                let h = &self.higher[i as usize];
                if kids.len() != h.args.len() + 1 { return None; }
                let fnode = &self.arena[kids[0] as usize];
                let bt = self.infer_id(fnode.op, &fnode.kids, h.fin, depth + 1)?;
                if bt != h.fout && bt != K::Any && h.fout != K::Any { return None; }
                for (c, e) in kids[1..].iter().zip(&h.args) {
                    let n = &self.arena[*c as usize];
                    let a = self.infer_id(n.op, &n.kids, k, depth + 1)?;
                    if !accepts(*e, a) { return None; }
                }
                Some(h.out)
            }
        }
    }

    fn apply_first(&mut self, py: Python<'_>, i: u32, args: &[V]) -> R<V> {
        let f = &self.first[i as usize];
        if self.strict {
            // native only when no strict check would fire; otherwise the Python strict wrapper re-checks (pure checks),
            // records COUNTS/DETAIL and raises exactly
            if strict_ok_first(&f.name, &f.ins, args) {
                if let Some(op) = f.native {
                    if let Some(v) = apply(op, args)? {
                        if !(f.out == K::Number && !is_num(&v)) {
                            self.native_calls += 1;
                            return Ok(v);
                        }
                    }
                }
            }
            self.fallback_calls += 1;
            let idx = f.py;
            return self.kernel.call_py(py, idx, args);
        }
        if let Some(op) = f.native {
            if let Some(v) = apply(op, args)? {
                self.native_calls += 1;
                return Ok(v);
            }
        }
        self.fallback_calls += 1;
        let idx = f.py;
        self.kernel.call_py(py, idx, args)
    }

    /// Full evaluation of an arena node without the cache (function slots of higher-order operators): pulsar._ev, i=None.
    fn ev_full(&mut self, py: Python<'_>, id: u32, v: &V, depth: usize, fuel: &mut i64) -> R<V> {
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        let (op, kids) = { let n = &self.arena[id as usize]; (n.op, n.kids.clone()) };
        match op {
            AOp::Input => Ok(v.clone()),
            AOp::First(i) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids { args.push(self.ev_full(py, *c, v, depth + 1, fuel)?); }
                let out = self.apply_first(py, i, &args)?;
                bounded(&out, 0)?;
                elem_charge(&args, &out, fuel)?;
                Ok(out)
            }
            AOp::Higher(i) => {
                let mut args = vec![];
                for c in &kids[1..] { args.push(self.ev_full(py, *c, v, depth + 1, fuel)?); }
                let h = self.higher[i as usize].h;
                let f = kids[0];
                let out = run_hx(h, &args, fuel, &mut |e: V, fu: &mut i64| self.ev_full(py, f, &e, depth + 1, fu))?;
                bounded(&out, 0)?;
                Ok(out)
            }
        }
    }

    /// pulsar._root for a candidate on input i: (value, dump), with the fuel box; children come from the cache.
    fn eval_root(&mut self, py: Python<'_>, op: AOp, kids: &[u32], i: usize, fuel: &mut i64) -> R<(V, String)> {
        *fuel -= 1;
        if *fuel < 0 { return ve("expanded fuel"); }
        let child = |s: &Self, c: u32, fuel: &mut i64| -> R<V> {
            let ent = s.cache[c as usize].as_ref().expect("child not cached");
            if ent.vals[i].is_err() { return ve("cached error"); }
            *fuel -= ent.visits[i];
            if *fuel < 0 { return ve("expanded fuel"); }
            Ok(ent.vals[i].get().unwrap())
        };
        let out = match op {
            AOp::Input => unreachable!(),
            AOp::First(fi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in kids { args.push(child(self, *c, fuel)?); }
                let out = self.apply_first(py, fi, &args)?;
                if elem_on() {                             // accounting v8: after the root's bound and serialization
                    bounded(&out, 0)?;
                    let d = dump(&out)?;
                    elem_charge(&args, &out, fuel)?;
                    return Ok((out, d));
                }
                out
            }
            AOp::Higher(hi) => {
                let mut args = vec![];
                for c in &kids[1..] { args.push(child(self, *c, fuel)?); }
                let h = self.higher[hi as usize].h;
                let f = kids[0];
                run_hx(h, &args, fuel, &mut |e: V, fu: &mut i64| self.ev_full(py, f, &e, 1, fu))?
            }
        };
        bounded(&out, 0)?;
        let d = dump(&out)?;
        Ok((out, d))
    }

    /// One generated candidate: ResumableEnumerator._step -> Enumerator._try_fast. Returns Err for an uncaught error.
    fn step(&mut self, py: Python<'_>, op: AOp, kids: Vec<u32>, lvl: usize) -> PyResult<()> {
        self.generated += 1;
        let size = 1 + kids.iter().map(|k| self.arena[*k as usize].size).sum::<usize>();
        let depth = kids.iter().map(|k| self.arena[*k as usize].depth + 1).max().unwrap_or(0);
        if size > MAX_NODES || depth > MAX_DEPTH || size > self.max_size { return Ok(()); }
        let redundant = (kids.len() == 2 && kids[0] == kids[1]) || kids.iter().any(|k| self.arena[*k as usize].render_root);
        if redundant { return Ok(()); }
        let k = match self.infer_id(op, &kids, self.wk, 0) { Some(k) => k, None => return Ok(()) };
        // expected output kind per distinct input kind (pulsar.evaluate_dumps)
        let mut expected: Vec<(K, Option<K>)> = Vec::with_capacity(2);
        for i in 0..self.xs_kind.len() {
            let xk = self.xs_kind[i];
            if !expected.iter().any(|(a, _)| *a == xk) { let e = self.infer_id(op, &kids, xk, 0); expected.push((xk, e)); }
        }
        let m = self.xs.len();
        let (mut vals, mut visits, mut dumps) = (Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m));
        let mut undefined = vec![false; m];
        for i in 0..m {
            let exp = if self.xs_ok[i] { expected.iter().find(|(a, _)| *a == self.xs_kind[i]).and_then(|(_, e)| *e) } else { None };
            if exp.is_none() {
                vals.push(None); visits.push(0); dumps.push(UNDEF_DUMP.to_string()); undefined[i] = true; continue;
            }
            let fuel0 = fuel_limit(); let mut fuel = fuel0;
            match self.eval_root(py, op, &kids, i, &mut fuel) {
                Ok((y, d)) => {
                    visits.push(fuel0 - fuel);
                    if kind(&y) != exp.unwrap() { dumps.push(UNDEF_DUMP.to_string()); undefined[i] = true; } else { dumps.push(d); }
                    vals.push(Some(y));
                }
                Err(e) if e.cls == "__ABORT__" => {
                    // unreachable for type-checked candidates without private libraries; never guess
                    return Err(PyRuntimeError::new_err("native enumerator: a runtime type outside the native semantics"));
                }
                Err(e) => {
                    // cosmos.outputs catches by class, subclasses included (strict's TypeRejected is a ValueError)
                    let caught = match &e.py {
                        Some(err) => {
                            use pyo3::exceptions::*;
                            err.is_instance_of::<PyValueError>(py) || err.is_instance_of::<PyTypeError>(py) || err.is_instance_of::<PyKeyError>(py)
                                || err.is_instance_of::<PyOverflowError>(py) || err.is_instance_of::<PyRecursionError>(py)
                        }
                        None => CAUGHT.contains(&e.cls.as_str()),
                    };
                    if !caught {
                        if let Some(err) = e.py { return Err(err); }
                        let builtins = py.import("builtins")?;
                        let cls = builtins.getattr(e.cls.as_str())?;
                        return Err(PyErr::from_value(cls.call1((e.msg,))?));
                    }
                    vals.push(None); visits.push(0); dumps.push(UNDEF_DUMP.to_string()); undefined[i] = true;
                }
            }
        }
        self.n += 1;
        self.visits_total += visits.iter().sum::<i64>() as u64;
        if let Some(c) = self.cap {
            if self.n >= c { self.capped = true; return Ok(()); }   // _CappedMini._observe raises here
        }
        let key = format!("[{}]", dumps.join(","));
        let hit = self.ykey.as_deref() == Some(key.as_str());
        let prev = self.level_of.get(&key).copied();
        let mut kept: Option<u32> = None;
        if let Some(pl) = prev {
            if lvl < pl {
                let id = self.intern(op, kids.clone(), matches!(op, AOp::First(i) if self.first[i as usize].name == "render"));
                self.level_of.insert(key.clone(), lvl);
                self.push_level(lvl, id, k);
                self.set_cache(id, Cache { vals: vals.into_iter().map(CV::enc).collect(), visits });
                self.kept_order.push(id);
                kept = Some(id);
            }
        } else {
            let id = self.intern(op, kids.clone(), matches!(op, AOp::First(i) if self.first[i as usize].name == "render"));
            self.level_of.insert(key, lvl);
            self.push_level(lvl, id, k);
            self.set_cache(id, Cache { vals: vals.into_iter().map(CV::enc).collect(), visits });
            self.kept_order.push(id);
            let ok = !undefined.iter().any(|u| *u);
            let distinct: std::collections::HashSet<&String> = dumps.iter().collect();
            self.trials.push((self.n, id, ok, ok && distinct.len() > 1));
            kept = Some(id);
        }
        if hit {
            let id = kept.unwrap_or_else(|| self.intern(op, kids.clone(), false));
            if self.fits(py, id)? { self.found = Some(id); }
        }
        Ok(())
    }

    fn set_cache(&mut self, id: u32, c: Cache) {
        let i = id as usize;
        if self.cache.len() <= i { self.cache.resize_with(i + 1, || None); }
        self.cache[i] = Some(c);
    }

    fn push_level(&mut self, lvl: usize, id: u32, k: K) {
        while self.levels.len() <= lvl { self.levels.push(vec![]); }
        self.levels[lvl].push((id, k));
    }

    /// schedule.fits: dump(execute(p, x, {})) == dump(y) on every visible case, errors -> False.
    fn fits(&mut self, py: Python<'_>, id: u32) -> PyResult<bool> {
        let p = self.to_py_prog(py, id)?;
        let node = self.kernel.parse(&p).map_err(|e| PyRuntimeError::new_err(e.msg));
        let node: R<Node> = match node { Ok(n) => Ok(n), Err(_) => return Ok(false) };
        for (x, y) in self.cases.clone() {
            match self.kernel.execute(py, &p, &node, &Ok(x)) {
                Ok(v) => match dump(&v) { Ok(d) if d == y => {}, _ => return Ok(false) },
                Err(_) => return Ok(false),
            }
        }
        Ok(true)
    }
}

#[pymethods]
impl Enumerator {
    /// ops/higher: cosmos.OPS / cosmos.HIGHER; train: the world's training inputs; pools: search._POOLS[key]
    /// ({(fin, fout): [(program, level), ...]}); max_size as Enumerator.
    #[new]
    #[pyo3(signature = (ops, higher, train, pools, max_size=48, python_only=None, strict=false))]
    fn new(ops: &Bound<'_, PyDict>, higher: &Bound<'_, PyDict>, train: &Bound<'_, PyList>, pools: &Bound<'_, PyDict>, max_size: usize, python_only: Option<Vec<String>>, strict: bool) -> PyResult<Self> {
        if strict && higher.len() > 0 {
            return Err(PyRuntimeError::new_err("strict enumeration is supported without higher-order operators only"));
        }
        let kernel = Kernel::new(ops, higher, false, python_only, false)?;
        let mut first = vec![];
        let mut names: Vec<String> = ops.keys().iter().map(|k| k.extract::<String>().unwrap()).collect();
        names.sort();
        let mut amap: Map<String, AOp> = Map::new();
        for name in &names {
            let s = &kernel.ops[name];
            amap.insert(name.clone(), AOp::First(first.len() as u32));
            first.push(FirstOp { name: name.clone(), ins: s.ins.clone(), out: s.out, native: s.native, py: s.py });
        }
        let mut hnames: Vec<String> = higher.keys().iter().map(|k| k.extract::<String>().unwrap()).collect();
        hnames.sort();
        let mut hops = vec![];
        for name in &hnames {
            let s = &kernel.higher[name];
            amap.insert(name.clone(), AOp::Higher(hops.len() as u32));
            hops.push(HigherOp { name: name.clone(), fin: s.fin, fout: s.fout, args: s.args.clone(), out: s.out, h: s.hx.ok_or_else(|| PyRuntimeError::new_err(format!("the forward enumerator has no native {name}")))? });
        }
        let by_arity = |n: usize| first.iter().enumerate().filter(|(_, f)| f.ins.len() == n).map(|(i, _)| i as u32).collect::<Vec<_>>();
        let (unary, binary, ternary) = (by_arity(1), by_arity(2), by_arity(3));
        let mut xs = vec![]; let mut xs_ok = vec![]; let mut xs_kind = vec![];
        for x in train.iter() {
            match from_py(&x) {
                Ok(v) => { let ok = bounded(&v, 0).is_ok(); xs_kind.push(kind(&v)); xs_ok.push(ok); xs.push(v); }
                Err(_) => { xs_ok.push(false); xs_kind.push(K::Null); xs.push(V::Null); }
            }
        }
        let wk = xs_kind[0];
        let mut e = Enumerator {
            kernel, first, higher: hops, unary, binary, ternary, arena: vec![], cons: Map::new(), cache: vec![],
            levels: vec![], level_of: Default::default(), pools: Map::new(), xs, xs_ok, xs_kind, wk,
            max_size, generated: 0, n: 0, done: 0, cur: 1, gen: None, trials: vec![], ykey: None, cases: vec![],
            found: None, fallback_calls: 0, native_calls: 0, visits_total: 0, kept_order: vec![], cap: None, capped: false, strict,
        };
        let ident = e.intern(AOp::Input, vec![], false);
        e.push_level(0, ident, wk);
        let m = e.xs.len();
        let c0 = Cache { vals: e.xs.iter().map(|v| CV::enc(Some(v.clone()))).collect(), visits: vec![1; m] };
        e.set_cache(ident, c0);
        e.kept_order.push(ident);
        // seen[r] = {dump(outputs(IDENT, train))}
        let mut ds = vec![];
        for i in 0..m {
            ds.push(if e.xs_ok[i] { dump(&e.xs[i]).unwrap_or_else(|_| UNDEF_DUMP.to_string()) } else { UNDEF_DUMP.to_string() });
        }
        let key0 = format!("[{}]", ds.join(","));
        e.level_of.insert(key0, 0);
        for (key, items) in pools.iter() {
            let key = key.downcast::<PyTuple>()?;
            let (fin, fout) = (kind_of(&key.get_item(0)?.extract::<String>()?), kind_of(&key.get_item(1)?.extract::<String>()?));
            let mut v = vec![];
            for it in items.downcast::<PyList>()?.iter() {
                let it = it.downcast::<PyTuple>()?;
                let id = e.intern_py(&it.get_item(0)?, &amap)?;
                v.push((id, it.get_item(1)?.extract::<usize>()?));
            }
            e.pools.insert((fin, fout), v);
        }
        Ok(e)
    }

    /// ResumableEnumerator.arm: ykey = dump(outputs on the distinct visible inputs), cases = [(input, dump(output))].
    fn arm(&mut self, ykey: String, cases: &Bound<'_, PyList>) -> PyResult<()> {
        self.ykey = Some(ykey);
        self.cases = vec![];
        for c in cases.iter() {
            let c = c.downcast::<PyTuple>()?;
            let x = from_py(&c.get_item(0)?).map_err(|e| PyRuntimeError::new_err(e.msg))?;
            self.cases.push((x, c.get_item(1)?.extract::<String>()?));
        }
        Ok(())
    }

    /// ResumableEnumerator.slice(cands=...): continue for `cands` generated candidates; returns the found program or None.
    #[pyo3(signature = (cands, max_level=12))]
    fn slice<'py>(&mut self, py: Python<'py>, cands: u64, max_level: usize) -> PyResult<Option<Bound<'py, PyAny>>> {
        if let Some(id) = self.found { return Ok(Some(self.to_py_prog(py, id)?)); }
        let g0 = self.generated;
        'outer: while self.cur <= max_level {
            if self.gen.is_none() {
                self.gen = Some(Gen { lvl: self.cur, phase: 0, oi: 0, a: 0, b: 0, i: 0, j: 0, l: 0 });
            }
            loop {
                if self.generated - g0 >= cands { break 'outer; }
                match self.next_cand() {
                    None => break,
                    Some((op, kids)) => {
                        let lvl = self.cur;
                        self.step(py, op, kids, lvl)?;
                        if let Some(id) = self.found { return Ok(Some(self.to_py_prog(py, id)?)); }
                    }
                }
            }
            self.done = self.cur;
            self.cur += 1;
            self.gen = None;
        }
        Ok(None)
    }

    /// Kept trial programs in order (the Python enumerator's `trials[*]['program']`).
    fn trial_programs<'py>(&self, py: Python<'py>) -> PyResult<Vec<Bound<'py, PyAny>>> {
        self.trials.iter().map(|t| self.to_py_prog(py, t.1)).collect()
    }

    /// [(trial number, ok, novel)] in order.
    fn trial_flags(&self) -> Vec<(u64, bool, bool)> {
        self.trials.iter().map(|t| (t.0, t.2, t.3)).collect()
    }

    fn level_sizes(&self) -> Vec<usize> {
        self.levels.iter().map(|l| l.len()).collect()
    }

    fn arena_size(&self) -> usize {
        self.arena.len()
    }

    fn kinds(&self) -> Vec<&'static str> {
        self.levels.iter().flat_map(|l| l.iter().map(|(_, k)| kname(*k))).collect()
    }

    /// Enumerator.run semantics: (re)start generation at level `lvl` (a resumed run re-traverses that level).
    fn begin_level(&mut self, lvl: usize) {
        self.cur = lvl;
        self.gen = None;
    }

    /// Run up to `n` candidates of the current level (Enumerator.run's inner batch). Returns True when the level's
    /// generator is exhausted within the batch (the level is complete), False when the batch ran `n` candidates.
    fn batch(&mut self, py: Python<'_>, n: u64) -> PyResult<bool> {
        if self.gen.is_none() {
            self.gen = Some(Gen { lvl: self.cur, phase: 0, oi: 0, a: 0, b: 0, i: 0, j: 0, l: 0 });
        }
        for _ in 0..n {
            match self.next_cand() {
                None => { self.gen = None; return Ok(true); }
                Some((op, kids)) => { let lvl = self.cur; self.step(py, op, kids, lvl)?; }
            }
        }
        Ok(false)
    }

    /// Accounting v7: `batch(n)` with work mode's per-candidate charges made here, exactly as the work-mode `_try`
    /// wrapper makes them for Enumerator.run (defer > 0: no per-charge checks): 'generated'; for an executed candidate
    /// its node visits (pulsar.evaluate), 'executed' and the executions reset (nested executes are visits only); then
    /// the candidate-boundary allowance check. The meter's counters live in a mirror, written back around every Python
    /// call (operators run through their Python functions, e.g. learned entries charging nested executes) and at the
    /// end. Returns (level exhausted, stop label or None): 'candidate' when the allowance was crossed by the last
    /// candidate run.
    #[pyo3(signature = (n, meter))]
    fn batch_metered(&mut self, py: Python<'_>, n: u64, meter: crate::search::MeterArg<'_>) -> PyResult<(bool, Option<String>)> {
        use crate::search::{Mirror, C_EXE, C_VIS, CAND, stop_label};
        let m = Mirror::from_arg(py, meter)?;
        *self.kernel.scan_mirror.lock().unwrap() = Some(m);
        if self.gen.is_none() {
            self.gen = Some(Gen { lvl: self.cur, phase: 0, oi: 0, a: 0, b: 0, i: 0, j: 0, l: 0 });
        }
        let mut res: PyResult<(bool, Option<String>)> = Ok((false, None));
        for _ in 0..n {
            match self.next_cand() {
                None => { self.gen = None; res = Ok((true, None)); break; }
                Some((op, kids)) => {
                    let (n0, v0) = (self.n, self.visits_total);
                    let ex0 = { let mut g = self.kernel.scan_mirror.lock().unwrap(); let mm = g.as_mut().unwrap(); let _ = mm.charge(0, 1); mm.c[C_EXE] };
                    let lvl = self.cur;
                    if let Err(e) = self.step(py, op, kids, lvl) { res = Err(e); break; }
                    let stop = {
                        let mut g = self.kernel.scan_mirror.lock().unwrap();
                        let mm = g.as_mut().unwrap();
                        if self.n > n0 {
                            let _ = mm.charge(C_VIS, (self.visits_total - v0) as i64);
                            let _ = mm.charge(1, 1);
                            mm.c[C_EXE] = ex0;
                        }
                        mm.candidate().is_err()
                    };
                    if stop { res = Ok((false, Some(stop_label(CAND)))); break; }
                }
            }
        }
        let m = self.kernel.scan_mirror.lock().unwrap().take();
        if let Some(m) = m { m.store(py)?; }
        res
    }

    /// O(1) size probe for per-solve records (recorded only): (kept programs, arena nodes, table bytes; capacity-based,
    /// excluding the heap payloads of cached values).
    fn mem_brief(&self) -> (usize, usize, usize) {
        use std::mem::size_of;
        let m = self.xs.len();
        let bytes = self.arena.capacity() * size_of::<ANode>() + self.cache.capacity() * size_of::<Option<Cache>>()
            + self.kept_order.len() * m * (size_of::<Option<V>>() + 8) + self.level_of.capacity() * 40
            + self.trials.capacity() * size_of::<(u64, u32, bool, bool)>() + self.kept_order.capacity() * 4;
        (self.kept_order.len(), self.arena.len(), bytes)
    }

    /// Memory of the value cache (SEQ-MEM): (kept entries, cached values, deep heap bytes of the cached values incl. the
    /// per-entry value vectors, size_of::<V>()). Capacity-based, like mem_brief.
    fn cache_bytes(&self) -> (usize, usize, usize, usize) {
        let (mut n, mut b) = (0usize, 0usize);
        for id in &self.kept_order {
            if let Some(c) = self.cache[*id as usize].as_ref() {
                b += c.vals.capacity() * std::mem::size_of::<CV>() + c.visits.capacity() * 8;
                for v in c.vals.iter() { if !v.is_err() { n += 1; b += v.bytes(); } }
            }
        }
        (self.kept_order.len(), n, b, std::mem::size_of::<V>())
    }

    /// Kept programs with their cached per-input values (None for an error) and visits, in Python `_vc` order.
    fn cached_entries<'py>(&self, py: Python<'py>) -> PyResult<Vec<(Bound<'py, PyAny>, Vec<Option<Bound<'py, PyAny>>>, Vec<i64>)>> {
        let mut out = Vec::with_capacity(self.kept_order.len());
        for id in &self.kept_order {
            let c = self.cache[*id as usize].as_ref().expect("kept program not cached");
            let vals = c.vals.iter().map(|v| v.get().as_ref().map(|x| to_py(py, x)).transpose()).collect::<PyResult<Vec<_>>>()?;
            out.push((self.to_py_prog(py, *id)?, vals, c.visits.clone()));
        }
        Ok(out)
    }

    /// exnihilo.backward.build_table(e) for this enumerator, built from the cache without materializing it in Python:
    /// (tab items in dict order, nums, lists). Exactly the Python build over `_vc`: entries in kept order; an entry with
    /// a raised value (ERRV) or a truthy '__undefined__' record value is skipped, and so is one whose values do not
    /// serialize; key = dump(values); a later entry replaces the key's program only if strictly smaller (cosmos.size =
    /// node count); nums / lists hold json.loads(key) (records with sorted keys) with the key's final program.
    fn backward_table<'py>(&self, py: Python<'py>) -> PyResult<(Vec<(String, Bound<'py, PyAny>)>, Vec<(Bound<'py, PyAny>, Bound<'py, PyAny>)>, Vec<(Bound<'py, PyAny>, Bound<'py, PyAny>)>)> {
        fn truthy(v: &V) -> bool {
            match v { V::Null => false, V::Bool(b) => *b, V::Int(i) => *i != 0, V::Float(f) => *f != 0.0,
                      V::Text(t) => !t.is_empty(), V::List(x) => !x.is_empty(), V::Rec(m) => !m.is_empty() }
        }
        fn loaded(v: &V) -> V {                       // json.loads(dump(v)): dump sorts record keys
            match v {
                V::List(x) => V::List(x.iter().map(loaded).collect()),
                V::Rec(m) => { let mut o = OMap::new(); for (k, x) in m.sorted() { o.insert(k.clone(), loaded(x)); } V::Rec(o) }
                other => other.clone(),
            }
        }
        let mut index: Map<String, usize> = Map::new();
        let mut tab: Vec<(String, u32, Vec<V>)> = Vec::new();   // key, program id, values (of the first entry)
        for id in &self.kept_order {
            let c = self.cache[*id as usize].as_ref().expect("kept program not cached");
            let mut vals = Vec::with_capacity(c.vals.len());
            let mut skip = false;
            for v in &c.vals {
                match v.get() {
                    None => { skip = true; break; }
                    Some(x) => {
                        if let V::Rec(m) = &x { if m.get("__undefined__").map_or(false, truthy) { skip = true; break; } }
                        vals.push(x);
                    }
                }
            }
            if skip { continue; }
            let lv = V::List(vals);
            let k = match dump(&lv) { Ok(k) => k, Err(_) => continue };
            let vals = match lv { V::List(v) => v, _ => unreachable!() };
            match index.get(&k) {
                Some(&i) => { if self.arena[*id as usize].size < self.arena[tab[i].1 as usize].size { tab[i].1 = *id; } }
                None => { index.insert(k.clone(), tab.len()); tab.push((k, *id, vals)); }
            }
        }
        let (mut items, mut nums, mut lists) = (Vec::with_capacity(tab.len()), vec![], vec![]);
        for (k, id, vals) in tab {
            let q = self.to_py_prog(py, id)?;
            if vals.iter().all(is_num) {
                nums.push((to_py(py, &V::List(vals))?, q.clone()));
            } else if vals.iter().all(|x| matches!(x, V::List(_))) {
                lists.push((to_py(py, &loaded(&V::List(vals)))?, q.clone()));
            }
            items.push((k, q));
        }
        Ok((items, nums, lists))
    }

    /// Programs of the kept trials from index `k` on.
    fn trials_since<'py>(&self, py: Python<'py>, k: usize) -> PyResult<Vec<Bound<'py, PyAny>>> {
        self.trials.iter().skip(k).map(|t| self.to_py_prog(py, t.1)).collect()
    }

    /// make_pools_count's mini enumeration: Enumerator.run(1e9, max_level) stopped by _CappedMini when the executed
    /// count reaches `cap`. Returns the kept programs with their level and kind, in level order.
    fn run_capped<'py>(&mut self, py: Python<'py>, cap: u64, max_level: usize) -> PyResult<Vec<(Bound<'py, PyAny>, usize, &'static str)>> {
        self.cap = Some(cap);
        'outer: for lvl in 1..=max_level {
            self.cur = lvl; self.gen = None;
            self.gen = Some(Gen { lvl, phase: 0, oi: 0, a: 0, b: 0, i: 0, j: 0, l: 0 });
            loop {
                match self.next_cand() {
                    None => break,
                    Some((op, kids)) => { self.step(py, op, kids, lvl)?; if self.capped { break 'outer; } }
                }
            }
        }
        let mut out = vec![];
        for (lvl, items) in self.levels.iter().enumerate() {
            for (id, k) in items { out.push((self.to_py_prog(py, *id)?, lvl, kname(*k))); }
        }
        Ok(out)
    }
}
