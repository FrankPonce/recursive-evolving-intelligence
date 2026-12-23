//! NATIVE-3 port 4: the one-sided witness scan of exnihilo.backward natively (Backward._scan / Selective._scan's loops
//! around _try_entry, up to the table lookup). Per (pool entry, witness) pair, in the reference's order:
//!   tick (work mode's witness_ops charge, checked; then ops += 1 and the budget / clock-deadline test -> Budget)
//!   applications += 1
//!   Bv = [ex(program, [y, a]) for y, a in zip(Y, A)]   (compile_program semantics: operators applied directly, no
//!        fuel, no bounds, no kind checks; an application the native evaluator cannot represent runs the Python closure)
//!   any None / dict in Bv -> rejected['apply-error'] += 1, next pair
//!   tick (the lookup), then the table lookup by cosmos.dump(Bv); a miss -> next pair
//! A hit returns to Python, which finishes _try_entry exactly (stats, kind checks, rebuild) and resumes the scan.
use super::*;
use std::collections::HashMap as Map;

/// A witness program compiled for native evaluation (compile_program's semantics)
enum WP {
    Input,
    Op(usize, Vec<WP>),       // index into Kernel::py_fns, native op, children
    Py,                       // higher-order or unknown operator: the application runs the Python closure
}

fn compile(k: &Kernel, p: &Bound<'_, PyAny>) -> PyResult<WP> {
    let l = p.downcast::<PyList>()?;
    let name: String = l.get_item(0)?.extract()?;
    if name == "input" && l.len() == 1 { return Ok(WP::Input); }
    if k.higher.contains_key(&name) { return Ok(WP::Py); }
    let sig = match k.ops.get(&name) { Some(s) => s, None => return Ok(WP::Py) };
    let mut kids = vec![];
    for i in 1..l.len() {
        let c = compile(k, &l.get_item(i)?)?;
        if matches!(c, WP::Py) { return Ok(WP::Py); }
        kids.push(c);
    }
    Ok(WP::Op(sig.py, kids))
}

/// Result of one witness application on one example
enum App { Val(V), Err, NeedPy }

#[pyclass(unsendable)]
pub struct WitnessScanner {
    pool: Vec<Vec<R<V>>>,
    keys: Map<String, ()>,
}

impl WitnessScanner {
    fn call(&self, k: &Kernel, py: Python<'_>, idx: usize, args: &[V]) -> Result<App, PyErr> {
        let conv: PyResult<Vec<Bound<'_, PyAny>>> = args.iter().map(|a| to_py(py, a)).collect();
        let t = PyTuple::new(py, conv?)?;
        let taken = k.scan_mirror.lock().unwrap().take();
        if let Some(m) = &taken { m.store(py)?; }
        let res = k.py_fns[idx].bind(py).call1(t);
        if let Some(mut m) = taken { m.load(py)?; *k.scan_mirror.lock().unwrap() = Some(m); }
        match res {
            Ok(r) => Ok(match from_py(&r) { Ok(v) => App::Val(v), Err(_) => App::NeedPy }),   // not representable natively
            Err(e) => {
                use pyo3::exceptions::*;
                let caught = e.is_instance_of::<PyValueError>(py) || e.is_instance_of::<PyTypeError>(py) || e.is_instance_of::<PyKeyError>(py)
                    || e.is_instance_of::<PyOverflowError>(py) || e.is_instance_of::<PyRecursionError>(py) || e.is_instance_of::<PyZeroDivisionError>(py)
                    || e.is_instance_of::<PyIndexError>(py);
                if caught { Ok(App::Err) } else { Err(e) }
            }
        }
    }

    fn eval(&self, k: &Kernel, py: Python<'_>, p: &WP, z: &V) -> Result<App, PyErr> {
        match p {
            WP::Input => Ok(App::Val(z.clone())),
            WP::Py => Ok(App::NeedPy),
            WP::Op(idx, kids) => {
                let mut args = Vec::with_capacity(kids.len());
                for c in kids {
                    match self.eval(k, py, c, z)? { App::Val(v) => args.push(v), other => return Ok(other) }
                }
                let name = &k.names[*idx];
                let native = if k.disable_native { None } else { k.ops.get(name).and_then(|s| s.native) };
                if let Some(op) = native {
                    match apply(op, &args) {
                        Ok(Some(v)) => return Ok(App::Val(v)),
                        Ok(None) => {}
                        // an i64 overflow or bound: Python's unbounded ints decide (no bound checks in witness programs)
                        Err(e) if e.msg == "numeric bound" => {}
                        Err(e) => {
                            let caught = ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError", "ZeroDivisionError", "IndexError"].contains(&e.cls.as_str());
                            return if caught { Ok(App::Err) } else { Err(PyRuntimeError::new_err(format!("{}: {}", e.cls, e.msg))) };
                        }
                    }
                }
                self.call(k, py, *idx, &args)
            }
        }
    }
}

#[pymethods]
impl WitnessScanner {
    /// pool: [A] (per-example values of each pool entry); keys: the forward table's keys (cosmos.dump of behaviours)
    #[new]
    fn new(pool: &Bound<'_, PyList>, keys: Vec<String>) -> PyResult<Self> {
        let mut p = vec![];
        for a in pool.iter() { p.push(a.downcast::<PyList>()?.iter().map(|x| from_py(&x)).collect()); }
        Ok(WitnessScanner { pool: p, keys: keys.into_iter().map(|k| (k, ())).collect() })
    }

