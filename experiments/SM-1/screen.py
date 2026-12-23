"""SM-1 Stage A screen (docs/research/sm-1-prereg.md). Development material (SM-0 generator v2) and, for the regression
gate, the integer-list development screen (data/dev/S*-io.json on the Verda archive; never read by this session).

Every arm solves every task from the SAME fixed pre-task state (a new REI: checkpoint fork, memory corpus preloaded,
empty library; REI's default configuration, CTX off), each task in its own Rei.exam(), nothing learned, a fresh v7 Meter
per solve, and a FRESH inducer per solve (no memo carries between tasks, so dealing order cannot matter). Hidden and
long-hidden cases are judged after the solve, outside the meter.

Arms (schedule, induction level, allowance scale):
  B0        FIXED      none       1x    incumbent
  B1        DECOMPOSE  none       1x    strongest fixed schedule (LANG-2b Stage B's B1: DECOMPOSE on every solve)
  I1        FIXED      I1         1x    LANG-2b I1 as frozen (ablation: separates I1's own hypotheses from SM's; reported)
  M1        FIXED      I1+SM1     1x    observed-state scan hypotheses
  M2        FIXED      I1+SM2     1x    M1 + latent-state completion ("M1+M2")
  B1+M2     DECOMPOSE  I1+SM2     1x    reported only (the combination LANG-2b noted would need its own prereg)
  B2X4      FIXED      none       4x    extra compute, descriptive only
  OFF       FIXED      I1+SM2 constructed but not installed (identity check: must equal B0 row for row)
  Stage A' (prereg section 10):
  M2s       FIXED      SM2 only (I1's own hypotheses off)   1x
  B1r       DECOMPOSE_R none     1x    tuning: the new default's schedule with deduce's share restored to 0.2 (from decompose)
  B1+M2r    DECOMPOSE_R I1+SM2   1x    tuning: is M2 additive to B1 once deduce has its time back?
  B1+M2sr   DECOMPOSE_R SM2 only 1x    tuning: the same with the SM hypotheses only (the likely Stage B arm)

    py -3.12 -I screen.py OUT_DIR [--io DIR] [--glob 'SM0-*-io.json'] [--arms B0,B1,...] [--secs 10] [--workers 2]
                                  [--only ID,ID] [--stride 1] [--shard i/n] [--native]
"""
import argparse
import hashlib
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
PER_SOLVE = ('allowance_units', 'units', 'overshoot_units', 'accepted', 'exhausted', 'exhausted_at')
ARMS = {'B0': ('FIXED', None, 1), 'B1': ('DECOMPOSE', None, 1), 'I1': ('FIXED', 'I1', 1), 'M1': ('FIXED', 'SM1', 1),
        'M2': ('FIXED', 'SM2', 1), 'B1+M2': ('DECOMPOSE', 'SM2', 1), 'B2X4': ('FIXED', None, 4), 'OFF': ('FIXED', 'OFF', 1),
        # Stage A' (sm-1-prereg.md section 10): SM hypotheses only; and the rebalanced new default (tuning arms)
        'M2s': ('FIXED', 'SM2s', 1), 'B1r': ('DECOMPOSE_R', None, 1), 'B1+M2r': ('DECOMPOSE_R', 'SM2', 1),
        'B1+M2sr': ('DECOMPOSE_R', 'SM2s', 1),
        # WITNESS-2 (docs/research/witness-2.md): deduce's core step replaced by the witness-driven one (scoped)
        'B1+W2': ('DECOMPOSE', None, 1), 'B1+M2r+W2': ('DECOMPOSE_R', 'SM2', 1)}
W2_ARMS = {'B1+W2', 'B1+M2r+W2'}
# COND-1 (docs/research/cond-1.md): conditional bodies in LANG-2b's synthesizer (rei/induce_cond.py), scoped
ARMS.update({'B1+M2r+C': ('DECOMPOSE_R', 'SM2', 1), 'M2+C': ('FIXED', 'SM2', 1), 'B1+M2r+C+W2': ('DECOMPOSE_R', 'SM2', 1)})
W2_ARMS.add('B1+M2r+C+W2')
COND_ARMS = {'B1+M2r+C', 'M2+C', 'B1+M2r+C+W2'}
# COND-1 with Occam selection among fitting splits (induce_cond.SELECT = 'smallest'; opt-in)
ARMS.update({'B1+M2r+Cs': ('DECOMPOSE_R', 'SM2', 1), 'B1+M2r+Cs+W2': ('DECOMPOSE_R', 'SM2', 1)})
W2_ARMS.add('B1+M2r+Cs+W2')
COND_SMALLEST = {'B1+M2r+Cs', 'B1+M2r+Cs+W2'}
COND_ARMS |= COND_SMALLEST
# COVER (docs/research/cover-1.md): EUSolver-style covers alone (V) and combined after COND-1 (CV)
ARMS.update({'B1+M2r+V': ('DECOMPOSE_R', 'SM2', 1), 'B1+M2r+CV': ('DECOMPOSE_R', 'SM2', 1),
             'B1+M2r+CV+W2': ('DECOMPOSE_R', 'SM2', 1), 'B1+M2r+V+W2': ('DECOMPOSE_R', 'SM2', 1)})
