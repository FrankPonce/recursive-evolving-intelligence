"""LESSONS-3 diagnosis 5 (PROPOSAL.md, "Diagnosis 5"; descriptive, the 80 are spent). diag4's ambiguity probe was not
valid for reach: exnihilo's enumerator keeps one program per behaviour on its training inputs, and it was trained on the
visible inputs only, so at most one fitting program could ever be seen. This file measures the same 22 gate-rejected
steps again, replaying SEEDED+H exactly up to each step:

  reach     the same enumerator (full table, the step's own pieces visible, 5 s of work) trained on the visible inputs
            PLUS the teacher's pool inputs, so programs that agree on the visible cases but differ on the pool stay apart.
            Reports how many programs fit the visible cases, whether any is exact on the hidden cases, whether the
            smallest is, and how many distinct behaviours the fitting ones show on the gate's inputs
  direct    the full SEEDED+H solver at the step's normal budget (10 s, one solve) on three case sets: the original 8;
            8 chosen from the teacher's pool (diverse and balanced); 16 chosen from the pool. For each: found, passes the
            gate's 40 cases, exact on the hidden cases
  sound     for every found program that passes the 40-case gate but is not exact: how many hidden cases fail, and how
            many of the failing inputs lie outside the envelope of the step's values under the concept's OWN generator
            (list lengths and number range), i.e. inputs that never occur in the step on generator inputs

The teacher's pool: the custodian's draw_hidden (wide inputs) with its own seed ('lesson-pool'), 200 concept inputs, run
through the witness to the step; inputs equal to any visible, hidden or gate input of the step are removed. The gate's
and hidden cases are never used to choose lesson cases.

Ids, flags and counts only. Also, for the not-stored step (M05): the type checker's message when it fails (a type, e.g.
"Int is not Seq[Int]"), and whether rei.lessons.keep_step (type-variable fallback) keeps it.

  python diag5.py run --material DIR --out DIR [--workers N]
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SL = HERE.parent / 'SMALLER-LESSONS'; L2 = HERE.parent / 'LESSONS-2'
for _p in (SL, L2, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
import diag2 as D2  # noqa: E402
import diag4 as D4  # noqa: E402,F401
import killtest as KT  # noqa: E402
import lessons3 as L3  # noqa: E402
import trace2 as T2  # noqa: E402

PROBE_SECS = 5.0
POOL_N = 200
PROBE_POOL = 24          # pool inputs the reach probe trains on (chosen like lesson cases); more makes each candidate slower
ENVELOPE_DRAWS = 30


class _Stop(BaseException):
    pass


# ---- pure parts -----------------------------------------------------------------------------------------------------------
def probe(vis, pool_inputs, hid, gate, secs=None, max_level=None, enumerator=None):
    """Programs that fit the visible cases, from an enumerator trained on visible + pool inputs (distinct behaviours on
    the pool keep them apart). Call inside the table the step searches. Returns a dict of counts."""
    from rei import solver
    from exnihilo import search
    xs = [c['input'] for c in vis] + list(pool_inputs)
    e = (enumerator or search.Enumerator)({'t': {'train': xs, 'probe': xs}})
    if max_level is not None:
        e.run(1e9, max_level=max_level)
    else:
        e.run(0.0); e.run(secs)
    cands = [['input']] + [t['program'] for t in e.trials]          # the input itself is level 0, never a trial
    fit = [q for q in cands if solver._fits(q, vis)]
    exact = [bool(hid) and solver._fits(p, hid) for p in fit]
    sigs = set()
    from exnihilo import cosmos
    for p in fit:
        try:
            sigs.add(KT._dump([cosmos.execute(p, c['input'], {}) for c in gate]))
        except Exception:  # noqa: BLE001
            sigs.add('err')
    return {'fitting': len(fit), 'any_exact': any(exact), 'smallest_exact': bool(exact and exact[0]),
            'gate_behaviours': len(sigs), 'fitting_programs': fit}


def choose(pool, n):
    """n lesson cases from the teacher's pool: the empty input if present, then for yes/no outputs alternate the two
    answers, otherwise prefer new outputs; ties broken by new lengths and extreme numbers. Deterministic."""
    d = KT._dump
    left = sorted(pool, key=lambda c: d(c['input'])); out = []
    seen_out, seen_len = set(), set()
    nums = lambda v: [x for x in _flat(v) if isinstance(x, (int, float)) and not isinstance(x, bool)]  # noqa: E731
    empties = [c for c in left if c['input'] == []]
    if empties:
        out.append(empties[0]); left.remove(empties[0]); seen_out.add(d(empties[0]['output']))
    boolean = bool(pool) and all(isinstance(c['output'], bool) for c in pool)
    while left and len(out) < n:
        want = None
        if boolean:
            t = sum(1 for c in out if c['output'] is True); f = len(out) - t
            want = t <= f
        def score(c):
            ln = len(c['input']) if isinstance(c['input'], list) else -1
            ns = nums(c['input'])
            return ((want is not None and c['output'] is want),
                    d(c['output']) not in seen_out, ln not in seen_len, max([abs(x) for x in ns], default=0))
        best = max(left, key=score)
        out.append(best); left.remove(best)
        seen_out.add(d(best['output'])); seen_len.add(len(best['input']) if isinstance(best['input'], list) else -1)
    return out


def _flat(v):
    if isinstance(v, list):
        for e in v:
            yield from _flat(e)
    else:
        yield v


def envelope(values):
    """(min length, max length, min number, max number) over step values (None where not applicable)."""
    ls = [len(v) for v in values if isinstance(v, list)]
    ns = [x for v in values for x in _flat(v) if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return (min(ls) if ls else None, max(ls) if ls else None, min(ns) if ns else None, max(ns) if ns else None)


def outside(v, env):
    lo_l, hi_l, lo_n, hi_n = env
    if isinstance(v, list) and lo_l is not None and not lo_l <= len(v) <= hi_l:
        return True
    ns = [x for x in _flat(v) if isinstance(x, (int, float)) and not isinstance(x, bool)]
    return lo_n is not None and any(not lo_n <= x <= hi_n for x in ns)


# ---- the job --------------------------------------------------------------------------------------------------------------
def step_pool(spec, c, w, st, steps, higher, ex, hr, exclude):
    """The teacher's pool for a step: wide concept inputs (own seed), run through the witness to the step."""
    concepts, mods = KT.load(spec); m = mods[c['module']]; sid = c.get('source_id', c['id'])
    xs = [x for x, _, _ in m.draw_hidden(sid, random.Random(KT._seed(c['id'], 'lesson-pool')), n=POOL_N, exclude=[])]
    vals = KT.scope_inputs(w, st['scope'], xs, ex, hr, higher)
    sub = KT.at(w, st['path']); out, seen = [], set(exclude)
    for v in vals:
        k = KT._dump(v)
        if k in seen:
            continue
        try:
            y = ex(sub, v)
        except Exception:  # noqa: BLE001
            continue
        seen.add(k); out.append({'input': v, 'output': y})
    return out


