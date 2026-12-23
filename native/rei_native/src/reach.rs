//! NATIVE-3 port 3: exnihilo.concept_graph.reach natively (breadth-first reachability over abstract types; no
//! execution, no work charges). Same frontier order (Python dicts keep insertion order), same per-state caps, same
//! substitute() / size() semantics, same found list sorted by (-score, chain length, size, cosmos.dump(program)) with a
//! stable sort.
use super::*;
use std::collections::HashMap as Map;

struct RNode { name: u32, kids: Vec<u32>, size: usize, depth: usize }

#[derive(Default)]
struct Arena { nodes: Vec<RNode>, cons: Map<(u32, Vec<u32>), u32>, names: Vec<String>, name_ids: Map<String, u32> }

impl Arena {
    fn name(&mut self, s: &str) -> u32 {
        if let Some(i) = self.name_ids.get(s) { return *i; }
        self.names.push(s.to_string()); let i = (self.names.len() - 1) as u32; self.name_ids.insert(s.to_string(), i); i
    }
    fn intern(&mut self, name: u32, kids: Vec<u32>) -> u32 {
        if let Some(i) = self.cons.get(&(name, kids.clone())) { return *i; }
        let size = 1 + kids.iter().map(|k| self.nodes[*k as usize].size).sum::<usize>();
        let depth = kids.iter().map(|k| self.nodes[*k as usize].depth + 1).max().unwrap_or(0);
        let id = self.nodes.len() as u32;
        self.nodes.push(RNode { name, kids: kids.clone(), size, depth });
        self.cons.insert((name, kids), id); id
    }
    fn from_py(&mut self, p: &Bound<'_, PyAny>) -> PyResult<u32> {
        let l = p.downcast::<PyList>()?;
        if l.is_empty() || l.len() > 4 { return Err(PyRuntimeError::new_err("program shape")); }
        let name: String = l.get_item(0)?.extract()?;
        let mut kids = vec![];
        for i in 1..l.len() { kids.push(self.from_py(&l.get_item(i)?)?); }
        let n = self.name(&name);
        Ok(self.intern(n, kids))
    }
    fn to_py<'py>(&self, py: Python<'py>, id: u32) -> PyResult<Bound<'py, PyAny>> {
        let n = &self.nodes[id as usize];
        let mut items: Vec<Bound<'py, PyAny>> = vec![PyString::new(py, &self.names[n.name as usize]).into_any()];
        for k in &n.kids { items.push(self.to_py(py, *k)?); }
        Ok(PyList::new(py, items)?.into_any())
    }
    /// cosmos.dump of a program (a nested list of strings)
    fn dump_into(&self, id: u32, s: &mut String) {
        let n = &self.nodes[id as usize];
        s.push('['); push_json_str(&self.names[n.name as usize], s);
        for k in &n.kids { s.push(','); self.dump_into(*k, s); }
        s.push(']');
    }
    /// cosmos.substitute(body, prog): every ['input'] outside higher-order function slots becomes prog
    fn substitute(&mut self, body: u32, prog: u32, input: u32, higher: &std::collections::HashSet<u32>) -> u32 {
        let (name, kids) = { let n = &self.nodes[body as usize]; (n.name, n.kids.clone()) };
        if name == input && kids.is_empty() { return prog; }
        let mut out = Vec::with_capacity(kids.len());
        for (j, k) in kids.iter().enumerate() {
            if j == 0 && higher.contains(&name) { out.push(*k); } else { out.push(self.substitute(*k, prog, input, higher)); }
        }
        self.intern(name, out)
    }
}

type State = (u32, u64, u64);

/// The sorted found list, kept native; Python reads it lazily (items(start, n)), so a caller that consumes a prefix
/// does not pay for converting every chain.
#[pyclass(unsendable)]
pub struct ReachResult { ar: Arena, found: Vec<(u32, Vec<u32>, usize, f64)>, ids: Vec<String> }

#[pymethods]
impl ReachResult {
    fn __len__(&self) -> usize { self.found.len() }

