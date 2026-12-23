"""WHY-MISSED on the learning arm: experiments/ONE-REI/run.py, its job called unchanged, with a watching learner.

    REI_WHY_FAMILIES=DIR python3 -I experiments/WHY-MISSED/learn.py OUT --io-dir data/dev --arms ON [run.py's options]

The learner below is rei.onerei.Learner plus records (why an entry was not offered, why an answer was not stored); every
decision is the parent's. Diagnosis runs after each family's last solve. REI_WHY_STREAMS=X0,... replaces the family list
(the control's made-up families).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
for p in (ROOT, ROOT / 'experiments' / 'EXT-3', ROOT / 'experiments' / 'ONE-REI', HERE):
    sys.path.insert(0, str(p))
import run as R  # noqa: E402

RUN_JOB = R.job


def watched(onerei, hook, tasks, arm):
    """The Learner subclass: `tasks` is the job's list, in the order run.job solves it."""
    from rei import observe
    todo = iter(tasks)

    class Watched(onerei.Learner):
        def solve(self, task, seconds):
            t = next(todo); self.why = {}
            with observe.recording('DETAILED'), hook.watching(self.rei, t, arm) as it:
                try: return super().solve(task, seconds)
                finally:
                    w = it['w']; keep = {n for n in self.items if self.why.get(n) == 'offered'}
                    if w is not None:
                        w.archived = sorted(set(self.items) - self.rei.closure(keep))
                        w.offer_why = {n: self.why.get(n, 'not eligible') for n in self.items if n not in keep}

        def choose(self, evidence, info=None):
            out = super().choose(evidence, info)
            for g in self.groups(evidence):
                hit = set(g) & set(out)
                for n in g:
                    late = self.items[n]['uses'] == 0 and self.items[n]['offers'] >= onerei.DEMOTE_AFTER
                    self.why[n] = 'offered' if n in hit else 'an equal entry was offered' if hit else 'demoted' if late else 'cut by the cap'
            return out

        def learn(self, task, program):
            n = len(self.level_solutions); super().learn(task, program)
            if len(self.level_solutions) > n:
                hook.items[-1].update(kept=self.level_solutions[-1], stored='this level is not kept whole')

        def _whole_entries(self, programs):
            from exnihilo.cosmos import IDENT, dump, infer
            from rei.solver import ERR, ab_ctx, within_limits
            before = {dump(b) for b in self.rei.library}; out = super()._whole_entries(programs)
            new = {dump(p) for p in out}
            with ab_ctx(), self.rei._named():
                for it in hook.items:
                    if not any(it.get('kept') is p for p in programs): continue
                    p = it['kept']; k = dump(p)
                    if k in new: why = 'stored'
                    elif k in before: why = 'already an entry'
                    elif p == IDENT: why = 'identity'
                    elif not within_limits(p): why = 'over the size limits'
                    else:
                        try: why = 'not list to list' if infer(p, 'list', {}) != 'list' else 'unexplained'
                        except KeyError: why = 'unknown operator'
                        except ERR as e: why = 'unknown operator' if 'unknown operator' in str(e) else 'does not type check'
                    it['stored'] = why
            return out
    return Watched


def job(args):
    fam, arm, tasks, cfg, out = args
    import bench_mode as BM
    real = BM.configure; box = {}

    def configure(backend):
        real(backend)
        from rei import onerei
        import hook as H
        box['hook'] = h = H.Hook(cfg['seconds'], learning=(arm == 'ON'))
        onerei.Learner = watched(onerei, h, tasks, arm)
    BM.configure = configure
    res = RUN_JOB(args)
    if 'error' in res: return res
    h = box['hook']
    from rei.solver import language
    rows = [json.loads(l) for l in (Path(out) / f'rows-{fam}-{arm}.jsonl').read_text(encoding='utf-8').splitlines()]
    if [r['id'] for r in rows] != [it['id'] for it in h.items]: return {'family': fam, 'arm': arm, 'error': 'watched tasks out of step'}
    for r, it in zip(rows, h.items): h.result(r, it)
    with language(): h.finish(Path(out) / f'why-w{fam}-{arm}.jsonl')
    return res


if __name__ == '__main__':
    if os.environ.get('REI_WHY_STREAMS'): R.FAMILIES = tuple(os.environ['REI_WHY_STREAMS'].split(','))
    if '--arms' not in sys.argv: sys.argv += ['--arms', 'ON']
    if not os.environ.get('REI_WHY_OFF'): R.job = job             # REI_WHY_OFF=1: run.py exactly as it is (the identity reference)
    R.main()
