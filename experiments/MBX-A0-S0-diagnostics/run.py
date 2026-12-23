"""MBX-A0 (activation headroom) and MBX-S0 (strategy headroom) diagnostics on the shared harness rei/intervene.py.

LABELLED DIAGNOSTICS, not confirmatory: spent CTX-1b F material (custodian) and development material only. Designs:
docs/research/mbx-ii-proposal.md §5 and §0 (A0), docs/research/mbx-s0-strategy-headroom.md (S0), and
docs/research/mbx-harness-and-counter-requirements.md (interfaces).

Phases (each resumable; run in order):
  trunk   the CORRECTED trajectory of arm LOCAL+MEM+ACT from session 0 under the chosen backend (accounting v6+), one
          process per stream, exactly as the CTX-1b runner runs a session. Pre-task states of candidate tasks are
          captured (intervene.Capture) by a deterministic per-task hash at phase-specific rates and written to disk.
  select  the stratified sample, drawn AFTER the trunk but BEFORE any intervention: cells = family x phase cell;
          at least half of each cell historically unsolved where available (unsolved = the corrected trunk found no
          visible-fit program; captures record visible fit, not hidden validity); seeded; per-cell counts kept for
          reweighting.
  a0      per sampled capture: verify (must reproduce the trunk); inspect; branches ACT, NONE, 8 RANDOM 4-sets,
          SLOT-4 (top 3 + rank r for r = 4..N-1 in place of rank 3), OUTSIDE (top 3 + a memory beyond the shortlist),
          ACTx4 (4x allowance), then PAIR (top 2 + pairs of the 3 best SLOT-4 replacements by VISIBLE outcome).
          Also MBX feature vectors (rei.mbx registry) for every shortlist member as a fourth-slot candidate.
  s0      per sampled capture: verify; equivalence gate (FIXED schedule patches = incumbent values must reproduce the
          trunk); the 6 frozen schedules; FIXEDx4.

    py -3.12 -I run.py OUT trunk --io IO_DIR --sets DEV|F [--streams NAME,...] [--secs 10] [--backend native2] [--smoke]
    py -3.12 -I run.py OUT select [--seed 20261220] [--profile a0|s0|both]
    py -3.12 -I run.py OUT a0 [--workers 8] [--limit N] [--keep-programs]
    py -3.12 -I run.py OUT s0 [--workers 8] [--limit N]

Content rule: raw task content (visible or hidden cases, outputs) is used only inside the solver and the feature
extractor. Output files hold ids, hashes, outcomes, work records, numeric feature vectors and, only with
--keep-programs (development material), REI's own programs.
"""
import gzip
import hashlib
import json
import math
import multiprocessing as mp
import os
import pickle
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
X = ROOT / 'experiments' / 'CTX-1b-context'
ARM = 'LOCAL+MEM+ACT'
SHORTLIST = 24
RATES = {'cold': 0.5, 'eval_L3': 0.5, 'control': 0.4, 'learn_L1': 0.3, 'learn_L2': 0.3, 'learn_L0': 0.3}
# targets per family (docs/research/mbx-harness-and-counter-requirements.md §E); development uses half
A0_CELLS = {'cold': 8, 'eval_L3_returning': 6, 'eval_L3_new': 6, 'control': 4, 'learn_L12': 6}
S0_CELLS = {'learn_L0': 6, 'learn_L1': 6, 'learn_L2': 6, 'cold': 4, 'eval_L3': 5, 'control': 3}


def opt(k, d=None):
    a = sys.argv
    return a[a.index(k) + 1] if k in a else d


def load_runner():
    import importlib.util
    spec = importlib.util.spec_from_file_location('ctx1b_run', X / 'run.py'); R = importlib.util.module_from_spec(spec)
    argv = sys.argv; sys.argv = [argv[0]]; spec.loader.exec_module(R); sys.argv = argv
    return R


def setup(backend):
    """Exactly the Gate 0 worker setup (experiments/GATE-0-determinism/gate0.py run_spec)."""
    R = load_runner()
    from rei import engine  # noqa: F401
    if backend == 'native3':                    # PRIORITY 0: the canonical native3 switch set (rei/backend.py, Gate 0's native3)
        from rei import backend as B, solver
        B.apply('native3')
        solver.warm_process(1.0)
        return R
    if backend == 'python':                     # added for CONST-1 Stage B (Python reference for every stage, as CTX-1b's
        from rei import solver                  # python branch); 'native' / 'native2' below are unchanged
        import rei.work as W
        solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False; W.MEMO_CONCEPTS = False
        solver.warm_process(1.0)
        return R
    import rei.native_exec  # noqa: F401
    from rei import solver
    import rei.work as W
    from rei.native_enum import NativeEnumerator
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
    if backend == 'native2':
        solver.REIBEST_NATIVE = True; rei.native_exec.EXTENDED_HIGHER = True
    solver.warm_process(1.0)
    return R


