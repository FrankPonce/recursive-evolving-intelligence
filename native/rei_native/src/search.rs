//! Native REI-best search (NATIVE-2): an exact counterpart of the engine's resumable enumerator family under PULSAR's
//! accelerated profile (M1 child outputs, M2 structural cache), as REI-best uses it:
//!
//!   schedule.ResumableEnumerator            base generation (search.Enumerator._gen), slices, stop rule
//!   guidance.ContextualEnumerator           contextual costs adj(op, slot, child root) with tiers
//!   construction.FactorialEnumerator        + Stitch-style abstractions (arity 0..2, cost one level)
//!   construction.CompleteEnumerator         + calls whose last argument is the bare input (list-typed last slot)
//!   traces.TracingEnumerator                + fit-mask traces
//!   typed.TypedEnumerator                   + observed fine kinds and construction pruning (S2 v1/v2)
//!   complete.CompleteTypedEnumerator        + the argument partitions with a level-0 last argument
//!
//! with macros (one-hole bodies, priced), operator costs, strict-v1 (first-order and higher-order wrappers, with the
//! wrappers' rejection counts), the 17 higher-order operators of REI's REI-best context, and Python operators
//! (learned abstractions, peers' operators) called through their own functions.
//!
//! Python object identity matters in the reference: a child is evaluated from the cache only if it IS a kept object
//! (`cache.get(id(child))`), and fine kinds are looked up by id. The search therefore keeps an object graph: kept
//! programs, the input, abstraction bodies and the fresh nodes inside kept macro results are objects; candidates built
//! by macros, abstractions or the complete rule carry fresh nodes that are evaluated in full, as in Python. A hash-consed
//! arena gives structure (size, depth, redundancy, type, serialization).
//!
//! Work accounting (rei/work.py, accounting v6) is mirrored exactly: the counters are loaded from the meter at each
//! call, every charge of the reference (_try: generated, executed; pulsar.evaluate: visits_logical, visits_actual) is
//! made at the same point with the same allowance check (integer work units), and the counters are written back
//! before any Python call (operators, fit checks) and when the call returns.
use super::*;
use std::collections::HashMap as Map;
use std::rc::Rc;
use std::time::Instant;

#[path = "search_batch.rs"]
mod batch;

const UNDEF_DUMP: &str = "{\"__undefined__\":true}";
const CAUGHT: [&str; 5] = ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError"];
/// the stop label of v7's candidate-boundary check (an index past the counters)
pub(crate) const CAND: usize = 7;
pub(crate) fn stop_label(k: usize) -> String { if k == CAND { "candidate".to_string() } else { BUDGET[k].to_string() } }
pub(crate) const BUDGET: [&str; 7] = ["generated", "executed", "visits_logical", "executions", "witness_ops", "structural", "retrieval"];
const C_GEN: usize = 0;
const C_EXD: usize = 1;
pub(crate) const C_VIS: usize = 2;
pub(crate) const C_EXE: usize = 3;
pub(crate) const C_STRUCT: usize = 5;
pub(crate) const C_WIT: usize = 4;
const MASK_CAP: usize = 64;

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
enum AOp {
    Input,
    First(u32),
    Higher(u32),
    Unknown(u32),
}

/// An arena node (MEM-NATIVE-1 phase 5: fixed size, children in the arena's shared pool).
#[derive(Clone, Copy)]
struct ANode {
    op: AOp,
    /// children: kp[ks .. ks + nk]
    ks: u32,
    size: u32,
    depth: u32,
    nk: u16,
    /// cosmos.redundant(subtree) (SELF_RELATE off): a node with two structurally equal children, or render below the root
    red: bool,
}

impl ANode {
    fn size(&self) -> usize { self.size as usize }
    fn depth(&self) -> usize { self.depth as usize }
}

/// Open-addressing set of u32 ids (linear probing, load at most 1/2). Hash and equality come from the caller, so the
/// table holds no copy of the keys; equality is always checked in full, so hash collisions never merge entries.
#[derive(Default)]
struct IdTab { slots: Vec<u32>, n: usize }

impl IdTab {
    const EMPTY: u32 = u32::MAX;
    fn find(&self, h: u64, mut eq: impl FnMut(u32) -> bool) -> Option<u32> {
        if self.slots.is_empty() { return None; }
        let mask = self.slots.len() - 1;
        let mut i = (h as usize) & mask;
        loop {
            let id = self.slots[i];
            if id == Self::EMPTY { return None; }
            if eq(id) { return Some(id); }
            i = (i + 1) & mask;
        }
    }
    /// insert an id known to be absent; `rehash` gives the hash of an id already present (for growth)
    fn insert(&mut self, h: u64, id: u32, rehash: impl Fn(u32) -> u64) {
        if (self.n + 1) * 2 > self.slots.len() {
            let cap = (self.slots.len() * 2).max(16);
            let old = std::mem::replace(&mut self.slots, vec![Self::EMPTY; cap]);
            for x in old { if x != Self::EMPTY { Self::put(&mut self.slots, rehash(x), x); } }
        }
        Self::put(&mut self.slots, h, id);
        self.n += 1;
    }
    fn put(slots: &mut [u32], h: u64, id: u32) {
        let mask = slots.len() - 1;
        let mut i = (h as usize) & mask;
        while slots[i] != Self::EMPTY { i = (i + 1) & mask; }
        slots[i] = id;
    }
    fn heap(&self) -> usize { self.slots.capacity() * 4 }
}

fn mix(h: u64, x: u64) -> u64 { (h.rotate_left(5) ^ x).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95) }

/// final avalanche (the table uses the low bits)
fn fin(h: u64) -> u64 { let h = (h ^ (h >> 33)).wrapping_mul(0xff51_afd7_ed55_8ccd); h ^ (h >> 33) }

fn op_bits(op: AOp) -> u64 {
    match op { AOp::Input => 0, AOp::First(i) => (1 << 32) | i as u64, AOp::Higher(i) => (2 << 32) | i as u64, AOp::Unknown(i) => (3 << 32) | i as u64 }
}

/// The hash-consed program arena: nodes, one child pool, and an interning table of node ids keyed by (op, children).
#[derive(Default)]
struct Arena { nodes: Vec<ANode>, kp: Vec<u32>, tab: IdTab }

impl std::ops::Index<usize> for Arena {
    type Output = ANode;
    fn index(&self, i: usize) -> &ANode { &self.nodes[i] }
}

impl Arena {
    fn len(&self) -> usize { self.nodes.len() }
    fn kids(&self, a: u32) -> &[u32] { let n = &self.nodes[a as usize]; &self.kp[n.ks as usize..n.ks as usize + n.nk as usize] }
    fn hash(op: AOp, kids: &[u32]) -> u64 { fin(kids.iter().fold(mix(0x9e37_79b9_7f4a_7c15, op_bits(op)), |h, k| mix(h, *k as u64))) }
    fn find(&self, op: AOp, kids: &[u32]) -> Option<u32> {
        let (nodes, kp) = (&self.nodes, &self.kp);
        self.tab.find(Self::hash(op, kids), |id| {
            let n = &nodes[id as usize];
            n.op == op && &kp[n.ks as usize..n.ks as usize + n.nk as usize] == kids
        })
    }
    fn push(&mut self, op: AOp, kids: &[u32], size: usize, depth: usize, red: bool) -> u32 {
        let id = self.nodes.len() as u32;
        let ks = u32::try_from(self.kp.len()).expect("arena child pool overflow");
        self.kp.extend_from_slice(kids);
        self.nodes.push(ANode {
            op, ks, size: u32::try_from(size).expect("program size overflow"), depth: u32::try_from(depth).expect("program depth overflow"),
            nk: u16::try_from(kids.len()).expect("arity overflow"), red,
        });
        let (nodes, kp) = (&self.nodes, &self.kp);
        self.tab.insert(Self::hash(op, kids), id, |x| { let n = &nodes[x as usize]; Self::hash(n.op, &kp[n.ks as usize..n.ks as usize + n.nk as usize]) });
        id
    }
    fn heap(&self) -> usize { self.nodes.capacity() * std::mem::size_of::<ANode>() + self.kp.capacity() * 4 }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum CRef {
    /// a Python object of the reference: kept program, input, abstraction body (or a node inside one)
    O(u32),
    /// a fresh node of the current candidate (macro / abstraction / complete rule)
    T(u32),
    /// a structure without identity (element-function bodies of higher-order operators)
    A(u32),
}

struct Tmp {
    op: AOp,
    kids: Vec<CRef>,
    size: usize,
    depth: usize,
    red: bool,
}

/// Cached per-input results of the kept programs, `m` slots per entry (m = number of inputs), pooled (MEM-NATIVE-1
/// phase 5): raw values (None = the evaluation raised: pulsar's ERRV) and visits, or, `Packed` (compact mode),
/// value-store ids (ERR_ID = raised) and u16 visits (visits <= fuel_limit() <= 65535).
enum Caches {
    Full { vals: Vec<Option<V>>, visits: Vec<i64> },
    Packed { ids: Vec<u32>, visits: Vec<u16> },
}

/// One cache entry.
#[derive(Clone, Copy)]
enum CView<'a> { Full(&'a [Option<V>], &'a [i64]), Packed(&'a [u32], &'a [u16]) }

impl CView<'_> {
    fn visit(&self, i: usize) -> i64 { match self { CView::Full(_, v) => v[i], CView::Packed(_, v) => v[i] as i64 } }
    fn len(&self) -> usize { match self { CView::Full(_, v) => v.len(), CView::Packed(_, v) => v.len() } }
    fn values(&self, vs: &VStore) -> Vec<Option<V>> {
        match self { CView::Full(vals, _) => vals.to_vec(), CView::Packed(ids, _) => ids.iter().map(|i| if *i == ERR_ID { None } else { Some(vs.value(*i)) }).collect() }
    }
    fn visits_vec(&self) -> Vec<i64> { (0..self.len()).map(|i| self.visit(i)).collect() }
}

impl Caches {
    fn view(&self, e: u32, m: usize) -> CView<'_> {
        let r = e as usize * m..e as usize * m + m;
        match self { Caches::Full { vals, visits } => CView::Full(&vals[r.clone()], &visits[r]), Caches::Packed { ids, visits } => CView::Packed(&ids[r.clone()], &visits[r]) }
    }
    fn heap(&self) -> (usize, usize, usize) {
        match self {
            Caches::Full { vals, visits } => (vals.capacity() * std::mem::size_of::<Option<V>>(), vals.iter().map(|v| v.as_ref().map(v_heap).unwrap_or(0)).sum(), visits.capacity() * 8),
            Caches::Packed { ids, visits } => (ids.capacity() * 4, 0, visits.capacity() * 2),
        }
    }
}

/// The behaviour keys seen, each stored once with its level (the reference's `seen` dict). Compact keys are canonical id
/// tuples of length m in one pool, found through an id table (full comparison, so collisions never merge keys).
enum Keys {
    S { map: Map<Rc<str>, u32>, keys: Vec<Rc<str>>, lvl: Vec<i64> },
    I { m: usize, pool: Vec<u32>, lvl: Vec<i64>, tab: IdTab },
}

impl Keys {
    fn ihash(k: &[u32]) -> u64 { fin(k.iter().fold(0x2545_f491_4f6c_dd1d, |h, x| mix(h, *x as u64))) }
    fn find(&self, k: &BKey) -> Option<u32> {
        match (self, k) {
            (Keys::S { map, .. }, BKey::S(s)) => map.get(s).copied(),
            (Keys::I { m, pool, tab, .. }, BKey::I(ids)) => {
                if ids.len() != *m { return None; }
                tab.find(Self::ihash(ids), |e| &pool[e as usize * m..e as usize * m + m] == &ids[..])
            }
            _ => unreachable!("behaviour key of the other mode"),
        }
    }
    fn lvl(&self, e: u32) -> i64 { match self { Keys::S { lvl, .. } | Keys::I { lvl, .. } => lvl[e as usize] } }
    fn set_lvl(&mut self, e: u32, l: i64) { match self { Keys::S { lvl, .. } | Keys::I { lvl, .. } => lvl[e as usize] = l } }
    /// add a key known to be absent
    fn add(&mut self, k: &BKey, l: i64) -> u32 {
        match (self, k) {
            (Keys::S { map, keys, lvl }, BKey::S(s)) => { let e = keys.len() as u32; keys.push(s.clone()); map.insert(s.clone(), e); lvl.push(l); e }
            (Keys::I { m, pool, lvl, tab }, BKey::I(ids)) => {
                assert_eq!(ids.len(), *m, "behaviour key length");
                let e = lvl.len() as u32;
                pool.extend_from_slice(ids); lvl.push(l);
                let (mm, pl) = (*m, &*pool);
                tab.insert(Self::ihash(ids), e, |x| Self::ihash(&pl[x as usize * mm..x as usize * mm + mm]));
                e
            }
            _ => unreachable!("behaviour key of the other mode"),
        }
    }
    fn get(&self, e: u32) -> BKey {
        match self { Keys::S { keys, .. } => BKey::S(keys[e as usize].clone()), Keys::I { m, pool, .. } => BKey::I(Rc::from(&pool[e as usize * m..e as usize * m + m])) }
    }
    fn len(&self) -> usize { match self { Keys::S { lvl, .. } | Keys::I { lvl, .. } => lvl.len() } }
    fn heap(&self) -> usize {
        match self {
            Keys::S { map, keys, lvl } => table_bytes(map.capacity(), 24) + keys.capacity() * 16 + keys.iter().map(|k| k.len() + 16).sum::<usize>() + lvl.capacity() * 8,
            Keys::I { pool, lvl, tab, .. } => pool.capacity() * 4 + lvl.capacity() * 8 + tab.heap(),
        }
    }
}

/// A behaviour key: the reference's serialized key (Full mode) or the tuple of canonical value ids (compact mode; equal
/// exactly when the serialized keys are equal).
#[derive(Clone, PartialEq, Eq, Hash)]
enum BKey { S(Rc<str>), I(Rc<[u32]>) }

/// A persistent object (MEM-NATIVE-1 phase 5: fixed size; children in the object child pool, cache and key by index).
struct Obj {
    node: u32,
    /// children: okp[ks .. ks + nk]
    ks: u32,
    nk: u16,
    /// cache entry (NONE = not cached)
    cache: u32,
    /// fine kind id (typed); 0 = none
    fk: u32,
    /// behaviour key entry of a trial program (NONE = none)
    key: u32,
}

const NONE: u32 = u32::MAX;

struct FOp {
    name: String,
    ins: Vec<K>,
    out: K,
    native: Option<N>,
    py: PyObject,
    strict: bool,
    /// typed: in NUMERIC_LIST_OPS (of the S2 version in force)
    nl: bool,
    cost: i64,
    render: bool,
    /// a learned abstraction installed by Rei._named (`lambda x: execute(body, x, plib)`), emulated natively
    named: Option<Rc<Named>>,
    /// rei.native_exec's kernel for the current tables runs this operator natively (not python_only, native code exists)
    knative: bool,
}

/// A named library entry: its body and the private library its dependencies resolve from (cosmos `lib`).
struct Named {
    body: u32,
    /// size() of the body passes (node count, depth, arity)
    size_ok: bool,
    lib: Map<String, (u32, K, K)>,
}

struct HOp {
    name: String,
    fin: K,
    fout: K,
    args: Vec<K>,
    out: K,
    hx: HX,
    strict: bool,
    row: bool,
    cost: i64,
}

enum Tpl {
    Ident,
    Hole(usize),
    Node(AOp, Vec<Tpl>),
    /// substitute(): a higher-order node keeps its function body object; data arguments are substituted
    HNode(AOp, u32, Vec<Tpl>),
}

struct Macro {
    kind: K,
    cost: i64,
    tpl: Rc<Tpl>,
}

struct Abstr {
    arity: usize,
    tpl: Rc<Tpl>,
    obj: Option<u32>,
}

