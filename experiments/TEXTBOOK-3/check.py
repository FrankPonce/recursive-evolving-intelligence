"""TEXTBOOK-3: the runner's helpers and the verdict under PLAN.md (frozen). Prints counts only: no task, function or program.

    python check.py code                                exit 1 unless textbook, picker and charge are TEXTBOOK-1's
    python check.py sample TASKS OUT N                  every Nth task of a file, for the timed runs
    python check.py strip RAW TASKS NAME OUT            RAW/NAME/rows-w*.jsonl -> OUT/NAME.jsonl: ids, flags, counts and properties
    python check.py identity RAW BASE LAST [--late S]   LAST's rows without a turn of the textbook equal BASE's; prints counts; exit 1 if not
    python check.py same RAW A B                        every row of B equals A's in all fields but the clock; exit 1 if not
    python check.py handover                            real time of one operator call from Rust into Python and back, an upper bound; prints JSON
    python check.py final OUT [--smoke]                 prints verdict.md, writes verdict.json; exit 1 if a check fails
"""
import glob
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location('tb2_confirm', HERE.parent / 'TEXTBOOK-2' / 'confirm.py'); C = importlib.util.module_from_spec(_s); _s.loader.exec_module(C)
V, G0 = C.V, C.V.G0
ALPHA = 0.05
ARMS = ('BASE', 'PICK6', 'LAST')
SETS = {'dev': '724 development tasks', 'f': 'F0-F7, reused'}
FILES = C.FILES
OWN = ('scheduler', 'textbook')                            # row fields that describe the textbook's turn itself
RATE = 3.42128e-6                                          # seconds of the allowance per visit
ONE_THIRD = 1 / 3
KEEP = C.KEEP + ('via',)


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def code():
    ok = all(sha(HERE.parent / 'TEXTBOOK-1' / f) == h for f, h in FILES.items())
    print('textbook, picker and charge', 'are those of TEXTBOOK-1' if ok else 'DIFFER from TEXTBOOK-1'); return 0 if ok else 1


def sample(tasks, out, n):
    ts = [x for x in Path(tasks).read_text(encoding='utf-8').splitlines() if x][::int(n)]
    Path(out).write_text(''.join(x + '\n' for x in ts), encoding='utf-8'); print(f'timed runs: {len(ts)} tasks'); return 0 if ts else 1


# ---- rows ------------------------------------------------------------------------------------------------------------
def count(v): return sum(map(count, v)) if isinstance(v, list) else 1


def nodes(p): return [p[0]] * isinstance(p[0], str) + [n for c in p[1:] if isinstance(c, list) for n in nodes(c)] if isinstance(p, list) and p else []


def properties(r, task, tb):
    """what a guard could look at: nothing here names a task or a function"""
    from exnihilo.cosmos import size
    p = json.loads(r.get('program') or 'null'); used = [n for n in nodes(p) if n in tb]; mh = r.get('mh') or {}; t = r.get('textbook') or {}
    outs = [c['output'] for c in task['cases']]
    return {'cases': len(outs), 'out_values': sum(map(count, outs)), 'distinct_outputs': len({json.dumps(o) for o in outs}), 'number_output': not all(isinstance(o, list) for o in outs),
            'size': size(p) if p is not None else 0, 'functions': len(used), 'fixed_k': any(tb[n][1] for n in used),
            'rank': min((i for i, n in enumerate(t.get('names') or []) if n.split(' ')[0] in {tb[u][0] for u in used}), default=None),
            'behaviors': mh.get('distinct_behaviours'), 'kept': mh.get('kept_groups'), 'replaced': mh.get('replaced'), 'check': mh.get('note')}


def names():
    """{name a program can use: (function, k is fixed)}"""
    V.textbook_names()
    from offer import KS, book, spec
    from rei.solver import lib_name
    out = {}
    for e in book():
        for k in ((None, *KS) if e['param'] else (None,)):
            n = spec(e, k)[0]; out[n] = out[lib_name([n, ['input']])] = (e['name'], k is not None)
    return out