def _h(*parts):
    return int(hashlib.sha256('\x1f'.join(map(str, parts)).encode()).hexdigest()[:12], 16) / 16 ** 12


# ---- trunk ---------------------------------------------------------------------------------------------------------
def trunk_stream(args):
    out, io, sets, stream, cfg, n_sessions = args
    try:
        R = setup(cfg['backend'])
        from rei import intervene
        streams = R.make_streams(io, R.DEV_SETS if sets == 'DEV' else R.DEFAULT_SETS)
        sessions = streams[stream][:n_sessions]
        sdir = Path(out) / 'trunk' / R.safe(stream)
        cdir = Path(out) / 'caps'; cdir.mkdir(parents=True, exist_ok=True)
        counters = R.Counters(); counters.install()
        st = {'seen_L0': False, 'si': 0, 'sess': None}
        metas = []

        def phase_of(task):
            lv = task.get('level')
            if lv == 0:
                st['seen_L0'] = True; return 'learn_L0'
            if not st['seen_L0']:
                return 'cold' if lv in (1, 2, 3) else 'other'
            if lv in (1, 2):
                return f'learn_L{lv}'
            return 'eval_L3' if lv == 3 else ('control' if lv == 'control' else 'other')

        def want(i, task):
            ph = phase_of(task)
            take = ph in RATES and _h('capture', stream, st['si'], task.get('id')) < RATES[ph]
            if take:
                metas.append({'stream': stream, 'si': st['si'], 'session': st['sess']['name'], 'family': st['sess']['identity'],
                              'returning': st['returning'], 'task_id': task.get('id'), 'level': task.get('level'), 'phase': ph})
            return take
        cap = intervene.Capture(want).install()
        job = {'arm': ARM, 'stream': stream, 'rep': 0, 'id': f"{ARM}__{R.safe(stream)}__r0"}
        index = []
        for si, s in enumerate(sessions):
            st.update(seen_L0=False, si=si, sess=s, returning=s['identity'] in {x['identity'] for x in sessions[:si]})
            restore = None if si == 0 else {'si': si - 1, 'run': 0, 'path': str(sdir / 'ckpt' / job['id'] / f's{si - 1}.r0.pkl')}
            t = R.make_task(dict(cfg, ckpt_dir=None), sdir, job, streams, si, 0, restore); t['queue_pos'] = 0
            msg = R.do_task(t, cfg, counters, 0, None)
            if not msg.get('ok'):
                raise RuntimeError(f'session {si} failed: {msg}')
            for m, item in zip(metas, cap.items):
                key = f"{R.safe(stream)}__s{si}__{m['task_id']}"
                f = cdir / f'{key}.pkl.gz'
                with gzip.open(f, 'wb') as fh:
                    pickle.dump(item, fh, protocol=pickle.HIGHEST_PROTOCOL)
                index.append({**m, 'key': key, 'file': str(f), 'capture_index': item['index'], 'trunk': item.get('trunk')})
            cap.items.clear(); metas.clear()
        cap.uninstall()
        return {'stream': stream, 'captures': index}
    except BaseException:  # noqa: BLE001
        return {'stream': stream, 'error': traceback.format_exc()}


