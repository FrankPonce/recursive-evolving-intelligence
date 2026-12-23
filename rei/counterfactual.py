"""OBSERVATORY-1 P3: counterfactual replay. Re-solve one task in isolation under a changed condition and report what
changed in REI's reasoning, never touching her living lineage.

    from rei import counterfactual as CF
    report = CF.replay(task, [{'name': 'no specialist', 'extras': ('NO_SPECIALIST',)},
                              {'name': 'half budget', 'allowance': 5.0},
                              {'name': 'without memory X', 'suppress_memory': 'mem-id-or-program-dump'},
                              {'name': 'other snapshot', 'snapshot': 'path/to/rei.pickle'},
                              {'name': 'activation', 'attrs': {'activation': 'bounded'}}], seconds=10.0)

Each run (the baseline first, then every variant) builds a FRESH experimental Rei: a fork of the fixed checkpoint, or a
copy of the given snapshot. A persistent Rei is refused, so nothing is committed anywhere. The run solves in exam()
(learning off) under its own work meter, recorded at `level` by rei/observe.py. Variants:
  allowance         another work budget (seconds of reference work)
  extras            single-shot profile extras, e.g. ('NO_SPECIALIST',) disables the routed specialist, ('NO_MH2V',)
                    removes MH2V selection, ('MH2',) Occam selection instead of the verifier
  suppress_memory   semantic memory entries (vocabulary ids, or program dumps) archived on the fork only
  snapshot          an alternative knowledge snapshot: a pickled Rei, {'rei': Rei}, or a Rei object (deep-copied)
  attrs             attributes set on the fork (activation, retention, relevance, topk, ...)
Report per run: program, via, found, units, strategies started (source and found), MH2 selection, the number of events,
and the differences from the baseline. Visible cases only: the task passed in must not contain hidden cases.
"""
from __future__ import annotations

import copy
import pickle

from rei import engine as _engine  # noqa: F401
from exnihilo.cosmos import dump  # noqa: E402


def _fresh(snapshot=None, mode='single-shot'):
    from rei.solver import Rei
    if snapshot is None:
        r = Rei(mode=mode)
    elif isinstance(snapshot, (str, bytes)) and not isinstance(snapshot, bytes):
        with open(snapshot, 'rb') as f:
            obj = pickle.load(f)
        r = obj['rei'] if isinstance(obj, dict) else obj
    else:
        r = copy.deepcopy(snapshot['rei'] if isinstance(snapshot, dict) else snapshot)
    if getattr(r, 'persistent', False):
        raise ValueError('counterfactual replay never runs on the living lineage (persistent Rei refused)')
    return r


def _suppress(rei, keys):
    voc = (rei.g.state.get('rei') or {}).get('vocabulary') or {}
    hit = []
    for eid, e in voc.items():
        prog = (e.get('payload') or {}).get('program')
        if eid in keys or (prog is not None and dump(prog) in keys):
            e['status'] = 'archived'; hit.append(eid)
    return hit


def _summ(r, m, evs):
    strategies = [(e['source'], e['outputs'].get('found')) for e in evs if e['kind'] == 'STRATEGY_FINISHED']
    sel = [e['outputs'] for e in evs if e['kind'] == 'CANDIDATE_SELECTED' and e['mechanism'] == 'rei.multihyp.select_mh2']
    p = r.get('program')
    return {'program': dump(p) if p is not None else None, 'via': r.get('via'), 'found': p is not None,
            'units': m.units(), 'strategies': strategies, 'mh2_selection': sel[-1] if sel else None, 'events': len(evs)}


def replay(task, variants, seconds=10.0, level='DETAILED', mode='single-shot'):
    from rei import observe, work as W
    from rei.solver import language
    task = {'cases': [{'input': c['input'], 'output': c['output']} for c in task['cases']]}   # visible only
    runs = [{'name': 'baseline'}] + list(variants)
    out = []
    for v in runs:
        rei = _fresh(v.get('snapshot'), mode)
        for k, val in (v.get('attrs') or {}).items():
            setattr(rei, k, val)
        if v.get('extras') is not None:
            rei.ss_extras = tuple(v['extras'])
        suppressed = _suppress(rei, set(v['suppress_memory'] if isinstance(v.get('suppress_memory'), (list, tuple, set))
                                        else [v['suppress_memory']])) if v.get('suppress_memory') else []
        m = W.Meter()
        with language(), observe.recording(level) as evs:
            with W.work_mode(m), rei.exam():
                r = rei.solve(task, v.get('allowance', seconds))
            evs = list(evs)
        s = _summ(r, m, evs)
        s.update(name=v.get('name'), suppressed=suppressed)
        out.append(s)
    base = out[0]
    for s in out[1:]:
        s['changed'] = {k: (base[k], s[k]) for k in ('program', 'via', 'found') if s[k] != base[k]}
        s['strategies_added'] = [x for x in s['strategies'] if x not in base['strategies']]
        s['strategies_dropped'] = [x for x in base['strategies'] if x not in s['strategies']]
        s['units_delta'] = s['units'] - base['units']
    return out
