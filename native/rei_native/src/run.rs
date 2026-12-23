//! NATIVE-CORE 2c: work mode's `execute(p, x, {})` in one call, and the same program on many inputs with the program read once.
//! Per input exactly what work mode's execute does: charge 'executions' (checked), run, count exec_native, charge the visits
//! (checked), then the value or the exception. Charges go straight to the meter's dictionary (meter.rs), so a learned operator
//! that charges for itself sees them. Without a meter only the value or the exception.
//! Where the kernel gives a call back (status 2 of execute_one), nothing but 'executions' has been charged for that input and
//! Python runs it (rei/native_run.py).

use super::*;
use meter::{charge_by, MeterCore};
use pyo3::intern;
use std::sync::atomic::Ordering::Relaxed;

/// The exception Python sees: the original object when a Python operator raised it (as execute_one).
fn exception(py: Python<'_>, e: E) -> PyErr {
    match e.py {
        Some(err) => err,
        None => match py.import("builtins").and_then(|b| b.getattr(e.cls.as_str())).and_then(|c| c.call1((e.msg,))) {
            Ok(x) => PyErr::from_value(x),
            Err(err) => err,
        },
    }
}

/// `except ERR` of the stages that test pools (rei/compose1.py, rei/neuro_c2.py; the test compares the lists)
const CAUGHT: [&str; 8] = ["ValueError", "TypeError", "KeyError", "OverflowError", "RecursionError", "ZeroDivisionError", "IndexError", "MemoryError"];

fn caught(py: Python<'_>, e: &PyErr) -> bool {
    use pyo3::exceptions::*;
    e.is_instance_of::<PyValueError>(py) || e.is_instance_of::<PyTypeError>(py) || e.is_instance_of::<PyKeyError>(py)
        || e.is_instance_of::<PyOverflowError>(py) || e.is_instance_of::<PyRecursionError>(py) || e.is_instance_of::<PyZeroDivisionError>(py)
        || e.is_instance_of::<PyIndexError>(py) || e.is_instance_of::<PyMemoryError>(py)
}

/// How one run ended when it did not give a value.
enum End {
    /// the program failed: this exception reaches the caller
    Failed(E),
    /// WorkExhausted, or a fault outside the program
    Stop(PyErr),
    /// Python must run this input ('executions' is charged)
    Python,
}

/// A program read once, and its result kind for the latest kind of input.
struct Program {
    node: R<Node>,
    known: Option<(K, K)>,
}

impl Program {
    fn read(k: &Kernel, p: &Bound<'_, PyAny>) -> Program {
        Program { node: check_size(p).and_then(|_| k.parse(p)), known: None }
    }
}

fn copy(e: &E) -> E { E { cls: e.cls.clone(), msg: e.msg.clone(), py: None } }

/// Kernel::execute with the program's size and types checked once.
fn evaluate(k: &Kernel, py: Python<'_>, p: &mut Program, x: &R<V>) -> R<V> {
    let x = x.as_ref().map_err(copy)?;
    bounded(x, 0)?;
    let node = p.node.as_ref().map_err(copy)?;
    let from = kind(x);
    let expected = match p.known {
        Some((a, b)) if a == from => b,
        _ => {
            let b = k.infer(node, from, 0)?;
            p.known = Some((from, b));
            b
        }
    };
    let mut fuel: i64 = fuel_limit();
    let out = k.ev(py, node, x, 0, &mut fuel)?;
    if kind(&out) != expected { return ve("output type"); }
    Ok(out)
}

fn run_one(k: &Kernel, py: Python<'_>, meter: Option<&Bound<'_, MeterCore>>, p: &mut Program, x: &R<V>) -> Result<V, End> {
    if let Some(m) = meter { charge_by(m, intern!(py, "executions"), 1).map_err(End::Stop)?; }
    let saved = k.nodes.swap(0, Relaxed);
    let r = evaluate(k, py, p, x);
    let visits = k.nodes.swap(saved, Relaxed);
    if matches!(&r, Err(e) if e.cls == "__ABORT__") { return Err(End::Python); }
    if let Some(m) = meter {
        charge_by(m, intern!(py, "exec_native"), 1).map_err(End::Stop)?;
        charge_by(m, intern!(py, "visits_logical"), visits as i64).map_err(End::Stop)?;
    }
    r.map_err(End::Failed)
}

