"""Where REI's wall time goes at 10 reference seconds per task (work budgets: identical work in every backend).

    python -I profile_stages.py BACKEND SECS [--session X1] [--n N]

BACKEND as ab.py (python | reibest | bidir | all). Every task is solved in its own exam() under a fresh meter (virtual
clock). Wall time is attributed EXCLUSIVELY to the innermost instrumented component (wrappers with a stack; no cProfile,
whose per-call overhead would inflate Python parts against native ones). Prints one JSON line.
"""
import collections, json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'CARRY-1-carryover')]
backend, secs = sys.argv[1], float(sys.argv[2])
opt = lambda n, d: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
from rei import engine  # noqa: F401
import rei.native_exec  # noqa: F401
from rei import native_factorial as NF, native_enum, solver, work as W, deduce
import run as R
from exnihilo import backward, concept_graph as KG, decompose, decompose2, genesis, macfac, reasoning, schedule, search, semantic_memory as SM
from rei import backend as _backend; _backend.apply('python')   # every arm builds on the Python reference (rei/backend.py)
if backend in ('bidir', 'all', 'kernel', 'native3'):
    solver.BIDIR_ENUMERATOR = native_enum.NativeEnumerator; W.NATIVE_EXEC = True
if backend in ('reibest', 'all', 'kernel', 'native3'):
    solver.REIBEST_NATIVE = True
W.MEMO_CONCEPTS = True
if backend in ('kernel', 'native3'):           # + the kernel with REI-best's higher-order operators
    rei.native_exec.EXTENDED_HIGHER = True
if backend == 'native3':                      # + NATIVE-3 ports
    solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True; NF.NATIVE_KGSEARCH = True; import rei.deduce as _d; _d.NATIVE = True; import rei.native_backward as _nb; _nb.enable()

EXCL = collections.Counter(); CALLS = collections.Counter(); STACK = []


def timed(label, fn):
    def wrapper(*a, **k):
        t = time.perf_counter()
        if STACK:
            EXCL[STACK[-1][0]] += t - STACK[-1][1]
        STACK.append([label, t]); CALLS[label] += 1
        try:
            return fn(*a, **k)
        finally:
            t2 = time.perf_counter(); lab, t1 = STACK.pop(); EXCL[lab] += t2 - t1
            if STACK:
                STACK[-1][1] = t2
    wrapper.__wrapped__ = fn
    return wrapper


def instrument(obj, attr, label):
    setattr(obj, attr, timed(label, getattr(obj, attr)))


solver.warm_process(0.5)
# instrument after warming (the wrappers stay in place for the measured stream)
instrument(solver.Rei, '_solve', 'solve: other')
instrument(deduce, 'deduce', 'deduce: chain search (other)')
instrument(deduce, 'find_body', 'deduce: find_body (map bodies)')
instrument(deduce, 'run', 'deduce: structural steps (run)')
instrument(deduce, 'fits', 'deduce: fit checks')
instrument(deduce, 'candidates_for', 'deduce: candidates (predicates, labels)')
instrument(solver.Rei, '_bidir', 'bidir: other (fit scans)')
instrument(search.Enumerator, 'run', 'bidir: forward enumeration')
instrument(native_enum.NativeEnumerator, 'run', 'bidir: forward enumeration')
instrument(genesis.Genesis, '_backward_in', 'bidir: backward witness search')
instrument(backward, 'build_table', 'backward: build_table (enumerator caches)')
instrument(backward.Backward, 'run', 'backward: witness search (run)')
instrument(backward.Selective, 'run', 'backward: witness search (run)')
instrument(native_enum.NativeEnumerator, '_vc', 'backward: native _vc materialization') if False else None
instrument(reasoning, 'run', 'reibest: peer overhead (fits, context)')
for peer, label in (('macfac-v1', 'macfac: other'), ('conceptgraph-v1', 'conceptgraph: other'), ('decompose-v1', 'decompose: other')):
    reasoning.PEERS[peer] = timed(label, reasoning.PEERS[peer])
instrument(macfac, 'encode', 'macfac: encode')
instrument(macfac, 'activate', 'macfac: retrieval (activate)')
instrument(KG.Graph, 'add_base_ops', 'conceptgraph: graph build')
instrument(KG.Graph, 'add_memories', 'conceptgraph: graph build')
instrument(KG, 'reach', 'conceptgraph: reach / chains')
from rei import native_reach as _NR
instrument(_NR, 'reach', 'conceptgraph: reach / chains')
instrument(schedule.ResumableEnumerator, 'slice', 'REI-best enumerators (slice)')
instrument(NF._Native, 'slice', 'REI-best enumerators (slice)')
instrument(decompose, 'synthesize', 'decompose: synthesize (body search)')
instrument(decompose2, 'synthesize', 'decompose: synthesize (body search)')
instrument(solver.Rei, 'consolidate', 'consolidate')

from rei import context as CX
from rei.solver import language
rei = R.new_rei(); rei._load_memory()
name = opt('--session', 'X1'); d = json.load(open(HERE / 'material' / f'{name}-io.json'))
tot = W.Meter(); vias = collections.Counter(); t0 = time.perf_counter(); n = 0
with language():
    CX.set_session(rei, name, 'X')
    for t in d['tasks'][:int(opt('--n', 1000))]:
        m = W.Meter()
        with W.work_mode(m), rei.exam():
            r = rei.solve({'cases': t['cases']}, secs)
        vias[r['via']] += 1; n += 1
        for k, v in m.c.items():
            tot.c[k] += v
wall = time.perf_counter() - t0
total = sum(EXCL.values())
print(json.dumps({'backend': backend, 'secs': secs, 'tasks': n, 'wall': round(wall, 2), 'virtual_seconds': round(tot.seconds(), 2),
                  'vias': dict(vias), 'exclusive_seconds': {k: round(v, 2) for k, v in EXCL.most_common()},
                  'share': {k: round(v / total, 3) for k, v in EXCL.most_common()}, 'calls': dict(CALLS),
                  'native': dict(NF.NATIVE_SEARCHES), 'fallbacks': dict(NF.FALLBACKS)}))