def generator_envelope(spec, c, w, st, higher, ex, hr):
    concepts, mods = KT.load(spec); m = mods[c['module']]; sid = c.get('source_id', c['id'])
    xs = []
    for k in range(ENVELOPE_DRAWS):
        xs += [x for x, _ in m.draw(sid, random.Random(KT._seed(c['id'], 'envelope', k)))]
    return envelope(KT.scope_inputs(w, st['scope'], xs, ex, hr, higher))


def job(args):
    spec, cid, k_target, i_target, cls = args
    S = KT._stones()
    from rei import lessons as LS, seqtypes as ST, solver, taught
    from exnihilo import cosmos
    out = {'id': cid, 'class': cls}
    concepts, _ = KT.load(spec); c = next(x for x in concepts if x['id'] == cid)
    ctx = {}
    real_learn, real_keep = KT.learn, KT.keep_step
    calls = [0]

    def prepare():
        if ctx:
            return
        with solver.ab_ctx():
            w = c['witnesses'][0]; higher = set(cosmos.HIGHER)
            ex = lambda p, x: cosmos.execute(KT.expand(p), x, {})       # noqa: E731
            hr = lambda name: cosmos.HIGHER[name][4]                    # noqa: E731
            steps = KT.cut(w, higher); st = steps[i_target]
            ctx.update(w=w, st=st, steps=steps, higher=higher, ex=ex, hr=hr)
            ctx['env'] = generator_envelope(spec, c, w, st, higher, ex, hr)

    def learn(rei, S_, vis, hid, g1, g2, secs, relearn):
        k = calls[0]; calls[0] += 1
        if k != k_target:
            return real_learn(rei, S_, vis, hid, g1, g2, secs, relearn)
        try:
            return measure(rei, S_, vis, hid, g1, g2, secs, relearn)
        except _Stop:
            raise
        except Exception as e:  # noqa: BLE001  (lessons3.chain would swallow it: record type and place, then stop)
            out['measure_error'] = D2.error_label(e)
            raise _Stop

    def measure(rei, S_, vis, hid, g1, g2, secs, relearn):
        prepare()
        gate = g1 + g2
        with solver.ab_ctx():
            excl = {KT._dump(x['input']) for x in vis + hid + gate}
            pool = step_pool(spec, c, ctx['w'], ctx['st'], ctx['steps'], ctx['higher'], ctx['ex'], ctx['hr'], excl)
        out['pool'] = len(pool)
        p, rec, spent, cases = real_learn(rei, S_, vis, hid, g1, g2, secs, relearn)
        out['plain'] = {'found': rec['found'], 'gate': rec['gate_pass'], 'exact': rec['hidden_exact']}
        if cls == 'passed the gate, not stored':
            ctx['store_cases'] = cases
            return p, rec, spent, cases
        procs = set(taught.VISIBLE[0])
        from rei import work as W
        m = W.Meter()
        with W.work_mode(m), solver.ab_ctx(), LS._store_hidden_except(procs), rei._named():
            pr = probe(vis, [x['input'] for x in choose(pool, PROBE_POOL)], hid, gate, secs=PROBE_SECS)
        fit = pr.pop('fitting_programs'); out['reach'] = dict(pr, work=round(m.units() / W.SCALE, 2))
        sound = []
        sets = {'original8': vis, 'pool8': choose(pool, 8), 'pool16': choose(pool, 16)}
        out['direct'] = {}
        for name, cs in sets.items():
            if len(cs) < min(8, len(vis)):
                out['direct'][name] = {'skipped': 'pool too small', 'n': len(cs)}; continue
            r, s = S_.solve(rei, cs, secs)
            f = r.get('program') is not None
            g = bool(f and S_.ok(r, gate)); x = bool(f and S_.ok(r, hid))
            out['direct'][name] = {'n': len(cs), 'found': f, 'gate40': g, 'exact': x, 'spent': round(s, 2)}
            if f and g and not x:
                bad = [h for h in hid if not S_.ok(r, [h])]
                sound.append({'set': name, 'hidden_failing': len(bad), 'hidden': len(hid),
                              'failing_outside_generator_envelope': sum(outside(h['input'], ctx['env']) for h in bad)})
        out['sound'] = sound
        out['visible_outside_generator_envelope'] = sum(outside(v['input'], ctx['env']) for v in vis)
        out['gate_outside_generator_envelope'] = sum(outside(v['input'], ctx['env']) for v in gate)
        raise _Stop

    def keep_step(rei, p, cases):
        if 'store_cases' in ctx:
            try:
                try:
                    ST.infer_types(cases); msg = None
                except Exception as e:  # noqa: BLE001
                    msg = f'{type(e).__name__}: {str(e)[:80]}'
                label_old, _ = real_keep(rei, p, cases)
                import types as _t
                probe_rei = _t.SimpleNamespace(library=list(rei.library), learned_procedures={}, procedures={})
                label_new, _ = LS.keep_step(probe_rei, p, cases)
                out['store'] = {'type_error': msg, 'old_label': label_old, 'new_label': label_new}
            except Exception as e:  # noqa: BLE001
                out['measure_error'] = D2.error_label(e)
            raise _Stop
        return real_keep(rei, p, cases)
    KT.learn, KT.keep_step = learn, keep_step
    try:
        r = L3.chain((spec, cid, 'SEEDED+H', L3.SECS, L3.RELEARN))
        if 'error' in r and 'plain' not in out:
            out['error'] = r['error']
        if calls[0] <= k_target:                     # the chain ended before the target step was asked
            out['measure_error'] = f'target step not reached ({calls[0]} steps asked)'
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
            out.append((r['id'], taught_steps.index(t['i']), t['i'], cls))
    return out


