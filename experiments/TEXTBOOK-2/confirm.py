"""TEXTBOOK-2: the runner's helpers and the verdict under PLAN.md (frozen). Prints counts only.

    python confirm.py code                        exit 1 unless solver, textbook, picker and charge are TEXTBOOK-1's (7f348be)
    python confirm.py stage FAM TASKS [--limit N] checks the 16 session files (names and SHA-256), writes TASKS/all.jsonl and TASKS/again.jsonl
    python confirm.py strip RAW NAME OUT          RAW/NAME/rows-w*.jsonl -> OUT/NAME.jsonl: ids, flags and counts, nothing else
    python confirm.py same RAW A B                every row of B equals A's in all fields but the clock; exit 1 if not
    python confirm.py final OUT [--smoke]         prints verdict.md, writes verdict.json; exit 1 if a check fails
"""
import glob
import hashlib
import importlib.util
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('tb1_verdict', HERE.parent / 'TEXTBOOK-1' / 'verdict.py'); V = importlib.util.module_from_spec(_s); _s.loader.exec_module(V)
CODE = {'tree': 'ddc74e1442a03c23da0d947d1091c9a1e32cb1c807c2ae722630076b8cf36401'}
FILES = {'offer.py': '304002bb65ebde4d2d646def6473becadf480c1ba08ef9b4cf6809ae022c8133', 'textbook.py': 'd3d19578f4eb4ea808f5fa75f405c58c84b254a81c4e9d59670735cd92dbf3ee'}
IO = {'F0A': '5a75c52a87845f6b', 'F0B': 'fde1c15c59ca985e', 'F1A': '062f47aec6ccf9b7', 'F1B': '1a3ad87329cfb4f6',      # from
      'F2A': 'e0959df50bd710b2', 'F2B': '3b1b26c33efbaf23', 'F3A': '612d03b5e3a0c431', 'F3B': 'f1c9dd065a30c00c',      # CTX-1b's
      'F4A': '9c4eeb9c1aae8bce', 'F4B': '64c520d4712cf954', 'F5A': 'c91aee01f89ccf8c', 'F5B': 'a7db5b7aff0978cb',      # PLAN.md
      'F6A': 'eeb4b9e5be57d31d', 'F6B': '49c84f1e7d7e0335', 'F7A': '6dd45a77cb411def', 'F7B': 'fec7c8b82dd0eeae'}
FAMILIES = [f'F{i}' for i in range(8)]
ARMS = ('BASE', 'PICK6', 'PLACEBO')
ALPHA = 0.05
TB1 = {'dev83': {'tasks': 77, 'gained': 5, 'lost': 2, 'more_wrong': 1}, 'sm55': {'tasks': 55, 'gained': 0, 'lost': 1, 'more_wrong': 0}}   # PICK6 in TEXTBOOK-1
KEEP = ('id', 'found', 'fit', 'hidden_kernel', 'exhausted', 'units', 'wall_s', 'cpu_s')


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def code():
    ok = V.tree(HERE.parents[1]) == CODE['tree'] and all(sha(HERE.parent / 'TEXTBOOK-1' / f) == h for f, h in FILES.items())
    print('code: solver, textbook, picker and charge', 'are those of TEXTBOOK-1' if ok else 'DIFFER from TEXTBOOK-1'); return 0 if ok else 1


