"""ISO-1: headroom check for REI-B's procedure language under iso-compute and anytime-AUC scoring.
Pre-registration: experiments/ISO-1/PREREG.md (committed before this runner is executed for the reporting run).

    python experiments/ISO-1/run.py OUT_DIR [--workers 5]        # the single reporting run
    python experiments/ISO-1/run.py OUT_DIR --smoke             # tiny budgets, 2 variants, LIST2 only; not a result

Writes OUT_DIR/rows.jsonl (one row per variant x material x seed, per-budget coverage) and OUT_DIR/summary.json
(readings computed exactly as PREREG.md section 5 states). Refuses to overwrite.
"""
import argparse
import hashlib
import json
import statistics
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(REPO))
from rei import engine, isocompute as iso  # noqa: E402
import headroom51 as H  # noqa: E402  (engine/examples, verbatim: material splits, seeds 5101/5102)
import procedure_search as PS  # noqa: E402
import transform_acquire as TA  # noqa: E402

MINED = engine.ENGINE / 'results' / 'law-mine2-2026-12-06'
BUDGETS = (15000, 60000, 240000, 960000)
PRIMARY = ('LIST2', 'MIXED'); SECONDARY = ('NUM', 'COND', 'HO')
SEEDS = {'LIST2': (0, 1, 2), 'MIXED': (0, 1, 2), 'NUM': (0,), 'COND': (0,), 'HO': (0,)}
MARGIN = 0.03

VARIANTS = {   # fixed in PREREG.md section 3 before any run; translations of 49/51's procedures plus four allocations
    'V0-AU':          [['antiunify']],
    'V1-S':           [['search', 16, 1.0]],
    'V2-FIXED':       [['antiunify'], ['search', 16, 1.0], ['keep', 0.05]],
    'V3-RESIDUAL':    [['antiunify'], ['residual'], ['search', 16, 1.0], ['keep', 0.05]],
    'V4-ITERATIVE':   [['antiunify'], ['residual'], ['search', 16, 0.33], ['residual'], ['search', 16, 0.67], ['keep', 0.05]],
    'V5-SEARCHFIRST': [['search', 16, 1.0], ['residual'], ['antiunify'], ['keep', 0.05]],
    'V6-WIDE':        [['antiunify'], ['search', 64, 1.0], ['keep', 0.05]],
    'V7-RESTARTS':    [['antiunify'], ['repeat', 3, [['search', 8, 0.33]]], ['keep', 0.05]],
    'V8-CONDITIONAL': [['antiunify'], ['if', ['explained', '>=', 0.7], [['keep', 0.05]], [['residual'], ['search', 16, 1.0], ['keep', 0.05]]]],
    'V9-NOKEEP':      [['antiunify'], ['residual'], ['search', 16, 1.0]],
    'V10-FIXED-NOKEEP': [['antiunify'], ['search', 16, 1.0]],
}
_G = {}


def _material(fam):
    if 'm' not in _G: _G['m'] = H.material(str(MINED))
    acq, val = _G['m'][fam]
    held = []
    if fam == 'LIST2':                                     # laws past the 400 used for acquisition and validation
        import random
        laws = [tuple(x) for x in json.loads((MINED / 'LIST2.json').read_text())['certified']]
        random.Random(5101).shuffle(laws); held = laws[400:]
    return acq, val, held


def job(args):
    name, fam, seed, budgets = args
    from exnihilo import folds, programs
    from exnihilo.genesis import _ctx
    if 'g' not in _G: _G['g'] = engine.load_checkpoint(engine.PILOT1_CHECKPOINT)
    g = _G['g']; acq, val, held = _material(fam); vprobes = TA.probe_lists(433, 16)
    def cover(cands, laws):
        with _ctx(g.state['substrate']), programs.installed():
            return sum(PS.simplify(cands, l, vprobes)[0] is not None for l, _ in laws)
    t0 = time.process_time()
    try:
        with folds.installed():
            r = iso.anytime(VARIANTS[name], g, acq, budgets, seed, lambda c: cover(c, val) / len(val))
            last = r['rows'][-1]
            held_n = cover(last['cands'], held) if held else None
        err = None
    except Exception as e:                                  # recorded, scored 0 (PREREG 6)
        r = {'rows': [{'budget': b, 'coverage': 0.0, 'work': 0, 'cpu': 0, 'candidates': 0, 'bound': False} for b in budgets], 'auc': 0.0}
        held_n = None; err = repr(e)
    for x in r['rows']: x.pop('cands', None)
    return {'variant': name, 'material': fam, 'seed': seed, 'auc': r['auc'], 'rows': r['rows'], 'held_out': held_n,
            'n_held': len(held), 'n_acq': len(acq), 'n_val': len(val), 'error': err, 'job_cpu': round(time.process_time() - t0, 2)}