def measured(r):
    """Does a target row hold its measurement?"""
    if 'measure_error' in r or 'error' in r:
        return False
    if r['class'] == 'passed the gate, not stored':
        return 'store' in r
    return all(k in r for k in ('pool', 'plain', 'reach', 'direct'))


def decide(rows):
    """PROPOSAL.md's numeric rule (ffa4349) applied to diag5: reachable = an exact program found by the reach probe or
    by any direct test; outside = a gate input outside the visible lengths, numbers, or empty-list (diag4's measure).
    NO DECISION if any target row lacks its measurement, or if no step was measured (dg5 at a23567c measured nothing)."""
    missing = [r['id'] for r in rows if not measured(r)]
    if missing or not rows:
        return {'n': 0, 'decision': 'NO DECISION (rows without measurement)', 'missing': missing}
    g = [r for r in rows if r['class'] == 'found, rejected by the gate' and 'plain' in r]
    rep = [r for r in g if r['plain']['found'] and not r['plain']['gate']]
    n = len(rep)
    if n == 0:
        return {'n': 0, 'decision': 'NO DECISION (no step measured)'}
    if len(g) - n > 2:
        return {'n': n, 'decision': 'NO DECISION (replay unreliable)'}
    reach = [r for r in rep if r.get('reach', {}).get('any_exact') or any(v.get('exact') for v in r.get('direct', {}).values())]
    both = [r for r in reach if r.get('outside_diag4')]
    dec = 'CASE SELECTION' if len(both) >= n / 2 else 'ROUTE' if len(reach) <= n / 4 else 'MIXED'
    return {'n': n, 'reachable': len(reach), 'reachable_and_outside': len(both), 'decision': dec}


