"""Semantic-cognition development comparison on fresh material (docs/SEMANTIC_COGNITION.md sections 5-6).

  python examples/sc_study.py OUT_DIR [--part calibration|development] [--cands 200000] [--arms P,PR,...] [--workers 12]

One run, one process per arm, the same runtime as M3/EXT-1 (folds, numeric, typed, strict-v1, accelerated profile),
the same candidate budget C per task. Every arm's costs count against C: activation and chain-check executions, guard
searches, restarts. Storage-time costs (battery encodings of memories and concepts) are reported separately.
Memory arms start from the TG memory (the G3 experience corpus, transferred, plus the curriculum lessons, taught) and
remember what they solve along the stream (fixed task order). Then the accessibility check: every task an arm gains
over P is rerun with plain search at 4C.
"""
import argparse
import json
import math
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import concept_graph as KG, macfac, probe, pulsar, semantic_memory as SM  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import memory_m1 as M1  # noqa: E402
import memory_m3 as M3  # noqa: E402
import sc_fresh_tasks as FT  # noqa: E402
import teaching_m2 as M2  # noqa: E402

GUARD, SHARE = 20000, 0.5
PROBE = {'first': 0.1, 'tiers': 2}      # fixed by calibration (docs/SEMANTIC_COGNITION.md 5.1): solves, then visible-only fits, then candidates
ARMS = ('P', 'PR', 'PR-all', 'PR-sham', 'PR-ctx', 'SG', 'MF', 'MAC', 'RF', 'KG', 'KG-path', 'KG-rand')
CALIBRATION_ARMS = ('P', 'PR@0.05/2', 'PR@0.05/3', 'PR@0.1/2', 'PR@0.1/3', 'PR@0.2/3', 'SG', 'MF', 'KG')
MEMORY_ARMS = ('SG', 'MF', 'MAC', 'RF', 'KG', 'KG-path', 'KG-rand', 'KG-noqual', 'KG-shuf', 'MEM-chain', 'MFKG')
GRAPH_ARMS = ('KG', 'KG-path', 'KG-rand', 'KG-noqual', 'KG-shuf', 'MEM-chain', 'MFKG')
# SC-2 controls (docs/SEMANTIC_COGNITION.md 8): run first as a labelled diagnostic on SC-1's development tasks
SC2_DIAGNOSTIC_ARMS = ('P', 'KG', 'KG-noqual', 'KG-shuf', 'MEM-chain', 'MFKG')
# SC-2 proper (PREREG_SC2.md): externally authored material in data/sc2-kimi
SC2_ARMS = ('P', 'SG', 'KG', 'KG-noqual', 'MEM-chain', 'MFKG', 'KG-shuf')
SC2_DIR = ROOT / 'data' / 'sc2-kimi'


def split(part):
    if part == 'sc2': return sorted(json.loads((SC2_DIR / 'index.json').read_text()))
    return FT.split()[part]


def load(part, tid):
    if part == 'sc2': return json.loads((SC2_DIR / 'tasks' / f'{tid}.json').read_text())
    return FT.load(part, tid)
ERR = SM.ERR


def fits(p, cases):
    try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except ERR: return False


def _probe_params(name):
    if '@' in name:
        f, t = name.split('@')[1].split('/'); return {'first': float(f), 'tiers': int(t)}
    return dict(PROBE)


def arm(job):
    name, part, ids, cands, cc, les = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); rows = []
    rng = random.Random(7301); storage = 0; graph = None; enc_mf = 0
    with M3.ctx(g):
        if name in MEMORY_ARMS:
            for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
            for l in les: SM.remember(g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}")
        if name in GRAPH_ARMS:
            graph = KG.Graph(); graph.add_base_ops(); graph.add_memories(g); storage = graph.spent
        for tid in ids:
            t = load(part, tid); task = {'cases': t['visible']}; c0 = time.process_time(); act = []
            if name == 'P':
                p, gen = SM._plain(task, cands, False); info = {'via': 'plain' if p is not None else None, 'generated': gen}
            elif name.startswith('PR'):
                kw = _probe_params(name)
                mode = {'PR-all': 'all', 'PR-sham': 'sham'}.get(name, 'fc')
                p, info = probe.search(task, cands, kw['first'], SHARE, kw['tiers'], mode, context=(name == 'PR-ctx'), rng=rng)
            elif name in ('SG', 'MF', 'MAC', 'RF'):
                if name == 'SG': act = SM.activate(g, task)
                else:
                    storage += macfac.encode(g)
                    if name == 'MF': act = macfac.activate(g, task)
                    elif name == 'MAC': act = macfac.activate(g, task, fac=False)
                    else: act = macfac.activate(g, task, shortlist=macfac.random_shortlist(g, rng))
                p, info = SM.search(g, task, cands, act, guard_cands=GUARD, plain_share=SHARE)
            else:
                gr, extra = graph, 0
                if name == 'KG-shuf': gr = KG.shuffled(graph, random.Random(7302))          # one fixed permutation per task
                if name == 'MFKG':
                    enc_mf += macfac.encode(g); act = macfac.activate(g, task, limit=24, k_min=24, k_max=48)
                    extra = act[0]['executions'] if act else 0; gr = KG.restricted(graph, {d['id'] for d in act})
                by = {'KG-noqual': 'noqual', 'MEM-chain': 'beam'}.get(name, 'typed')
                p, info = KG.search(g, gr, task, cands - extra, GUARD, SHARE, compose=(name != 'KG-path'), rng=rng if name == 'KG-rand' else None, chains_by=by)
                info['generated'] = (info.get('generated') or 0) + extra
            if p is not None and name in MEMORY_ARMS:
                eid = SM.remember(g, p, task['cases'], 'acquired', f'SC stream {tid}')
                if graph is not None and eid: graph.add_memories(g)
            if graph is not None: storage = graph.spent + enc_mf
            rows.append({'arm': name, 'task': tid, 'found': p, 'hidden_valid': p is not None and fits(p, t['hidden']), 'via': info.get('via'),
                         'generated': info.get('generated'), 'cpu': round(time.process_time() - c0, 2), 'storage_execs': storage,
                         'activation_execs': act[0]['executions'] if act else 0, 'top': [(d['id'], d['score'], d['how']) for d in act[:3]],
                         'cycles': len(info.get('cycles') or []), 'chains': info.get('chains'), 'memory_size': len(SM.memories(g)) if name in MEMORY_ARMS else 0})
    return rows


