"""Benchmarking infrastructure (BENCH-CAL, 2026-12-19). Infrastructure only: it does not touch REI's reasoning code.

CARRY-1 found that REI's wall-clock budgets turn machine speed into results (sessions ran fast or about 1.7x slower, and
fast sessions solved more). This module lets every runner record what machine it ran on, pin its workers, and measure
the speed it actually got with a fixed, deterministic workload:

  topology()            CPU model, logical CPUs, the (package, core) of every logical CPU and its SMT siblings (Linux
                        sysfs), lscpu, hypervisor flag, kernel, Python. On Windows only the model and counts.
  plan_affinity(n, mode, topo)
                        CPU sets for n workers. 'physical': one logical CPU per physical core, never two siblings.
                        'siblings': workers packed onto sibling pairs (the contrast that exposes SMT sharing).
                        'none': no pinning.
  pin(cpus)             os.sched_setaffinity, verified by reading it back (Linux only; None means no pinning).
  Clock                 wall, process CPU, and machine-wide steal / iowait fractions (Linux /proc/stat).
  probe(n)              enumerates exactly n candidates of a fixed, unsolvable task with REI's enumerator in REI's
                        search contexts (PULSAR accelerated profile). Same work on every machine: the checksum of the
                        kept trials proves it. Throughput = n / wall.
  exec_probe(k)         executes a fixed list of programs on fixed inputs with the reference interpreter
                        (cosmos.execute: the path deduce and fit checks use). Checksum of the outputs.
  run_record(**extra)   topology + timestamp + extras, for the result file.
"""
from __future__ import annotations

import contextlib
import glob
import hashlib
import json
import os
import platform
import subprocess
import sys
import time

PROBE_TASK_INPUTS = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0], [2, 8, 6, 6, 1], [4, 0, 5]]


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None


def _cpu_model():
    txt = _read('/proc/cpuinfo')
    if txt:
        for line in txt.splitlines():
            if line.startswith('model name'):
                return line.split(':', 1)[1].strip()
    return os.environ.get('PROCESSOR_IDENTIFIER') or platform.processor() or None


def _parse_list(s):
    """'0-3,8,10-11' -> [0, 1, 2, 3, 8, 10, 11]"""
    out = []
    for part in (s or '').split(','):
        part = part.strip()
        if not part:
            continue
        if '-' in part:
            a, b = part.split('-'); out.extend(range(int(a), int(b) + 1))
        else:
            out.append(int(part))
    return out


