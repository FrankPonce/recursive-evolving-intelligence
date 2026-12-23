"""CLASSIFY helper (CLASSIFY-BRIEF.md): prepare the blind input, score the fake self-check, and aggregate classifier
runs. CUSTODIAN ONLY (prepare reads concept sources); aggregate outputs counts only.

    py -3.12 -I classify_aggregate.py prepare --a0 A0_OUT --families FAMILY_JSON_DIR --out classify_input.jsonl [--seed 20261220]
    py -3.12 -I classify_aggregate.py fakes --out classify_fakes.jsonl          (the brief's ten fakes, ids k01..k10)
    py -3.12 -I classify_aggregate.py selfcheck --runs FAKE_RUN1.jsonl [FAKE_RUN2.jsonl]
    py -3.12 -I classify_aggregate.py aggregate --runs RUN1.jsonl RUN2.jsonl [RUN3.jsonl] --a0 A0_OUT
                                      [--expr2 EXPR2_JSONL] [--full CPSFULL_JSONL] [--out SUMMARY.json]
    py -3.12 -I classify_aggregate.py --check                                     (synthetic records only)
"""
import collections
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

LABELS = ('MAP_ARITH', 'FILTER_PRED', 'COND_ELEM', 'STAT_IN_ELEM', 'TWO_LIST_ELEMWISE', 'WINDOW', 'INDEX_SIMPLE',
          'INDEX_BEYOND', 'SCAN_SMALL', 'SCAN_LARGE', 'MULTI_PASS', 'SORT_KEY', 'GROUP_RUNS', 'CONSTANTS',
          'SHAPE_CHANGE', 'STRUCTURAL', 'OTHER')
EXPR = ('yes', 'with_A1', 'with_A2', 'with_A1_A2', 'with_other', 'no', 'uncertain')

FAKES = {
    'k01': ('def k01(xs): return [3 * v + 2 for v in xs]', 'MAP_ARITH', ('yes',)),
    'k02': ('def k02(xs): return [v for v in xs if v % 3 == 1]', 'FILTER_PRED', ('yes',)),
    'k03': ('def k03(xs): return [v for v in xs if v * len(xs) > sum(xs)]', 'STAT_IN_ELEM', ('with_A2',)),
    'k04': ('def k04(xs): return [a - b for a, b in zip(xs, sorted(xs))]', 'TWO_LIST_ELEMWISE', ('with_A1',)),
    'k05': ('def k05(xs): return [xs[i] + (xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))]', 'WINDOW', ('yes',)),
    'k06': ('def k06(xs): return [v + i for i, v in enumerate(xs)]', 'INDEX_SIMPLE', ('yes',)),
    'k07': ('def k07(xs): return [v for v in xs if sum(1 for w in xs if w < v) % 2 == 0]', 'MULTI_PASS', ('no',)),
    'k08': ('def k08(xs):\n    out = []\n    for v in xs:\n        if out and out[-1][0] == v: out[-1][1] += 1\n'
            '        else: out.append([v, 1])\n    return [c for _, c in out]', 'GROUP_RUNS', ('no',)),
    'k09': ('def k09(xs): return sorted(xs, key=lambda v: (v % 5, v))', 'SORT_KEY', ('no', 'with_other')),
    'k10': ('def k10(xs): return [v if v > 10 else -v for v in xs]', 'COND_ELEM', ('yes',)),
}


def load(path):
    out = {}
    for l in open(path, encoding='utf-8'):
        l = l.strip()
        if not l:
            continue
        r = json.loads(l)
        out[r['id']] = r
    return out


def valid(r, sources=None):
    """Schema and leak checks: known labels, known expressibility value, short note, no code-like text."""
    if r.get('primary') not in LABELS or not all(x in LABELS for x in r.get('labels') or []):
        return False
    if r.get('rei_expressible') not in EXPR:
        return False
    note = r.get('note') or ''
    if len(note.split()) > 12 or re.search(r'def |lambda|\[|\]|\(|\)|=|\d', note):
        return False
    if sources and r['id'] in sources:
        toks = set(re.findall(r'[A-Za-z_]\w{3,}', sources[r['id']])) - {'return', 'range', 'list', 'sorted', 'enumerate',
                                                                       'sum', 'len', 'zip', 'else', 'lambda', 'for'}
        if any(t in note for t in toks):
            return False
    return True


