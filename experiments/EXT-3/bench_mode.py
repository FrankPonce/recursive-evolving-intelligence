"""EXT-3 "REI benchmark mode" and static combo screen runner (2026-12-20; owner direction: make REI win, fairly).

One runner for both jobs:
  * benchmark mode: REI's newest defaults (DECOMPOSE on every solve = B1's schedule, STORE-1 switch, native3 backend)
    solving each task ONCE under a REAL wall-clock budget matched to the language model's per-task cost
    (equal-resource track), or under the v7 work allowance (REI's internal axis; deterministic);
  * static combo screen: the same tasks under several arms (mechanism on top of NEW), to pick what goes into
    benchmark mode.
Every arm starts from the SAME state (a fresh fork of checkpoint 14, or a pre-learned REI from prelearn.py) and solves
each task in its own exam() (nothing learned between tasks). REI sees only the visible cases. Hidden cases are judged
after the solve: by the kernel in the context the program was found in AND, with --compile, by the compiled standalone
program (rei/to_python.py) in the isolated sandbox; disagreements are counted (must be 0).

Arms (mechanism switches come from the integration code base; a missing module is an error, never a silent no-op):
  B0           incumbent schedule (FIXED), no mechanism
  NEW          DECOMPOSE schedule (B1: deduce 0.1, bidir 0.2 / forward 0.2, REI-best plan macfac 0.1, conceptgraph 0.1,
               decompose-v1 0.8, as const-compose's screen.py) + STORE-1 switch on (rei.context.STORE_TRANSLATE; it acts
               only on the CTX store, so with CTX off it is recorded but has no effect on single-shot solving)
  NEW+I1       + LANG-2b higher-order body induction (rei.induce, level I1)
  NEW+P-1b     + COMPOSE-1b (rei.compose1: S, witness, partial-constraint lookup)
  NEW+K-SABC   + CONST-1 (rei.const1: S, A, B, C)
  NEW+K-SABC+P-1b, NEW+ALL (I1 + P-1b + K-SABC)   combinations
Budgets: --budget wall:SECONDS (Rei.solve's own wall clock, no work meter; pinned one worker per physical core) or
         --budget work:SECONDS (rei/work.py v7 allowance in reference seconds).
Material: --tasks FILE.jsonl ({'id','cases','hidden'} per line, as compat_audit's converted files) and/or
          --io-dir DIR --sessions A,B,... (DIR/<name>-io.json = {'tasks': [{'id','level','cases','hidden'}]}).

    python -I experiments/EXT-3/bench_mode.py OUT --tasks dev.jsonl --arms NEW --budget wall:30 --backend native3 --workers 8
    python -I experiments/EXT-3/bench_mode.py OUT --io-dir data/dev9io --sessions S0A,S0B --arms NEW,NEW+I1 --budget work:10
OUT must not hold rows of an earlier run (the runner stops without touching it).
Output: OUT/config.json, OUT/rows-w<k>.jsonl (one row per arm x task), OUT/summary.json (per arm: tasks, visible fits,
hidden-valid, wrong fits, compiled agreement, wall / CPU / units, peak RSS, energy where readable).
"""
import argparse
import contextlib
import json
import os
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))

