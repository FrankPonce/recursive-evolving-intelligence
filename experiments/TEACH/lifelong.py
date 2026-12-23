"""TEACH lifelong measure (experiments/TEACH/PREREG.md section 3): REI's learning loop over each dev592 session.

One stream per session file (S0A..S3B), tasks in level order (L0 -> L3, controls last), lifelong profile (REI's
defaults), a fresh fork of checkpoint 14 per stream. Each task is solved once under a fresh v8 work allowance of --secs.
A visible fit is learned (visible cases only) and REI consolidates every 11 attempts. The hidden validity of each solve
is recorded for scoring and never fed back. Arms: BASE, or TAUGHT (--taught STORE: rei.teach.installed around the
stream).

    python -I experiments/TEACH/lifelong.py OUT --io-dir data/dev --sessions S0A,...,S3B --secs 10 --workers 8 [--taught S]
"""
import argparse
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
CONSOLIDATE_EVERY = 11
LEVEL_ORDER = {0: 0, 1: 1, 2: 2, 3: 3, 'L0': 0, 'L1': 1, 'L2': 2, 'L3': 3, 'control': 9}


def stream(session, cfg, out_path):
    try:
        import contextlib
        import bench_mode as BM
        BM.configure(cfg['backend'])
        from rei import solver
        from rei.solver import Rei, language
        import rei.work as W
        solver.warm_process(1.0)
        tasks = json.load(open(Path(cfg['io_dir']) / f'{session}-io.json', encoding='utf-8'))['tasks']
        tasks = sorted(tasks, key=lambda t: LEVEL_ORDER.get(t.get('level'), 5))[:cfg.get('limit')]
        rei = Rei(mode='lifelong', taught=False)         # BASE = no TEACH; TAUGHT enters the given store below
        st = contextlib.ExitStack()
        if cfg.get('taught'):
            from rei import teach
            st.enter_context(teach.installed(path=cfg['taught']))
        attempts = 0
        with st, language(), open(out_path, 'w', encoding='utf-8') as out:
            for t in tasks:
                row = {'session': session, 'id': t['id'], 'level': t.get('level'), 'arm': cfg['arm']}
                meter = W.Meter(); w0 = time.perf_counter()
                try:
                    with W.work_mode(meter):
                        r = rei.solve({'cases': t['cases']}, cfg['secs'])
                    p = r.get('program')
                    fit = p is not None and bool(r['ok'](t['cases']))
                    row.update(found=p is not None, fit=fit, via=r.get('via'))
                    if fit:
                        row['hidden_kernel'] = bool(r['ok'](t['hidden'])) if t.get('hidden') else None
                        rei.learn({'cases': t['cases']}, p, r.get('via'), f"{session}:{t['id']}")
                except Exception as e:  # noqa: BLE001
                    row.update(error=f'{type(e).__name__}: {e}'[:200], fit=False)
                s = meter.solves[-1] if meter.solves else {}
                row.update(units=s.get('units'), wall_s=round(time.perf_counter() - w0, 2))
                attempts += 1
                if attempts % CONSOLIDATE_EVERY == 0:
                    rei.consolidate()
                out.write(json.dumps(row) + '\n'); out.flush()
            rei.consolidate()
        return {'session': session, 'ok': True, 'library': len(rei.library), 'solutions': len(rei.solutions)}
    except BaseException:  # noqa: BLE001
        return {'session': session, 'ok': False, 'error': traceback.format_exc()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io-dir', required=True); ap.add_argument('--sessions', required=True)
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--backend', default='native3'); ap.add_argument('--taught', default=None)
    ap.add_argument('--limit', type=int, default=None)
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cfg = {'io_dir': a.io_dir, 'secs': a.secs, 'backend': a.backend, 'taught': a.taught, 'limit': a.limit,
           'arm': 'TAUGHT' if a.taught else 'BASE'}
    sess = a.sessions.split(',')
    t0 = time.time()
    with get_context('spawn').Pool(max(1, min(a.workers, len(sess)))) as pool:
        res = pool.starmap(stream, [(s, cfg, str(out / f'rows-{s}.jsonl')) for s in sess])
    rows = [json.loads(l) for s in sess for l in open(out / f'rows-{s}.jsonl', encoding='utf-8') if l.strip()]
    summ = {'arm': cfg['arm'], 'tasks': len(rows), 'fit': sum(bool(r.get('fit')) for r in rows),
            'hidden_valid': sum(r.get('hidden_kernel') is True for r in rows),
            'wrong_fit': sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in rows),
            'by_group': {}, 'errors': sum('error' in r for r in rows), 'streams': res, 'wall_s': round(time.time() - t0, 1),
            'config': cfg}
    for r in rows:
        g = summ['by_group'].setdefault(r['session'][:2], {'tasks': 0, 'hidden_valid': 0, 'wrong_fit': 0})
        g['tasks'] += 1; g['hidden_valid'] += r.get('hidden_kernel') is True
        g['wrong_fit'] += r.get('fit') is True and r.get('hidden_kernel') is False
    with open(out / 'summary.json', 'w', encoding='utf-8', newline='') as f:
        f.write(json.dumps(summ, indent=1) + '\n')
    print(json.dumps({k: summ[k] for k in ('arm', 'tasks', 'fit', 'hidden_valid', 'wrong_fit', 'by_group', 'errors', 'wall_s')}))
    if not all(x['ok'] for x in res):
        print(json.dumps([x for x in res if not x['ok']])[:3000]); sys.exit(1)


if __name__ == '__main__':
    main()
