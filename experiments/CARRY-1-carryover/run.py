"""CARRY-1: what carried over in CTX-1? Process warm-up vs acquired witness statistics (strategic learning).
See PLAN.md. Development material only (the CTX-1 stream); REI sees visible cases; hidden cases only score.

    python -I run.py OUT.json --stream S0A:S0=PATH,... [--secs 10] [--reps 3] [--workers 14] [--smoke]

Every arm uses CTX-1's LOCAL setting (rei/context.py: vocabulary per session, recall within the session, no activation),
so no concept or procedural knowledge crosses a session boundary. Arms (an additive decomposition of E - A):
  A  each session: a NEW process, no warm-up; a NEW REI                           (= CTX-1 FRESH, strict exams)
  W  each session: a NEW process warmed by warm_process() (generic); a NEW REI
  B  one long-lived warmed process (it accumulates real tasks' caches); a NEW REI per session
  D  as B, and each new REI receives the previous session's witness statistics (Astra's strategic-learning factor)
  E  one long-lived warmed process; ONE REI for the whole stream                  (= CTX-1 LOCAL, strict exams)
  E - A = (W - A) generic warm-up + (B - W) process history + (D - B) witness statistics + (E - D) other REI state.
(The 2 x 2 design with cold+preserved (C) was dropped before freezing: at 10 s, two full sessions recorded 0 backward
solution paths, the only input of the witness prior, so C would duplicate A; see PLAN.md.)
"Witness statistics" = per-witness utility counters + recorded solution paths (Rei.witness_stats); the certified witnesses
themselves are identical in every REI. Learning-off tasks (cold start; L3 + controls) each run in their own Rei.exam(), with
state fingerprints before and after.
"""
import hashlib, json, sys, time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from multiprocessing import get_context
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ARMS = ('A', 'W', 'B', 'D', 'E')
LEVELS = (0, 1, 2, 3, 'control')


def load(path, smoke):
    d = json.load(open(path))
    if smoke: d['tasks'] = [t for L in LEVELS for t in [x for x in d['tasks'] if x['level'] == L][:2]]
    return d


def _h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


def fingerprint(rei):
    """State components that must not change during an exam task (process caches are reported separately)."""
    from exnihilo.lineage import full_hash
    st = rei.g.state
    c = rei.ctx
    return {'witness statistics': full_hash(st['witnesses']),
            'other engine state': full_hash({k: v for k, v in st.items() if k != 'witnesses'}),
            'procedural store': _h([e['id'] for e in c['store']]),
            'vocabulary / library': _h([c['vocab_of'], [str(e) for e in rei.library]]),
            'other solver state': _h([rei.solutions, rei.uses, rei.credit, rei.rounds, rei.pool])}


def caches():
    from exnihilo import macfac, search
    return {'macfac vectors': len(macfac._CACHE), 'value pools': len(getattr(search, '_POOLS', None) or {})}


def new_rei():
    from rei.solver import Rei
    from rei import context as CX
    return CX.configure(Rei(), 'local', 'session', 'none')


def run_session(rei, s, si, stream, cfg, tag):
    """One session under the CTX-1 protocol with strict per-task exams. Returns rows and checks."""
    from rei.solver import language
    from rei import context as CX
    d = load(s['path'], cfg['smoke']); returning = s['identity'] in {x['identity'] for x in stream[:si]}
    rows, checks = [], {'exam tasks': 0, 'changed during exam': {}, 'caches at start': caches(),
                        'witness hash at start': rei.witness_stats() and _h(rei.witness_stats()),
                        'recorded solution paths at start': len(rei.g.state['witnesses']['paths'])}

    def attempt(t, phase, learn):
        t0 = time.perf_counter()
        try: r = rei.solve(t, cfg['secs'])
        except Exception as e:  # noqa: BLE001
            r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
        w = time.perf_counter() - t0
        if learn and r['program'] is not None: rei.learn(t, r['program'], r['via'], f"{s['name']}:{t['id']}")
        rows.append({**tag, 'session': s['name'], 'identity': s['identity'], 'phase': phase, 'task': t['id'], 'level': t['level'],
                     'via': r['via'], 'fit': r['program'] is not None, 'wall': round(w, 2),
                     'hidden_ok': bool(r['program'] is not None and r['ok'](t['hidden']))})

    def exam(t, phase):
        before = fingerprint(rei)
        with rei.exam():                                             # ONE exam context per task
            attempt(t, phase, False)
        after = fingerprint(rei); checks['exam tasks'] += 1
        for k in before:
            if before[k] != after[k]: checks['changed during exam'][k] = checks['changed during exam'].get(k, 0) + 1

    with language():
        rei._load_memory()          # a new REI loads its preloaded memory corpus now, not inside its first (exam) task
        CX.set_session(rei, s['name'], s['identity'])
        if returning:
            for t in [t for t in d['tasks'] if t['level'] in (1, 2, 3)]: exam(t, 'cold')
        for L in (0, 1, 2):
            for t in [t for t in d['tasks'] if t['level'] == L]: attempt(t, 'learn', True)
            rei.consolidate()
        for t in [t for t in d['tasks'] if t['level'] in (3, 'control')]: exam(t, 'eval')
    checks['witness hash at end'] = _h(rei.witness_stats()); checks['errors'] = dict(rei.errors)
    checks['recorded solution paths at end'] = len(rei.g.state['witnesses']['paths'])
    return rows, checks


