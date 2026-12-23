"""GUIDE-2b features: the native kernel (featk.c) and its Python reference.

  enc = encode(keys)              once per record: values -> flat arrays (flags values the kernel cannot represent)
  F = features(enc, target_key)   per target: code [n], kind0 [n], T, D [n, 41] in cards.RELATIONS order
  python_features(keys, target)   the reference definitions (cards.holds and the 14 property bits), for tests and for
                                  flagged values

The kernel must equal the reference exactly (tests/test_guide2b_kernel.py and the run's own gate on recorded values).
"""
import ctypes
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'SMALL-GUIDE'))
import cards as C  # noqa: E402

N_BITS = 14
C_ORDER = ['ll:len_eq', 'll:len_le', 'll:len_ge', 'll:len_minus_1', 'll:len_plus_1', 'll:len_half',
           'll:y_set_in_a', 'll:a_set_in_y', 'll:y_multi_in_a', 'll:a_multi_in_y', 'll:y_subseq_a', 'll:a_subseq_y',
           'll:y_block_a', 'll:a_block_y', 'll:y_prefix_a', 'll:a_prefix_y', 'll:y_suffix_a', 'll:a_suffix_y',
           'll:max_le', 'll:min_ge', 'll:pointwise_ge', 'll:pointwise_le', 'll:elementwise', 'll:same_head', 'll:same_last',
           'ln:y_in_a', 'ln:y_le_max', 'ln:y_ge_min', 'ln:y_is_len', 'ln:y_le_len',
           'nl:a_in_y', 'nl:a_is_head', 'nl:a_is_last', 'nl:len_is_a', 'nl:len_le_a',
           'nn:num_ge', 'nn:num_le', 'nn:num_eq', 'nn:a_divides_y', 'nn:abs_le', 'nn:abs_ge']
assert sorted(C_ORDER) == list(C.RELATIONS), 'kernel relation table differs from cards.RELATIONS'
PERM = np.array([C_ORDER.index(r) for r in C.RELATIONS])      # kernel column for each cards.RELATIONS column
LIM = 1 << 62
KINDS = ('list', 'number', 'bool', 'other')


# ---- reference ---------------------------------------------------------------------------------------------------------
def _kind(x):
    if type(x) is bool:
        return 'bool'
    if type(x) in (int, float):
        return 'number'
    if isinstance(x, list):
        return 'list'
    return 'other'


def ref_bits(v, t):
    tk = _kind(t[0]); bits = [True] * N_BITS; k = _kind(v[0])
    for a, y in zip(v, t):
        al, yl = isinstance(a, list), isinstance(y, list)
        an, yn = type(a) in (int, float) and type(a) is not bool, type(y) in (int, float) and type(y) is not bool
        bits[0] = bits[0] and a == y
        bits[1] = bits[1] and k == tk
        bits[2] = bits[2] and al and yl and len(a) == len(y)
        bits[3] = bits[3] and al and yl and len(a) < len(y)
        bits[4] = bits[4] and al and yl and len(a) > len(y)
        flat = al and yl and all(type(e) is int for e in a) and all(type(e) is int for e in y)
        bits[5] = bits[5] and flat and sorted(a) == sorted(y)
        bits[6] = bits[6] and flat and set(a) <= set(y)
        bits[7] = bits[7] and flat and set(y) <= set(a)
        bits[8] = bits[8] and flat and y[:len(a)] == a
        bits[9] = bits[9] and flat and len(a) <= len(y) and (not a or y[len(y) - len(a):] == a)
        bits[10] = bits[10] and an and yl and a == len(y)
        bits[11] = bits[11] and an and yl and a in y
        bits[12] = bits[12] and an and yn and a < y
        bits[13] = bits[13] and an and yn and a > y
    return sum(1 << i for i, x in enumerate(bits) if x), KINDS.index(k)


def ref_rel(v, t):
    T = np.zeros(len(C.RELATIONS), np.int64); D = np.zeros(len(C.RELATIONS), np.int64)
    for ri, rel in enumerate(C.RELATIONS):
        for a, y in zip(v, t):
            h = C.holds(rel, a, y)
            if h is not None:
                D[ri] += 1; T[ri] += bool(h)
    return T, D


def python_features(keys, target_key, want_rel=True, idx=None):
    t = json.loads(target_key); idx = range(len(keys)) if idx is None else idx
    out = {}
    for i in idx:
        v = json.loads(keys[i]); code, k = ref_bits(v, t)
        out[i] = (code, k) + (ref_rel(v, t) if want_rel else (None, None))
    return out


# ---- encoding ----------------------------------------------------------------------------------------------------------
def _safe(x):
    """No bool or float anywhere inside, and every integer within the kernel's range (then Python equality equals
    equality of the canonical serialization)."""
    if type(x) in (bool, float):
        return False
    if type(x) is int:
        return -LIM < x < LIM
    if isinstance(x, list):
        return all(_safe(e) for e in x)
    if isinstance(x, dict):
        return all(_safe(v) for v in x.values())
    return x is None or isinstance(x, str)


def _ex_kind(x):
    if type(x) is bool:
        return 1
    if type(x) is int:
        return 0 if -LIM < x < LIM else 3
    if isinstance(x, list):
        if all(type(e) is int and -LIM < e < LIM for e in x):
            return 2
        if all(type(e) is bool or (type(e) is int and -LIM < e < LIM) for e in x):
            return 6                                   # ints and bools, at least one bool
        if all(isinstance(e, (list, dict, str)) or e is None for e in x) and _safe(x):   # no number inside
            return 4
        return 3
    return 5 if _safe(x) else 3


