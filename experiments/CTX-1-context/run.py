"""CTX-1: can persistent procedural memory and contextual working vocabularies coexist without negative lifelong transfer?
(see PLAN.md). Development material only; REI sees visible cases, hidden cases only score.
    python -I run.py OUT.json --stream S0A:S0=PATH,S1A:S1=PATH,... [--secs 10] [--workers 14] [--smoke] [--r 4]

Stream: sessions in order; `name:identity=path`. A session is: (returning identity only) COLD-START evaluation of its
L1-L3 with learning off; LEARNING L0 -> L2 (learn, consolidate after each level); EVALUATION of L3 + controls.
Oracles given to REI: session boundaries (every lifelong arm); context identity ('restore' arm only).
Arms (rei/context.py modes: vocab / recall scope / activation):
  FRESH            a new REI per session: local / session / none     (baseline; same within-context mechanisms)
  ALL              all / all / none            everything ever learned searchable (REI before CTX-1)
  MEM              none / all / none           no named library at all; persistent procedural recall only
  LOCAL            local / session / none      vocabulary per session, nothing across sessions
  RESTORE          restore / session / none    vocabulary per context identity, restored on return
  LOCAL+MEM        local / all / none          local vocabulary + persistent recall (direct application)
  LOCAL+MEM+ACT    local / all / act (r)       + top-r recalled memories temporarily searchable   [PRIMARY]
  LOCAL+MEM+RAND   local / all / rand (r)      + r random memories temporarily searchable (size-matched control)
"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
ARMS = {'ALL': ('all', 'all', 'none'), 'MEM': ('none', 'all', 'none'), 'LOCAL': ('local', 'session', 'none'),
        'RESTORE': ('restore', 'session', 'none'), 'LOCAL+MEM': ('local', 'all', 'none'),
        'LOCAL+MEM+ACT': ('local', 'all', 'act'), 'LOCAL+MEM+RAND': ('local', 'all', 'rand')}
PRIMARY = 'LOCAL+MEM+ACT'
LEVELS = (0, 1, 2, 3, 'control')


def load(path, smoke):
    d = json.load(open(path))
    if smoke: d['tasks'] = [t for L in LEVELS for t in [x for x in d['tasks'] if x['level'] == L][:2]]
    return d


def run_session(rei, CX, s, cfg, rows, comp, seen):
    from rei.solver import calls
    d = load(s['path'], cfg['smoke']); CX.set_session(rei, s['name'], s['identity'])
    returning = s['identity'] in seen; seen.add(s['identity'])

    def attempt(t, phase, learn):
        t0 = time.perf_counter()
        try: r = rei.solve(t, cfg['secs'])
        except Exception as e:  # noqa: BLE001
            r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
        w = time.perf_counter() - t0; comp['reasoning'] += w
        if learn and r['program'] is not None: rei.learn(t, r['program'], r['via'], f"{s['name']}:{t['id']}")
        rows.append({'session': s['name'], 'identity': s['identity'], 'phase': phase, 'task': t['id'], 'level': t['level'],
                     'via': r['via'], 'fit': r['program'] is not None, 'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden'])),
                     'used_activated': bool(r['program'] is not None and any(CX.is_mem(n) for n in calls(r['program'])))})
    if returning or s.get('cold'):
        for t in [t for t in d['tasks'] if t['level'] in (1, 2, 3)]: attempt(t, 'cold', False)
    for L in (0, 1, 2):
        for t in [t for t in d['tasks'] if t['level'] == L]: attempt(t, 'learn', True)
        c0 = time.perf_counter(); rei.consolidate(); comp['consolidation'] += time.perf_counter() - c0
    for t in [t for t in d['tasks'] if t['level'] in (3, 'control')]: attempt(t, 'eval', False)


def job(a):
    arm, stream, cfg = a
    from rei.solver import Rei, language
    from rei import context as CX
    rows, comp, seen = [], {'reasoning': 0.0, 'consolidation': 0.0}, set()
    if arm.startswith('FRESH'):
        i = int(arm.split(':')[1]); s = dict(stream[i], cold=stream[i]['identity'] in {x['identity'] for x in stream[:i]})
        rei = CX.configure(Rei(), 'local', 'session', 'none')
        with language(): run_session(rei, CX, s, cfg, rows, comp, seen)
    else:
        v, sc, ac = ARMS[arm]; rei = CX.configure(Rei(), v, sc, ac, cfg['r'])
        with language():
            for s in stream: run_session(rei, CX, s, cfg, rows, comp, seen)
    st = rei.ctx['stats']
    return {'arm': arm, 'rows': rows, 'compute s': {k: round(v_, 1) for k, v_ in comp.items()},
            'retrieval s': round(sum(x['retrieval_s'] for x in st), 1), 'fuel failures': sum(x['fuel_failures'] for x in st),
            'stats': st, 'store': len(rei.ctx['store']), 'rejected': rei.ctx['rejected'],
            'library': len(rei.library), 'soft errors': dict(rei.errors),
            'rejection detail': {'missing': rei.ctx.get('missing_names', []), 'errors': rei.ctx.get('reject_errors', [])},
            'activated-memory deps stored': sum(any(CX.is_mem(n) for n in e['deps']) for e in rei.ctx['store'])}


def summarize(res, stream):
    names = [s['name'] for s in stream]
    def l13(rows, sess, phase=('learn', 'eval')):
        return sum(r['hidden_ok'] for r in rows if r['session'] == sess and r['phase'] in phase and r['level'] in (1, 2, 3))
    fresh = {}
    for x in res:
        if x['arm'].startswith('FRESH'): fresh[x['rows'][0]['session']] = x['rows']
    out = {'FRESH': {'L1-L3': {n: l13(fresh.get(n, []), n) for n in names},
                     'cold L1-L3': {n: l13(fresh.get(n, []), n, ('cold',)) for n in names},
                     'controls': sum(r['hidden_ok'] for rs in fresh.values() for r in rs if r['level'] == 'control')}}
    seen, ret = set(), []
    for s in stream:
        if s['identity'] in seen: ret.append(s['name'])
        seen.add(s['identity'])
    for x in res:
        if x['arm'].startswith('FRESH'): continue
        R = x['rows']; per = {n: l13(R, n) - l13(fresh.get(n, []), n) for n in names}
        out[x['arm']] = {'L1-L3': {n: l13(R, n) for n in names}, 'minus FRESH': per,
                         'transfer (sessions after the first)': sum(per[n] for n in names[1:]),
                         'positive / negative sessions': [sum(per[n] > 0 for n in names[1:]), sum(per[n] < 0 for n in names[1:])],
                         'transfer to new contexts (unrelated)': sum(per[n] for n in names[1:] if n not in ret),
                         'recurrence (returning sessions, minus FRESH on the same tasks)': sum(per[n] for n in ret),
                         'cold-start recurrence': sum(l13(R, n, ('cold',)) - l13(fresh.get(n, []), n, ('cold',)) for n in ret),
                         'controls': sum(r['hidden_ok'] for r in R if r['level'] == 'control'),
                         'mean W_search': round(sum(s_['W_search'] for s_ in x['stats']) / max(1, len(x['stats'])), 2),
                         'mean W_exec': round(sum(s_['W_exec'] for s_ in x['stats']) / max(1, len(x['stats'])), 2),
                         'recalled': sum(s_['recalled'] for s_ in x['stats']), 'store': x['store'], 'rejected': x['rejected'],
                         'solutions using an activated memory': sum(r['used_activated'] for r in R),
                         'activated-memory deps stored': x.get('activated-memory deps stored', 0),
                         'compute s': x['compute s'], 'retrieval s': x['retrieval s'], 'fuel failures': x['fuel failures']}
    a, b = [x for x in res if x['arm'] == PRIMARY], [x for x in res if x['arm'] == 'LOCAL+MEM+RAND']
    if a and b:                                          # manipulation check: do ACT and RAND activate different memories?
        ka = {(s_['session'], i): set(s_['activated']) for i, s_ in enumerate(a[0]['stats'])}
        kb = {(s_['session'], i): set(s_['activated']) for i, s_ in enumerate(b[0]['stats'])}
        both = [k for k in ka if k in kb and (ka[k] or kb[k])]
        out['manipulation: ACT vs RAND activated sets differ'] = [sum(ka[k] != kb[k] for k in both), len(both)]
    return out


if __name__ == '__main__':
    a = sys.argv[1:]; out = a[0]; opt = lambda k, d_: a[a.index(k) + 1] if k in a else d_
    cfg = {'secs': float(opt('--secs', 10)), 'smoke': '--smoke' in a, 'r': int(opt('--r', 4))}
    stream = []
    for item in opt('--stream', '').split(','):
        nm, path = item.split('=', 1); name, ident = nm.split(':'); stream.append({'name': name, 'identity': ident, 'path': path})
    jobs = [(arm, stream, cfg) for arm in ARMS] + [(f'FRESH:{i}', stream, cfg) for i in range(len(stream))]
    T0 = time.perf_counter()
    with Pool(int(opt('--workers', 14)), maxtasksperchild=1) as pool:
        res = list(pool.imap_unordered(job, jobs))
    summ = summarize(res, stream)
    Path(out).write_text(json.dumps({'config': cfg, 'stream': stream, 'summary': summ, 'jobs': res, 'total s': round(time.perf_counter() - T0, 1)}, indent=1))
    print(json.dumps(summ, indent=1))
