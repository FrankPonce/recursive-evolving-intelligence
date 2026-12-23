//! NATIVE-CORE 2b: work.Meter's arithmetic (charge, units, check, seconds) as the base class of a Python subclass that is also a
//! work.Meter (rei/native_meter.py). The counters stay in the same Python dict, so everything that reads or changes `meter.c`
//! works as before. Whatever is not a plain i64 (counts, rates, amounts) or an unusual limit goes to the Python method
//! before anything has changed. The rates are read when `units_rate` is set; REI never changes that dict in place.

use super::*;
use pyo3::intern;

const SCALE: i128 = 100_000_000_000;                       // work.SCALE (native_meter.install compares them)

fn budget_key<'py>(py: Python<'py>, k: usize) -> &'py Bound<'py, PyString> {
    match k {
        0 => intern!(py, "generated"),
        1 => intern!(py, "executed"),
        2 => intern!(py, "visits_logical"),
        3 => intern!(py, "executions"),
        4 => intern!(py, "witness_ops"),
        5 => intern!(py, "structural"),
        _ => intern!(py, "retrieval"),
    }
}

/// An exact Python int within i64.
fn small(o: &Bound<'_, PyAny>) -> Option<i64> {
    if !o.is_exact_instance_of::<PyInt>() { return None; }
    o.extract::<i64>().ok()
}

fn count<'py>(c: &Bound<'py, PyDict>, k: &Bound<'py, PyAny>) -> Option<i64> {
    small(&c.get_item(k).ok()??)
}

enum Limit {
    Off,
    Units(i64),
    Other,
}

#[pyclass(subclass)]
pub(crate) struct MeterCore {
    c: Py<PyAny>,
    units_rate: Py<PyAny>,
    limit: Py<PyAny>,
    defer: Py<PyAny>,
    rates: Option<[i64; 7]>,
    cap: Limit,
    deferred: Option<bool>,
}

impl MeterCore {
    /// Meter.units(), or None when Python must do it.
    fn total(&self, py: Python<'_>) -> Option<i128> {
        let (c, rates) = (self.c.bind(py).downcast_exact::<PyDict>().ok()?, self.rates.as_ref()?);
        let mut sum = 0i128;
        for (k, rate) in rates.iter().enumerate() {
            sum += *rate as i128 * count(c, budget_key(py, k).as_any())? as i128;
        }
        Some(sum)
    }

    /// Meter.charge: is the allowance crossed? None: nothing has changed and Python must do it.
    fn add<'py>(&self, py: Python<'py>, k: &Bound<'py, PyAny>, n: Option<&Bound<'py, PyAny>>) -> Option<bool> {
        let n = match n { Some(n) => small(n)?, None => 1 };
        self.add_count(py, k, n)
    }

    fn add_count<'py>(&self, py: Python<'py>, k: &Bound<'py, PyAny>, n: i64) -> Option<bool> {
        let c = self.c.bind(py).downcast_exact::<PyDict>().ok()?;
        if !k.is_exact_instance_of::<PyString>() { return None; }
        let new = count(c, k)?.checked_add(n)?;
        let mut over = false;
        if !self.deferred? {
            match self.cap {
                Limit::Off => {}
                Limit::Other => return None,
                Limit::Units(limit) => {
                    let budget = (0..7).find(|i| budget_key(py, *i).is(k)).or_else(|| {
                        let t = k.downcast::<PyString>().ok()?.to_str().ok()?;      // equal text in another object
                        search::BUDGET.iter().position(|b| *b == t)
                    });
                    if let Some(i) = budget {
                        over = self.total(py)? + self.rates.as_ref()?[i] as i128 * n as i128 > limit as i128;
                    }
                }
            }
        }
        c.set_item(k, new).ok()?;
        Some(over)
    }
}

/// WorkExhausted(label), the class taken from the subclass
fn exhausted(me: &Bound<'_, MeterCore>, label: &Bound<'_, PyAny>) -> PyErr {
    match me.getattr(intern!(me.py(), "_exhausted")).and_then(|cls| cls.call1((label,))) {
        Ok(e) => PyErr::from_value(e),
        Err(e) => e,
    }
}

