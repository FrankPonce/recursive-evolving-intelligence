//! NEURO-C2's scores, softmax and sampler (rei/neuro_c2.py propose, mode 'sample'), equal to the Python bit for bit:
//! experiments/NATIVE-NC2/PLAN.md step 3a. Python keeps the pool's values, the features, the programs and the work charges.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

const N_V: usize = 20;            // features of a value; the weights of later argument positions have 4 more, for the pair
const LEN: u8 = 1 << 3;           // property bits read by pair_features (pool.rs P_LEN, P_IN_T)
const IN_T: u8 = 1 << 5;

extern "C" { fn exp(x: f64) -> f64; }       // the C library's, which Python's math.exp calls

/// sum() of Python 3.12 over floats: from the whole number 0, with Neumaier's correction, added at the end if it is finite
#[derive(Clone, Copy)]
struct PySum { first: bool, f: f64, c: f64 }

impl PySum {
    fn new() -> Self { PySum { first: true, f: 0.0, c: 0.0 } }
    #[inline]
    fn add(&mut self, x: f64) {
        if self.first { self.first = false; self.f = 0.0 + x; return; }
        let t = self.f + x;
        if self.f.abs() >= x.abs() { self.c += (self.f - t) + x; } else { self.c += (x - t) + self.f; }
        self.f = t;
    }
    fn get(&self) -> f64 { if self.c != 0.0 && self.c.is_finite() { self.f + self.c } else { self.f } }
}

fn py_sum(xs: impl Iterator<Item = f64>) -> f64 { let mut s = PySum::new(); for x in xs { s.add(x); } s.get() }

/// Python's random.Random from its state (getstate()[1]): random() only
struct Mt { s: Vec<u32>, i: usize }

impl Mt {
    fn next(&mut self) -> u32 {
        if self.i >= 624 {
            for k in 0..624 {
                let y = (self.s[k] & 0x8000_0000) | (self.s[(k + 1) % 624] & 0x7fff_ffff);
                self.s[k] = self.s[(k + 397) % 624] ^ (y >> 1) ^ (if y & 1 == 1 { 0x9908_b0df } else { 0 });
            }
            self.i = 0;
        }
        let mut y = self.s[self.i]; self.i += 1;
        y ^= y >> 11; y ^= (y << 7) & 0x9d2c_5680; y ^= (y << 15) & 0xefc6_0000; y ^ (y >> 18)
    }
    fn random(&mut self) -> f64 {
        let a = (self.next() >> 5) as f64; let b = (self.next() >> 6) as f64;
        (a * 67108864.0 + b) * (1.0 / 9007199254740992.0)
    }
}

/// a node of UniqueRandomizer's tree; `open` once its probabilities are set
struct Node { parent: usize, idx: usize, open: bool, done: bool, probs: Vec<f64>, sum: f64, mass: Vec<f64>, kids: Vec<usize>, total: f64 }

impl Node {
    fn new(parent: usize, idx: usize) -> Self { Node { parent, idx, open: false, done: false, probs: vec![], sum: 0.0, mass: vec![], kids: vec![], total: 0.0 } }
}

const NONE: usize = usize::MAX;

#[pyclass]
pub struct Nc2 { kinds: Vec<u8>, sigs: Vec<Vec<u8>>, vf: Vec<[f64; N_V]>, rng: Mt }

impl Nc2 {
    /// position_logits and _softmax for the values of kind `kind`: (index, probability) in pool order; the others have probability 0
    fn probs(&self, kind: u8, w: &[f64], base: &[(usize, f64)], prev: Option<usize>) -> Option<Vec<f64>> {
        let zs: Vec<f64> = base.iter().map(|&(i, z)| match prev {
            None => z,
            Some(p) => {
                let (a, b) = (&self.sigs[p], &self.sigs[i]); let m = a.len().max(1) as f64;
                let both = |bit: u8| a.iter().zip(b).filter(|(x, y)| *x & bit != 0 && *y & bit != 0).count() as f64 / m;
                let pf = [if p == i { 1.0 } else { 0.0 }, if self.kinds[p] == kind { 1.0 } else { 0.0 }, both(LEN), both(IN_T)];
                z + py_sum(w.iter().skip(N_V).zip(pf).map(|(x, y)| x * y))      // the pool holds each behaviour once: equal values = same entry
            }
        }).collect();
        let mut it = zs.iter().copied(); let mut mx = it.next()?;
        for z in it { if z > mx { mx = z; } }
        let ex: Vec<f64> = zs.iter().map(|z| unsafe { exp(z - mx) }).collect();
        // the zeros of the other kinds change neither the running sum nor its correction, except that a leading one makes the start 0.0, as here
        let s = py_sum(ex.iter().copied());
        let mut out = vec![0.0; self.kinds.len()];
        for (&(i, _), e) in base.iter().zip(&ex) { out[i] = e / s; }
        Some(out)
    }
}