def _hash(x):
    import hashlib
    return int.from_bytes(hashlib.blake2b(json.dumps(x, sort_keys=True, separators=(',', ':')).encode(), digest_size=8).digest(), 'little', signed=True)


def encode(keys):
    vals = [json.loads(k) for k in keys]
    nex = len(vals[0]) if vals else 0
    n = len(vals)
    vk = np.zeros((n, nex), np.int8); vnum = np.zeros((n, nex), np.int64); vhash = np.zeros((n, nex), np.int64)
    voff = np.zeros((n, nex), np.int64); vlen = np.zeros((n, nex), np.int64); data = []
    flag = np.zeros(n, np.int8)
    for i, v in enumerate(vals):
        if len(v) != nex:
            flag[i] = 1; continue
        for e, x in enumerate(v):
            k = _ex_kind(x); vk[i, e] = k
            if k == 3:
                flag[i] = 1
            elif k in (2, 6):
                voff[i, e] = len(data); vlen[i, e] = len(x); data.extend(int(q) for q in x)
            elif k == 4:
                vlen[i, e] = len(x); vhash[i, e] = _hash(x)
            elif k == 5:
                vhash[i, e] = _hash(x)
            else:
                vnum[i, e] = int(x)
    return {'keys': keys, 'nex': nex, 'vk': vk, 'vnum': vnum, 'voff': voff, 'vlen': vlen, 'vhash': vhash,
            'data': np.array(data if data else [0], np.int64), 'flag': flag}


# ---- the kernel ----------------------------------------------------------------------------------------------------------
_LIB = [None]


def lib_path():
    return HERE / ('_featk_native.dll' if os.name == 'nt' else '_featk_native.so')   # never importable as featk


def build():
    out = lib_path()
    subprocess.run(['gcc', '-O2', '-shared', '-fPIC', '-o', str(out), str(HERE / 'featk.c')], check=True)
    return out


def load():
    if _LIB[0] is None:
        p = lib_path()
        if not p.exists():
            return None
        lib = ctypes.CDLL(str(p))
        P = ctypes.c_void_p
        lib.featk.argtypes = [ctypes.c_int64, ctypes.c_int64, P, P, P, P, P, P, P, P, P, P, P, P, P, ctypes.c_int, P, P, P]
        lib.featk.restype = None
        _LIB[0] = lib
    return _LIB[0]


def _ptr(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def features(enc, target_key, want_rel=True, native=True):
    """code [n] int32, kind0 [n] int8, T, D [n, 41] (cards.RELATIONS order) or None. Flagged values and targets the
    kernel cannot represent go through the Python reference. native=False: Python reference only (timing and tests)."""
    n, nex = len(enc['keys']), enc['nex']
    t = json.loads(target_key)
    tk = np.array([_ex_kind(x) for x in t], np.int8)
    code = np.zeros(n, np.int32); kind0 = np.zeros(n, np.int8)
    T = np.zeros((n, 41), np.uint8) if want_rel else None; D = np.zeros((n, 41), np.uint8) if want_rel else None
    lib = load() if native else None
    py_idx = list(range(n))
    if lib is not None and len(t) == nex and not (tk == 3).any():
        tnum = np.array([int(x) if k in (0, 1) else 0 for x, k in zip(t, tk)], np.int64)
        tlen = np.array([len(x) if k in (2, 4, 6) else 0 for x, k in zip(t, tk)], np.int64)
        thash = np.array([_hash(x) if k in (4, 5) else 0 for x, k in zip(t, tk)], np.int64)
        flen = np.array([len(x) if k in (2, 6) else 0 for x, k in zip(t, tk)], np.int64)
        toff = np.concatenate([[0], np.cumsum(flen)[:-1]]).astype(np.int64)
        tdata = np.array([int(e) for x, k in zip(t, tk) if k in (2, 6) for e in x] or [0], np.int64)
        Tk = np.zeros((n, 41), np.uint8); Dk = np.zeros((n, 41), np.uint8)
        lib.featk(n, nex, _ptr(enc['vk']), _ptr(enc['vnum']), _ptr(enc['voff']), _ptr(enc['vlen']), _ptr(enc['data']),
                  _ptr(enc['vhash']), _ptr(tk), _ptr(tnum), _ptr(toff), _ptr(tlen), _ptr(tdata), _ptr(thash),
                  _ptr(enc['flag']), int(want_rel),
                  _ptr(code), _ptr(Tk), _ptr(Dk))
        k0 = enc['vk'][:, 0]
        kind0 = np.select([k0 == 0, k0 == 1, (k0 == 2) | (k0 == 4) | (k0 == 6)], [1, 2, 0], 3).astype(np.int8)   # list 0, number 1, bool 2, other 3
        if want_rel:
            T[:] = Tk[:, PERM]; D[:] = Dk[:, PERM]
        py_idx = [int(i) for i in np.flatnonzero(enc['flag'])]
    for i, (c, k, Ti, Di) in python_features(enc['keys'], target_key, want_rel, py_idx).items():
        code[i] = c; kind0[i] = k
        if want_rel:
            T[i] = Ti; D[i] = Di
    return code, kind0, T, D