ARMS = {'B0': ('FIXED', []), 'NEW': ('DECOMPOSE', []),
        'NEW+I1': ('DECOMPOSE', ['I1']), 'NEW+P-1b': ('DECOMPOSE', ['P-1b']), 'NEW+K-SABC': ('DECOMPOSE', ['K-SABC']),
        'NEW+K-SABC+P-1b': ('DECOMPOSE', ['K-SABC', 'P-1b']), 'NEW+ALL': ('DECOMPOSE', ['I1', 'K-SABC', 'P-1b']),
        # SM-1 Stage A' (claude/sm0-state-machines-1be56b 9ab0f60): B1's schedule with deduce restored to 0.2 (DECOMPOSE_R)
        # and I1 + state-machine hypotheses (induce_sm.SMInducer('SM2'), i1=True): 137 vs B1 126 on the 592, same wrong fits
        'NEW-r': ('DECOMPOSE_R', []), 'NEW+M2r': ('DECOMPOSE_R', ['SM2']),
        # PRIORITY 0: the integrated single-shot PROFILE itself (rei/defaults.py; Rei(mode='single-shot')): DECOMPOSE_R +
        # SMInducer(SM2: I1 + SM) + CONST-1 K-SABC + COMPOSE-1b + W2 + LANG-STR, entered by Rei.solve, not by this script
        # since COVER-4 (2026-12-21) the profile includes the D_COVER4 specialist; -preCOVER4 reproduces the profile before it
        'NEW+ALL+M2r+W2': ('PROFILE', 'single-shot'), 'LIFELONG': ('PROFILE', 'lifelong'),
        # P4 TEACH ships in both profiles' defaults (experiments/TEACH/RESULT.md); these arms are the profiles without it
        'NEW+ALL+M2r+W2-noTEACH': ('PROFILE', 'single-shot', ('NO_TEACH',)),
        'LIFELONG-noTEACH': ('PROFILE', 'lifelong', ('NO_TEACH',)),
        # LIB-BOUND ships in the lifelong default (rei/defaults.py LIFELONG_LIB_BOUND); this arm is the lifelong profile without it
        'LIFELONG-noLB': ('PROFILE', 'lifelong', ('NO_LIB_BOUND',)),
        'NEW+ALL+M2r+W2-preCOVER4': ('PROFILE', 'single-shot', ('NO_SPECIALIST', 'NO_MH2V', 'NO_NC2')),
        # since P1 CANDIDATES (2026-12-21) the profile also includes MH2V; -preMH2V = the profile with D_COVER4 only
        'NEW+ALL+M2r+W2-preMH2V': ('PROFILE', 'single-shot', ('NO_MH2V', 'NO_NC2')),
        # -preNC2 = the profile before NC2 joined the default (NEURO-C2 RESULT4.md): D_COVER4 + MH2V
        'NEW+ALL+M2r+W2-preNC2': ('PROFILE', 'single-shot', ('NO_NC2', 'NO_META1')),
        # -noMETA1 = the profile before META-1 v2 joined the default (PREREG3): D_COVER4 + MH2V + NC2
        'NEW+ALL+M2r+W2-noMETA1': ('PROFILE', 'single-shot', ('NO_META1',)),
        # EFFORT-1: the default with the bank's bonus given only to tasks the budget predictor flags (TEST-PLAN.md)
        'NEW+ALL+M2r+W2+BANKT': ('PROFILE', 'single-shot', ('BANKT',)),
        # NC2's sampler with the old order-dependent seed (STATS['stage_runs']); the default seeds per task (NEURO-C2 SEED.md)
        'NEW+ALL+M2r+W2-oldNC2seed': ('PROFILE', 'single-shot', ('NC2_OLDSEED',)),
        'NEW+ALL+M2r+W2+POOLSIGN': ('PROFILE', 'single-shot', ('POOLSIGN',)),      # experiments/POOL-SIGN
        # META-1 paired arms: the default with exactly one decision's action removed (MH2V selection / COVER-4 specialist)
        'NEW+ALL+M2r+W2-noMH2V': ('PROFILE', 'single-shot', ('NO_MH2V',)),
        'NEW+ALL+M2r+W2-noSPEC': ('PROFILE', 'single-shot', ('NO_SPECIALIST',)),
        # META-1 Stage C: the default with the learned MH2 policy (run it at the matched budget, rei/meta1_mh2_policy.json)
        'NEW+ALL+M2r+W2+META1': ('PROFILE', 'single-shot', ('META1',)),
        # META-1 v2 (PREREG2): MH2 kept wherever P(replace) >= 0.05; run with --pool-ledger (the suite-level work pool)
        'NEW+ALL+M2r+W2+META1V2': ('PROFILE', 'single-shot', ('META1V2',)),
        'NEW+ALL+M2r+W2+MH2': ('PROFILE', 'single-shot', ('MH2',)),
        'NEW+ALL+M2r+W2+MH2V': ('PROFILE', 'single-shot', ('MH2V',)),
        # NEURO-C2 (claude/neuro-c2): the current default (D_COVER4 + MH2V) + the learned operand-selection specialist
        'NEW+ALL+M2r+W2+NC2': ('PROFILE', 'single-shot', ('NC2',)),
        'NEW+ALL+M2r+W2+COND': ('PROFILE', 'single-shot', ('COND',)),
        'NEW+ALL+M2r+W2+COND+M': ('PROFILE', 'single-shot', ('COND', 'MULTIHYP')),
        'NEW+ALL+M2r+W2+M': ('PROFILE', 'single-shot', ('MULTIHYP',)),
        'NEW+ALL+M2r+W2+COVER': ('PROFILE', 'single-shot', ('COVER',)),
        'NEW+ALL+M2r+W2+COVER+M': ('PROFILE', 'single-shot', ('COVER', 'MULTIHYP')),
        'NEW+ALL+M2r+W2+CONDs': ('PROFILE', 'single-shot', ('CONDs',)),          # COND-1 with Occam split selection
        'NEW+ALL+M2r+W2+CV': ('PROFILE', 'single-shot', ('CV',)),                # COND-1 then COVER (combined)
        'NEW+ALL+M2r+W2+COVERs': ('PROFILE', 'single-shot', ('COVERs',)),        # COVER, COVER-3 strict acceptance
        'NEW+ALL+M2r+W2+COVERs+M': ('PROFILE', 'single-shot', ('COVERs', 'MULTIHYP')),
        'NEW+ALL+M2r+W2+COVER4': ('PROFILE', 'single-shot', ('COVER4',)),          # COVER-4 universal (reference)
        'NEW+ALL+M2r+W2+D(COVERs)': ('PROFILE', 'single-shot', ('D_COVERs',)),     # specialist dispatch
        'NEW+ALL+M2r+W2+D(COVER4)': ('PROFILE', 'single-shot', ('D_COVER4',)),
        'NEW+M2r+K-SABC': ('DECOMPOSE_R', ['SM2', 'K-SABC']), 'NEW+M2r+P-1b': ('DECOMPOSE_R', ['SM2', 'P-1b'])}


