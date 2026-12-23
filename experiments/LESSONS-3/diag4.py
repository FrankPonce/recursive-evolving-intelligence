"""LESSONS-3 diagnosis 4 (PROPOSAL.md; descriptive, the 80 are spent for development). For each concept SEEDED+H missed
whose first failure was a gate rejection (22) or "passed the gate, not stored" (1), replay the SEEDED+H chain exactly up
to that step (lessons3.chain, the same arguments) and, at the step, measure:

  cases      visible: count, distinct inputs and outputs, constant output, yes/no balance; how far the gate's inputs lie
             outside the visible ones (list lengths, number range, the empty list)
  plain      the kill-test gate again (must reproduce the rejection)
  retry      counterexample rounds WITHOUT the lesson search: the gate's 40 cases split into 4 new sets of 10; per round:
             budget given, found, the new program differs from the last, passes its new set, exact on hidden
  ambiguity  a forward enumeration over the full table with the step's own pieces visible, 5 s of work: how many
             programs fit the visible cases, how many distinct behaviours they show on the gate's inputs, whether any
             fitting program is exact on the hidden cases (a right program reachable at small size), and whether the
             smallest fitting one is
  store      for the not-stored step: keep_step's label and the operators of the found program missing from
             rei/taught.py's tables

Ids, flags and counts only (operator names are REI vocabulary). The chain stops after the measured step.

  python diag4.py run --material DIR --out DIR [--workers N]
"""
from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'; L2 = HERE.parent / 'LESSONS-2'
for _p in (SL, L2, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import killtest as KT  # noqa: E402
import lessons3 as L3  # noqa: E402
import trace2 as T2  # noqa: E402

PROBE_SECS = 5.0


class _Stop(BaseException):                        # passes through the chain's step-error handler
    pass


def _len(v):
    return len(v) if isinstance(v, list) else None


def _nums(v, out):
    if isinstance(v, bool):
        return
    if isinstance(v, (int, float)):
        out.append(v)
    elif isinstance(v, list):
        for e in v:
            _nums(e, out)


def case_stats(vis, gate, hid):
    """Pure: statistics of the visible cases and of the gate's inputs against them."""
    d = KT._dump
    outs = [c['output'] for c in vis]
    s = {'n_visible': len(vis), 'distinct_inputs': len({d(c['input']) for c in vis}),
         'distinct_outputs': len({d(o) for o in outs}), 'constant_output': len({d(o) for o in outs}) <= 1}
    if outs and all(isinstance(o, bool) for o in outs):
        s['true'] = sum(outs); s['false'] = len(outs) - sum(outs)
        g = [c['output'] for c in gate if isinstance(c['output'], bool)]
        s['gate_true'] = sum(g); s['gate_false'] = len(g) - sum(g)
    vl = [x for x in (_len(c['input']) for c in vis) if x is not None]
    gl = [x for x in (_len(c['input']) for c in gate) if x is not None]
    if vl and gl:
        s['visible_len'] = [min(vl), max(vl)]; s['gate_len'] = [min(gl), max(gl)]
        s['gate_len_outside'] = sum(x < min(vl) or x > max(vl) for x in gl)
        s['empty_in_gate_not_visible'] = (0 in gl) and (0 not in vl)
    vn = []; [_nums(c['input'], vn) for c in vis]
    if vn:
        lo, hi = min(vn), max(vn); out = 0
        for c in gate:
            g = []; _nums(c['input'], g)
            out += any(x < lo or x > hi for x in g)
        s['visible_range'] = [lo, hi]; s['gate_inputs_outside_range'] = out
    s['n_gate'] = len(gate)
    return s


def retry_log(rei, S, vis, hid, gates, total):
    """B without A, logged per round."""
    rounds = []; cases = list(vis); spent = 0.0
    r, s0 = S.solve(rei, cases, total * 2 / 3); spent += s0; last = r.get('program')
    for k, g in enumerate(gates):
        if r.get('program') is None:
            break
        ok = S.ok(r, g)
        if ok:
            rounds.append({'round': k, 'passed': True, 'exact': bool(S.ok(r, hid))})
            break
        left = total - spent; rl = len(gates) - 1 - k
        if rl <= 0 or left < 0.5:
            rounds.append({'round': k, 'passed': False, 'stop': 'budget' if left < 0.5 else 'rounds'})
            break
        bad = [c for c in g if not S.ok(r, [c])]
        cases = cases + bad
        r, s = S.solve(rei, cases, left / rl); spent += s
        p = r.get('program')
        rounds.append({'round': k, 'passed': False, 'budget': round(left / rl, 2), 'added': len(bad), 'found': p is not None,
                       'new_program': p is not None and KT._dump(p) != KT._dump(last)})
        last = p if p is not None else last
    return {'rounds': rounds, 'n_rounds': sum(1 for x in rounds if 'found' in x),
            'kept': any(x.get('passed') for x in rounds), 'kept_exact': any(x.get('passed') and x.get('exact') for x in rounds),
            'spent': round(spent, 2)}


def ambiguity(rei, vis, hid, gate, procs, secs):
    from rei import lessons as LS, solver, work as W
    from exnihilo import search
    m = W.Meter()
    with W.work_mode(m), solver.ab_ctx(), LS._store_hidden_except(procs), rei._named():
        xs = [c['input'] for c in vis]
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(secs)
        fit = [t['program'] for t in e.trials if solver._fits(t['program'], vis)]
        sigs = set(); exact = []
        for p in fit:
            try:
                sigs.add(KT._dump([cosmos_exec(p, c['input']) for c in gate]))
            except Exception:  # noqa: BLE001
                sigs.add('err')
            exact.append(bool(solver._fits(p, hid)))
    return {'fitting': len(fit), 'gate_behaviours': len(sigs), 'any_exact': any(exact),
            'smallest_exact': bool(exact and exact[0]), 'work': round(m.units() / W.SCALE, 2)}


def cosmos_exec(p, x):
    from exnihilo import cosmos
    return cosmos.execute(p, x, {})


def job(args):
    spec, cid, k_target, cls = args
    S = KT._stones()
    from rei import taught
    out = {'id': cid, 'class': cls}
    real_learn, real_keep = KT.learn, KT.keep_step
    calls = [0]; state = {}

    def learn(rei, S_, vis, hid, g1, g2, secs, relearn):
        k = calls[0]; calls[0] += 1
        if k != k_target:
            return real_learn(rei, S_, vis, hid, g1, g2, secs, relearn)
        gate = g1 + g2
        out['cases'] = case_stats(vis, gate, hid)
        p, rec, spent, cases = real_learn(rei, S_, vis, hid, g1, g2, secs, relearn)
        out['plain'] = {'found': rec['found'], 'gate': rec['gate_pass'], 'exact': rec['hidden_exact'], 'spent': round(spent, 2)}
        if cls == 'found, rejected by the gate':
            out['retry'] = retry_log(rei, S_, vis, hid, [gate[i:i + 10] for i in range(0, 40, 10)], secs + relearn)
            out['ambiguity'] = ambiguity(rei, vis, hid, gate, set(taught.VISIBLE[0]), PROBE_SECS)
            raise _Stop
        state['measure_store'] = True
        return p, rec, spent, cases

    def keep_step(rei, p, cases):
        label, name = real_keep(rei, p, cases)
        if state.get('measure_store'):
            ops, higher = taught.tables()
            out['store'] = {'label': label, 'missing_from_tables': sorted(n for n in KT.ops_in(p)
                                                                         if n not in ops and n not in higher and n != 'input'
                                                                         and not n.startswith(('d_l', 'd_t')))}
            raise _Stop
        return label, name
    KT.learn, KT.keep_step = learn, keep_step
    try:
        r = L3.chain((spec, cid, 'SEEDED+H', L3.SECS, L3.RELEARN))
        if 'error' in r and 'cases' not in out:
            out['error'] = r['error']
    except _Stop:
        pass
    finally:
        KT.learn, KT.keep_step = real_learn, real_keep
    return out


def targets(trace_rows):
    out = []
    for r in trace_rows:
        if r['arm'] != 'SEEDED+H' or r.get('acquired'):
            continue
        cls, t = T2.first_failure(r)
        if cls in ('found, rejected by the gate', 'passed the gate, not stored'):
            taught_steps = [x['i'] for x in r['trace'] if 'skip' not in x]
            out.append((r['id'], taught_steps.index(t['i']), cls))
    return out


def summarize(rows):
    g = [r for r in rows if r['class'] == 'found, rejected by the gate' and 'retry' in r]
    c = collections.Counter
    s = {'targets': len(rows), 'errors': c(r['error'] for r in rows if 'error' in r),
         'plain_reproduced_rejection': sum(r['plain']['found'] and not r['plain']['gate'] for r in g),
         'retry_kept': sum(r['retry']['kept'] for r in g), 'retry_kept_exact': sum(r['retry']['kept_exact'] for r in g),
         'retry_rounds': c(r['retry']['n_rounds'] for r in g),
         'retry_round_outcomes': c(('found' if x.get('found') else 'not found') + (' new' if x.get('new_program') else '')
                                   for r in g for x in r['retry']['rounds'] if 'found' in x),
         'retry_stops': c(x.get('stop') for r in g for x in r['retry']['rounds'] if 'stop' in x),
         'ambiguity_any_exact': sum(r['ambiguity']['any_exact'] for r in g),
         'ambiguity_smallest_exact': sum(r['ambiguity']['smallest_exact'] for r in g),
         'ambiguity_fitting': sorted(r['ambiguity']['fitting'] for r in g),
         'ambiguity_gate_behaviours': sorted(r['ambiguity']['gate_behaviours'] for r in g),
         'cases_constant_output': sum(r['cases']['constant_output'] for r in g),
         'cases_bool_one_class': sum(('true' in r['cases']) and min(r['cases']['true'], r['cases']['false']) == 0 for r in g),
         'cases_bool_minority_le2': sum(('true' in r['cases']) and min(r['cases']['true'], r['cases']['false']) <= 2 for r in g),
         'cases_distinct_outputs': sorted(r['cases']['distinct_outputs'] for r in g),
         'cases_gate_len_outside': sum(r['cases'].get('gate_len_outside', 0) > 0 for r in g),
         'cases_gate_range_outside': sum(r['cases'].get('gate_inputs_outside_range', 0) > 0 for r in g),
         'cases_empty_only_in_gate': sum(bool(r['cases'].get('empty_in_gate_not_visible')) for r in g),
         'store': [r.get('store') for r in rows if r['class'] == 'passed the gate, not stored']}
    return {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in s.items()}


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in Path(a.trace).read_text(encoding='utf-8').splitlines() if l.strip()]
    rows = KT._pool(job, [(a.material, cid, k, cls) for cid, k, cls in targets(tr)], a.workers)
    rows.sort(key=lambda r: r['id'])
    (out / 'diag4.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    s = summarize(rows)
    (out / 'diag4-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors']:
        print('harness fault: errors'); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1); r.add_argument('--trace', default=str(HERE / 'results' / 'trace' / 'trace.jsonl'))
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