W2_ARMS.update({'B1+M2r+CV+W2', 'B1+M2r+V+W2'})
COVER_ARMS = {'B1+M2r+V': 'cover', 'B1+M2r+CV': 'combined', 'B1+M2r+CV+W2': 'combined', 'B1+M2r+V+W2': 'cover'}


def schedules():
    from rei import solver
    return {'FIXED': (solver.DEDUCE, solver.BIDIR, solver.FORWARD, solver.BESTD),
            'DECOMPOSE': (0.1, 0.2, 0.2, (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8))),
            # DECOMPOSE with deduce's share restored to 0.2 inside the same allowance, taken from decompose: REI-best then
            # receives 0.6 instead of 0.7 of the allowance, and macfac / conceptgraph keep their absolute time (0.07 of the
            # allowance each = 7/60 of 0.6); decompose gets the rest (0.46 instead of 0.56, when every stage uses its cap)
            'DECOMPOSE_R': (0.2, 0.2, 0.2, (('macfac-v1', 7 / 60), ('conceptgraph-v1', 7 / 60), ('decompose-v1', 46 / 60)))}


def load(io, pattern):
    out = []
    for f in sorted(Path(io).glob(pattern)):
        out += json.loads(f.read_text())['tasks']
    return out


def _size(t):
    return 1 + sum(_size(c) for c in t[1:] if isinstance(c, list)) if isinstance(t, list) else 0