/// execute(p, x, {}); NotImplemented: Python must run it ('executions' is charged).
#[pyfunction]
#[pyo3(signature = (k, meter, p, x))]
pub(crate) fn run_execute<'py>(py: Python<'py>, k: PyRef<'py, Kernel>, meter: Option<Bound<'py, MeterCore>>, p: &Bound<'py, PyAny>, x: &Bound<'py, PyAny>) -> PyResult<Bound<'py, PyAny>> {
    match run_one(&k, py, meter.as_ref(), &mut Program::read(&k, p), &from_py(x)) {
        Ok(v) => to_py(py, &v),
        Err(End::Failed(e)) => Err(exception(py, e)),
        Err(End::Stop(e)) => Err(e),
        Err(End::Python) => Ok(py.NotImplemented().into_bound(py)),
    }
}

/// [execute(p, x, {}) for x in xs[start:]]. A shorter list: Python must run the next input ('executions' is charged for it).
#[pyfunction]
#[pyo3(signature = (k, meter, p, xs, start=0))]
pub(crate) fn run_all<'py>(py: Python<'py>, k: PyRef<'py, Kernel>, meter: Option<Bound<'py, MeterCore>>, p: &Bound<'py, PyAny>, xs: &Bound<'py, PyList>, start: usize) -> PyResult<Bound<'py, PyList>> {
    let mut prog = Program::read(&k, p);
    let out = PyList::empty(py);
    let mut i = start;
    while i < xs.len() {
        match run_one(&k, py, meter.as_ref(), &mut prog, &from_py(&xs.get_item(i)?)) {
            Ok(v) => out.append(to_py(py, &v)?)?,
            Err(End::Failed(e)) => return Err(exception(py, e)),
            Err(End::Stop(e)) => return Err(e),
            Err(End::Python) => break,
        }
        i += 1;
    }
    Ok(out)
}

/// TYPES-1 decimals: an output type as rei/decimals.py passes it: 'D' a decimal position, 'E' exact text, ['S', t] a list of t, ['T', t...] fixed places.
enum Ty { Dec, Exact, Seq(Box<Ty>), Tup(Vec<Ty>) }

fn read_type(o: &Bound<'_, PyAny>) -> PyResult<Ty> {
    let bad = || pyo3::exceptions::PyValueError::new_err("output type");
    if let Ok(s) = o.extract::<String>() { return match s.as_str() { "D" => Ok(Ty::Dec), "E" => Ok(Ty::Exact), _ => Err(bad()) }; }
    let l = o.downcast::<PyList>().map_err(|_| bad())?;
    let items = l.iter().skip(1).map(|x| read_type(&x)).collect::<PyResult<Vec<Ty>>>()?;
    match l.get_item(0)?.extract::<String>()?.as_str() {
        "S" => Ok(Ty::Seq(Box::new(items.into_iter().next().ok_or_else(bad)?))),
        "T" => Ok(Ty::Tup(items)),
        _ => Err(bad()),
    }
}

/// rei.decimals.same: is `a` right where `b` is expected? The constants are that module's ABS, REL and BOUND (a test compares them).
fn same(a: &V, b: &V, t: &Ty) -> bool {
    let number = |v: &V| match v { V::Int(i) => Some(*i as f64), V::Float(f) => Some(*f), _ => None }.filter(|f| f.abs() <= 1e12);
    match t {
        Ty::Dec => matches!((number(a), number(b)), (Some(x), Some(y)) if (x - y).abs() <= 1e-6 + 1e-7 * y.abs()),
        Ty::Exact => matches!((dump(a), dump(b)), (Ok(x), Ok(y)) if x == y),
        Ty::Seq(e) => matches!((a, b), (V::List(x), V::List(y)) if x.len() == y.len() && x.iter().zip(y).all(|(p, q)| same(p, q, e))),
        Ty::Tup(ts) => matches!((a, b), (V::List(x), V::List(y)) if x.len() == y.len() && y.len() == ts.len() && x.iter().zip(y).zip(ts).all(|((p, q), e)| same(p, q, e))),
    }
}

/// rei.decimals.same on Python values (tests); None: a value outside the kernel's.
#[pyfunction]
pub(crate) fn same_value(a: &Bound<'_, PyAny>, b: &Bound<'_, PyAny>, t: &Bound<'_, PyAny>) -> PyResult<Option<bool>> {
    let t = read_type(t)?;
    Ok(match (from_py(a), from_py(b)) { (Ok(x), Ok(y)) => Some(same(&x, &y, &t)), _ => None })
}

/// The visible cases, each read when a program first reaches it.
struct Cases<'a, 'py> {
    list: &'a Bound<'py, PyList>,
    inputs: Vec<R<V>>,
    /// the output's JSON text; None: Python must write it
    wants: Vec<Option<String>>,
    /// decimals: the output type, and the outputs as values (None: Python must compare)
    ty: Option<Ty>,
    values: Vec<Option<V>>,
}

enum Fit<'py> {
    Yes,
    No,
    Failed(E),
    /// Python must finish from this case: its value, or NotImplemented when Python must also run it ('executions' is charged)
    Python(usize, Bound<'py, PyAny>),
}