def base_arm(label):
    """'NAME@2' runs arm NAME a second time under its own label (two identical arms: an isolation check)."""
    return label.split('@', 1)[0]


def job_plan(arms, tasks, workers, arm_order='fixed', offset=0):
    """Per worker, its (arm, task) jobs: tasks dealt round-robin, every worker runs every arm on its tasks. 'rotate' starts
    task j at arm j; `offset` moves every task's start by that many arms, so replicates can give a task different orders."""
    def order(j):
        k = ((j if arm_order == 'rotate' else 0) + offset) % len(arms)
        return arms[k:] + arms[:k]
    return [[(arm, t) for j, t in enumerate(tasks) if j % workers == w for arm in order(j)] for w in range(workers)]


class ArmState:
    """What one arm's solves may leave for the next solve of the SAME arm, kept apart per arm (experiments/EXT-3/
    ARM_ISOLATION.md): a Rei of its own (META1V2's work bank, TEACH's library entries, the first solve's charged memory
    load) and its own copy of the module counters that a solve or a row reads. With one arm nothing is swapped."""

    def __init__(self, labels, first, make, counters=()):
        self.reis = {a: (first if i == 0 else make()) for i, a in enumerate(labels)}
        self.counters = list(counters) if len(labels) > 1 else []
        self.saved = {a: [dict(c) for c in self.counters] for a in labels}
        self.current = None

    def enter(self, label):
        """the Rei of `label`, with its counters in place"""
        if self.counters and label != self.current:
            if self.current is not None:
                self.saved[self.current] = [dict(c) for c in self.counters]
            for c, v in zip(self.counters, self.saved[label]):
                c.clear(); c.update(v)
        self.current = label
        return self.reis[label]


def configure(backend):
    """Backend switches exactly as CURRICULUM-1 / Gate 0 (before any language()). Where rei/backend.py exists (main since
    2026-12-20) its canonical switch sets are used for 'python' and 'native3'; 'native2' keeps the explicit set below."""
    from rei import engine  # noqa: F401
    if backend in ('python', 'native3'):
        try:
            from rei import backend as B
        except ImportError:
            B = None
        if B is not None:
            B.apply(backend)
            return
    import rei.native_exec as nx  # noqa: F401
    from rei import solver, work as W
    if backend == 'python':
        return
    from rei.native_enum import NativeEnumerator
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
    solver.REIBEST_NATIVE = True; nx.EXTENDED_HIGHER = True
    if backend == 'native3':
        from rei import deduce, native_backward, native_factorial as NF
        solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True
        NF.NATIVE_KGSEARCH = True; deduce.NATIVE = True; native_backward.enable()


def arm_ctx(arm):
    import contextlib
    from rei import solver
    sched, mechs = ARMS[base_arm(arm)][0], ARMS[base_arm(arm)][1]
    st = contextlib.ExitStack()
    if sched == 'PROFILE':                       # the profile is entered by Rei.solve itself (rei.mode, set per task)
        return st
    if sched in ('DECOMPOSE', 'DECOMPOSE_R'):
        if sched == 'DECOMPOSE':
            ded, plan = 0.1, (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8))
        else:                                   # SM-1's DECOMPOSE_R: deduce 0.2, the REI-best plan rescaled
            ded, plan = 0.2, (('macfac-v1', 7 / 60), ('conceptgraph-v1', 7 / 60), ('decompose-v1', 46 / 60))
        for attr, val in (('DEDUCE', ded), ('BIDIR', 0.2), ('FORWARD', 0.2), ('REIBEST', {**solver.REIBEST, 'BESTD': (plan, False)})):
            old = getattr(solver, attr); setattr(solver, attr, val); st.callback(setattr, solver, attr, old)
        try:
            from rei import context as CX
            if hasattr(CX, 'STORE_TRANSLATE'):
                old = CX.STORE_TRANSLATE; CX.STORE_TRANSLATE = True; st.callback(setattr, CX, 'STORE_TRANSLATE', old)
        except ImportError:
            pass
    for m in mechs:
        if m == 'I1':
            from rei import deduce, induce
            old = deduce.INDUCE; deduce.INDUCE = induce.Inducer('I1'); st.callback(setattr, deduce, 'INDUCE', old)
        elif m == 'SM2':
            from rei import deduce, induce_sm
            old = deduce.INDUCE; deduce.INDUCE = induce_sm.SMInducer('SM2'); st.callback(setattr, deduce, 'INDUCE', old)
        elif m == 'P-1b':
            from rei import compose1
            st.enter_context(compose1.installed(S=True, witness=True, partial=True))
        elif m == 'K-SABC':
            from rei import const1
            st.enter_context(const1.installed(S=True, A=True, B=True, C=True))
    return st


