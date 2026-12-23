"""WHY-MISSED harness side: one record per watched solve, diagnosed after the process's LAST solve (diagnosing searches).

Used by experiments/EXT-3/bench_mode.py when REI_WHY_FAMILIES names the staged family files, and by learn.py (the
learning arm). why-w<N>.jsonl, one line per task: id, level, cause, reason, step numbers and flags. No values, programs,
names or cases. Environment: REI_WHY_FAMILIES (folder), REI_WHY_WITNESSES (optional file), REI_WHY_SPLIT, REI_WHY_CANDS (tests).
"""
import contextlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import steps as S  # noqa: E402


class Hook:
    def __init__(self, seconds, learning=False):
        self.fams = S.families(os.environ['REI_WHY_FAMILIES'])
        self.wit = S.load_witnesses(os.environ.get('REI_WHY_WITNESSES'))
        self.seconds = seconds; self.cands = int(os.environ.get('REI_WHY_CANDS', '0')) or None; self.items = []
        self.learning = learning            # solves share one learner, in order: earlier answers and storing are recorded

    @contextlib.contextmanager
    def watching(self, rei, task, arm):
        from rei import whymissed as WM
        fk, rec = S.O.resolve(self.fams, task['id'])
        it = {'id': task['id'], 'arm': arm, 'level': task.get('level'), 'rei': rei, 'w': None,
              'own': [S.cid(fk, c) for c in S.O.task_concepts(self.fams[fk], rec)] if rec else []}
        self.items.append(it)
        try: st = S.for_task(self.fams, task, self.wit); it['cids'] = [s.get('cid') for s in st]
        except S.NoSteps as e: it['why_not'] = str(e); st = None
        w = contextlib.nullcontext()
        if st is not None:
            try: w = WM.watching(rei, task, st)
            except Exception: it['why_not'] = 'steps not usable'  # noqa: BLE001
        with w as it['w']: yield it

    def result(self, row, it=None):
        from rei.solver import calls
        it = it or self.items[-1]; it['found'] = bool(row.get('found'))
        it['right'] = it['found'] and row.get('hidden_kernel') is not False and bool(row.get('fit'))
        if it['w'] is None: return
        if row.get('program'): it['w'].calls = set(calls(json.loads(row['program'])))
        elif not it['found']: it['w'].calls = set()

    def _earlier(self, i, c):
        """(right, wrong): a right / a wrong answer earlier in this learner's life on a task needing only concept c"""
        e = [x for x in self.items[:i] if x['own'] == [c] and x['found']]
        return any(x['right'] for x in e), any(not x['right'] for x in e)

    def finish(self, path):
        """inside solver.language(), after the recording has closed. REI_WHY_SPLIT=N (Linux): N forked processes share the
        diagnosis (the learning run has only one process per family); a failed part raises"""
        n = int(os.environ.get('REI_WHY_SPLIT', '1')); path = Path(path)
        if n <= 1 or not hasattr(os, 'fork'): return self._write(path, 0, 1)
        kids = []
        for k in range(n):
            pid = os.fork()
            if not pid:
                try: self._write(path.with_name(f'{path.stem}-{k}.jsonl'), k, n); os._exit(0)
                except BaseException: os._exit(1)  # noqa: BLE001
            kids.append(pid)
        if any([os.waitpid(p, 0)[1] for p in kids]): raise RuntimeError('a part of the diagnosis failed')

    def _write(self, path, k, n):
        from rei import whymissed as WM
        with open(path, 'a', encoding='utf-8') as f:
            for i, it in enumerate(self.items):
                if i % n != k: continue
                r = {'id': it['id'], 'arm': it['arm'], 'level': it['level'], 'solved': it['right']}
                if self.learning:
                    r['single_concept'] = len(it['own']) == 1; r['stored'] = it.get('stored') if it['found'] else None
                if it['w'] is None:
                    if not it['right']:
                        r.update({'cause': 'f', 'reason': 'a wrong program was returned', 'inner_reason': it.get('why_not')} if it['found'] else
                                 {'cause': '?', 'reason': 'no steps: ' + it.get('why_not', 'not watched')})
                else:
                    try:
                        r.update(WM.diagnose(it['rei'], it['w'], it['found'], it['found'] and not it['right'], self.cands, self.seconds,
                                             ask=not it['right']))
                        for s, c in zip(r['steps'], it['cids']):
                            s['cid'] = c
                            if self.learning and c: s['right_before'], s['wrong_before'] = self._earlier(i, c)
                    except Exception as e:  # noqa: BLE001
                        r.update(cause='?', reason='tool error', error=type(e).__name__)
                f.write(json.dumps(r) + '\n'); f.flush()
