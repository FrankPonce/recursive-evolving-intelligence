"""SM-0 evaluator-side diagnostics (sm-0-proposal.md sections 5 and 6.3). Nothing here runs inside REI's solver.

1. induce   LANG-2b's shared body synthesizer `synthesize(rows, targets, grammar, budget)` (rei/induce.py, MBX branch,
            pinned commit below, loaded read-only from git) applied to the local constraints a state-machine task gives
            when the state is supervised:
              T   rows (s = previous state, x = action) -> next state; body read as d_head / d_last of [s0, s1, x]
              C1  rows (p = previous state, n = next state) -> action;  body read as d_nth(.,1) / d_last
            Grammars: 'I1' (LANG-2b's number grammar as frozen: + - * mod div abs, bodies <= 7) and 'I1+cond' (adds an
            equality indicator, binary min and max: a DIAGNOSTIC extension, not a proposal yet). The body is wrapped as
            e_scan2(pair(body, 0), input) (T) or e_scan2(pair(body, input_last), input) (C1) and checked in the kernel on the
            hidden and long-hidden cases. P and O give no rows (the intermediate states are latent): not applicable.
2. ident    Identifiability of the visible evidence for the latent formats P and O: the smallest machine consistent
            with the 8 visible cases, found by exact depth-first search over transition tables (states in order of first
            use, so each machine is found once up to relabeling), and whether the FIRST consistent machine (and every
            consistent machine, up to a cap) predicts the hidden cases. This bounds what any learner can do from this
            evidence and is the core of the latent-state-completion mechanism the proposal discusses.

    py -3.12 -I diag.py OUT_JSON
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT))
INDUCE_COMMIT = '17ad059'        # origin/claude/mbx-ii-proposal, last commit touching rei/induce.py (LANG-2b under v7)


def load_induce():
    src = subprocess.run(['git', '-C', str(ROOT), 'show', f'{INDUCE_COMMIT}:rei/induce.py'], capture_output=True, text=True,
                         check=True).stdout
    mod = types.ModuleType('induce_lang2b'); mod.__file__ = f'git:{INDUCE_COMMIT}:rei/induce.py'
    sys.modules['induce_lang2b'] = mod
    exec(compile(src, mod.__file__, 'exec'), mod.__dict__)
    return mod


# ---- 1. body induction from supervised rows ----------------------------------------------------------------------------
def induce_rows(task):
    fmt = task['sm']['format']
    rows, targ = [], []
    for c in task['cases']:
        if fmt == 'T':
            prev = [0] + c['output'][:-1]
            for s, x, y in zip(prev, c['input'], c['output']):
                rows.append({'s': s, 'x': x}); targ.append(y)
        elif fmt == 'C1':
            prev = [0] + c['input'][:-1]
            for p, n, y in zip(prev, c['input'], c['output']):
                rows.append({'p': p, 'n': n}); targ.append(y)
    return rows, targ


def grammar_for(ind, task, name):
    from rei.deduce import K
    I = ['input']
    if task['sm']['format'] == 'T':
        variables = [('s', ['d_head', I]), ('x', ['d_last', I])]
    else:
        variables = [('p', ['d_nth', I, K(1)]), ('n', ['d_last', I])]
    ops = tuple(ind.NUMBER_OPS)
    if name == 'I1+cond':
        Op = ind.Op
        ops += (Op('eq', 2, lambda a, b: int(a == b), True), Op('min2', 2, min, True), Op('max2', 2, max, True))
    return ind.Grammar(variables=variables, constants=list(range(0, 11)), ops=ops)


def to_rei(term):
    """Diagnostic ops to REI terms (eq -> d_ifn(equal(a, b), 1, 0); min2/max2 -> d_min/d_max(pair(a, b)))."""
    from rei.deduce import K
    if not isinstance(term, list) or not term or not isinstance(term[0], str):
        return term
    args = [to_rei(c) for c in term[1:]]
    if term[0] == 'eq':
        return ['d_ifn', ['equal', *args], K(1), K(0)]
    if term[0] == 'min2':
        return ['d_min', ['pair', *args]]
    if term[0] == 'max2':
        return ['d_max', ['pair', *args]]
    return [term[0], *args]


def run_induce(ind, task, gname, seconds=2.0):
    from rei.deduce import K
    from exnihilo.cosmos import execute, dump
    rows, targ = induce_rows(task)
    g = grammar_for(ind, task, gname)
    b = ind.Budget(deadline=time.perf_counter() + seconds)
    body = ind.synthesize(rows, targ, g, b)
    rec = {'grammar': gname, 'rows': len(rows), 'candidates': b.spent, 'body': body}
    if body is None:
        return rec
    rb = to_rei(body)
    I = ['input']
    p = ['e_scan2', ['pair', rb, K(0)], I] if task['sm']['format'] == 'T' else ['e_scan2', ['pair', rb, ['d_last', I]], I]

    def ok(cases):
        try:
            return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
        except Exception:  # noqa: BLE001
            return False
    rec.update(program=p, nodes=_n(p), visible_ok=ok(task['cases']), hidden_ok=ok(task['hidden']),
               long_ok=ok(task['sm']['hidden_long']))
    return rec


def _n(t):
    return 1 + sum(_n(c) for c in t[1:] if isinstance(c, list))


# ---- 2. identifiability of latent formats ------------------------------------------------------------------------------
def consistent_machines(cases, A, fmt, qmax=6, cap=200, node_cap=200000):
    """Machines (delta, lam) consistent with the visible cases, smallest state count first; states numbered in order of
    first use from 0, so relabelings are not repeated. P: lam is the identity on states (the output IS the final state,
    so labels are fixed by the data and states beyond the largest label are allowed but unlabeled). O: lam is searched.
    Returns (smallest Q, list of up to `cap` consistent machines at that Q, search nodes, exhausted)."""
    seqs = [(c['input'], c['output']) for c in cases]
    nodes = [0]
    for Q in range(1, qmax + 1):
        if fmt == 'P' and Q <= max(o[0] for _, o in seqs):
            continue
        found = []

        def check(delta, lam, used):
            # simulate as far as defined; return (ok, first undefined (s, a) or None)
            for a_seq, out in seqs:
                s = 0
                for i, a in enumerate(a_seq):
                    t = delta.get((s, a))
                    if t is None:
                        return True, (s, a)
                    s = t
                    if fmt == 'O':
                        lv = lam.get(s)
                        if lv is None:
                            return True, ('lam', s)
                        if lv != out[i]:
                            return False, None
                if fmt == 'P' and s != out[0]:
                    return False, None
            return True, None

        def dfs(delta, lam, used):
            nodes[0] += 1
            if nodes[0] > node_cap or len(found) >= cap:
                return
            ok, need = check(delta, lam, used)
            if not ok:
                return
            if need is None:
                found.append((dict(delta), dict(lam), used)); return
            if need[0] == 'lam':
                for v in (0, 1):
                    lam[need[1]] = v; dfs(delta, lam, used); del lam[need[1]]
                return
            for t in range(min(Q, used + 1)):          # an existing state or the next new one
                delta[need] = t
                dfs(delta, lam, max(used, t + 1))
                del delta[need]
        lam0 = {}
        if fmt == 'O':
            lam0 = {}
        dfs({}, lam0, 1 if fmt == 'O' else Q)          # P: labels are data, every label 0..Q-1 may be used
        if found:
            return Q, found, nodes[0], nodes[0] > node_cap
    return None, [], nodes[0], nodes[0] > node_cap


def predicts(mach, cases, fmt, A):
    delta, lam, _ = mach
    for c in cases:
        s, outs = 0, []
        for a in c['input']:
            s = delta.get((s, a))
            if s is None:
                return False
            if fmt == 'O':
                v = lam.get(s)
                if v is None:
                    return False
                outs.append(v)
        pred = [s] if fmt == 'P' else outs
        if pred != c['output']:
            return False
    return True


def run_ident(task):
    fmt, A = task['sm']['format'], task['sm']['A']
    Q, found, n, ex = consistent_machines(task['cases'], A, fmt)
    if not found:
        return {'Q_min': None, 'search_nodes': n, 'cap_hit': ex}
    gen = [predicts(m, task['hidden'], fmt, A) for m in found]
    return {'Q_min': Q, 'true_Q': task['sm']['Q'], 'consistent_at_Q_min': len(found), 'first_generalizes': gen[0],
            'all_generalize': all(gen), 'fraction_generalize': round(sum(gen) / len(gen), 3), 'search_nodes': n, 'cap_hit': ex}


def main():
    import tasks as TK
    from rei.solver import language, ab_ctx
    ind = load_induce()
    ts, _ = TK.dev_tasks()
    out = []
    with language(), ab_ctx():
        for t in ts:
            fmt = t['sm']['format']
            row = {'id': t['id'], 'format': fmt, 'level': t['level']}
            if fmt in ('T', 'C1'):
                row['induce'] = [run_induce(ind, t, g) for g in ('I1', 'I1+cond')]
            if fmt in ('P', 'O'):
                row['ident'] = run_ident(t)
            out.append(row)
            print(json.dumps({k: (v if k != 'induce' else [(r['grammar'], r.get('nodes'), r.get('hidden_ok'), r.get('long_ok')) for r in v]) for k, v in row.items()}), file=sys.stderr)
    Path(sys.argv[1]).write_text(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    main()