    /// concept_graph.search's chain checks over this result, natively: for each chain in order, stop when used >= limit;
    /// run the program on each case (concept_graph._run: semantic memory's metered execute, its ERR classes and an
    /// undefined record as failure), used += 1 per execute, a failing case ends the chain; a fitting chain smaller than
    /// the current candidate becomes the candidate. Every execute is charged as work mode's execute charges it.
    /// Returns (candidate index or None, used, stop label or None).
    #[pyo3(signature = (kernel, cases, used, limit, meter=None, native_path=true, py_exec=None))]
    #[allow(clippy::too_many_arguments)]
    fn chain_scan<'py>(&self, py: Python<'py>, kernel: PyRef<'py, Kernel>, cases: Vec<(Bound<'py, PyAny>, String)>, used: i64, limit: i64,
                       meter: search::MeterArg<'py>, native_path: bool, py_exec: Option<Bound<'py, PyAny>>) -> PyResult<(Option<usize>, i64, Option<String>)> {
        use pyo3::exceptions::*;
        let k: &Kernel = &kernel;
        k.scan_begin(py, meter)?;
        let xs: Vec<R<V>> = cases.iter().map(|(x, _)| from_py(x)).collect();
        let (mut used, mut cand): (i64, Option<usize>) = (used, None);
        let mut res: PyResult<Option<String>> = Ok(None);
        'chains: for (ci, (q, _, sz, _)) in self.found.iter().enumerate() {
            if used >= limit { break; }
            let p = self.ar.to_py(py, *q)?;
            let node = match check_size(&p) { Ok(()) => k.parse(&p), Err(e) => Err(e) };
            let mut ok = true;
            for (j, (_, want)) in cases.iter().enumerate() {
                let r = match k.exec_metered_py(py, &p, &node, &xs[j], native_path, py_exec.as_ref()) {
                    Err(stop) => { res = stop.map(Some); break 'chains; }
                    Ok(r) => r,
                };
                used += 1;
                match r {
                    Ok(y) => {
                        let undef = matches!(&y, V::Rec(m) if m.get("__undefined__").is_some_and(py_truthy));
                        if undef || dump(&y).map(|d| d != *want).unwrap_or(true) { ok = false; break; }
                    }
                    Err(e) => {
                        if e.cls == "__ABORT__" { res = Err(PyRuntimeError::new_err("chain scan: a runtime type outside the native semantics")); break 'chains; }
                        let caught = match &e.py {
                            Some(err) => err.is_instance_of::<PyValueError>(py) || err.is_instance_of::<PyTypeError>(py) || err.is_instance_of::<PyKeyError>(py)
                                || err.is_instance_of::<PyOverflowError>(py) || err.is_instance_of::<PyRecursionError>(py) || err.is_instance_of::<PyZeroDivisionError>(py)
                                || err.is_instance_of::<PyIndexError>(py) || err.is_instance_of::<PyMemoryError>(py),
                            None => ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError", "ZeroDivisionError", "IndexError", "MemoryError"].contains(&e.cls.as_str()),
                        };
                        if !caught { res = Err(match e.py { Some(err) => err, None => PyRuntimeError::new_err(format!("{}: {}", e.cls, e.msg)) }); break 'chains; }
                        ok = false; break;
                    }
                }
            }
            if ok && cand.map(|c| *sz < self.found[c].2).unwrap_or(true) { cand = Some(ci); }
        }
        k.scan_end(py)?;
        let stop = res?;
        Ok((cand, used, stop))
    }
    /// items start..start+n as (program, chain ids, size, score)
    fn items<'py>(&self, py: Python<'py>, start: usize, n: usize) -> PyResult<Vec<(Bound<'py, PyAny>, Vec<String>, i64, f64)>> {
        self.found.iter().skip(start).take(n)
            .map(|(q, ch, sz, sc)| Ok((self.ar.to_py(py, *q)?, ch.iter().map(|i| self.ids[*i as usize].clone()).collect(), *sz as i64, *sc))).collect()
    }
}

