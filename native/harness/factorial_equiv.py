"""Search-level differential test (NATIVE-2): rei.native_factorial (rei_native.Search) vs the engine's Python classes.

    python -I factorial_equiv.py [--limits legacy-256|seq-8192] [--seqlen 1] [--tasks 60] [--cands 4000] [--seed 0] [--work] [--exhaust] [--slices] [--kernel] [--only CONFIG,...]

--kernel: rei.native_exec.EXTENDED_HIGHER on, so in work variants with NATIVE_EXEC (every other task) reference executions,
learned entries' calls included, take the native kernel path (exec_native; status 2 back to Python).

Material: the in-repo curriculum (engine/curriculum/*.json: visible examples only) plus synthetic tasks built here
(list, number and row inputs; outputs of fixed programs, and unsolvable random outputs that force deep searches).
No sealed or development task material is read.

Context: REI-best's (language v2 + REI extras + named library entries, some with private dependencies; then the peer
context: substrate, folds, numeric, typed row operators, strict-v1). Configurations per task:
  factorial        FactorialEnumerator, plain (semantic memory's _plain)
  factorial-mac    + memories as one-hole macros (semantic memory's guarded search)
  factorial-cost   + macros + operator costs 1 / 2 (concept graph's composition)
  contextual       FactorialEnumerator with a contextual prior (adj, unused tier 2) and abstractions of arity 0, 1, 2
  complete         CompleteEnumerator + macros
  typed            TypedEnumerator as decompose-v1 runs it (row pools, prune=True, S2 v2)
  typed-v1         TypedEnumerator with prune left at 'novelty', S2 v1
  complete-typed   CompleteTypedEnumerator as decompose-v1c
  *-plain          the same without strict-v1 (and without the peer context's extra operators)
Compared: found program, generated, executed, done, cur, every kept trial (order, program, ok, novel, signature), every
level (programs and kinds), fine kinds (typed), traces (tracing), typed.COUNTS and strict.COUNTS deltas; with --work the
meter's counters after the slice (all budget and recorded counters), with --exhaust an allowance that runs out inside
the search (the exception and the counters at that point), with --slices resumed slices of 257 candidates and a
virtual-seconds slice.
"""
import contextlib, json, random, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import limits as _limits; _limits.from_argv(sys.argv)  # noqa: E402  --limits legacy-256|seq-8192
import rei.native_exec  # noqa: F401  (clean-state capture first)
from rei import native_factorial as NF, work as W
from rei.solver import Rei, language, lib_name
from exnihilo import complete, construction, cosmos, reasoning, strict, typed, traces, semantic_memory as SM
from exnihilo.cosmos import IDENT, dump
from exnihilo.genesis import _ctx, _inputs

SEQ = [1]   # --seqlen N: synthetic list inputs N times longer (1 = the original material)
ERRS = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


# ------------------------------------------------------------------------------------------------ material
def curriculum_tasks():
    out = []
    for f in ('cs_v0', 'math_v1', 'positional_v0'):
        for l in json.load(open(ROOT / 'engine' / 'curriculum' / f'{f}.json'))['lessons']:
            out.append({'id': f'{f}:{l["id"]}', 'cases': [{'input': e['input'], 'output': e['output']} for e in l['examples'][:5]]})
    return out


TARGETS = [['sort', ['d_tail', IDENT]], ['reverse', ['unique', IDENT]], ['concat', IDENT, ['reverse', IDENT]],
           ['d_scan', ['sort', IDENT]], ['sum', ['delta', IDENT]], ['length', ['unique', IDENT]],
           ['h_map', ['abs', IDENT], ['d_tail', IDENT]], ['d_max', ['delta', ['sort', IDENT]]], ['d_every2', ['reverse', IDENT]],
           ['d_ifl', ['d_gt', ['sum', IDENT], ['length', IDENT]], ['sort', IDENT], ['reverse', IDENT]]]