/// meter.charge(k, n) from Rust (run.rs)
pub(crate) fn charge_by(m: &Bound<'_, MeterCore>, k: &Bound<'_, PyString>, n: i64) -> PyResult<()> {
    let done = m.borrow().add_count(m.py(), k.as_any(), n);
    match done {
        Some(false) => Ok(()),
        Some(true) => Err(exhausted(m, k.as_any())),
        None => m.call_method1("_charge_python", (k, n)).map(|_| ()),
    }
}

#[pymethods]
impl MeterCore {
    #[new]
    #[pyo3(signature = (rates=None))]
    fn new(py: Python<'_>, rates: Option<&Bound<'_, PyAny>>) -> Self {
        let _ = rates;                                      // Meter.__init__ reads them
        MeterCore { c: py.None(), units_rate: py.None(), limit: py.None(), defer: 0i64.into_pyobject(py).unwrap().into_any().unbind(),
                    rates: None, cap: Limit::Off, deferred: Some(false) }
    }

    #[getter]
    fn c(&self, py: Python<'_>) -> Py<PyAny> { self.c.clone_ref(py) }
    #[setter]
    fn set_c(&mut self, v: &Bound<'_, PyAny>) { self.c = v.clone().unbind(); }

    #[getter]
    fn units_rate(&self, py: Python<'_>) -> Py<PyAny> { self.units_rate.clone_ref(py) }
    #[setter]
    fn set_units_rate(&mut self, v: &Bound<'_, PyAny>) {
        let read = |d: &Bound<'_, PyDict>| -> Option<[i64; 7]> {
            let mut r = [0i64; 7];
            for (k, x) in r.iter_mut().enumerate() { *x = count(d, budget_key(v.py(), k).as_any())?; }
            Some(r)
        };
        self.rates = v.downcast_exact::<PyDict>().ok().and_then(read);
        self.units_rate = v.clone().unbind();
    }

    #[getter]
    fn limit(&self, py: Python<'_>) -> Py<PyAny> { self.limit.clone_ref(py) }
    #[setter]
    fn set_limit(&mut self, v: &Bound<'_, PyAny>) {
        self.cap = if v.is_none() { Limit::Off } else { match small(v) { Some(n) => Limit::Units(n), None => Limit::Other } };
        self.limit = v.clone().unbind();
    }

    #[getter]
    fn defer(&self, py: Python<'_>) -> Py<PyAny> { self.defer.clone_ref(py) }
    #[setter]
    fn set_defer(&mut self, v: &Bound<'_, PyAny>) {
        self.deferred = small(v).map(|n| n != 0);
        self.defer = v.clone().unbind();
    }

    #[pyo3(signature = (k, n=None))]
    fn charge(slf: &Bound<'_, Self>, k: &Bound<'_, PyAny>, n: Option<&Bound<'_, PyAny>>) -> PyResult<()> {
        let done = slf.borrow().add(slf.py(), k, n);
        match done {
            Some(false) => Ok(()),
            Some(true) => Err(exhausted(slf, k)),
            None => match n {
                Some(n) => slf.call_method1("_charge_python", (k, n)).map(|_| ()),
                None => slf.call_method1("_charge_python", (k,)).map(|_| ()),
            },
        }
    }

    fn check(slf: &Bound<'_, Self>) -> PyResult<()> {
        let over = {
            let me = slf.borrow();
            match me.cap {
                Limit::Off => Some(false),
                Limit::Other => None,
                Limit::Units(limit) => me.total(slf.py()).map(|t| t > limit as i128),
            }
        };
        match over {
            Some(false) => Ok(()),
            Some(true) => Err(exhausted(slf, intern!(slf.py(), "batch").as_any())),
            None => slf.call_method0("_check_python").map(|_| ()),
        }
    }

    fn units<'py>(slf: &Bound<'py, Self>) -> PyResult<Bound<'py, PyAny>> {
        let total = slf.borrow().total(slf.py());
        match total {
            Some(t) => match i64::try_from(t) {
                Ok(t) => Ok(t.into_pyobject(slf.py())?.into_any()),
                Err(_) => Ok(t.into_pyobject(slf.py())?.into_any()),
            },
            None => slf.call_method0("_units_python"),
        }
    }

    fn seconds<'py>(slf: &Bound<'py, Self>) -> PyResult<Bound<'py, PyAny>> {
        let total = slf.borrow().total(slf.py());
        match total {
            Some(t) => Ok(PyFloat::new(slf.py(), search::div_round(t, SCALE)).into_any()),
            None => slf.call_method0("_seconds_python"),
        }
    }
}
