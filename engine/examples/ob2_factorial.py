"""OB2 x PULSAR factorial (protocol frozen before the run: docs/OB2_FACTORIAL_PROTOCOL.md).

  python examples/ob2_factorial.py mine OUT_DIR                 mine certified laws once -> OUT_DIR/laws.json
  python examples/ob2_factorial.py run OUT_DIR [--seconds 10] [--workers 18] [--families 44-53]
  python examples/ob2_factorial.py summary OUT_DIR
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import ob2_laws as L  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

ARMS = {'A': ('reference', False, False), 'A2': ('reference', False, False), 'B': ('accelerated', True, False),
        'C': ('reference', False, True), 'D': ('accelerated', True, True)}
_LAWS = {}


def laws(out_dir):
    if 'm' not in _LAWS:
        d = json.loads((Path(out_dir) / 'laws.json').read_text(encoding='utf-8')); _LAWS['m'] = L.matcher([(l, r) for l, r in d['certified']])
    return _LAWS['m']


def tasks(families):
    out = []
    for sd in families:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 12)
        out += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    return out


def job(a):
    arm, task, seconds, out_dir = a
    prof, fast, use_laws = ARMS[arm]; pulsar.profile(prof)
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, ys = [], []
        seen = set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(fast, xs, ys)
        e.aim(ys, 'hard' if use_laws else 'plain', pre=laws(out_dir) if use_laws else None)
        res = e.go(seconds=seconds)
        prog = res['found']; valid = prog is not None and ca2_diag.fits(prog, task['hidden'])
        st = pulsar.stamp(budget={'wall_seconds': seconds})
    return {'arm': arm, 'task': task['id'], 'family': task['family'], 'solved': prog is not None, 'valid': valid,
            'levels_done': res['levels_done'], 'executed': res['executed'], 'skipped': res['pre_deferred'],
            'law_seconds': round(res['pred_seconds'], 3), 'behaviours': res['kept_behaviours'], 'wall': round(res['wall'], 3),
            'cpu': round(res['cpu'], 3), 'stamp': st}


def mine(out_dir):
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True)
    with installed(A3), higher_installed(HIGHER_OPS):
        c0 = time.process_time(); M = L.mine(3); cpu = time.process_time() - c0
    (d / 'laws.json').write_text(json.dumps({'certified': M['certified'], 'mine_cpu': round(cpu, 1), 'n_certified': len(M['certified']),
                                             'n_empirical': len(M['empirical'])}), encoding='utf-8')
    print('laws', len(M['certified']), 'cpu', round(cpu, 1))


def run(out_dir, families, seconds, workers):
    ts = tasks(families); jobs = [(a, t, seconds, out_dir) for a in ARMS for t in ts]; random.Random(44).shuffle(jobs)
    out = Path(out_dir) / 'rows.jsonl'; done = set()
    if out.exists(): done = {(r['arm'], r['task']) for r in map(json.loads, out.read_text(encoding='utf-8').splitlines())}
    todo = [j for j in jobs if (j[0], j[1]['id']) not in done]; t0 = time.perf_counter(); n = 0
    print(json.dumps({'jobs': len(jobs), 'todo': len(todo)}), flush=True)
    with open(out, 'a', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(job, todo, chunksize=1):
            fh.write(json.dumps(r) + '\n'); fh.flush(); n += 1
            if n % max(1, len(todo) // 10) == 0: print(f'[{n}/{len(todo)}] {time.perf_counter() - t0:.0f}s', flush=True)


def boot(d):
    rng = random.Random(0); ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(10000))
    return [round(ms[250], 2), round(ms[9750], 2)]


def summary(out_dir):
    rows = [json.loads(l) for l in (Path(out_dir) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    fams = sorted({r['family'] for r in rows}); S = {}
    for a in ARMS:
        R = [r for r in rows if r['arm'] == a]; U = [r for r in R if not r['solved']]
        S[a] = {'tasks': len(R), 'valid': sum(r['valid'] for r in R), 'visible_only': sum(r['solved'] and not r['valid'] for r in R),
                'per_family': [sum(r['valid'] for r in R if r['family'] == f) for f in fams],
                'mean_level_unsolved': round(sum(r['levels_done'] for r in U) / max(1, len(U)), 2),
                'executed': sum(r['executed'] for r in R), 'skipped': sum(r['skipped'] for r in R),
                'law_seconds': round(sum(r['law_seconds'] for r in R), 1), 'behaviours_unsolved': round(sum(r['behaviours'] for r in U) / max(1, len(U))),
                'cpu': round(sum(r['cpu'] for r in R), 1)}
    pf = {a: S[a]['per_family'] for a in ARMS}
    diff = lambda x, y: [p - q for p, q in zip(pf[x], pf[y])]
    P = {}
    for name, d in (('A2-A noise', diff('A2', 'A')), ('B-A pulsar', diff('B', 'A')), ('C-A laws', diff('C', 'A')),
                    ('D-B laws given pulsar', diff('D', 'B')), ('D-A both', diff('D', 'A')),
                    ('interaction (D-B)-(C-A)', [x - y for x, y in zip(diff('D', 'B'), diff('C', 'A'))])):
        P[name] = {'mean_per_family': round(sum(d) / len(d), 2), 'ci95': boot(d), 'better': sum(v > 0 for v in d), 'worse': sum(v < 0 for v in d)}
    laws_meta = json.loads((Path(out_dir) / 'laws.json').read_text(encoding='utf-8'))
    res = {'summary': S, 'paired': P, 'laws_mine_cpu': laws_meta['mine_cpu'], 'n_certified_laws': laws_meta['n_certified'], 'families': fams}
    (Path(out_dir) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[1] == 'mine': return mine(argv[2])
    if argv[1] == 'summary': return summary(argv[2])
    a, b = (int(x) for x in opt('--families', '44-53').split('-'))
    run(argv[2], list(range(a, b + 1)), float(opt('--seconds', 10)), int(opt('--workers', 18)))


if __name__ == '__main__':
    main(sys.argv)
