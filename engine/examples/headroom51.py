"""Headroom check for the fresh material (docs/INVENTION_ENGINE.md section 51), fixed before any procedure search on it.

  python examples/headroom51.py MINED_DIR OUT_DIR

For each family (and MIXED), seeded split 300 acquisition / 100 validation (or 3:1 when fewer than 400 laws), and three
procedures scored with section 49's fitness: AU = antiunify; S = search 16 20; FIXED = antiunify; search 16 120; keep 0.05.
Usable: AU coverage <= 0.70 and (S or FIXED) differs from AU by >= 0.10. Material usable: MIXED usable and the best of
the three differs across families.
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import folds, pulsar  # noqa: E402
import procedure_search as PS  # noqa: E402
import transform_acquire as TA  # noqa: E402

PROCS = {'AU': [['antiunify']], 'S': [['search', 16, 20]], 'FIXED': [['antiunify'], ['search', 16, 120], ['keep', 0.05]]}
FAMS = ('NUM', 'LIST2', 'COND', 'HO')


def material(mined):
    sets = {f: json.loads((Path(mined) / f'{f}.json').read_text())['certified'] for f in FAMS}
    rng = random.Random(5102); mixed = []
    for f in FAMS:
        xs = list(sets[f]); rng.shuffle(xs); mixed += xs[:100]
    sets['MIXED'] = mixed; out = {}
    for f, laws in sets.items():
        laws = [tuple(x) for x in laws]; r = random.Random(5101); r.shuffle(laws)
        na = 300 if len(laws) >= 400 else (3 * len(laws)) // 4; nv = 100 if len(laws) >= 400 else len(laws) - na
        out[f] = (laws[:na], laws[na:na + nv])
    return out


def job(a):
    mined, fam, name = a; acq, val = material(mined)[fam]
    with folds.installed():
        h = PS.evaluate(PROCS[name], 0, 150.0, acq, val, TA.probe_lists(433, 16))
    h.pop('cands'); h.update(family=fam, procedure=name, n_acq=len(acq), n_val=len(val)); return h


def main():
    mined, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    fams = FAMS + ('MIXED',); jobs = [(mined, f, p) for f in fams for p in PROCS]
    with Pool(len(jobs)) as pool: res = pool.map(job, jobs)
    tab = {f: {r['procedure']: {k: r[k] for k in ('coverage', 'cpu', 'fitness', 'candidates', 'n_acq', 'n_val')} for r in res if r['family'] == f} for f in fams}
    for f, t in tab.items():
        au = t['AU']['coverage']; t['best'] = max(PROCS, key=lambda p: t[p]['fitness'])
        t['usable'] = au <= 0.70 and max(abs(t['S']['coverage'] - au), abs(t['FIXED']['coverage'] - au)) >= 0.10
    summ = {'design': 'docs/INVENTION_ENGINE.md section 51', 'families': tab,
            'material_usable': tab['MIXED']['usable'] and len({tab[f]['best'] for f in FAMS}) > 1,
            'stamp': pulsar.stamp(0, {'per_procedure_cpu': 150.0, 'cand_rate': PS.RATE, 'price': PS.PRICE})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
