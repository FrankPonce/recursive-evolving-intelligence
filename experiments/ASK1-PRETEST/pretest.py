"""ASK-1 pre-test (audit O2; experiments/ASK1-PRETEST/PLAN.md). CUSTODIAN ONLY: reads the staged concept files.

Can today's REI acquire the 12 hard concepts (H12) from examples alone? The 12 easy ones (E12) are the positive control.
No new solver code: today's default single-shot REI solves generated single-concept tasks.

    python3 -I experiments/ASK1-PRETEST/pretest.py search  OUT --families DIR --groups GROUPS.json [--io DIR] [--workers W]
                                                           [--sets 3] [--ns 8,16,32] [--budgets 10,60,180,600] [--hidden 32]
    python3 -I experiments/ASK1-PRETEST/pretest.py express OUT --families DIR --groups GROUPS.json --witnesses FILE [--io DIR]

Case sets (custodian-side, deterministic per concept key and set index): a pool of 32 visible and HIDDEN (default 32)
hidden inputs, all distinct and disjoint, on which the concept's reference runs without error and returns a list of
integers; the n-case task uses the first n visible inputs (8 within 16 within 32). Inputs follow the staged io's
empirical distribution (lengths and values of every input of every task in the concept's family sessions) when --io is
given, else lengths 3-10 and values 0-99.
Search: one job per (concept, set, n) runs the budgets in increasing order and stops at the first budget whose program is
exact on the hidden cases (a solved cell is not rerun at larger budgets; acquisition is read as monotone in the budget).
Express: each H12 concept's custodian witness (an REI program in today's language, written by the custodian, kept outside
git) is run on every case set's visible and hidden inputs plus 500 extra inputs; outputs are compared with the reference.
Outputs: concept KEYS (family:label), flags, sizes and counts only. Never code, programs, cases or values.
"""
from __future__ import annotations

import hashlib
import json
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError, AttributeError)
VERSION = 'ask1-pretest-v1'


def opt(argv, k, d=None):
    return argv[argv.index(k) + 1] if k in argv else d


# ---- concepts and inputs (custodian-side) -----------------------------------------------------------------------------
def load_concepts(fam_dir, keys):
    """{key: callable} for keys 'FAMILY:label' from the staged family files (exec of the authors' code, custodian-side)."""
    out, envs = {}, {}
    for key in keys:
        fk, label = key.split(':')
        if fk not in envs:
            d = json.loads((Path(fam_dir) / f'{fk}.json').read_text(encoding='utf-8-sig'))
            env = {}
            for src in d['concepts'].values():
                exec(src, env)  # noqa: S102  (custodian-side author code)
            envs[fk] = env
        out[key] = envs[fk][label]
    return out


def io_profile(io_dir, family):
    """Empirical input lengths and values over the family's staged io files (both sessions), or None."""
    if not io_dir:
        return None
    lens, vals = [], []
    for f in sorted(Path(io_dir).glob(f'{family}?-io.json')):
        for t in json.loads(f.read_text(encoding='utf-8'))['tasks']:
            for c in list(t.get('cases', [])) + list(t.get('hidden', [])):
                x = c.get('input')
                if isinstance(x, list) and all(type(v) is int for v in x):
                    lens.append(len(x)); vals += x
    return (lens, vals) if lens and vals else None


def gen_input(rng, prof):
    if prof is None:
        return [rng.randrange(0, 100) for _ in range(rng.randrange(3, 11))]
    lens, vals = prof
    return [rng.choice(vals) for _ in range(rng.choice(lens))]


def case_set(fn, key, si, prof, n_vis=32, n_hid=32):
    """(visible cases, hidden cases): distinct, disjoint inputs on which fn returns an int list."""
    rng = random.Random(hashlib.sha256(f'{VERSION}\x1f{key}\x1f{si}'.encode()).hexdigest())
    seen, vis, hid, tries = set(), [], [], 0
    while (len(vis) < n_vis or len(hid) < n_hid) and tries < 200000:
        tries += 1
        x = gen_input(rng, prof); r = repr(x)
        if r in seen:
            continue
        try:
            y = fn(list(x))
        except Exception:  # noqa: BLE001  (author code: inputs it rejects are skipped)
            continue
        if not (isinstance(y, list) and all(type(v) is int for v in y)):
            continue
        seen.add(r)
        (vis if len(vis) < n_vis else hid).append({'input': x, 'output': y})
    if len(vis) < n_vis or len(hid) < n_hid:
        raise RuntimeError(f'case generation failed for {key} set {si}')
    return vis, hid


