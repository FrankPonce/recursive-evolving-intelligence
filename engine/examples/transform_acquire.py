"""First acquisition of program transformations from Cosmos's certified laws (docs/INVENTION_ENGINE.md 43.1 and its
amendments, fixed first). Development material: Cosmos's own laws (results/ob2-factorial-2026-12-02/laws.json).

1. Acquisition: Genesis's plain forward search (traced) over the pg_ program operators, cases = 400 training laws as
   (quoted longer program -> quoted shorter program), 120 s. Candidate transformations = kept programs (first per fit
   mask) fitting at least 5 % of the training laws. No law family is given.
2. Application: T applies to P if T(P) is a smaller program that agrees with P on 16 validation probes, both defined on
   at least 8; the first applicable T (by training coverage) is used once.
3. Arms: IDENTITY, LOOKUP-400, ACQUIRED, LOOKUP-ALL (reference). Held-out laws (2,000) and unfamiliar programs (500
   random unary chains); final agreement on 32 different probes.
Usage: python examples/transform_acquire.py OUT [--secs 120]
"""
import argparse
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import antiunify, programs, pulsar, traces  # noqa: E402
from exnihilo.cosmos import IDENT, dump, execute, size  # noqa: E402
from exnihilo.genesis import Genesis, _ctx  # noqa: E402

LAWS = ROOT / 'results' / 'ob2-factorial-2026-12-02' / 'laws.json'


def chain(p):
    out = []
    while p != IDENT: out.append(p[0]); p = p[1]
    return out


def unchain(ops):
    p = IDENT
    for op in reversed(ops): p = [op, p]
    return p


def probe_lists(seed, n):
    rng = random.Random(seed); out = [[], [0], [1, 1]]
    while len(out) < n: out.append([rng.randint(0, 9) for _ in range(rng.randint(1, 7))])
    return out


def run(p, x):
    try: return dump(execute(p, x, {}))
    except Exception: return None


def agrees(p, q, probes, min_defined):
    a = [run(p, x) for x in probes]; b = [run(q, x) for x in probes]
    both = [(u, v) for u, v in zip(a, b) if u is not None and v is not None]
    return len(both) >= min_defined and all(u == v for u, v in both) and all((u is None) == (v is None) for u, v in zip(a, b))


def lookup(laws):
    table = sorted(((chain(l), chain(r)) for l, r in laws), key=lambda t: -len(t[0]))
    def apply(p):
        c = chain(p)
        for lc, rc in table:
            if c[:len(lc)] == lc: return unchain(rc + c[len(lc):])
        return None
    return apply


def acquired(transforms, vprobes):
    def apply(p, cost):
        for T in transforms:
            t0 = time.process_time()
            try: out = execute(T, programs.quote(p), {})
            except Exception: out = None
            q = out.get(programs.TAG) if isinstance(out, dict) else None
            ok = q is not None and size(q) < size(p) and agrees(q, p, vprobes, 8)
            cost['validation_cpu'] += time.process_time() - t0
            if ok: return q
        return None
    return apply