def features():
    from rei import solver  # noqa: F401  (import the solver FIRST: importing native modules first re-enters it mid-import)
    out = {}
    for mod in ('induce', 'induce_sm', 'compose1', 'const1', 'translate', 'native_backward'):
        try:
            __import__(f'rei.{mod}'); out[mod] = True
        except ImportError:
            out[mod] = False
    from rei import context as CX
    out['STORE_TRANSLATE'] = hasattr(CX, 'STORE_TRANSLATE')
    return out


def load_tasks(a):
    tasks = []
    if a.tasks:
        for f in a.tasks.split(','):
            for l in open(f, encoding='utf-8'):
                if l.strip():
                    t = json.loads(l); tasks.append({'id': t['id'], 'cases': t['cases'], 'hidden': t['hidden'], 'src': Path(f).name})
    if a.io_dir:
        files = sorted(Path(a.io_dir).glob(a.io_glob)) if a.io_glob else [Path(a.io_dir) / f'{x}-io.json' for x in a.sessions.split(',')]
        for f in files:
            s = f.name[:-len('-io.json')] if f.name.endswith('-io.json') else f.stem
            for t in json.load(open(f, encoding='utf-8'))['tasks']:
                tasks.append({'id': f"{s}:{t['id']}", 'cases': t['cases'], 'hidden': t.get('hidden', []), 'src': s,
                              'level': t.get('level')})
    return tasks


def rss_peak_mb():
    try:
        import resource
        return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    except ImportError:
        try:
            import psutil
            return round(getattr(psutil.Process().memory_info(), 'peak_wset', 0) / 2 ** 20, 1)
        except ImportError:
            return None


def rapl():
    """Package energy counters in microjoules (Linux powercap), or None where not exposed (most VMs)."""
    import glob
    vals = {}
    for p in glob.glob('/sys/class/powercap/*/energy_uj'):
        try:
            vals[p] = int(open(p).read())
        except (OSError, ValueError):
            pass
    return vals or None


