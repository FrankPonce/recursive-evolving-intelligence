"""Strong exploration baseline: typed bottom-up enumeration with observational equivalence (classic synthesis).

Per root, programs are built by size from smaller ones (unary and binary base operators), and a program is kept only if
its outputs on the root's training inputs are new (observational equivalence; failures count as a value). Behaviour
discovered = kept programs. No task is read during enumeration. Roots are interleaved so every root gets time.
Produces a pseudo-state compatible with cosmos.task_witnesses and exnihilo.profiler.

Used as a baseline (Codex review, D5): if plain bottom-up enumeration finds as many behaviours and tasks per second as
EX NIHILO, the engine's proposal mechanism is not where its advantage lies.
"""
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo.cosmos import OPS, IDENT, infer, dump, digest, kind, outputs, redundant  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


def enumerate_roots(cases, seconds, max_ops=8):
    t0 = time.perf_counter(); worlds = {}; trials = []; levels = {}; seen = {}
    for r, v in sorted(cases.items()):
        worlds[r] = {'root': r, 'recipe': [], 'kind': kind(v['train'][0]), 'depth': 0, 'train': v['train']}
        out = outputs(IDENT, v['train']); seen[r] = {dump(out)}; levels[r] = {0: [(IDENT, worlds[r]['kind'])]}
    unary = [(op, ins, o) for op, (ins, o, _) in sorted(OPS.items()) if len(ins) == 1]
    binary = [(op, ins, o) for op, (ins, o, _) in sorted(OPS.items()) if len(ins) == 2]
    n = 0; level = 1
    gens = {r: None for r in worlds}

    def gen(r, size_):
        lv = levels[r]
        for op, ins, o in unary:
            for p, k in lv.get(size_ - 1, []):
                if ins[0] in ('*', k): yield [op, p]
        for op, ins, o in binary:
            for a in range(size_ - 1):
                for p, k in lv.get(a, []):
                    if ins[0] not in ('*', k): continue
                    for q, k2 in lv.get(size_ - 1 - a, []):
                        if ins[1] in ('*', k2): yield [op, p, q]
    while level <= max_ops and time.perf_counter() - t0 < seconds:
        for r in sorted(worlds): gens[r] = gen(r, level)
        live = set(worlds)
        while live and time.perf_counter() - t0 < seconds:
            for r in sorted(live):
                for _ in range(50):
                    try: q = next(gens[r])
                    except StopIteration: live.discard(r); break
                    if redundant(q): continue
                    try: k = infer(q, worlds[r]['kind'], {})
                    except ValueError: continue
                    out = outputs(q, worlds[r]['train']); n += 1
                    key = dump(out); is_new = key not in seen[r]
                    ok = not any(isinstance(x, dict) and x.get('__undefined__') for x in out)
                    trials.append({'trial': n, 'world': r, 'program': q, 'ok': ok, 'novel': is_new and ok and len({dump(x) for x in out}) > 1,
                                   'signature': digest(out), 'work': {'units': 1}, 'error': None if ok else 'undefined'})
                    if is_new: seen[r].add(key); levels[r].setdefault(level, []).append((q, k))
                if time.perf_counter() - t0 >= seconds: break
        level += 1
    return {'seed': 0, 'trial': n, 'worlds': worlds, 'lib': {}, 'trials': trials, 'levels_done': level - 1}
