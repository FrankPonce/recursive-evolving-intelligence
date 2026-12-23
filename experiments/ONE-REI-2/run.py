"""ONE-REI-2 runner for the arms ONE and ONE-OFF (PLAN.md, frozen rule). The arm LL is today's lifelong default, run by
experiments/MBX-A0-S0-diagnostics/cascade.py exactly as PEER-METER's lifelong part (arm FIXED).

Streams and sessions are CTX-1b's (experiments/CTX-1b-context/run.py make_streams: pattern XA YA ZA XB WA YB ZB WB,
8 orders of S0-S3), and each session follows CTX-1b's run_session protocol:
  returning family   cold exams on its level 1, 2 and 3 tasks first
  learn              levels 0, 1, 2 in file order; after each level a consolidation
  eval               level 3 and control tasks as exams
One REI per stream, kept across the stream's 8 sessions (lifelong): rei.mode = 'single-shot' (today's single-shot
profile, unchanged) and one rei.onerei.Learner (ONE REI's loop as built: storage, consolidation, the bounded offer).
  ONE       learning on: after a learn-phase solve whose program fits the visible cases, Learner.learn; after each
            learn level, Learner.consolidate(level)
  ONE-OFF   the same solver and protocol with learning off: nothing is kept
As in ONE REI, every solve runs in its own Rei.exam(), so engine statistics never carry between tasks; only what the
Learner keeps does. Hidden cases score a row only after its solve.

Rows use cascade.py's schema ('kind' solve / session; si, task_id, level, phase, units, fit, via, prog, hidden_ok,
session, family), so experiments/ONE-REI-2/verdict.py scores all three arms with cascade.py's own _metrics.

    python -I experiments/ONE-REI-2/run.py OUT --io IO --arms ONE,ONE-OFF --streams S0-S3:XYZW,... --orders ...
                                        [--secs 10] [--sessions 8] [--backend native3] [--workers 16] [--smoke]
Output: OUT/<arm>__<stream>.jsonl (as cascade.py), OUT/config.json.
"""
import argparse
import hashlib
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
sys.path.insert(0, str(ROOT / 'experiments' / 'MBX-A0-S0-diagnostics'))
ARMS = ('ONE', 'ONE-OFF')
TASK_SPEND_BOUND = 0.05          # reference s: CTX-1b's integrity bound (allowance + one enumeration batch)


def _ph(p):
    from exnihilo.cosmos import dump
    return hashlib.sha256(dump(p).encode()).hexdigest()[:12] if p is not None else None


