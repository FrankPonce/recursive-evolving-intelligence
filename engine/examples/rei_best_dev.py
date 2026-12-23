"""REI-best development (docs/INVENTION_ENGINE.md section 68) on fresh generator material (data/sc-fresh).

  python examples/rei_best_dev.py OUT_DIR [--secs 20] [--workers 8] [--parts calibration,development] [--limit N]

Arms, each a stream in sorted order with the same wall budget T per task (dedicated machine, one process per arm):
  P           plain forward enumeration (same runtime as memory_m3's ctx)
  TG          EXT-1's configuration: memory (G3 corpus + cs_v0 + math_v1) with guarded recall, T converted at 12,000/s
  ST          scheduled-best-v1 alone (typed + backward witnesses + folds + numeric + library)
  BEST        plan: macfac-v1 25 %, conceptgraph-v1 15 %, scheduled-best-v1 60 % (reasoning.solve, mode first)
  BEST-noMAC, BEST-noKG, BEST-noST   ablations (the removed peer's share goes to the others proportionally)
  DEC         decompose-v1 alone (69.9); BESTD: BEST's plan with decompose-v1 in scheduled-best's place
  BESTDNM     BESTD with the taught memories preloaded but nothing remembered from earlier tasks in the stream (PREREG_EXT2)
  DEC2, DEC2ND  decompose-v2 with and without COGITO v0 deliberation (70.2); BESTD2: BESTD with decompose-v2
  <arm>-v2    the same arm with language v2 and d_nsort installed for the whole stream (exnihilo.positional; 69.1, 69.2)
  <arm>[-v2]-p2  element-function pool v2 (exnihilo.elempool; 69.7); for P also the 'semantic' prune
Options --data DIR (default data/sc-fresh) and --arms P,BEST,... choose material and arms (69.3).
Memory arms remember visible-fitting solutions in-stream. Hidden cases only score.
"""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import contextlib  # noqa: E402
from exnihilo import elempool, positional, pulsar, reasoning, semantic_memory as SM  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402
import memory_m1 as M1  # noqa: E402
import memory_m3 as M3  # noqa: E402
import teaching_m2 as M2  # noqa: E402