def topology():
    info = {'platform': platform.platform(), 'python': sys.version.split()[0], 'logical_cpus': os.cpu_count(),
            'cpu_model': _cpu_model(), 'cpus': None, 'physical_cores': None, 'lscpu': None, 'hypervisor': None,
            'affinity_supported': hasattr(os, 'sched_setaffinity')}
    cpus = []
    for d in sorted(glob.glob('/sys/devices/system/cpu/cpu[0-9]*'), key=lambda p: int(p.rsplit('cpu', 1)[1])):
        n = int(d.rsplit('cpu', 1)[1])
        core, pkg = _read(f'{d}/topology/core_id'), _read(f'{d}/topology/physical_package_id')
        sib = _read(f'{d}/topology/thread_siblings_list')
        if core is None:
            continue
        cpus.append({'cpu': n, 'core': int(core), 'package': int(pkg or 0), 'siblings': _parse_list(sib),
                     'max_khz': _read(f'{d}/cpufreq/cpuinfo_max_freq')})
    if cpus:
        info['cpus'] = cpus
        info['physical_cores'] = len({(c['package'], c['core']) for c in cpus})
    txt = _read('/proc/cpuinfo')
    if txt:
        info['hypervisor'] = ' hypervisor' in txt or '\thypervisor' in txt or 'hypervisor ' in txt
    try:
        info['lscpu'] = subprocess.run(['lscpu'], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        pass
    if hasattr(os, 'sched_getaffinity'):
        info['allowed_cpus'] = sorted(os.sched_getaffinity(0))
    return info


def physical_cpus(topo):
    """One logical CPU per physical core (the lowest-numbered thread of each (package, core))."""
    groups = {}
    for c in topo.get('cpus') or []:
        groups.setdefault((c['package'], c['core']), []).append(c['cpu'])
    return sorted(min(v) for v in groups.values())


def sibling_order(topo):
    """Logical CPUs ordered so that sibling threads of one core are adjacent (packs workers onto shared cores)."""
    groups = {}
    for c in topo.get('cpus') or []:
        groups.setdefault((c['package'], c['core']), []).append(c['cpu'])
    return [cpu for key in sorted(groups, key=lambda k: min(groups[k])) for cpu in sorted(groups[key])]


def plan_affinity(n, mode, topo):
    if mode == 'none':
        return [None] * n
    if not topo.get('cpus'):
        raise ValueError('no CPU topology available: only mode none is possible')
    if mode == 'physical':
        cores = physical_cpus(topo)
        if n > len(cores):
            raise ValueError(f'{n} workers > {len(cores)} physical cores')
        return [[c] for c in cores[:n]]
    if mode == 'siblings':
        order = sibling_order(topo)
        if n > len(order):
            raise ValueError(f'{n} workers > {len(order)} logical CPUs')
        return [[c] for c in order[:n]]
    raise ValueError(f'unknown affinity mode {mode}')


def pin(cpus):
    """Pin the calling process to `cpus` (None: no pinning). Returns the affinity read back (None if unsupported)."""
    if cpus is None:
        return sorted(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else None
    if not hasattr(os, 'sched_setaffinity'):
        raise NotImplementedError('CPU affinity is not supported on this platform')
    os.sched_setaffinity(0, set(cpus))
    got = sorted(os.sched_getaffinity(0))
    if got != sorted(cpus):
        raise RuntimeError(f'affinity not applied: asked {sorted(cpus)}, got {got}')
    return got


def _stat():
    txt = _read('/proc/stat')
    if not txt:
        return None
    f = [int(x) for x in txt.splitlines()[0].split()[1:]]
    f += [0] * (8 - len(f))
    return {'total': sum(f[:8]), 'iowait': f[4], 'steal': f[7]}


class Clock:
    """Wall time, process CPU time and machine-wide steal / iowait over an interval."""

    def __init__(self):
        self.t, self.c, self.s = time.perf_counter(), time.process_time(), _stat()

    def stop(self):
        wall, cpu = time.perf_counter() - self.t, time.process_time() - self.c
        out = {'wall': wall, 'cpu': cpu, 'cpu_per_wall': cpu / wall if wall > 0 else None, 'steal': None, 'iowait': None}
        s = _stat()
        if s and self.s and s['total'] > self.s['total']:
            d = s['total'] - self.s['total']
            out['steal'] = (s['steal'] - self.s['steal']) / d
            out['iowait'] = (s['iowait'] - self.s['iowait']) / d
        return out


@contextlib.contextmanager
def _search_contexts():
    """Enter REI's search contexts (language() + ab_ctx()) unless they are already active in this process."""
    from exnihilo import cosmos, pulsar
    from rei.solver import ab_ctx, language
    pulsar.profile('accelerated')
    st = contextlib.ExitStack()
    if 'd_nsort' not in cosmos.OPS:
        st.enter_context(language())
    if 'h_map' not in cosmos.HIGHER:
        st.enter_context(ab_ctx())
    with st:
        yield


def _probe_task():
    # outputs no program of the probe's size reaches: the enumeration runs to exactly n candidates
    return {'cases': [{'input': x, 'output': [997 * (i + 1) + 13 for i in range(len(x) + 3)]} for x in PROBE_TASK_INPUTS]}


def probe(n=10000):
    """Fixed enumeration workload: exactly n generated candidates. Returns timing, counts and a checksum."""
    from exnihilo.cosmos import dump
    from exnihilo.schedule import ResumableEnumerator
    with _search_contexts():
        task = _probe_task(); xs = [c['input'] for c in task['cases']]
        warm = ResumableEnumerator({'t': {'train': xs, 'probe': xs}}, ()); warm.run(0.0)   # pool built outside timing
        e = ResumableEnumerator({'t': {'train': xs, 'probe': xs}}, ()); e.run(0.0); e.arm(task)
        clk = Clock()
        found = e.slice(cands=n)
        t = clk.stop()
    digest = hashlib.sha256(dump([tr['program'] for tr in e.trials]).encode()).hexdigest()[:16]
    return {'kind': 'enum', 'n': n, 'generated': e.generated, 'trials': len(e.trials), 'found': found is not None,
            'checksum': digest, 'throughput': e.generated / t['wall'] if t['wall'] > 0 else None, **t}


_EXEC_PROGRAMS = None


def exec_probe(k=40000):
    """Fixed reference-interpreter workload: k cosmos.execute calls over the first programs the probe enumeration keeps."""
    global _EXEC_PROGRAMS
    from exnihilo.cosmos import dump, execute
    from exnihilo.schedule import ResumableEnumerator
    ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
    with _search_contexts():
        if _EXEC_PROGRAMS is None:
            task = _probe_task(); xs = [c['input'] for c in task['cases']]
            e = ResumableEnumerator({'t': {'train': xs, 'probe': xs}}, ()); e.run(0.0); e.arm(task); e.slice(cands=3000)
            _EXEC_PROGRAMS = [tr['program'] for tr in e.trials][:400]
        progs, xs = _EXEC_PROGRAMS, PROBE_TASK_INPUTS
        h = hashlib.sha256(); calls = 0
        clk = Clock()
        while calls < k:
            for p in progs:
                for x in xs:
                    try: out = dump(execute(p, x, {}))
                    except ERR as err: out = type(err).__name__
                    h.update(out.encode()); calls += 1
                    if calls >= k: break
                if calls >= k: break
        t = clk.stop()
    return {'kind': 'exec', 'n': k, 'programs': len(progs), 'checksum': h.hexdigest()[:16],
            'throughput': k / t['wall'] if t['wall'] > 0 else None, **t}


class WrongMachine(RuntimeError):
    pass


def require_cpu(expected, topo=None):
    """Stop before timed work unless the CPU model contains `expected` (e.g. 'EPYC 9654'). One instance type can deliver
    different CPU generations (CPU.16V.64G: Genoa 9654 and Milan 7B13 on 2026-12-19); runs are never pooled across them."""
    model = (topo or topology()).get('cpu_model') or ''
    if expected not in model:
        raise WrongMachine(f'CPU model {model!r} is not the declared {expected!r}: relaunch on a matching machine')
    return model


class ReducedLanguage(RuntimeError):
    pass


def missing_language():
    """Names of the scored language that the operator tables lack now: positional's index and window operators, REI's extras."""
    from exnihilo import cosmos
    from rei.solver import EXTRAS
    return [n for n in ('d_nsort', *EXTRAS) if n not in cosmos.OPS] + [n for n in ('e_mapi', 'e_mapw', 'e_filteri') if n not in cosmos.HIGHER]


def require_language():
    """Stop a measurement whose solves would run outside solver.language(), as PROCEDURE-WALL's and NC2-SCORE-COUNT's did
    (2026-12-22): Rei.solve works there too, but with fewer operators than any scoreboard. Call it right before the solves."""
    miss = missing_language()
    if miss:
        raise ReducedLanguage('operators missing: ' + ', '.join(miss) + '. Run the solves inside `with rei.solver.language():`')


def run_record(**extra):
    return {'topology': topology(), 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **extra}


if __name__ == '__main__':
    print(json.dumps({k: v for k, v in topology().items() if k != 'lscpu'}, indent=1, default=str)[:3000])
    for f in (probe, exec_probe):
        r = f(); print(f.__name__, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
