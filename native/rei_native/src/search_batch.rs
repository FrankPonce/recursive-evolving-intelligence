//! PARALLEL-C: batched evaluation for the native Search (REI-best), off by default (rei.native_factorial.PARALLEL_BATCH).
//!
//! A batch of candidates is generated ahead in the reference order, their root evaluations run in parallel on a
//! read-only view of the search state, and then the candidates are committed one by one in generation order by the
//! unchanged serial step (deduplication, interning, caches, charges, stop rules). The parallel part is pure: it never
//! charges the meter, never interns, never calls Python. A named library entry's meter effects (its executions and node
//! visits charges, the exec_python / exec_native counters) are recorded in order and replayed by the commit; if a replayed
//! charge crosses the allowance, the meter is restored and that input is evaluated serially (which stops exactly). Anything that needs Python (a fallback operator) makes
//! that input's evaluation "bail": the commit evaluates it serially, exactly as without batching.
//!
//! Exactness rests on three facts, each guarded:
//! - evaluation does not depend on the meter (charges only stop the search) nor on commits of earlier candidates of the
//!   batch: a commit appends new objects at the level being generated, which no candidate of that level reads. The
//!   generator reports any read of the current level (`pf_touch`); such a candidate ends the batch unless it is first.
//! - a commit that changes an object that existed before the batch (a `same` candidate's cache, fine kind or level)
//!   truncates the batch after it: the generator resumes from the state after that candidate.
//! - a stop (allowance, candidate count, clock, found program) restores the generator to the state after the last
//!   committed candidate; evaluations of later candidates are speculative and discarded (never charged or visible).

use super::*;

/// The result of one input's pure root evaluation: (value and serialization or error, fuel left, native operator calls,
/// strict-v1 rejections). `None` in its place: bail (the commit evaluates the input serially).
pub(super) struct PRes {
    pub(super) out: R<(V, Option<String>)>,
    pub(super) fuel: i64,
    pub(super) nc: u64,
    pub(super) sr: i64,
    /// named-entry calls (Search.named_calls)
    pub(super) nm: u64,
    /// the meter effects in evaluation order
    pub(super) ev: Vec<Ev>,
    /// compact mode, a value: its value-store encoding, the encoding's hash and whether it holds a record
    pub(super) enc: Option<(Vec<u8>, u64, bool)>,
}

/// One meter effect of a named entry's call: a charge (counter index, amount) or exec_python / exec_native += 1.
pub(super) struct Ev { pub(super) k: usize, pub(super) n: i64 }
pub(super) const EV_EP: usize = 100;
pub(super) const EV_EN: usize = 101;

/// A read-only view of what the evaluation reads.
pub(super) struct PView<'a> {
    arena: &'a Arena,
    objs: &'a [Obj],
    okp: &'a [CRef],
    caches: &'a Caches,
    cm: usize,
    tmp: &'a [Tmp],
    vs: &'a VStore,
    first: &'a [FOp],
    higher: &'a [HOp],
    unknown: &'a [String],
    compact: bool,
    named_kernel: bool,
    named_kstrict: bool,
}

// SAFETY: the view is only read while it exists (the search is not mutated during a batch's evaluation). FOp holds an
// `Rc<Named>`, which is only dereferenced here, never cloned or dropped, so its reference counts are not touched; every
// other field is plain data or a `Py` handle that is never touched.
unsafe impl Sync for PView<'_> {}

const BAIL: &str = "__BAIL__";
fn bail<T>() -> R<T> { Err(E { cls: BAIL.into(), msg: String::new(), py: None }) }

impl<'a> PView<'a> {
    pub(super) fn new(s: &'a Search) -> Self {
        PView { arena: &s.arena, objs: &s.objs, okp: &s.okp, caches: &s.caches, cm: s.cm, tmp: &s.tmp, vs: &s.vs,
                first: &s.first, higher: &s.higher, unknown: &s.unknown, compact: s.compact, named_kernel: s.named_kernel,
                named_kstrict: s.named_kstrict }
    }

    /// `Search::eval_root` on input i, purely
    pub(super) fn eval(&self, op: AOp, kids: &[CRef], v: &V, i: usize) -> Option<PRes> {
        let mut st = St { nc: 0, sr: 0, nm: 0, ev: vec![], in_named: 0, abort_flag: false, lib_depth: 0 };
        let mut fuel = fuel_limit();
        let out = self.eval_root(&mut st, op, kids, v, i, &mut fuel);
        if matches!(&out, Err(e) if e.cls == BAIL) { return None; }
        let enc = match (&out, self.compact) {
            (Ok((y, _)), true) => { let mut b = Vec::new(); let rec = encode(y, false, &mut b); let h = fin(fxhash(&b)); Some((b, h, rec)) }
            _ => None,
        };
        Some(PRes { out, fuel, nc: st.nc, sr: st.sr, nm: st.nm, ev: st.ev, enc })
    }