def worker(widx, cfg, jobs, cpus, out_path):
    try:
        from rei import bench
        bench.pin(cpus)
        configure(cfg['backend'])
        from rei import solver, to_python as TP
        from rei.solver import Rei, language
        import rei.work as W
        import sandbox
        solver.warm_process(1.0)

        def make_rei():
            if cfg.get('library'):
                import pickle
                from exnihilo import pulsar
                with open(cfg['library'], 'rb') as f:
                    r = pickle.load(f)['rei']
                pulsar.profile('accelerated')
            else:
                r = Rei()
            if cfg.get('relevance'):
                r.relevance = True               # LIFE-2 relevance: offer only the TOPK most relevant library entries
                r.topk = cfg.get('topk') or r.topk
            return r
        rei = make_rei()
        if os.environ.get('REI_PORTFOLIO') == 'spawn' and os.environ.get('REI_POOL_PREPARE', '1') != '0':
            from rei import portfolio_pool as _PP     # measurements of the warm pool: started before the first timed task
            print(f'worker {widx}: spawn pool with {_PP.prepare()} workers', flush=True)
        if cfg.get('taught'):                     # P4 TEACH: taught store with gated activation (experiments/TEACH)
            from rei import teach as _teach
            _teach_ctx = _teach.installed(path=cfg['taught'], memories=bool(cfg.get('taught_memories')))
            _teach_ctx.__enter__()
        counters = []                             # module counters read by a solve (NC2's old seed) or by a row (TEACH's record)
        for mod in ('neuro_c2', 'teach'):
            try:
                counters.append(__import__(f'rei.{mod}', fromlist=['STATS']).STATS)
            except ImportError:
                pass
        arm_state = ArmState(cfg['arms'], rei, make_rei, counters)       # before language(): a Rei is built outside it
        kind, secs = cfg['budget']
        _o2 = None                                       # ORACLE-2 (custodian diagnostic): concept injection per task
        if os.environ.get('REI_ORACLE2_FAMILIES'):
            sys.path.insert(0, str(HERE.parent / 'ORACLE-2'))
            import oracle2 as _o2
            cfg['compile'] = False                       # no compiled programs: rows carry counts and flags only
        _tb = None                                       # TEXTBOOK-1: taught list functions offered per task
        if os.environ.get('REI_TEXTBOOK', '') not in ('', '0', 'first', 'last'):     # those four: REI's own default (rei/textbook.py)
            sys.path.insert(0, str(HERE.parent / 'TEXTBOOK-1'))
            if os.environ.get('REI_TEXTBOOK_PLACE'):     # TEXTBOOK-3: before the solve or after REI's ordinary stages
                sys.path.insert(0, str(HERE.parent / 'TEXTBOOK-3'))
                import last as _tb
            else:
                import offer as _tb
            cfg['compile'] = False                       # the operators have no compiled form
        _why = None                                      # WHY-MISSED (custodian diagnostic): which known steps a solve produced
        if os.environ.get('REI_WHY_FAMILIES'):
            sys.path.insert(0, str(HERE.parent / 'WHY-MISSED'))
            import hook as _whyhook
            _why = _whyhook.Hook(secs)
            if (os.environ.get('REI_OBSERVE') or 'OFF') in ('OFF', 'SUMMARY'):
                os.environ['REI_OBSERVE'] = 'DETAILED'   # the watcher reads the stages' observation frames
        from rei import observe as _obs                  # OBSERVATORY-1: REI_OBSERVE=SUMMARY|DETAILED|DEEP (default OFF)
        _olv = os.environ.get('REI_OBSERVE', 'OFF') or 'OFF'
        _opath = str(Path(out_path).with_name(f'trace-w{widx}.jsonl')) if _olv != 'OFF' else None
        pool = cfg.get('pool'); banks = {}                # META-1 v2 work pool: this worker's bank per arm (seconds of the budget kind)
        left = {a: sum(x == a for x, _ in jobs) for a in cfg['arms']}      # jobs of each arm still to run, this one included
        with language(), open(out_path, 'a', encoding='utf-8') as out, _obs.recording(_olv, _opath, append=True):
            for arm, task in jobs:
                rei = arm_state.enter(arm); spec = ARMS[base_arm(arm)]; bank = banks.get(arm, 0.0)
                secs_j, pinfo = secs, None
                if pool is not None:
                    led = pool['ledger'].get(task['id'])
                    bonus = min(pool['cap'], max(0.0, bank) / left[arm]) if led is not None else 0.0
                    secs_j = secs + bonus; pinfo = {'bonus': round(bonus, 6), 'bank_before': round(bank, 6), 'ledger': led}
                left[arm] -= 1
                row = {'arm': arm, 'id': task['id'], 'src': task['src'], 'level': task.get('level'), 'worker': widx}
                from rei import limits as _lim, graph_cache as _GC     # sequence-limits profile and accounting in force
                row['limits'] = _lim.active()
                try:                                                    # PARALLEL-C: batches run during this solve
                    from rei import native_factorial as _NF
                except ImportError:                                     # no native build (--backend python): no stats
                    _NF = None
                pb0 = _NF.PAR_STATS[0] if _NF else 0; ps0 = list(_NF.PAR_SEARCHES) if _NF else [0, 0]
                from rei import portfolio as _PF                        # PARALLEL-B: portfolio solves during this task
                pf0 = _PF.STATS['solves']
                rei.mode = spec[1] if spec[0] == 'PROFILE' else 'lifelong'
                row['accounting'] = _GC.accounting_label(rei)           # 'v8+graph0' where the concept graph is uncharged (PEER-METER B)
                rei.ss_extras = spec[2] if spec[0] == 'PROFILE' and len(spec) > 2 else ()
                t = {'cases': task['cases']}
                _obs.TAG[0] = task['id']                 # trace episodes carry the task id (visible material only)
                from rei import sm_router as _SR0
                _SR0.LAST = None                                        # no stale decision from an earlier hidden check
                rei._multihyp_last = None
                from rei import textbook as _TBK; _tblast = None
                try:
                    from rei import neuro_c2 as _N2; _N2.LAST = None          # NEURO-C2 stage record (only when it ran)
                except ImportError:
                    _N2 = None
                from rei import meta1 as _M1; _M1.LAST_TASK = None           # META-1 v2 work bank record (only when installed)
                w0, c0 = time.perf_counter(), time.process_time()
                with (_why.watching(rei, task, arm) if _why is not None else contextlib.nullcontext()), arm_ctx(arm), \
                        (_o2.ctx(rei, task) if _o2 is not None else contextlib.nullcontext(None)) as _o2info, \
                        (_tb.ctx(rei, task) if _tb is not None else contextlib.nullcontext(None)) as _tbinfo:
                    try:
                        if kind == 'work':
                            meter = W.Meter()
                            with W.work_mode(meter), rei.exam():
                                r = rei.solve(t, secs_j)
                            s = meter.solves[-1] if meter.solves else {}
                            row.update(units=s.get('units'), exhausted=s.get('exhausted'))
                        else:
                            with rei.exam():
                                r = rei.solve(t, secs_j)
                        row['wall_s'] = round(time.perf_counter() - w0, 3); row['cpu_s'] = round(time.process_time() - c0, 3)
                        from rei import sm_router as _SR                        # specialist routing (D_ extras), per row
                        row['route'] = (_SR.LAST or {}).get('reason'); _SR.LAST = None
                        row['par_batches'] = (_NF.PAR_STATS[0] - pb0) if _NF else None
                        row['par_searches'] = ([_NF.PAR_SEARCHES[0] - ps0[0], _NF.PAR_SEARCHES[1] - ps0[1]] if _NF else None)   # native searches, batched
                        from rei import scheduler as _SCH                   # P2+P4: stage caps, knowledge, specialists
                        row['scheduler'] = _SCH.row_fields()
                        if _PF.STATS['solves'] > pf0:
                            row['portfolio'] = {k: _PF.LAST.get(k) for k in ('executor', 'k', 'winner', 'done', 'cancelled', 'selected', 'candidates')}
                        row['rss_peak_mb'] = rss_peak_mb()        # this worker's peak so far (process high-water mark)
                        if cfg.get('taught'):
                            row['teach'] = _teach.stats()        # cumulative per worker: solves, offered solves / entries
                        _tblast = _TBK.LAST                      # the textbook's record of this solve, if it was offered
                        p = r.get('program')
                        row.update(found=p is not None, via=r.get('via'))
                        if p is not None:
                            row['fit'] = bool(r['ok'](task['cases']))
                            row['hidden_kernel'] = bool(r['ok'](task['hidden'])) if task['hidden'] else None
                            row['program'] = json.dumps(p)
                    except Exception as e:  # noqa: BLE001
                        row.update(error=f'{type(e).__name__}: {e}', found=False)
                        r = {'program': None}
                if pinfo is not None:                    # the pool: bank += ledger - spent (only the fixed policy's cost is read)
                    spent = (row.get('units') or 0) / 1e11 if kind == 'work' else (row.get('wall_s') or 0.0)
                    if pinfo['ledger'] is not None:
                        bank += pinfo['ledger'] - spent; banks[arm] = bank
                    pinfo.update(spent=round(spent, 6), bank_after=round(bank, 6)); row['pool'] = pinfo
                if _N2 is not None and _N2.LAST is not None:
                    row['nc2'] = dict(_N2.LAST)
                if _M1.LAST_TASK is not None:
                    row['meta1_bank'] = dict(_M1.LAST_TASK)
                mh = getattr(rei, '_multihyp_last', None)
                if mh is not None:                       # MULTIHYP record; hidden judged only AFTER the solve (oracle ceiling)
                    runs = mh.pop('_runs', None) or []
                    row['mh'] = mh
                    if task['hidden'] and runs:
                        def _hid(run):
                            try:
                                return all(json.dumps(run(c['input']), sort_keys=True) == json.dumps(c['output'], sort_keys=True) for c in task['hidden'])
                            except Exception:  # noqa: BLE001
                                return False
                        oks = [_hid(run) for _, run in runs]
                        row['mh_oracle'] = {'groups': len(runs), 'hidden_valid_groups': sum(oks), 'any': any(oks)}
                if _tb is not None:
                    row['textbook'] = _tbinfo
                elif _tblast is not None:
                    row['textbook'] = _tblast
                if _o2 is not None:
                    row['oracle2'] = _o2info
                if _o2 is not None or (_tb is not None and _tbinfo['arm'] == 'CEILING'):     # keys, flags and counts only (no programs anywhere)
                    row.pop('program', None)
                    if isinstance(row.get('mh'), dict):
                        for g in row['mh'].get('groups') or []:
                            g.pop('program', None)
                    if 'error' in row:
                        row['error'] = row['error'].split(':', 1)[0]
                if cfg['compile'] and r.get('program') is not None and task['hidden']:
                    try:
                        code = TP.compile_result(rei, r)
                        sb = sandbox.run_tests(code, 'rei_program', [{'args': [c['input']], 'expected': c['output']} for c in task['hidden']], timeout=60)
                        row['hidden_compiled'] = sb['passed'] == sb['total']
                    except Exception as e:  # noqa: BLE001
                        row['compile_error'] = f'{type(e).__name__}: {e}'[:200]
                if _why is not None:
                    _why.result(row)
                out.write(json.dumps(row) + '\n'); out.flush()
        if _why is not None:                             # after the worker's last solve: asking searches
            with language():
                _why.finish(Path(out_path).with_name(f'why-w{widx}.jsonl'))
        from rei import runinfo
        return {'worker': widx, 'rss_peak_mb': rss_peak_mb(), 'ok': True, 'applied': runinfo.applied()}
    except BaseException:  # noqa: BLE001
        return {'worker': widx, 'error': traceback.format_exc(), 'ok': False}