#[pymethods]
impl Nc2 {
    /// `state`: random.Random(seed).getstate()[1]
    #[new]
    fn new(state: Vec<u32>) -> PyResult<Self> {
        if state.len() != 625 || state[624] > 624 { return Err(PyValueError::new_err("not a random.Random state")); }
        Ok(Nc2 { kinds: vec![], sigs: vec![], vf: vec![], rng: Mt { i: state[624] as usize, s: state[..624].to_vec() } })
    }

    fn state(&self) -> Vec<u32> { let mut v = self.rng.s.clone(); v.push(self.rng.i as u32); v }

    fn random(&mut self) -> f64 { self.rng.random() }

    /// one more pool value: kind number, property byte per input, value_features
    fn add(&mut self, kind: u8, sig: &[u8], vf: Vec<f64>) -> PyResult<()> {
        let vf: [f64; N_V] = vf.try_into().map_err(|_| PyValueError::new_err("20 features expected"))?;
        self.kinds.push(kind); self.sigs.push(sig.to_vec()); self.vf.push(vf); Ok(())
    }

    /// propose(..., mode='sample'): (argument tuples, number of position_logits calls). kinds and weights per argument position.
    fn propose(&mut self, kinds: Vec<u8>, w: Vec<Vec<f64>>, k: usize, tries: usize) -> PyResult<(Vec<Vec<usize>>, usize)> {
        if kinds.is_empty() || kinds.len() != w.len() { return Err(PyValueError::new_err("one weight vector per argument position")); }
        let mut base: Vec<Option<Vec<(usize, f64)>>> = vec![None; kinds.len()];       // the values' own sums, once per position
        let mut t = vec![Node::new(NONE, 0)]; let (mut out, mut calls) = (vec![], 0usize);
        'tries: for _ in 0..tries {
            if out.len() >= k || (t[0].open && t[0].total <= 0.0) { break; }
            let mut cur = 0; let mut pre: Vec<usize> = vec![];
            for pos in 0..kinds.len() {
                if !t[cur].open {
                    calls += 1;
                    let b = base[pos].get_or_insert_with(|| (0..self.kinds.len()).filter(|&i| self.kinds[i] == kinds[pos])
                        .map(|i| (i, py_sum(w[pos].iter().take(N_V).zip(&self.vf[i]).map(|(x, y)| x * y)))).collect());
                    let p = match self.probs(kinds[pos], &w[pos], b, pre.last().copied()) { Some(p) => p, None => break 'tries };
                    let s = py_sum(p.iter().copied()); let n = &mut t[cur];
                    n.open = true; n.sum = s; n.total = s; n.mass = p.clone(); n.kids = vec![NONE; p.len()]; n.probs = p;
                }
                let n = &t[cur];
                if n.total <= 0.0 { break 'tries; }
                let r = self.rng.random() * n.total; let (mut acc, mut pick, mut last) = (0.0, NONE, NONE);
                for (i, &m) in n.mass.iter().enumerate() {
                    if m <= 0.0 { continue; }
                    acc += m; last = i;
                    if r < acc { pick = i; break; }
                }
                if pick == NONE { pick = last; }
                if pick == NONE { break 'tries; }
                if t[cur].kids[pick] == NONE { let id = t.len(); t.push(Node::new(cur, pick)); t[cur].kids[pick] = id; }
                cur = t[cur].kids[pick]; pre.push(pick);
            }
            t[cur].done = true; t[cur].total = 0.0;                                    // complete()
            while t[cur].parent != NONE {
                let (p, i) = (t[cur].parent, t[cur].idx); let n = &t[cur];
                let m = if n.done || n.total == 0.0 { 0.0 } else { t[p].probs[i] * (n.total / if n.sum > 1e-300 { n.sum } else { 1e-300 }) };
                t[p].mass[i] = m; let s = py_sum(t[p].mass.iter().copied()); t[p].total = s; cur = p;
            }
            out.push(pre);
        }
        Ok((out, calls))
    }
}

/// Python's sum() and exp() as computed here (rei/neuro_c2.py compares them with Python's before using this module; tests)
#[pyfunction]
pub fn nc2_sum(xs: Vec<f64>) -> f64 { py_sum(xs.into_iter()) }

#[pyfunction]
pub fn nc2_exp(x: f64) -> f64 { unsafe { exp(x) } }
