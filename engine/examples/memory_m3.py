"""M3: the recall guard and a paired rerun (docs/INVENTION_ENGINE.md section 65).

  python examples/memory_m3.py OUT_DIR [--part development] [--cands 200000] [--workers 6]

Arms, one run, the same runtime (folds, numeric, typed, strict-v1), similarity-only activation, C candidates per task:
  P plain search; D memory unguarded; DG memory guarded (guard 20,000, plain share 50 %); T lessons unguarded;
  TG lessons guarded; TIG random size-matched programs guarded. Starting memory: the G3 corpus (all but P).
Then the accessibility check: every task TG solves and P does not is rerun with plain search at 4C.
"""
import argparse
import hashlib
import json
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import folds, numeric, pulsar, semantic_memory as SM, strict, typed  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402
import factorial_f1 as F  # noqa: E402
import memory_m1 as M1  # noqa: E402
import teaching_m2 as M2  # noqa: E402

ARMS = ('P', 'D', 'DG', 'T', 'TG', 'TIG'); GUARD, SHARE = 20000, 0.5


def ctx(g):
    import contextlib
    st = contextlib.ExitStack()
    for c in (folds.installed(), numeric.installed(), _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1')): st.enter_context(c)
    return st


def arm(job):
    name, ids, cands, cc, les = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); rows = []; taught = 0
    guarded = name in ('DG', 'TG', 'TIG')
    with ctx(g):
        if name != 'P':
            for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
        if name in ('T', 'TG'):
            for l in les: taught += SM.remember(g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}") is not None
        if name == 'TIG':
            from exnihilo.cosmos import size
            from exnihilo.memory import sham_program
            rng = random.Random(6201)
            for l in les:
                q = sham_program(rng, 'list', min(5, max(2, size(l['program']) - 1)))
                if q is not None: M2.teach_raw(g, l['id'], q); taught += 1
        for tid in ids:
            t = json.loads((F.DEV / f'{tid}.json').read_text()); task = {'cases': t['visible']}; c0 = time.process_time()
            if name == 'P': p, gen = SM._plain(task, cands, False); info = {'via': 'plain' if p is not None else None, 'generated': gen}; act = []
            else:
                act = SM.activate(g, task)
                p, info = SM.search(g, task, cands, act, guard_cands=GUARD if guarded else 0, plain_share=SHARE if guarded else None)
                if p is not None: SM.remember(g, p, task['cases'], 'acquired', f'M3 stream {tid}')
            rows.append({'arm': name, 'task': tid, 'found': p, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden']), 'via': info.get('via'),
                         'replaced': info.get('replaced'), 'generated': info.get('generated'), 'cpu': round(time.process_time() - c0, 2),
                         'memory_size': len(SM.memories(g)), 'top': [(d['id'], d['score'], d['how']) for d in act[:3]], 'taught': taught})
    return rows


def access(job):
    tid, cands = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork()
    with ctx(g):
        t = json.loads((F.DEV / f'{tid}.json').read_text()); c0 = time.process_time()
        p, gen = SM._plain({'cases': t['visible']}, cands, False)
        return {'task': tid, 'found': p, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden']), 'generated': gen, 'cpu': round(time.process_time() - c0, 2)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--part', default='development', choices=('calibration', 'development'))
    ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=6); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = F.split()[a.part]; cc = M1.corpus_cases(); les = M2.lessons()
    with Pool(min(a.workers, len(ARMS))) as pool:
        res = pool.map(arm, [(n, ids, a.cands, cc, les) for n in ARMS], chunksize=1)
        rows = [r for rs in res for r in rs]
        solved = {n: {r['task'] for r in rows if r['arm'] == n and r['hidden_valid']} for n in ARMS}
        acc = pool.map(access, [(tid, 4 * a.cands) for tid in sorted(solved['TG'] - solved['P'])], chunksize=1)
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    tab = {}
    for n in ARMS:
        R = [r for r in rows if r['arm'] == n]
        tab[n] = {'hidden_valid': len(solved[n]), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in R),
                  'gains_vs_P': sorted(solved[n] - solved['P']), 'losses_vs_P': sorted(solved['P'] - solved[n]),
                  'via': {v: sum(r['via'] == v and r['hidden_valid'] for r in R) for v in ('plain', 'recall', 'compose', 'plain-reserve', 'guard')},
                  'guard_replacements': sum(r['via'] == 'guard' for r in R), 'cpu': round(sum(r['cpu'] for r in R), 1)}
    hv = {n: tab[n]['hidden_valid'] for n in ARMS}
    reading = {'lessons_help': hv['TG'] >= max(hv['P'], hv['DG'], hv['TIG']) + 3,
               'guard_reduces_false_fits': tab['TG']['visible_only'] < tab['T']['visible_only'] and hv['TG'] >= hv['T'] - 1,
               'knowledge_without_loss': len(tab['TG']['losses_vs_P']) <= 1}
    cur = {f: hashlib.sha256((ROOT / 'curriculum' / f).read_bytes()).hexdigest() for f in ('cs_v0.json', 'math_v1.json')}
    st = pulsar.stamp(6501, {'cands': a.cands, 'guard': GUARD, 'plain_share': SHARE}); st['commit'] = st.get('commit') or os.environ.get('EXN_SOURCE_COMMIT')
    summ = {'design': 'docs/INVENTION_ENGINE.md 65', 'part': a.part, 'tasks': len(ids), 'lessons': len(les), 'curriculum_sha256': cur, 'arms': tab,
            'reading': reading, 'accessibility_4C': acc, 'stamp': st}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