/// concepts: [(id, body, in kind, out kind, requires, ensures, preserves, relations, size)] sorted as reach sorts them;
/// start / goal: (kind, properties, relations). Returns reach's found list in its final order (a ReachResult).
#[pyfunction]
#[pyo3(signature = (concepts, start, goal, higher, depth=3, per_state=3, guided=true))]
#[allow(clippy::type_complexity)]
pub fn concept_reach<'py>(py: Python<'py>, concepts: Vec<(String, Bound<'py, PyAny>, String, String, Vec<String>, Vec<String>, Vec<String>, Vec<String>, i64)>,
                          start: (String, Vec<String>, Vec<String>), goal: (String, Vec<String>, Vec<String>), higher: Vec<String>,
                          depth: usize, per_state: usize, guided: bool) -> PyResult<ReachResult> {
    let _ = py;
    let mut ar = Arena::default();
    let mut bits: Map<String, u64> = Map::new();
    let bit = |s: &str, bits: &mut Map<String, u64>| -> u64 {
        if let Some(b) = bits.get(s) { return *b; }
        let b = 1u64 << bits.len(); bits.insert(s.to_string(), b); b
    };
    for s in ["nonempty", "len2", "singleton", "partial", "len_eq", "len_le", "len_ge", "el_sub", "msub", "perm", "elem", "le_len"] { bit(s, &mut bits); }
    let mask = |v: &[String], bits: &mut Map<String, u64>| -> PyResult<u64> {
        let mut m = 0;
        for s in v { m |= bit(s, bits); }
        if bits.len() > 64 { return Err(PyRuntimeError::new_err("too many properties")); }
        Ok(m)
    };
    let mut kind_ids: Map<String, u32> = Map::new();
    let mut kid = |s: &str| -> u32 { let n = kind_ids.len() as u32; *kind_ids.entry(s.to_string()).or_insert(n) };
    struct C { id: String, body: u32, kin: u32, kout: u32, req: u64, ens: u64, pres: u64, rel: u64 }
    let mut cs = vec![];
    for (id, body, kin, kout, req, ens, pres, rel, _sz) in &concepts {
        let b = ar.from_py(body)?;
        cs.push(C { id: id.clone(), body: b, kin: kid(kin), kout: kid(kout), req: mask(req, &mut bits)?, ens: mask(ens, &mut bits)?,
                    pres: mask(pres, &mut bits)?, rel: mask(rel, &mut bits)? });
    }
    let (sk, sp, sr) = (kid(&start.0), mask(&start.1, &mut bits)?, mask(&start.2, &mut bits)?);
    let (gk, gp, gr) = (kid(&goal.0), mask(&goal.1, &mut bits)?, mask(&goal.2, &mut bits)?);
    let list_k = kid("list");
    let b = |s: &str| bits[s];
    let (nonempty, len2, singleton, partial) = (b("nonempty"), b("len2"), b("singleton"), b("partial"));
    let (len_eq, len_le, len_ge, el_sub, msub, perm, elem, le_len) = (b("len_eq"), b("len_le"), b("len_ge"), b("el_sub"), b("msub"), b("perm"), b("elem"), b("le_len"));
    let compose = |prev: u64, step: u64, out_list: bool| -> u64 {
        if out_list {
            let mut r = 0;
            for a in [len_eq, perm, msub, el_sub] { if prev & a != 0 && step & a != 0 { r |= a; } }
            if (prev & (len_le | len_eq)) != 0 && (step & (len_le | len_eq)) != 0 { r |= len_le; }
            if (prev & (len_ge | len_eq)) != 0 && (step & (len_ge | len_eq)) != 0 { r |= len_ge; }
            if r & perm != 0 { r |= msub | el_sub | len_eq; }
            r
        } else {
            let mut r = 0;
            if step & elem != 0 && prev & (el_sub | msub) != 0 { r |= elem; }
            if step & le_len != 0 && prev & len_eq != 0 { r |= le_len; }
            r
        }
    };
    let input = ar.name("input");
    let hset: std::collections::HashSet<u32> = higher.iter().map(|h| ar.name(h)).collect();
    let ident = ar.intern(input, vec![]);
    let mut frontier: Vec<(State, Vec<(u32, Vec<u32>)>)> = vec![((sk, sp, sr), vec![(ident, vec![])])];
    let mut seen: std::collections::HashSet<State> = std::collections::HashSet::new();
    seen.insert((sk, sp, sr));
    let mut found: Vec<(u32, Vec<u32>, usize, f64)> = vec![];
    for d in 0..depth {
        let mut nxt: Vec<(State, Vec<(u32, Vec<u32>)>)> = vec![];
        let mut nidx: Map<State, usize> = Map::new();
        for ((k, ps, rs), paths) in &frontier {
            for (ci, c) in cs.iter().enumerate() {
                // _applicable
                if c.kin != *k { continue; }
                let mut have = *ps;
                if have & (len2 | singleton) != 0 { have |= nonempty; }
                let app = if c.req & partial != 0 { have & nonempty != 0 } else { c.req & !have == 0 };
                if !app { continue; }
                let ok = c.kout; let nps = c.ens | (c.pres & ps);
                let nrs = if *k == list_k { compose(*rs, c.rel, ok == list_k) } else { 0 };
                let st = (ok, nps, nrs);
                for (prog, chain) in paths {
                    let q = ar.substitute(c.body, *prog, input, &hset);
                    let (sz, dp) = (ar.nodes[q as usize].size, ar.nodes[q as usize].depth);
                    if sz > MAX_NODES || dp > MAX_DEPTH { continue; }            // size(): beyond the language's limits
                    let mut ch = chain.clone(); ch.push(ci as u32);
                    if ok == gk && (!guided || (nps & !gp == 0 && nrs & !gr == 0)) {
                        let sc = if guided { (nps & gp).count_ones() as f64 + 2.0 * (nrs & gr).count_ones() as f64 - 0.5 * (d as f64 + 1.0) } else { -0.5 * (d as f64 + 1.0) };
                        found.push((q, ch.clone(), sz, sc));
                    }
                    if seen.contains(&st) && !nidx.contains_key(&st) { continue; }
                    let i = *nidx.entry(st).or_insert_with(|| { nxt.push((st, vec![])); nxt.len() - 1 });
                    if nxt[i].1.len() < per_state { nxt[i].1.push((q, ch)); }
                }
            }
        }
        for (st, _) in &nxt { seen.insert(*st); }
        frontier = nxt;
    }
    let mut dumps: Map<u32, String> = Map::new();
    for (q, _, _, _) in &found { dumps.entry(*q).or_insert_with(|| { let mut s = String::new(); ar.dump_into(*q, &mut s); s }); }
    found.sort_by(|a, b| {
        b.3.partial_cmp(&a.3).unwrap().then(a.1.len().cmp(&b.1.len())).then(a.2.cmp(&b.2)).then_with(|| dumps[&a.0].cmp(&dumps[&b.0]))
    });
    Ok(ReachResult { ar, found, ids: cs.into_iter().map(|c| c.id).collect() })
}
