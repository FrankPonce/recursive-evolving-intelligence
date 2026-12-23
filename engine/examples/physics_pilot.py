"""Cross-engine physics pilot: do Cosmos discoveries used as lab physics expand what
the laboratory can do? Organisms with and without `physics_import`, same seeds.
Usage: python examples/physics_pilot.py OUTDIR [SEEDS] [CYCLES]
"""
import json
import random
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo.organism import Organism


def run(arg):
    seed, cycles, physics = arg[:3]; extra = arg[3] if len(arg) > 3 else ()
    with tempfile.TemporaryDirectory() as d:
        o = Organism.init(Path(d) / 'o.sqlite', seed=seed)
        try:
            m = o.meta(); m['features']['physics_import'] = physics
            for f in extra:
                if physics: m['features'][f] = True
            with o.db: o.put('organism_meta', 'config', m)
            for _ in range(cycles): o.tick()
            st = o.status(); caps = o.rows('capability_records'); worlds = o.rows('lab_worlds')
            physics_worlds = {k for k, w in worlds.items() if 'transform' in w['law']}
            from_physics = sum(1 for c in caps.values() if c.get('kind') == 'codebook' and 'transform' in c['world']['law'])
            best = max((c['bits_per_use'] / max(1, c['primary']['work']) for c in caps.values()
                        if c.get('kind') == 'codebook' and c['correctable_errors'] >= 1), default=0)
            retired = len(o.meta().get('retired_worlds', []))
            return {'seed': seed, 'physics': physics, 'retired_worlds': retired, 'capabilities': st['capabilities'], 'codebooks': st['codebooks'],
                    'lab_worlds': st['lab_worlds'], 'physics_worlds': len(physics_worlds), 'codebooks_from_physics': from_physics,
                    'witnessed_objectives': st['witnessed_objectives'], 'objectives': st['objectives'],
                    'best_robust_bits_per_work': best}
        finally: o.close()


def boot(v):
    rng = random.Random(0); b = sorted(mean(rng.choices(v, k=len(v))) for _ in range(4000))
    return {'mean': mean(v), 'ci95': [b[99], b[3899]]}


def main(out, seeds=6, cycles=120, extra=()):
    """'physics' arm = physics_import plus any extra features; 'plain' arm = none."""
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    jobs = [(s, cycles, p, tuple(extra)) for s in range(9000, 9000 + seeds) for p in (True, False)]
    with Pool(12) as pool: rows = pool.map(run, jobs)
    res = {'means': {}, 'paired': {}}
    for p in (True, False):
        rs = [r for r in rows if r['physics'] == p]
        res['means']['physics' if p else 'plain'] = {k: mean(r[k] for r in rs) for k in rs[0] if k not in ('seed', 'physics')}
    for k in ('codebooks', 'lab_worlds', 'witnessed_objectives', 'best_robust_bits_per_work'):
        v = [next(r[k] for r in rows if r['seed'] == s and r['physics']) - next(r[k] for r in rows if r['seed'] == s and not r['physics']) for s in range(9000, 9000 + seeds)]
        res['paired'][k] = boot(v)
    (out / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    (out / 'analysis.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    extra = a[a.index('--extra') + 1].split(',') if '--extra' in a else ()
    main(a[0], int(a[1]) if len(a) > 1 else 6, int(a[2]) if len(a) > 2 else 120, extra)