    fn cache(&self, o: u32) -> Option<CView<'a>> {
        let e = self.objs[o as usize].cache;
        if e == NONE { None } else { Some(self.caches.view(e, self.cm)) }
    }
    fn okids(&self, o: u32) -> &'a [CRef] { let ob = &self.objs[o as usize]; &self.okp[ob.ks as usize..ob.ks as usize + ob.nk as usize] }
    fn rop(&self, r: CRef) -> AOp {
        match r { CRef::O(o) => self.arena[self.objs[o as usize].node as usize].op, CRef::A(a) => self.arena[a as usize].op, CRef::T(t) => self.tmp[t as usize].op }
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

    fn apply_first(&self, st: &mut St, fi: u32, args: &[V]) -> R<V> {
        let f = &self.first[fi as usize];
        let kabort = st.in_named > 0 && self.named_kernel && self.named_kstrict;
        if kabort && !f.knative { st.abort_flag = true; }
        if args.len() == 1 { if let Some(ne) = &f.named { return self.exec_named(st, ne, &args[0]); } }
        if let Some(op) = f.native {
            if !f.strict || strict_ok_first(&f.name, &f.ins, args) {
                if let Some(v) = apply(op, args)? {
                    if !(f.strict && f.out == K::Number && !is_num(&v)) {
                        st.nc += 1;
                        return Ok(v);
                    }
                }
            }
        }
        bail()                                                      // the Python fallback: serially at commit
    }

    fn charge(&self, st: &mut St, k: usize, n: i64) { st.ev.push(Ev { k, n }); }

    /// `Search::exec_named`
    fn exec_named(&self, st: &mut St, ne: &Named, x: &V) -> R<V> {
        self.charge(st, C_EXE, 1);
        st.nm += 1;
        let mut nodes = 0i64;
        let (saved_flag, saved_depth) = (st.abort_flag, st.lib_depth);
        st.abort_flag = false; st.lib_depth = 0; st.in_named += 1;
        if !self.named_kernel { self.charge(st, EV_EP, 1); }
        let r = self.exec_body(st, ne, x, &mut nodes);
        if matches!(&r, Err(e) if e.cls == BAIL) { return r; }
        let aborted = st.abort_flag;
        st.in_named -= 1; st.abort_flag = saved_flag; st.lib_depth = saved_depth;
        if self.named_kernel { self.charge(st, if aborted { EV_EP } else { EV_EN }, 1); }
        self.charge(st, C_VIS, nodes);
        r
    }

    fn exec_body(&self, st: &mut St, ne: &Named, x: &V, nodes: &mut i64) -> R<V> {
        bounded(x, 0)?;
        if !ne.size_ok { return ve("program size/depth"); }
        let expected = match self.infer_lib(ne.body, kind(x), ne, 0) { Some(k) => k, None => return ve("type mismatch") };
        let mut fuel = fuel_limit();
        let out = self.ev_lib(st, ne.body, x, 0, &mut fuel, nodes, ne)?;
        if kind(&out) != expected { return ve("output type"); }
        Ok(out)
    }

    fn name_of(&self, op: AOp) -> &str {
        match op {
            AOp::Input => "input",
            AOp::First(i) => &self.first[i as usize].name,
            AOp::Higher(i) => &self.higher[i as usize].name,
            AOp::Unknown(i) => &self.unknown[i as usize],
        }
    }

    /// `Search::infer_lib`
    fn infer_lib(&self, a: u32, k: K, ne: &Named, depth: usize) -> Option<K> {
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

    /// `Search::ev_lib`
    #[allow(clippy::too_many_arguments)]
    fn ev_lib(&self, st: &mut St, a: u32, v: &V, depth: usize, fuel: &mut i64, nodes: &mut i64, ne: &Named) -> R<V> {
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        *nodes += 1;
        let (op, nk) = (self.arena[a as usize].op, self.arena[a as usize].nk as usize);
        if op == AOp::Input && nk == 0 { return Ok(v.clone()); }
        if let AOp::Higher(hi) = op {
            let kids = self.arena.kids(a);
            let mut args = Vec::with_capacity(nk);
            for c in &kids[1..] { args.push(self.ev_lib(st, *c, v, depth + 1, fuel, nodes, ne)?); }
            let out = self.apply_higher_lib(st, hi, kids[0], &args, depth, fuel, nodes, ne)?;
            bounded_fast(&out)?;
            return Ok(out);
        }
        let lib_body = ne.lib.get(self.name_of(op)).map(|x| x.0);
        if lib_body.is_some() && st.lib_depth > 32 && self.named_kernel { st.abort_flag = true; }
        let mut args = Vec::with_capacity(nk);
        for j in 0..nk { let c = self.arena.kids(a)[j]; args.push(self.ev_lib(st, c, v, depth + 1, fuel, nodes, ne)?); }
        let out = if let Some(b) = lib_body {
            if args.is_empty() { return Err(E { cls: "IndexError".into(), msg: "list index out of range".into(), py: None }); }
            st.lib_depth += 1;
            let r = self.ev_lib(st, b, &args[0], depth + 1, fuel, nodes, ne);
            st.lib_depth -= 1;
            let out = r?;
            bounded_fast(&out)?;
            return Ok(out);
        } else if let AOp::First(fi) = op {
            self.apply_first(st, fi, &args)?
        } else {
            return Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None });
        };
        bounded_fast(&out)?;
        *nodes += elem_charge(&args, &out, fuel)?;
        Ok(out)
    }

    #[allow(clippy::too_many_arguments)]
    fn apply_higher_lib(&self, st: &mut St, hi: u32, body: u32, args: &[V], depth: usize, fuel: &mut i64, nodes: &mut i64, ne: &Named) -> R<V> {
        let (hx, strict, fin, fout) = { let h = &self.higher[hi as usize]; (h.hx, h.strict, h.fin, h.fout) };
        if strict && fin == K::Number {
            if let V::List(xs) = &args[0] {
                if !xs.iter().all(is_num) { st.sr += 1; if self.named_kernel && self.named_kstrict { st.abort_flag = true; } return ve("number required"); }
            }
        }
        let mut rej = 0i64;
        let out = {
            let mut call = |e: V, fu: &mut i64| -> R<V> {
                let r = self.ev_lib(st, body, &e, depth + 1, fu, nodes, ne)?;
                if strict {
                    let bad = match fout { K::Number => !is_num(&r), K::Bool => !matches!(r, V::Bool(_)), _ => false };
                    if bad { rej += 1; return ve("body must return its declared kind"); }
                }
                Ok(r)
            };
            run_hx(hx, args, fuel, &mut call)
        };
        st.sr += rej;
        if rej > 0 && self.named_kernel && self.named_kstrict { st.abort_flag = true; }
        out
    }

    fn apply_higher(&self, st: &mut St, hi: u32, body: CRef, args: &[V], depth: usize, fuel: &mut i64) -> R<V> {
        let (hx, strict, fin, fout) = { let h = &self.higher[hi as usize]; (h.hx, h.strict, h.fin, h.fout) };
        if strict && fin == K::Number {
            if let V::List(xs) = &args[0] {
                if !xs.iter().all(is_num) { st.sr += 1; return ve("number required"); }
            }
        }
        let mut rej = 0i64;
        let out = {
            let mut call = |e: V, fu: &mut i64| -> R<V> {
                let r = self.ev_none(st, body, &e, depth + 1, fu)?;
                if strict {
                    let bad = match fout { K::Number => !is_num(&r), K::Bool => !matches!(r, V::Bool(_)), _ => false };
                    if bad { rej += 1; return ve("body must return its declared kind"); }
                }
                Ok(r)
            };
            run_hx(hx, args, fuel, &mut call)
        };
        st.sr += rej;
        out
    }

    fn ev_none(&self, st: &mut St, r: CRef, v: &V, depth: usize, fuel: &mut i64) -> R<V> {
        match r {
            CRef::O(o) => { let a = self.objs[o as usize].node; self.ev_arena(st, a, v, depth, fuel) }
            CRef::A(a) => self.ev_arena(st, a, v, depth, fuel),
            CRef::T(t) => {
                *fuel -= 1;
                if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
                let tn = &self.tmp[t as usize];
                self.ev_node(st, tn.op, &tn.kids, v, None, depth, fuel)
            }
        }
    }

    fn ev_arena(&self, st: &mut St, a: u32, v: &V, depth: usize, fuel: &mut i64) -> R<V> {
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        let op = self.arena[a as usize].op;
        match op {
            AOp::Input => Ok(v.clone()),
            AOp::First(fi) => {
                let ks = self.arena.kids(a);
                let mut args = Vec::with_capacity(ks.len());
                for c in ks { args.push(self.ev_arena(st, *c, v, depth + 1, fuel)?); }
                let out = self.apply_first(st, fi, &args)?;
                bounded_fast(&out)?;
                elem_charge(&args, &out, fuel)?;
                Ok(out)
            }
            AOp::Higher(hi) => {
                let kids = self.arena.kids(a);
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids[1..] { args.push(self.ev_arena(st, *c, v, depth + 1, fuel)?); }
                let out = self.apply_higher(st, hi, CRef::A(kids[0]), &args, depth, fuel)?;
                bounded_fast(&out)?;
                Ok(out)
            }
            AOp::Unknown(_) => Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None }),
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn ev_node(&self, st: &mut St, op: AOp, kids: &[CRef], v: &V, i: Option<usize>, depth: usize, fuel: &mut i64) -> R<V> {
        match op {
            AOp::Input => Ok(v.clone()),
            AOp::First(fi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in kids {
                    args.push(match i { Some(i) => self.ev_ref(st, *c, v, i, depth + 1, fuel)?, None => self.ev_none(st, *c, v, depth + 1, fuel)? });
                }
                let out = self.apply_first(st, fi, &args)?;
                bounded_fast(&out)?;
                elem_charge(&args, &out, fuel)?;
                Ok(out)
            }
            AOp::Higher(hi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids[1..] {
                    args.push(match i { Some(i) => self.ev_ref(st, *c, v, i, depth + 1, fuel)?, None => self.ev_none(st, *c, v, depth + 1, fuel)? });
                }
                let out = self.apply_higher(st, hi, kids[0], &args, depth, fuel)?;
                bounded_fast(&out)?;
                Ok(out)
            }
            AOp::Unknown(_) => Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None }),
        }
    }

    fn ev_ref(&self, st: &mut St, r: CRef, v: &V, i: usize, depth: usize, fuel: &mut i64) -> R<V> {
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
        if let CRef::A(a) = r { return self.ev_arena(st, a, v, depth, fuel); }
        *fuel -= 1;
        if *fuel < 0 || depth > 24 { return ve("expanded fuel"); }
        let op = self.rop(r);
        let kids = self.rkids(r);
        self.ev_node(st, op, &kids, v, Some(i), depth, fuel)
    }

    fn eval_root(&self, st: &mut St, op: AOp, kids: &[CRef], v: &V, i: usize, fuel: &mut i64) -> R<(V, Option<String>)> {
        *fuel -= 1;
        if *fuel < 0 { return ve("expanded fuel"); }
        let out = match op {
            AOp::Input => v.clone(),
            AOp::First(fi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in kids { args.push(self.ev_ref(st, *c, v, i, 1, fuel)?); }
                let out = self.apply_first(st, fi, &args)?;
                if elem_on() {
                    let r = self.root_bound(out)?;
                    elem_charge(&args, &r.0, fuel)?;
                    return Ok(r);
                }
                out
            }
            AOp::Higher(hi) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in &kids[1..] { args.push(self.ev_ref(st, *c, v, i, 1, fuel)?); }
                self.apply_higher(st, hi, kids[0], &args, 0, fuel)?
            }
            AOp::Unknown(_) => return Err(E { cls: "KeyError".into(), msg: "unknown operator".into(), py: None }),
        };
        self.root_bound(out)
    }

    fn root_bound(&self, out: V) -> R<(V, Option<String>)> {
        if self.compact {
            bounded_fast(&out)?;
            return Ok((out, None));
        }
        bounded_shallow(&out)?;
        let d = dump(&out)?;
        if d.len() > max_value_bytes() { return ve("value bytes"); }
        Ok((out, Some(d)))
    }
}

struct St { nc: u64, sr: i64, nm: u64, ev: Vec<Ev>, in_named: u32, abort_flag: bool, lib_depth: usize }

/// The process's evaluation pool for `threads` threads (rebuilt after a fork or for another size).
pub(super) fn pool(threads: usize) -> std::sync::Arc<rayon::ThreadPool> {
    use std::sync::{Arc, Mutex};
    static POOL: Mutex<Option<(u32, usize, Arc<rayon::ThreadPool>)>> = Mutex::new(None);
    let pid = std::process::id();
    let mut g = POOL.lock().unwrap_or_else(|e| e.into_inner());
    if let Some((p, n, tp)) = g.as_ref() { if *p == pid && *n == threads { return tp.clone(); } }
    let tp = Arc::new(rayon::ThreadPoolBuilder::new().num_threads(threads).thread_name(|i| format!("rei-batch-{i}")).build()
        .expect("PARALLEL-C: thread pool"));
    *g = Some((pid, threads, tp.clone()));
    tp
}
