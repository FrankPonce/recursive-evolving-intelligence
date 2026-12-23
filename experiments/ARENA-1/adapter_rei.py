"""ARENA-1 adapter for REI: the integrated single-shot profile, unchanged. No outside code is imported here.

Strings, and calls with several arguments that contain a string, are declared with rei/seqtypes.py (the profile's string
layer is type-directed). Integer tasks with several arguments are passed as plain packed lists (rei/packing.py args-v1),
as in EXT-3; --int-types declares them instead. The process is warmed and a fresh REI with its memory loaded is made in
`reset`, outside the clock, just as the outside systems load their model outside the clock. A fresh REI per task means no
task can influence another (exam() per task, and no work carried in META-1's bank).
"""
import argparse
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1])); sys.path.insert(0, str(HERE))
import wire  # noqa: E402

os.environ['REI_PORTFOLIO'] = '0'      # one process, one core: REI's default would spread a solve over every free core


class REI:
    def __init__(self, int_types=False, backend='native3'):
        from rei import engine  # noqa: F401
        from rei import solver
        from rei import backend as B
        B.apply(backend)
        self.solver, self.int_types, self.backend = solver, int_types, backend
        solver.warm_process(1.0)
        self.lang = None; self.last = None; self.reset()

    def hello(self):
        from rei import defaults, limits, work
        return {'system': 'REI', 'profile': 'single-shot', 'backend': self.backend, 'limits': limits.active(),
                'accounting': work.ACCOUNTING_VERSION, 'legacy': defaults.LEGACY, 'extras': list(defaults.SS_EXTRAS),
                'portfolio': os.environ['REI_PORTFOLIO'], 'python': sys.version.split()[0], 'ops': ['reset', 'solve', 'apply', 'check', 'resources']}

    def reset(self):
        if self.lang is not None:
            self.lang.close(); self.lang = None           # a Rei must be built outside language()
        self.rei = self.solver.Rei(mode='single-shot'); self.rei._load_memory()
        self.lang = self.solver.language(); self.last = None
        return {'ok': True}

    def _task(self, inputs, outputs):
        from rei import seqtypes as ST
        n = len(inputs[0])
        raw = [{'input': a[0] if n == 1 else list(a), 'output': o} for a, o in zip(inputs, outputs)]
        if any(ST.has_str(c['input']) or ST.has_str(c['output']) for c in raw) or (self.int_types and n > 1):
            ti, to = ST.infer_types(raw, n)
            return ST.declare(raw, ti, to), (ti, to)
        return {'cases': raw}, None

    def solve(self, inputs, outputs, limit, max_values=None):
        self.last = None
        try:
            task, types = self._task(inputs, outputs)
        except Exception as e:  # noqa: BLE001  (a type or size REI cannot hold)
            return {'found': False, 'solve_s': 0.0, 'unrepresentable': type(e).__name__}
        t0 = time.perf_counter()
        with self.rei.exam():
            r = self.rei.solve(task, limit)
        s = time.perf_counter() - t0
        out = {'found': r.get('program') is not None, 'solve_s': round(s, 4), 'info': {'via': r.get('via')}}
        if out['found']:
            import json
            out['program'] = json.dumps(r['program']); self.last = (r, types)
        return out

    def check(self, inputs, outputs):
        from rei import seqtypes as ST
        r, types = self.last
        n = len(inputs[0])
        try:
            cases = [{'input': a[0] if n == 1 else list(a), 'output': o} for a, o in zip(inputs, outputs)]
            if types: cases = ST.declare(cases, *types)['cases']
        except ValueError:
            return {'ok': False}
        return {'ok': bool(r['ok'](cases))}

    def apply(self, inputs):
        """run the program as compiled standalone Python (rei/to_python.py) on the raw arguments"""
        from rei import to_python as TP
        r, types = self.last
        code = TP.compile_result(self.rei, r); entry = 'rei_program'
        if types:
            code += '\n\n' + TP.boundary_wrapper(*types); entry = 'rei_entry'
        ns = {'__name__': 'candidate'}
        exec(compile(code, 'rei_program.py', 'exec'), ns)  # REI's own compiled output, not outside code
        fn = ns[entry]; out = []
        for a in inputs:
            try:
                out.append({'v': fn(*a) if types else fn(a[0] if len(a) == 1 else list(a))})
            except Exception as e:  # noqa: BLE001
                out.append({'e': type(e).__name__})
        return {'outputs': out}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--int-types', action='store_true'); ap.add_argument('--backend', default='native3')
    a = ap.parse_args()
    wire.serve(REI(a.int_types, a.backend))
