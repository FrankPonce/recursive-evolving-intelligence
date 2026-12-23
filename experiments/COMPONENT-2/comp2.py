"""COMPONENT-2 (PLAN.md): does piece-first search (COMPONENT-1's SEEDED+H+PIECES) teach more concepts it was not designed on? CUSTODIAN RUN.

    python3 -I comp2.py run     --material DIR|toys --out DIR [--workers N] [--secs 10] [--relearn 5]
    python3 -I comp2.py verdict --out DIR
    python3 -I comp2.py identity --out DIR --compound ROWS      (after the freeze and both runs: SEEDED+H against COMPOUND-1's cp1)

The procedure is NOT here: every lesson is comp1.chain (experiments/COMPONENT-1/comp1.py, as at 1286aa7) and the control is LESSONS-2's. This file
only hands them COMPOUND-1's material, with each `use` written out (the full lesson, nothing held), and counts. rows.jsonl: ids, flags, counts.
"""
import argparse
import collections
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in ('COMPOUND-1', 'COMPONENT-1'): sys.path.insert(0, str(HERE.parent / p))
import material as M  # noqa: E402  (COMPOUND-1's reader)
import comp1 as C1  # noqa: E402
KT, L2M = C1.KT, C1.L2M
H, P, NO = 'SEEDED+H', 'SEEDED+H+PIECES', 'CONTROL'
CAP = 300.0                                            # LESSONS-3's cap for the control


def install(spec):
    """COMPOUND-1's material as a kill-test material named 'compound' (the name its own cases are drawn under); {id: concept}"""
    cs, mod, _ = M.load(spec); wits = {i: c['witness'] for i, c in cs.items()}
    KT._MAT['compound'] = ([{'id': i, 'set': c['batch'], 'module': 'm', 'witnesses': [M.expand_uses(c['witness'], wits, set())[0]]} for i, c in sorted(cs.items())], {'m': mod}); return cs


def job(a):
    """one concept in one arm, in its own process"""
    spec, cid, arm, secs, relearn = a; row = {'id': cid, 'arm': arm}
    try:
        c = install(spec)[cid]; KT._stones()
        from rei import backend, taught
        falls = [0]; plain = taught.store_types

        def counted(cases): r = plain(cases); falls[0] += bool(r[2]); return r
        taught.store_types = counted                                       # counts only: how often a step was stored through the type fallback
        try: row = L2M.control(('compound', cid, secs, relearn)) if arm == NO else C1.chain(('compound', cid, arm, secs, relearn))
        finally: taught.store_types = plain
        row.update(domain=c['domain'], batch=c['batch'], earlier=bool(c.get('earlier')), uses_a='"use"' in json.dumps(c['witness']), types_fallback=falls[0], backend=backend.APPLIED[0])
    except Exception as e:  # noqa: BLE001  (type only)
        row['error'] = type(e).__name__
    return row


def run(a):
    out = Path(a.out)
    if (out / 'rows.jsonl').exists(): sys.exit('refused: this folder already holds a run')
    out.mkdir(parents=True, exist_ok=True); ids = sorted(install(a.material)); most = collections.defaultdict(float)
    rows = KT._pool(job, [(a.material, i, x, a.secs, a.relearn) for i in ids for x in (H, P)], a.workers)
    for r in rows: most[r['id']] = max(most[r['id']], r.get('work', 0.0))
    rows += KT._pool(job, [(a.material, i, NO, max(a.secs, min(CAP, most[i])), a.relearn) for i in ids], a.workers)      # LESSONS-3's control: the larger work of the two lessons
    rows.sort(key=lambda r: (r['id'], r['arm'])); (out / 'rows.jsonl').write_text(''.join(json.dumps(r, sort_keys=True) + '\n' for r in rows), encoding='utf-8'); return verdict(out)


def asked(r): return r.get('taught_outer', 0) + r.get('taught_element', 0)


def read(f): return [json.loads(l) for l in Path(f).read_text(encoding='utf-8').splitlines() if l.strip()]


def compare(rows, a=P, b=H): return {k: v for k, v in L2M.paired(rows, a, b).items() if not k.endswith('_ids')}


def by_domain(rows):
    """the same score with the domain as the unit: concepts of one domain share a topic and often an A concept"""
    s = {x: collections.Counter({r['domain']: 0 for r in rows}) for x in (P, H)}
    for r in rows:
        if r['arm'] in s: s[r['arm']][r['domain']] += r['acquired'] - 2 * r['kept_wrong_concept']
    return M.paired(s[P], s[H])


