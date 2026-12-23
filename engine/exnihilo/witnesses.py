"""Witness functions as EX-0 capabilities (persistent integration of PROP-1A, 2026-12-02).

A witness says how to recover an operator's arguments from its result (backward reasoning, PROP-0/1):
  inverse     unary op:   x = W(y)
  decompose   binary op:  arg_0 = W_0(y), arg_1 = W_1(y)
  one-sided   binary op:  arg_j = W([y, arg_other])
Implementation = bounded JSON {'op', 'ins', 'out', 'form', 'arg', 'programs': [DSL program, ...]}, never code, so a
witness has the same identity (sha256 of kind + implementation) wherever it was produced.

Receiver side (Genesis): `executor` re-executes the producer's probes with the kernel's own interpreter, and
`certify` independently re-checks the reconstruction property on the exhaustive certification domain before a witness
is admitted. Certification is bounded-domain evidence only; at use time every proposal is checked again
(exnihilo/backward.py), so soundness on a task never rests on the certificate.

The PROP-1A confirmed archive (PREREG_PROP1A) is an immutable reference: `load_archive` refuses any file whose sha256
differs from CONFIRMED_ARCHIVE_SHA256. New discoveries enter as new capabilities with their own lineage.
"""
import contextlib
import hashlib
import itertools
import json
from pathlib import Path

from . import cosmos, exchange
from .cosmos import dump, execute
from .domains import installed
from .substrates import A3, HIGHER_OPS, higher_installed

KIND = 'witness'
FORMS = ('inverse', 'decompose', 'one-sided')
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)
CONFIRMED_ARCHIVE = 'results/prop1-v2-2026-12-02/witnesses.json'
CONFIRMED_ARCHIVE_SHA256 = '4dd72670ef03a770a8ca048aa5d255036f863ca4b56c02ea33503f03e71e5a1c'
DOMAIN = {'number': 'all ints -4..6', 'list': 'all lists of length <= 3 over -1..2'}
X = ['input']


def substrate():
    """base + A3 + higher-order operators; reentrant (installs only what is not installed yet)."""
    s = contextlib.ExitStack()
    if not all(n in cosmos.OPS for n in A3): s.enter_context(installed(A3))
    if not all(n in cosmos.HIGHER for n in HIGHER_OPS): s.enter_context(higher_installed(HIGHER_OPS))
    return s


def domain(k):
    if k == 'number': return list(range(-4, 7))
    return [list(p) for n in range(0, 4) for p in itertools.product(range(-1, 3), repeat=n)]


def call(op, args):
    """Apply an operator through the kernel's own implementation, with the kernel's value bounds."""
    y = cosmos.OPS[op][2](*args); cosmos.bounded(y); return y


def impl(op, ins, out, form, arg, programs):
    if form not in FORMS: raise ValueError(f'unknown form {form}')
    return {'op': op, 'ins': list(ins), 'out': out, 'form': form, 'arg': arg, 'programs': [json.loads(json.dumps(p)) for p in programs]}


def executor(implementation, probe):
    """EX-0 executor for kind 'witness': the witness programs' outputs on one probe (kernel interpreter)."""
    with substrate():
        return [execute(p, probe, {}) for p in implementation['programs']]


def _points(implementation):
    """(args, y, z) for every domain point where the operator is defined; z is the witness input."""
    I = implementation; op, ins, form, j = I['op'], I['ins'], I['form'], I['arg']
    for args in itertools.product(*[domain(k) for k in ins]):
        args = list(args)
        try: y = call(op, args)
        except ERR: continue
        if isinstance(y, dict): continue
        yield args, y, ([y, args[1 - j]] if form == 'one-sided' else y)


def certify(implementation):
    """Fraction of exhaustive-domain points where the reconstruction property holds: the operator applied to the
    witness's reconstruction reproduces y (reconstruction, not equality to the original argument)."""
    I = implementation; ok = tot = 0
    for args, y, z in _points(I):
        tot += 1
        try:
            w = [execute(p, z, {}) for p in I['programs']]
            if I['form'] == 'inverse': rec = [w[0]]
            elif I['form'] == 'decompose': rec = [w[0], w[1]]
            else: rec = list(args); rec[I['arg']] = w[0]
            ok += dump(call(I['op'], rec)) == dump(y)
        except ERR: pass
    return (ok / tot if tot else 0.0), tot


def signature_ok(implementation):
    """The declared argument kinds must be instances of the kernel's operator signature ('*' = any)."""
    I = implementation
    if I['op'] not in cosmos.OPS: return False
    kin, kout = cosmos.OPS[I['op']][0], cosmos.OPS[I['op']][1]
    if len(kin) != len(I['ins']) or kout not in ('*', I['out']): return False
    if I['form'] == 'inverse' and len(kin) != 1: return False
    if I['form'] != 'inverse' and len(kin) != 2: return False
    if I['form'] == 'decompose' and len(I['programs']) != 2: return False
    if I['form'] != 'decompose' and len(I['programs']) != 1: return False
    return all(a == '*' or a == b for a, b in zip(kin, I['ins']))


