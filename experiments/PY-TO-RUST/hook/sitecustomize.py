"""PY-TO-RUST profiler, loaded by every Python process whose PYTHONPATH holds this folder and whose environment names PYRUST_OUT.

The production harnesses run unchanged; their spawned workers inherit the hook. Two instruments in one run:
- a sampler thread (about 1 ms): the time since the last sample goes to the code the main thread is in. A native call holds the
  interpreter lock, so the sampler gets its turn right after the call and charges the call's whole time to its wrapper;
- a wrapper around every rei_native entry point: calls and seconds, and a frame of its own, so the sampler can tell Rust from the
  Python line that called it. Python functions that Rust calls back are Python in the sampler, Rust in the wrapper's clock.
Rei.solve is wrapped too: seconds inside solves, and whether each solve started in the full language.
From the first solve on, sys.monitoring also notes which source lines of rei/ and engine/exnihilo run at all, inside solves and outside
(each line once, then its event is switched off; all are switched on again at every 20th solve).
A sample of Kernel.execute_one calls is kept for crossing.py. Nothing here changes a result; report.py checks that against a plain run."""
import os
import sys

OUT = os.environ.get('PYRUST_OUT')


def _install():
    import atexit
    import collections
    import gc
    import importlib.util
    import json
    import random
    import threading
    import time
    pc = time.perf_counter
    Counter = collections.Counter
    SELF, LINE, INC, INCRUST, EX, N, OFFER = Counter(), Counter(), Counter(), Counter(), Counter(), Counter(), Counter()
    S = {'solves': 0, 'reduced': 0, 'solve_s': 0.0, 'gc_s': 0.0, 'gc_n': 0, 'samples': 0, 'solve_cpu_s': 0.0, 'exec_same': 0, 'in_rust_s': 0.0, 'called_back_s': 0.0}
    KIND = ['-']; DEPTH = [0]; REC = []; SEEN = [0]; rnd = random.Random(7); LABEL = {}; RUST = {}; SOLVE = [None]; GC = [None]
    main = threading.main_thread().ident; started = [False]
    STAGES = {'deduce.deduce': 'deduce', 'const1.stage': 'const1', 'compose1.stage': 'compose1', 'solver.Rei._bidir': 'bidir',
              'neuro_c2.stage': 'neuro_c2', 'argcompose.stage': 'argcompose', 'abstract1.stage': 'abstract1', 'relevant.stage': 'relevant',
              'reasoning._macfac': 'macfac', 'reasoning._conceptgraph': 'conceptgraph', 'reasoning._conceptgraph_share': 'conceptgraph',
              'reasoning._decompose': 'decompose', 'reasoning._decompose2': 'decompose2', 'scheduler.run_post': 'specialists',
              'lang_str.text_backward': 'text_backward', 'context.recall': 'recall', 'context.activation_set': 'activation',
              'multihyp.select': 'mh select', 'multihyp.select_mh2': 'mh select', 'multihyp.alternatives_constants': 'mh constants',
              'multihyp.collect_mh2': 'mh collect', 'solver.Rei.consolidate': 'consolidate', 'solver.Rei.learn': 'learn',
              'onerei.Learner.consolidate': 'consolidate', 'onerei.Learner.learn': 'learn', 'onerei.Learner.evidence': 'offer, running entries', 'onerei.Learner.choose': 'offer, ranking'}

    def label(code):
        x = LABEL.get(code)
        if x is None:
            f = code.co_filename.replace('\\', '/').split('/'); stem = f[-1].rsplit('.', 1)[0]
            if stem in ('__init__', 'encoder') and len(f) > 1: stem = f[-2] + '.' + stem
            x = LABEL[code] = RUST.get(code) or stem + '.' + code.co_qualname.replace('.<locals>', '')
        return x

    def sampler():
        last = pc(); on = False
        while True:
            gc.enable() if on else None
            time.sleep(0.001)
            on = gc.isenabled(); gc.disable()        # a collection in this thread would destroy native objects that belong to the main one
            f = sys._current_frames().get(main); t = pc(); d = t - last; last = t
            if f is not None and f.f_code is GC[0]: f = f.f_back      # the collector runs before a waiting thread gets its turn:
            if f is None: continue                                    # without this it would be charged a long native call
            S['samples'] += 1
            line = f.f_lineno; chain = []; stage = None; inside = False; rerun = ''; warm = False
            while f is not None:
                c = f.f_code; x = label(c)
                if stage is None and x in STAGES: stage = STAGES[x]
                if x == 'multihyp._component_run': rerun = 'mh:'
                elif x == 'solver.warm_process': warm = True
                if c is SOLVE[0]: inside = True
                chain.append((x, f.f_lineno)); f = f.f_back
            inside = inside and not warm; leaf = chain[0][0]; k = 0
            if leaf.startswith('json.'):
                leaf = 'json'
                while k < len(chain) and (chain[k][0].startswith('json.') or chain[k][0] == 'cosmos.dump'): k += 1
                k -= 1
            elif leaf == 'cosmos.dump': leaf = 'json'
            caller = '%s:%d' % chain[k + 1] if k + 1 < len(chain) else ''
            stage = (rerun + (stage or 'other')) if inside else 'outside: ' + (stage or 'harness')
            if not inside and stage.startswith('outside: offer'): OFFER['%d %s' % (S['solves'], stage[9:])] += d      # before solve number S['solves'], from 0
            SELF[(KIND[0] if inside else '-', stage, leaf, caller)] += d
            if inside and not leaf.startswith('rust:'): LINE['%s:%d' % (leaf, line)] += d
            if inside:
                rust = leaf.startswith('rust:')
                if any(x.startswith('rust:') for x, _ in chain):      # each second once, however many Rust calls are nested
                    S['in_rust_s'] += d
                    if not rust: S['called_back_s'] += d
                for x in {x for x, _ in chain}:
                    INC[x] += d
                    if rust: INCRUST[x] += d

    USED = {}                                    # file -> {line: 1 inside a solve, 2 outside, 3 both}
    WHERE = {}
    mon = sys.monitoring

    def on_line(code, line):
        f = WHERE.get(code.co_filename)
        if f is None:
            x = code.co_filename.replace('\\', '/'); k = max(x.rfind('/rei/'), x.rfind('/engine/exnihilo/'))
            f = WHERE[code.co_filename] = x[k + 1:] if k >= 0 and '/experiments/' not in x and '/tests/' not in x else ''
        if f:
            d = USED.setdefault(f, {}); d[line] = d.get(line, 0) | (1 if DEPTH[0] else 2)
        return mon.DISABLE

    def cover():
        if S['solves'] == 1:
            mon.use_tool_id(4, 'pyrust'); mon.register_callback(4, mon.events.LINE, on_line); mon.set_events(4, mon.events.LINE)
        elif S['solves'] % 20 == 0: mon.restart_events()

    def dump():
        if not S['solves']: return
        p = os.path.join(OUT, 'p%d.json' % os.getpid())
        for _ in range(5):
            try:
                o = {'stat': dict(S), 'self': [[*k, v] for k, v in list(SELF.items())], 'line': dict(LINE), 'inc': dict(INC), 'incrust': dict(INCRUST),
                     'offer': dict(OFFER), 'rust_s': dict(EX), 'rust_n': dict(N), 'rec': REC, 'used': {f: dict(d) for f, d in list(USED.items())}, 'argv': sys.argv[:3]}
                break
            except RuntimeError: continue            # the sampler added a key meanwhile
        else: return
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(o, f)
        os.replace(p + '.tmp', p)

    def start():
        if started[0]: return
        started[0] = True; os.makedirs(OUT, exist_ok=True)
        sys.setswitchinterval(0.001)       # also the time a sample may take before the main thread runs on
        t0 = [0.0]

        def on_gc(phase, info):
            if phase == 'start': t0[0] = pc()
            else: S['gc_s'] += pc() - t0[0]; S['gc_n'] += 1
        GC[0] = on_gc.__code__; gc.callbacks.append(on_gc)
        threading.Thread(target=sampler, daemon=True, name='pyrust').start()
        atexit.register(dump)
        from multiprocessing import util
        util.Finalize(None, dump, exitpriority=1)     # spawned children leave without atexit

    stack = []; cur = [None]; last = [0.0]

    class Proxy:
        def __init__(self, real, name): self.__dict__['_real'] = real; self.__dict__['_name'] = name

        def __getattr__(self, n):
            if n in ('_real', '_name') or (n.startswith('__') and n.endswith('__')): raise AttributeError(n)
            v = getattr(self._real, n)
            if callable(v): v = self.__dict__[n] = timed('rust:%s.%s' % (self._name, n), v)
            return v

        def __setattr__(self, n, v): setattr(self._real, n, v)

    CODE = {}; PREV = [None]

    def timed(name, f):
        rec = name == 'rust:Kernel.execute_one'

        def g(*a, **k):
            for x in a:
                if type(x) is Proxy:
                    a = [x._real if type(x) is Proxy else x for x in a]; break
            if not DEPTH[0]: return f(*a, **k)            # the clock and the call sample cover solves only, as the sampler's shares
            t = pc()
            if cur[0] is not None: EX[cur[0]] += t - last[0]
            stack.append(cur[0]); cur[0] = name; last[0] = t; N[name] += 1
            if rec:
                S['exec_same'] += a[0] is PREV[0]; PREV[0] = a[0]       # the program of the call before, read again
            r = None
            try:
                r = f(*a, **k); return r
            finally:
                t = pc(); EX[name] += t - last[0]; cur[0] = stack.pop(); last[0] = t
                if rec and N[name] % 97 == 0 and r is not None: keep(a, r[0])
        c = CODE.get(name)
        if c is None:
            c = CODE[name] = g.__code__.replace(co_name=name, co_qualname=name); RUST[c] = name
        g.__code__ = c
        return g

    def keep(a, status):
        if len(a) > 2 and a[2]: return
        try: r = (json.dumps(a[0]), json.dumps(a[1]), status)
        except (TypeError, ValueError): return
        if len(r[0]) + len(r[1]) > 20000: return
        SEEN[0] += 1
        if len(REC) < 1500: REC.append(r)
        elif rnd.random() < 1500 / SEEN[0]: REC[rnd.randrange(1500)] = r

    def patch_native(m):
        for n in dir(m):
            v = getattr(m, n)
            if n.startswith('_') or n in ('source_hash', 'unicode_version', 'version', 'rei_native'): continue
            if isinstance(v, type):
                def new(*a, _c=timed('rust:%s.new' % n, v), _n=n, **k): return Proxy(_c(*a, **k), _n)
                setattr(m, n, new)
            elif callable(v): setattr(m, n, timed('rust:' + n, v))
        start()

    def patch_solver(m):
        real = m.Rei.solve

        def solve(self, task, seconds, *a, **k):
            if DEPTH[0]: return real(self, task, seconds, *a, **k)
            f = sys._getframe()
            while f is not None and f.f_code is not m.warm_process.__code__: f = f.f_back
            if f is not None: return real(self, task, seconds, *a, **k)      # the warm-up solve is not a measurement
            from rei import bench
            S['solves'] += 1; S['reduced'] += bool(bench.missing_language())
            KIND[0] = 'text' if any(isinstance(x, str) for c in task['cases'] for x in _flat(c['input'])) else 'numbers'
            DEPTH[0] += 1; cover(); t = pc(); c = time.process_time()
            try: return real(self, task, seconds, *a, **k)
            finally: S['solve_s'] += pc() - t; S['solve_cpu_s'] += time.process_time() - c; DEPTH[0] -= 1; dump()
        SOLVE[0] = solve.__code__
        m.Rei.solve = solve

    def _flat(x):
        if isinstance(x, (list, tuple)):
            for y in x: yield from _flat(y)
        else: yield x

    PATCH = {'rei_native': patch_native, 'rei.solver': patch_solver}

    class Finder:
        def find_spec(self, name, path=None, target=None):
            if name not in PATCH: return None
            fn = PATCH.pop(name)
            spec = importlib.util.find_spec(name)
            if spec is None or spec.loader is None: PATCH[name] = fn; return spec
            run = spec.loader.exec_module

            def exec_module(m): run(m); fn(m)
            spec.loader.exec_module = exec_module
            return spec
    sys.meta_path.insert(0, Finder())


if OUT: _install()