def access(job):
    part, tid, cands = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork()
    with M3.ctx(g):
        t = load(part, tid); c0 = time.process_time()
        p, gen = SM._plain({'cases': t['visible']}, cands, False)
        return {'task': tid, 'found': p, 'hidden_valid': p is not None and fits(p, t['hidden']), 'generated': gen, 'cpu': round(time.process_time() - c0, 2)}


def overlap(part, ids, les):
    """Tasks a curriculum lesson solves outright (visible and hidden cases): Claude wrote both, so these are disclosed."""
    g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); out = {}
    with M3.ctx(g):
        for tid in ids:
            t = load(part, tid); allc = t['visible'] + t['hidden']
            hit = [l['id'] for l in les if fits(l['program'], allc)]
            if hit: out[tid] = hit
    return out


def sign_p(w, l):
    n = w + l
    if n == 0: return 1.0
    k = min(w, l); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--part', default='development', choices=('calibration', 'development', 'sc2'))
    ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=12); ap.add_argument('--arms', default=None)
    ap.add_argument('--tasks', default=None); ap.add_argument('--no-access', action='store_true'); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    arms = SC2_ARMS if a.arms == 'sc2' else SC2_DIAGNOSTIC_ARMS if a.arms == 'sc2-diagnostic' else (tuple(a.arms.split(',')) if a.arms else (CALIBRATION_ARMS if a.part == 'calibration' else ARMS))
    ids = split(a.part)
    if a.tasks: ids = [i for i in ids if i in a.tasks.split(',')]
    cc = M1.corpus_cases(); les = M2.lessons(); t0 = time.time()
    with Pool(min(a.workers, len(arms))) as pool:
        res = pool.map(arm, [(n, a.part, ids, a.cands, cc, les) for n in arms], chunksize=1)
        rows = [r for rs in res for r in rs]
        solved = {n: {r['task'] for r in rows if r['arm'] == n and r['hidden_valid']} for n in arms}
        gained = sorted(set().union(*[solved[n] - solved.get('P', set()) for n in arms])) if 'P' in arms else []
        acc = [] if a.no_access else pool.map(access, [(a.part, tid, 4 * a.cands) for tid in gained], chunksize=1)
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    ov = overlap(a.part, ids, les); clean = [i for i in ids if i not in ov]; tab = {}
    for n in arms:
        R = [r for r in rows if r['arm'] == n]; gains = sorted(solved[n] - solved.get('P', set())); losses = sorted(solved.get('P', set()) - solved[n])
        tab[n] = {'hidden_valid': len(solved[n]), 'hidden_valid_no_overlap': len(solved[n] & set(clean)),
                  'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in R),
                  'gains_vs_P': gains, 'losses_vs_P': losses, 'sign_p': round(sign_p(len(gains), len(losses)), 4),
                  'via': {v: sum(r['via'] == v and r['hidden_valid'] for r in R) for v in sorted({str(r['via']) for r in R})},
                  'generated': sum(r['generated'] or 0 for r in R), 'activation_execs': sum(r['activation_execs'] for r in R),
                  'storage_execs': max([r['storage_execs'] for r in R] or [0]), 'cpu': round(sum(r['cpu'] for r in R), 1)}
    st = pulsar.stamp(7301, {'cands': a.cands, 'guard': GUARD, 'plain_share': SHARE, 'probe': PROBE})
    st['commit'] = st.get('commit') or os.environ.get('EXN_SOURCE_COMMIT')
    summ = {'design': 'docs/SEMANTIC_COGNITION.md', 'part': a.part, 'tasks': len(ids), 'arms': tab, 'overlap_with_lessons': ov,
            'accessibility_4C': acc, 'wall_s': round(time.time() - t0, 1), 'stamp': st}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({n: {k: tab[n][k] for k in ('hidden_valid', 'hidden_valid_no_overlap', 'visible_only', 'gains_vs_P', 'losses_vs_P', 'cpu')} for n in arms}, indent=1))
    print('accessibility', [(r['task'], r['hidden_valid']) for r in acc])


if __name__ == '__main__':
    main()