/// all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
fn fit<'py>(k: &Kernel, py: Python<'py>, meter: Option<&Bound<'py, MeterCore>>, p: &Bound<'py, PyAny>, cases: &mut Cases<'_, 'py>) -> PyResult<Fit<'py>> {
    let mut prog = Program::read(k, p);
    let mut i = 0;
    while i < cases.list.len() {
        if i == cases.inputs.len() { cases.inputs.push(from_py(&cases.list.get_item(i)?.get_item(intern!(py, "input"))?)); }
        let v = match run_one(k, py, meter, &mut prog, &cases.inputs[i]) {
            Ok(v) => v,
            Err(End::Failed(e)) => return Ok(Fit::Failed(e)),
            Err(End::Stop(e)) => return Err(e),
            Err(End::Python) => return Ok(Fit::Python(i, py.NotImplemented().into_bound(py))),
        };
        if let Some(t) = &cases.ty {
            if i == cases.values.len() { cases.values.push(from_py(&cases.list.get_item(i)?.get_item(intern!(py, "output"))?).ok()); }
            match &cases.values[i] {
                Some(want) => if !same(&v, want, t) { return Ok(Fit::No); },
                None => return Ok(Fit::Python(i, to_py(py, &v)?)),
            }
            i += 1; continue;
        }
        let got = match dump(&v) { Ok(s) => s, Err(_) => return Ok(Fit::Python(i, to_py(py, &v)?)) };
        if i == cases.wants.len() { cases.wants.push(text::text(&cases.list.get_item(i)?.get_item(intern!(py, "output"))?)); }
        match &cases.wants[i] {
            Some(want) => if got != *want { return Ok(Fit::No); },
            None => return Ok(Fit::Python(i, to_py(py, &v)?)),
        }
        i += 1;
    }
    Ok(Fit::Yes)
}

/// One program against the cases: True, False, or (case, value) for Python to go on from.
#[pyfunction]
#[pyo3(signature = (k, meter, p, cases, ty=None))]
pub(crate) fn run_fits<'py>(py: Python<'py>, k: PyRef<'py, Kernel>, meter: Option<Bound<'py, MeterCore>>, p: &Bound<'py, PyAny>, cases: &Bound<'py, PyList>, ty: Option<&Bound<'py, PyAny>>) -> PyResult<Bound<'py, PyAny>> {
    let mut cs = Cases { list: cases, inputs: vec![], wants: vec![], ty: ty.map(read_type).transpose()?, values: vec![] };
    Ok(match fit(&k, py, meter.as_ref(), p, &mut cs)? {
        Fit::Yes => PyBool::new(py, true).to_owned().into_any(),
        Fit::No => PyBool::new(py, false).to_owned().into_any(),
        Fit::Failed(e) => return Err(exception(py, e)),
        Fit::Python(i, v) => (i, v).into_pyobject(py)?.into_any(),
    })
}

/// The first of programs[start:] that fits the cases; a program that fails with one of ERR does not fit. Returns (index, state, rest):
/// 'fits', 'none', 'time' (the real time allowed is over, index not tested), or 'python' with rest = (case, value) as run_fits.
#[pyfunction]
#[pyo3(signature = (k, meter, programs, cases, start=0, seconds=None, ty=None))]
#[allow(clippy::type_complexity)]
pub(crate) fn run_first_fit<'py>(py: Python<'py>, k: PyRef<'py, Kernel>, meter: Option<Bound<'py, MeterCore>>, programs: &Bound<'py, PyList>, cases: &Bound<'py, PyList>, start: usize,
                                 seconds: Option<f64>, ty: Option<&Bound<'py, PyAny>>) -> PyResult<(usize, &'static str, Option<(usize, Bound<'py, PyAny>)>)> {
    let t0 = std::time::Instant::now();
    let mut cs = Cases { list: cases, inputs: vec![], wants: vec![], ty: ty.map(read_type).transpose()?, values: vec![] };
    let mut i = start;
    while i < programs.len() {
        if let Some(s) = seconds { if t0.elapsed().as_secs_f64() > s { return Ok((i, "time", None)); } }
        match fit(&k, py, meter.as_ref(), &programs.get_item(i)?, &mut cs)? {
            Fit::Yes => return Ok((i, "fits", None)),
            Fit::No => {}
            Fit::Failed(e) => {
                let ok = match &e.py { Some(err) => caught(py, err), None => CAUGHT.contains(&e.cls.as_str()) };
                if !ok { return Err(exception(py, e)); }
            }
            Fit::Python(c, v) => return Ok((i, "python", Some((c, v)))),
        }
        i += 1;
    }
    Ok((i, "none", None))
}
