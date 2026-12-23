"""M2: does teaching help along a stream of human-authored tasks? (docs/INVENTION_ENGINE.md section 62)

  python examples/teaching_m2.py OUT_DIR --part calibration|development [--cands 200000] [--workers 4]

Arms (each an educational fork; same order; strict-v1, folds, numeric, typed; transferred G3 corpus as starting memory):
  D            selective memory (62), no lessons
  T            D + curriculum cs_v0 and math_v1 taught first (verified lessons, provenance taught, protected)
  T-irrelevant D + as many random programs (exnihilo.memory.sham_program) as there are lessons, sizes matched (62.1)
  T-nosel      T without selective retention (no usefulness, no cap)
Hidden cases only score. The canonical lineage is never written.
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import folds, numeric, pulsar, semantic_memory as SM, strict, typed  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage, Mind  # noqa: E402
import ca2_diag  # noqa: E402
import factorial_f1 as F  # noqa: E402
import memory_m1 as M1  # noqa: E402

ARMS = ('D', 'T', 'T-irrelevant', 'T-nosel')


def lessons():
    out = []
    for f in ('cs_v0.json', 'math_v1.json'):
        out += json.loads((ROOT / 'curriculum' / f).read_text())['lessons']
    return out


def teach_raw(g, lid, program):
    """The irrelevant-knowledge control: a program stored without verification."""
    Mind(g).add_entry(f'raw_{lid}', 'taught-program', {'program': program, 'examples': 0, 'teacher': 'shuffled control'},
                      'taught', 'development', {'source': 'M2 T-irrelevant'})


def arm(job):
    name, ids, cands, cc, les = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); rows = []; taught = 0
    selective = name != 'T-nosel'
    with folds.installed(), numeric.installed(), _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1'):
        for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
        if name in ('T', 'T-nosel'):
            for l in les: taught += SM.remember(g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}") is not None
        elif name == 'T-irrelevant':
            from exnihilo.cosmos import size
            from exnihilo.memory import sham_program
            rng = random.Random(6201)
            for l in les:
                q = sham_program(rng, 'list', min(5, max(2, size(l['program']) - 1)))
                if q is not None: teach_raw(g, l['id'], q); taught += 1
        for tid in ids:
            t = json.loads((F.DEV / f'{tid}.json').read_text()); task = {'cases': t['visible']}; c0 = time.process_time()
            p, info = SM.study(g, task, cands, selective=selective, cap=200 if selective else 0)
            used_lessons = [i for i in info.get('credited', []) if g.state['rei']['vocabulary'][i].get('provenance') == 'taught']
            rows.append({'arm': name, 'task': tid, 'found': p, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden']), 'via': info.get('via'),
                         'generated': info.get('generated'), 'cpu': round(time.process_time() - c0, 2), 'credited': info.get('credited'),
                         'lessons_used': used_lessons, 'archived': len(info.get('archived') or []), 'memory_size': len(SM.memories(g)),
                         'top': info.get('activated', [])[:3], 'taught': taught})
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--part', required=True, choices=('calibration', 'development'))
    ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=4); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = F.split()[a.part]; cc = M1.corpus_cases(); les = lessons()
    with Pool(min(a.workers, len(ARMS))) as pool: res = pool.map(arm, [(n, ids, a.cands, cc, les) for n in ARMS], chunksize=1)
    rows = [r for rs in res for r in rs]
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    tab = {n: {'hidden_valid': sum(r['hidden_valid'] for r in rows if r['arm'] == n), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in rows if r['arm'] == n),
               'by_recall': sum(r['via'] == 'recall' and r['hidden_valid'] for r in rows if r['arm'] == n), 'lessons_used': sum(len(r['lessons_used']) for r in rows if r['arm'] == n),
               'cpu': round(sum(r['cpu'] for r in rows if r['arm'] == n), 1), 'taught': max((r['taught'] for r in rows if r['arm'] == n), default=0),
               'solved': sorted(r['task'] for r in rows if r['arm'] == n and r['hidden_valid'])} for n in ARMS}
    hv = {n: tab[n]['hidden_valid'] for n in ARMS}
    reading = {'teaching_helps': hv['T'] >= max(hv['D'], hv['T-irrelevant']) + 3,
               'selection_matters': hv['T'] >= hv['T-nosel'] + 2 or (hv['T'] >= hv['T-nosel'] and tab['T']['cpu'] < tab['T-nosel']['cpu'])}
    summ = {'design': 'docs/INVENTION_ENGINE.md 62', 'part': a.part, 'tasks': len(ids), 'lessons': len(les), 'arms': tab,
            'distinct_solved_sets': len({tuple(tab[n]['solved']) for n in ARMS}), 'reading': reading, 'stamp': pulsar.stamp(6201, {'cands': a.cands})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