def synthetic_tasks(rng, n):
    out = []
    with language():
        from rei.solver import ab_ctx
        with ab_ctx():
            for i in range(n):
                kind = i % 5
                if kind == 4:                                          # rows: list of lists
                    xs = [[[rng.randint(0, 9) for _ in range(rng.randint(1, 3))] for _ in range(rng.randint(1, 4))] for _ in range(4)]
                    ys = [[sum(r) for r in x] if i % 2 else [r[::-1] for r in x] for x in xs]
                    out.append({'id': f'syn{i}:rows', 'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]}); continue
                xs = [[rng.randint(-3 if kind == 2 else 0, 9) for _ in range(rng.randint(0 if kind == 3 else 1, 7) * SEQ[0])] for _ in range(4)]
                if kind == 1:                                          # unsolvable: deep search
                    ys = [[rng.randint(0, 99) for _ in range(len(x) + 2)] for x in xs]
                    out.append({'id': f'syn{i}:random', 'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]}); continue
                p = TARGETS[i % len(TARGETS)]
                try:
                    ys = [cosmos.execute(p, x, {}) for x in xs]
                except ERRS:
                    continue
                out.append({'id': f'syn{i}:{dump(p)[:30]}', 'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]})
    return out


LIBRARY = [['sort', ['reverse', IDENT]], ['d_tail', ['sort', IDENT]], ['unique', ['sort', IDENT]], ['h_map', ['abs', IDENT], IDENT],
           ['concat', IDENT, ['d_tail', IDENT]], ['d_init', ['d_nsort', IDENT]], ['h_filter', ['d_even', IDENT], ['reverse', IDENT]]]


def make_rei():
    rei = Rei()
    rei.library = [list(p) for p in LIBRARY]
    names = list(rei.names())
    rei.library.append([names[0], ['d_tail', IDENT]])                 # an entry calling an earlier entry by name
    rei.library.append([names[2], [names[1], IDENT]])
    return rei


@contextlib.contextmanager
def private_lib(rei):
    """CTX-style named entries whose dependencies resolve privately (cosmos lib), as Rei._named does under CTX."""
    reg = {f'd_p{i}': b for i, b in enumerate([['reverse', IDENT], ['d_p0', ['sort', IDENT]], ['unique', ['d_p1', IDENT]]])}
    rei.ctx = {'registry': {**reg, **{lib_name(e): e for e in rei.library}}}
    old = rei.library
    rei.library = old + [['d_p2', ['d_tail', IDENT]], ['d_p1', IDENT]]
    try:
        yield
    finally:
        rei.library = old; rei.ctx = None


# ------------------------------------------------------------------------------------------------ one configuration
def setup(cls, cfg, xs, task, g):
    e = cls({'t': {'train': xs, 'probe': xs}})
    if cfg.get('macros'):
        ok = []
        for b in cfg['macros']:
            try: e.set_macros(ok + [('list', b, 1)]); ok.append(('list', b, 1))
            except ERRS: pass
        e.set_macros(ok)
    if cfg.get('op_cost'): e.op_cost = dict(cfg['op_cost'])
    if cfg.get('adj') is not None: e.adj = dict(cfg['adj']); e.unused = 2
    if cfg.get('abstractions'): e.abstractions = cfg['abstractions']
    e.run(0.0)
    if cfg.get('typed'):
        e.pools = {**e.pools, **typed.row_pools()}; e.run(0.0)
        if cfg.get('prune_true'): e.prune = True
    e.arm(task)
    return e


def snapshot(e, native):
    r = 't'
    trials = [(t['trial'], dump(t['program']), t['ok'], t['novel'], t['signature']) for t in e.trials]
    levels = {l: [(dump(q), k) for q, k in items] for l, items in e.levels[r].items() if items or l == 0}
    out = {'found': dump(e.found), 'generated': e.generated, 'n': e.n, 'done': e.done, 'cur': e.cur, 'trials': trials, 'levels': levels}
    tr = getattr(e, 'trace', None) if isinstance(getattr(e, '_py', e), NF.PY_TRACING) else None
    if tr is not None:
        out['trace'] = {**{k: v for k, v in tr.items() if k != 'masks'},
                        'masks': [(m, dump(d['program']), d['level'], d['order']) for m, d in tr['masks'].items()]}
    if isinstance(getattr(e, '_py', e), NF.PY_TYPED):
        if native and e._mode == 'native':
            out['fk'] = e._ne.trial_fine_kinds()
        else:
            py = getattr(e, '_py', e)
            out['fk'] = [py.fk.get(id(t['program'])) for t in py.trials]
    return out


PRELOAD = [0]


def run_one(cls, cfg, task, g, cands, meter_mode, limit_frac=None, slices=None, seconds=None):
    xs = _inputs(task)
    tc0 = dict(typed.COUNTS); sc0 = dict(strict.COUNTS)
    m = W.Meter() if meter_mode else None
    if m is not None and PRELOAD[0]:              # --preload-units N: a long-lived meter (cumulative units beyond 2**53)
        m.c['generated'] += -(-PRELOAD[0] // m.units_rate['generated'])
    exc = None
    # the native side runs under the same module patches REI-best uses (rei.native_factorial.installed)
    patches = NF._patched(NF._FACTORIAL + NF._TYPED) if cls.__module__ == 'rei.native_factorial' else contextlib.nullcontext()
    with (W.work_mode(m) if m is not None else contextlib.nullcontext()), patches:
        e = setup(cls, cfg, xs, task, g)
        if m is not None and limit_frac is not None:
            m.limit = m.units() + round(limit_frac * W.SCALE)          # accounting v6: integer units
        try:
            if seconds is not None:
                e.slice(seconds=seconds)
            elif slices:
                k = 0
                while k < cands:
                    s = min(slices, cands - k); e.slice(cands=s); k += s
            else:
                e.slice(cands=cands)
        except W.WorkExhausted as x:
            exc = ('WorkExhausted', x.args)
        except ERRS as x:
            exc = (type(x).__name__, str(x)[:60])
        finally:
            if m is not None: m.limit = None
        snap = snapshot(e, cls.__module__ == 'rei.native_factorial')
    snap['exc'] = exc
    snap['typed.COUNTS'] = {k: typed.COUNTS[k] - tc0.get(k, 0) for k in typed.COUNTS}
    snap['strict.COUNTS'] = {k: strict.COUNTS[k] - sc0.get(k, 0) for k in strict.COUNTS}
    if m is not None: snap['meter'] = dict(m.c)
    return snap, e


def diff(a, b):
    out = []
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            va, vb = a.get(k), b.get(k)
            if isinstance(va, list) and isinstance(vb, list):
                i = next((i for i, (x, y) in enumerate(zip(va, vb)) if x != y), min(len(va), len(vb)))
                out.append((k, f'len {len(va)} vs {len(vb)}, first difference at {i}', str(va[i] if i < len(va) else None)[:150], str(vb[i] if i < len(vb) else None)[:150]))
            else:
                out.append((k, str(va)[:300], str(vb)[:300]))
    return out


CLASSES = {'factorial': (construction.FactorialEnumerator, NF.NativeFactorialEnumerator),
           'complete': (construction.CompleteEnumerator, NF.NativeCompleteEnumerator),
           'typed': (typed.TypedEnumerator, NF.NativeTypedEnumerator),
           'complete-typed': (complete.CompleteTypedEnumerator, NF.NativeCompleteTypedEnumerator)}


def configs(rng, mems):
    abstr = [{'body': ['concat', ['#0'], ['#1']], 'arity': 2}, {'body': ['sort', ['#0']], 'arity': 1},
             {'body': ['reverse', ['sort', IDENT]], 'arity': 0}, {'body': ['h_map', ['abs', ['#0']], ['#0']], 'arity': 1}]
    adj = {('sort', 0, 'reverse'): 0, ('concat', 1, 'sort'): 1, ('reverse', 0, 'input'): 0, ('d_tail', 0, 'sort'): 0,
           ('h_map', 1, 'input'): 1, ('concat', 0, 'input'): 0}
    cheap = set(rng.sample(sorted(cosmos.OPS), 12)) | {'sort', 'reverse', 'concat'}
    return {
        'factorial': ('factorial', {}),
        'factorial-mac': ('factorial', {'macros': mems}),
        'factorial-cost': ('factorial', {'macros': mems[:4], 'op_cost': {op: (1 if op in cheap else 2) for op in list(cosmos.OPS) + list(cosmos.HIGHER)}}),
        'contextual': ('factorial', {'adj': adj, 'abstractions': abstr}),
        'complete': ('complete', {'macros': mems[:3]}),
        'typed': ('typed', {'typed': True, 'prune_true': True, 's2': 'v2'}),
        'typed-v1': ('typed', {'typed': True, 's2': 'v1'}),
        'complete-typed': ('complete-typed', {'typed': True, 'prune_true': True, 's2': 'v2'}),
    }


def main():
    a = sys.argv[1:]
    opt = lambda n, d: a[a.index(n) + 1] if n in a else d
    ntask, cands, seed = int(opt('--tasks', 60)), int(opt('--cands', 4000)), int(opt('--seed', 0))
    only = opt('--only', None)
    rng = random.Random(seed)
    SEQ[0] = int(opt('--seqlen', 1))
    if '--preload-units' in a:
        PRELOAD[0] = int(eval(opt('--preload-units', '0'), {}))                       # e.g. 4*2**53
    if '--kernel' in a:                       # rei.native_exec's kernel with the extended higher-order operators
        sys.modules['rei.native_exec'].EXTENDED_HIGHER = True
    if '--lazy' in a:                         # lazy level views (NATIVE-3)
        NF.LAZY_LEVELS = True
    if '--compact' in a:                      # compact search state (MEM-NATIVE-1)
        NF.COMPACT = True
    tasks = curriculum_tasks() + synthetic_tasks(rng, ntask)
    rng.shuffle(tasks); tasks = tasks[:ntask]
    rei = make_rei(); rei._load_memory()
    mems = [p for _, p in SM.memories(rei.g)][:8]
    print(f'{len(tasks)} tasks, {cands} candidates, memories as macros: {len(mems)}', flush=True)
    totals = {}; bad = 0; t_py = t_nat = 0.0
    outcome = {'exhausted': 0, 'found': 0, 'generated': 0, 'max level': 0}
    with language():
        for strict_mode in ('strict', 'plain'):
            for libmode in ('named', 'private'):
                with (private_lib(rei) if libmode == 'private' else contextlib.nullcontext()), rei._named():
                    peer_ctx = reasoning._context('macfac-v1', rei.g) if strict_mode == 'strict' else _ctx(rei.g.state['substrate'])
                    with peer_ctx:
                        if strict_mode == 'plain':
                            st = contextlib.ExitStack(); st.enter_context(typed.installed())
                        else:
                            st = contextlib.nullcontext()
                        with st:
                            cfgs = configs(random.Random(seed + 1), mems)
                            # one-time, process-wide pool builds (element-function and row pools) happen before any
                            # comparison: they would otherwise be charged to whichever side runs first
                            for s2 in ('v1', 'v2'):
                                typed.S2_VERSION[0] = s2
                                w = construction.FactorialEnumerator({'t': {'train': [[1, 2]], 'probe': [[1, 2]]}}); w.run(0.0); typed.row_pools()
                            for ti, task in enumerate(tasks):
                                for name, (cname, cfg) in cfgs.items():
                                    if only and name not in only.split(','): continue
                                    if libmode == 'private' and ti % 3: continue   # private-lib runs on a third of the tasks
                                    typed.S2_VERSION[0] = cfg.get('s2', 'v1')
                                    pyc, nac = CLASSES[cname]
                                    variants = [('base', dict(meter_mode=False))]
                                    if '--work' in a: variants.append(('work', dict(meter_mode=True)))
                                    if '--exhaust' in a:
                                        variants.append(('exhaust', dict(meter_mode=True, limit_frac=rng.choice([0.002, 0.01, 0.05, 0.2]))))
                                    if '--slices' in a and ti % 2 == 0:
                                        variants.append(('slices', dict(meter_mode=True, slices=257)))
                                        variants.append(('seconds', dict(meter_mode=True, seconds=rng.choice([0.01, 0.05, 0.15]))))
                                    for vname, kw in variants:
                                        W.NATIVE_EXEC = bool(ti % 2) and kw['meter_mode']
                                        t0 = time.perf_counter(); sp, _ = run_one(pyc, cfg, task, rei.g, cands, **kw); t_py += time.perf_counter() - t0
                                        t0 = time.perf_counter(); sn, en = run_one(nac, cfg, task, rei.g, cands, **kw); t_nat += time.perf_counter() - t0
                                        key = f'{strict_mode}/{libmode}/{name}/{vname}'
                                        tot = totals.setdefault(key, [0, 0, 0])
                                        tot[0] += 1
                                        outcome['exhausted'] += bool(sp['exc'] and sp['exc'][0] == 'WorkExhausted')
                                        outcome['found'] += sp['found'] != 'null'
                                        outcome['generated'] += sp['generated']; outcome['max level'] = max(outcome['max level'], sp['done'])
                                        if en._mode != 'native': tot[2] += 1
                                        d = diff(sp, sn)
                                        if d:
                                            tot[1] += 1; bad += 1
                                            if bad <= 12:
                                                print('MISMATCH', key, task['id'], en._mode, flush=True)
                                                for x in d[:6]: print('   ', x)
    W.NATIVE_EXEC = False
    print('\nconfiguration: runs, mismatching runs, runs on the Python path (fallback)')
    for k, (n, b, f) in sorted(totals.items()):
        print(f'  {k:44s} {n:5d} {b:4d} {f:4d}')
    print(f'TOTAL runs {sum(v[0] for v in totals.values())}, mismatching {bad}; fallbacks {dict(NF.FALLBACKS)}; native searches {dict(NF.NATIVE_SEARCHES)}')
    print('outcomes (Python side; identical on the native side wherever runs match):', outcome)
    print(f'wall: Python {t_py:.1f} s, native {t_nat:.1f} s (both include construction, pools and comparison overheads)')


if __name__ == '__main__':
    main()