def verdict(out):
    rows = read(Path(out) / 'rows.jsonl'); err = collections.Counter(r['error'] for r in rows if 'error' in r); steps = sum(map(asked, rows)); bad = sum(r.get('step_errors', 0) for r in rows)
    n = collections.Counter(r['arm'] for r in rows); rep = {'errors': dict(err), 'step_errors': bad, 'rows': dict(n), 'backend': dict(collections.Counter(str(r.get('backend')) for r in rows))}
    if err or 100 * bad > steps or len({n[x] for x in (H, P, NO)}) != 1: rep['verdict'] = 'INVALID'
    else:
        of = lambda f: [r for r in rows if f(r)]  # noqa: E731
        size = {r['id']: asked(r) for r in rows if r['arm'] == H}; alone = {r['id'] for r in rows if r['arm'] == NO and r['acquired']}; B = of(lambda r: r['batch'] == 'B')
        rep['batch B (the rule)'] = main = compare(B)
        rep['verdict'] = 'GO' if main['net'] > 0 and main['p_one_sided'] < 0.05 else 'PROMISING' if main['net'] > 0 else 'DROP'
        rep['beside it'] = {'batch B, domain as the unit': by_domain(B), 'batch B, missed without a lesson': compare([r for r in B if r['id'] not in alone]), 'batch B, not known from earlier sets': compare([r for r in B if not r['earlier']]),
                            'batch B, uses an A concept': compare([r for r in B if r['uses_a']]), 'batch B, uses none': compare([r for r in B if not r['uses_a']]), 'batch A': compare(of(lambda r: r['batch'] == 'A')), 'batch A, missed without a lesson': compare(of(lambda r: r['batch'] == 'A' and r['id'] not in alone)),
                            **{f'both batches, {k} asked steps': compare(of(lambda r, lo=lo, hi=hi: lo <= size[r['id']] <= hi)) for k, lo, hi in (('up to 4', 0, 4), ('5 to 8', 5, 8), ('more than 8', 9, 999))}}
        rep['arms'] = {b: {x: {'acquired': sum(r['acquired'] for r in v), 'kept_wrong': sum(r['kept_wrong_concept'] for r in v), 'work': round(sum(r['work'] for r in v), 1), **{k: sum(r.get(k, 0) for r in v) for k in ('pre_pieces', 'pre_pieces_found', 'pre_pieces_found_gate_rejected', 'kept_wrong', 'store_failed', 'types_fallback')
                           if k != 'kept_wrong'}, 'kept_wrong_pieces': sum(r.get('kept_wrong', 0) for r in v)} for x in (H, P, NO) for v in [of(lambda r: r['batch'] == b and r['arm'] == x)]} for b in ('A', 'B')}
    (Path(out) / 'verdict.json').write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8'); print(json.dumps(rep, indent=1)); return rep


def identity(out, compound):
    """SEEDED+H here against COMPOUND-1's full lessons with nothing held. Counts only; it changes no verdict. Rows stored through the type fallback, which COMPOUND-1
    does not have, are counted apart."""
    theirs = {(r['id']): r for r in read(compound) if (r['kind'], r['arm']) in (('A', 'A'), ('B', 'NONE-FULL')) and 'error' not in r}; ours = {r['id']: r for r in read(Path(out) / 'rows.jsonl') if r['arm'] == H and 'error' not in r}
    key = lambda r, k: (r['acquired'], r['kept_wrong_concept'], r['work'], k)  # noqa: E731
    same = lambda i: key(ours[i], (asked(ours[i]), ours[i].get('kept_outer', 0) + ours[i].get('kept_element', 0))) == key(theirs[i], (theirs[i].get('asked', 0), theirs[i].get('kept', 0)))  # noqa: E731
    both = sorted(set(ours) & set(theirs)); fall = [i for i in both if ours[i]['types_fallback']]; rest = [i for i in both if i not in fall]
    rep = {'compared': len(both), 'without the type fallback': len(rest), 'of these equal': sum(map(same, rest)), 'different': [i for i in rest if not same(i)], 'with the type fallback': len(fall), 'of those equal': sum(map(same, fall))}
    print(json.dumps(rep, indent=1)); return rep


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=('run', 'verdict', 'identity')); ap.add_argument('--material'); ap.add_argument('--out', required=True); ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--relearn', type=float, default=5.0); ap.add_argument('--compound'); a = ap.parse_args()
    if a.cmd == 'run': run(a)
    elif a.cmd == 'verdict': verdict(a.out)
    else: identity(a.out, a.compound)