struct Cand {
    op: AOp,
    kids: Vec<CRef>,
    same: Option<u32>,
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Ph { U, M, B, T, H, X, CF, CT, Done }

#[derive(Clone)]
struct Gen {
    lvl: i64,
    ph: Ph,
    oi: usize,
    a: i64,
    b: i64,
    i: usize,
    j: usize,
    l: usize,
    t: usize,
}

impl Gen {
    fn new(lvl: i64) -> Self { Gen { lvl, ph: Ph::U, oi: 0, a: 0, b: 0, i: 0, j: 0, l: 0, t: 0 } }
    fn to(&mut self, ph: Ph) { *self = Gen { lvl: self.lvl, ph, oi: 0, a: 0, b: 0, i: 0, j: 0, l: 0, t: 0 }; }
    fn next_op(&mut self) { self.oi += 1; self.a = 0; self.b = 0; self.i = 0; self.j = 0; self.l = 0; self.t = 0; }
}

/// a / b correctly rounded to the nearest f64 (ties to even), as CPython's int.__truediv__ (b > 0; |a| < 2**126).
pub(crate) fn div_round(a: i128, b: i128) -> f64 {
    assert!(b > 0, "div_round: non-positive divisor");
    if a == 0 { return 0.0; }
    let neg = a < 0;
    let (a, b) = (a.unsigned_abs(), b as u128);
    if a < (1u128 << 53) && b < (1u128 << 53) {            // both exact in f64: IEEE division is correctly rounded
        let q = a as f64 / b as f64;
        return if neg { -q } else { q };
    }
    let bits = |x: u128| 128 - x.leading_zeros() as i32;
    // scale so that the integer quotient has 55-56 bits: q = floor(a * 2^k / b), sticky = remainder != 0
    let k = 55 - (bits(a) - bits(b));
    let (mut q, rem): (u128, bool) = if k >= 0 {
        let num = a << k; (num / b, num % b != 0)
    } else {
        let den = b << (-k); (a / den, a % den != 0)
    };
    let mut e = -k;                                       // value = q * 2^e (before rounding); q has 55-56 bits
    let drop = bits(q) - 53;
    let round_bit = (q >> (drop - 1)) & 1;
    let sticky = rem || (q & ((1u128 << (drop - 1)) - 1)) != 0;
    q >>= drop; e += drop;
    if round_bit == 1 && (sticky || q & 1 == 1) {         // round half to even
        q += 1;
        if bits(q) > 53 { q >>= 1; e += 1; }
    }
    let r = (q as f64) * 2f64.powi(e);
    if neg { -r } else { r }
}

pub(crate) struct Mirror {
    pub(crate) on: bool,
    pub(crate) c: [i64; 7],
    pub(crate) va: i64,
    /// recorded counter exec_python (named entries run the Python counting path of work mode's execute)
    pub(crate) ep: i64,
    /// recorded counter exec_native (named entries the native kernel runs to the end: status 0 or 1)
    pub(crate) en: i64,
    /// integer work units per counter (Meter.units_rate, accounting v6) and units per reference second (SCALE)
    urate: [i128; 7],
    scale: i128,
    /// the solve's allowance in units (integer)
    limit: Option<i128>,
    check: bool,
    /// accounting v7: inside Enumerator.run (defer > 0) the allowance is checked at every candidate boundary
    pub(crate) cand: bool,
    dict: Option<Py<PyDict>>,
}

impl Mirror {
    pub(crate) fn off() -> Mirror {
        Mirror { on: false, c: [0; 7], va: 0, ep: 0, en: 0, urate: [0; 7], scale: 1, limit: None, check: false, cand: false, dict: None }
    }

    /// a mirror of the active meter: (meter.c, units_rate, SCALE, limit, per-charge check) or None
    pub(crate) fn from_arg(py: Python<'_>, meter: MeterArg<'_>) -> PyResult<Mirror> {
        let mut m = Mirror::off();
        if let Some((d, urate, scale, limit, check, cand)) = meter {
            if urate.len() != 7 { return Err(PyRuntimeError::new_err("units_rate")); }
            m.on = true; m.dict = Some(d.unbind());
            for k in 0..7 { m.urate[k] = urate[k] as i128; }
            m.scale = scale as i128; m.limit = limit.map(|l| l as i128); m.check = check; m.cand = cand;
            m.load(py)?;
        }
        Ok(m)
    }

    /// Meter.units(): sum(units_rate[k] * c[k]) in exact integers
    fn units(&self) -> i128 {
        (0..7).map(|k| self.urate[k] * self.c[k] as i128).sum()
    }

    /// Meter.seconds() = units() / SCALE exactly as Python's int / int: correctly rounded at any magnitude (a lifelong
    /// meter passes 2**53 units after about 25 reference hours; the f64 quotient of converted operands would then differ)
    pub(crate) fn seconds(&self) -> f64 {
        div_round(self.units(), self.scale as i128)
    }

    /// v7 candidate boundary: Err(Exh(CAND)) when the allowance is crossed
    pub(crate) fn candidate(&self) -> Result<(), Stop> {
        if self.on && self.cand { if let Some(l) = self.limit { if self.units() > l { return Err(Stop::Exh(CAND)); } } }
        Ok(())
    }

    pub(crate) fn charge(&mut self, k: usize, n: i64) -> Result<(), Stop> {
        if !self.on { return Ok(()); }
        self.c[k] += n;
        if self.check {
            if let Some(l) = self.limit {
                if self.units() > l { return Err(Stop::Exh(k)); }
            }
        }
        Ok(())
    }

    pub(crate) fn store(&self, py: Python<'_>) -> PyResult<()> {
        if let (true, Some(d)) = (self.on, &self.dict) {
            let d = d.bind(py);
            for k in 0..7 { d.set_item(BUDGET[k], self.c[k])?; }
            d.set_item("visits_actual", self.va)?;
            d.set_item("exec_python", self.ep)?;
            d.set_item("exec_native", self.en)?;
        }
        Ok(())
    }

    pub(crate) fn load(&mut self, py: Python<'_>) -> PyResult<()> {
        if let (true, Some(d)) = (self.on, &self.dict) {
            let d = d.bind(py);
            for k in 0..7 {
                self.c[k] = d.get_item(BUDGET[k])?.ok_or_else(|| PyRuntimeError::new_err("meter counter missing"))?.extract()?;
            }
            self.va = d.get_item("visits_actual")?.ok_or_else(|| PyRuntimeError::new_err("meter counter missing"))?.extract()?;
            self.ep = d.get_item("exec_python")?.ok_or_else(|| PyRuntimeError::new_err("meter counter missing"))?.extract()?;
            self.en = d.get_item("exec_native")?.ok_or_else(|| PyRuntimeError::new_err("meter counter missing"))?.extract()?;
        }
        Ok(())
    }
}

pub(crate) enum Stop {
    Exh(usize),
    Py(PyErr),
}

impl From<PyErr> for Stop {
    fn from(e: PyErr) -> Self { Stop::Py(e) }
}

#[derive(Clone, Copy, PartialEq)]
enum Mode { Slice, Run }

/// adds the time since its start to a counter when dropped (commit timing of a batch)
struct NsGuard(Instant, Rc<std::cell::Cell<u64>>);
impl Drop for NsGuard {
    fn drop(&mut self) { self.1.set(self.1.get() + self.0.elapsed().as_nanos() as u64); }
}

#[pyclass(unsendable)]
pub struct Search {
    first: Vec<FOp>,
    higher: Vec<HOp>,
    unknown: Vec<String>,
    names: Map<String, AOp>,
    unary: Vec<u32>,
    binary: Vec<u32>,
    ternary: Vec<u32>,
    arena: Arena,
    /// arena infer memo for the world kind: 0 unknown, 1 fails, 2 + kind index
    akind: Vec<u8>,
    objs: Vec<Obj>,
    okp: Vec<CRef>,
    caches: Caches,
    /// cache slots per entry (number of inputs)
    cm: usize,
    n_caches: u32,
    tmp: Vec<Tmp>,
    levels: Vec<Vec<(u32, K)>>,
    seen: Keys,
    /// MEM-NATIVE-1 compact mode: caches as value-store ids, behaviour keys as canonical id tuples
    compact: bool,
    vs: VStore,
    /// compact mode: canonical ids of the target outputs (hit test, trace masks) and of the undefined marker
    ytids: Option<Vec<u32>>,
    undef_c: u32,
    pools: Map<(K, K), Vec<(u32, i64)>>,
    xs: Rc<Vec<V>>,
    xs_ok: Vec<bool>,
    xs_kind: Vec<K>,
    kinds_present: Vec<K>,
    wk: K,
    max_size: usize,
    no_higher: bool,
    // configuration
    tiers: Vec<i64>,
    adj: Map<(u32, u32, u32), i64>,
    unused: i64,
    macros: Vec<Macro>,
    abstrs: Vec<Abstr>,
    factorial: bool,
    complete_f: bool,
    complete_t: bool,
    typed: bool,
    prune: bool,
    novelty: bool,
    s2v2: bool,
    tracing: bool,
    configured: bool,
    // arm
    ykey: Option<String>,
    yd: Vec<String>,
    /// COMPASS-1 value pool: the target outputs as kernel values (None = not a kernel value)
    ys_v: Vec<Option<V>>,
    fits_cb: Option<PyObject>,
    // state
    #[pyo3(get)]
    generated: i64,
    #[pyo3(get)]
    n: i64,
    #[pyo3(get)]
    done: i64,
    #[pyo3(get)]
    cur: i64,
    gen: Option<Gen>,
    rgen: Option<Gen>,
    found: Option<u32>,
    trials: Vec<(i64, u32, bool, bool)>,
    // fine kinds
    fks: Vec<String>,
    fk_ids: Map<String, u32>,
    // trace
    t_new: i64,
    t_undef: i64,
    t_hist: Vec<i64>,
    t_masks: Vec<(u64, u32, i64, i64)>,
    t_mask_set: std::collections::HashSet<u64>,
    t_discarded: i64,
    t_cap_at: Option<i64>,
    // accounting
    mirror: Mirror,
    #[pyo3(get)]
    native_calls: u64,
    #[pyo3(get)]
    fallback_calls: u64,
    #[pyo3(get)]
    visits_total: u64,
    #[pyo3(get)]
    named_calls: u64,
    strict_rejects: i64,
    skipped: i64,
    /// named entries: 0 = work mode's Python counting path (or no meter); 1 = its native-kernel path
    named_kernel: bool,
    /// the kernel's strict mode (strict-v1 active): an application it cannot run natively aborts the call (status 2)
    named_kstrict: bool,
    in_named: u32,
    abort_flag: bool,
    lib_depth: usize,
    debug: Option<Vec<(i64, String, i64)>>,
    // PARALLEL-C (search_batch.rs): candidates per batch (0 = off) and evaluation threads
    par_batch: usize,
    par_threads: usize,
    /// while generating ahead: the level being generated (-1 = not generating ahead) and whether it was read
    pf_lvl: i64,
    pf_touch: std::cell::Cell<bool>,
    /// a commit changed an object that existed before the batch (a `same` candidate kept or relocated)
    mutated_old: bool,
    /// batches, candidates evaluated ahead, committed, discarded (speculative), inputs that bailed to serial evaluation
    par_stats: [u64; 5],
    /// nanoseconds generating ahead, evaluating, committing
    par_ns: [u64; 2],
    par_commit_ns: Rc<std::cell::Cell<u64>>,
}

fn kname(k: K) -> &'static str {
    match k {
        K::Bool => "bool", K::Number => "number", K::Text => "text", K::List => "list", K::Record => "record",
        K::Null => "null", K::Any => "*",
    }
}

fn kidx(k: K) -> u8 {
    match k { K::Bool => 0, K::Number => 1, K::Text => 2, K::List => 3, K::Record => 4, K::Null => 5, K::Any => 6 }
}

const KS: [K; 7] = [K::Bool, K::Number, K::Text, K::List, K::Record, K::Null, K::Any];

fn accepts(expected: K, actual: K) -> bool {
    expected == K::Any || expected == actual
}

/// Fine kind (typed.fine_kind) of a value.
fn fine_kind(v: &V, depth: usize) -> String {
    match v {
        V::Bool(_) => "bool".into(),
        V::Int(_) | V::Float(_) => "number".into(),
        V::List(xs) => {
            if xs.is_empty() || depth >= 3 { return "list".into(); }
            let mut ks: Vec<String> = vec![];
            for e in xs {
                let k = fine_kind(e, depth + 1);
                if !ks.contains(&k) { ks.push(k); }
                if ks.len() > 1 { return "list".into(); }
            }
            format!("list<{}>", ks[0])
        }
        V::Rec(m) => if m.get("__undefined__").is_some_and(py_truthy) { "undefined".into() } else { "record".into() },
        V::Text(_) => "text".into(),
        V::Null => "null".into(),
    }
}

fn err_caught(py: Python<'_>, e: &E) -> bool {
    match &e.py {
        Some(err) => {
            use pyo3::exceptions::*;
            err.is_instance_of::<PyValueError>(py) || err.is_instance_of::<PyTypeError>(py) || err.is_instance_of::<PyKeyError>(py)
                || err.is_instance_of::<PyOverflowError>(py) || err.is_instance_of::<PyRecursionError>(py)
        }
        None => CAUGHT.contains(&e.cls.as_str()),
    }
}

fn to_pyerr(py: Python<'_>, e: E) -> PyErr {
    if e.cls == "__ABORT__" {
        return PyRuntimeError::new_err("native search: a runtime type outside the native semantics");
    }
    if let Some(err) = e.py { return err; }
    match py.import("builtins").and_then(|b| b.getattr(e.cls.as_str())).and_then(|c| c.call1((e.msg.clone(),))) {
        Ok(v) => PyErr::from_value(v),
        Err(x) => x,
    }
}

/// conservative upper bound of len(dump(v)) (ensure_ascii: at most 12 bytes per character), stopping above `cap`
fn est_len(v: &V, cap: usize) -> usize {
    match v {
        V::Null | V::Bool(_) => 5,
        V::Int(_) => 20,
        V::Float(_) => 32,
        V::Text(t) => 2 + 12 * t.len(),
        V::List(xs) => {
            let mut n = 2;
            for x in xs { n += est_len(x, cap) + 1; if n > cap { return n; } }
            n
        }
        V::Rec(m) => {
            let mut n = 2;
            for (k, x) in m.iter() { n += 2 + 12 * k.len() + 2 + est_len(x, cap); if n > cap { return n; } }
            n
        }
    }
}

/// cosmos.bounded(v) at depth 0 without its byte check
fn bounded_shallow(v: &V) -> R<()> {
    match v {
        V::List(xs) => {
            if xs.len() > max_items() { return ve("collection bound"); }
            for x in xs { bounded(x, 1)?; }
            Ok(())
        }
        V::Rec(m) => {
            if m.len() > max_items() { return ve("collection bound"); }
            if m.keys().any(|k| k.chars().count() > max_text()) { return ve("record key"); }
            for x in m.values() { bounded(x, 1)?; }
            Ok(())
        }
        other => bounded(other, 1),
    }
}

/// cosmos.bounded(v) (depth 0), serializing only when the size bound cannot rule out the byte limit
fn bounded_fast(v: &V) -> R<()> {
    bounded_shallow(v)?;
    if est_len(v, max_value_bytes()) > max_value_bytes() && dump(v)?.len() > max_value_bytes() { return ve("value bytes"); }
    Ok(())
}


// ------------------------------------------------------------------------------------------------ value store (MEM-NATIVE-1)
/// FxHash-style 64-bit hash of bytes (collisions are resolved by full comparison; they never merge values)
fn fxhash(b: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf29ce484222325;
    for chunk in b.chunks(8) {
        let mut w = [0u8; 8];
        w[..chunk.len()].copy_from_slice(chunk);
        h = (h.rotate_left(5) ^ u64::from_le_bytes(w)).wrapping_mul(0x51_7c_c1_b7_27_22_0a_95);
    }
    h ^ (b.len() as u64)
}

fn put_varint(mut x: u64, out: &mut Vec<u8>) {
    while x >= 0x80 { out.push((x as u8) | 0x80); x >>= 7; }
    out.push(x as u8);
}

fn get_varint(b: &[u8], p: &mut usize) -> u64 {
    let (mut x, mut s) = (0u64, 0u32);
    loop { let c = b[*p]; *p += 1; x |= ((c & 0x7f) as u64) << s; if c < 0x80 { return x; } s += 7; }
}

/// Lossless encoding of a value: type tags kept (1, 1.0 and true differ), records in insertion order (`canonical`:
/// sorted by key, as the reference's serialization compares them). Integer lists are width-packed, bool lists bit-packed.
/// Returns whether the value contains a record.
fn encode(v: &V, canonical: bool, out: &mut Vec<u8>) -> bool {
    match v {
        V::Null => { out.push(0); false }
        V::Bool(b) => { out.push(if *b { 2 } else { 1 }); false }
        V::Int(i) => { out.push(3); put_varint(((*i << 1) ^ (*i >> 63)) as u64, out); false }
        V::Float(f) => { out.push(4); out.extend_from_slice(&f.to_bits().to_le_bytes()); false }
        V::Text(t) => { out.push(5); put_varint(t.len() as u64, out); out.extend_from_slice(t.as_bytes()); false }
        V::List(xs) => {
            if !xs.is_empty() && xs.iter().all(|x| matches!(x, V::Int(_))) {
                let mx = xs.iter().map(|x| if let V::Int(i) = x { if *i < 0 { !*i } else { *i } } else { 0 }).max().unwrap_or(0);
                let w: usize = if mx < 0x80 { 1 } else if mx < 0x8000 { 2 } else if mx < 0x8000_0000 { 4 } else { 8 };
                out.push(8); out.push(w as u8); put_varint(xs.len() as u64, out);
                for x in xs { if let V::Int(i) = x { out.extend_from_slice(&i.to_le_bytes()[..w]); } }
                return false;
            }
            if !xs.is_empty() && xs.iter().all(|x| matches!(x, V::Bool(_))) {
                out.push(9); put_varint(xs.len() as u64, out);
                for ch in xs.chunks(8) {
                    let mut byte = 0u8;
                    for (j, x) in ch.iter().enumerate() { if let V::Bool(true) = x { byte |= 1 << j; } }
                    out.push(byte);
                }
                return false;
            }
            out.push(6); put_varint(xs.len() as u64, out);
            let mut rec = false;
            for x in xs { rec |= encode(x, canonical, out); }
            rec
        }
        V::Rec(m) => {
            out.push(7); put_varint(m.len() as u64, out);
            let mut items: Vec<(&String, &V)> = m.iter().collect();
            if canonical { items.sort_by(|a, b| a.0.as_bytes().cmp(b.0.as_bytes())); }
            for (k, x) in items { put_varint(k.len() as u64, out); out.extend_from_slice(k.as_bytes()); encode(x, canonical, out); }
            true
        }
    }
}