def resolve(runs):
    """Majority per field over 2-3 runs; ties -> 'uncertain' (rei_expressible) / 'OTHER' (primary)."""
    ids = set().union(*[set(r) for r in runs])
    out, agree = {}, collections.Counter()
    for i in sorted(ids):
        rs = [r[i] for r in runs if i in r and valid(r[i])]
        if not rs:
            out[i] = {'id': i, 'primary': 'OTHER', 'rei_expressible': 'uncertain', 'labels': [], 'invalid': True}
            continue
        res = {'id': i}
        for f, tie in (('primary', 'OTHER'), ('rei_expressible', 'uncertain')):
            c = collections.Counter(r[f] for r in rs).most_common()
            res[f] = c[0][0] if len(c) == 1 or c[0][1] > c[1][1] else tie
            agree[f] += len(rs) >= 2 and rs[0][f] == rs[1][f]
        lab = collections.Counter(x for r in rs for x in set(r.get('labels') or []))
        res['labels'] = sorted(x for x, n in lab.items() if n * 2 > len(rs) or (len(rs) == 1))
        out[i] = res
    n2 = sum(1 for i in ids if sum(i in r for r in runs) >= 2)
    return out, {f: f'{agree[f]}/{n2}' for f in ('primary', 'rei_expressible')}


def selfcheck(paths):
    res = {}
    for p in paths:
        r = load(p)
        prim = sum(r.get(k, {}).get('primary') == FAKES[k][1] for k in FAKES)
        expr = sum(r.get(k, {}).get('rei_expressible') in FAKES[k][2] for k in FAKES)
        bad = sum(not valid(r[k], {k: FAKES[k][0]}) for k in FAKES if k in r)
        res[p] = {'primary matches': prim, 'expressibility matches': expr, 'invalid records': bad,
                  'passed': prim >= 8 and expr >= 8 and bad == 0}
    ok = all(v['passed'] for v in res.values())
    print(json.dumps(res, indent=1)); print('CLASSIFY SELF-CHECK:', 'PASSED' if ok else 'FAILED')
    return ok


def groups_of(a0):
    g = {}
    for l in open(Path(a0) / 'acquirability.jsonl', encoding='utf-8'):
        r = json.loads(l)
        for e in r.get('concept_audit') or []:
            g[e['id']] = g.get(e['id'], False) or e['class'] == 'held'
    return {k: ('ever held' if v else 'never held') for k, v in g.items()}


def reached(a0, full):
    res = {}
    p = Path(a0) / 'concept_screen.jsonl'
    if p.exists():
        for l in open(p, encoding='utf-8'):
            r = json.loads(l)
            if 'methods' in r:
                res[r['id']] = any(v == 'hidden' for v in r['methods'].values())
    if full and Path(full).exists():
        for l in open(full, encoding='utf-8'):
            r = json.loads(l)
            if 'scales' in r:
                res[r['id']] = res.get(r['id'], False) or any(v['hidden_ok'] for v in r['scales'].values())
    return res


def aggregate(runs, a0, expr2=None, full=None):
    res, agreement = resolve([load(p) for p in runs])
    grp = groups_of(a0)
    rch = reached(a0, full)
    ex = {}
    if expr2 and Path(expr2).exists():
        for l in open(expr2, encoding='utf-8'):
            r = json.loads(l)
            if 'reading' in r:
                ex[r['id']] = 'current' if r['reading'].startswith('current') else r['reading']

    def block(ids):
        rs = [res[i] for i in ids if i in res]
        return {'concepts': len(rs),
                'primary': dict(collections.Counter(r['primary'] for r in rs).most_common()),
                'labels (any)': dict(collections.Counter(x for r in rs for x in r['labels']).most_common()),
                'rei_expressible': dict(collections.Counter(r['rei_expressible'] for r in rs).most_common()),
                'rei_expressible x EXPR-2': dict(collections.Counter(f"{r['rei_expressible']} | {ex.get(r['id'], 'n/a')}"
                                                                      for r in rs).most_common())}
    out = {'diagnostic': 'CLASSIFY: blind construct / expressibility classification (LABELLED DIAGNOSTIC; counts only)',
           'runs': len(runs), 'inter-run agreement (first two runs)': agreement,
           'invalid or missing': sum(bool(r.get('invalid')) for r in res.values()),
           'classified ids not in the audit': sum(i not in grp for i in res)}
    for g in ('never held', 'ever held'):
        ids = [i for i, v in grp.items() if v == g]
        out[g] = block(ids)
        if rch:
            out[g + ', reached by nothing (CPS / CPS-FULL)'] = block([i for i in ids if not rch.get(i)])
    eh = [res[i] for i, v in grp.items() if v == 'ever held' and i in res]
    out['calibration: ever-held concepts classified "no"'] = f"{sum(r['rei_expressible'] == 'no' for r in eh)}/{len(eh)}"
    return out