def run_stream(args):
    out, arm, io, stream, orders, cfg = args
    try:
        import bench_mode as BM
        BM.configure(cfg['backend'])
        import run as D                                    # MBX-A0-S0 diagnostics: load_runner (CTX-1b, CARRY-1)
        R = D.load_runner()
        from rei import solver, onerei
        from rei.solver import Rei, language, calls, lib_name
        import rei.work as W
        solver.warm_process(1.0)
        sessions = R.make_streams(io, R.DEV_SETS, tuple(orders))[stream][:cfg['sessions']]
        rei = Rei(); rei.mode = 'single-shot'; rei.ss_extras = ()
        L = onerei.Learner(rei, on=(arm == 'ONE'))
        allow = round(cfg['secs'] * W.SCALE); bound = round((cfg['secs'] + TASK_SPEND_BOUND) * W.SCALE)
        path = Path(out) / f'{arm}__{R.safe(stream)}.jsonl'
        seen, prev_lib = set(), set()
        with language(), path.open('w', encoding='utf-8') as f:
            for si, s in enumerate(sessions):
                d = R.C1.load(s['path'], cfg['smoke']); returning = s['identity'] in seen; seen.add(s['identity'])
                tasks = list(d['tasks']); learn_n = 0; cons = []; cons_t = [0.0, 0.0]

                def attempt(t, phase, learn):
                    task = {'cases': t['cases']}
                    rec = {'kind': 'solve', 'si': si, 'task_id': t['id'], 'level': t['level'], 'phase': phase,
                           'scale': 1, 'effective_allowance_units': allow}
                    meter = W.Meter(); w0 = time.perf_counter(); c0 = time.process_time()
                    r, orec = {'program': None, 'via': None}, {}
                    try:
                        with W.work_mode(meter), rei.exam():
                            r, orec = L.solve(task, cfg['secs'])
                    except Exception as e:  # noqa: BLE001
                        r, orec = {'program': None, 'via': f'error:{type(e).__name__}'}, {}
                    p = r.get('program')
                    units = sum(x.get('units') or 0 for x in meter.solves)
                    rec.update(units=units, units_outside_solves=meter.units() - units,
                               overshoot_effective_units=max(0, units - allow), spend_violation=units > bound,
                               exhausted=any(x.get('exhausted') for x in meter.solves), solves=len(meter.solves),
                               wall_s=round(time.perf_counter() - w0, 4), cpu_s=round(time.process_time() - c0, 4),
                               fit=p is not None, via=r.get('via'), prog=_ph(p),
                               offered=len(orec.get('offered') or ()), used_learned=len(orec.get('used') or ()),
                               eligible=orec.get('eligible', 0),
                               library=[n for n in (sorted(calls(p)) if p is not None else []) if n.startswith('d_l') and len(n) == 11])
                    visible = bool(p is not None and r['ok'](t['cases']))
                    rec['visible_fit'] = visible
                    rec['hidden_ok'] = bool(p is not None and r['ok'](t['hidden']))     # scoring only, after the solve
                    if learn and visible:
                        L.learn(task, p)                            # her own visible fit; never the hidden result
                    f.write(json.dumps({**rec, 'session': s['name'], 'family': s['identity']}) + '\n')

                if returning:
                    for t in [x for x in tasks if x['level'] in (1, 2, 3)]:
                        attempt(t, 'cold', False)
                for lv in (0, 1, 2):
                    for t in [x for x in tasks if x['level'] == lv]:
                        attempt(t, 'learn', True); learn_n += 1
                    w0, c0 = time.perf_counter(), time.process_time()
                    cons += L.consolidate(lv)
                    cons_t[0] += time.perf_counter() - w0; cons_t[1] += time.process_time() - c0
                for t in [x for x in tasks if x['level'] in (3, 'control')]:
                    attempt(t, 'eval', False)
                lib = {lib_name(e) for e in rei.library}
                f.write(json.dumps({'kind': 'session', 'si': si, 'session': s['name'], 'family': s['identity'],
                                    'returning': returning, 'learn_tasks': learn_n, 'library': len(lib),
                                    'library_new': sorted(lib - prev_lib), 'store': 0, 'store_new': 0, 'depth_max': 0,
                                    'consolidation': {'calls': 3, 'wall_s': round(cons_t[0], 4), 'cpu_s': round(cons_t[1], 4)},
                                    'learned_items': len(L.items), 'learned_stored': L.stored, 'learned_translated': L.translated,
                                    'learned_offers': sum(x['offers'] for x in L.items.values()),
                                    'learned_uses': sum(x['uses'] for x in L.items.values()),
                                    'learned_used_entries': sum(x['uses'] > 0 for x in L.items.values()),
                                    'consolidated_new': cons}) + '\n')
                f.flush(); prev_lib = lib
        return {'arm': arm, 'stream': stream, 'ok': True, 'sessions': len(sessions)}
    except BaseException:  # noqa: BLE001
        return {'arm': arm, 'stream': stream, 'error': traceback.format_exc()[-3000:]}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io', required=True); ap.add_argument('--arms', default='ONE,ONE-OFF')
    ap.add_argument('--streams', required=True); ap.add_argument('--orders', required=True)
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--sessions', type=int, default=8)
    ap.add_argument('--backend', default='native3'); ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args(argv)
    arms = a.arms.split(','); assert all(x in ARMS for x in arms), arms
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cfg = {'secs': a.secs, 'sessions': a.sessions, 'backend': a.backend, 'smoke': a.smoke}
    from rei import work, runinfo, graph_cache
    (out / 'config.json').write_text(json.dumps({'cfg': cfg, 'io': a.io, 'arms': arms, 'streams': a.streams.split(','),
                                                 'orders': a.orders.split(','), 'accounting': graph_cache.accounting_label(),
                                                 'rates_version': work.RATES_VERSION, 'run': runinfo.static(),
                                                 'started': time.time()}, indent=1, default=str), encoding='utf-8')
    jobs = [(str(out), arm, a.io, s, a.orders.split(','), cfg) for arm in arms for s in a.streams.split(',')]
    with get_context('spawn').Pool(min(a.workers, len(jobs))) as pool:
        res = pool.map(run_stream, jobs, chunksize=1)
    for r in res:
        print(r['arm'], r['stream'], 'ok' if r.get('ok') else 'ERROR\n' + r['error'])
    return 1 if any('error' in r for r in res) else 0


if __name__ == '__main__':
    sys.exit(main())
