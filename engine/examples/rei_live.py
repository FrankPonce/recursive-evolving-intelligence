"""One developmental session of REI, the canonical lineage (design: docs/INVENTION_ENGINE.md 32.1, fixed first).

Loads HEAD of lineage/rei, rebuilds REI's acquired representations, lives through N tasks of an EH2 DEV pool, acquires
from its whole memory with 29.2's robust acquisition, records experiences (visible outcomes only), and commits one
checkpoint. Hidden-case scoring goes to the session report under results/, never into REI's state.

REI's taught library: EH2's conventional representations and identity (no oracle, decoy or random representation:
those are the evaluator's references and controls).

Usage: python examples/rei_live.py ENV OUT [--tasks 20] [--seed 23] [--secs 10] [--lineage lineage/rei]
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.lineage import Lineage, Mind  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a_run as R  # noqa: E402
import eh_basis as EB  # noqa: E402
import eh_lifecycle as LC  # noqa: E402
import eh_lifecycle2 as LC2  # noqa: E402
import eh_phases as EP  # noqa: E402
import eh_robust as RB  # noqa: E402
from exnihilo import reasoning  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402

PLAN = (('scheduled-v1', 0.5), ('typed-v1', 0.5))   # the fixed split of 40.1, used only if REI has been taught the interface


def halving_rei(org, task, order, T):
    """As eh_phases.halving, but the raw-search share goes through the shared reasoning interface (section 40)."""
    t0 = time.perf_counter(); left = lambda: T - (time.perf_counter() - t0)
    r = reasoning.solve(Genesis.load(org), task, L.RAW_FRACTION * T, plan=PLAN)
    actions = [{'peer': a['peer'], 'fits_visible': a['fits_visible'], 'cpu': a['cost']['cpu'], 'wall': a['cost']['wall']} for a in r['attempts']]
    if r['program'] is not None: return r['executor'], 'raw', actions
    for i, rep in enumerate(order):
        if left() <= 0: break
        share = left() if i == len(order) - 1 else left() / 2; t1 = time.perf_counter()
        fn = L.coded(org, task, rep, share); actions.append({'phase': rep.cid, 'fits_visible': fn is not None, 'wall': round(time.perf_counter() - t1, 3)})
        if fn is not None: return fn, rep.cid, actions
    return None, None, actions

LINEAGE = ROOT / 'lineage' / 'rei'; KIND = 'basis-representation'


def taught_library():
    lab = L.labels(R.lib().values())
    return [r for r in R.lib().values() if lab[r.cid]['name'].startswith('conv:') or lab[r.cid]['name'] == 'identity']


def rebuild(m):
    """Executable phases from REI's vocabulary, plus a restart check on its memory."""
    reps = {}; mem = memory(m); checks = {}
    for eid, e in m.active(KIND).items():
        rep = EB.BasisRep(f'acquired:{eid}', e['payload']['vectors']); rep.cid = eid; reps[eid] = rep
        enc = [x for x in mem if LC2.RB._encodes(rep, x)]
        checks[eid] = {'encodes_from_memory': len(enc), 'inliers_at_registration': e['payload']['inliers'],
                       'round_trip_ok': all(rep.D(rep.E(x)) == x for x in enc)}
    return reps, checks