def patterns_arm(pats, vprobes, then=None):
    """Anti-unification patterns (section 44), validated per application like ACQUIRED; `then` = a fallback arm."""
    def apply(p, cost):
        for pat in pats:
            t0 = time.process_time(); q = antiunify.rewrite(pat, p)
            ok = q is not None and size(q) < size(p) and agrees(q, p, vprobes, 8)
            cost['validation_cpu'] += time.process_time() - t0
            if ok: return q
        return then(p, cost) if then else None
    return apply


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=120.0)
    ap.add_argument('--sample', type=int, default=0, help='PROG-k (43.4): search on k sampled training laws; 0 = all 400')
    ap.add_argument('--sample-seed', type=int, default=0); ap.add_argument('--control', action='store_true', help='add the supplied positive control')
    ap.add_argument('--antiunify', action='store_true', help='add ANTIUNIFY and BOTH arms (section 44)'); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); g = Genesis()
    laws = json.loads(LAWS.read_text())['certified']; rng = random.Random(431); idx = list(range(len(laws))); rng.shuffle(idx)
    train = [laws[i] for i in idx[:400]]; held = [laws[i] for i in idx[400:2400]]
    ops = sorted({op for l, _ in laws for op in chain(l)}); urng = random.Random(432)
    unfamiliar = [unchain([urng.choice(ops) for _ in range(urng.randint(3, 6))]) for _ in range(500)]
    vprobes = probe_lists(433, 16); fprobes = probe_lists(434, 32)
    overlap = sum(any(chain(l)[:2] == chain(t)[:2] for t, _ in train) for l, _ in held) / len(held)
    with programs.installed():                       # traces.search installs the substrate itself
        search_laws = random.Random(1000 + a.sample_seed).sample(train, a.sample) if a.sample else train
        task = {'cases': [{'input': programs.quote(l), 'output': programs.quote(r)} for l, r in search_laws]}
        t0 = time.process_time(); p, e = traces.search(g, task, seconds=a.secs); acq_cpu = time.process_time() - t0
    with _ctx(g.state['substrate']), programs.installed():
        kept = [e.trace['masks'][m]['program'] for m in e.trace['masks']] + ([p] if p is not None else [])
    with _ctx(g.state['substrate']), programs.installed():                     # re-score every kept program on all 400
        def cov(T):
            c = 0
            for l, r in train:
                try: c += execute(T, programs.quote(l), {}) == programs.quote(r)
                except Exception: pass
            return c
        scored = sorted(((cov(T), T) for T in kept), key=lambda t: -t[0])
        transforms = [T for c, T in scored if c >= 0.05 * len(train)]
        cover = {json.dumps(T): c for c, T in scored if c >= 0.05 * len(train)}
        ms = list(e.trace['masks'])
        if a.control: transforms_control = [['pg_wrap', ['pg_head', ['input']], ['pg_arg0', ['pg_arg0', ['pg_arg0', ['input']]]]]]
        arms = {'IDENTITY': lambda q, c: None, 'LOOKUP-400': (lambda f: lambda q, c: f(q))(lookup(train)),
                'ACQUIRED': acquired(transforms, vprobes), 'LOOKUP-ALL': (lambda f: lambda q, c: f(q))(lookup(laws))}
        if a.control: arms['SUPPLIED-CONTROL'] = acquired(transforms_control, vprobes)
        if a.antiunify:
            t2 = time.process_time(); pats = [(l_, r_) for l_, r_, _ in antiunify.learn(train)]; au_cpu = time.process_time() - t2
            arms['ANTIUNIFY'] = patterns_arm(pats, vprobes); arms['BOTH'] = patterns_arm(pats, vprobes, then=acquired(transforms, vprobes))
        res = {}
        for arm, f in arms.items():
            cost = {'validation_cpu': 0.0}; t1 = time.process_time(); exact = simpl = fired = agree_f = red = 0
            for l, r in held:
                q = f(l, cost) if arm in ('ACQUIRED', 'SUPPLIED-CONTROL', 'ANTIUNIFY', 'BOTH') else f(l, None)
                if q is not None and size(q) < size(l): simpl += 1; exact += q == r
            for u in unfamiliar:
                q = f(u, cost) if arm in ('ACQUIRED', 'SUPPLIED-CONTROL', 'ANTIUNIFY', 'BOTH') else f(u, None)
                if q is not None and size(q) < size(u):
                    fired += 1; red += size(u) - size(q); agree_f += agrees(q, u, fprobes, 16)
            res[arm] = {'held_out_simplified': simpl, 'held_out_exact_shorter_side': exact, 'of_held_out': len(held),
                        'unfamiliar_fired': fired, 'unfamiliar_agree_on_final_probes': agree_f, 'mean_nodes_removed_when_fired': round(red / fired, 2) if fired else 0,
                        'of_unfamiliar': len(unfamiliar), 'application_cpu': round(time.process_time() - t1, 2), 'validation_cpu': round(cost['validation_cpu'], 2)}
    storage = {'LOOKUP-400': len(json.dumps(train)), 'LOOKUP-ALL': len(json.dumps(laws)), 'ACQUIRED': len(json.dumps(transforms))}
    if a.antiunify: storage['ANTIUNIFY'] = len(json.dumps(pats))
    summ = {'status': 'program transformations acquired from Cosmos laws (43.1)', 'acquisition': {'cpu': round(acq_cpu, 1), 'generated': e.generated,
            'levels': e.done, 'single_program_for_all': p, 'transformations': transforms, 'training_coverage': cover, 'masks_kept': len(ms), 'search_cases': len(search_laws), 'sample_seed': a.sample_seed,
            'antiunify': {'cpu': round(au_cpu, 4), 'patterns': pats} if a.antiunify else None},
            'arms': res, 'storage_bytes': storage, 'structural_overlap_outer_two_ops': round(overlap, 3), 'stamp': pulsar.stamp(431, {'search_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