DATA = ROOT / 'data' / 'sc-fresh'
PLANS = {'BEST': (('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('scheduled-best-v1', 0.60)),
         'BEST-noMAC': (('conceptgraph-v1', 0.20), ('scheduled-best-v1', 0.80)),
         'BEST-noKG': (('macfac-v1', 0.294), ('scheduled-best-v1', 0.706)),
         'BEST-noST': (('macfac-v1', 0.625), ('conceptgraph-v1', 0.375)),
         'BESTD': (('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v1', 0.60)),
         'BESTDNM': (('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v1', 0.60)),   # BESTD without in-stream memory
         'BESTD2': (('macfac-v1', 0.25), ('conceptgraph-v1', 0.15), ('decompose-v2', 0.60))}
ARMS = ('P', 'TG', 'ST', 'DEC', 'DECC', 'DEC2', 'DEC2ND') + tuple(PLANS)
ALL_ARMS = tuple(a + s for a in ARMS for s in ('', '-v2', '-p2', '-v2-p2'))


def tasks(part, limit=None, data=DATA):
    ids = sorted(p.stem for p in (Path(data) / part).glob('*.json'))
    return ids[:limit] if limit else ids


def arm(job):
    full, part, ids, secs, cc, les, data = job
    p2 = full.endswith('-p2'); base = full.removesuffix('-p2'); v2 = base.endswith('-v2'); base = base.removesuffix('-v2')
    with (positional.installed() if v2 else contextlib.nullcontext()), (elempool.installed() if p2 else contextlib.nullcontext()):
        return [dict(r, arm=full) for r in _arm(base, part, ids, secs, cc, les, Path(data), 'semantic' if p2 else 'novelty')]


def _arm(name, part, ids, secs, cc, les, data, prune='novelty'):
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); rows = []
    memory = name not in ('P', 'ST', 'DEC', 'DECC', 'DEC2', 'DEC2ND')
    with M3.ctx(g):
        if memory:
            for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
            for l in les: SM.remember(g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}")
    for tid in ids:
        t = json.loads((data / part / f'{tid}.json').read_text()); task = {'cases': t['visible']}; c0 = time.process_time(); w0 = time.perf_counter()
        if name == 'P':
            with M3.ctx(g): p, gen = SM._plain_seconds(task, secs) if hasattr(SM, '_plain_seconds') else _plain_seconds(task, secs, prune); via = 'plain' if p is not None else None
        elif name == 'TG':
            with M3.ctx(g):
                act = SM.activate(g, task); p, info = SM.search(g, task, int(secs * 12000), act, guard_cands=M3.GUARD, plain_share=M3.SHARE); via = info.get('via')
        elif name in ('ST', 'DEC', 'DECC', 'DEC2', 'DEC2ND'):
            peer = {'ST': 'scheduled-best-v1', 'DEC': 'decompose-v1', 'DECC': 'decompose-v1c', 'DEC2': 'decompose-v2', 'DEC2ND': 'decompose-v2-nd'}[name]
            a = reasoning.run(peer, g, task, secs); p = a['program']; info = a['info'] or {}; via = info.get('how')
            if name.startswith('DEC2'): via = f"{via}/{info.get('found_via')}" + ('/contested' if info.get('contested') else '')
        else:
            r = reasoning.solve(g, task, secs, plan=PLANS[name]); p = r['program']; via = r.get('peer')
        hv = False
        if p is not None:
            with M3.ctx(g):
                hv = ca2_diag.fits(p, t['hidden'])
                if memory and not name.endswith('NM'): SM.remember(g, p, task['cases'], 'acquired', f'REI-best dev {tid}')
        rows.append({'arm': name, 'part': part, 'task': tid, 'found': p, 'hidden_valid': hv, 'via': via,
                     'cpu': round(time.process_time() - c0, 2), 'wall': round(time.perf_counter() - w0, 2)})
    return rows


def _plain_seconds(task, secs, prune='novelty'):
    from exnihilo import construction
    from exnihilo.genesis import _inputs
    xs = _inputs(task); e = construction.FactorialEnumerator({'t': {'train': xs, 'probe': xs}}, prune=prune); e.run(0.0); e.arm(task)
    try: return e.slice(seconds=secs), e.generated
    except MemoryError: return None, e.generated


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=20.0)
    ap.add_argument('--workers', type=int, default=8); ap.add_argument('--parts', default='calibration,development'); ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--data', default=str(DATA)); ap.add_argument('--arms', default=','.join(ARMS))
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    arms = tuple(a.arms.split(',')); bad = [x for x in arms if x not in ALL_ARMS]
    if bad or not any(x.startswith('P') for x in arms): sys.exit(f'unknown arms {bad} or no plain reference arm')
    ref = next(x for x in arms if x.startswith('P'))
    cc = M1.corpus_cases(); les = M2.lessons(); summ = {'design': 'docs/INVENTION_ENGINE.md 68, 69.3', 'secs': a.secs, 'data': a.data, 'arms': arms, 'reference': ref, 'parts': {}}
    allrows = []
    for part in a.parts.split(','):
        ids = tasks(part, a.limit, a.data)
        with Pool(min(a.workers, len(arms))) as pool: res = pool.map(arm, [(n, part, ids, a.secs, cc, les, a.data) for n in arms], chunksize=1)
        rows = [r for rs in res for r in rs]; allrows += rows
        solved = {n: {r['task'] for r in rows if r['arm'] == n and r['hidden_valid']} for n in arms}
        summ['parts'][part] = {'tasks': len(ids), 'arms': {n: {'hidden_valid': len(solved[n]), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in rows if r['arm'] == n),
                                                               'gains_vs_P': sorted(solved[n] - solved[ref]), 'losses_vs_P': sorted(solved[ref] - solved[n]),
                                                               'cpu': round(sum(r['cpu'] for r in rows if r['arm'] == n), 1)} for n in arms},
                               'distinct_solved_sets': len({tuple(sorted(solved[n])) for n in arms})}
    with (out / 'rows.jsonl').open('w') as f:
        for r in allrows: f.write(json.dumps(r) + '\n')
    import os
    st = pulsar.stamp(6801, {'secs': a.secs}); st['commit'] = st.get('commit') or os.environ.get('EXN_SOURCE_COMMIT'); summ['stamp'] = st
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
