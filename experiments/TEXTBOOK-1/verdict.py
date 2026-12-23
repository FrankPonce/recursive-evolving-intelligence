"""TEXTBOOK-1: checks and the verdict under PLAN.md (frozen). Counts only: no task, function or program is printed.

    python verdict.py tree DIR [SHA256]       hash of a tree's code; with SHA256: exit 1 if it is another tree
    python verdict.py marks FILE TASKS        checks the custodian's file for CEILING (counts only); exit 1 if it does not fit
    python verdict.py dev592 DIR              writes DIR/dev592.jsonl, the dev592 tasks of DIR/all.jsonl
    python verdict.py final OUT [--smoke]     prints verdict.md, writes verdict.json; exit 1 if a check fails
"""
import hashlib
import importlib.util
import json
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
_s = importlib.util.spec_from_file_location('audit_gate', HERE.parent / 'AUDIT-FIXES' / 'gate.py'); G0 = importlib.util.module_from_spec(_s); _s.loader.exec_module(G0)
ARMS = ('ALL50', 'PICK6', 'PLACEBO', 'CEILING')
SETS = ('dev592', 'dev83', 'sm55')
CANDIDATES = ('PICK6', 'ALL50')
ALPHA = 0.025                                              # two candidates are two looks: 0.05 / 2 each


def tree(d):
    h = hashlib.sha256(); d = Path(d)
    pats = ('rei/**/*.py', 'engine/exnihilo/**/*.py', 'native/rei_native/src/**/*.rs', 'experiments/EXT-3/bench_mode.py')
    for f in sorted({f for g in pats for f in d.glob(g)}, key=lambda f: f.relative_to(d).as_posix()):
        h.update(f.relative_to(d).as_posix().encode() + b'\0' + f.read_bytes() + b'\0')
    return h.hexdigest()


def kind(i): return 'sm55' if i.startswith('SM0-') else 'dev592' if i[:1] == 'S' and i[2:4] in ('A:', 'B:') else 'dev83'


def marks(path, tasks):
    from offer import book
    d = json.loads(Path(path).read_text(encoding='utf-8')); ids = {json.loads(x)['id'] for x in open(tasks, encoding='utf-8')}
    names = {e['name'] for e in book()}; used = [n for v in d.values() for n in v]
    ok = all(isinstance(v, list) for v in d.values()) and set(used) <= names and bool(ids) and ids <= set(d) and max(map(len, d.values())) <= 15
    print(f'CEILING file: {len(d)} tasks, {len(set(d) & ids)} of them in this run, {sum(bool(v) for v in d.values())} with a function: {"fits" if ok else "DOES NOT FIT the tasks or the textbook"}')
    return 0 if ok else 1


def textbook_names():
    """every name under which a program can call a textbook function"""
    from offer import KS, book, spec
    from rei.solver import lib_name
    out = set()
    for e in book():
        for k in ((None, *KS) if e['param'] else (None,)):
            n = spec(e, k)[0]; out |= {n, lib_name([n, ['input']])}
    return out


def calls(p): return ({p[0]} if p and isinstance(p[0], str) else set()).union(*(calls(c) for c in p if isinstance(c, list))) if isinstance(p, list) else set()


def sign_p(gained, lost):
    """one-sided paired sign test over the tasks that change between right and not right"""
    n = gained + lost
    return sum(comb(n, k) for k in range(gained, n + 1)) / 2 ** n


def decide(arm, res):
    """the rule of PLAN.md for one candidate: (word, sentence)"""
    r, placebo = res[arm], res['PLACEBO']['score']; sure = r['p'] < ALPHA; above = r['score'] > placebo
    if r['score'] <= 0: word, text = 'NO GAIN', f'score {r["score"]:+d}'
    elif sure and above: word, text = 'GOES FORWARD', f'score {r["score"]:+d}, p = {r["p"]:.4f}, PLACEBO {placebo:+d}'
    elif sure: word, text = 'NOT ABOVE PLACEBO', f'score {r["score"]:+d}, p = {r["p"]:.4f}, PLACEBO {placebo:+d}'
    else: word, text = 'PROMISING', f'score {r["score"]:+d}, not significant (p = {r["p"]:.4f}){"" if above else f", and not above PLACEBO ({placebo:+d})"}: next a better picker or more tasks'
    worse = [f'{s} {r["sets"][s]:+d}' for s in ('dev83', 'sm55') if r['sets'][s] < 0]
    return word, text + (f'. WORSE on {" and ".join(worse)}: this blocks a default, not further work' if worse else '')