def cmd_trunk(out):
    io, sets = opt('--io'), opt('--sets', 'DEV')
    smoke = '--smoke' in sys.argv
    R = load_runner()
    streams = R.make_streams(io, R.DEV_SETS if sets == 'DEV' else R.DEFAULT_SETS)
    names = opt('--streams').split(',') if opt('--streams') else [sorted(streams)[0]]
    cfg = {'backend': opt('--backend', 'native2'), 'budget': 'work', 'secs': float(opt('--secs', 0.3 if smoke else 10.0)),
           'smoke': smoke, 'r': 4, 'probe_n': 2000, 'cpu': None, 'calib_thr': None, 'seed': 20261220, 'det_stream': None}
    n = int(opt('--sessions', 3 if smoke else 8))
    import subprocess
    from rei import work as W
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(['git', '-C', str(ROOT), 'status', '--porcelain'], capture_output=True, text=True).stdout.strip())
    (out / 'trunk_config.json').write_text(json.dumps({'cfg': cfg, 'io': io, 'sets': sets, 'streams': names, 'sessions': n,
                                                       'rates': RATES, 'arm': ARM, 'reconstruction': 'corrected',
                                                       'accounting_version': W.ACCOUNTING_VERSION, 'rates_version': W.RATES_VERSION,
                                                       'commit': commit, 'tree_dirty': dirty}, indent=1))
    with mp.get_context('spawn').Pool(min(len(names), int(opt('--workers', 4))), maxtasksperchild=1) as pool:
        res = pool.map(trunk_stream, [(str(out), io, sets, s, cfg, n) for s in names], chunksize=1)
    with (out / 'captures.jsonl').open('w', encoding='utf-8') as f:
        for r in res:
            if 'error' in r:
                print('TRUNK ERROR', r['stream'], r['error'][-2000:]); continue
            for c in r['captures']:
                f.write(json.dumps(c, default=str) + '\n')
    print(json.dumps({r['stream']: len(r.get('captures', [])) if 'error' not in r else 'ERROR' for r in res}))


# ---- select --------------------------------------------------------------------------------------------------------
def a0_cell(m):
    if m['phase'] == 'cold':
        return 'cold'
    if m['phase'] == 'eval_L3':
        return 'eval_L3_returning' if m['returning'] else 'eval_L3_new'
    if m['phase'] == 'control':
        return 'control'
    if m['phase'] in ('learn_L1', 'learn_L2'):
        return 'learn_L12'
    return None


def s0_cell(m):
    return m['phase'] if m['phase'] in S0_CELLS else None


def cmd_select(out):
    seed = int(opt('--seed', 20261220))
    caps = [json.loads(l) for l in open(out / 'captures.jsonl', encoding='utf-8')]
    cfg = json.loads((out / 'trunk_config.json').read_text())
    scale = 0.5 if cfg['sets'] == 'DEV' else 1.0
    sample = {}
    for prof, cellf, targets in (('a0', a0_cell, A0_CELLS), ('s0', s0_cell, S0_CELLS)):
        chosen, cells = [], {}
        for m in caps:
            c = cellf(m)
            if c is not None:
                cells.setdefault((m['family'], c), []).append(m)
        counts = {}
        for (fam, c), ms in sorted(cells.items()):
            n = max(1, math.ceil(targets[c] * scale))
            solved = lambda m: bool(m['trunk'] and m['trunk'].get('program'))  # noqa: E731  visible fit in the trunk
            order = sorted(ms, key=lambda m: _h('select', seed, prof, m['key']))
            uns = [m for m in order if not solved(m)]
            sol = [m for m in order if solved(m)]
            k_uns = min(len(uns), max(math.ceil(n / 2), n - len(sol)))
            pick = uns[:k_uns] + sol[:n - k_uns]
            counts[f'{fam}|{c}'] = {'captured': len(ms), 'selected': len(pick), 'unsolved_captured': len(uns),
                                    'unsolved_selected': sum(not solved(m) for m in pick)}
            chosen += [{**m, 'cell': c} for m in pick]
        sample[prof] = {'tasks': chosen, 'cells': counts}
    (out / 'sample.json').write_text(json.dumps(sample, indent=1, default=str))
    print(json.dumps({p: len(v['tasks']) for p, v in sample.items()}))


# ---- branch helpers ------------------------------------------------------------------------------------------------
def resolve_cap(out, f):
    """A capture's path where the outputs live now: the recorded absolute path if it exists (same machine), else
    OUT/caps/<basename> (outputs copied or archived elsewhere). Resolved in the main process before dispatch."""
    p = Path(f)
    if p.exists():
        return str(p)
    alt = Path(out) / 'caps' / Path(str(f).replace('\\', '/')).name
    if alt.exists():
        return str(alt)
    raise FileNotFoundError(f'capture not found at its recorded path or under {Path(out) / "caps"}: {Path(str(f).replace(chr(92), "/")).name}')


def _load(f):
    with gzip.open(f, 'rb') as fh:
        return pickle.load(fh)