def validator(cap):
    """Receiver's own test (EX-0 `validators`): kernel-signature compatibility, then independent re-certification on
    the exhaustive domain. Only fully certified witnesses are admitted."""
    I = cap['implementation']
    with substrate():
        if not signature_ok(I): return False, 'signature incompatible with the kernel operator'
        frac, tot = certify(I)
    if tot == 0: return False, 'operator undefined on the certification domain'
    if frac < 1.0: return False, f'reconstruction holds on {frac:.3f} of {tot} domain points (certified requires 1.0)'
    return True, f're-certified on {tot} domain points'


def probes(implementation, n=16):
    with substrate():
        return [z for _, _, z in itertools.islice(_points(implementation), 0, None, 7)][:n]


def capability(implementation, origin, lineage=(), acquisition_cost=None, evidence=(), limitations=()):
    """An EX-0 contract for one witness (producer side)."""
    with substrate():
        return exchange.capability(KIND, implementation, origin, probes(implementation), executor,
                                   input_types=implementation['ins'], output_type=implementation['out'], lineage=lineage,
                                   acquisition_cost=acquisition_cost, evidence=evidence,
                                   limitations=list(limitations) + [f'certified on a bounded exhaustive domain only ({DOMAIN})'],
                                   substrate='base+A3')


def registry():
    """A receiver registry (Genesis side) for witnesses."""
    return exchange.Registry({KIND: executor}, substrates={KIND: 'base+A3'}, validators={KIND: validator}, max_probe_seconds=30.0)


def sha256_file(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_archive(path=None, expected_sha256=CONFIRMED_ARCHIVE_SHA256, root=None):
    """Capabilities for the certified witnesses of a discovery archive (prop1_witness.py discover format).
    Decompositions are paired by full typed signature. Refuses an archive whose sha256 differs from expected_sha256
    (pass None only for new, not-yet-confirmed archives)."""
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    p = Path(path) if path else root / CONFIRMED_ARCHIVE
    h = sha256_file(p)
    if expected_sha256 is not None and h != expected_sha256: raise ValueError(f'archive sha256 {h} differs from the confirmed reference')
    A = json.loads(p.read_text(encoding='utf-8')); caps = []; dec = {}
    origin = 'cosmos:prop1a-v2' if h == CONFIRMED_ARCHIVE_SHA256 else 'cosmos:archive'
    for r in A['witnesses']:
        if r.get('class') != 'certified': continue
        op, ins, o, form, j = r['slot']
        if form == 'decompose': dec.setdefault((op, tuple(ins), o), {})[j] = r; continue
        I = impl(op, ins, o, form, j if form == 'one-sided' else 0, [r['program']])
        caps.append(capability(I, origin, lineage=[f'archive:{h}'], acquisition_cost={'cpu_seconds': r.get('cpu')},
                               evidence=[{'by': 'producer certification', 'domain_fraction': r['domain_fraction'], 'domain_points': r['domain_points']}]))
    for (op, ins, o), v in dec.items():
        if 0 in v and 1 in v:
            I = impl(op, ins, o, 'decompose', None, [v[0]['program'], v[1]['program']])
            caps.append(capability(I, origin, lineage=[f'archive:{h}'], acquisition_cost={'cpu_seconds': (v[0].get('cpu') or 0) + (v[1].get('cpu') or 0)},
                                   evidence=[{'by': 'producer certification', 'domain_fraction': v[0]['domain_fraction'], 'domain_points': v[0]['domain_points']}]))
    return caps


def human_witnesses():
    """PROP-0's hand-written witnesses that the typed DSL can express (origin 'human:prop0'): reverse, d_cons, d_snoc,
    pair, add, subtract. concat and d_mul have no typed-DSL witness (d_head is number-typed; no division operator);
    they exist only as Python in examples/prop1_parity.py and cannot be EX-0 capabilities."""
    H = [impl('reverse', ['list'], 'list', 'inverse', 0, [['reverse', X]]),
         impl('d_cons', ['number', 'list'], 'list', 'decompose', None, [['d_head', X], ['d_tail', X]]),
         impl('d_snoc', ['list', 'number'], 'list', 'decompose', None, [['d_init', X], ['d_last', X]]),
         impl('pair', ['number', 'number'], 'list', 'decompose', None, [['d_head', X], ['d_last', X]]),
         impl('add', ['number', 'number'], 'number', 'one-sided', 1, [['subtract', ['d_head', X], ['d_last', X]]]),
         impl('subtract', ['number', 'number'], 'number', 'one-sided', 1, [['subtract', ['d_last', X], ['d_head', X]]])]
    return [capability(I, 'human:prop0', evidence=[{'by': 'hand-written (PROP-0)'}]) for I in H]
