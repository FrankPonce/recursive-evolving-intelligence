"""EXT-2 headroom gate (docs/INVENTION_ENGINE.md 69): plain forward search on the CALIBRATION slice only.

  python examples/ext2_gate.py ROUND [--cands 200000] [--workers 8]
Accept the round if plain search solves 15 % to 70 % of calibration tasks (hidden-valid). Never touches data/ext2/evaluation.
"""
import argparse
import contextlib
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import positional, pulsar, semantic_memory as SM  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402
import memory_m3 as M3  # noqa: E402

CAL = ROOT / 'data' / 'ext2' / 'calibration'


def one(job):
    tid, cands, lang = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork()
    t = json.loads((CAL / f'{tid}.json').read_text())
    with M3.ctx(g), (positional.installed() if lang == 'v2' else contextlib.nullcontext()):
        p, gen = SM._plain({'cases': t['visible']}, cands, False)
        return {'task': tid, 'found': p, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden'])}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('round'); ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--lang', choices=('canonical', 'v2'), default='canonical', help='v2 adds exnihilo.positional (language v2 + d_nsort)')
    ap.add_argument('--name', default='gate', help='output file stem; use e.g. diag-v2 for a diagnostic that is not the gate')
    a = ap.parse_args(); ids = sorted(p.stem for p in CAL.glob('*.json'))
    with Pool(a.workers) as pool: rows = pool.map(one, [(t, a.cands, a.lang) for t in ids])
    solved = sum(r['hidden_valid'] for r in rows); share = solved / max(1, len(ids))
    out = {'round': a.round, 'lang': a.lang, 'calibration_tasks': len(ids), 'plain_solved': solved, 'share': round(share, 3),
           'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in rows), 'accept': 0.15 <= share <= 0.70}
    res = ROOT / 'results' / 'ext2-material' / f'round{a.round}'; res.mkdir(parents=True, exist_ok=True)
    (res / f'{a.name}.json').write_text(json.dumps(dict(out, rows=rows), indent=1)); print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