def final(out, smoke):
    out = Path(out); ids = {json.loads(x)['id'] for x in open(out / 'tasks' / 'all.jsonl', encoding='utf-8')}
    rows = {n: G0.bench_rows(out / n) for n in ('MAIN', 'BASE', *ARMS, 'PICK6_again')}
    ran = [a for a in ARMS if a != 'CEILING' or (out / a).exists()]; checks = {}; d592 = {i for i in ids if kind(i) == 'dev592'}
    for n in ('MAIN', 'BASE', *ran, 'PICK6_again'):
        checks[f'{n}: a row for every task, no error'] = set(rows[n]) == (d592 if n == 'CEILING' else ids) and not any('error' in r for r in rows[n].values())
    checks['off: every row equals main'] = not G0.differences(rows['MAIN'], rows['BASE'])
    checks['PICK6 again, tasks in reverse order: every row equal'] = not G0.differences(rows['PICK6'], rows['PICK6_again'])
    checks['every arm offered its functions'] = all(any((r.get('textbook') or {}).get('offered') for r in rows[a].values()) for a in ran if not (smoke and a == 'CEILING'))
    ok = all(checks.values()); base = G0.score(rows['BASE']); tb = textbook_names(); res = {}
    md = ['# TEXTBOOK-1: taught knowledge, development evidence' + (' (SMOKE: no verdict)' if smoke else ''), '',
          'Score = extra right - 2 x extra wrong, against BASE. p: one-sided paired sign test over the tasks that change between right and not right. CEILING ran on dev592 only and is compared there.', '',
          '| arm | right / wrong | score | ' + ' | '.join(SETS) + ' | newly right | of these, program uses a function | lost | p | picker, s of the allowance |', '|---|---|---|---|---|---|---|---|---|---|---|',
          f'| BASE | {len(base[0])} / {len(base[1])} | | | | | | | | | |']
    for a in ran:
        good, wrong = G0.score(rows[a]); sets = SETS[:1] if a == 'CEILING' else SETS; was = {i for i in base[0] if kind(i) in sets}
        per = {s: sum(kind(i) == s for i in good) - sum(kind(i) == s for i in base[0]) - 2 * (sum(kind(i) == s for i in wrong) - sum(kind(i) == s for i in base[1])) for s in sets}
        score = sum(per.values()); new, lost = good - was, was - good; p = sign_p(len(new), len(lost))
        uses = '-' if a == 'CEILING' else sum(bool(calls(json.loads(rows[a][i].get('program') or 'null')) & tb) for i in new)
        cost = sum((r.get('textbook') or {}).get('picker_visits', 0) for r in rows[a].values()) * 3.42128e-6 / max(1, len(rows[a]))
        md.append(f'| {a} | {len(good)} / {len(wrong)} | {score:+d} | ' + ' | '.join(f'{per[s]:+d}' if s in per else '-' for s in SETS) + f' | {len(new)} | {uses} | {len(lost)} | {p:.4f} | {cost:.2f} |')
        res[a] = {'right': len(good), 'wrong': len(wrong), 'score': score, 'sets': per, 'p': p, 'newly_right': len(new), 'uses_function': uses, 'lost': len(lost)}
    said = {a: decide(a, res) for a in CANDIDATES}; forward = [a for a in CANDIDATES if said[a][0] == 'GOES FORWARD']
    text = ['a check failed: no verdict'] if not ok else ['smoke: no verdict'] if smoke else [f'{a}: {w}. {t[0].upper() + t[1:]}.' for a, (w, t) in said.items()]
    if ok and not smoke:
        text.append(f'Guidance, no threshold: on dev592 CEILING scores {res["CEILING"]["score"]:+d} and PICK6 {res["PICK6"]["sets"]["dev592"]:+d}; the difference is what a better picker could still add.' if 'CEILING' in ran else 'CEILING was not run.')
    md += ['', '| check | |', '|---|---|'] + [f'| {k} | {"PASS" if v else "FAIL"} |' for k, v in checks.items()] + ['', f'**Verdict, two candidates, p < {ALPHA} each**', ''] + [f'- {t}' for t in text]
    (out / 'verdict.json').write_text(json.dumps({'verdict': text, 'forward': forward if ok and not smoke else [], 'checks': checks, 'base': [len(base[0]), len(base[1])], 'arms': res}, indent=1) + '\n', encoding='utf-8')
    print('\n'.join(md))
    return 0 if ok else 1


if __name__ == '__main__':
    cmd, *a = sys.argv[1:]
    if cmd == 'tree':
        h = tree(a[0]); print(h); sys.exit(0 if len(a) < 2 or a[1] == h else 1)
    if cmd == 'marks': sys.exit(marks(*a))
    if cmd == 'dev592':
        ts = [x for x in (Path(a[0]) / 'all.jsonl').read_text(encoding='utf-8').splitlines() if x and kind(json.loads(x)['id']) == 'dev592']
        (Path(a[0]) / 'dev592.jsonl').write_text(''.join(x + '\n' for x in ts), encoding='utf-8'); print(f'dev592 tasks: {len(ts)}'); sys.exit(0)
    if cmd == 'final': sys.exit(final(a[0], '--smoke' in a))
    sys.exit(__doc__)