def strip(raw, tasks, name, out):
    tb = names(); by = {t['id']: t for t in map(json.loads, open(tasks, encoding='utf-8'))}; lines = []
    for f in sorted(glob.glob(str(Path(raw) / name / 'rows-w*.jsonl'))):
        for r in map(json.loads, open(f, encoding='utf-8')):
            k = {x: r[x] for x in KEEP if x in r}; t = r.get('textbook') or {}
            k.update({x: t.get(x, 0) for x in ('offered', 'picker_visits', 'ran', 'start_s')}, **properties(r, by[r['id']], tb)); k['uses_function'] = k['functions'] > 0
            if t.get('times'): k['times'] = t['times']
            if 'error' in r: k['error'] = r['error'].split(':', 1)[0]
            lines.append(json.dumps(k))
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / f'{name}.jsonl').write_text(''.join(x + '\n' for x in lines), encoding='utf-8')
    print(f'{name}: {len(lines)} rows, ids, flags, counts and properties kept'); return 0 if lines else 1


def identity(raw, a, b, late):
    """Without a turn of the textbook, b's row equals a's. With one, a has no answer, or one from NEURO-C2, or one from a stage that was still at work at `late` seconds."""
    a, b = (G0.bench_rows(Path(raw) / n) for n in (a, b)); cut = lambda r: {k: v for k, v in r.items() if k not in OWN}  # noqa: E731
    ran = {i for i, r in b.items() if r['textbook']['ran']}
    differ = {d[0] for d in G0.differences({i: cut(r) for i, r in a.items() if i not in ran}, {i: cut(r) for i, r in b.items() if i not in ran})}
    early = [i for i in ran & set(a) if a[i].get('found') and a[i].get('via') != 'neuro_c2' and (b[i]['textbook']['start_s'] < 0.999 * late or (a[i].get('units') or 0) <= late * 1e11)]
    print(json.dumps({'tasks': len(b), 'had a turn': len(ran), 'differ': len(differ), 'early': len(early)})); return 0 if b and not differ and not early else 1


