"""EXT-3 pre-learned library: REI learns from NON-test material, easy to hard, before facing a benchmark (2026-12-20).

The language model under test was pretrained; REI's analogue is learning from her own development curriculum. One REI
(fresh fork of checkpoint 14, CTX off, REI's default learning loop) meets the training curriculum in order:
  1. REI's development families (DIR/<name>-io.json; levels L0 -> L1 -> L2 -> L3; controls last), and
  2. the list_functions TRAINING split (lf_split.py; disjoint from development and evaluation items),
solving each task under the v7 work allowance with the chosen arm's mechanisms (bench_mode.ARMS), learning from every
solution that fits the VISIBLE cases (REI never sees a training task's hidden cases), consolidating every 11 learning
attempts and at the end (CURRICULUM-1's rule; easy-to-hard was its best order). Hidden cases are used only to report
how many learned programs were hidden-valid (diagnostic; never fed back). Saves the whole REI as a pickle
(CTX-1b's save_ckpt format) for bench_mode --library.

    python -I experiments/EXT-3/prelearn.py OUT.pkl --io-dir data/dev9io --sessions S0A,...,S3B \
        --tasks data/ext3/lf_train.jsonl --arm NEW --secs 10 --backend native3
"""
import argparse
import hashlib
import json
import os
import pickle
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
CONSOLIDATE_EVERY = 11
LEVEL_ORDER = {0: 0, 1: 1, 2: 2, 3: 3, 'L0': 0, 'L1': 1, 'L2': 2, 'L3': 3, 'control': 9}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io-dir'); ap.add_argument('--sessions', default='')
    ap.add_argument('--tasks', default=None); ap.add_argument('--arm', default='NEW'); ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--backend', default='native3'); ap.add_argument('--exclude-ids', default=None,
                    help='file of task ids that must never be learned from (evaluation items); the run aborts if one appears')
    a = ap.parse_args(argv)
    import bench_mode as BM
    BM.configure(a.backend)
    from rei import solver
    from rei.solver import Rei, language
    import rei.work as W
    solver.warm_process(1.0)
    fam = []
    if a.io_dir:
        for s in a.sessions.split(','):
            for t in json.load(open(Path(a.io_dir) / f'{s}-io.json', encoding='utf-8'))['tasks']:
                fam.append({'id': f"{s}:{t['id']}", 'cases': t['cases'], 'hidden': t.get('hidden', []),
                            'rank': LEVEL_ORDER.get(t.get('level'), 5)})
    fam.sort(key=lambda t: t['rank'])                       # stable: file order within a level
    lf = [json.loads(l) for l in open(a.tasks, encoding='utf-8') if l.strip()] if a.tasks else []
    curriculum = fam + [dict(t, rank=10) for t in lf]
    excl = set(json.load(open(a.exclude_ids))) if a.exclude_ids else set()
    hit = [t['id'] for t in curriculum if t['id'] in excl]
    if hit:
        sys.exit(f'{len(hit)} curriculum tasks are evaluation items: refusing to learn from them')
    rei = Rei(); meter = W.Meter()
    stats = {'tasks': len(curriculum), 'fit': 0, 'learned_hidden_valid': 0, 'learned_hidden_invalid': 0, 'consolidations': 0,
             'by_part': {'families': [0, 0], 'list_functions_train': [0, 0]}}
    t0 = time.time(); attempts = 0
    with language():
        for t in curriculum:
            with BM.arm_ctx(a.arm):
                with W.work_mode(meter):
                    r = rei.solve({'cases': t['cases']}, a.secs)
                p = r.get('program')
                part = 'families' if t['rank'] < 10 else 'list_functions_train'
                stats['by_part'][part][0] += 1
                if p is not None and r['ok'](t['cases']):
                    stats['fit'] += 1; stats['by_part'][part][1] += 1
                    if t['hidden']:
                        stats['learned_hidden_valid' if r['ok'](t['hidden']) else 'learned_hidden_invalid'] += 1
                    rei.learn({'cases': t['cases']}, p, r.get('via'), t['id'])
                attempts += 1
                if attempts % CONSOLIDATE_EVERY == 0:
                    rei.consolidate(); stats['consolidations'] += 1
        with BM.arm_ctx(a.arm):
            rei.consolidate(); stats['consolidations'] += 1
    stats.update(library=len(rei.library), solutions=len(rei.solutions), wall_s=round(time.time() - t0, 1),
                 units=meter.units(), arm=a.arm, secs=a.secs, backend=a.backend,
                 curriculum_sha256=hashlib.sha256(json.dumps([t['id'] for t in curriculum]).encode()).hexdigest())
    tmp = a.out + '.tmp'
    with open(tmp, 'wb') as f:
        pickle.dump({'version': 1, 'meta': stats, 'rei': rei}, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, a.out)
    Path(a.out + '.json').write_text(json.dumps(stats, indent=1), encoding='utf-8')
    print(json.dumps(stats))
    return 0


if __name__ == '__main__':
    sys.exit(main())