def chain_job(a):
    """Warm arms B, D, E: one long-lived process for the whole stream."""
    arm, rep, stream, cfg = a
    from rei.solver import warm_process
    warm_process(1.0)
    rows, checks, carried, rei = [], [], None, None
    for si, s in enumerate(stream):
        if arm == 'E':
            rei = rei or new_rei()
        else:
            rei = new_rei()
            if arm == 'D' and carried is not None: rei.load_witness_stats(carried)
        r, c = run_session(rei, s, si, stream, cfg, {'arm': arm, 'rep': rep})
        rows += r; checks.append(dict(c, session=s['name'], carried_in=carried is not None and arm != 'B'))
        carried = rei.witness_stats()
    return {'arm': arm, 'rep': rep, 'rows': rows, 'checks': checks}


def session_job(a):
    """Arms A and W: one NEW process per session and a NEW REI. W warms the process generically first."""
    arm, rep, stream, cfg, si, carried_path, outdir = a
    if arm == 'W':
        from rei.solver import warm_process
        warm_process(1.0)
    rei = new_rei()
    r, c = run_session(rei, stream[si], si, stream, cfg, {'arm': arm, 'rep': rep})
    p = Path(outdir) / f'witness-{arm}-{rep}-{si}.json'; p.write_text(json.dumps(rei.witness_stats()))
    return {'arm': arm, 'rep': rep, 'si': si, 'rows': r, 'checks': [dict(c, session=stream[si]['name'], carried_in=bool(carried_path))],
            'witness_out': str(p)}


def summarize(res, stream, reps):
    names = [s['name'] for s in stream]; later = names[1:]
    seen, ret = set(), []
    for s in stream:
        if s['identity'] in seen: ret.append(s['name'])
        seen.add(s['identity'])
    new = [n for n in later if n not in ret]
    rows = [r for x in res for r in x['rows']]

    def tot(arm, rep, sess, phases=('learn', 'eval'), levels=(1, 2, 3)):
        return sum(r['hidden_ok'] for r in rows if r['arm'] == arm and r['rep'] == rep and r['session'] in sess
                   and r['phase'] in phases and r['level'] in levels)
    measures = {'L1-L3 sessions 2-7': lambda a, k: tot(a, k, later), 'new contexts': lambda a, k: tot(a, k, new),
                'returning contexts': lambda a, k: tot(a, k, ret), 'cold starts': lambda a, k: tot(a, k, ret, ('cold',)),
                'controls (all sessions)': lambda a, k: tot(a, k, names, ('eval',), ('control',)),
                'first session (S0A)': lambda a, k: tot(a, k, names[:1])}
    out = {'per arm': {}, 'effects': {}}
    for a in ARMS:
        out['per arm'][a] = {}
        for m, f in measures.items():
            v = [f(a, k) for k in range(reps)]; mu = sum(v) / len(v)
            sd = (sum((x - mu) ** 2 for x in v) / (len(v) - 1)) ** 0.5 if len(v) > 1 else 0.0
            out['per arm'][a][m] = {'replicates': v, 'mean': round(mu, 2), 'sd': round(sd, 2), 'range': max(v) - min(v)}
    contrasts = {'generic warm-up: W - A': ('W', 'A'), 'process history: B - W': ('B', 'W'),
                 'witness statistics: D - B': ('D', 'B'), 'other REI state: E - D': ('E', 'D'),
                 'total carry-over (CTX-1 LOCAL vs FRESH, corrected): E - A': ('E', 'A')}
    for m in measures:
        out['effects'][m] = {}
        P = out['per arm']
        for name, (x, y) in contrasts.items():
            d = P[x][m]['mean'] - P[y][m]['mean']; se = ((P[x][m]['sd'] ** 2 + P[y][m]['sd'] ** 2) / reps) ** 0.5
            out['effects'][m][name] = {'diff': round(d, 2), 'se': round(se, 2), 'detected (>= 2 SE, > 0)': bool(d > 0 and d >= 2 * se and se > 0),
                                       'exceeds both replicate ranges': bool(d > max(P[x][m]['range'], P[y][m]['range']))}
    ch = [c for x in res for c in x['checks']]
    out['integrity'] = {
        'exam tasks': sum(c['exam tasks'] for c in ch),
        'state changed during an exam (by component)': {k: sum(c['changed during exam'].get(k, 0) for c in ch)
                                                         for k in ('witness statistics', 'other engine state', 'procedural store',
                                                                   'vocabulary / library', 'other solver state')},
        'errors': sum(str(r['via']).startswith('error') for r in rows),
        'soft errors': [c['errors'] for c in ch if c['errors']]}
    # witness statistics actually reset / carried: start hash of each session vs the flat start and the previous end
    flat = None; transfer_ok, reset_ok = [], []
    for x in res:
        for c in x['checks']:
            if c['session'] == names[0]: flat = flat or c['witness hash at start']
    by = {}
    for x in res:
        for c in x['checks']: by[(x['arm'], x['rep'], c['session'])] = c
    for (a, k, sess), c in by.items():
        i = names.index(sess)
        if i == 0: continue
        prev = by.get((a, k, names[i - 1]))
        if a in ('A', 'W', 'B'): reset_ok.append(c['witness hash at start'] == flat)
        elif prev: transfer_ok.append(c['witness hash at start'] == prev['witness hash at end'])
    out['integrity']['reset arms start flat (A, W, B)'] = [sum(reset_ok), len(reset_ok)]
    out['integrity']['preserved arms start where the last session ended (D, E)'] = [sum(transfer_ok), len(transfer_ok)]
    out['integrity']['recorded solution paths at session start (mean by arm; manipulation check)'] = {
        a: round(sum(c['recorded solution paths at start'] for x in res if x['arm'] == a for c in x['checks']) /
                 max(1, sum(1 for x in res if x['arm'] == a for c in x['checks'])), 1) for a in ARMS}
    out['integrity']['process caches at session start (macfac vectors, mean by arm)'] = {
        a: round(sum(c['caches at start']['macfac vectors'] for x in res if x['arm'] == a for c in x['checks']) /
                 max(1, sum(1 for x in res if x['arm'] == a for c in x['checks'])), 1) for a in ARMS}
    return out


