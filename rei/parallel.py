"""PARALLEL-A: a worker pool for INDEPENDENT units of REI work (NEURO-PARALLEL-1, owner-approved).

    from rei import parallel
    results = parallel.run_units(fn, units, workers='auto', backend='native3', mem_mb=None)

- A unit is anything picklable that `fn(unit, ctx)` turns into a picklable result: a whole family or trajectory, a
  benchmark task, a (stream, arm) job. Lifelong learning keeps its order-dependent semantics: parallelize only units that
  share no learning state (independent families or trajectories), never the tasks within one trajectory.
- Workers are started once and reused across units. Each initializes once: process pinning (one physical core where
  the OS supports it), an optional address-space ceiling (Linux), the backend (rei.backend.apply) and the engine's
  process caches (solver.warm_process, untimed). `ctx` gives the unit the worker index, its CPUs and the backend.
- Task-local state is isolated: a unit builds its own Rei, or restores one from an immutable snapshot (`snapshot`
  below: pickled bytes, each unit gets a fresh copy).
- Results come back in unit order whatever the completion order. With work-budgeted units (rei.work), results are
  identical for any worker count (tests/test_parallel.py).
- workers: an int, or 'auto' = min(units, physical cores, memory budget / mem_mb when given). workers=1 runs in-process
  in the caller (no pool) with the same initialization.
"""
from __future__ import annotations

import os
import pickle

_WORKER = {}


def snapshot(rei):
    """An immutable snapshot of a Rei (pickled bytes); restore(...) gives each unit its own copy."""
    return pickle.dumps(rei, protocol=pickle.HIGHEST_PROTOCOL)


def restore(snap):
    from exnihilo import pulsar
    rei = pickle.loads(snap)
    pulsar.profile('accelerated')                 # process-wide setting Rei() makes and unpickling skips
    return rei


def _physical_cores():
    from rei import bench
    topo = bench.topology()
    try:
        return topo, len(bench.physical_cpus(topo)) if topo.get('cpus') else None
    except Exception:  # noqa: BLE001
        return topo, None


def plan_workers(n_units, workers='auto', mem_mb=None):
    """The worker count: an explicit int (>= 1), or 'auto' capped by units, physical cores and memory."""
    if workers != 'auto':
        return max(1, min(int(workers), n_units or 1))
    _, phys = _physical_cores()
    cap = phys or max(1, (os.cpu_count() or 2) // 2)
    if mem_mb:
        try:
            avail = os.sysconf('SC_AVPHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') // 2 ** 20
            cap = min(cap, max(1, avail // int(mem_mb)))
        except (ValueError, OSError, AttributeError):
            pass
    return max(1, min(cap, n_units or 1))


def _init(backend, mem_mb, warm, slots):
    cpus = slots.get() if slots is not None else None
    if mem_mb:
        try:
            import resource
            lim = int(mem_mb) * 2 ** 20; resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
        except Exception:  # noqa: BLE001  (Windows: no RLIMIT_AS; recorded in ctx)
            mem_mb = None
    from rei import engine  # noqa: F401
    from rei import backend as B, bench
    if backend:
        B.apply(backend)
    got = bench.pin(cpus)
    if warm:
        from rei import solver
        solver.warm_process(warm)
    _WORKER.update(index=os.getpid(), cpus=got, backend=B.APPLIED[0] or backend, mem_mb=mem_mb)


def _call(args):
    fn, i, unit = args
    return i, fn(unit, dict(_WORKER))


def run_units(fn, units, workers='auto', backend=None, mem_mb=None, warm=1.0):
    """fn(unit, ctx) for every unit, in parallel across independent units; results in unit order.
    backend: 'native3' | 'python' | None (REI's default rules, rei/backend.py)."""
    units = list(units)
    n = plan_workers(len(units), workers, mem_mb)
    if n == 1:
        _init(backend, mem_mb, warm, None)
        return [fn(u, dict(_WORKER)) for u in units]
    from multiprocessing import get_context
    from rei import bench
    topo, _ = _physical_cores()
    try:
        plan = bench.plan_affinity(n, 'physical', topo) if topo.get('cpus') and topo.get('affinity_supported') else [None] * n
    except ValueError:
        plan = [None] * n
    ctx = get_context('spawn')
    # PARALLEL-C threads (rei.native_factorial.parallel_threads): unpinned workers share the machine's CPUs
    share0 = os.environ.get('REI_CPU_SHARE')
    os.environ['REI_CPU_SHARE'] = '1' if all(c is not None for c in plan) else str(n)
    mgr = ctx.Manager(); slots = mgr.Queue()
    for c in plan:
        slots.put(c)
    out = [None] * len(units)
    with ctx.Pool(n, initializer=_init, initargs=(backend, mem_mb, warm, slots)) as pool:
        for i, r in pool.imap_unordered(_call, [(fn, i, u) for i, u in enumerate(units)]):
            out[i] = r
    mgr.shutdown()
    if share0 is None: os.environ.pop('REI_CPU_SHARE', None)
    else: os.environ['REI_CPU_SHARE'] = share0
    return out
