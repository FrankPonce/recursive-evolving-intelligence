"""Capability audit (development only, readable family): Ex Nihilo's canonical REI-best configuration on an AB-family
in curriculum order, as engine/examples/rei_best_dev.py runs it (lineage checkpoint, PULSAR accelerated, language v2,
taught memories, in-stream memory). Never run on a sealed family.

    python audit_reibest_dev.py IO.json OUT.json [--secs 10] [--arms BESTD-v2,BESTDNM-v2,DEC-v2]
"""
import contextlib, json, sys, time
from multiprocessing import Pool
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2] / 'engine'
sys.path.insert(0, str(ENGINE)); sys.path.insert(0, str(ENGINE / 'examples'))
from exnihilo import positional, pulsar, reasoning, semantic_memory as SM  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402
import memory_m1 as M1  # noqa: E402
import memory_m3 as M3  # noqa: E402
import teaching_m2 as M2  # noqa: E402
import rei_best_dev as RB  # noqa: E402

ORDER = {0: 0, 1: 1, 2: 2, 3: 3, 'control': 4}


def stream(a):
    name, tasks, secs, cc, les = a
    base = name.removesuffix('-v2'); v2 = name.endswith('-v2')
    with (positional.installed() if v2 else contextlib.nullcontext()):
        pulsar.profile('accelerated'); g = Lineage(str(ENGINE / 'lineage' / 'rei')).fork(); rows = []
        memory = base.startswith('BEST')
        if memory:
            with M3.ctx(g):
                for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
                for l in les: SM.remember(g, l['program'], l['examples'], 'taught', f"curriculum {l['id']}")
        for t in tasks:
            task = {'cases': t['cases']}; w0 = time.perf_counter()
            try:
                if base.startswith('BEST'):
                    r = reasoning.solve(g, task, secs, plan=RB.PLANS[base]); p = r['program']
                else:
                    p = reasoning.run('decompose-v1', g, task, secs)['program']
            except Exception as e:  # noqa: BLE001  (audit: record, do not crash the stream)
                p = None
            hv = False
            if p is not None:
                with M3.ctx(g):
                    hv = ca2_diag.fits(p, t['hidden'])
                    if memory and base != 'BESTDNM':
                        SM.remember(g, p, task['cases'], 'acquired', f"audit {t['id']}")
            rows.append({'arm': name, 'task': t['id'], 'level': t['level'], 'hidden_ok': hv, 'wall': round(time.perf_counter() - w0, 1)})
        return rows


if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); secs = float(sys.argv[sys.argv.index('--secs') + 1]) if '--secs' in sys.argv else 10.0
    arms = (sys.argv[sys.argv.index('--arms') + 1] if '--arms' in sys.argv else 'BESTD-v2,BESTDNM-v2,DEC-v2').split(',')
    tasks = sorted(d['tasks'], key=lambda t: (ORDER[t['level']], t['id']))
    cc = M1.corpus_cases(); les = M2.lessons()   # built before any language-v2 context, as rei_best_dev.py does
    with Pool(len(arms)) as pool:
        rows = [r for rs in pool.map(stream, [(a, tasks, secs, cc, les) for a in arms]) for r in rs]
    out = {a: {str(L): sum(r['hidden_ok'] for r in rows if r['arm'] == a and r['level'] == L) for L in ORDER} for a in arms}
    Path(sys.argv[2]).write_text(json.dumps({'family': d['family'], 'secs': secs, 'solved': out, 'rows': rows}, indent=1))
    print(json.dumps(out, indent=1))