def summarize(rows):
    g = [r for r in rows if r['class'] == 'found, rejected by the gate' and 'direct' in r]
    C = collections.Counter
    s = {'targets': len(rows), 'errors': dict(C(r.get('error') or r.get('measure_error') for r in rows if 'error' in r or 'measure_error' in r)),
         'decision': decide(rows),
         'reach_any_exact': sum(r['reach']['any_exact'] for r in g), 'reach_smallest_exact': sum(r['reach']['smallest_exact'] for r in g),
         'reach_fitting': sorted(r['reach']['fitting'] for r in g),
         'direct': {name: {f: sum(bool(r['direct'].get(name, {}).get(f)) for r in g) for f in ('found', 'gate40', 'exact')}
                    for name in ('original8', 'pool8', 'pool16')},
         'direct_skipped': dict(C(name for r in g for name, v in r['direct'].items() if 'skipped' in v)),
         'sound_cases': sum(len(r['sound']) for r in g),
         'sound_failing_outside_envelope': sum(x['failing_outside_generator_envelope'] for r in g for x in r['sound']),
         'sound_failing_total': sum(x['hidden_failing'] for r in g for x in r['sound']),
         'visible_outside_envelope_steps': sum(r['visible_outside_generator_envelope'] > 0 for r in g),
         'gate_outside_envelope_steps': sum(r['gate_outside_generator_envelope'] > 0 for r in g),
         'pool_sizes': sorted(r.get('pool', 0) for r in g),
         'store': [r.get('store') for r in rows if r['class'] == 'passed the gate, not stored']}
    return s


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tr = [json.loads(l) for l in Path(a.trace).read_text(encoding='utf-8').splitlines() if l.strip()]
    d4 = {}
    if a.diag4 and Path(a.diag4).exists():
        d4 = {r['id']: r for r in (json.loads(l) for l in Path(a.diag4).read_text(encoding='utf-8').splitlines() if l.strip())}
    tg = targets(tr)
    if a.first:                                       # the script's check: one real gate-rejected target step first
        tg = [t for t in tg if t[3] == 'found, rejected by the gate'][:1]
    rows = KT._pool(job, [(a.material, cid, k, i, cls) for cid, k, i, cls in tg], a.workers)
    for r in rows:                                   # diag4's 'outside' measure, recorded per step there
        cs = d4.get(r['id'], {}).get('cases', {})
        r['outside_diag4'] = bool(cs.get('gate_len_outside', 0) > 0 or cs.get('gate_inputs_outside_range', 0) > 0
                                  or cs.get('empty_in_gate_not_visible'))
    rows.sort(key=lambda r: r['id'])
    (out / 'diag5.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8')
    s = summarize(rows)
    (out / 'diag5-summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(json.dumps(s))
    if s['errors'] or s['decision']['decision'].startswith('NO DECISION'):
        print('harness fault or no decision: ' + s['decision']['decision']); sys.exit(2)


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run'); r.add_argument('--material', required=True); r.add_argument('--out', required=True)
    r.add_argument('--workers', type=int, default=1)
    r.add_argument('--trace', default=str(HERE / 'results' / 'trace' / 'trace.jsonl'))
    r.add_argument('--diag4', default=str(HERE / 'results' / 'diag4' / 'diag4.jsonl'))
    r.add_argument('--first', action='store_true', help='measure only the first target (a check before the full run)')
    a = ap.parse_args(argv)
    {'run': cmd_run}[a.cmd](a)


if __name__ == '__main__':
    main(sys.argv[1:])
