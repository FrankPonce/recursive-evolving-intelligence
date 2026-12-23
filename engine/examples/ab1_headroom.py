"""AB1-0 — deductive-pruning headroom (EVENT HORIZON oracle diagnostic; 2026-12-01).

Question (Astra): how much enumeration could SOUND pruning remove? A sound rule may only discard a candidate if no
complete program within the remaining budget that contains it solves the task. A subtree whose output looks nothing
like the answer can still be a necessary part of a solution, so the oracle here is derived from real solutions, never
from output shape:

  1. Plain enumeration (observational equivalence on the visible inputs) runs until the first level L* that contains a
     solution, then FINISHES that level and collects every candidate at L* that reproduces the visible outputs.
  2. Kept behaviours = the behaviours (output vectors on the visible inputs) of every subtree of every solution found
     ("keep-all", the most conservative sound oracle), or of the first solution only ("keep-one", the ideal minimal one).
  3. Re-run the same enumerator, discarding every candidate below L* whose behaviour is not kept. This is exactly the
     search an ideal behaviour-level pruning rule would perform. Report candidates generated and seconds to the first
     solution, and check the solution on hidden cases (soundness check: it must still be found and stay valid).

Headroom = plain / pruned (candidates and seconds). Upper bound for ANY behaviour-level pruning (invariants, witness
functions, inverse semantics); it is not a pruning rule. Tasks: CA2 related + unrelated (development data).

  python examples/ab1_headroom.py run OUT.json [--seeds 1,2,3] [--budget 60] [--workers 18]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import search  # noqa: E402
from exnihilo.cosmos import dump, digest, outputs, size, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import ERR  # noqa: E402
import ca2_diag  # noqa: E402


class Stop(Exception):
    pass


class Collect(search.Enumerator):
    """mode 'collect': record every candidate reproducing the target; stop after finishing the first level that has one.
    mode 'pruned': discard candidates below `final` whose behaviour is not in `kept`; stop at the first solution."""
    def setup(self, ys, mode, kept=None, final=None):
        self.ysig = digest(ys); self.mode = mode; self.kept = kept; self.final = final; self.sols = []; self.first = None
        self.gen = 0; self.t0 = time.perf_counter(); self.t_first = None; self.gen_first = None; self.sol_level = None

    def _try(self, r, q, lvl):
        if self.sol_level is not None and lvl > self.sol_level: raise Stop()
        if self.gen == 0: self.t0 = time.perf_counter()  # start the clock after the (shared, per-process) pool build
        self.gen += 1
        try: out = outputs(q, self.worlds[r]['train'])
        except ERR: out = None
        hit = out is not None and digest(out) == self.ysig
        if self.mode == 'pruned' and not hit and lvl < self.final and (out is None or dump(out) not in self.kept): return
        if hit:
            if self.first is None: self.first = q; self.t_first = time.perf_counter() - self.t0; self.gen_first = self.gen; self.sol_level = lvl
            self.sols.append(q)
            if self.mode == 'pruned': raise Stop()
        super()._try(r, q, lvl)


def _subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list): yield from _subtrees(c)


def run_task(task, budget):
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    with installed(A3), higher_installed(HIGHER_OPS):
        uniq = {}
        for x, y in zip(xs, ys): uniq.setdefault(dump(x), (x, y))
        xs = [v[0] for v in uniq.values()]; ys = [v[1] for v in uniq.values()]
        e = Collect({'t': {'train': xs, 'probe': xs}}); e.setup(ys, 'collect')
        try: e.run(budget)
        except Stop: pass
        if e.first is None: return {'task': task['id'], 'solved': False}
        L = e.sol_level; plain = {'gen_first': e.gen_first, 't_first': round(e.t_first, 4), 'solutions_at_L': len(e.sols)}
        res = {'task': task['id'], 'solved': True, 'level': L, 'plain': plain, 'ref_size': size(task['reference'])}
        for name, sols in (('keep-all', e.sols), ('keep-one', e.sols[:1])):
            kept = set()
            for s in sols:
                for q in _subtrees(s):
                    try: kept.add(dump(outputs(q, xs)))
                    except ERR: pass
            p = Collect({'t': {'train': xs, 'probe': xs}}); p.setup(ys, 'pruned', kept, L)
            try: p.run(budget)
            except Stop: pass
            res[name] = {'kept_behaviours': len(kept), 'gen_first': p.gen_first, 't_first': None if p.t_first is None else round(p.t_first, 4),
                         'found': p.first is not None, 'valid': p.first is not None and ca2_diag.fits(p.first, task['hidden'])}
        res['plain']['valid'] = ca2_diag.fits(e.first, task['hidden'])
    return res


def job(a): return run_task(*a)


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seeds = [int(s) for s in opt('--seeds', '1,2,3').split(',')]; B = float(opt('--budget', 60)); W = int(opt('--workers', 18))
    jobs = []
    for sd in seeds:
        _, _, related, unrelated = ca2_diag.generate(sd, 8, 40)
        jobs += [(dict(t, id=f's{sd}:{t["id"]}'), B) for t in related + unrelated]
    random.Random(3).shuffle(jobs); t0 = time.perf_counter()
    with Pool(W) as p: rows = p.map(job, jobs, chunksize=1)
    S = [r for r in rows if r['solved']]
    def ratio(key, k): return sorted(r['plain'][key] / max(r[k][key], 1e-4) for r in S if r[k]['found'])
    def med(v): return v[len(v) // 2] if v else None
    summ = {'tasks': len(rows), 'solved_plain': len(S), 'budget': B, 'wall': round(time.perf_counter() - t0, 1)}
    for k in ('keep-all', 'keep-one'):
        rc = ratio('gen_first', k); rt = ratio('t_first', k)
        summ[k] = {'found': sum(r[k]['found'] for r in S), 'valid': sum(r[k]['valid'] for r in S),
                   'candidates_ratio_median': round(med(rc), 1), 'candidates_ratio_q10_q90': [round(rc[len(rc) // 10], 1), round(rc[9 * len(rc) // 10], 1)],
                   'seconds_ratio_median': round(med(rt), 1), 'total_plain_seconds': round(sum(r['plain']['t_first'] for r in S), 1),
                   'total_pruned_seconds': round(sum(r[k]['t_first'] or 0 for r in S), 1)}
    by_level = {}
    for r in S: by_level.setdefault(r['level'], []).append(r['plain']['gen_first'] / max(r['keep-all']['gen_first'] or 1, 1))
    summ['keep-all_candidates_ratio_by_level'] = {L: round(sorted(v)[len(v) // 2], 1) for L, v in sorted(by_level.items())}
    res = {'status': 'development (AB1-0 oracle diagnostic, CA2 generated families)', 'summary': summ, 'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(summ, indent=1))


if __name__ == '__main__':
    main(sys.argv)