# ---- search test ------------------------------------------------------------------------------------------------------
def worker(widx, cpus, cfg, jobq, outq):
    try:
        from rei import bench
        bench.pin(cpus)
        import bench_mode as BM
        BM.configure('native3' if cfg.get('backend', 'native3') == 'native3' else 'python')
        from rei import solver
        from rei.solver import Rei, language
        import rei.work as W
        solver.warm_process(1.0)
        rei = Rei()
        rei.mode = 'single-shot'
        fns = load_concepts(cfg['families'], cfg['keys'])
        profs = {}
        import contextlib
        import os
        from rei import observe as _obs                  # descriptive traces (custodian only; never change a row)
        lvl = os.environ.get('REI_OBSERVE', 'OFF') or 'OFF'
        rec = (_obs.recording(lvl, str(Path(cfg['traces']) / f'trace-w{widx}.jsonl'), append=True)
               if lvl != 'OFF' and cfg.get('traces') else contextlib.nullcontext())
        with language(), rec:
            while True:
                job = jobq.get()
                if job is None:
                    break
                key, si, n = job
                fk = key.split(':')[0]
                if fk not in profs:
                    profs[fk] = io_profile(cfg.get('io'), fk)
                vis, hid = case_set(fns[key], key, si, profs[fk], 32, cfg['hidden'])
                cases = vis[:n]
                for b in cfg['budgets']:
                    row = {'key': key, 'group': cfg['group_of'][key], 'set': si, 'n': n, 'budget': b, 'worker': widx}
                    _obs.TAG[0] = f'{key}|{si}|{n}|{b}'                 # the trace episode's label (keys only)
                    try:
                        m = W.Meter()
                        with W.work_mode(m), rei.exam():
                            r = rei.solve({'cases': cases}, float(b))
                        s = m.solves[-1] if m.solves else {}
                        p = r.get('program')
                        row.update(found=p is not None, via=r.get('via'), units=s.get('units'), exhausted=s.get('exhausted'))
                        if p is not None:
                            row['fit'] = bool(r['ok'](cases))
                            row['hidden_ok'] = bool(r['ok'](hid))
                    except Exception as e:  # noqa: BLE001
                        row.update(found=False, error=type(e).__name__)
                    outq.put(row)
                    if row.get('hidden_ok'):
                        break                                   # solved: larger budgets are not run
        outq.put({'done': widx})
    except BaseException as e:  # noqa: BLE001
        outq.put({'done': widx, 'fatal': type(e).__name__})


def cmd_search(argv):
    out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
    groups = json.loads(Path(opt(argv, '--groups')).read_text(encoding='utf-8'))
    keys = list(groups['H12']) + list(groups['E12'])
    if opt(argv, '--keys'):
        keys = [k for k in keys if k in opt(argv, '--keys').split(',')]
    group_of = {k: ('H12' if k in groups['H12'] else 'E12') for k in keys}
    cfg = {'families': opt(argv, '--families'), 'io': opt(argv, '--io'), 'keys': keys, 'group_of': group_of,
           'budgets': [float(b) for b in opt(argv, '--budgets', '10,60,180,600').split(',')],
           'hidden': int(opt(argv, '--hidden', 32)), 'backend': opt(argv, '--backend', 'native3'),
           'traces': opt(argv, '--traces')}
    if cfg['traces']:
        Path(cfg['traces']).mkdir(parents=True, exist_ok=True)
    sets = int(opt(argv, '--sets', 3)); ns = [int(n) for n in opt(argv, '--ns', '8,16,32').split(',')]
    jobs = [(k, si, n) for k in sorted(keys, key=lambda k: (group_of[k] != 'H12', k)) for si in range(sets) for n in ns]
    from rei import bench
    topo = bench.topology()
    mode = 'physical' if topo.get('cpus') and topo.get('affinity_supported') else 'none'
    W = int(opt(argv, '--workers', 0)) or (len(bench.physical_cpus(topo)) or 2)
    plan = bench.plan_affinity(W, mode, topo)
    (out / 'config.json').write_text(json.dumps({**cfg, 'sets': sets, 'ns': ns, 'workers': W, 'jobs': len(jobs),
                                                 'cpu_model': topo.get('cpu_model'), 'version': VERSION,
                                                 'started': time.time()}, indent=1), encoding='utf-8')
    ctx = mp.get_context('spawn')
    jobq, outq = ctx.Queue(), ctx.Queue()
    for j in jobs:
        jobq.put(j)
    for _ in range(W):
        jobq.put(None)
    ps = [ctx.Process(target=worker, args=(w, plan[w], cfg, jobq, outq)) for w in range(W)]
    for p in ps:
        p.start()
    done, fatal = 0, []
    with open(out / 'rows.jsonl', 'w', encoding='utf-8') as f:
        while done < W:
            r = outq.get()
            if 'done' in r:
                done += 1
                if r.get('fatal'):
                    fatal.append(r)
                continue
            f.write(json.dumps(r) + '\n'); f.flush()
    for p in ps:
        p.join()
    (out / 'status.json').write_text(json.dumps({'fatal': fatal, 'finished': time.time()}), encoding='utf-8')
    print('search done', len(jobs), 'jobs', 'fatal' if fatal else 'ok')
    return 1 if fatal else 0