def stage(fam, out, limit=0):
    found = {}
    for f in sorted(Path(fam).rglob('F[0-7][AB]-io.json')): found.setdefault(f.name[:3], f)
    bad = [s for s in IO if s not in found or not sha(found[s]).startswith(IO[s])]
    if bad: print(f'data/fam: {len(bad)} of 16 session files are missing or differ from the recorded hash: {" ".join(bad)}'); return 1
    tasks = [json.dumps({'id': f"{s}:{t['id']}", 'cases': t['cases'], 'hidden': t.get('hidden', [])}) for s in IO for t in json.loads(found[s].read_text(encoding='utf-8'))['tasks']]
    if limit: tasks = tasks[::max(1, len(tasks) // limit)][:limit]
    out = Path(out); out.mkdir(parents=True)
    (out / 'all.jsonl').write_text(''.join(t + '\n' for t in tasks), encoding='utf-8')
    (out / 'again.jsonl').write_text(''.join(t + '\n' for t in tasks[::-4]), encoding='utf-8')
    print(f'tasks: {len(tasks)} from 16 sessions, {len(tasks[::-4])} to repeat'); return 0 if limit or len(tasks) == 1184 else 1


def strip(raw, name, out):
    tb = V.textbook_names(); lines = []
    for f in sorted(glob.glob(str(Path(raw) / name / 'rows-w*.jsonl'))):
        for r in map(json.loads, open(f, encoding='utf-8')):
            k = {x: r[x] for x in KEEP if x in r}; t = r.get('textbook') or {}
            k.update(offered=t.get('offered', 0), picker_visits=t.get('picker_visits', 0), uses_function=bool(V.calls(json.loads(r.get('program') or 'null')) & tb))
            if 'error' in r: k['error'] = r['error'].split(':', 1)[0]
            lines.append(json.dumps(k))
    (Path(out) / f'{name}.jsonl').write_text(''.join(x + '\n' for x in lines), encoding='utf-8')
    print(f'{name}: {len(lines)} rows, ids, flags and counts kept'); return 0 if lines else 1


def same(raw, a, b):
    a, b = V.G0.bench_rows(Path(raw) / a), V.G0.bench_rows(Path(raw) / b)
    n = len({d[0] for d in V.G0.differences({k: r for k, r in a.items() if k in b}, b)})
    print(f'repeated rows: {len(b)}, differing: {n}'); return 0 if b and not n else 1


def flip_p(xs):
    """one-sided exact sign-flip test on the family scores"""
    return sum(sum(s * x for s, x in zip(signs, xs)) >= sum(xs) for signs in itertools.product((1, -1), repeat=len(xs))) / 2 ** len(xs)


def compare(base, rows):
    (g0, w0), (g, w) = V.G0.score(base), V.G0.score(rows)
    per = {f: sum(i.startswith(f) for i in g) - sum(i.startswith(f) for i in g0) - 2 * (sum(i.startswith(f) for i in w) - sum(i.startswith(f) for i in w0)) for f in FAMILIES}
    return {'right': len(g), 'wrong': len(w), 'score': len(g) - len(g0) - 2 * (len(w) - len(w0)), 'families': per, 'positive_families': sum(v > 0 for v in per.values()), 'family_p': flip_p(list(per.values())),
            'gained': len(g - g0), 'lost': len(g0 - g), 'more_wrong': len(w) - len(w0), 'p': V.sign_p(len(g - g0), len(g0 - g))}


def decide(r, placebo):
    if r['score'] <= 0: return 'NO GAIN'
    if r['p'] >= ALPHA: return 'PROMISING'
    return 'CONFIRMED' if r['score'] > placebo else 'NOT ABOVE PLACEBO'


def elsewhere(r):
    """the look at everything outside dev592, written before this run: (may the sm55 block be lifted, {name: (gained, lost, score, p of harm)})"""
    sets = {**{k: (v['gained'], v['lost'], v['more_wrong']) for k, v in TB1.items()}, 'F0-F7': (r['gained'], r['lost'], r['more_wrong'])}
    sets['together'] = tuple(map(sum, zip(*sets.values())))
    out = {k: (g, l, g - l - 2 * w, V.sign_p(l, g)) for k, (g, l, w) in sets.items()}
    return out['together'][2] > 0 and all(v[3] >= ALPHA for v in out.values()), out


def final(out, smoke):
    out = Path(out); rows = {a: {r['id']: r for r in map(json.loads, (out / f'{a}.jsonl').read_text(encoding='utf-8').splitlines())} for a in ARMS}
    n = json.loads((out / 'checks.json').read_text(encoding='utf-8')); checks = {}
    for a in ARMS: checks[f'{a}: a row for every task, no error'] = len(rows[a]) == n['tasks'] and set(rows[a]) == set(rows['BASE']) and not any('error' in r for r in rows[a].values())
    checks['PICK6 repeated on a quarter of the tasks, reverse order, another hash seed: every row equal'] = n['repeat_equal']
    checks['BASE offered nothing, the other arms did'] = [any(r['offered'] for r in rows[a].values()) for a in ARMS] == [False, True, True]
    ok = all(checks.values()); res = {a: compare(rows['BASE'], rows[a]) for a in ARMS}; r = res['PICK6']; word = decide(r, res['PLACEBO']['score']); lift, sets = elsewhere(r)
    md = ['# TEXTBOOK-2: taught knowledge, development evidence (F0-F7 are spent)' + (' (SMOKE: no verdict)' if smoke else ''), '',
          '| arm | right / wrong | score | newly right | lost | p, one-sided sign test | families above 0 | ' + ' | '.join(FAMILIES) + ' | uses a function | wall s | median wall s | units |', '|---' * 19 + '|']
    for a in ARMS:
        x = res[a]; w = sorted(q.get('wall_s') or 0 for q in rows[a].values()); used = sum(q['uses_function'] for q in rows[a].values() if q.get('fit') and q.get('hidden_kernel'))
        x.update(right_with_function=used, wall_s=round(sum(w), 1), median_wall_s=w[len(w) // 2])
        md.append(f'| {a} | {x["right"]} / {x["wrong"]} | ' + (' | '.join([f'{x["score"]:+d}', str(x['gained']), str(x['lost']), f'{x["p"]:.4f}', f'{x["positive_families"]} of 8'] + [f'{v:+d}' for v in x['families'].values()]) if a != 'BASE' else ' | '.join([' '] * 13))
                  + f' | {used} | {sum(w):.0f} | {w[len(w) // 2]:.2f} | {sum(q.get("units") or 0 for q in rows[a].values()) / 1e11:.0f} |')
    halves = [sum(r['families'][f] for f in FAMILIES[i:i + 4]) for i in (0, 4)]
    md += ['', f'PICK6 by halves: F0-F3 {halves[0]:+d}, F4-F7 {halves[1]:+d}. Families as units, exact sign-flip test, descriptive: p = {r["family_p"]:.4f}.', '',
           '| PICK6 outside dev592 | newly right | lost | score | p that it does harm |', '|---|---|---|---|---|'] + [f'| {k} | {g} | {l} | {s:+d} | {p:.4f} |' for k, (g, l, s, p) in sets.items()]
    md += ['', '| check | |', '|---|---|'] + [f'| {k} | {"PASS" if v else "FAIL"} |' for k, v in checks.items()]
    text = 'a check failed: no verdict' if not ok else 'smoke: no verdict' if smoke else f'PICK6: {word}. Score {r["score"]:+d}, p = {r["p"]:.4f}, PLACEBO {res["PLACEBO"]["score"]:+d}'
    if ok and not smoke and word == 'CONFIRMED': text += '. Candidate for the default; the sm55 note from TEXTBOOK-1 ' + ('no longer blocks it' if lift else 'still blocks it')
    md += ['', f'**Verdict: {text}.**']
    (out / 'verdict.json').write_text(json.dumps({'verdict': text, 'word': word if ok and not smoke else None, 'sm55_block_lifted': lift if ok and not smoke else None, 'checks': checks, 'arms': res, 'halves': halves, 'outside_dev592': sets}, indent=1) + '\n', encoding='utf-8')
    print('\n'.join(md)); return 0 if ok else 1


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['']
    if cmd == 'stage': sys.exit(stage(a[0], a[1], int(a[3]) if '--limit' in a else 0))
    if cmd == 'final': sys.exit(final(a[0], '--smoke' in a))
    if cmd in ('code', 'strip', 'same'): sys.exit({'code': code, 'strip': strip, 'same': same}[cmd](*a))
    sys.exit(__doc__)
