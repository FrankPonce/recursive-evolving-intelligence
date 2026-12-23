//! COMPASS-1 value pool: property signatures of intermediate values against the task's target outputs, for learned
//! scorers (BUSTLE-style property signatures; a CrossBeam-style operand selector) that read the whole pool in one batch
//! instead of one Python callback per value. Pure Rust over kernel values (no Python): the bindings live in search.rs
//! (Search.pool_export), so this core is reusable from any host.

use super::*;

/// property bits of one value against one target output
pub(crate) const P_UNDEF: u8 = 1;          // the program raised / is undefined on this input
pub(crate) const P_KIND: u8 = 1 << 1;      // same kind as the target
pub(crate) const P_EQUAL: u8 = 1 << 2;     // equal to the target (same serialization)
pub(crate) const P_LEN: u8 = 1 << 3;       // same length (lists, text, records)
pub(crate) const P_NEAR: u8 = 1 << 4;      // both numbers, |value - target| <= 1
pub(crate) const P_IN_T: u8 = 1 << 5;      // the value occurs in the target (element of a target list / substring of target text)
pub(crate) const P_T_IN: u8 = 1 << 6;      // the target occurs in the value (element of a value list / substring)
pub(crate) const P_EMPTY: u8 = 1 << 7;     // an empty list, text or record

fn len_of(v: &V) -> Option<usize> {
    match v { V::List(x) => Some(x.len()), V::Text(t) => Some(t.chars().count()), V::Rec(m) => Some(m.len()), _ => None }
}

fn num(v: &V) -> Option<f64> {
    match v { V::Int(i) => Some(*i as f64), V::Float(f) => Some(*f), _ => None }
}

/// The same serialization, without writing it: a non-finite number has none, so it equals nothing, 1 is not 1.0, 0.0 is not -0.0.
fn eqv(a: &V, b: &V) -> bool {
    match (a, b) {
        (V::Null, V::Null) => true,
        (V::Bool(x), V::Bool(y)) => x == y,
        (V::Int(x), V::Int(y)) => x == y,
        (V::Float(x), V::Float(y)) => x.is_finite() && x.to_bits() == y.to_bits(),
        (V::Text(x), V::Text(y)) => x == y,
        (V::List(x), V::List(y)) => x.len() == y.len() && x.iter().zip(y).all(|(p, q)| eqv(p, q)),
        (V::Rec(x), V::Rec(y)) => x.len() == y.len() && x.sorted().into_iter().zip(y.sorted()).all(|((k, p), (l, q))| k == l && eqv(p, q)),
        _ => false,
    }
}

fn occurs(x: &V, inside: &V) -> bool {
    match inside {
        V::List(items) => items.iter().any(|e| eqv(e, x)),
        V::Text(t) => matches!(x, V::Text(s) if !s.is_empty() && t.contains(s.as_str())),
        _ => false,
    }
}

/// the property byte of value `v` (None = undefined) against target `t` (None = no usable target)
pub(crate) fn props(v: Option<&V>, t: Option<&V>) -> u8 {
    let v = match v { None => return P_UNDEF, Some(v) => v };
    let mut b = 0u8;
    if len_of(v) == Some(0) { b |= P_EMPTY; }
    let t = match t { None => return b, Some(t) => t };
    if kind(v) == kind(t) { b |= P_KIND; }
    if eqv(v, t) { b |= P_EQUAL; }
    if let (Some(a), Some(c)) = (len_of(v), len_of(t)) { if a == c { b |= P_LEN; } }
    if let (Some(a), Some(c)) = (num(v), num(t)) { if (a - c).abs() <= 1.0 { b |= P_NEAR; } }
    if occurs(v, t) { b |= P_IN_T; }
    if occurs(t, v) { b |= P_T_IN; }
    b
}