fn decode_at(b: &[u8], p: &mut usize) -> V {
    let t = b[*p]; *p += 1;
    match t {
        0 => V::Null, 1 => V::Bool(false), 2 => V::Bool(true),
        3 => { let z = get_varint(b, p); V::Int(((z >> 1) as i64) ^ -((z & 1) as i64)) }
        4 => { let mut w = [0u8; 8]; w.copy_from_slice(&b[*p..*p + 8]); *p += 8; V::Float(f64::from_bits(u64::from_le_bytes(w))) }
        5 => { let n = get_varint(b, p) as usize; let s = String::from_utf8(b[*p..*p + n].to_vec()).unwrap(); *p += n; V::Text(s) }
        6 => { let n = get_varint(b, p) as usize; V::List((0..n).map(|_| decode_at(b, p)).collect()) }
        7 => {
            let n = get_varint(b, p) as usize; let mut m = OMap::new();
            for _ in 0..n { let kl = get_varint(b, p) as usize; let k = String::from_utf8(b[*p..*p + kl].to_vec()).unwrap(); *p += kl; let x = decode_at(b, p); m.insert(k, x); }
            V::Rec(m)
        }
        8 => {
            let w = b[*p] as usize; *p += 1; let n = get_varint(b, p) as usize;
            let mut xs = Vec::with_capacity(n);
            for _ in 0..n {
                let mut buf = [0u8; 8]; buf[..w].copy_from_slice(&b[*p..*p + w]);
                if b[*p + w - 1] & 0x80 != 0 { for j in w..8 { buf[j] = 0xff; } }       // sign extension
                *p += w; xs.push(V::Int(i64::from_le_bytes(buf)));
            }
            V::List(xs)
        }
        9 => {
            let n = get_varint(b, p) as usize; let mut xs = Vec::with_capacity(n);
            for j in 0..n { xs.push(V::Bool(b[*p + j / 8] & (1 << (j % 8)) != 0)); }
            *p += n.div_ceil(8); V::List(xs)
        }
        _ => unreachable!("value store: bad tag"),
    }
}

/// One interning table over a byte arena (encodings stored once; ids are u32), found through an id table keyed by the
/// encoding's hash (full byte comparison, so collisions never merge values)
#[derive(Default)]
struct Table { bytes: Vec<u8>, off: Vec<u64>, tab: IdTab }

impl Table {
    fn get(&self, id: u32) -> &[u8] { Self::at(&self.bytes, &self.off, id) }
    fn at<'a>(bytes: &'a [u8], off: &[u64], id: u32) -> &'a [u8] {
        let a = off[id as usize] as usize; let b = off.get(id as usize + 1).map(|x| *x as usize).unwrap_or(bytes.len()); &bytes[a..b]
    }
    fn intern(&mut self, enc: &[u8]) -> (u32, bool) { self.intern_h(enc, fin(fxhash(enc))) }
    fn intern_h(&mut self, enc: &[u8], h: u64) -> (u32, bool) {
        let (bytes, off) = (&self.bytes, &self.off);
        if let Some(id) = self.tab.find(h, |id| Self::at(bytes, off, id) == enc) { return (id, false); }
        let id = u32::try_from(self.off.len()).ok().filter(|x| *x != IdTab::EMPTY).expect("value store overflow");
        self.off.push(self.bytes.len() as u64); self.bytes.extend_from_slice(enc);
        let (bytes, off) = (&self.bytes, &self.off);
        self.tab.insert(h, id, |x| fin(fxhash(Self::at(bytes, off, x))));
        (id, true)
    }
    fn heap(&self) -> usize { self.bytes.capacity() + self.off.capacity() * 8 + self.tab.heap() }
}

/// Exact values once each (ValueId), and for behaviour keys a canonical id per value: the value's own id when it holds no
/// record, else (1 << 31) | the id of its key-sorted encoding. Two values get the same canonical id exactly when their
/// cosmos.dump serializations are equal.
#[derive(Default)]
struct VStore { exact: Table, canon_of: Vec<u32>, canonical: Table, scratch: Vec<u8> }

const ERR_ID: u32 = u32::MAX;

impl VStore {
    fn intern(&mut self, v: &V) -> u32 {
        let mut buf = std::mem::take(&mut self.scratch); buf.clear();
        let rec = encode(v, false, &mut buf);
        let (id, new) = self.exact.intern(&buf);
        if new {
            let c = if rec { buf.clear(); encode(v, true, &mut buf); (1u32 << 31) | self.canonical.intern(&buf).0 } else { id };
            self.canon_of.push(c);
        }
        self.scratch = buf;
        id
    }
    /// `intern` with the exact encoding and its hash already computed (PARALLEL-C)
    fn intern_enc(&mut self, v: &V, enc: &[u8], h: u64, rec: bool) -> u32 {
        let (id, new) = self.exact.intern_h(enc, h);
        if new {
            let c = if rec {
                let mut buf = std::mem::take(&mut self.scratch); buf.clear();
                encode(v, true, &mut buf);
                let c = (1u32 << 31) | self.canonical.intern(&buf).0;
                self.scratch = buf; c
            } else { id };
            self.canon_of.push(c);
        }
        id
    }
    fn canon(&self, id: u32) -> u32 { self.canon_of[id as usize] }
    fn value(&self, id: u32) -> V { let b = self.exact.get(id); let mut p = 0; decode_at(b, &mut p) }
    fn canon_value(&self, c: u32) -> V {
        if c & (1 << 31) == 0 { self.value(c) } else { let b = self.canonical.get(c & !(1 << 31)); let mut p = 0; decode_at(b, &mut p) }
    }
    fn heap(&self) -> usize { self.exact.heap() + self.canonical.heap() + self.canon_of.capacity() * 4 + self.scratch.capacity() }
}

/// heap bytes owned by a value (capacity-based; the inline enum itself is counted by its container)
fn v_heap(v: &V) -> usize {
    use std::mem::size_of;
    match v {
        V::Text(t) => t.capacity(),
        V::List(xs) => xs.capacity() * size_of::<V>() + xs.iter().map(v_heap).sum::<usize>(),
        V::Rec(m) => m.0.capacity() * size_of::<(String, V)>() + m.0.iter().map(|(k, x)| k.capacity() + v_heap(x)).sum::<usize>(),
        _ => 0,
    }
}

/// hashbrown table bytes for `cap` buckets of `entry` bytes (control bytes included)
fn table_bytes(cap: usize, entry: usize) -> usize {
    if cap == 0 { return 0; }
    let buckets = ((cap * 8 / 7) + 1).next_power_of_two();
    buckets * entry + buckets + 16
}

impl Search {
    // ---------------------------------------------------------------------------------------------- structure
    fn intern(&mut self, op: AOp, kids: Vec<u32>) -> u32 {
        if let Some(id) = self.arena.find(op, &kids) { return id; }
        let size = 1 + kids.iter().map(|k| self.arena[*k as usize].size()).sum::<usize>();
        let depth = kids.iter().map(|k| self.arena[*k as usize].depth() + 1).max().unwrap_or(0);
        let red = (kids.len() == 2 && kids[0] == kids[1])
            || kids.iter().any(|k| { let n = &self.arena[*k as usize]; n.red || self.is_render(n.op) });
        let id = self.arena.push(op, &kids, size, depth, red);
        self.akind.push(0);
        id
    }

    fn is_render(&self, op: AOp) -> bool {
        match op { AOp::First(i) => self.first[i as usize].render, AOp::Unknown(i) => self.unknown[i as usize] == "render", _ => false }
    }

    fn op_of_name(&mut self, name: &str, nkids: usize) -> AOp {
        if name == "input" && nkids == 0 { return AOp::Input; }
        if let Some(op) = self.names.get(name) { return *op; }
        let i = self.unknown.iter().position(|u| u == name).unwrap_or_else(|| { self.unknown.push(name.to_string()); self.unknown.len() - 1 });
        let op = AOp::Unknown(i as u32);
        if name != "input" { self.names.insert(name.to_string(), op); }
        op
    }

    fn name_of(&self, op: AOp) -> &str {
        match op {
            AOp::Input => "input",
            AOp::First(i) => &self.first[i as usize].name,
            AOp::Higher(i) => &self.higher[i as usize].name,
            AOp::Unknown(i) => &self.unknown[i as usize],
        }
    }

    /// a root id for contextual costs (op name identity)
    fn root_id(&self, op: AOp) -> u32 {
        let (nf, nh) = (self.first.len() as u32, self.higher.len() as u32);
        match op { AOp::Input => 0, AOp::First(i) => 1 + i, AOp::Higher(i) => 1 + nf + i, AOp::Unknown(i) => 1 + nf + nh + i }
    }

    fn intern_py(&mut self, p: &Bound<'_, PyAny>) -> PyResult<u32> {
        let l = p.downcast::<PyList>()?;
        if l.is_empty() { return Err(PyRuntimeError::new_err("program shape")); }
        let name: String = l.get_item(0)?.extract()?;
        let mut kids = vec![];
        for i in 1..l.len() { kids.push(self.intern_py(&l.get_item(i)?)?); }
        let op = self.op_of_name(&name, kids.len());
        Ok(self.intern(op, kids))
    }