def worker(widx, cfg, jobs, out_path):
    try:
        import contextlib
        from rei import engine  # noqa: F401
        from rei import solver, work as W, deduce, induce, induce_sm
        from rei.solver import Rei, language, warm_process
        from exnihilo.cosmos import dump
        if cfg['native']:                        # native3, GATE-0's switch set
            from rei import native_exec as NX
            from rei.native_enum import NativeEnumerator
            from rei import native_factorial as NF, native_backward
            solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True
            solver.REIBEST_NATIVE = True; NX.EXTENDED_HIGHER = True
            solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True
            NF.NATIVE_KGSEARCH = True; deduce.NATIVE = True; native_backward.enable()
        else:
            solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False
        W.MEMO_CONCEPTS = False
        warm_process(1.0)
        rei = Rei()
        sched = schedules()
        f = open(out_path, 'a', encoding='utf-8')
        with language():
            rei._load_memory()
            lib0, sol0 = len(rei.library), len(rei.solutions)
            for arm, t in jobs:
                sname, level, scale = ARMS[arm]
                d, b, fw, plan = sched[sname]
                st = contextlib.ExitStack()
                for attr, val in (('DEDUCE', d), ('BIDIR', b), ('FORWARD', fw),
                                  ('REIBEST', {**solver.REIBEST, 'BESTD': (plan, False)})):
                    st.callback(setattr, solver, attr, getattr(solver, attr)); setattr(solver, attr, val)
                ind = None
                if level == 'I1':
                    ind = induce.Inducer('I1')
                elif level in ('SM1', 'SM2'):
                    ind = induce_sm.SMInducer(level)
                elif level == 'SM2s':
                    ind = induce_sm.SMInducer('SM2', i1=False)
                elif level == 'OFF':
                    induce_sm.SMInducer('SM2')             # constructed, never installed
                assert deduce.INDUCE is None
                deduce.INDUCE = ind
                if arm in COND_ARMS:
                    from rei import induce_cond as IC
                    st.enter_context(IC.installed())
                    st.callback(setattr, IC, 'SELECT', IC.SELECT)
                    IC.SELECT = 'smallest' if arm in COND_SMALLEST else 'first'
                if arm in COVER_ARMS:
                    from rei import cover as CV
                    st.enter_context(CV.installed(COVER_ARMS[arm]))
                w2 = None
                if arm in W2_ARMS:
                    from rei import witness_deduce as WD
                    st.enter_context(WD.installed()); w2 = dict(WD.STATS)
                st.callback(setattr, deduce, 'INDUCE', None)
                with st:
                    meter = W.Meter()
                    c0 = dict(meter.c); n0 = len(meter.solves)
                    w0 = time.perf_counter()
                    with rei.exam():
                        with W.work_mode(meter):
                            try:
                                r = rei.solve({'cases': t['cases']}, cfg['secs'] * scale)
                            except Exception as e:  # noqa: BLE001
                                r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
                            logical = {k: meter.c[k] - c0[k] for k in W.COUNTERS}
                        wall = time.perf_counter() - w0
                        p = r['program']
                        hid = bool(p is not None and r['ok'](t['hidden']))
                        lng = (t.get('sm') or {}).get('hidden_long') or []
                        hl = bool(p is not None and r['ok'](lng)) if lng else None
                    rec = meter.solves[-1] if len(meter.solves) > n0 else {}
                    induced = bool(ind is not None and ind.accepted and p is not None and dump(p) in ind.accepted)
                    sm_induced = bool(induced and any(c in dump(p) for c in getattr(ind, 'sm_yielded', [])))
                    sm = t.get('sm') or {}
                    row = {'arm': arm, 'task': t['id'], 'level': t['level'],
                           **{k: sm.get(k) for k in ('format', 'ability', 'family', 'class', 'Q', 'A', 'machine')},
                           'via': r['via'], 'induced': induced, 'sm_induced': sm_induced, 'fit': p is not None, 'hidden_ok': hid, 'long_ok': hl,
                           'program': p, 'prog': hashlib.sha256(dump(p).encode()).hexdigest()[:12] if p is not None else None,
                           'size': _size(p) if p is not None else None, **{k: rec.get(k) for k in PER_SOLVE},
                           'logical': logical, 'wall': round(wall, 3), 'worker': widx,
                           'sm_log': [list(x) for x in getattr(ind, 'sm_log', [])][-12:],
                           'witness_stats': ({k: v - w2.get(k, 0) for k, v in __import__('rei.witness_deduce', fromlist=['x']).STATS.items()
                                              if v - w2.get(k, 0)} if w2 is not None else None),
                           'state_unchanged': (len(rei.library), len(rei.solutions)) == (lib0, sol0)}
                    f.write(json.dumps(row, default=str) + '\n'); f.flush()
        f.write(json.dumps({'worker_end': widx, 'accounting': W.ACCOUNTING_VERSION, 'rates': W.RATES_VERSION}) + '\n')
        f.close()
    except BaseException:  # noqa: BLE001
        Path(out_path).with_suffix('.error').write_text(traceback.format_exc())
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io', default=str(ROOT / 'experiments' / 'SM-0' / 'dev'))
    ap.add_argument('--glob', default='SM0-*-io.json'); ap.add_argument('--arms', default='B0,B1,I1,M1,M2,B1+M2,B2X4,OFF')
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--only', default=''); ap.add_argument('--stride', type=int, default=1)
    ap.add_argument('--shard', default='0/1'); ap.add_argument('--native', action='store_true')
    a = ap.parse_args()
    if 'automata-eval' in a.io.replace('\\', '/'):
        sys.exit('this harness never reads D:/automata-eval (sealed material); use the Verda archive copy')
    arms = a.arms.split(',')
    for x in arms:
        if x not in ARMS:
            sys.exit(f'unknown arm {x}')
    tasks = load(a.io, a.glob)
    if a.only:
        keep = set(a.only.split(','))
        tasks = [t for t in tasks if t['id'] in keep]
    tasks = tasks[::a.stride]
    i, n = (int(v) for v in a.shard.split('/'))
    jobs = [(arm, t) for arm in arms for t in tasks]
    jobs = [j for k, j in enumerate(jobs) if k % n == i]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    import subprocess
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    io_hash = hashlib.sha256(b''.join(f.read_bytes() for f in sorted(Path(a.io).glob(a.glob)))).hexdigest()[:16]
    cfg = {'secs': a.secs, 'arms': arms, 'tasks': len(tasks), 'jobs': len(jobs), 'commit': commit, 'io_sha256_16': io_hash,
           'glob': a.glob, 'workers': a.workers, 'native': a.native, 'backend': 'native3' if a.native else 'python',
           'shard': a.shard}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1))
    jobs.sort(key=lambda j: -ARMS[j[0]][2])               # 4x jobs first, then dealt round-robin
    W = max(1, a.workers)
    deal = [jobs[k::W] for k in range(W)]
    ctx = get_context('spawn')
    ps = [ctx.Process(target=worker, args=(k, cfg, deal[k], str(out / f'rows-w{k}.jsonl'))) for k in range(W) if deal[k]]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    print(json.dumps(cfg))


if __name__ == '__main__':
    main()