def memory(m): return [o['value'] for o in m.r['experiences']['observations'] if LC._int_vec(o['value'])]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('env'); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=20)
    ap.add_argument('--seed', type=int, default=23); ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--lineage', default=str(LINEAGE), help='a copy for smoke tests; the canonical lineage by default'); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); L.install_null(); L.warm(); EB.SEARCH = 'exchange'
    lin = Lineage(a.lineage); parent = lin.head_name(); g = lin.current(); m = Mind(g); org = str(lin.cp / parent)
    session = f"s{sum(1 for h in lin.history() if h['event'] == 'experience-session') + 1}"
    lib = taught_library(); reps, restart = rebuild(m); rec = m.record()
    mem0 = len(m.r['experiences']['observations']); stats0 = json.dumps(rec.dump(), sort_keys=True)
    pool = R.pool_job(a.env); tasks, _ = P.draw(a.env, [o for o in pool[0] if o['part'] == 'dev'], a.tasks, a.seed, 'R')
    rows = []; acqs = []; cands = None

    def current():
        live = sorted(reps, key=lambda e: m.r['vocabulary'][e]['created']); return reps[live[-1]] if live else None

    portfolio = any('portfolio' in x['mechanism'] for x in m.r['architecture'])          # behaviour follows the lineage (32.3)
    interface = any('reasoning interface' in x['mechanism'] for x in m.r['architecture'])  # section 40
    if interface: reasoning.solve(Genesis.load(org), {'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}]}, 2.0, plan=PLAN)   # warm-up: pools built before any timed task

    def acquire_portfolio(k):
        live = list(reps); stats = rec.stats; latest = current()
        useless = bool(live) and all(stats.get(e, [0, 0])[1] >= 3 and rec.estimate(e) < 0.5 for e in live)
        trigger = 'usefulness' if useless else ('memory at session start' if k == 0 else 'scheduled')
        tried = [RB.basis_key(v['payload']['programs']) for v in m.r['vocabulary'].values() if v['kind'] == KIND]
        known = m.r['vocabulary'][latest.cid]['payload'].get('exceptions', []) if latest else []
        alts, r_ = RB.acquire_k(memory(m), LC.cands(), k=3, current=latest, known_exceptions=known, exclude=tried, force=useless, seed=k)
        m.spend('acquisition', r_['cpu']); reg = []
        for texts, vec, bits in alts:
            rep, why = LC2.register_robust(vec, r_, lib + list(reps.values()), None, 0); reg.append(why)
            if rep is None: continue
            eid = f"acq{1 + sum(1 for e in m.r['vocabulary'] if e.startswith('acq'))}"; rep.cid = eid; rep.name = f'acquired:{eid}'
            if len(reps) >= 3:
                worst = min(reps, key=lambda e: (rec.estimate(e), m.r['vocabulary'][e]['created'])); s_ = stats.get(worst, [0, 0])
                m.set_status(worst, 'archived', f'evicted for {eid}: entries {s_[1]}, successes {s_[0]}, estimate {round(rec.estimate(worst), 3)}'); reps.pop(worst)
            m.add_entry(eid, KIND, {'programs': texts, 'vectors': vec, 'inliers': len(r_['_inliers']), 'exceptions': r_['_exceptions'],
                                    'domain': f'integer lists of length {EB.NP} in the span of the programs, integer coordinates',
                                    'grammar': 'i, 1, 2, 3, +, -, *, // up to 9 nodes (taught)', 'code_length_bits': bits, 'trigger': trigger},
                        'acquired', 'development', {'session': session, 'env': a.env, 'before_task': k + 1, 'trigger': trigger}, {'cpu_acquire': r_['cpu']})
            reps[eid] = rep
        acqs.append({'before_task': k + 1, 'trigger': trigger, 'outcome': r_['outcome'], 'registration': reg,
                     **{kk: v for kk, v in r_.items() if kk in ('rank', 'exceptions', 'bases', 'cpu', 'distinct')}})

    for k, task in enumerate(tasks):
        if portfolio and (k in (5, 10, 15) or (k == 0 and memory(m))):
            acquire_portfolio(k)
        elif k in (5, 10, 15) or (k == 0 and memory(m)):
            cands = cands or LC.cands(); cur = current()
            known = m.r['vocabulary'][cur.cid]['payload'].get('exceptions', []) if cur else []
            vec, r_ = RB.acquire(memory(m), cands, current=cur, known_exceptions=known, gate=True, seed=k)
            m.spend('acquisition', r_['cpu']); outcome = r_['outcome']
            if vec is not None:
                eid = f"acq{1 + sum(1 for e in m.r['vocabulary'] if e.startswith('acq'))}"
                rep, outcome = LC2.register_robust(vec, r_, lib, cur, 0)
                if rep is not None:
                    rep.cid = eid; rep.name = f'acquired:{eid}'
                    m.add_entry(eid, KIND, {'programs': r_['basis'], 'vectors': vec, 'inliers': len(r_['_inliers']), 'exceptions': r_['_exceptions'],
                                            'domain': f'integer lists of length {EB.NP} in the span of the programs, integer coordinates',
                                            'grammar': 'i, 1, 2, 3, +, -, *, // up to 9 nodes (taught)', 'code_length_bits': r_['bits']},
                                'acquired', 'development', {'session': session, 'env': a.env, 'before_task': k + 1}, {'cpu_acquire': r_['cpu']})
                    if cur is not None: m.set_status(cur.cid, 'archived', f'replaced by {eid}'); reps.pop(cur.cid)
                    reps[eid] = rep
            acqs.append({'before_task': k + 1, 'outcome': outcome, **{kk: v for kk, v in r_.items() if kk in ('rank', 'exceptions', 'basis', 'cpu', 'distinct')}})
        cur = lib + list(reps.values()); names = {r.cid: r.name for r in cur}
        t0 = time.perf_counter(); c0 = time.process_time(); usable = [r for r in cur if L.admissible(r, task)]
        gain = {r.cid: EP.dl_gain(r, task) for r in usable}; usable = [r for r in usable if gain[r.cid] is not None]
        byid = {r.cid: r for r in usable}; order = [byid[c] for c in rec.order(list(byid), key=lambda c: -gain[c])]
        left = a.secs - (time.perf_counter() - t0); actions = None
        if interface and left > 0: fn, used, actions = halving_rei(org, task, order, left)
        else: fn, used = EP.halving(org, task, order, left) if left > 0 else (None, None)
        late = fn is not None and time.perf_counter() - t0 > a.secs * (1 + L.LATE_TOLERANCE)
        if late: fn = None; used = None
        rec.update([r.cid for r in order], used); m.spend('reasoning', time.process_time() - c0)
        if used in reps and m.r['vocabulary'][used]['status'] == 'provisional': m.set_status(used, 'active', f'first visible fit ({session}, task {k + 1})')
        vis = [v for c in task['cases'] for v in (c['input'], c['output'])]
        m.experience('development', f'eh2:{a.env}:{task["id"]}', vis, outcome={'visible_fit': fn is not None, 'used': names.get(used, used)},
                     objective='produce the output for each visible input (8 cases)' if interface else None, actions=actions)
        rows.append({'k': k, 'task': task['id'], 'used': names.get(used, used), 'visible_fit': fn is not None,
                     'hidden_valid': fn is not None and L.fits(fn, task['hidden'])})            # evaluator's scoring: report only
    m.save_record(rec)
    name = lin.commit(g, 'experience-session', {'session': session, 'env': a.env, 'tasks': a.tasks, 'draw_seed': a.seed,
                                                'acquired': [x for x in acqs if x['outcome'] == 'registered']}, parent=parent)
    summ = {'session': session, 'env': a.env, 'from_checkpoint': parent, 'to_checkpoint': name, 'restart_check': restart,
            'memory_observations_before': mem0, 'selfknowledge_loaded_equals_stored': stats0 == json.dumps(Mind(lin.load(parent)).record().dump(), sort_keys=True),
            'acquisitions': acqs, 'hidden_valid': sum(r['hidden_valid'] for r in rows), 'visible_fits': sum(r['visible_fit'] for r in rows), 'of': len(rows),
            'by_half': [sum(r['hidden_valid'] for r in rows[:len(rows) // 2]), sum(r['hidden_valid'] for r in rows[len(rows) // 2:])],
            'portfolio_taught': portfolio, 'interface_taught': interface,
            'vocabulary': {e: {'status': v['status'], 'provenance': v['provenance'], 'programs': v['payload'].get('programs'), 'trigger': v['payload'].get('trigger'),
                               'entries': rec.stats.get(e, [0, 0])[1], 'successes': rec.stats.get(e, [0, 0])[0], 'history': v['history']}
                           for e, v in Mind(lin.current()).r['vocabulary'].items()},
            'resources': Mind(lin.current()).r['resources'], 'stamp': pulsar.stamp(a.seed, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