    fn to_py_node<'py>(&self, py: Python<'py>, id: u32) -> PyResult<Bound<'py, PyAny>> {
        let n = &self.arena[id as usize];
        let mut items: Vec<Bound<'py, PyAny>> = vec![PyString::new(py, self.name_of(n.op)).into_any()];
        for k in self.arena.kids(id) { items.push(self.to_py_node(py, *k)?); }
        Ok(PyList::new(py, items)?.into_any())
    }

    fn ref_to_py<'py>(&self, py: Python<'py>, r: CRef) -> PyResult<Bound<'py, PyAny>> {
        match r {
            CRef::O(o) => self.to_py_node(py, self.objs[o as usize].node),
            CRef::A(a) => self.to_py_node(py, a),
            CRef::T(t) => {
                let tn = &self.tmp[t as usize];
                let mut items: Vec<Bound<'py, PyAny>> = vec![PyString::new(py, self.name_of(tn.op)).into_any()];
                for k in &tn.kids { items.push(self.ref_to_py(py, *k)?); }
                Ok(PyList::new(py, items)?.into_any())
            }
        }
    }

    fn cand_to_py<'py>(&self, py: Python<'py>, c: &Cand) -> PyResult<Bound<'py, PyAny>> {
        if let Some(o) = c.same { return self.to_py_node(py, self.objs[o as usize].node); }
        let mut items: Vec<Bound<'py, PyAny>> = vec![PyString::new(py, self.name_of(c.op)).into_any()];
        for k in &c.kids { items.push(self.ref_to_py(py, *k)?); }
        Ok(PyList::new(py, items)?.into_any())
    }

    fn rop(&self, r: CRef) -> AOp {
        match r { CRef::O(o) => self.arena[self.objs[o as usize].node as usize].op, CRef::A(a) => self.arena[a as usize].op, CRef::T(t) => self.tmp[t as usize].op }
    }
    fn rsize(&self, r: CRef) -> usize {
        match r { CRef::O(o) => self.arena[self.objs[o as usize].node as usize].size(), CRef::A(a) => self.arena[a as usize].size(), CRef::T(t) => self.tmp[t as usize].size }
    }
    fn rdepth(&self, r: CRef) -> usize {
        match r { CRef::O(o) => self.arena[self.objs[o as usize].node as usize].depth(), CRef::A(a) => self.arena[a as usize].depth(), CRef::T(t) => self.tmp[t as usize].depth }
    }
    fn rred(&self, r: CRef) -> bool {
        match r { CRef::O(o) => self.arena[self.objs[o as usize].node as usize].red, CRef::A(a) => self.arena[a as usize].red, CRef::T(t) => self.tmp[t as usize].red }
    }
    fn rnode(&self, r: CRef) -> Option<u32> {
        match r { CRef::O(o) => Some(self.objs[o as usize].node), CRef::A(a) => Some(a), CRef::T(_) => None }
    }
    fn rkids(&self, r: CRef) -> Vec<CRef> {
        match r {
            CRef::O(o) => {
                let ob = &self.objs[o as usize];
                if ob.nk == self.arena[ob.node as usize].nk { self.okids(o).to_vec() } else { self.arena.kids(ob.node).iter().map(|k| CRef::A(*k)).collect() }
            }
            CRef::A(a) => self.arena.kids(a).iter().map(|k| CRef::A(*k)).collect(),
            CRef::T(t) => self.tmp[t as usize].kids.clone(),
        }
    }

    /// structural equality (dump(a) == dump(b))
    fn req(&self, a: CRef, b: CRef) -> bool {
        if let (Some(x), Some(y)) = (self.rnode(a), self.rnode(b)) { return x == y; }
        if self.rop(a) != self.rop(b) { return false; }
        let (ka, kb) = (self.rkids(a), self.rkids(b));
        ka.len() == kb.len() && ka.iter().zip(&kb).all(|(x, y)| self.req(*x, *y))
    }

    fn mk_tmp(&mut self, op: AOp, kids: Vec<CRef>) -> CRef {
        let size = 1 + kids.iter().map(|k| self.rsize(*k)).sum::<usize>();
        let depth = kids.iter().map(|k| self.rdepth(*k) + 1).max().unwrap_or(0);
        let red = (kids.len() == 2 && self.req(kids[0], kids[1])) || kids.iter().any(|k| self.rred(*k) || self.is_render(self.rop(*k)));
        self.tmp.push(Tmp { op, kids, size, depth, red });
        CRef::T((self.tmp.len() - 1) as u32)
    }

    /// promote a candidate reference to persistent objects (a kept program's fresh nodes)
    fn promote(&mut self, r: CRef) -> CRef {
        match r {
            CRef::T(t) => {
                let (op, kids) = { let tn = &self.tmp[t as usize]; (tn.op, tn.kids.clone()) };
                let kids: Vec<CRef> = kids.into_iter().map(|k| self.promote(k)).collect();
                let anodes: Vec<u32> = kids.iter().map(|k| self.rnode(*k).unwrap()).collect();
                let node = self.intern(op, anodes);
                CRef::O(self.push_obj(node, &kids))
            }
            other => other,
        }
    }

    fn new_obj_from_cand(&mut self, c: &Cand) -> u32 {
        if let Some(o) = c.same { return o; }
        let kids: Vec<CRef> = c.kids.iter().map(|k| self.promote(*k)).collect();
        let anodes: Vec<u32> = kids.iter().map(|k| self.rnode(*k).unwrap()).collect();
        let node = self.intern(c.op, anodes);
        self.push_obj(node, &kids)
    }

    /// persistent object tree of a Python program (an abstraction body yielded as itself)
    fn obj_tree(&mut self, a: u32) -> u32 {
        let kids_a = self.arena.kids(a).to_vec();
        let kids: Vec<CRef> = kids_a.iter().map(|k| CRef::O(self.obj_tree(*k))).collect();
        self.push_obj(a, &kids)
    }

    fn push_obj(&mut self, node: u32, kids: &[CRef]) -> u32 {
        let ks = u32::try_from(self.okp.len()).expect("object child pool overflow");
        self.okp.extend_from_slice(kids);
        self.objs.push(Obj { node, ks, nk: u16::try_from(kids.len()).expect("arity overflow"), cache: NONE, fk: 0, key: NONE });
        (self.objs.len() - 1) as u32
    }

    fn okids(&self, o: u32) -> &[CRef] { let ob = &self.objs[o as usize]; &self.okp[ob.ks as usize..ob.ks as usize + ob.nk as usize] }

    fn cache(&self, o: u32) -> Option<CView<'_>> {
        let e = self.objs[o as usize].cache;
        if e == NONE { None } else { Some(self.caches.view(e, self.cm)) }
    }

    /// store an object's cache (an object cached again, as `cache[id(p)] = ...` in the reference, is overwritten)
    fn set_cache(&mut self, o: u32, vals: &[Option<V>], visits: &[i64], ids: &Option<Vec<u32>>) {
        let m = self.cm;
        assert_eq!(visits.len(), m, "cache length");
        let mut e = self.objs[o as usize].cache;
        if e == NONE {
            e = self.n_caches; self.n_caches += 1;
            match &mut self.caches {
                Caches::Full { vals: cv, visits: cvi } => { cv.resize(cv.len() + m, None); cvi.resize(cvi.len() + m, 0); }
                Caches::Packed { ids: ci, visits: cvi } => { ci.resize(ci.len() + m, ERR_ID); cvi.resize(cvi.len() + m, 0); }
            }
            self.objs[o as usize].cache = e;
        }
        let r = e as usize * m..e as usize * m + m;
        match (&mut self.caches, ids) {
            (Caches::Full { vals: cv, visits: cvi }, None) => { cv[r.clone()].clone_from_slice(vals); cvi[r].copy_from_slice(visits); }
            (Caches::Packed { ids: ci, visits: cvi }, Some(ids)) => {
                ci[r.clone()].copy_from_slice(ids);
                for (d, v) in cvi[r].iter_mut().zip(visits) { *d = *v as u16; }
            }
            _ => unreachable!("cache of the other mode"),
        }
    }

    // ---------------------------------------------------------------------------------------------- types
    fn ainfer(&mut self, a: u32, k: K) -> Option<K> {
        let memo = k == self.wk;
        if memo {
            let m = self.akind[a as usize];
            if m == 1 { return None; }
            if m >= 2 { return Some(KS[(m - 2) as usize]); }
        }
        let (op, kids) = (self.arena[a as usize].op, self.arena.kids(a).to_vec());
        let refs: Vec<CRef> = kids.iter().map(|x| CRef::A(*x)).collect();
        let r = self.infer_parts(op, &refs, k);
        if memo { self.akind[a as usize] = match r { None => 1, Some(x) => 2 + kidx(x) }; }
        r
    }

    fn rinfer(&mut self, r: CRef, k: K) -> Option<K> {
        match r {
            CRef::O(o) => { let a = self.objs[o as usize].node; self.ainfer(a, k) }
            CRef::A(a) => self.ainfer(a, k),
            CRef::T(t) => { let (op, kids) = { let tn = &self.tmp[t as usize]; (tn.op, tn.kids.clone()) }; self.infer_parts(op, &kids, k) }
        }
    }

    /// cosmos.infer(p, k, {}) of a node given its children (None where it raises)
    fn infer_parts(&mut self, op: AOp, kids: &[CRef], k: K) -> Option<K> {
        match op {
            AOp::Input => if kids.is_empty() { Some(k) } else { None },
            AOp::Unknown(_) => None,
            AOp::First(i) => {
                let (ins, out) = { let f = &self.first[i as usize]; (f.ins.clone(), f.out) };
                if kids.len() != ins.len() { return None; }
                for (c, e) in kids.iter().zip(&ins) {
                    let a = self.rinfer(*c, k)?;
                    if !accepts(*e, a) { return None; }
                }
                Some(out)
            }
            AOp::Higher(i) => {
                let (fin, fout, args, out) = { let h = &self.higher[i as usize]; (h.fin, h.fout, h.args.clone(), h.out) };
                if kids.len() != args.len() + 1 { return None; }
                let bt = self.rinfer(kids[0], fin)?;
                if bt != fout && bt != K::Any && fout != K::Any { return None; }
                for (c, e) in kids[1..].iter().zip(&args) {
                    let a = self.rinfer(*c, k)?;
                    if !accepts(*e, a) { return None; }
                }
                Some(out)
            }
        }
    }

    // ---------------------------------------------------------------------------------------------- evaluation
    fn sync_call<'py>(&mut self, py: Python<'py>, f: &Bound<'py, PyAny>, args: Bound<'py, PyTuple>) -> PyResult<Bound<'py, PyAny>> {
        if self.mirror.on {
            self.mirror.store(py)?;
            let r = f.call1(args);
            self.mirror.load(py)?;
            r
        } else {
            f.call1(args)
        }
    }

    fn call_first_py(&mut self, py: Python<'_>, fi: u32, args: &[V]) -> R<V> {
        let conv: PyResult<Vec<Bound<'_, PyAny>>> = args.iter().map(|a| to_py(py, a)).collect();
        let conv = conv.map_err(|e| E { cls: "RuntimeError".into(), msg: e.to_string(), py: None })?;
        let t = PyTuple::new(py, conv).map_err(|e| E { cls: "RuntimeError".into(), msg: e.to_string(), py: None })?;
        let f = self.first[fi as usize].py.clone_ref(py).into_bound(py);
        match self.sync_call(py, &f, t) {
            Ok(r) => from_py(&r),
            Err(e) => Err(E { cls: e.get_type(py).name().map(|s| s.to_string()).unwrap_or_default(), msg: e.to_string(), py: Some(e) }),
        }
    }

    fn apply_first(&mut self, py: Python<'_>, fi: u32, args: &[V]) -> R<V> {
        let f = &self.first[fi as usize];
        let kabort = self.in_named > 0 && self.named_kernel && self.named_kstrict;
        if kabort && !f.knative { self.abort_flag = true; }        // the kernel in strict mode: Python-only operator
        if f.named.is_some() && args.len() == 1 { return self.exec_named(py, fi, &args[0]); }
        if let Some(op) = f.native {
            if !f.strict || strict_ok_first(&f.name, &f.ins, args) {
                if let Some(v) = apply(op, args)? {
                    if !(f.strict && f.out == K::Number && !is_num(&v)) {
                        self.native_calls += 1;
                        return Ok(v);
                    }
                }
            }
        }
        if kabort { self.abort_flag = true; }                       // a strict check fires / types outside the native path
        self.fallback_calls += 1;
        self.call_first_py(py, fi, args)
    }

    /// a higher-order application: data arguments already evaluated; the element function evaluated without the cache
    fn apply_higher(&mut self, py: Python<'_>, hi: u32, body: CRef, args: &[V], depth: usize, fuel: &mut i64) -> R<V> {
        let (hx, strict, fin, fout) = { let h = &self.higher[hi as usize]; (h.hx, h.strict, h.fin, h.fout) };
        if strict && fin == K::Number {
            // strict _wrap_higher: _need_num on every element before the run (TypeRejected, counted)
            if let V::List(xs) = &args[0] {
                if !xs.iter().all(is_num) { self.strict_rejects += 1; return ve("number required"); }
            }
        }
        let mut rej = 0i64;
        let out = {
            let mut call = |e: V, fu: &mut i64| -> R<V> {
                let r = self.ev_none(py, body, &e, depth + 1, fu)?;
                if strict {
                    let bad = match fout { K::Number => !is_num(&r), K::Bool => !matches!(r, V::Bool(_)), _ => false };
                    if bad { rej += 1; return ve("body must return its declared kind"); }
                }
                Ok(r)
            };
            run_hx(hx, args, fuel, &mut call)
        };
        self.strict_rejects += rej;
        out
    }

    fn charge_e(&mut self, k: usize, n: i64) -> R<()> {
        match self.mirror.charge(k, n) {
            Ok(()) => Ok(()),
            Err(Stop::Exh(k)) => Err(E { cls: format!("__EXH__{k}"), msg: String::new(), py: None }),
            Err(Stop::Py(e)) => Err(E { cls: "RuntimeError".into(), msg: e.to_string(), py: Some(e) }),
        }
    }

    /// size(): node count, depth and arity of an arena program
    fn size_ok(&self, a: u32) -> bool {
        let n = &self.arena[a as usize];
        if n.size() > MAX_NODES || n.depth() > MAX_DEPTH { return false; }
        fn arity(s: &Search, a: u32) -> bool { let ks = s.arena.kids(a); ks.len() <= 3 && ks.iter().all(|k| arity(s, *k)) }
        arity(self, a)
    }

    /// A named entry's call `execute(body, x, plib)` as work mode's execute runs it on its Python path (rei/work.py:
    /// charge 'executions', exec_python, counting_execute: node visits charged when it returns or raises); without a
    /// meter, cosmos.execute. Nested named entries are their own calls (own fuel, own charges).
    fn exec_named(&mut self, py: Python<'_>, fi: u32, x: &V) -> R<V> {
        let ne = self.first[fi as usize].named.clone().unwrap();
        self.charge_e(C_EXE, 1)?;
        self.named_calls += 1;
        let mut nodes = 0i64;
        let (saved_flag, saved_depth) = (self.abort_flag, self.lib_depth);
        self.abort_flag = false; self.lib_depth = 0; self.in_named += 1;
        if self.mirror.on && !self.named_kernel { self.mirror.ep += 1; }      // Python path: counted before evaluating
        let r = self.exec_body(py, &ne, x, &mut nodes);
        let aborted = self.abort_flag;
        self.in_named -= 1; self.abort_flag = saved_flag; self.lib_depth = saved_depth;
        if self.mirror.on && self.named_kernel {
            // kernel path: status 0/1 -> exec_native; status 2 (it would abort) -> exec_python and the Python copy, whose
            // value, error and node count are the same
            if aborted { self.mirror.ep += 1; } else { self.mirror.en += 1; }
        }
        self.charge_e(C_VIS, nodes)?;
        r
    }

    fn exec_body(&mut self, py: Python<'_>, ne: &Rc<Named>, x: &V, nodes: &mut i64) -> R<V> {
        bounded(x, 0)?;
        if !ne.size_ok { return ve("program size/depth"); }
        let expected = match self.infer_lib(ne.body, kind(x), ne, 0) { Some(k) => k, None => return ve("type mismatch") };
        let mut fuel = fuel_limit();
        let out = self.ev_lib(py, ne.body, x, 0, &mut fuel, nodes, ne)?;
        if kind(&out) != expected { return ve("output type"); }
        Ok(out)
    }

    /// cosmos.infer with a lib (resolution: input, HIGHER, lib, OPS; lib entries typed by their declared kinds)
    fn infer_lib(&self, a: u32, k: K, ne: &Rc<Named>, depth: usize) -> Option<K> {
        if depth > MAX_DEPTH { return None; }
        let n = &self.arena[a as usize];
        let nkids = self.arena.kids(a);
        match n.op {
            AOp::Input if nkids.is_empty() => Some(k),
            AOp::Higher(hi) => {
                let h = &self.higher[hi as usize];
                if nkids.len() != h.args.len() + 1 { return None; }
                let bt = self.infer_lib(nkids[0], h.fin, ne, depth + 1)?;
                if bt != h.fout && bt != K::Any && h.fout != K::Any { return None; }
                for (c, e) in nkids[1..].iter().zip(&h.args) {
                    let a = self.infer_lib(*c, k, ne, depth + 1)?;
                    if !accepts(*e, a) { return None; }
                }
                Some(h.out)
            }
            op => {
                let name = self.name_of(op);
                let (ins, out): (Vec<K>, K) = if let Some((_, ik, ok)) = ne.lib.get(name) {
                    (vec![*ik], *ok)
                } else if let AOp::First(fi) = op {
                    let f = &self.first[fi as usize];
                    (f.ins.clone(), f.out)
                } else {
                    return None;
                };
                if nkids.len() != ins.len() { return None; }
                for (c, e) in nkids.iter().zip(&ins) {
                    let a = self.infer_lib(*c, k, ne, depth + 1)?;
                    if !accepts(*e, a) { return None; }
                }
                Some(out)
            }
        }
    }

    /// counting_execute's ev with a lib: fuel, depth, node count, every node output bounded
    fn ev_lib(&mut self, py: Python<'_>, a: u32, v: &V, depth: usize, fuel: &mut i64, nodes: &mut i64, ne: &Rc<Named>) -> R<V> {
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        *nodes += 1;
        let (op, nk) = (self.arena[a as usize].op, self.arena[a as usize].nk as usize);
        if op == AOp::Input && nk == 0 { return Ok(v.clone()); }
        if let AOp::Higher(hi) = op {
            let kids = self.arena.kids(a).to_vec();
            let mut args = Vec::with_capacity(nk);
            for c in &kids[1..] { args.push(self.ev_lib(py, *c, v, depth + 1, fuel, nodes, ne)?); }
            let out = self.apply_higher_lib(py, hi, kids[0], &args, depth, fuel, nodes, ne)?;
            bounded_fast(&out)?;
            return Ok(out);
        }
        let lib_body = ne.lib.get(self.name_of(op)).map(|x| x.0);
        if lib_body.is_some() && self.lib_depth > 32 && self.named_kernel { self.abort_flag = true; }   // kernel: Op::Abort
        let mut args = Vec::with_capacity(nk);
        for j in 0..nk { let c = self.arena.kids(a)[j]; args.push(self.ev_lib(py, c, v, depth + 1, fuel, nodes, ne)?); }
        let out = if let Some(b) = lib_body {
            if args.is_empty() { return Err(E { cls: "IndexError".into(), msg: "list index out of range".into(), py: None }); }
            self.lib_depth += 1;
            let r = self.ev_lib(py, b, &args[0], depth + 1, fuel, nodes, ne);
            self.lib_depth -= 1;
            let out = r?;
            bounded_fast(&out)?;
            return Ok(out);
        } else if let AOp::First(fi) = op {
            self.apply_first(py, fi, &args)?
        } else {
            return Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None });
        };
        bounded_fast(&out)?;
        *nodes += elem_charge(&args, &out, fuel)?;
        Ok(out)
    }

    #[allow(clippy::too_many_arguments)]
    fn apply_higher_lib(&mut self, py: Python<'_>, hi: u32, body: u32, args: &[V], depth: usize, fuel: &mut i64, nodes: &mut i64, ne: &Rc<Named>) -> R<V> {
        let (hx, strict, fin, fout) = { let h = &self.higher[hi as usize]; (h.hx, h.strict, h.fin, h.fout) };
        if strict && fin == K::Number {
            if let V::List(xs) = &args[0] {
                if !xs.iter().all(is_num) { self.strict_rejects += 1; if self.named_kernel && self.named_kstrict { self.abort_flag = true; } return ve("number required"); }
            }
        }
        let mut rej = 0i64;
        let out = {
            let mut call = |e: V, fu: &mut i64| -> R<V> {
                let r = self.ev_lib(py, body, &e, depth + 1, fu, nodes, ne)?;
                if strict {
                    let bad = match fout { K::Number => !is_num(&r), K::Bool => !matches!(r, V::Bool(_)), _ => false };
                    if bad { rej += 1; return ve("body must return its declared kind"); }
                }
                Ok(r)
            };
            run_hx(hx, args, fuel, &mut call)
        };
        self.strict_rejects += rej;
        if rej > 0 && self.named_kernel && self.named_kstrict { self.abort_flag = true; }
        out
    }

    /// pulsar._ev with i = None (function slots): full evaluation, no cache
    fn ev_none(&mut self, py: Python<'_>, r: CRef, v: &V, depth: usize, fuel: &mut i64) -> R<V> {
        match r {
            CRef::O(o) => { let a = self.objs[o as usize].node; self.ev_arena(py, a, v, depth, fuel) }
            CRef::A(a) => self.ev_arena(py, a, v, depth, fuel),
            CRef::T(t) => {
                *fuel -= 1;
                if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
                let (op, kids) = { let tn = &self.tmp[t as usize]; (tn.op, tn.kids.clone()) };
                self.ev_node(py, op, &kids, v, None, depth, fuel)
            }
        }
    }

    fn ev_arena(&mut self, py: Python<'_>, a: u32, v: &V, depth: usize, fuel: &mut i64) -> R<V> {
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        let op = self.arena[a as usize].op;
        match op {
            AOp::Input => Ok(v.clone()),
            AOp::First(fi) => {
                let nk = self.arena[a as usize].nk as usize;
                let mut args = Vec::with_capacity(nk);
                for j in 0..nk { let c = self.arena.kids(a)[j]; args.push(self.ev_arena(py, c, v, depth + 1, fuel)?); }
                let out = self.apply_first(py, fi, &args)?;
                bounded_fast(&out)?;
                elem_charge(&args, &out, fuel)?;
                Ok(out)
            }
            AOp::Higher(hi) => {
                let kids = self.arena.kids(a).to_vec();
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids[1..] { args.push(self.ev_arena(py, *c, v, depth + 1, fuel)?); }
                let out = self.apply_higher(py, hi, CRef::A(kids[0]), &args, depth, fuel)?;
                bounded_fast(&out)?;
                Ok(out)
            }
            AOp::Unknown(_) => Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None }),
        }
    }

    /// interior node (after the fuel and depth charge): children through `ev_ref` (i given) or `ev_none`
    fn ev_node(&mut self, py: Python<'_>, op: AOp, kids: &[CRef], v: &V, i: Option<usize>, depth: usize, fuel: &mut i64) -> R<V> {
        match op {
            AOp::Input => Ok(v.clone()),
            AOp::First(fi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in kids {
                    args.push(match i { Some(i) => self.ev_ref(py, *c, v, i, depth + 1, fuel)?, None => self.ev_none(py, *c, v, depth + 1, fuel)? });
                }
                let out = self.apply_first(py, fi, &args)?;
                bounded_fast(&out)?;
                elem_charge(&args, &out, fuel)?;
                Ok(out)
            }
            AOp::Higher(hi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids[1..] {
                    args.push(match i { Some(i) => self.ev_ref(py, *c, v, i, depth + 1, fuel)?, None => self.ev_none(py, *c, v, depth + 1, fuel)? });
                }
                let out = self.apply_higher(py, hi, kids[0], &args, depth, fuel)?;
                bounded_fast(&out)?;
                Ok(out)
            }
            AOp::Unknown(_) => Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None }),
        }
    }

    /// pulsar._ev on root input i: a kept object is taken from its cache (charged its visits)
    fn ev_ref(&mut self, py: Python<'_>, r: CRef, v: &V, i: usize, depth: usize, fuel: &mut i64) -> R<V> {
        if let CRef::O(o) = r {
            if let Some(c) = self.cache(o) {
                return match c {
                    CView::Full(vals, visits) => match &vals[i] {
                        None => ve("cached error"),
                        Some(val) => {
                            *fuel -= visits[i];
                            if *fuel < 0 { return ve("expanded fuel"); }
                            Ok(val.clone())
                        }
                    },
                    CView::Packed(ids, visits) => {
                        if ids[i] == ERR_ID { return ve("cached error"); }
                        *fuel -= visits[i] as i64;
                        if *fuel < 0 { return ve("expanded fuel"); }
                        Ok(self.vs.value(ids[i]))
                    }
                };
            }
        }
        if let CRef::A(a) = r { return self.ev_arena(py, a, v, depth, fuel); }
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        let op = self.rop(r);
        let kids = self.rkids(r);
        self.ev_node(py, op, &kids, v, Some(i), depth, fuel)
    }

    /// pulsar._root for a candidate on input i: (value, serialization)
    fn eval_root(&mut self, py: Python<'_>, op: AOp, kids: &[CRef], v: &V, i: usize, fuel: &mut i64) -> R<(V, Option<String>)> {
        *fuel -= 1;
        if *fuel < 0 { return ve("expanded fuel"); }
        let out = match op {
            AOp::Input => v.clone(),
            AOp::First(fi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in kids { args.push(self.ev_ref(py, *c, v, i, 1, fuel)?); }
                let out = self.apply_first(py, fi, &args)?;
                if elem_on() {                             // accounting v8: after the root's bound/serialization
                    let r = self.root_bound(out)?;
                    elem_charge(&args, &r.0, fuel)?;
                    return Ok(r);
                }
                out
            }
            AOp::Higher(hi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids[1..] { args.push(self.ev_ref(py, *c, v, i, 1, fuel)?); }
                self.apply_higher(py, hi, kids[0], &args, 0, fuel)?
            }
            AOp::Unknown(_) => return Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None }),
        };
        self.root_bound(out)
    }

    /// pulsar._root's bound check of the root value (compact mode: bounds only; else also its serialization)
    fn root_bound(&self, out: V) -> R<(V, Option<String>)> {
        if self.compact {                                  // compact mode needs no serialization: bounds only
            bounded_fast(&out)?;
            return Ok((out, None));
        }
        bounded_shallow(&out)?;
        let d = dump(&out)?;
        if d.len() > max_value_bytes() { return ve("value bytes"); }
        Ok((out, Some(d)))
    }

    fn fk_id(&mut self, s: String) -> u32 {
        if let Some(i) = self.fk_ids.get(&s) { return *i; }
        self.fks.push(s.clone());
        let i = (self.fks.len() - 1) as u32;
        self.fk_ids.insert(s, i);
        i
    }

    /// typed._fits(op, idx, fk)
    fn fits_kind(&self, op: AOp, idx: usize, fk: u32) -> bool {
        if fk == 0 { return true; }
        let s = self.fks[fk as usize].as_str();
        if s == "mixed" || s == "list" { return true; }
        match op {
            AOp::Higher(h) => {
                if self.higher[h as usize].row { s.starts_with("list<list") } else { !s.starts_with("list<list") }
            }
            AOp::First(f) => {
                let fo = &self.first[f as usize];
                let want = if idx < fo.ins.len() { fo.ins[idx] } else { K::Any };
                if want == K::Number { return s == "number"; }
                if fo.nl { return s == "list<number>"; }
                true
            }
            _ => true,
        }
    }

    fn pruned(&self, c: &Cand) -> bool {
        let start = if matches!(c.op, AOp::Higher(_)) { 1 } else { 0 };
        for (idx, a) in c.kids.iter().skip(start).enumerate() {
            let fk = match a { CRef::O(o) => self.objs[*o as usize].fk, _ => 0 };
            if !self.fits_kind(c.op, idx, fk) { return true; }
        }
        false
    }

    // ---------------------------------------------------------------------------------------------- generation
    fn lv(&self, x: i64) -> &[(u32, K)] {
        if x == self.pf_lvl { self.pf_touch.set(true); }
        if x < 0 || x as usize >= self.levels.len() { &[] } else { &self.levels[x as usize] }
    }

    fn adjf(&self, parent: AOp, slot: u32, child: CRef) -> i64 {
        if self.adj.is_empty() { return self.unused; }
        let key = (self.root_id(parent), slot, self.root_id(self.rop(child)));
        *self.adj.get(&key).unwrap_or(&self.unused)
    }

    fn adj_input(&self, parent: AOp, slot: u32) -> i64 {
        if self.adj.is_empty() { return self.unused; }
        *self.adj.get(&(self.root_id(parent), slot, 0)).unwrap_or(&self.unused)
    }

    fn inst(&mut self, t: &Tpl, args: &[u32]) -> CRef {
        match t {
            Tpl::Ident => CRef::O(args[0]),
            Tpl::Hole(i) => CRef::O(args[*i]),
            Tpl::Node(op, kids) => {
                let ks: Vec<CRef> = kids.iter().map(|k| self.inst(k, args)).collect();
                self.mk_tmp(*op, ks)
            }
            Tpl::HNode(op, f, kids) => {
                let mut ks = vec![CRef::A(*f)];
                for k in kids { ks.push(self.inst(k, args)); }
                self.mk_tmp(*op, ks)
            }
        }
    }

    fn cand_from_tpl(&mut self, t: &Tpl, args: &[u32]) -> Cand {
        match t {
            Tpl::Ident => self.cand_same(args[0]),
            Tpl::Hole(i) => self.cand_same(args[*i]),
            Tpl::Node(op, kids) => {
                let ks: Vec<CRef> = kids.iter().map(|k| self.inst(k, args)).collect();
                Cand { op: *op, kids: ks, same: None }
            }
            Tpl::HNode(op, f, kids) => {
                let mut ks = vec![CRef::A(*f)];
                for k in kids { ks.push(self.inst(k, args)); }
                Cand { op: *op, kids: ks, same: None }
            }
        }
    }

    fn cand_same(&self, o: u32) -> Cand {
        let ob = &self.objs[o as usize];
        Cand { op: self.arena[ob.node as usize].op, kids: self.rkids(CRef::O(o)), same: Some(o) }
    }

    fn after_base(&self) -> Ph {
        if self.factorial { Ph::X } else if self.complete_f { Ph::CF } else if self.complete_t { Ph::CT } else { Ph::Done }
    }

    /// next candidate of the level in the reference's generation order (typed pruning applied)
    fn next_cand(&mut self, g: &mut Gen) -> Option<Cand> {
        loop {
            self.tmp.clear();
            let c = self.raw_next(g)?;
            if self.typed && self.prune && self.pruned(&c) { self.skipped += 1; continue; }
            return Some(c);
        }
    }

    // ---------------------------------------------------------------------------------------------- PARALLEL-C
    /// replay a pure evaluation's named-entry meter effects in order. A charge that crosses the allowance (the serial
    /// evaluation stops there, then unwinds through the enclosing named calls' own effects) restores the meter and returns
    /// false: the input is then evaluated serially, which reproduces the stop exactly
    fn replay(&mut self, ev: &[batch::Ev]) -> bool {
        let saved = (self.mirror.c, self.mirror.ep, self.mirror.en);
        for e in ev {
            match e.k {
                batch::EV_EP => { if self.mirror.on { self.mirror.ep += 1; } }
                batch::EV_EN => { if self.mirror.on { self.mirror.en += 1; } }
                k => if self.mirror.charge(k, e.n).is_err() {
                    (self.mirror.c, self.mirror.ep, self.mirror.en) = saved;
                    return false;
                }
            }
        }
        true
    }

    /// which inputs `step_inner` evaluates for this candidate (None: it returns before evaluating): the same structure,
    /// redundancy and type checks in the same order (inference is a pure memo, so doing it early changes nothing)
    fn pre_need(&mut self, c: &Cand) -> Option<Vec<bool>> {
        if c.kids.len() > 3 { return None; }
        let size = 1 + c.kids.iter().map(|k| self.rsize(*k)).sum::<usize>();
        let depth = c.kids.iter().map(|k| self.rdepth(*k) + 1).max().unwrap_or(0);
        if size > MAX_NODES || depth > MAX_DEPTH || size > self.max_size { return None; }
        let red = (c.kids.len() == 2 && self.req(c.kids[0], c.kids[1]))
            || c.kids.iter().any(|k| self.rred(*k) || self.is_render(self.rop(*k)));
        if red && self.novelty { return None; }
        let k = self.infer_parts(c.op, &c.kids, self.wk)?;
        let mut expected: Vec<(K, Option<K>)> = Vec::with_capacity(self.kinds_present.len());
        for xk in self.kinds_present.clone() {
            let e = if xk == self.wk { Some(k) } else { self.infer_parts(c.op, &c.kids, xk) };
            expected.push((xk, e));
        }
        Some((0..self.xs.len()).map(|i| self.xs_ok[i] && expected.iter().find(|(xk, _)| *xk == self.xs_kind[i]).and_then(|(_, e)| *e).is_some()).collect())
    }

    /// Generate up to `max` candidates ahead (next_cand's order and pruning). Each comes with the generator state and
    /// skipped count after it. A candidate whose generation read the level being generated ends the batch (it is
    /// regenerated after the commits) unless it is the first. Returns (batch, level exhausted after the batch).
    fn fill(&mut self, g: &mut Gen, max: usize) -> (Vec<(Cand, Gen, i64, Option<Vec<bool>>)>, bool) {
        self.tmp.clear();
        let mut out = Vec::with_capacity(max);
        while out.len() < max {
            let (g0, sk0, t0) = (g.clone(), self.skipped, self.tmp.len());
            self.pf_lvl = g.lvl; self.pf_touch.set(false);
            let c = loop {
                match self.raw_next(g) {
                    None => break None,
                    Some(c) => { if self.typed && self.prune && self.pruned(&c) { self.skipped += 1; continue; } break Some(c); }
                }
            };
            self.pf_lvl = -1;
            if self.pf_touch.get() && !out.is_empty() { *g = g0; self.skipped = sk0; self.tmp.truncate(t0); return (out, false); }
            match c {
                None => return (out, true),
                Some(c) => { let need = self.pre_need(&c); out.push((c, g.clone(), self.skipped, need)); }
            }
        }
        (out, false)
    }

    /// the batch's root evaluations, in parallel on a read-only view (search_batch.rs)
    fn par_eval(&mut self, b: &[(Cand, Gen, i64, Option<Vec<bool>>)]) -> Vec<Option<Vec<Option<batch::PRes>>>> {
        self.par_stats[0] += 1; self.par_stats[1] += b.len() as u64;
        let view = batch::PView::new(self);
        let xs: &[V] = &self.xs;
        let f = |j: usize| -> Option<Vec<Option<batch::PRes>>> {
            let (c, _, _, need) = &b[j];
            let need = need.as_ref()?;
            Some((0..xs.len()).map(|i| if need[i] { view.eval(c.op, &c.kids, &xs[i], i) } else { None }).collect())
        };
        if self.par_threads <= 1 || b.len() <= 1 { return (0..b.len()).map(f).collect(); }
        use rayon::prelude::*;
        batch::pool(self.par_threads).install(|| (0..b.len()).into_par_iter().with_min_len(4).map(f).collect())
    }

    fn raw_next(&mut self, g: &mut Gen) -> Option<Cand> {
        let lvl = g.lvl;
        loop {
            match g.ph {
                Ph::U => {
                    if g.oi >= self.unary.len() { g.to(Ph::M); continue; }
                    let op = self.unary[g.oi];
                    if g.t >= self.tiers.len() { g.next_op(); continue; }
                    let a = self.tiers[g.t];
                    let (cost, ins0) = { let f = &self.first[op as usize]; (f.cost, f.ins[0]) };
                    let src = lvl - cost - a;
                    let lp = self.lv(src);
                    if g.i >= lp.len() { g.t += 1; g.i = 0; continue; }
                    let (p, k) = lp[g.i];
                    g.i += 1;
                    if accepts(ins0, k) && self.adjf(AOp::First(op), 0, CRef::O(p)) == a {
                        return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p)], same: None });
                    }
                }
                Ph::M => {
                    if g.oi >= self.macros.len() { g.to(Ph::B); continue; }
                    let (mk, mc) = (self.macros[g.oi].kind, self.macros[g.oi].cost);
                    let lp = self.lv(lvl - mc);
                    if g.i >= lp.len() { g.next_op(); continue; }
                    let (p, k) = lp[g.i];
                    g.i += 1;
                    if mk == k {
                        let t = self.macros[g.oi].tpl.clone();
                        return Some(self.cand_from_tpl(&t, &[p]));
                    }
                }
                Ph::B => {
                    if g.oi >= self.binary.len() { g.to(Ph::T); continue; }
                    let op = self.binary[g.oi];
                    let (cost, ins0, ins1) = { let f = &self.first[op as usize]; (f.cost, f.ins[0], f.ins[1]) };
                    let rest = lvl - cost;
                    if g.a >= rest { g.next_op(); continue; }
                    let lp = self.lv(g.a);
                    if g.i >= lp.len() { g.a += 1; g.i = 0; g.t = 0; g.j = 0; continue; }
                    let (p, k) = lp[g.i];
                    if !accepts(ins0, k) { g.i += 1; g.t = 0; g.j = 0; continue; }
                    let a1 = self.adjf(AOp::First(op), 0, CRef::O(p));
                    if g.t >= self.tiers.len() { g.i += 1; g.t = 0; g.j = 0; continue; }
                    let a2 = self.tiers[g.t];
                    let b = rest - g.a - a1 - a2;
                    if b < 1 { g.t += 1; g.j = 0; continue; }
                    let lq = self.lv(b);
                    if g.j >= lq.len() { g.t += 1; g.j = 0; continue; }
                    let (q, k2) = lq[g.j];
                    g.j += 1;
                    if accepts(ins1, k2) && self.adjf(AOp::First(op), 1, CRef::O(q)) == a2 {
                        return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p), CRef::O(q)], same: None });
                    }
                }
                Ph::T => {
                    if g.oi >= self.ternary.len() { g.to(Ph::H); continue; }
                    let op = self.ternary[g.oi];
                    let (cost, ins) = { let f = &self.first[op as usize]; (f.cost, [f.ins[0], f.ins[1], f.ins[2]]) };
                    let rest = lvl - cost;
                    if g.a >= rest { g.next_op(); continue; }
                    if g.b >= rest - g.a { g.a += 1; g.b = 0; g.i = 0; g.j = 0; g.t = 0; g.l = 0; continue; }
                    let lp = self.lv(g.a);
                    if g.i >= lp.len() { g.b += 1; g.i = 0; g.j = 0; g.t = 0; g.l = 0; continue; }
                    let (p, k) = lp[g.i];
                    if !accepts(ins[0], k) { g.i += 1; g.j = 0; g.t = 0; g.l = 0; continue; }
                    let a1 = self.adjf(AOp::First(op), 0, CRef::O(p));
                    let lq = self.lv(g.b);
                    if g.j >= lq.len() { g.i += 1; g.j = 0; g.t = 0; g.l = 0; continue; }
                    let (q, k2) = lq[g.j];
                    if !accepts(ins[1], k2) { g.j += 1; g.t = 0; g.l = 0; continue; }
                    let a2 = self.adjf(AOp::First(op), 1, CRef::O(q));
                    if g.t >= self.tiers.len() { g.j += 1; g.t = 0; g.l = 0; continue; }
                    let a3 = self.tiers[g.t];
                    let c = rest - g.a - g.b - a1 - a2 - a3;
                    if c < 1 { g.t += 1; g.l = 0; continue; }
                    let lu = self.lv(c);
                    if g.l >= lu.len() { g.t += 1; g.l = 0; continue; }
                    let (u, k3) = lu[g.l];
                    g.l += 1;
                    if accepts(ins[2], k3) && self.adjf(AOp::First(op), 2, CRef::O(u)) == a3 {
                        return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p), CRef::O(q), CRef::O(u)], same: None });
                    }
                }
                Ph::H => {
                    if self.no_higher || g.oi >= self.higher.len() { let nx = self.after_base(); g.to(nx); continue; }
                    let hi = g.oi as u32;
                    let (fin, fout, cost, arg0) = { let h = &self.higher[g.oi]; (h.fin, h.fout, h.cost, h.args[0]) };
                    let plen = self.pools.get(&(fin, fout)).map(|v| v.len()).unwrap_or(0);
                    if g.i >= plen { g.next_op(); continue; }
                    let (f, fo) = self.pools[&(fin, fout)][g.i];
                    let rest = lvl - cost - fo;
                    if g.t >= self.tiers.len() { g.i += 1; g.t = 0; g.j = 0; continue; }
                    let a = self.tiers[g.t];
                    if rest - a < 0 { g.t += 1; g.j = 0; continue; }
                    let lp = self.lv(rest - a);
                    if g.j >= lp.len() { g.t += 1; g.j = 0; continue; }
                    let (p, k) = lp[g.j];
                    g.j += 1;
                    if accepts(arg0, k) && self.adjf(AOp::Higher(hi), 1, CRef::O(p)) == a {
                        return Some(Cand { op: AOp::Higher(hi), kids: vec![CRef::A(f), CRef::O(p)], same: None });
                    }
                }
                Ph::X => {
                    if g.oi >= self.abstrs.len() {
                        let nx = if self.complete_f { Ph::CF } else if self.complete_t { Ph::CT } else { Ph::Done };
                        g.to(nx); continue;
                    }
                    let rest = lvl - 1;
                    let (arity, obj) = (self.abstrs[g.oi].arity, self.abstrs[g.oi].obj);
                    let t = self.abstrs[g.oi].tpl.clone();
                    match arity {
                        0 => {
                            g.next_op();
                            if rest == 0 { return Some(self.cand_same(obj.unwrap())); }
                        }
                        1 => {
                            let lp = self.lv(rest);
                            if g.i >= lp.len() { g.next_op(); continue; }
                            let (p, _) = lp[g.i];
                            g.i += 1;
                            return Some(self.cand_from_tpl(&t, &[p]));
                        }
                        2 => {
                            if g.a > rest { g.next_op(); continue; }
                            let lp = self.lv(g.a);
                            if g.i >= lp.len() { g.a += 1; g.i = 0; g.j = 0; continue; }
                            let (p, _) = lp[g.i];
                            let lq = self.lv(rest - g.a);
                            if g.j >= lq.len() { g.i += 1; g.j = 0; continue; }
                            let (q, _) = lq[g.j];
                            g.j += 1;
                            return Some(self.cand_from_tpl(&t, &[p, q]));
                        }
                        _ => { g.next_op(); }
                    }
                }
                Ph::CF => {
                    if g.oi >= self.first.len() { let nx = if self.complete_t { Ph::CT } else { Ph::Done }; g.to(nx); continue; }
                    let op = g.oi as u32;
                    let (cost, ins) = { let f = &self.first[g.oi]; (f.cost, f.ins.clone()) };
                    let rest = lvl - cost;
                    match ins.len() {
                        2 => {
                            if !(ins[1] == K::Any || ins[1] == K::List) { g.next_op(); continue; }
                            let a2 = self.adj_input(AOp::First(op), 1);
                            if g.a > rest { g.next_op(); continue; }
                            let lp = self.lv(g.a);
                            if g.i >= lp.len() { g.a += 1; g.i = 0; continue; }
                            let (p, k) = lp[g.i];
                            g.i += 1;
                            if accepts(ins[0], k) && g.a + self.adjf(AOp::First(op), 0, CRef::O(p)) + a2 == rest {
                                let x = self.mk_tmp(AOp::Input, vec![]);
                                return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p), x], same: None });
                            }
                        }
                        3 => {
                            if !(ins[2] == K::Any || ins[2] == K::List) { g.next_op(); continue; }
                            let a3 = self.adj_input(AOp::First(op), 2);
                            if g.a > rest { g.next_op(); continue; }
                            if g.b > rest - g.a { g.a += 1; g.b = 0; g.i = 0; g.j = 0; continue; }
                            let lp = self.lv(g.a);
                            if g.i >= lp.len() { g.b += 1; g.i = 0; g.j = 0; continue; }
                            let (p, k) = lp[g.i];
                            if !accepts(ins[0], k) { g.i += 1; g.j = 0; continue; }
                            let a1 = self.adjf(AOp::First(op), 0, CRef::O(p));
                            let lq = self.lv(g.b);
                            if g.j >= lq.len() { g.i += 1; g.j = 0; continue; }
                            let (q, k2) = lq[g.j];
                            g.j += 1;
                            if accepts(ins[1], k2) && g.a + g.b + a1 + self.adjf(AOp::First(op), 1, CRef::O(q)) + a3 == rest {
                                let x = self.mk_tmp(AOp::Input, vec![]);
                                return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p), CRef::O(q), x], same: None });
                            }
                        }
                        _ => { g.next_op(); }
                    }
                }
                Ph::CT => {
                    if g.oi >= self.first.len() { g.to(Ph::Done); continue; }
                    let op = g.oi as u32;
                    let (cost, ins) = { let f = &self.first[g.oi]; (f.cost, f.ins.clone()) };
                    let rest = lvl - cost;
                    if rest < 0 { g.next_op(); continue; }
                    match ins.len() {
                        2 => {
                            let lp = self.lv(rest);
                            if g.i >= lp.len() { g.next_op(); continue; }
                            let (p, k) = lp[g.i];
                            if !accepts(ins[0], k) { g.i += 1; g.j = 0; continue; }
                            let lq = self.lv(0);
                            if g.j >= lq.len() { g.i += 1; g.j = 0; continue; }
                            let (q, k2) = lq[g.j];
                            g.j += 1;
                            if accepts(ins[1], k2) { return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p), CRef::O(q)], same: None }); }
                        }
                        3 => {
                            if g.a > rest { g.next_op(); continue; }
                            let b = rest - g.a;
                            let lp = self.lv(g.a);
                            if g.i >= lp.len() { g.a += 1; g.i = 0; g.j = 0; g.l = 0; continue; }
                            let (p, k) = lp[g.i];
                            if !accepts(ins[0], k) { g.i += 1; g.j = 0; g.l = 0; continue; }
                            let lq = self.lv(b);
                            if g.j >= lq.len() { g.i += 1; g.j = 0; g.l = 0; continue; }
                            let (q, k2) = lq[g.j];
                            if !accepts(ins[1], k2) { g.j += 1; g.l = 0; continue; }
                            let lu = self.lv(0);
                            if g.l >= lu.len() { g.j += 1; g.l = 0; continue; }
                            let (u, k3) = lu[g.l];
                            g.l += 1;
                            if accepts(ins[2], k3) {
                                return Some(Cand { op: AOp::First(op), kids: vec![CRef::O(p), CRef::O(q), CRef::O(u)], same: None });
                            }
                        }
                        _ => { g.next_op(); }
                    }
                }
                Ph::Done => return None,
            }
        }
    }

    // ---------------------------------------------------------------------------------------------- one candidate
    /// ResumableEnumerator._step (mode Slice) or Enumerator._try (mode Run), with work-mode charges.
    fn step(&mut self, py: Python<'_>, c: Cand, lvl: i64, mode: Mode, pre: Option<Vec<Option<batch::PRes>>>) -> Result<(), Stop> {
        self.step_inner(py, c, lvl, mode, pre)?;
        self.mirror.candidate()                                    // v7 (in run mode, defer > 0)
    }

    /// `pre` (PARALLEL-C): the inputs' root evaluations done ahead (None in a slot: evaluate here)
    fn step_inner(&mut self, py: Python<'_>, c: Cand, lvl: i64, mode: Mode, mut pre: Option<Vec<Option<batch::PRes>>>) -> Result<(), Stop> {
        if mode == Mode::Slice { self.generated += 1; }
        self.mirror.charge(C_GEN, 1)?;
        let ex0 = self.mirror.c[C_EXE];
        // _try_fast: structure (size, depth, redundancy, type); rejections are not executed
        if c.kids.len() > 3 { return Ok(()); }
        let size = 1 + c.kids.iter().map(|k| self.rsize(*k)).sum::<usize>();
        let depth = c.kids.iter().map(|k| self.rdepth(*k) + 1).max().unwrap_or(0);
        if size > MAX_NODES || depth > MAX_DEPTH || size > self.max_size { return Ok(()); }
        let red = (c.kids.len() == 2 && self.req(c.kids[0], c.kids[1]))
            || c.kids.iter().any(|k| self.rred(*k) || self.is_render(self.rop(*k)));
        if red && self.novelty { return Ok(()); }
        let k = match self.infer_parts(c.op, &c.kids, self.wk) { Some(k) => k, None => return Ok(()) };
        // pulsar.evaluate_dumps
        let mut expected: Vec<(K, Option<K>)> = Vec::with_capacity(self.kinds_present.len());
        for xk in self.kinds_present.clone() {
            let e = if xk == self.wk { Some(k) } else { self.infer_parts(c.op, &c.kids, xk) };
            expected.push((xk, e));
        }
        let xs = self.xs.clone();
        let m = xs.len();
        let (mut vals, mut visits, mut dumps) = (Vec::with_capacity(m), Vec::with_capacity(m), Vec::with_capacity(m));
        // PARALLEL-C, compact mode: the value-store encodings computed ahead (exact encoding, its hash, holds a record)
        let mut encs: Vec<Option<(Vec<u8>, u64, bool)>> = if pre.is_some() && self.compact { (0..m).map(|_| None).collect() } else { vec![] };
        let mut undefined = vec![false; m];
        for i in 0..m {
            let exp = if self.xs_ok[i] { expected.iter().find(|(xk, _)| *xk == self.xs_kind[i]).and_then(|(_, e)| *e) } else { None };
            let exp = match exp {
                None => { vals.push(None); visits.push(0); dumps.push(UNDEF_DUMP.to_string()); undefined[i] = true; continue; }
                Some(e) => e,
            };
            let fuel0 = fuel_limit(); let mut fuel = fuel0;
            let mut pr = pre.as_mut().and_then(|p| p.get_mut(i).and_then(|x| x.take()));
            if let Some(p) = &pr {
                if !p.ev.is_empty() && !self.replay(&p.ev) { pr = None; }
            }
            let got = match pr {
                Some(pr) => {
                    self.native_calls += pr.nc; self.strict_rejects += pr.sr; self.named_calls += pr.nm; fuel = pr.fuel;
                    if let Some(e) = pr.enc { encs[i] = Some(e); }
                    pr.out
                }
                None => {
                    if pre.is_some() { self.par_stats[4] += 1; }
                    self.eval_root(py, c.op, &c.kids, &xs[i], i, &mut fuel)
                }
            };
            match got {
                Ok((y, d)) => {
                    visits.push(fuel0 - fuel);
                    if kind(&y) != exp { dumps.push(UNDEF_DUMP.to_string()); undefined[i] = true; } else { dumps.push(d.unwrap_or_default()); }
                    vals.push(Some(y));
                }
                Err(e) => {
                    if let Some(k) = e.cls.strip_prefix("__EXH__") { return Err(Stop::Exh(k.parse().unwrap())); }
                    if !err_caught(py, &e) { return Err(Stop::Py(to_pyerr(py, e))); }
                    vals.push(None); visits.push(0); dumps.push(UNDEF_DUMP.to_string()); undefined[i] = true;
                }
            }
        }
        // work mode: pulsar.evaluate charges visits_logical (checked), then visits_actual (recorded)
        let logical: i64 = visits.iter().sum();
        if self.debug.is_some() { let d = self.cand_to_py(py, &c)?.str()?.to_string(); let g = self.generated; self.debug.as_mut().unwrap().push((g, d, logical)); }
        self.visits_total += logical as u64;
        self.mirror.charge(C_VIS, logical)?;
        if self.mirror.on {
            let mut cached = 0i64;
            for kid in &c.kids {
                if let CRef::O(o) = kid {
                    if let Some(ent) = self.cache(*o) {
                        for (j, cv) in visits.iter().enumerate().take(ent.len()) { if *cv != 0 { cached += ent.visit(j); } }
                    }
                }
            }
            self.mirror.va += (logical - cached).max(0);
        }
        self.n += 1;
        // behaviour key: the serialized outputs (Full) or their canonical value ids (compact; the undefined marker is the
        // canonical id of {"__undefined__": true}, whose serialization it shares in the reference)
        let (key, ids): (BKey, Option<Vec<u32>>) = if self.compact {
            let mut ids = Vec::with_capacity(m);
            let mut kc = Vec::with_capacity(m);
            for i in 0..m {
                let id = match (&vals[i], encs.get_mut(i).and_then(|e| e.take())) {
                    (Some(y), Some((enc, h, rec))) => self.vs.intern_enc(y, &enc, h, rec),
                    (Some(y), None) => self.vs.intern(y),
                    (None, _) => ERR_ID,
                };
                ids.push(id);
                kc.push(if undefined[i] { self.undef_c } else { self.vs.canon(id) });
            }
            (BKey::I(Rc::from(kc)), Some(ids))
        } else {
            let mut s = String::with_capacity(2 + dumps.iter().map(|d| d.len() + 1).sum::<usize>()); s.push('['); s.push_str(&dumps.join(",")); s.push(']');
            (BKey::S(Rc::from(s.as_str())), None)
        };
        let kelem = |i: usize| -> u32 { if let BKey::I(k) = &key { k[i] } else { 0 } };
        let kix = self.seen.find(&key);
        let prev = kix.map(|e| self.seen.lvl(e));
        let is_new = prev.is_none();
        // _observe: typed fine kind (new behaviours), hit, trace (new behaviours)
        let mut fk = 0u32;
        let out_defined = |i: usize| -> Option<&V> { if undefined[i] { None } else { vals[i].as_ref() } };
        if self.typed && is_new {
            let mut ks: Vec<String> = vec![];
            for i in 0..m {
                let s = match out_defined(i) { None => "undefined".to_string(), Some(v) => fine_kind(v, 0) };
                if !ks.contains(&s) { ks.push(s); }
            }
            let s = if self.s2v2 && ks.len() > 1 && ks.iter().any(|x| x == "list") {
                let rest: Vec<&String> = ks.iter().filter(|x| *x != "list").collect();
                if rest.len() == 1 && rest[0].starts_with("list<") { rest[0].clone() } else { "mixed".to_string() }
            } else if ks.len() == 1 { ks[0].clone() } else { "mixed".to_string() };
            fk = self.fk_id(s);
        }
        let hit = match (&key, &self.ytids) {
            (BKey::I(k), Some(t)) => k.len() == t.len() && k.iter().zip(t).all(|(a, b)| a == b),
            (BKey::S(k), _) => self.ykey.as_deref() == Some(&**k),
            _ => false,
        };
        if self.tracing && is_new {
            self.t_new += 1;
            let mut mask = 0u64;
            for (i, yd) in self.yd.iter().enumerate().take(m) {
                let undef = match out_defined(i) { None => true, Some(V::Rec(r)) => r.get("__undefined__").is_some_and(py_truthy), _ => false };
                let same = if self.compact { self.ytids.as_ref().is_some_and(|t| t.get(i) == Some(&kelem(i))) } else { dumps[i] == *yd };
                if undef { self.t_undef += 1; } else if same { mask |= 1u64 << i; }
            }
            let pc = mask.count_ones() as usize;
            if pc < self.t_hist.len() { self.t_hist[pc] += 1; }
            if mask != 0 && !self.t_mask_set.contains(&mask) {
                if self.t_masks.len() < MASK_CAP {
                    self.t_mask_set.insert(mask);
                    self.t_masks.push((mask, u32::MAX, lvl, self.generated));
                } else {
                    self.t_discarded += 1;
                    if self.t_cap_at.is_none() { self.t_cap_at = Some(self.generated); }
                }
            }
        }
        // keep (new behaviour) or relocate (known behaviour at a cheaper level)
        match prev {
            Some(l) => {
                if lvl < l {
                    if c.same.is_some() { self.mutated_old = true; }
                    let o = self.new_obj_from_cand(&c);
                    self.seen.set_lvl(kix.unwrap(), lvl);
                    self.push_level(lvl, o, k);
                    self.set_cache(o, &vals, &visits, &ids);
                }
            }
            None => {
                if c.same.is_some() { self.mutated_old = true; }
                let o = self.new_obj_from_cand(&c);
                let ke = self.seen.add(&key, lvl);
                self.push_level(lvl, o, k);
                let ok = !(0..m).any(|i| match out_defined(i) { None => true, Some(V::Rec(r)) => r.get("__undefined__").is_some_and(py_truthy), _ => false });
                let distinct2 = if self.compact { (1..m).any(|i| kelem(i) != kelem(0)) } else { dumps.iter().any(|d| *d != dumps[0]) };
                let novel = ok && m > 1 && distinct2;
                self.set_cache(o, &vals, &visits, &ids);
                let ob = &mut self.objs[o as usize];
                ob.fk = fk;
                ob.key = ke;
                self.trials.push((self.n, o, ok, novel));
                if self.tracing {
                    if let Some(last) = self.t_masks.last_mut() { if last.1 == u32::MAX { last.1 = o; } }
                }
            }
        }
        // _try wrapper: an executed candidate is enumerator work (executions reset)
        self.mirror.charge(C_EXD, 1)?;
        if self.mirror.on { self.mirror.c[C_EXE] = ex0; }
        if mode == Mode::Slice && hit {
            let prog = self.cand_to_py(py, &c)?;
            let f = match &self.fits_cb { Some(f) => f.clone_ref(py).into_bound(py), None => return Err(Stop::Py(PyRuntimeError::new_err("not armed"))) };
            let r = self.sync_call(py, &f, PyTuple::new(py, [prog])?)?;
            if r.is_truthy()? {
                let mut kids = vec![];
                let anode = match c.same {
                    Some(o) => self.objs[o as usize].node,
                    None => {
                        for kd in &c.kids { kids.push(self.intern_ref(*kd)); }
                        self.intern(c.op, kids)
                    }
                };
                self.found = Some(anode);
            }
        }
        Ok(())
    }

    /// the reference's serialized behaviour key of a kept program (for trial signatures)
    fn key_string(&self, k: &BKey) -> String {
        match k {
            BKey::S(s) => s.to_string(),
            BKey::I(ids) => {
                let parts: Vec<String> = ids.iter().map(|c| if *c == self.undef_c { UNDEF_DUMP.to_string() } else { dump(&self.vs.canon_value(*c)).unwrap_or_default() }).collect();
                format!("[{}]", parts.join(","))
            }
        }
    }

    fn intern_ref(&mut self, r: CRef) -> u32 {
        match r {
            CRef::O(o) => self.objs[o as usize].node,
            CRef::A(a) => a,
            CRef::T(t) => {
                let (op, kids) = { let tn = &self.tmp[t as usize]; (tn.op, tn.kids.clone()) };
                let ks: Vec<u32> = kids.into_iter().map(|k| self.intern_ref(k)).collect();
                self.intern(op, ks)
            }
        }
    }

    fn push_level(&mut self, lvl: i64, o: u32, k: K) {
        let l = lvl as usize;
        while self.levels.len() <= l { self.levels.push(vec![]); }
        self.levels[l].push((o, k));
    }

    fn load_meter(&mut self, py: Python<'_>, meter: MeterArg<'_>) -> PyResult<()> {
        match meter {
            None => { self.mirror.on = false; self.mirror.dict = None; }
            Some((d, urate, scale, limit, check, cand)) => {
                if urate.len() != 7 { return Err(PyRuntimeError::new_err("units_rate")); }
                self.mirror.on = true;
                self.mirror.dict = Some(d.unbind());
                for k in 0..7 { self.mirror.urate[k] = urate[k] as i128; }
                self.mirror.scale = scale as i128;
                self.mirror.limit = limit.map(|l| l as i128);
                self.mirror.check = check;
                self.mirror.cand = cand;
                self.mirror.load(py)?;
            }
        }
        Ok(())
    }

    fn finish(&mut self, py: Python<'_>, r: Result<(), Stop>) -> PyResult<Option<String>> {
        self.mirror.store(py)?;
        match r {
            Ok(()) => Ok(None),
            Err(Stop::Exh(k)) => Ok(Some(stop_label(k))),
            Err(Stop::Py(e)) => Err(e),
        }
    }

    fn parse_tpl(&mut self, p: &Bound<'_, PyAny>, fill: bool) -> PyResult<Tpl> {
        let l = p.downcast::<PyList>()?;
        if l.is_empty() { return Err(PyRuntimeError::new_err("program shape")); }
        let name: String = l.get_item(0)?.extract()?;
        if fill && l.len() == 1 && name.starts_with('#') {
            let i: usize = name[1..].parse().map_err(|_| PyRuntimeError::new_err("hole"))?;
            return Ok(Tpl::Hole(i));
        }
        if !fill && l.len() == 1 && name == "input" { return Ok(Tpl::Ident); }
        let op = self.op_of_name(&name, l.len() - 1);
        if !fill {
            if let AOp::Higher(_) = op {
                if l.len() < 2 { return Err(PyRuntimeError::new_err("higher-order arity")); }
                let f = self.intern_py(&l.get_item(1)?)?;
                let mut kids = vec![];
                for i in 2..l.len() { kids.push(self.parse_tpl(&l.get_item(i)?, fill)?); }
                return Ok(Tpl::HNode(op, f, kids));
            }
        }
        let mut kids = vec![];
        for i in 1..l.len() { kids.push(self.parse_tpl(&l.get_item(i)?, fill)?); }
        Ok(Tpl::Node(op, kids))
    }
}

