"""EH-R: EH1-0's representational headroom re-checked against the CURRENT Genesis (design: docs/EVENT_HORIZON.md, committed
at 296b92a before this runner). Dev: CA2 seeds 1-3 related tasks (120), EH1-0's oracle encodings.

  python examples/eh_recheck.py OUT [--workers 12]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, execute, size, IDENT  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import ca2_diag  # noqa: E402
import eh1_headroom as EH  # noqa: E402

ARMS = ('GEN', 'GEN-REP', 'GEN-3x', 'PLAIN')
ORG = None


def organism(out):
    g = Genesis()
    for c in W.load_archive(): g.admit_witness(c)
    p = Path(out) / 'g_first.json'; g.save(str(p)); return str(p)


def fits_raw(p, cases):
    with W.substrate():
        try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
        except Exception: return False


def job(a):
    arm, task, org = a; pulsar.profile('accelerated'); t0 = time.perf_counter(); prog = None; enc = None
    with W.substrate():
        oe = EH.oracle_encoding(task['reference']); E = oe[0] if oe else None
    if arm == 'PLAIN':
        with W.substrate(): prog, _ = EH.attempt(task, None, [], 10.0)
    else:
        g = Genesis.load(org); secs = 30.0 if arm == 'GEN-3x' else 10.0
        if arm == 'GEN-REP' and E is not None:
            with W.substrate():
                zs = EH.encode(E, [c['input'] for c in task['cases']])
            ok_enc = zs is not None and len({dump(z) for z in zs}) == len({dump(c['input']) for c in task['cases']}) or zs is not None
            if zs is not None:
                cases = [{'input': z, 'output': c['output']} for z, c in zip(zs, task['cases'])]
                m = {}
                consistent = all(m.setdefault(dump(c['input']), dump(c['output'])) == dump(c['output']) for c in cases)
                if consistent:
                    left = max(0.0, 10.0 - (time.perf_counter() - t0))
                    gp = g.reason({'cases': cases}, seconds=left, policy='scheduled', plan='P20-50-30', selector='sel1gi')
                    if gp is not None: prog = EH._replace(gp, IDENT, E) if gp != IDENT else E
            enc = size(E)
        else:
            prog = g.reason({'cases': task['cases']}, seconds=secs, policy='scheduled', plan='P20-50-30', selector='sel1gi')
    valid = prog is not None and fits_raw(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'family': task['family'], 'solved': prog is not None, 'valid': valid,
            'seconds': round(time.perf_counter() - t0, 3), 'has_encoding': E is not None, 'enc_size': enc, 'worker_profile': pulsar.profile()}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); org = organism(out)
    ts = []
    for sd in (1, 2, 3):
        _, _, rel, _ = ca2_diag.generate(sd, 8, 40); ts += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel]
    jobs = [(a, t, org) for a in ARMS for t in ts]; random.Random(5).shuffle(jobs)
    import prop1b_discover as B1
    load0 = B1.machine_load(); t0 = time.perf_counter()
    with Pool(int(opt('--workers', 12))) as p: rows = p.map(job, jobs, chunksize=1)
    by = {}
    for r in rows: by.setdefault(r['task'], {})[r['arm']] = r
    S = {a: {'valid': sum(v[a]['valid'] for v in by.values()), 'mean_seconds': round(sum(v[a]['seconds'] for v in by.values()) / len(by), 3)} for a in ARMS}
    S['GEN-REP_vs_GEN'] = {'gained': sum(v['GEN-REP']['valid'] and not v['GEN']['valid'] for v in by.values()),
                           'lost': sum(v['GEN']['valid'] and not v['GEN-REP']['valid'] for v in by.values())}
    S['tasks'] = len(by); S['with_encoding'] = sum(v['GEN']['has_encoding'] for v in by.values())
    pulsar.profile('accelerated')
    res = {'summary': S, 'eh1_0_reference': {'plain_10s': 26, 'plain_30s': 31, 'macro_task': 80, 'rep_task': 114, 'of': 120},
           'cpu_load_percent_start_end': [load0, B1.machine_load()], 'wall': round(time.perf_counter() - t0, 1),
           'worker_profiles': sorted({r['worker_profile'] for r in rows}), 'stamp': pulsar.stamp(budget={'wall_seconds': 10})}
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res['summary'], indent=1), res['cpu_load_percent_start_end'])


if __name__ == '__main__':
    main(sys.argv)