def summarize(out_dir, arms):
    rows = [json.loads(l) for f in sorted(Path(out_dir).glob('rows-w*.jsonl')) for l in open(f, encoding='utf-8') if l.strip()]
    summ = {}
    for arm in arms:
        rs = [r for r in rows if r['arm'] == arm]
        scored = [r for r in rs if r.get('hidden_kernel') is not None or not r.get('found')]
        summ[arm] = {'tasks': len(rs), 'visible_fit': sum(bool(r.get('fit')) for r in rs),
                     'hidden_valid': sum(bool(r.get('hidden_kernel')) for r in rs),
                     'wrong_fit': sum(r.get('fit') is True and r.get('hidden_kernel') is False for r in rs),
                     'compiled_disagree': sum(('hidden_compiled' in r) and r['hidden_compiled'] != r.get('hidden_kernel') for r in rs),
                     'errors': sum('error' in r for r in rs), 'compile_errors': sum('compile_error' in r for r in rs),
                     'wall_s': round(sum(r.get('wall_s') or 0 for r in rs), 1), 'cpu_s': round(sum(r.get('cpu_s') or 0 for r in rs), 1),
                     'units': sum(r.get('units') or 0 for r in rs),
                     'by_src': {s: sum(bool(r.get('hidden_kernel')) for r in rs if r['src'] == s) for s in sorted({r['src'] for r in rs})},
                     'via': {v: sum(r.get('via') == v and bool(r.get('hidden_kernel')) for r in rs) for v in sorted({str(r.get('via')) for r in rs if r.get('found')})}}
    if 'NEW' in summ:
        new = {r['id'] for r in rows if r['arm'] == 'NEW' and r.get('hidden_kernel')}
        for arm in arms:
            mine = {r['id'] for r in rows if r['arm'] == arm and r.get('hidden_kernel')}
            summ[arm]['vs_NEW'] = {'wins': len(mine - new), 'losses': len(new - mine)}
    return summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--tasks'); ap.add_argument('--io-dir'); ap.add_argument('--sessions', default='')
    ap.add_argument('--io-glob', default=None, help="instead of --sessions: every file matching this pattern in --io-dir, e.g. 'SM0-*-io.json'")
    ap.add_argument('--arms', default='NEW'); ap.add_argument('--budget', default='wall:30')
    ap.add_argument('--backend', default='native3', choices=('native3', 'native2', 'python'))
    ap.add_argument('--library', default=None, help='pickle from prelearn.py (pre-learned REI)')
    ap.add_argument('--relevance', action='store_true', help='offer only the TOPK most relevant library entries per task')
    ap.add_argument('--taught', default=None, help='P4 TEACH store (rei/teach.py): gated taught entries per solve')
    ap.add_argument('--taught-memories', action='store_true', help='with --taught: also load the taught memories')
    ap.add_argument('--topk', type=int, default=None, help='with --relevance: entries offered per task (REI default 24)')
    ap.add_argument('--workers', type=int, default=2); ap.add_argument('--no-compile', action='store_true')
    ap.add_argument('--pool-ledger')     # META-1 v2: the fixed policy's run (rows) whose per-task costs fund this run's work pool
    ap.add_argument('--pool-cap', type=float, default=1.0)   # largest per-task bonus (seconds of the budget kind)
    ap.add_argument('--arm-order', default='fixed', choices=('fixed', 'rotate'))   # rotate: task j runs the arms rotated by j (wall comparisons)
    ap.add_argument('--arm-offset', type=int, default=0,
                    help='start every task this many arms later (replicate k of a wall comparison: --arm-order rotate --arm-offset k)')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--cores-per-worker', type=int, default=1,
                    help='PARALLEL-C: physical cores per worker (consecutive), e.g. for batched evaluation threads')
    a = ap.parse_args(argv)
    arms = a.arms.split(',')
    for arm in arms:
        if base_arm(arm) not in ARMS: sys.exit(f'unknown arm {arm}')
    if len(set(arms)) < len(arms): sys.exit('an arm is listed twice: label the second one NAME@2')
    # rows are appended and summarize() reads every row in OUT, so a second run into the same folder (a full run after its
    # smoke run) would count the first run's tasks again: P0 and ext3bench did (experiments/EXT-3/P0_ERRATUM.md)
    old = [f.name for f in sorted(Path(a.out).glob('rows-*.jsonl')) if f.stat().st_size]
    if old:
        sys.exit(f'{a.out} already holds rows ({len(old)} file(s), first {old[0]}): nothing was run or changed. '
                 'Give this run its own output folder, or move the old one away.')
    kind, secs = a.budget.split(':'); secs = float(secs)
    pool = None
    if a.pool_ledger:                    # per-task cost of the fixed policy: work seconds (units / 1e11) or wall seconds
        led = {}
        for f in sorted(Path(a.pool_ledger).glob('rows-*.jsonl')):
            for l in open(f, encoding='utf-8'):
                if l.strip():
                    r = json.loads(l)
                    if 'arm' in r:
                        led[r['id']] = (r.get('units') or 0) / 1e11 if kind == 'work' else (r.get('wall_s') or 0.0)
        if not led:
            sys.exit(f'--pool-ledger {a.pool_ledger}: no rows')
        pool = {'ledger': led, 'cap': a.pool_cap, 'source': str(a.pool_ledger)}
    if kind not in ('wall', 'work'): sys.exit('budget must be wall:S or work:S')
    tasks = load_tasks(a)
    if a.limit: tasks = tasks[:a.limit]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from rei import bench
    topo = bench.topology()
    mode = 'physical' if topo.get('cpus') and topo.get('affinity_supported') else 'none'
    if a.cores_per_worker > 1 and mode == 'physical':
        cores = bench.physical_cpus(topo); k = a.cores_per_worker
        if a.workers * k > len(cores): sys.exit(f'{a.workers} workers x {k} cores > {len(cores)} physical cores')
        plan = [cores[w * k:(w + 1) * k] for w in range(a.workers)]
    else:
        plan = bench.plan_affinity(a.workers, mode, topo)
    feats = features()
    need = {'I1': 'induce', 'P-1b': 'compose1', 'K-SABC': 'const1', 'SM2': 'induce_sm'}
    for arm in arms:
        for m in (ARMS[base_arm(arm)][1] if ARMS[base_arm(arm)][0] != 'PROFILE' else []):  # noqa: E501
            if not feats[need[m]]: sys.exit(f'arm {arm} needs rei.{need[m]}, absent in this code base')
    from rei import runinfo
    info = runinfo.static()
    if info['native'].get('matches_tree') is False and a.backend != 'python':
        print('WARNING: the native build does not come from this tree\'s Rust sources (config.json, "run"."native"): rebuild it', file=sys.stderr, flush=True)
    cfg = {'run': info, 'budget': (kind, secs), 'backend': a.backend, 'arms': arms, 'tasks': len(tasks), 'library': a.library, 'relevance': a.relevance, 'topk': a.topk, 'taught': a.taught, 'taught_memories': a.taught_memories,
           'compile': not a.no_compile, 'workers': a.workers, 'affinity': mode, 'features': feats, 'cores_per_worker': a.cores_per_worker,
           'parallel_batch': os.environ.get('REI_PARALLEL_BATCH', '0'), 'parallel_threads': os.environ.get('REI_PARALLEL_THREADS', '0'),
           'parallel_min_elements': os.environ.get('REI_PARALLEL_MIN_ELEMENTS', 'default'), 'lib_bound': os.environ.get('REI_LIB_BOUND', ''), 'portfolio': os.environ.get('REI_PORTFOLIO', 'auto'), 'specialists': os.environ.get('REI_SPECIALISTS', ''),
           'cpu_model': topo.get('cpu_model'), 'logical_cpus': topo.get('logical_cpus'), 'started': time.time(), 'arm_order': a.arm_order, 'arm_offset': a.arm_offset, 'arm_isolation': 'rei-per-arm', 'pool': pool}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1, default=str), encoding='utf-8')
    jobs = job_plan(arms, tasks, a.workers, a.arm_order, a.arm_offset)
    e0, t0 = rapl(), time.time()
    ctx = get_context('spawn')
    # PARALLEL-C threads: pinned workers own their cores; unpinned ones share the machine (rei.native_factorial.parallel_threads)
    os.environ['REI_CPU_SHARE'] = '1' if all(c is not None for c in plan) else str(a.workers)
    with ctx.Pool(a.workers) as pool:
        res = pool.starmap(worker, [(w, cfg, jobs[w], plan[w], str(out / f'rows-w{w}.jsonl')) for w in range(a.workers)])
    e1 = rapl()
    # what the workers really ran on (audit D7): backend in force, native build loaded, searches that left the native path
    cfg['applied'] = {'backend': sorted({str((r.get('applied') or {}).get('backend')) for r in res}), 'workers': [r.get('applied') for r in res]}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1, default=str), encoding='utf-8')
    summ = {'arms': summarize(out, arms), 'workers': res, 'wall_total_s': round(time.time() - t0, 1),
            'energy_j': ({k: (e1[k] - e0[k]) / 1e6 for k in e0 if k in e1} if e0 and e1 else 'not exposed')}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1, default=str), encoding='utf-8')
    print(json.dumps({arm: {k: v for k, v in s.items() if k in ('tasks', 'visible_fit', 'hidden_valid', 'wrong_fit', 'compiled_disagree', 'errors', 'vs_NEW')}
                      for arm, s in summ['arms'].items()}))
    bad = [r for r in res if not r['ok']]
    if bad: print('WORKER ERRORS', bad[0]['error'][-800:])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
