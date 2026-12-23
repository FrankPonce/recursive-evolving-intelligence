"""PROP-0 — does deductive (backward) reasoning change what Genesis can reach? (VOID/OUROBOROS; 2026-12-02; dev)

Astra: before Cosmos mines witness functions (PROP-1), establish that CORRECT witnesses, used by a different search
architecture, change what is reachable at a fixed time. Hand-written exact witnesses only; every final candidate is
executed on the visible cases and then checked on hidden cases, so a wrong witness can cost time but never validity.

Bidirectional search (meet in the middle, FlashMeta-style witnesses over a forward table):
  forward   PULSAR-accelerated bottom-up enumeration with OE (pulsar_ob1.FastGuided, plain) for a share of the budget;
            its cache gives, for every admitted program, the raw value on each input -> table: behaviour -> program
  backward  from the target output vector Y:
              lookup Y in the table
              deterministic decompositions (recursive, depth <= 3): reverse (X = reverse(y)), d_cons (head, tail),
              d_snoc (init, last), pair (first, second)
              one-sided witnesses with a table scan (lookup of the other side): add (B = Y - A), subtract
              (B = A - Y), d_mul (B = Y / A, exact), concat (A a prefix of Y, B the rest)
            every assembled program is executed and must reproduce the visible outputs
Arms (fixed 10 s per task, development families CA2 seeds 1-3 = 240 tasks; families 34-53 stay spent):
  B      accelerated forward only (the PULSAR baseline)
  D      accelerated forward + OB2 certified laws (pre-execution skip)
  W50    forward 50 % of the budget, then backward
  W20    forward 20 %, then backward (closer to top-down deduction)
  Oracle reference: AB1-0's behaviour-level ceiling (~60x fewer candidates on solved tasks), not re-run here.
Measured: valid hidden-case solves, visible-only fits, time to solution, solution size vs forward depth reached,
forward table size, backward goals and scans, seconds per phase.

  python examples/prop0_bidir.py run OUT_DIR [--seconds 10] [--workers 18] [--seeds 1,2,3]
  python examples/prop0_bidir.py summary OUT_DIR
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump, size  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import ob2_laws as L  # noqa: E402
import pulsar_ob1 as PO  # noqa: E402

ARMS = {'B': (1.0, False), 'D': (1.0, True), 'W50': (0.5, False), 'W20': (0.2, False)}
# follow-up arm added AFTER the first run (labelled run 2): forward 20 %, backward, then forward resumes for the rest
ARMS_FOLLOWUP = {'B': (1.0, False), 'W20R': (0.2, False)}
LAWS_FILE = ROOT / 'results' / 'ob2-factorial-2026-12-02' / 'laws.json'
_M = {}


def law_matcher():
    if 'm' not in _M: _M['m'] = L.matcher([(l, r) for l, r in json.loads(LAWS_FILE.read_text(encoding='utf-8'))['certified']])
    return _M['m']


def is_num(v): return type(v) is int or type(v) is float


def build_table(e):
    """behaviour (dump of per-input raw values) -> smallest program, from the FastGuided cache."""
    tab = {}; nums = []; lists = []
    for ent in e._vc['t'].values():
        q, vals = ent[0], ent[1]
        if any(v is pulsar.ERRV for v in vals): continue
        try: k = dump(vals)
        except Exception: continue
        if k not in tab or size(q) < size(tab[k]):
            tab[k] = q
    for k, q in tab.items():
        v = json.loads(k)
        if all(is_num(x) for x in v): nums.append((v, q))
        elif all(isinstance(x, list) for x in v): lists.append((v, q))
    return tab, nums, lists


class Backward:
    def __init__(self, tab, nums, lists, deadline):
        self.tab, self.nums, self.lists, self.deadline = tab, nums, lists, deadline; self.goals = 0; self.scans = 0

    def look(self, Y):
        try: return self.tab.get(dump(Y))
        except Exception: return None

    def solve(self, Y, d):
        self.goals += 1
        if time.perf_counter() > self.deadline: return None
        hit = self.look(Y)
        if hit is not None: return hit
        if d == 0: return None
        if all(isinstance(y, list) for y in Y):
            for op, sub in (('reverse', [y[::-1] for y in Y]),):
                s = self.solve(sub, d - 1)
                if s is not None: yield_ = [op, s]; return yield_
            if all(len(y) > 0 for y in Y):
                h = self.solve([y[0] for y in Y], d - 1)
                if h is not None:
                    t = self.solve([y[1:] for y in Y], d - 1)
                    if t is not None: return ['d_cons', h, t]
                t = self.solve([y[:-1] for y in Y], d - 1)
                if t is not None:
                    h = self.solve([y[-1] for y in Y], d - 1)
                    if h is not None: return ['d_snoc', t, h]
            if all(len(y) == 2 for y in Y):
                a = self.solve([y[0] for y in Y], d - 1)
                if a is not None:
                    b = self.solve([y[1] for y in Y], d - 1)
                    if b is not None: return ['pair', a, b]
            self.scans += 1
            for A, qa in self.lists:  # concat: A must be a prefix of every y
                if time.perf_counter() > self.deadline: return None
                if all(len(a) <= len(y) and y[:len(a)] == a for a, y in zip(A, Y)):
                    qb = self.look([y[len(a):] for a, y in zip(A, Y)])
                    if qb is not None: return ['concat', qa, qb]
        elif all(is_num(y) for y in Y):
            self.scans += 1
            for A, qa in self.nums:
                if time.perf_counter() > self.deadline: return None
                qb = self.look([y - a for a, y in zip(A, Y)])
                if qb is not None: return ['add', qa, qb]
                qb = self.look([a - y for a, y in zip(A, Y)])
                if qb is not None: return ['subtract', qa, qb]
                if all(type(a) is int and a != 0 and type(y) is int and y % a == 0 for a, y in zip(A, Y)):
                    qb = self.look([y // a for a, y in zip(A, Y)])
                    if qb is not None: return ['d_mul', qa, qb]
        return None


def job(a):
    arm, task, seconds = a
    share, use_laws = {**ARMS, **ARMS_FOLLOWUP}[arm]; pulsar.profile('accelerated')
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = PO.make_engine(True, xs, ys); e.aim(ys, 'hard' if use_laws else 'plain', pre=law_matcher() if use_laws else None)
        t0 = time.perf_counter(); res = e.go(seconds=seconds * share); t_fwd = time.perf_counter() - t0
        prog = res['found']; how = 'forward' if prog is not None else None; bw = {}
        if prog is None and share < 1.0:
            t1 = time.perf_counter(); tab, nums, lists = build_table(e); t_tab = time.perf_counter() - t1
            B = Backward(tab, nums, lists, t0 + seconds); cand = B.solve(ys, 3)
            if cand is not None and ca2_diag.fits(cand, task['cases']): prog = cand; how = 'backward'
            bw = {'table': len(tab), 'nums': len(nums), 'lists': len(lists), 'goals': B.goals, 'scans': B.scans,
                  'table_seconds': round(t_tab, 3), 'backward_seconds': round(time.perf_counter() - t1 - t_tab, 3)}
            if prog is None and arm == 'W20R' and time.perf_counter() - t0 < seconds:
                # resume forward search with the remaining budget (re-generation of earlier levels is charged)
                res2 = e.go(seconds=seconds - (time.perf_counter() - t0))
                if res2['found'] is not None: prog = res2['found']; how = 'forward-resumed'
                res = dict(res, levels_done=max(res['levels_done'], res2['levels_done']), executed=res['executed'] + res2['executed'])
        t_sol = time.perf_counter() - t0
        valid = prog is not None and ca2_diag.fits(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'family': task['family'], 'solved': prog is not None, 'valid': valid, 'how': how,
            'size': size(prog) if prog is not None else None, 'levels_done': res['levels_done'], 'executed': res['executed'],
            'forward_seconds': round(t_fwd, 3), 'time_to_solution': round(t_sol, 3) if prog is not None else None,
            'program': prog if how == 'backward' else None, **bw, 'stamp': pulsar.stamp(budget={'wall_seconds': seconds, 'forward_share': share})}


def run(out_dir, seeds, seconds, workers, arms=None):
    d = Path(out_dir); d.mkdir(parents=True, exist_ok=True); out = d / 'rows.jsonl'
    ts = []
    for sd in seeds:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 40); ts += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    jobs = [(a, t, seconds) for a in (arms or ARMS) for t in ts]; random.Random(7).shuffle(jobs)
    done = {(r['arm'], r['task']) for r in map(json.loads, out.read_text(encoding='utf-8').splitlines())} if out.exists() else set()
    todo = [j for j in jobs if (j[0], j[1]['id']) not in done]; t0 = time.perf_counter(); n = 0
    print(json.dumps({'jobs': len(jobs), 'todo': len(todo)}), flush=True)
    with open(out, 'a', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(job, todo, chunksize=1):
            fh.write(json.dumps(r) + '\n'); fh.flush(); n += 1
            if n % max(1, len(todo) // 10) == 0: print(f'[{n}/{len(todo)}] {time.perf_counter() - t0:.0f}s', flush=True)


def summary(out_dir):
    rows = [json.loads(l) for l in (Path(out_dir) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    fams = sorted({r['family'] for r in rows}); S = {}
    for a in sorted({r['arm'] for r in rows}):
        R = [r for r in rows if r['arm'] == a]; sol = [r for r in R if r['solved']]
        S[a] = {'tasks': len(R), 'valid': sum(r['valid'] for r in R), 'visible_only': sum(r['solved'] and not r['valid'] for r in R),
                'by_backward': sum(r['how'] == 'backward' for r in R), 'valid_by_backward': sum(r['how'] == 'backward' and r['valid'] for r in R),
                'per_family': [sum(r['valid'] for r in R if r['family'] == f) for f in fams],
                'mean_time_to_solution': round(sum(r['time_to_solution'] for r in sol) / max(1, len(sol)), 2),
                'backward_sizes_beyond_forward_depth': sum(1 for r in R if r['how'] == 'backward' and r['size'] is not None and r['size'] > r['levels_done'] + 1),
                'mean_table': round(sum(r.get('table', 0) for r in R) / max(1, sum('table' in r for r in R))),
                'mean_levels_forward': round(sum(r['levels_done'] for r in R) / len(R), 2)}
    pair = {}
    for r in rows: pair.setdefault(r['task'], {})[r['arm']] = r
    P = {}
    for x in [a for a in S if a != 'B']:
        d = [p - q for p, q in zip(S[x]['per_family'], S['B']['per_family'])]
        both = [v for v in pair.values() if x in v and 'B' in v]
        P[f'{x}-B'] = {'per_family': d, 'gained': sum(v[x]['valid'] and not v['B']['valid'] for v in both),
                       'lost': sum(v['B']['valid'] and not v[x]['valid'] for v in both)}
    examples = [r['program'] for r in rows if r['how'] == 'backward' and r['valid']][:12]
    res = {'summary': S, 'paired_vs_B': P, 'families': fams, 'valid_backward_examples': examples}
    (Path(out_dir) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[1] == 'summary': return summary(argv[2])
    run(argv[2], [int(s) for s in opt('--seeds', '1,2,3').split(',')], float(opt('--seconds', 10)), int(opt('--workers', 18)),
        ARMS_FOLLOWUP if '--followup' in argv else None)


if __name__ == '__main__':
    main(sys.argv)