def main():
    a = sys.argv[1:]; out_path = Path(a[0]); opt = lambda k, d_: a[a.index(k) + 1] if k in a else d_
    cfg = {'secs': float(opt('--secs', 10)), 'smoke': '--smoke' in a}
    reps, W = int(opt('--reps', 3)), int(opt('--workers', 14))
    stream = []
    for item in opt('--stream', '').split(','):
        nm, path = item.split('=', 1); name, ident = nm.split(':'); stream.append({'name': name, 'identity': ident, 'path': path})
    outdir = out_path.parent / (out_path.stem + '.witness'); outdir.mkdir(parents=True, exist_ok=True)
    first = [('chain', (arm, k, stream, cfg)) for k in range(reps) for arm in ('B', 'D', 'E')]
    later = [('session', (arm, k, stream, cfg, si, None, str(outdir))) for k in range(reps) for si in range(len(stream)) for arm in ('A', 'W')]
    res, inflight, T0 = [], {}, time.perf_counter()
    queue = first + later                     # long-lived chains first (critical path); A and W sessions fill
    with ProcessPoolExecutor(max_workers=W, mp_context=get_context('spawn'), max_tasks_per_child=1) as ex:
        while queue or inflight:
            while len(inflight) < W and queue:
                kind, job = queue.pop(0)
                inflight[ex.submit(chain_job if kind == 'chain' else session_job, job)] = (kind, job)
            done, _ = wait(inflight, return_when=FIRST_COMPLETED)
            for f in done:
                kind, job = inflight.pop(f); r = f.result(); res.append(r)
    merged = {}
    for r in res:                                             # one record per (arm, rep), sessions in stream order
        m = merged.setdefault((r['arm'], r['rep']), {'arm': r['arm'], 'rep': r['rep'], 'rows': [], 'checks': []})
        m['rows'] += r['rows']; m['checks'] += r['checks']
    order = {s['name']: i for i, s in enumerate(stream)}
    for m in merged.values():
        m['rows'].sort(key=lambda x: order[x['session']]); m['checks'].sort(key=lambda x: order[x['session']])
    res = [merged[k] for k in sorted(merged)]
    summ = summarize(res, stream, reps)
    out_path.write_text(json.dumps({'config': cfg, 'reps': reps, 'stream': stream, 'summary': summ, 'jobs': res,
                                    'total s': round(time.perf_counter() - T0, 1)}, indent=1))
    print(json.dumps(summ, indent=1)); print('total s', round(time.perf_counter() - T0, 1))


if __name__ == '__main__':
    main()
