"""CA1 — controlling the cost of accumulated knowledge (DEVELOPMENT; spent data: BIG-bench list_functions, H28 seeds).

Long-term archive = union of the four frozen H28 seeds (deduplicated). Each arm decides what is ACCESSIBLE to the
enumerator and when; every selection/scheduling cost is inside the same wall-clock budget per task.

  A empty            plain OE enumeration, full budget
  B full             whole archive, every entry costs 1 level (as in H28)
  Bp full-priced     whole archive, entry cost = its operator count (description length: never a shortcut beyond size)
  P2, P4             whole archive, every macro costs 2 / 4 levels (intermediate prices; Codex, Bee-search-like)
  C random-fixed     random 6 entries
  D random-rotating  5 slices, each a fresh enumerator with a different random 6 entries
  E structural       6 entries ranked by relevance to the VISIBLE examples (output kind; overlap of the entry's output
                     on the inputs with the target outputs). No hidden data.
  F historical       6 entries with the highest utility on the LEARNING split (entry occurs in a winning program of
                     the H28 list_functions run on a learning task); evaluated only on the held-out split
  G finishing        plain enumeration, plus after each completed level every archive entry is tried as a LAST step on
                     every program found so far (relevance during reasoning, not only at the input); charged
  H portfolio        65 % plain enumeration, 25 % E-selected library, 10 % random 6 (sequential slices)
Oracle (diagnostic upper bound, not an arm): union over arms.

  python examples/ca1.py run OUT.json [--seconds 10] [--workers 6] [--arms A,B,...]
"""
import hashlib
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import execute, dump, kind, contains_memory, contains_sub, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402
from seed_eval import load_family, ops, ERR  # noqa: E402

SEEDS = ['astra', 'conventional', 'opus', 'discovered']; K = 6


def archive():
    out, seen = [], set()
    for s in SEEDS:
        d = json.loads((ROOT / 'research' / 'seeds' / f'{s}.json').read_text(encoding='utf-8'))
        for m in d.get('macros', []):
            key = ('m', dump(m['body']))
            if key not in seen: seen.add(key); out.append({'type': 'macro', 'kind': m['kind'], 'body': m['body'], 'seed': s})
        for f in d.get('element_functions', []):
            key = ('f', f['in'], f['out'], dump(f['body']))
            if key not in seen: seen.add(key); out.append({'type': 'elem', 'in': f['in'], 'out': f['out'], 'body': f['body'], 'seed': s})
    for i, e in enumerate(out): e['id'] = i
    return out


def split(tasks):
    """Deterministic learn/eval split by hash of the task id (not by content)."""
    h = lambda t: int(hashlib.sha256(t['id'].encode()).hexdigest(), 16) % 2
    return [t for t in tasks if h(t) == 0], [t for t in tasks if h(t) == 1]


def historical_utility(arch, learn_ids):
    """Utility of each entry = number of LEARNING tasks whose hidden-correct H28 program (any seed) contains it."""
    rows = json.loads((ROOT / 'results' / 'h28-v1-2026-12-01' / 'list_functions.json').read_text(encoding='utf-8'))['rows']
    progs = [r['program'] for r in rows if r['hidden_ok'] and r['task'] in learn_ids]
    util = {}
    for e in arch:
        if e['type'] == 'macro': util[e['id']] = sum(1 for p in progs if contains_memory(p, [e['body']]))
        else: util[e['id']] = sum(1 for p in progs if contains_sub(p, e['body']))
    return util


def solve(task, entries, seconds, macro_cost='one', finishing=None):
    """One enumerator run with the given accessible entries. Returns (program or None, levels)."""
    xs, seen = [], set()
    for c in task['cases']:
        if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
    k = kind(xs[0])
    price = lambda e: max(1, ops(e['body'])) if macro_cost == 'ops' else (macro_cost if isinstance(macro_cost, int) else 1)
    macros = [(e['kind'], e['body'], price(e)) for e in entries if e['type'] == 'macro' and e['kind'] == k]
    e_ = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, macros); e_.run(0.0)
    pools = {key: list(v) for key, v in e_.pools.items()}
    for f in entries:
        if f['type'] == 'elem':
            pool = pools.setdefault((f['in'], f['out']), [])
            if all(dump(b) != dump(f['body']) for b, _ in pool): pool.append((f['body'], max(1, ops(f['body']))))  # no duplicates
    e_.pools = pools
    t0 = time.perf_counter(); levels = 0
    if not finishing:
        levels = e_.run(seconds)
    else:
        # Level by level; after each completed level, try every archive macro as a final step on all programs so far.
        done = 0
        while time.perf_counter() - t0 < seconds and done < 12:
            got = e_.run(max(0.0, seconds - (time.perf_counter() - t0)), max_level=done + 1, start=done + 1)
            if got <= done: break
            done = got
            hit = _finish(task, e_, finishing, k, t0, seconds)
            if hit is not None: return hit, done
        levels = done
    for t in e_.trials:
        if _fits(t['program'], task['cases']): return t['program'], levels
    return None, levels


