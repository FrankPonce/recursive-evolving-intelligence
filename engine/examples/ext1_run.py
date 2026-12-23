"""EXT-1 REI arms (PREREG_EXT1.md; docs/INVENTION_ENGINE.md sections 58, 65, 66).

  python examples/ext1_run.py OUT_DIR --material development|evaluation [--cands 200000] [--workers 4] [--limit N]

Arms on Rule et al.'s sanitized tasks, each a stream in one seeded order (seed 5803), the same runtime (folds, numeric,
typed, strict-v1), C candidates per task:
  TG  REI's frozen configuration: G3 corpus + curriculum cs_v0 + math_v1 as memory, similarity activation, recall guard
      (20,000), plain share 50 %, solutions remembered in-stream
  P   plain search (mandatory same-runtime baseline)
  DG  memory without the curriculum, guarded (separates teaching from memory)
  TIG random size-matched programs instead of the curriculum, guarded (irrelevant-knowledge control)
Evaluation files are checked against the hashes recorded on 2026-12-05 before any is read. Hidden cases only score.
Setup costs (memory construction, lesson verification) are reported apart from task-solving CPU.
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, semantic_memory as SM  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402
import memory_m1 as M1  # noqa: E402
import memory_m3 as M3  # noqa: E402
import teaching_m2 as M2  # noqa: E402

ARMS = ('TG', 'P', 'DG', 'TIG'); SAN = ROOT / 'data' / 'rule-sanitized'
HASHES = ROOT / 'results' / 'rule-list-functions-manifest-2026-12-05' / 'sanitized_hashes.json'


def task_ids(material, limit=None):
    ids = sorted(p.stem for p in (SAN / material).glob('c*.json')); random.Random(5803).shuffle(ids)
    return ids[:limit] if limit else ids


def verify_hashes(material, ids):
    want = json.loads(HASHES.read_text())
    bad = [i for i in ids if hashlib.sha256((SAN / material / f'{i}.json').read_bytes()).hexdigest() != want.get(f'{material}/{i}')]
    if bad: sys.exit(f'sanitized files differ from the recorded hashes: {bad[:5]}')


def arm(job):
    name, material, ids, cands, cc, les = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); rows = []
    with M3.ctx(g):
        s0 = time.process_time()
        if name != 'P':
            for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
        if name == 'TG':
            for l in les: SM.remember(g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}")
        if name == 'TIG':
            from exnihilo.cosmos import size
            from exnihilo.memory import sham_program
            rng = random.Random(6201)
            for l in les:
                q = sham_program(rng, 'list', min(5, max(2, size(l['program']) - 1)))
                if q is not None: M2.teach_raw(g, l['id'], q)
        setup_cpu = round(time.process_time() - s0, 2)
        for tid in ids:
            t = json.loads((SAN / material / f'{tid}.json').read_text()); task = {'cases': t['visible']}; c0 = time.process_time()
            if name == 'P': p, gen = SM._plain(task, cands, False); info = {'via': 'plain' if p is not None else None, 'generated': gen}
            else:
                act = SM.activate(g, task)
                p, info = SM.search(g, task, cands, act, guard_cands=M3.GUARD, plain_share=M3.SHARE)
                if p is not None: SM.remember(g, p, task['cases'], 'acquired', f'EXT-1 stream {tid}')
            rows.append({'arm': name, 'task': tid, 'found': p, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden']), 'via': info.get('via'),
                         'generated': info.get('generated'), 'cpu': round(time.process_time() - c0, 2), 'setup_cpu': setup_cpu, 'memory_size': len(SM.memories(g))})
    return rows


def access(job):
    material, tid, cands = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork()
    with M3.ctx(g):
        t = json.loads((SAN / material / f'{tid}.json').read_text())
        p, gen = SM._plain({'cases': t['visible']}, cands, False)
        return {'task': tid, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden']), 'generated': gen}


def mcnemar_exact(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--material', required=True, choices=('development', 'evaluation'))
    ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=4); ap.add_argument('--limit', type=int, default=None)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = task_ids(a.material, a.limit); verify_hashes(a.material, ids)
    cc = M1.corpus_cases(); les = M2.lessons()
    with Pool(min(a.workers, len(ARMS))) as pool:
        res = pool.map(arm, [(n, a.material, ids, a.cands, cc, les) for n in ARMS], chunksize=1)
        rows = [r for rs in res for r in rs]
        solved = {n: {r['task'] for r in rows if r['arm'] == n and r['hidden_valid']} for n in ARMS}
        acc = pool.map(access, [(a.material, tid, 4 * a.cands) for tid in sorted(solved['TG'] - solved['P'])], chunksize=1)
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    tab = {}
    for n in ARMS:
        R = [r for r in rows if r['arm'] == n]
        tab[n] = {'hidden_valid': len(solved[n]), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in R),
                  'gains_vs_P': sorted(solved[n] - solved['P']), 'losses_vs_P': sorted(solved['P'] - solved[n]),
                  'task_cpu': round(sum(r['cpu'] for r in R), 1), 'setup_cpu': R[0]['setup_cpu'] if R else 0,
                  'cpu_per_solve': round(sum(r['cpu'] for r in R) / max(1, len(solved[n])), 2)}
    b, c = len(solved['TG'] - solved['P']), len(solved['P'] - solved['TG'])
    cur = {f: hashlib.sha256((ROOT / 'curriculum' / f).read_bytes()).hexdigest() for f in ('cs_v0.json', 'math_v1.json')}
    st = pulsar.stamp(5803, {'cands': a.cands, 'guard': M3.GUARD, 'plain_share': M3.SHARE}); st['commit'] = st.get('commit') or os.environ.get('EXN_SOURCE_COMMIT')
    summ = {'prereg': 'PREREG_EXT1.md', 'material': a.material, 'tasks': len(ids), 'arms': tab,
            'TG_vs_P': {'gains': b, 'losses': c, 'mcnemar_exact_p': round(mcnemar_exact(b, c), 4)},
            'accessibility_4C': acc, 'curriculum_sha256': cur, 'stamp': st}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