def prepare(a0, fam_dir, out_path, seed):
    import analyst as A
    grp = groups_of(a0)
    fams = set()
    for l in open(Path(a0) / 'acquirability.jsonl', encoding='utf-8'):
        fams.add(json.loads(l)['meta']['family'])
    rows = []
    for fam in sorted(fams):
        srcs, _ = A.load_family(fam_dir, fam)
        for label, src in sorted(srcs.items()):
            d = A.op_id(fam, label, src)
            if d in grp:
                rows.append({'id': d, 'source': src})
    random.Random(seed).shuffle(rows)
    with open(out_path, 'w', encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    print(f'{len(rows)} concepts written (of {len(grp)} digests)')


def check():
    good = [{'id': k, 'labels': [FAKES[k][1]], 'primary': FAKES[k][1], 'rei_expressible': FAKES[k][2][0], 'rei_ops': [],
             'est_size': None, 'note': ''} for k in FAKES]
    tmp = Path(HERE / '_classify_check'); tmp.mkdir(exist_ok=True)
    for name, rows in (('a', good), ('b', good[:9] + [dict(good[9], primary='MAP_ARITH')]),
                       ('bad', [dict(good[0], note='uses xs[i] * 3 == v')] + good[1:])):
        with open(tmp / f'{name}.jsonl', 'w', encoding='utf-8') as f:
            for r in rows:
                f.write(json.dumps(r) + '\n')
    assert selfcheck([str(tmp / 'a.jsonl'), str(tmp / 'b.jsonl')])
    assert not selfcheck([str(tmp / 'bad.jsonl')])                  # a code-like note fails the leak check
    res, agr = resolve([load(tmp / 'a.jsonl'), load(tmp / 'b.jsonl')])
    assert res['k10']['primary'] == 'OTHER' and agr['primary'] == '9/10', (res['k10'], agr)
    res3, _ = resolve([load(tmp / 'a.jsonl'), load(tmp / 'b.jsonl'), load(tmp / 'a.jsonl')])
    assert res3['k10']['primary'] == 'COND_ELEM'
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    print('classify_aggregate check PASSED')


if __name__ == '__main__':
    import run as D
    cmd = sys.argv[1]
    if cmd == '--check':
        check()
    elif cmd == 'fakes':
        with open(D.opt('--out', 'classify_fakes.jsonl'), 'w', encoding='utf-8') as f:
            for k, (src, _, _) in FAKES.items():
                f.write(json.dumps({'id': k, 'source': src}) + '\n')
    elif cmd == 'selfcheck':
        i = sys.argv.index('--runs')
        sys.exit(0 if selfcheck([a for a in sys.argv[i + 1:] if not a.startswith('--')]) else 1)
    elif cmd == 'prepare':
        prepare(D.opt('--a0'), D.opt('--families'), D.opt('--out', 'classify_input.jsonl'), int(D.opt('--seed', 20261220)))
    elif cmd == 'aggregate':
        i = sys.argv.index('--runs')
        runs = []
        for a in sys.argv[i + 1:]:
            if a.startswith('--'):
                break
            runs.append(a)
        s = aggregate(runs, D.opt('--a0'), D.opt('--expr2'), D.opt('--full'))
        if D.opt('--out'):
            Path(D.opt('--out')).write_text(json.dumps(s, indent=1))
        print(json.dumps(s, indent=1))