# ---- expressibility -----------------------------------------------------------------------------------------------------
def cmd_express(argv):
    from rei.solver import Rei, language, ab_ctx
    from exnihilo.cosmos import execute, dump, size
    out = Path(argv[0]); out.mkdir(parents=True, exist_ok=True)
    groups = json.loads(Path(opt(argv, '--groups')).read_text(encoding='utf-8'))
    wit = json.loads(Path(opt(argv, '--witnesses')).read_text(encoding='utf-8'))['witnesses']
    keys = list(groups['H12'])
    fns = load_concepts(opt(argv, '--families'), keys)
    sets = int(opt(argv, '--sets', 3))
    Rei(memory=False)
    res = {}
    with language(), ab_ctx():
        for key in keys:
            fk = key.split(':')[0]
            prof = io_profile(opt(argv, '--io'), fk)
            p = wit.get(key)
            if p is None:
                res[key] = {'witness': 'not found by the custodian'}; continue
            xs = []
            for si in range(sets):
                v, h = case_set(fns[key], key, si, prof)
                xs += [c['input'] for c in v + h]
            rng = random.Random(f'{VERSION}-express-{key}')
            while len(xs) < 3 * 64 + 500:
                x = gen_input(rng, prof)
                try:
                    fns[key](list(x)); xs.append(x)
                except Exception:  # noqa: BLE001
                    continue
            bad = 0
            for x in xs:
                try:
                    ok = dump(execute(p, list(x), {})) == dump(fns[key](list(x)))
                except ERR:
                    ok = False
                bad += not ok
            from rei.solver import calls
            from exnihilo import cosmos as _cos
            used = calls(p)
            res[key] = {'witness': 'verified' if bad == 0 else 'fails', 'checked_inputs': len(xs), 'mismatches': bad,
                        'size_nodes': size(p),
                        'forms': {'element_body': bool(used & set(_cos.HIGHER)),          # generic operator forms only
                                  'broadcast_whole_list_value': 'e_scan2h' in used,
                                  'paired_rows': 'zip' in used,
                                  'composed_constant': sum(1 for n in used if n == 'd_mul') > 0}}
    summ = {'H12_with_verified_witness': sum(1 for r in res.values() if r.get('witness') == 'verified'),
            'H12_witness_fails': sum(1 for r in res.values() if r.get('witness') == 'fails'),
            'H12_not_found_by_custodian': sum(1 for r in res.values() if r.get('witness', '').startswith('not found')),
            'sizes_verified': sorted(r['size_nodes'] for r in res.values() if r.get('witness') == 'verified'), 'per_key': res}
    (out / 'express.json').write_bytes((json.dumps(summ, indent=1) + '\n').encode())
    print(json.dumps({k: v for k, v in summ.items() if k != 'per_key'}))
    return 0


if __name__ == '__main__':
    cmd, rest = sys.argv[1], sys.argv[2:]
    sys.exit({'search': cmd_search, 'express': cmd_express}[cmd](rest))