def handover():
    """(time of a run with six functions that return their input, minus the same charged work without them) / calls. The functions add no behavior, so the
    pool stays the same; the difference holds the calls, the counters' way there and back, and making the extra candidates: an upper bound."""
    import time
    from rei import backend, work as W
    from rei.solver import language
    from exnihilo import cosmos
    backend.apply('native3')
    from rei import native_enum as NE
    xs = [[(i * 7 + j * 5) % 23 for j in range(4 + i % 4)] for i in range(8)]; calls = [0]

    def same(x):
        calls[0] += 1; return x

    def run(secs=2.0):
        m = W.Meter(); m.limit = None
        with language(), W.work_mode(m):
            e = NE.NativeEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); t0 = time.perf_counter(); e.run(secs); return time.perf_counter() - t0
    run(); plain = min(run() for _ in range(3)); ops = [f'd_tb_nothing{i}' for i in range(6)]
    for n in ops: cosmos.OPS[n] = (('list',), 'list', lambda x: same(x))
    try: run(); calls[0] = 0; more = min(run() for _ in range(3))
    finally:
        for n in ops: del cosmos.OPS[n]
    print(json.dumps({'calls': calls[0] // 3, 'plain_s': round(plain, 4), 'with_s': round(more, 4), 'per_call_us': round(max(0.0, more - plain) / max(1, calls[0] / 3) * 1e6, 3)})); return 0


# ---- verdict ---------------------------------------------------------------------------------------------------------
def compare(a, b):
    """b against a: score = extra right - 2 x extra wrong, one-sided paired sign test over the tasks that change between right and not right"""
    (g0, w0), (g, w) = G0.score(a), G0.score(b)
    return {'score': len(g) - len(g0) - 2 * (len(w) - len(w0)), 'gained': len(g - g0), 'lost': len(g0 - g), 'more_wrong': len(w) - len(w0), 'p': V.sign_p(len(g - g0), len(g0 - g)), 'p_harm': V.sign_p(len(g0 - g), len(g - g0))}


def decide(base, pick):
    """the rule, on the 724: `base` = LAST against BASE, `pick` = LAST against PICK6"""
    if base['score'] <= 0 or base['p'] >= ALPHA: return 'LAST ENDS', 'not above BASE with p < 0.05'
    if pick['score'] > 0: return 'LAST IS THE CANDIDATE', 'above BASE and above PICK6'
    return 'PICK6 STAYS THE CANDIDATE', 'LAST is above BASE, not above PICK6: kept as the faster option'


def warning(base):
    """F is reused: it can only warn"""
    return 'WARNING: score not above 0 on F' if base['score'] <= 0 else 'no warning from F'


def kind(r): return 'right' if r.get('fit') and r.get('hidden_kernel') else 'wrong' if r.get('fit') and r.get('hidden_kernel') is False else 'unjudged' if r.get('fit') else 'none'


def bins(name, edges): return lambda r: next((f'{name} up to {e}' for e in edges if (r[name] or 0) <= e), f'{name} above {edges[-1]}')


GROUPS = (bins('cases', (3, 7)), bins('distinct_outputs', (3, 5)), bins('size', (4, 6)), bins('functions', (1,)), lambda r: f'fixed k: {"yes" if r["fixed_k"] else "no"}', lambda r: f'picker rank {"1" if r["rank"] == 0 else "2 to 6"}',
          lambda r: f'behaviors among the fits: {"not checked" if r["behaviors"] is None else "one" if r["behaviors"] == 1 else "several"}', lambda r: f'values shown per program node: {"under 3" if r["out_values"] < 3 * r["size"] else "3 to 8" if r["out_values"] < 8 * r["size"] else "8 or more"}',
          lambda r: f'work used: {"up to 4 s" if (r.get("units") or 0) <= 4e11 else "more"}', lambda r: f'stage: {str(r.get("via")).replace("multihyp:", "check of alternatives, ")}')


def wrong_table(rows, base):
    """answers with a textbook function on tasks where BASE has none, by property"""
    out = {}
    for i, r in rows.items():
        if r['uses_function'] and kind(r) in ('right', 'wrong') and kind(base[i]) == 'none':
            for g in GROUPS: out.setdefault(g(r), {'right': 0, 'wrong': 0})[kind(r)] += 1
    return out


def speed(rows, hand):
    """the timed runs: where the seconds over BASE go"""
    w = {a: sum(r.get('wall_s') or 0 for r in rs.values()) for a, rs in rows.items()}; out = {}
    for a in ('PICK6', 'LAST'):
        t = [r.get('times') or {} for r in rows[a].values()]; part = {k: sum(x.get(k, 0) for x in t) for k in ('picker', 'stage', 'functions', 'calls')}
        extra = w[a] - w['BASE']; h = part['calls'] * hand['per_call_us'] / 1e6; share = (part['functions'] + h) / extra if extra > 0 else 0.0
        out[a] = {'wall_s': round(w[a], 1), 'extra_s': round(extra, 1), 'picker_s': round(part['picker'], 1), 'functions_s': round(part['functions'], 1), 'calls': part['calls'], 'handover_s_at_most': round(h, 1),
                  'rest_s': round(extra - part['picker'] - part['functions'] - h, 1), 'operators_share': round(share, 3), 'rust': share >= ONE_THIRD}
    out['BASE'] = {'wall_s': round(w['BASE'], 1)}; return out


def read(f): return {r['id']: r for r in map(json.loads, Path(f).read_text(encoding='utf-8').splitlines())}


def final(out, smoke):
    out = Path(out); n = json.loads((out / 'checks.json').read_text(encoding='utf-8')); checks, res, md = {}, {}, ['# TEXTBOOK-3: taught knowledge, development evidence' + (' (SMOKE: no verdict)' if smoke else ''), '']
    for s, title in SETS.items():
        rows = {a: read(out / s / f'{a}.jsonl') for a in ARMS}; q = n[s]; base = rows['BASE']
        for a in ARMS: checks[f'{title}, {a}: a row for every task, no error'] = len(rows[a]) == q['tasks'] and set(rows[a]) == set(base) and not any('error' in r for r in rows[a].values())
        checks[f'{title}: where the textbook had no turn, every row of LAST equals BASE\'s; where it had one, BASE has no answer or a late one'] = q['identity']
        checks[f'{title}: LAST repeated on part of the tasks, reverse order, another hash seed: every row equal'] = q['repeat']
        if not all(set(rows[a]) == set(base) for a in ARMS): continue
        x = res[s] = {'arms': {}, 'PICK6 against BASE': compare(base, rows['PICK6']), 'LAST against BASE': compare(base, rows['LAST']), 'LAST against PICK6': compare(rows['PICK6'], rows['LAST'])}
        md += [f'## {title}', '', '| arm | right / wrong | uses a function: right / wrong | median wall s | wall s | units, s |', '|---|---|---|---|---|---|']
        for a in ARMS:
            g, w = G0.score(rows[a]); t = sorted(r.get('wall_s') or 0 for r in rows[a].values()); f = [kind(r) for r in rows[a].values() if r['uses_function']]
            y = x['arms'][a] = {'right': len(g), 'wrong': len(w), 'function_right': f.count('right'), 'function_wrong': f.count('wrong'), 'median_wall_s': t[len(t) // 2], 'wall_s': round(sum(t), 1), 'units_s': round(sum(r.get('units') or 0 for r in rows[a].values()) / 1e11, 1)}
            md.append(f'| {a} | {y["right"]} / {y["wrong"]} | {y["function_right"]} / {y["function_wrong"]} | {y["median_wall_s"]:.2f} | {y["wall_s"]:.0f} | {y["units_s"]:.0f} |')
        md += ['', '| comparison | score | newly right | no longer right | more wrong | p, one-sided sign test |', '|---|---|---|---|---|---|']
        md += [f'| {k} | {v["score"]:+d} | {v["gained"]} | {v["lost"]} | {v["more_wrong"]:+d} | {v["p"]:.4f} |' for k, v in x.items() if k != 'arms']
        lost = [i for i in base if kind(base[i]) == 'right' and kind(rows['LAST'][i]) != 'right']
        x['lost_base_answers'] = [{'stage': base[i].get('via'), 'at_most_s': round((base[i].get('units') or 0) / 1e11, 2), 'now': kind(rows['LAST'][i])} for i in lost]
        md += ['', f'BASE answers LAST lost: {len(lost)}' + (': ' + '; '.join(f'{r["stage"]} by {r["at_most_s"]:.1f} s, now {r["now"]}' for r in x['lost_base_answers']) if lost else '') + '.', '']
        x['by_property'] = {a: wrong_table(rows[a], base) for a in ('PICK6', 'LAST')}
        md += ['Answers with a textbook function where BASE has none, right / wrong. Exploratory: no guard is chosen here.', '', '| property | PICK6 | LAST |', '|---|---|---|']
        cell = lambda t, k: f'{t[k]["right"]} / {t[k]["wrong"]}' if k in t else '-'  # noqa: E731
        md += [f'| {k} | {cell(x["by_property"]["PICK6"], k)} | {cell(x["by_property"]["LAST"], k)} |' for k in sorted(set().union(*x['by_property'].values()))] + ['']
    timed = {a: read(out / 'timed' / f'{a}.jsonl') for a in ARMS}; hand = json.loads((out / 'handover.json').read_text(encoding='utf-8')); sp = speed(timed, hand)
    md += [f'## Where the time goes: {len(timed["BASE"])} of the 724 tasks, one run at a time, clocks inside', '', f'One call into Python and back: at most {hand["per_call_us"]:.2f} microseconds.', '',
           '| arm | wall s | over BASE | picker | functions | calls | hand-over, at most | everything else | functions and hand-over, share of the extra time |', '|---|---|---|---|---|---|---|---|---|', f'| BASE | {sp["BASE"]["wall_s"]} |' + ' |' * 7]
    md += [f'| {a} | {v["wall_s"]} | {v["extra_s"]:+} | {v["picker_s"]} | {v["functions_s"]} | {v["calls"]} | {v["handover_s_at_most"]} | {v["rest_s"]} | {v["operators_share"]:.0%} |' for a, v in sp.items() if a != 'BASE']
    ok = all(checks.values()); word = why = warn = None
    if ok and not smoke: word, why = decide(res['dev']['LAST against BASE'], res['dev']['LAST against PICK6']); warn = warning(res['f']['LAST against BASE'])
    text = 'a check failed: no verdict' if not ok else 'smoke: no verdict' if smoke else f'{word}: {why}. {warn}. Operators in Rust: {"yes" if sp["LAST"]["rust"] else "no"}, they and the hand-over are {sp["LAST"]["operators_share"]:.0%} of the extra time of LAST'
    md += ['', '| check | |', '|---|---|'] + [f'| {k} | {"PASS" if v else "FAIL"} |' for k, v in checks.items()] + ['', f'**Verdict: {text}.**']
    (out / 'verdict.json').write_text(json.dumps({'verdict': text, 'word': word, 'f': warn, 'checks': checks, 'sets': res, 'speed': sp, 'handover': hand}, indent=1) + '\n', encoding='utf-8')
    print('\n'.join(md)); return 0 if ok else 1


if __name__ == '__main__':
    cmd, *a = sys.argv[1:] or ['']
    if cmd == 'identity': sys.exit(identity(*a[:3], float(a[4]) if '--late' in a else 8.0))
    if cmd == 'final': sys.exit(final(a[0], '--smoke' in a))
    if cmd in ('code', 'sample', 'strip', 'handover'): sys.exit({'code': code, 'sample': sample, 'strip': strip, 'handover': handover}[cmd](*a))
    if cmd == 'same': sys.exit(C.same(*a))
    sys.exit(__doc__)