def _summ(b, keep_programs):
    s = {k: b.get(k) for k in ('program', 'via', 'solve', 'activated', 'hidden_ok', 'contaminated', 'logical_delta')}
    k = b.get('knowledge') or {}
    s['knowledge'] = {'calls': k.get('calls'), 'memories': k.get('memories'), 'library': k.get('library'),
                      'transitive': k.get('transitive')}
    if keep_programs:
        s['program_full'] = b.get('program_full')
    elif b.get('program_full') is not None:
        from rei.mbx.domains.integer_lists import nodes
        from rei.mbx.types import freeze
        s['program_nodes'] = len(nodes(freeze(b['program_full'])))
    return s


def _accepted(b):
    return b.get('program') is not None


def _features(cap, meta, ins):
    """MBX feature vectors (registry v0.2) of every shortlist member beyond the anchors, as a fourth-slot candidate."""
    from rei.mbx import features as F
    from rei.mbx.types import Candidate, LearnerTask, MemoryRecord, freeze
    task = pickle.loads(cap['task'])
    lt = LearnerTask.from_task(task)
    ranked = sorted([m for m in ins['memories'] if not m['failed']], key=lambda m: m['rank'])
    sl = ranked[:SHORTLIST]
    N, S = len(sl), len(ranked)

    def cand(m, r):
        e = dict(m['entry'], id=m['id'])
        e.setdefault('deps', {}); e.setdefault('cases', [])
        rec = MemoryRecord.from_ctx_entry(e, same_session=(e.get('session') == meta['session']))
        return Candidate(rec, tuple(freeze(o) for o in m['outputs']), m['score'], r, max(N, r + 1), m['rank'], S, m['visits'])
    anchors = [cand(m, i) for i, m in enumerate(sl[:3])]
    tb = F.task_block(lt)
    cb = F.context_block(lt, anchors, max(0, N - 3), None, [])
    out = {}
    for i, m in enumerate(ranked):
        if i < 3:
            continue
        c = cand(m, min(i, N))
        out[m['id']] = F.to_vector(tb, cb, F.memory_block(c.record), F.relation_block(lt, c, anchors))
    return out


# ---- A0 ------------------------------------------------------------------------------------------------------------
def a0_one(args):
    meta, backend, keep = args
    try:
        from rei import intervene as I
        from rei.mbx.rng import SplitMix64, derive_seed
        cap = _load(meta['file'])
        t0 = time.time()
        ok, b0 = I.verify(cap)
        rec = {'key': meta['key'], 'meta': {k: meta[k] for k in ('stream', 'si', 'session', 'family', 'returning', 'task_id', 'level', 'phase', 'cell')},
               'verified': ok, 'trunk': _summ(b0, keep)}
        if not ok:
            return rec
        ins = I.inspect(cap)
        ranked = [m['id'] for m in sorted([m for m in ins['memories'] if not m['failed']], key=lambda m: m['rank'])]
        sl = ranked[:SHORTLIST]
        N = len(sl)
        rank = {mid: i for i, mid in enumerate(ranked)}
        rec['inspect'] = {'scope': ins['scope'], 'executable': ins['executable'], 'failed': ins['failed'], 'shortlist': N,
                          'act': ins['shortlist_act'], 'scores': [round(m['score'], 6) for m in sorted([m for m in ins['memories'] if not m['failed']], key=lambda m: m['rank'])][:SHORTLIST],
                          'exact': [m['id'] for m in ins['memories'] if m['exact']]}
        br = []

        def run(kind, ids, **kw):
            b = I.branch(cap, activation=list(ids), **kw)
            br.append({'kind': kind, 'ids': list(ids), 'ranks': [rank.get(i) for i in ids], **{k: v for k, v in kw.items()}, **_summ(b, keep)})
            return br[-1]
        act = list(ins['shortlist_act'])
        if N <= len(act):
            rec['binding'] = False
        else:
            rec['binding'] = True
            run('ACT', act)
            run('NONE', [])
            rng = SplitMix64(derive_seed('a0-random', meta['key']))
            for _ in range(8):
                pool = list(sl); pick = []
                while len(pick) < 4:
                    pick.append(pool.pop(rng.uniform(len(pool))))
                run('RANDOM', sorted(pick, key=rank.get))
            for r in range(4, N):
                run('SLOT4', sl[:3] + [sl[r]])
            beyond = ranked[SHORTLIST:]
            for _ in range(min(4, len(beyond))):
                run('OUTSIDE', sl[:3] + [beyond.pop(rng.uniform(len(beyond)))])
            run('ACTx4', act, seconds_scale=4)
            slot = sorted([b for b in br if b['kind'] == 'SLOT4'],
                          key=lambda b: (not _accepted(b), (b['solve'] or {}).get('units') or 0, b['ranks'][-1]))[:3]
            for i in range(len(slot)):
                for j in range(i + 1, len(slot)):
                    run('PAIR', sl[:2] + [slot[i]['ids'][-1], slot[j]['ids'][-1]])
            rec['features'] = _features(cap, meta, ins)
        rec['branches'] = br
        rec['wall_s'] = round(time.time() - t0, 2)
        return rec
    except BaseException:  # noqa: BLE001
        return {'key': meta['key'], 'error': traceback.format_exc()}


