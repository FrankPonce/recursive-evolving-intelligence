"""SHARE-0 / ALG-0 headroom diagnostics (2026-12-03; dev): is there enough repeated or redundant work in backward search
to bring the second-generation cost (~571k operations with SEL1G on the 7 branching-cost losses) back towards the
first-generation cost (~155k), i.e. a ~73 % reduction?

Part A (instrumentation; no engine change): the removal diagnostic's tasks (7 backward losses, the gained task,
controls) with the same deterministic tables (core Enumerator to a complete level 3). Engines: ALL (Backward, every
witness), SEL1G (Selective, guard + failure memo), BASE (first generation). Per run:
  expansions / unique goals          solve() entries vs distinct goal vectors
  repeats                            entries whose goal was already expanded to an equal or greater remaining depth
                                     (complete failures; for SEL1G these are already skipped by its memo)
  repeat_work                        operations spent inside such repeated subtrees (outermost repeat only)
  deeper_revisits                    entries whose goal was expanded before but only to a smaller depth
  scan_ops                           operations inside one-sided pool scans
  paths_per_goal                     distinct witness-operator sequences reaching the same goal (redundant derivations)
Part B (ALG-0, analytical): the list inverse witnesses of both generations applied to position lists [0..n-1]; those
that act as position permutations are composed into all sequences of length <= 3 (the backward depth); sequences
vs distinct resulting permutations, n = 3..8. Bounded: a witness is a permutation only on the lengths checked.

  python examples/share0_headroom.py OUT [--workers 11]
"""
import itertools
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import backward, pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import sel0_selection as S0  # noqa: E402
import sel1_removal as RM  # noqa: E402


def instrumented(cls):
    class I(cls):
        def init_trace(self):
            self.seen = {}; self.stack = []; self.repeats = 0; self.repeat_work = 0; self.deeper = 0; self.expansions = 0
            self.scan_ops = 0; self._in_scan = False; self.paths = {}; self.cur_path = ()

        def tick(self, n=1):
            if self._in_scan: self.scan_ops += n
            super().tick(n)

        def _one_sided(self, gk, pk, Y):
            self._in_scan = True; return super()._one_sided(gk, pk, Y)

        def solve(self, Y, d):
            try: key = dump(Y)
            except Exception: key = None
            self._in_scan = False; self.expansions += 1
            prev = self.seen.get(key)
            outer_repeat = prev is not None and prev >= d and not any(s for s in self.stack)
            if prev is not None and prev < d: self.deeper += 1
            self.stack.append(outer_repeat or (self.stack[-1] if self.stack else False))
            ops0 = self.ops
            try: r = super().solve(Y, d)
            finally:
                self.stack.pop(); self._in_scan = False
            if outer_repeat: self.repeats += 1; self.repeat_work += self.ops - ops0
            if key is not None: self.seen[key] = max(d, self.seen.get(key, -1))
            return r
    return I


class PathTrack:
    """Counts distinct witness-operator sequences that reach each goal (wraps inverse/decompose recursion)."""


def run(tab, nums, lists, ys, ws, sel, ops):
    cls = instrumented(backward.Selective if sel else backward.Backward)
    E = cls(tab, nums, lists, ws, ops=ops, progressive=False) if sel else cls(tab, nums, lists, ws, ops=ops)
    E.init_trace(); t0 = time.perf_counter()
    (cand, path), how = E.run(ys, 3)
    return cand, {'end': how, 'ops': E.ops, 'expansions': E.expansions, 'unique_goals': len(E.seen), 'repeats': E.repeats,
                  'repeat_work': E.repeat_work, 'deeper_revisits': E.deeper, 'scan_ops': E.scan_ops,
                  'repeat_work_share': round(E.repeat_work / max(1, E.ops), 3), 'scan_share': round(E.scan_ops / max(1, E.ops), 3),
                  'wall': round(time.perf_counter() - t0, 3)}


def job(a):
    tid, cat, task = a; pulsar.profile('accelerated')
    first, second, groups = RM.witness_sets()
    with installed(B1.NEW_OPS), W.substrate():
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(60.0, max_level=3)
        tab, nums, lists = backward.build_table(e); rows = []
        for arm, ws, sel in (('BASE', first, False), ('ALL', first + second, False), ('SEL1G', first + second, True)):
            cand, st = run(tab, nums, lists, ys, ws, sel, 1_000_000)
            vis = cand is not None and ca2_diag.fits(cand, task['cases'])
            rows.append(dict(st, task=tid, category=cat, arm=arm, valid=vis and ca2_diag.fits(cand, task['hidden'])))
        return rows


def alg0():
    first, second, _ = RM.witness_sets(); out = {}
    with installed(B1.NEW_OPS), W.substrate():
        inv = [w for w in first + second if w['form'] == 'inverse' and w['out'] == 'list' and w['ins'][0] == 'list']
        for n in range(3, 9):
            base = list(range(n)); perms = {}
            for w in inv:
                try: y = w['program'](base)
                except Exception: continue
                if isinstance(y, list) and sorted(y) == base: perms[w['op']] = tuple(y)
            seqs = 0; distinct = {tuple(base)}; per_depth = []
            for k in (1, 2, 3):
                d = set()
                for s in itertools.product(list(perms.values()), repeat=k):
                    v = tuple(base)
                    for p in s: v = tuple(v[i] for i in p)
                    d.add(v); seqs += 1
                distinct |= d; per_depth.append({'depth': k, 'sequences': len(perms) ** k, 'distinct_results': len(d)})
            out[n] = {'permutation_witnesses': sorted(perms), 'sequences_up_to_3': seqs, 'distinct_permutations_up_to_3': len(distinct),
                      'per_depth': per_depth, 'redundancy_ratio': round(seqs / max(1, len(distinct)), 2)}
    return out


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True)
    sel, how = RM.select_tasks(); ts = {t['id']: t for t in S0.tasks_ca2((5, 6))}
    jobs = [(t, c, ts[t]) for t, c in sorted(sel.items()) if c != 'control-both' or t < 's5:unr3']
    with Pool(int(opt('--workers', 11)), initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job, jobs, chunksize=1) for r in rr]
    A = alg0()
    agg = {}
    for cat in ('lost', 'gained', 'control-both', 'control-neither'):
        for arm in ('BASE', 'ALL', 'SEL1G'):
            R = [r for r in rows if r['arm'] == arm and r['category'] == cat and (cat != 'lost' or how.get(r['task']) == 'backward')]
            if not R: continue
            tot = lambda k: sum(r[k] for r in R)
            agg[f'{cat}/{arm}'] = {'n': len(R), 'valid': tot('valid'), 'mean_ops': round(tot('ops') / len(R)), 'expansions': tot('expansions'),
                                  'unique_goals': tot('unique_goals'), 'repeats': tot('repeats'), 'deeper_revisits': tot('deeper_revisits'),
                                  'repeat_work_share': round(tot('repeat_work') / max(1, tot('ops')), 3), 'scan_share': round(tot('scan_ops') / max(1, tot('ops')), 3)}
    pulsar.profile('accelerated')
    res = {'aggregate': agg, 'alg0': A, 'stamp': pulsar.stamp(budget={'backward_ops': 1000000})}
    (out / 'headroom.json').write_text(json.dumps({'rows': rows, **res}, indent=1), encoding='utf-8')
    print(json.dumps(agg, indent=1)); print(json.dumps({n: {k: v for k, v in a.items() if k != 'per_depth'} for n, a in A.items()}, indent=1))


if __name__ == '__main__':
    main(sys.argv)
