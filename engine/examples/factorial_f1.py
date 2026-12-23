"""F1: recognition x Stitch x OOPS factorial on EXT-1's Rule et al. development material (docs/INVENTION_ENGINE.md 59).

  python examples/factorial_f1.py OUT_DIR --part calibration|development [--cands 200000] [--workers 8]

Knowledge: the experience corpus of the G3 run (programs fitting visible cases). Cells: R (contextual adj), S (Stitch
abstractions in construction), O (16 most recent successes as one-hole macros on half the budget, in-stream accumulation).
Each cell runs its task stream sequentially in one fixed order; cells run in parallel. strict-v1. Hidden cases are used
only to score.
"""
import argparse
import contextlib
import itertools
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import construction as C, guidance, pulsar, strict  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402

KNOW = ROOT / 'results' / 'guidance-g3-2026-12-06' / 'rows.jsonl'; DEV = ROOT / 'data' / 'rule-sanitized' / 'development'


def split():
    ids = sorted(p.stem for p in DEV.glob('c*.json')); r = random.Random(5801); r.shuffle(ids)
    return {'calibration': ids[:15], 'development': ids[15:]}


def knowledge():
    rows = [json.loads(x) for x in KNOW.read_text().splitlines()]
    corpus = [r['found'] for r in rows if r['phase'] == 'experience' and r['found'] is not None]
    return corpus, guidance.fit_context(corpus), C.fit_stitch(corpus)


def search(task, cands, adj, abstractions, macros):
    xs = [c['input'] for c in task['cases']]; e = C.FactorialEnumerator({'t': {'train': xs, 'probe': xs}})
    e.adj = adj; e.unused = guidance.ADJ_TIERS[2] if adj else 0; e.abstractions = abstractions
    if macros:
        ok = []
        for m in macros:
            try: e.set_macros(ok + [('list', m, 1)]); ok.append(('list', m, 1))
            except Exception: pass
        e.set_macros(ok)
    e.run(0.0); e.arm(task)
    try: p = e.slice(cands=cands)
    except MemoryError: p = None
    return p, e.generated


def cell(job):
    name, ids, cands, corpus, adj, abstractions = job
    R, S, O = 'R' in name, 'S' in name, 'O' in name
    pulsar.profile('accelerated'); sub = Lineage(str(ROOT / 'lineage' / 'rei')).current().state['substrate']
    stream = list(corpus); rows = []
    for tid in ids:
        t = json.loads((DEV / f'{tid}.json').read_text()); task = {'cases': t['visible']}
        a, ab = (adj if R else {}), (abstractions if S else [])
        c0 = time.process_time(); gen = 0
        with _ctx(sub), strict.installed('strict-v1'):
            if O:
                p, g1 = search(task, cands // 2, a, ab, stream[-16:]); gen += g1; via = 'oops' if p is not None else None
                if p is None: p, g2 = search(task, cands - cands // 2, a, ab, None); gen += g2; via = 'plain' if p is not None else None
            else: p, gen = search(task, cands, a, ab, None); via = 'plain' if p is not None else None
            hv = p is not None and ca2_diag.fits(p, t['hidden'])
        if p is not None: stream.append(p)                                    # in-stream accumulation: fits visible only
        rows.append({'cell': name, 'task': tid, 'found': p, 'hidden_valid': hv, 'generated': gen, 'cpu': round(time.process_time() - c0, 2), 'via': via})
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--part', required=True, choices=('calibration', 'development'))
    ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=8); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = split()[a.part]; corpus, adj, abstractions = knowledge()
    names = [''.join(x for x, on in zip('RSO', bits) if on) or 'BASE' for bits in itertools.product((0, 1), repeat=3)]
    with Pool(min(a.workers, len(names))) as pool: res = pool.map(cell, [(n, ids, a.cands, corpus, adj, abstractions) for n in names], chunksize=1)
    rows = [r for rs in res for r in rs]
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    tab = {n: {'hidden_valid': sum(r['hidden_valid'] for r in rows if r['cell'] == n), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in rows if r['cell'] == n),
               'cpu': round(sum(r['cpu'] for r in rows if r['cell'] == n), 1), 'solved': sorted(r['task'] for r in rows if r['cell'] == n and r['hidden_valid'])} for n in names}
    hv = {n: tab[n]['hidden_valid'] for n in names}; has = lambda n, f: n != 'BASE' and f in n
    eff = {}
    for f in 'RSO': eff[f] = round(sum(hv[n] for n in names if has(n, f)) / 4 - sum(hv[n] for n in names if not has(n, f)) / 4, 2)
    for f, g in (('R', 'S'), ('R', 'O'), ('S', 'O')):
        sgn = lambda n: (1 if has(n, f) else -1) * (1 if has(n, g) else -1); eff[f + g] = round(sum(sgn(n) * hv[n] for n in names) / 4, 2)
    spread = len({tuple(tab[n]['solved']) for n in names})
    summ = {'design': 'docs/INVENTION_ENGINE.md 59', 'part': a.part, 'tasks': len(ids), 'knowledge': {'corpus': len(corpus), 'triples': len(adj), 'abstractions': len(abstractions)},
            'cells': tab, 'effects': eff, 'distinct_solved_sets': spread, 'stamp': pulsar.stamp(5801, {'cands': a.cands, 'workers': a.workers})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k not in ('stamp',)}, indent=1))


if __name__ == '__main__':
    main()