    /// Scan pairs (entry, witness), entries outer (all pool entries, or `entries`), witnesses inner, from pair `start`.
    /// state: (ops, ops_budget, deadline, clock: 0 real / 2 virtual), work: whether work mode charges witness_ops.
    /// py_ex(witness index, entry, example) -> ex(program, [Y[example], pool[entry][example]]) for an application the
    /// native evaluator cannot represent.
    /// Returns (status: None | 'hit' | 'budget' | exhausted label, ops, applications, apply errors, next pair,
    /// hit (entry, witness, Bv) or None).
    #[pyo3(signature = (kernel, progs, ys, entries, start, ops, ops_budget, deadline, clock, work, py_ex, meter=None))]
    #[allow(clippy::too_many_arguments, clippy::type_complexity)]
    fn scan<'py>(&self, py: Python<'py>, kernel: PyRef<'py, Kernel>, progs: Vec<Bound<'py, PyAny>>, ys: Vec<Bound<'py, PyAny>>,
                 entries: Option<Vec<usize>>, start: usize, ops: i64, ops_budget: i64, deadline: f64, clock: u8, work: bool,
                 py_ex: Bound<'py, PyAny>, meter: search::MeterArg<'py>)
                 -> PyResult<(Option<String>, i64, i64, i64, usize, Option<(usize, usize, Vec<Bound<'py, PyAny>>)>)> {
        let k: &Kernel = &kernel;
        let wps: Vec<WP> = progs.iter().map(|p| compile(k, p)).collect::<PyResult<_>>()?;
        let yv: Vec<R<V>> = ys.iter().map(from_py).collect();
        let m = search::Mirror::from_arg(py, meter)?;
        *k.scan_mirror.lock().unwrap() = Some(m);
        let t0 = std::time::Instant::now();
        let (mut ops, mut apps, mut errs) = (ops, 0i64, 0i64);
        let nw = wps.len();
        let ne = entries.as_ref().map(|e| e.len()).unwrap_or(self.pool.len());
        let total = ne * nw;
        // tick: work mode's charge first (Backward.tick wrapper), then the engine's own budget / deadline test
        let tick = |ops: &mut i64| -> Result<(), String> {
            if work {
                let mut g = k.scan_mirror.lock().unwrap();
                if let Err(search::Stop::Exh(x)) = g.as_mut().unwrap().charge(search::C_WIT, 1) { return Err(search::stop_label(x)); }
            }
            *ops += 1;
            if *ops > ops_budget { return Err("budget".into()); }
            let past = if clock == 2 { k.scan_mirror.lock().unwrap().as_ref().unwrap().seconds() > deadline } else { t0.elapsed().as_secs_f64() > deadline };
            if past { return Err("budget".into()); }
            Ok(())
        };
        let mut out: PyResult<(Option<String>, usize, Option<(usize, usize, Vec<Bound<'py, PyAny>>)>)> = Ok((None, total, None));
        'pairs: for pos in start..total {
            let (ei, wi) = (pos / nw, pos % nw);
            let e = match &entries { Some(v) => v[ei], None => ei };
            if let Err(s) = tick(&mut ops) { out = Ok((Some(s), pos, None)); break; }
            apps += 1;
            let a = &self.pool[e];
            let mut bv: Vec<Option<V>> = Vec::with_capacity(yv.len());
            for (y, av) in yv.iter().zip(a.iter()) {
                let app = match (y, av) {
                    (Ok(y), Ok(av)) => match self.eval(k, py, &wps[wi], &V::List(vec![y.clone(), av.clone()])) {
                        Ok(x) => x, Err(err) => { out = Err(err); break 'pairs; }
                    },
                    _ => App::NeedPy,
                };
                let v = match app {
                    App::Val(v) => Some(v),
                    App::Err => None,
                    App::NeedPy => {
                        // the Python closure (with the counters written back around it)
                        let taken = k.scan_mirror.lock().unwrap().take();
                        if let Some(mm) = &taken { mm.store(py)?; }
                        let r = py_ex.call1((wi, e, bv.len()));
                        if let Some(mut mm) = taken { mm.load(py)?; *k.scan_mirror.lock().unwrap() = Some(mm); }
                        match r { Ok(o) => if o.is_none() { None } else { match from_py(&o) { Ok(v) => Some(v), Err(_) => { out = Err(PyRuntimeError::new_err("witness scan: unrepresentable value")); break 'pairs; } } },
                                  Err(err) => { out = Err(err); break 'pairs; } }
                    }
                };
                bv.push(v);
            }
            if bv.iter().any(|v| matches!(v, None | Some(V::Null) | Some(V::Rec(_)))) { errs += 1; continue; }
            if let Err(s) = tick(&mut ops) { out = Ok((Some(s), pos, None)); break; }
            let vals: Vec<V> = bv.into_iter().map(|v| v.unwrap()).collect();
            let key = match dump(&V::List(vals.clone())) { Ok(s) => s, Err(_) => continue };
            if self.keys.contains_key(&key) {
                let pyv = vals.iter().map(|v| to_py(py, v)).collect::<PyResult<Vec<_>>>()?;
                out = Ok((Some("hit".into()), pos, Some((e, wi, pyv))));
                break;
            }
        }
        let m = k.scan_mirror.lock().unwrap().take();
        if let Some(m) = m { m.store(py)?; }
        let (status, pos, hit) = out?;
        Ok((status, ops, apps, errs, pos, hit))
    }
}