# ---- S0 ------------------------------------------------------------------------------------------------------------
def schedules():
    from rei import solver
    inc = solver.BESTD
    return {'FIXED': (solver.DEDUCE, solver.BIDIR, solver.FORWARD, inc),
            'DEDUCE': (0.5, 0.2, 0.2, inc), 'FORWARD': (0.1, 0.6, 0.8, inc), 'BACKWARD': (0.1, 0.6, 0.2, inc),
            'MEMORY': (0.1, 0.2, 0.2, (('macfac-v1', 0.5), ('conceptgraph-v1', 0.2), ('decompose-v1', 0.3))),
            'DECOMPOSE': (0.1, 0.2, 0.2, (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8)))}


def patches(sched):
    from rei import solver
    d, b, f, plan = sched
    return [(solver, 'DEDUCE', d), (solver, 'BIDIR', b), (solver, 'FORWARD', f),
            (solver, 'REIBEST', {**solver.REIBEST, 'BESTD': (plan, False)})]


def s0_one(args):
    meta, backend, keep = args
    try:
        from rei import intervene as I
        cap = _load(meta['file'])
        t0 = time.time()
        ok, b0 = I.verify(cap)
        rec = {'key': meta['key'], 'meta': {k: meta[k] for k in ('stream', 'si', 'session', 'family', 'returning', 'task_id', 'level', 'phase', 'cell')},
               'verified': ok, 'trunk': _summ(b0, keep)}
        if not ok:
            return rec
        sc = schedules()
        eq = I.branch(cap, patches=patches(sc['FIXED']))
        rec['equivalence'] = all(eq[k] == b0[k] for k in ('program', 'via', 'solve', 'activated')) and not eq['contaminated']
        br = []
        for name, s in sc.items():
            b = I.branch(cap, patches=patches(s))
            br.append({'schedule': name, **_summ(b, keep)})
        b = I.branch(cap, seconds_scale=4)
        br.append({'schedule': 'FIXEDx4', **_summ(b, keep)})
        rec['branches'] = br
        rec['wall_s'] = round(time.time() - t0, 2)
        return rec
    except BaseException:  # noqa: BLE001
        return {'key': meta['key'], 'error': traceback.format_exc()}


_SETUP = {}


def _init(backend):
    _SETUP['R'] = setup(backend)


def cmd_branches(out, prof):
    sample = json.loads((out / 'sample.json').read_text())[prof]['tasks']
    if opt('--limit'):
        sample = sample[:int(opt('--limit'))]
    backend = json.loads((out / 'trunk_config.json').read_text())['cfg']['backend']
    keep = '--keep-programs' in sys.argv
    path = out / f'{prof}.jsonl'
    done = set()
    if path.exists():
        done = {json.loads(l)['key'] for l in open(path, encoding='utf-8')}
    todo = [dict(m, file=resolve_cap(out, m['file'])) for m in sample if m['key'] not in done]
    fn = a0_one if prof == 'a0' else s0_one
    print(f'{prof}: {len(sample)} sampled, {len(todo)} to run', flush=True)
    t0 = time.time()
    with mp.get_context('spawn').Pool(int(opt('--workers', 4)), initializer=_init, initargs=(backend,)) as pool, \
            path.open('a', encoding='utf-8') as f:
        for i, r in enumerate(pool.imap_unordered(fn, [(m, backend, keep) for m in todo]), 1):
            f.write(json.dumps(r, default=str) + '\n'); f.flush()
            if 'error' in r:
                print('ERROR', r['key'], r['error'][-800:], flush=True)
            if i % 5 == 0 or i == len(todo):
                print(f'{i}/{len(todo)} done, {time.time() - t0:.0f} s', flush=True)


def main():
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[2]
    if cmd == 'trunk':
        cmd_trunk(out)
    elif cmd == 'select':
        cmd_select(out)
    elif cmd in ('a0', 's0'):
        cmd_branches(out, cmd)
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    os.environ.setdefault('PYTHONHASHSEED', '0')
    main()