def _fits(p, cases):
    try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except ERR: return False


def _finish(task, e_, entries, k, t0, seconds):
    from exnihilo.cosmos import substitute
    for lvl, items in sorted(e_.levels['t'].items()):
        for p, pk in items:
            for e in entries:
                if e['type'] != 'macro' or e['kind'] != pk: continue
                if time.perf_counter() - t0 >= seconds: return None
                q = substitute(e['body'], p)
                if _fits(q, task['cases']): return q
    return None


def relevance(task, e):
    """Visible-example relevance of a macro: output kind match + overlap of its outputs with the targets."""
    if e['type'] != 'macro': return -1.0
    outs = [c['output'] for c in task['cases']]; sc = 0.0
    for c in task['cases']:
        try: y = execute(e['body'], c['input'], {})
        except ERR: return -1.0
        o = c['output']
        if type(y) is type(o): sc += 0.5
        if isinstance(y, list) and isinstance(o, list) and o:
            sc += len(set(map(dump, y)) & set(map(dump, o))) / len(set(map(dump, o)))
        elif dump(y) == dump(o): sc += 1
    return sc / len(task['cases'])


def job(a):
    arm, task, arch, util, seconds, seed = a; rng = random.Random(seed); t0 = time.perf_counter()
    with installed(A3), higher_installed(HIGHER_OPS):
        k = kind(task['cases'][0]['input'])
        usable = [e for e in arch if e['type'] == 'elem' or e['kind'] == k]
        prog, lv = None, 0
        if arm == 'A': prog, lv = solve(task, [], seconds)
        elif arm == 'B': prog, lv = solve(task, usable, seconds)
        elif arm == 'Bp': prog, lv = solve(task, usable, seconds, macro_cost='ops')
        elif arm in ('P2', 'P4'): prog, lv = solve(task, usable, seconds, macro_cost=int(arm[1]))
        elif arm == 'C': prog, lv = solve(task, rng.sample(usable, min(K, len(usable))), seconds)
        elif arm == 'D':
            for i in range(5):
                left = seconds - (time.perf_counter() - t0)
                if left <= 0: break
                prog, lv = solve(task, rng.sample(usable, min(K, len(usable))), min(left, seconds / 5))
                if prog: break
        elif arm == 'E':
            sel = sorted(usable, key=lambda e: (-relevance(task, e), e['id']))[:K]
            prog, lv = solve(task, sel, seconds - (time.perf_counter() - t0))
        elif arm == 'F':
            sel = sorted(usable, key=lambda e: (-util.get(e['id'], 0), e['id']))[:K]
            prog, lv = solve(task, sel, seconds)
        elif arm == 'G': prog, lv = solve(task, [], seconds, finishing=[e for e in usable if e['type'] == 'macro'])
        elif arm == 'H':
            prog, lv = solve(task, [], 0.65 * seconds)
            if not prog:
                sel = sorted(usable, key=lambda e: (-relevance(task, e), e['id']))[:K]
                prog, _ = solve(task, sel, max(0.0, 0.90 * seconds - (time.perf_counter() - t0)))
            if not prog: prog, _ = solve(task, rng.sample(usable, min(K, len(usable))), max(0.0, seconds - (time.perf_counter() - t0)))
        hidden = bool(prog) and _fits(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'solved': prog is not None, 'hidden_ok': hidden, 'levels': lv,
            'seconds': round(time.perf_counter() - t0, 3), 'program': prog}


ARMS = ['A', 'B', 'Bp', 'C', 'D', 'E', 'F', 'G', 'H', 'P2', 'P4']


def main(argv):
    out = Path(argv[1]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seconds = float(opt('--seconds', 10)); W = int(opt('--workers', 6)); arms = opt('--arms', ','.join(ARMS)).split(',')
    limit = int(opt('--limit', 0))
    tasks, _ = load_family('lf:' + str(ROOT / 'data' / 'external' / 'list_functions'))
    learn, ev = split(tasks)
    if limit: ev = ev[:limit]
    arch = archive(); util = historical_utility(arch, {t['id'] for t in learn})
    jobs = [(a, t, arch, util, seconds, 7 + i) for a in arms for i, t in enumerate(ev)]; random.Random(11).shuffle(jobs)
    with Pool(W) as p: rows = p.map(job, jobs, chunksize=1)
    summ = {a: sum(r['hidden_ok'] for r in rows if r['arm'] == a) for a in arms}
    res = {'status': 'development (spent data)', 'seconds': seconds, 'workers': W, 'eval_tasks': len(ev), 'learn_tasks': len(learn),
           'archive_entries': len(arch), 'k': K, 'summary': summ, 'oracle_union': sum(any(r['hidden_ok'] for r in rows if r['task'] == t['id']) for t in ev),
           'top_historical': sorted(util.items(), key=lambda x: -x[1])[:K], 'rows': rows}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