def summarise(rows):
    def mean_auc(v, m): return statistics.mean(r['auc'] for r in rows if r['variant'] == v and r['material'] == m)
    def sd_auc(v, m):
        xs = [r['auc'] for r in rows if r['variant'] == v and r['material'] == m]
        return statistics.stdev(xs) if len(xs) > 1 else 0.0
    def final(v, m): return statistics.mean(r['rows'][-1]['coverage'] for r in rows if r['variant'] == v and r['material'] == m)
    mats = sorted({r['material'] for r in rows}); names = sorted({r['variant'] for r in rows})
    table = {m: {v: {'mean_auc': round(mean_auc(v, m), 4), 'sd_auc': round(sd_auc(v, m), 4), 'mean_final': round(final(v, m), 4)} for v in names} for m in mats}
    out = {'table': table, 'readings': {}}
    for m in [x for x in PRIMARY if x in mats]:                                   # R1, per primary material
        others = [v for v in names if v != 'V2-FIXED']
        best = max(others, key=lambda v: (mean_auc(v, m), -len(VARIANTS[v])))
        delta = mean_auc(best, m) - mean_auc('V2-FIXED', m); thr = max(MARGIN, 2 * max(sd_auc(best, m), sd_auc('V2-FIXED', m)))
        out['readings'][f'R1-{m}'] = {'best_other': best, 'delta_auc_vs_fixed': round(delta, 4), 'threshold': round(thr, 4), 'headroom': delta >= thr,
                                      'au_only_minus_fixed': round(mean_auc('V0-AU', m) - mean_auc('V2-FIXED', m), 4)}
    BASE = ('V0-AU', 'V1-S', 'V2-FIXED')                                          # R1b (decisive): beyond the simple procedures
    for m in [x for x in PRIMARY if x in mats]:
        base = max([b for b in BASE if b in names], key=lambda v: mean_auc(v, m)); comp = [v for v in names if v not in BASE]
        best = max(comp, key=lambda v: (mean_auc(v, m), -len(VARIANTS[v])))
        delta = mean_auc(best, m) - mean_auc(base, m); thr = max(MARGIN, 2 * max(sd_auc(best, m), sd_auc(base, m)))
        out['readings'][f'R1b-{m}'] = {'best_simple': base, 'best_composed': best, 'delta_auc': round(delta, 4), 'threshold': round(thr, 4),
                                       'headroom': delta >= thr}
    r1b = [out['readings'][f'R1b-{m}']['headroom'] for m in PRIMARY if m in mats]
    out['readings']['R2'] = {'proceed_to_ISO-2': any(r1b), 'verdict': 'compositional headroom present: run ISO-2 procedure search' if any(r1b) else
                             'no compositional headroom in ISO v1 on this material: redesign the procedure language before the freeze'}
    fams = [f for f in ('NUM', 'LIST2', 'COND', 'HO') if f in mats]               # R3, seed 0 only
    if len(fams) == 4:
        s0 = lambda v, f: next(r['auc'] for r in rows if r['variant'] == v and r['material'] == f and r['seed'] == 0)
        single = max(names, key=lambda v: sum(s0(v, f) for f in fams)); oracle = {f: max(names, key=lambda v: s0(v, f)) for f in fams}
        gain = statistics.mean(s0(oracle[f], f) - s0(single, f) for f in fams)
        out['readings']['R3'] = {'best_single': single, 'oracle_per_family': oracle, 'mean_gain': round(gain, 4), 'selection_headroom': gain >= MARGIN}
    for m in [x for x in PRIMARY if x in mats]:                                   # R4, descriptive
        by_auc = sorted(names, key=lambda v: -mean_auc(v, m)); by_final = sorted(names, key=lambda v: -final(v, m))
        out['readings'][f'R4-{m}'] = {'rank_by_auc': by_auc, 'rank_by_final': by_final, 'top_differs': by_auc[0] != by_final[0]}
    out['integrity'] = {'bound_runs': sum(x['bound'] for r in rows for x in r['rows']), 'errors': [r for r in rows if r['error']],
                        'max_work_over_budget': max((x['work'] - x['budget']) for r in rows for x in r['rows'])}
    return out


def provenance():
    def git(*a): return subprocess.run(['git', '-C', str(REPO), *a], capture_output=True, text=True).stdout.strip()
    files = [Path(__file__), REPO / 'rei' / 'isocompute.py', engine.LINEAGE / 'checkpoints' / engine.PILOT1_CHECKPOINT] + sorted(MINED.glob('*.json'))
    return {'commit': git('rev-parse', 'HEAD'), 'dirty': bool(git('status', '--porcelain')), 'python': sys.version.split()[0],
            'sha256': {str(f.relative_to(REPO)).replace('\\', '/'): hashlib.sha256(f.read_bytes()).hexdigest() for f in files},
            'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=5); ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists() or (out / 'rows.jsonl').exists(): sys.exit('refusing to overwrite')
    if a.smoke: jobs = [(v, 'LIST2', 0, (1000, 4000)) for v in ('V0-AU', 'V1-S', 'V2-FIXED', 'V3-RESIDUAL')]
    else: jobs = [(v, m, s, BUDGETS) for m in PRIMARY + SECONDARY for s in SEEDS[m] for v in VARIANTS]
    for v in VARIANTS.values(): iso.validate(v)
    prov = provenance(); (out / 'provenance.json').write_text(json.dumps(prov, indent=1))
    rows = []
    with Pool(a.workers) as pool, (out / 'rows.jsonl').open('w') as fh:
        for r in pool.imap_unordered(job, jobs):
            rows.append(r); fh.write(json.dumps(r) + '\n'); fh.flush()
            print(r['material'], r['variant'], r['seed'], r['auc'], [x['coverage'] for x in r['rows']], r['error'] or '', flush=True)
    summ = summarise(rows); summ['provenance'] = prov; summ['smoke'] = a.smoke
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps(summ['readings'], indent=1))


if __name__ == '__main__':
    main()