pub(crate) type MeterArg<'py> = Option<(Bound<'py, PyDict>, Vec<i64>, i64, Option<i64>, bool, bool)>;

#[pymethods]
impl Search {
    /// first: [(name, input kinds, output kind, function, native allowed, strict wrapper, numeric-list op)];
    /// higher: [(name, fin, fout, arg kinds, output kind, strict wrapper, row op)]; train: the world's inputs; key0: the
    /// seen key of the input; pools: {(fin, fout): [(program, level)]}.
    #[new]
    #[pyo3(signature = (first, higher, train, key0, pools, max_size=48, no_higher=false, compact=false))]
    fn new(first: Vec<(String, Vec<String>, String, PyObject, bool, bool, bool, Option<(Bound<'_, PyAny>, Vec<(String, Bound<'_, PyAny>, String, String)>)>, bool)>, higher: Vec<(String, String, String, Vec<String>, String, bool, bool)>,
           train: &Bound<'_, PyList>, key0: String, pools: &Bound<'_, PyDict>, max_size: usize, no_higher: bool, compact: bool) -> PyResult<Self> {
        let mut first = first;
        first.sort_by(|a, b| a.0.cmp(&b.0));
        let mut higher = higher;
        higher.sort_by(|a, b| a.0.cmp(&b.0));
        let mut fops = vec![];
        let mut names: Map<String, AOp> = Map::new();
        let mut named_src = vec![];
        for (name, ins, out, f, nat, strict, nl, named, kn) in first {
            names.insert(name.clone(), AOp::First(fops.len() as u32));
            let native = if nat { native_op(&name) } else { None };
            named_src.push(named);
            let knative = kn && native_op(&name).is_some();
            fops.push(FOp { render: name == "render", name, ins: ins.iter().map(|s| kind_of(s)).collect(), out: kind_of(&out), native, py: f, strict, nl, cost: 1, named: None, knative });
        }
        let mut hops = vec![];
        for (name, fin, fout, args, out, strict, row) in higher {
            let hx = hx_of(&name).ok_or_else(|| PyRuntimeError::new_err(format!("no native implementation of {name}")))?;
            names.insert(name.clone(), AOp::Higher(hops.len() as u32));
            hops.push(HOp { name, fin: kind_of(&fin), fout: kind_of(&fout), args: args.iter().map(|s| kind_of(s)).collect(), out: kind_of(&out), hx, strict, row, cost: 1 });
        }
        let by = |n: usize| fops.iter().enumerate().filter(|(_, f)| f.ins.len() == n).map(|(i, _)| i as u32).collect::<Vec<_>>();
        let (unary, binary, ternary) = (by(1), by(2), by(3));
        let mut xs = vec![]; let mut xs_ok = vec![]; let mut xs_kind = vec![];
        for x in train.iter() {
            match from_py(&x) {
                Ok(v) => { let ok = bounded(&v, 0).is_ok(); xs_kind.push(kind(&v)); xs_ok.push(ok); xs.push(v); }
                Err(_) => { xs_ok.push(false); xs_kind.push(K::Null); xs.push(V::Null); }
            }
        }
        if xs.is_empty() { return Err(PyRuntimeError::new_err("no inputs")); }
        let wk = xs_kind[0];
        let mut kinds_present = vec![];
        for (k, ok) in xs_kind.iter().zip(&xs_ok) { if *ok && !kinds_present.contains(k) { kinds_present.push(*k); } }
        let m = xs.len();
        let mut s = Search {
            first: fops, higher: hops, unknown: vec![], names, unary, binary, ternary, arena: Arena::default(), akind: vec![],
            objs: vec![], okp: vec![], cm: m, n_caches: 0,
            caches: if compact { Caches::Packed { ids: vec![], visits: vec![] } } else { Caches::Full { vals: vec![], visits: vec![] } },
            tmp: vec![], levels: vec![],
            seen: if compact { Keys::I { m, pool: vec![], lvl: vec![], tab: IdTab::default() } } else { Keys::S { map: Map::new(), keys: vec![], lvl: vec![] } },
            compact, vs: VStore::default(), ytids: None, undef_c: 0, pools: Map::new(), xs: Rc::new(xs), xs_ok, xs_kind,
            kinds_present, wk, max_size, no_higher, tiers: vec![0], adj: Map::new(), unused: 0, macros: vec![], abstrs: vec![],
            factorial: false, complete_f: false, complete_t: false, typed: false, prune: false, novelty: true, s2v2: false, tracing: false,
            configured: false, ykey: None, yd: vec![], fits_cb: None, generated: 0, n: 0, done: 0, cur: 1, gen: None, rgen: None,
            found: None, trials: vec![], fks: vec![String::new()], fk_ids: Map::new(), t_new: 0, t_undef: 0, t_hist: vec![],
            t_masks: vec![], t_mask_set: Default::default(), t_discarded: 0, t_cap_at: None,
            mirror: Mirror { on: false, c: [0; 7], va: 0, ep: 0, en: 0, urate: [0; 7], scale: 1, limit: None, check: false, cand: false, dict: None },
            native_calls: 0, fallback_calls: 0, visits_total: 0, named_calls: 0, strict_rejects: 0, skipped: 0, named_kernel: false, named_kstrict: false, in_named: 0, abort_flag: false, lib_depth: 0, debug: None,
            ys_v: vec![], par_batch: 0, par_threads: 1, pf_lvl: -1, pf_touch: std::cell::Cell::new(false), mutated_old: false, par_stats: [0; 5], par_ns: [0; 2], par_commit_ns: Rc::new(std::cell::Cell::new(0)),
        };
        for (i, src) in named_src.into_iter().enumerate() {
            if let Some((body, lib)) = src {
                let b = s.intern_py(&body)?;
                let size_ok = s.size_ok(b);
                let mut lm = Map::new();
                for (n, prog, ik, ok) in lib {
                    let pb = s.intern_py(&prog)?;
                    lm.insert(n, (pb, kind_of(&ik), kind_of(&ok)));
                }
                s.first[i].named = Some(Rc::new(Named { body: b, size_ok, lib: lm }));
            }
        }
        let ident = s.intern(AOp::Input, vec![]);
        let ident_vals: Vec<Option<V>> = s.xs.iter().map(|v| Some(v.clone())).collect();
        let ident_ids: Option<Vec<u32>> = if compact { Some(s.xs.clone().iter().map(|v| s.vs.intern(v)).collect()) } else { None };
        let mut undef = OMap::new(); undef.insert("__undefined__".to_string(), V::Bool(true));
        if compact { let u = s.vs.intern(&V::Rec(undef)); s.undef_c = s.vs.canon(u); }
        let o0 = s.push_obj(ident, &[]);
        s.set_cache(o0, &ident_vals, &vec![1; m], &ident_ids);
        s.push_level(0, 0, wk);
        // the input's key: Python's dump(outputs(IDENT, train)) (Full) or, compact, the same per input: undefined where
        // the input fails its bound check, else the input's canonical id
        let key_obj = if compact {
            let kc: Vec<u32> = (0..m).map(|i| if s.xs_ok[i] { s.vs.canon(ident_ids.as_ref().unwrap()[i]) } else { s.undef_c }).collect();
            BKey::I(Rc::from(kc))
        } else { BKey::S(Rc::from(key0.as_str())) };
        s.seen.add(&key_obj, 0);
        for (key, items) in pools.iter() {
            let key = key.downcast::<PyTuple>()?;
            let (fin, fout) = (kind_of(&key.get_item(0)?.extract::<String>()?), kind_of(&key.get_item(1)?.extract::<String>()?));
            let mut v = vec![];
            for it in items.downcast::<PyList>()?.iter() {
                let it = it.downcast::<PyTuple>()?;
                let id = s.intern_py(&it.get_item(0)?)?;
                v.push((id, it.get_item(1)?.extract::<i64>()?));
            }
            s.pools.insert((fin, fout), v);
        }
        Ok(s)
    }

    /// Generation rules. variant: 'resumable' | 'contextual' | 'factorial' | 'complete' | 'typed' | 'complete_typed'.
    /// op_cost {name: levels}; adj [(op, slot, child root, levels)]; unused; macros [(kind, body, cost)];
    /// abstractions [(body, arity)]; prune (typed construction pruning), novelty (the redundancy rule: prune == 'novelty'),
    /// s2 ('v1' | 'v2'), tracing.
    #[pyo3(signature = (variant, op_cost, adj, unused, macros, abstractions, prune, novelty, s2, tracing))]
    fn configure(&mut self, variant: &str, op_cost: &Bound<'_, PyDict>, adj: Vec<(String, u32, String, i64)>, unused: i64,
                 macros: Vec<(String, Bound<'_, PyAny>, i64)>, abstractions: Vec<(Bound<'_, PyAny>, usize)>, prune: bool, novelty: bool, s2: &str, tracing: bool) -> PyResult<()> {
        if self.configured { return Err(PyRuntimeError::new_err("configure once")); }
        let (contextual, factorial, complete_f, typed, complete_t) = match variant {
            "resumable" => (false, false, false, false, false),
            "contextual" => (true, false, false, false, false),
            "factorial" => (true, true, false, false, false),
            "complete" => (true, true, true, false, false),
            "typed" => (false, false, false, true, false),
            "complete_typed" => (false, false, false, true, true),
            _ => return Err(PyRuntimeError::new_err("unknown variant")),
        };
        self.factorial = factorial; self.complete_f = complete_f; self.typed = typed; self.complete_t = complete_t;
        self.prune = prune; self.novelty = novelty; self.s2v2 = s2 == "v2"; self.tracing = tracing;
        for (k, v) in op_cost.iter() {
            let name: String = k.extract()?;
            let c: i64 = v.extract()?;
            if let Some(op) = self.names.get(&name) {
                match op { AOp::First(i) => self.first[*i as usize].cost = c, AOp::Higher(i) => self.higher[*i as usize].cost = c, _ => {} }
            }
        }
        self.unused = if contextual { unused } else { 0 };
        if contextual && (!adj.is_empty() || unused != 0) {
            let mut t: Vec<i64> = vec![0, 1, 2, unused];
            t.sort(); t.dedup();
            self.tiers = t;
            for (op, slot, root, a) in adj {
                let po = self.op_of_name(&op, 1);
                let ro = if root == "input" { AOp::Input } else { self.op_of_name(&root, 1) };
                let key = (self.root_id(po), slot, self.root_id(ro));
                self.adj.insert(key, a);
            }
        } else {
            self.tiers = vec![0];
        }
        for (mk, body, cost) in macros {
            let tpl = self.parse_tpl(&body, false)?;
            self.macros.push(Macro { kind: kind_of(&mk), cost, tpl: Rc::new(tpl) });
        }
        if factorial {
            for (body, arity) in abstractions {
                let tpl = self.parse_tpl(&body, true)?;
                let obj = if arity == 0 { let a = self.intern_py(&body)?; Some(self.obj_tree(a)) } else { None };
                self.abstrs.push(Abstr { arity, tpl: Rc::new(tpl), obj });
            }
        }
        self.configured = true;
        Ok(())
    }

    /// ResumableEnumerator.arm (+ TracingEnumerator / TypedEnumerator): target key, target dumps per distinct visible
    /// input, the input's fine kind, and the fit check `fits(program) -> bool` (schedule.fits on the visible cases).
    #[pyo3(signature = (ykey, yd, fk_ident, fits, ys=None))]
    fn arm(&mut self, ykey: String, yd: Vec<String>, fk_ident: Option<String>, fits: PyObject, ys: Option<Vec<Bound<'_, PyAny>>>) -> PyResult<()> {
        self.ys_v = ys.as_ref().map(|v| v.iter().map(|y| from_py(y).ok()).collect()).unwrap_or_default();
        if self.compact {
            // canonical ids of the target outputs (the per-input parts of ykey); a target that is not a kernel value can
            // never equal a candidate's output, so it gets an id no value has
            let ys = ys.ok_or_else(|| PyRuntimeError::new_err("compact mode needs the target outputs"))?;
            let mut t = vec![];
            for y in ys { t.push(match from_py(&y) { Ok(v) => { let id = self.vs.intern(&v); self.vs.canon(id) } Err(_) => u32::MAX - 1 }); }
            self.ytids = Some(t);
        }
        self.ykey = Some(ykey);
        self.t_hist = vec![0; yd.len() + 1];
        self.yd = yd;
        if let Some(s) = fk_ident { let id = self.fk_id(s); self.objs[0].fk = id; }
        self.fits_cb = Some(fits);
        self.cur = 1; self.gen = None; self.done = 0; self.generated = 0; self.found = None;
        self.t_new = 0; self.t_undef = 0; self.t_masks.clear(); self.t_mask_set.clear(); self.t_discarded = 0; self.t_cap_at = None;
        Ok(())
    }

    /// ResumableEnumerator.slice. Returns (found program or None, exhausted counter or None). `t0`: the slice's start
    /// on the virtual clock (virtual=True) — otherwise the real clock is used. meter: (meter.c, units_rate in COUNTERS
    /// order, SCALE, allowance limit in units or None, per-charge allowance check) or None.
    #[pyo3(signature = (cands, seconds, max_level, t0, virtual_clock, meter))]
    fn slice<'py>(&mut self, py: Python<'py>, cands: Option<i64>, seconds: Option<f64>, max_level: i64, t0: f64, virtual_clock: bool,
                  meter: MeterArg<'py>) -> PyResult<(Option<Bound<'py, PyAny>>, Option<String>)> {
        if let Some(a) = self.found { return Ok((Some(self.to_py_node(py, a)?), None)); }
        self.load_meter(py, meter)?;
        let start = Instant::now();
        let g0 = self.generated;
        let mut r: Result<(), Stop> = Ok(());
        let pb = self.par_batch;
        'outer: while self.cur <= max_level {
            let mut g = self.gen.take().unwrap_or_else(|| Gen::new(self.cur));
            if pb > 0 {
                // PARALLEL-C: the same loop over batches; the stop checks run before every commit as before
                loop {
                    if let Some(c) = cands { if self.generated - g0 >= c { self.gen = Some(g); break 'outer; } }
                    if let Some(s) = seconds {
                        let el = if virtual_clock { self.mirror.seconds() - t0 } else { start.elapsed().as_secs_f64() };
                        if el >= s { self.gen = Some(g); break 'outer; }
                    }
                    let room = match cands { Some(c) => ((c - (self.generated - g0)).max(1) as usize).min(pb), None => pb };
                    let tq = Instant::now();
                    let (b, exhausted) = self.fill(&mut g, room);
                    if b.is_empty() { break; }
                    let n = b.len();
                    let te = Instant::now();
                    let pre = self.par_eval(&b);
                    let tc = Instant::now();
                    self.par_ns[0] += (te - tq).as_nanos() as u64; self.par_ns[1] += (tc - te).as_nanos() as u64;
                    let _commit = NsGuard(tc, self.par_commit_ns.clone());
                    let mut last: Option<(Gen, i64)> = None;
                    let mut truncated = false;
                    for (j, ((c, gj, skj, _), pr)) in b.into_iter().zip(pre).enumerate() {
                        if j > 0 {
                            let stop = cands.is_some_and(|c| self.generated - g0 >= c) || seconds.is_some_and(|s| {
                                let el = if virtual_clock { self.mirror.seconds() - t0 } else { start.elapsed().as_secs_f64() };
                                el >= s
                            });
                            if stop {
                                let (gl, skl) = last.take().unwrap();
                                self.skipped = skl; self.gen = Some(gl);
                                self.par_stats[3] += (n - j) as u64;
                                break 'outer;
                            }
                        }
                        let lvl = self.cur;
                        self.mutated_old = false;
                        self.par_stats[2] += 1;
                        let res = self.step(py, c, lvl, Mode::Slice, pr);
                        if let Err(e) = res { r = Err(e); self.skipped = skj; self.gen = Some(gj); self.par_stats[3] += (n - j - 1) as u64; break 'outer; }
                        if self.found.is_some() { self.skipped = skj; self.gen = Some(gj); self.par_stats[3] += (n - j - 1) as u64; break 'outer; }
                        if self.mutated_old && j + 1 < n {
                            g = gj; self.skipped = skj; truncated = true;
                            self.par_stats[3] += (n - j - 1) as u64;
                            break;
                        }
                        last = Some((gj, skj));
                    }
                    if exhausted && !truncated { break; }
                }
                self.done = self.cur;
                self.cur += 1;
                self.gen = None;
                continue;
            }
            loop {
                if let Some(c) = cands { if self.generated - g0 >= c { self.gen = Some(g); break 'outer; } }
                if let Some(s) = seconds {
                    let el = if virtual_clock { self.mirror.seconds() - t0 } else { start.elapsed().as_secs_f64() };
                    if el >= s { self.gen = Some(g); break 'outer; }
                }
                match self.next_cand(&mut g) {
                    None => break,
                    Some(c) => {
                        let lvl = self.cur;
                        if let Err(e) = self.step(py, c, lvl, Mode::Slice, None) { r = Err(e); self.gen = Some(g); break 'outer; }
                        if self.found.is_some() { self.gen = Some(g); break 'outer; }
                    }
                }
            }
            self.done = self.cur;
            self.cur += 1;
            self.gen = None;
        }
        let ex = self.finish(py, r)?;
        let f = match (self.found, &ex) { (Some(a), None) => Some(self.to_py_node(py, a)?), _ => None };
        Ok((f, ex))
    }

    /// Enumerator.run's level loop: begin level `lvl` with a fresh generator (a resumed run re-traverses it).
    fn run_begin(&mut self, lvl: i64) { self.rgen = Some(Gen::new(lvl)); }

    /// Up to n candidates of the run generator (Enumerator._try, no stop rule). Returns (level exhausted, exhausted counter).
    #[pyo3(signature = (n, meter))]
    fn run_batch<'py>(&mut self, py: Python<'py>, n: i64, meter: MeterArg<'py>) -> PyResult<(bool, Option<String>)> {
        self.load_meter(py, meter)?;
        let mut g = self.rgen.take().ok_or_else(|| PyRuntimeError::new_err("run_begin first"))?;
        let lvl = g.lvl;
        let mut r: Result<(), Stop> = Ok(());
        let mut exhausted = false;
        let pb = self.par_batch;
        if pb > 0 {
            // PARALLEL-C: up to n candidates in batches; a stop leaves the generator after the last committed candidate
            let mut done = 0i64;
            'run: while done < n {
                let (b, exh) = self.fill(&mut g, ((n - done) as usize).min(pb));
                if b.is_empty() { exhausted = true; break; }
                let k = b.len();
                let pre = self.par_eval(&b);
                let mut truncated = false;
                for (j, ((c, gj, skj, _), pr)) in b.into_iter().zip(pre).enumerate() {
                    self.mutated_old = false;
                    self.par_stats[2] += 1;
                    if let Err(e) = self.step(py, c, lvl, Mode::Run, pr) {
                        r = Err(e); g = gj; self.skipped = skj; self.par_stats[3] += (k - j - 1) as u64;
                        break 'run;
                    }
                    done += 1;
                    if self.mutated_old && j + 1 < k {
                        g = gj; self.skipped = skj; truncated = true; self.par_stats[3] += (k - j - 1) as u64;
                        break;
                    }
                }
                if exh && !truncated { exhausted = true; break; }
            }
            if !exhausted { self.rgen = Some(g); }
            let ex = self.finish(py, r)?;
            return Ok((exhausted, ex));
        }
        for _ in 0..n {
            match self.next_cand(&mut g) {
                None => { exhausted = true; break; }
                Some(c) => { if let Err(e) = self.step(py, c, lvl, Mode::Run, None) { r = Err(e); break; } }
            }
        }
        if !exhausted { self.rgen = Some(g); }
        let ex = self.finish(py, r)?;
        Ok((exhausted, ex))
    }

    /// strict-v1 higher-order rejections and typed skipped constructions since the last call (then zeroed)
    fn take_counts(&mut self) -> (i64, i64) {
        let r = (self.strict_rejects, self.skipped);
        self.strict_rejects = 0; self.skipped = 0;
        r
    }

    /// levels: [[(program, kind)]] by level
    fn levels<'py>(&self, py: Python<'py>) -> PyResult<Vec<Vec<(Bound<'py, PyAny>, &'static str)>>> {
        self.levels.iter().map(|l| l.iter().map(|(o, k)| Ok((self.to_py_node(py, self.objs[*o as usize].node)?, kname(*k)))).collect()).collect()
    }

    fn level_sizes(&self) -> Vec<usize> { self.levels.iter().map(|l| l.len()).collect() }

    /// entries start..start+n of one level as (program, kind): narrow access instead of materializing every level
    fn level_slice<'py>(&self, py: Python<'py>, lvl: usize, start: usize, n: usize) -> PyResult<Vec<(Bound<'py, PyAny>, &'static str)>> {
        let l = match self.levels.get(lvl) { Some(l) => l, None => return Ok(vec![]) };
        l.iter().skip(start).take(n).map(|(o, k)| Ok((self.to_py_node(py, self.objs[*o as usize].node)?, kname(*k)))).collect()
    }

    /// trials from index k: [(trial, program, ok, novel, key)]
    fn trials<'py>(&self, py: Python<'py>, k: usize) -> PyResult<Vec<(i64, Bound<'py, PyAny>, bool, bool, String)>> {
        self.trials.iter().skip(k).map(|(n, o, ok, nov)| {
            let ob = &self.objs[*o as usize];
            Ok((*n, self.to_py_node(py, ob.node)?, *ok, *nov, if ob.key == NONE { String::new() } else { self.key_string(&self.seen.get(ob.key)) }))
        }).collect()
    }

    fn n_trials(&self) -> usize { self.trials.len() }

    /// fine kinds of the kept trial programs, in order (typed)
    fn trial_fine_kinds(&self) -> Vec<Option<String>> {
        self.trials.iter().map(|(_, o, _, _)| { let f = self.objs[*o as usize].fk; if f == 0 { None } else { Some(self.fks[f as usize].clone()) } }).collect()
    }

    /// trace: (new behaviours, undefined outputs, hist, masks [(mask, program, level, order)], discarded, cap reached at)
    fn trace<'py>(&self, py: Python<'py>) -> PyResult<(i64, i64, Vec<i64>, Vec<(u64, Bound<'py, PyAny>, i64, i64)>, i64, Option<i64>)> {
        let masks = self.t_masks.iter().map(|(m, o, l, g)| Ok((*m, self.to_py_node(py, self.objs[*o as usize].node)?, *l, *g))).collect::<PyResult<Vec<_>>>()?;
        Ok((self.t_new, self.t_undef, self.t_hist.clone(), masks, self.t_discarded, self.t_cap_at))
    }

    /// diagnostics: kept programs in level order with their cached per-input visits and values (None = error)
    fn kept_cache<'py>(&self, py: Python<'py>) -> PyResult<Vec<(Bound<'py, PyAny>, Vec<i64>, Vec<Option<Bound<'py, PyAny>>>)>> {
        let mut out = vec![];
        for l in &self.levels {
            for (o, _) in l {
                let ob = &self.objs[*o as usize];
                let c = self.cache(*o).unwrap();
                let vals = c.values(&self.vs).iter().map(|v| v.as_ref().map(|x| to_py(py, x)).transpose()).collect::<PyResult<Vec<_>>>()?;
                out.push((self.to_py_node(py, ob.node)?, c.visits_vec(), vals));
            }
        }
        Ok(out)
    }

    /// how named entries' calls run in work mode: kernel=False -> the Python counting path; kernel=True -> the native
    /// kernel (strict = its strict mode)
    /// COMPASS-1 value pool, one call for the whole pool (levels lo..=hi): (entries [(level, kind, index in level)],
    /// property signatures (bytes: one byte per entry x input, rei_native pool.rs bits, against the target output of that
    /// input), value encodings (bytes: per entry x input the value-store encoding, empty when undefined; equal bytes =
    /// equal values), offsets into them (entries x inputs + 1), programs (only when `programs`)).
    #[pyo3(signature = (lo=0, hi=usize::MAX, programs=false))]
    #[allow(clippy::type_complexity)]
    fn pool_export<'py>(&self, py: Python<'py>, lo: usize, hi: usize, programs: bool)
        -> PyResult<(Vec<(usize, &'static str, usize)>, Bound<'py, pyo3::types::PyBytes>, Bound<'py, pyo3::types::PyBytes>, Vec<u64>, Vec<Bound<'py, PyAny>>)> {
        let m = self.cm;
        let (mut entries, mut sig, mut blob, mut off, mut progs) = (vec![], vec![], vec![], vec![0u64], vec![]);
        for (l, items) in self.levels.iter().enumerate() {
            if l < lo || l > hi { continue; }
            for (j, (o, k)) in items.iter().enumerate() {
                entries.push((l, kname(*k), j));
                let vals: Vec<Option<V>> = match self.cache(*o) { Some(c) => c.values(&self.vs), None => vec![None; m] };
                for i in 0..m {
                    let v = vals.get(i).and_then(|x| x.as_ref());
                    sig.push(crate::pool::props(v, self.ys_v.get(i).and_then(|t| t.as_ref())));
                    if let Some(v) = v { encode(v, false, &mut blob); }
                    off.push(blob.len() as u64);
                }
                if programs { progs.push(self.to_py_node(py, self.objs[*o as usize].node)?); }
            }
        }
        Ok((entries, pyo3::types::PyBytes::new(py, &sig), pyo3::types::PyBytes::new(py, &blob), off, progs))
    }

    /// PARALLEL-C: candidates per batch (0 = off) and evaluation threads (exact either way)
    fn set_parallel(&mut self, batch: usize, threads: usize) { self.par_batch = batch; self.par_threads = threads.max(1); }

    /// PARALLEL-C counters: (batches, evaluated ahead, committed, discarded, inputs evaluated serially at commit)
    fn par_stats(&self) -> (u64, u64, u64, u64, u64) { let p = self.par_stats; (p[0], p[1], p[2], p[3], p[4]) }

    /// PARALLEL-C timing (slice batches): seconds generating ahead, evaluating, committing
    fn par_times(&self) -> (f64, f64, f64) { let p = self.par_ns; (p[0] as f64 * 1e-9, p[1] as f64 * 1e-9, self.par_commit_ns.get() as f64 * 1e-9) }

    fn set_named_mode(&mut self, kernel: bool, strict: bool) { self.named_kernel = kernel; self.named_kstrict = strict; }

    fn set_debug(&mut self, on: bool) { self.debug = if on { Some(vec![]) } else { None }; }
    fn debug_log(&self) -> Vec<(i64, String, i64)> { self.debug.clone().unwrap_or_default() }

    /// MEM-NATIVE-1 phase 1: heap bytes by component (capacity-based estimates of what the structures own), counts
    fn memory_report(&self) -> std::collections::BTreeMap<String, u64> {
        use std::mem::size_of;
        let mut r = std::collections::BTreeMap::new();
        let mut put = |k: &str, v: usize| { r.insert(k.to_string(), v as u64); };
        put("arena nodes", self.arena.heap() + self.akind.capacity());
        put("interning table (cons)", self.arena.tab.heap());
        put("object graph", self.objs.capacity() * size_of::<Obj>() + self.okp.capacity() * size_of::<CRef>());
        let (vals, vheap, visits) = self.caches.heap();
        let cached = self.n_caches as usize;
        put("cached values (slots)", vals);
        put("cached values (heap)", vheap);
        put("cached visit counts", visits);
        put("behaviour keys (seen)", self.seen.heap());
        put("value store", self.vs.heap());
        put("trial records", self.trials.capacity() * size_of::<(i64, u32, bool, bool)>());
        put("levels", self.levels.capacity() * size_of::<Vec<(u32, K)>>() + self.levels.iter().map(|l| l.capacity() * size_of::<(u32, K)>()).sum::<usize>());
        put("pools", self.pools.values().map(|v| v.capacity() * 16).sum::<usize>());
        put("fine kinds and traces", self.fks.iter().map(|s| s.capacity() + 24).sum::<usize>() + self.t_masks.capacity() * 32);
        put("temporaries (tmp)", self.tmp.capacity() * size_of::<Tmp>());
        // phase 4 input: distinct cached values (by canonical serialization) and a packed-size estimate for them
        let mut distinct: std::collections::HashMap<String, usize> = std::collections::HashMap::new();
        let mut slots = 0usize;
        if let Caches::Full { vals: cv, .. } = &self.caches {
            {
                for v in cv.iter().flatten() {
                    slots += 1;
                    if let Ok(d) = dump(v) {
                        let n = distinct.len();
                        distinct.entry(d).or_insert(n);
                    }
                }
            }
        }
        let packed: usize = distinct.keys().map(|d| {
            // integers lists -> width-packed; everything else -> its canonical bytes; +16 header each
            if let Some(inner) = d.strip_prefix('[').and_then(|x| x.strip_suffix(']')) {
                let parts: Vec<&str> = if inner.is_empty() { vec![] } else { inner.split(',').collect() };
                if parts.iter().all(|t| t.parse::<i64>().is_ok()) {
                    let mx = parts.iter().map(|t| t.parse::<i64>().unwrap().unsigned_abs()).max().unwrap_or(0);
                    let w = if mx < 128 { 1 } else if mx < 32768 { 2 } else if mx < (1 << 31) { 4 } else { 8 };
                    return 16 + parts.len() * w;
                }
            }
            16 + d.len()
        }).sum();
        if self.compact { slots = cached * self.cm; }
        put("count: cached value slots", slots);
        put("count: distinct cached values", if self.compact { self.vs.exact.off.len() } else { distinct.len() });
        put("estimate: distinct values packed (bytes)", packed);
        put("count: objects", self.objs.len()); put("count: cached objects", cached); put("count: arena nodes", self.arena.len());
        put("count: behaviour keys", self.seen.len()); put("count: trials", self.trials.len());
        put("size_of V", size_of::<V>()); put("size_of Option<V>", size_of::<Option<V>>()); put("size_of ANode", size_of::<ANode>());
        put("size_of Obj", size_of::<Obj>()); put("size_of CRef", size_of::<CRef>()); put("inputs", self.xs.len());
        r
    }

    fn arena_size(&self) -> usize { self.arena.len() }

    /// O(1) size probe for per-solve records (recorded only): (retained programs, objects, arena nodes, table bytes).
    /// Table bytes are capacity-based and exclude the heap payloads of Full-mode cached values.
    fn mem_brief(&self) -> (usize, usize, usize, usize) {
        use std::mem::size_of;
        let caches = match &self.caches {
            Caches::Full { vals, visits } => vals.capacity() * size_of::<Option<V>>() + visits.capacity() * 8,
            Caches::Packed { ids, visits } => ids.capacity() * 4 + visits.capacity() * 2,
        };
        let keys = match &self.seen {
            Keys::S { map, keys, lvl } => table_bytes(map.capacity(), 24) + keys.capacity() * 16 + lvl.capacity() * 8,
            Keys::I { pool, lvl, tab, .. } => pool.capacity() * 4 + lvl.capacity() * 8 + tab.heap(),
        };
        let bytes = self.arena.heap() + self.arena.tab.heap() + self.akind.capacity() + self.objs.capacity() * size_of::<Obj>()
            + self.okp.capacity() * size_of::<CRef>() + caches + keys + self.vs.heap() + self.trials.capacity() * size_of::<(i64, u32, bool, bool)>()
            + self.levels.iter().map(|l| l.capacity() * size_of::<(u32, K)>()).sum::<usize>();
        (self.n_caches as usize, self.objs.len(), self.arena.len(), bytes)
    }
    fn objects(&self) -> usize { self.objs.len() }
}

