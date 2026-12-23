"""EXT-3 FRESH-1 authoring and independent testing harness (custodian tooling, 2026-12-20).

Implements experiments/EXT-3/FRESH_AUTHORING_SPEC.md with self-hosted open-weight models from other vendors (served by
vLLM on Verda) plus Claude-authored items staged by the custodian. The implementer wrote this tool and NEVER sees its
output: every phase writes only under OUT (results/ext3fresh/), which the main session moves into the sealed area, and
prints COUNTS ONLY. Model output is untrusted: references run only in experiments/EXT-3/sandbox.py.

Phases (separate invocations, so one GPU can serve one model at a time; state lives in OUT/state/*.jsonl):
  author    --vendor V --url U --model M    the served model writes its quota of problems (statement, signature,
                                            reference, 3 public + 8 visible INPUTS); outputs come from running the
                                            reference in the sandbox; invalid problems are retried (bounded)
  import    --vendor claude --file F        stage externally authored problems (Claude custodian) in the same schema
  test      --author-vendor V --tester-vendor T --url U --model M [--share i/n]
                                            the tester sees ONLY statement, signature and public examples and writes
                                            >= 40 hidden inputs WITH its expected outputs; the reference computes the
                                            official outputs; agreement per item is recorded
  repair    --vendor V --url U --model M    for the author's items whose tester agreement is below the threshold, the
                                            author may correct its REFERENCE (the statement is frozen once tested);
                                            agreement is recomputed against the tester's recorded expectations
  finalize                                  mechanical validation (schema, bounds, determinism, runtime, duplicates,
                                            identifiability against a simple-rule bank), assembles the sealed files
Rules fixed here (declared in the spec): tester vendor != author vendor; keep an item only if tester agreement >= 0.9
after at most one reference repair and >= 30 hidden cases remain; drop otherwise (counted, with reasons).
"""
import argparse
import hashlib
import json
import random
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sandbox  # noqa: E402

AGREE_MIN, HIDDEN_MIN, HIDDEN_ASK = 0.9, 30, 40
LEVELS = {1: 'one step (a single transformation or aggregate)',
          2: 'two composed steps',
          3: 'position, a sliding window, running state or a counted loop',
          4: 'conditional or multi-stage logic, or a classic algorithmic idea (two pointers, prefix sums, greedy, simple DP)'}
MULTI_KINDS = [['list[int]', 'int'], ['int', 'int'], ['list[int]', 'list[int]'], ['list[int]', 'int', 'int'], ['int', 'int', 'int']]
# per-vendor quotas (three-way split of FRESH-1: part A 300, part B 90, part C 10 families)
QUOTA = {'openai': {'A_single': 60, 'A_multi': 40, 'B': 30, 'C': 4},
         'mistral': {'A_single': 60, 'A_multi': 40, 'B': 30, 'C': 3},
         'claude': {'A_single': 60, 'A_multi': 40, 'B': 30, 'C': 3}}
RULES = """Rules:
- Invent a NEW problem. Do not reproduce or paraphrase problems from MBPP, HumanEval, LeetCode, Codeforces, AtCoder,
  Project Euler, BIG-bench, PSB2, ARC, Advent of Code or textbooks. If you recognize the problem, invent another.
- The reference solution is plain deterministic Python 3, standard library only, no I/O, no randomness, a top-level
  function named f with exactly the given parameters, fast (under 0.1 s per call).
- The statement alone must determine the answer for every valid input (state edge cases: empty lists, ties, negatives).
- Reply with ONE ```json code block and nothing else after it."""
lock = threading.Lock()


# ---- I/O helpers -------------------------------------------------------------------------------------------------------
def append(path, obj):
    with lock, open(path, 'a', encoding='utf-8') as fh:
        fh.write(json.dumps(obj) + '\n')


def load(path):
    if not Path(path).exists():
        return []
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def post(url, body, timeout=3600):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def last_json(text):
    text = re.sub(r'(<think>.*?</think>|\[THINK\].*?\[/THINK\])', '', text or '', flags=re.S)
    blocks = re.findall(r'```(?:json)?\s*\n(.*?)```', text, flags=re.S)
    for b in reversed(blocks or [text]):
        try:
            return json.loads(b)
        except ValueError:
            continue
    return None


class Model:
    def __init__(self, url, name, vendor, system_extra='', temperature=1.0, top_p=1.0, max_tokens=16384):
        self.url, self.name, self.vendor = url.rstrip('/'), name, vendor
        self.system_extra, self.t, self.p, self.max_tokens = system_extra, temperature, top_p, max_tokens
        self.tokens = 0; self.calls = 0

    def ask(self, prompt, seed):
        sys_msg = (self.system_extra + '\n\n' if self.system_extra else '') + 'You are a careful author of programming problems.'
        body = {'model': self.name, 'messages': [{'role': 'system', 'content': sys_msg}, {'role': 'user', 'content': prompt}],
                'max_tokens': self.max_tokens, 'temperature': self.t, 'top_p': self.p, 'seed': seed}
        r = post(self.url + '/v1/chat/completions', body)
        with lock:
            self.calls += 1; self.tokens += (r.get('usage') or {}).get('completion_tokens') or 0
        c = r['choices'][0]
        return c['message'].get('content') or '', c.get('finish_reason')


# ---- validation of kinds and values ------------------------------------------------------------------------------------
def kind_ok(v, k):
    if k == 'int': return type(v) is int and abs(v) <= 999
    if k == 'list[int]': return isinstance(v, list) and len(v) <= 20 and all(type(e) is int and abs(e) <= 999 for e in v)
    return True


def out_ok_A(v):
    return (type(v) is bool) or (type(v) is int and abs(v) <= 10 ** 9) or (
        isinstance(v, list) and all(type(e) is int and abs(e) <= 10 ** 9 for e in v))


def args_ok(args, kinds, part):
    return isinstance(args, list) and len(args) == len(kinds) and (part != 'A' and part != 'C' or all(kind_ok(a, k) for a, k in zip(args, kinds)))


def compute(reference, inputs, timeout=60):
    """Reference outputs for argument lists, run twice in the sandbox (determinism). None on failure."""
    res1, le, to = sandbox.run_values(reference, 'f', inputs, timeout=timeout)
    if le or to or any('error' in r for r in res1):
        return None, (le or ('timeout' if to else 'reference raised'))
    res2, le2, _ = sandbox.run_values(reference, 'f', inputs, timeout=timeout)
    if le2 or [json.dumps(r, sort_keys=True) for r in res1] != [json.dumps(r, sort_keys=True) for r in res2]:
        return None, 'nondeterministic'
    return [r['value'] for r in res1], None


# ---- prompts -----------------------------------------------------------------------------------------------------------
def author_prompt(slot, titles):
    kinds = slot['kinds']
    params = ', '.join(f'a{i}: {k}' for i, k in enumerate(kinds)) if kinds else '(your choice: any JSON-representable Python types; at least one argument or the return value must NOT be an integer or a list of integers)'
    avoid = ('\nTitles you already wrote (the new problem must be clearly different):\n- ' + '\n- '.join(titles[-60:])) if titles else ''
    bounds = ('Inputs: integers in -999..999, lists of 0..20 integers. Return an integer (|value| <= 10^9), a list of '
              'integers, or a bool.' if slot['part'] in ('A', 'C') else 'Inputs and output: any JSON-representable values '
              '(strings, floats, nested lists, dicts with string keys, mixed); keep inputs small.')
    return f"""Write one original programming problem.
Difficulty level {slot['level']} of 4: {LEVELS[slot['level']]}.
Signature: def f({params})
{bounds}
Give 3 PUBLIC example inputs (for the statement) and 8 VISIBLE example inputs chosen so that the rule is identifiable
from the 8 input/output pairs alone (cover edge cases; avoid inputs where a simpler rule would give the same outputs).
Give only INPUTS; outputs are computed by running your reference.
{RULES}{avoid}
JSON keys: "title" (short), "statement" (40-200 words), "params" (list of [name, type] using the signature above;
for free signatures use Python type names), "returns" (type), "reference" (Python source defining f),
"public_inputs" (3 lists of arguments), "visible_inputs" (8 lists of arguments)."""


def family_prompt(slot, titles):
    avoid = ('\nFamily themes you already wrote (be clearly different):\n- ' + '\n- '.join(titles)) if titles else ''
    return f"""Write a FAMILY of 6 related original programming tasks over integer lists, ordered from easy to hard, where
later tasks reuse earlier ones as parts (for example task 2 = task 1 followed by a filter; task 5 combines tasks 2 and
3). Every task: def f(a0: list[int]) returning an integer, a list of integers or a bool; inputs are lists of 0..20
integers in -999..999.
For each task give 6 VISIBLE example inputs chosen so that the rule is identifiable from the input/output pairs alone.
Give only INPUTS; outputs are computed by running your reference.
{RULES}{avoid}
JSON keys: "theme" (short), "tasks": a list of 6 objects with "title", "statement" (20-120 words), "reference"
(Python source defining f), "visible_inputs" (6 lists of arguments)."""


def tester_prompt(item):
    sig = ', '.join(f'{n}: {t}' for n, t in item['params'])
    ex = '\n'.join(f'f({", ".join(json.dumps(a) for a in c["args"])}) == {json.dumps(c["output"])}' for c in item['public'])
    bounds = ('Inputs: integers in -999..999, lists of 0..20 integers.' if item['part'] in ('A', 'C') else 'Keep inputs small.')
    return f"""You are an independent tester. You see a problem statement but NOT its solution.
Statement:
{item['statement']}
Signature: def f({sig}) -> {item['returns']}
Examples:
{ex}
Write {HIDDEN_ASK} test cases that check the statement thoroughly: edge cases (empty, single item, ties, negatives,
extremes), typical cases and tricky cases. {bounds} For each, give the arguments and the output YOU expect from the
statement. Do not repeat the examples above.
Reply with ONE ```json code block: a list of objects {{"args": [...], "expected": ...}}."""


def repair_prompt(item, bad):
    ex = '\n'.join(f'f({", ".join(json.dumps(a) for a in c["args"])}): your reference returns {json.dumps(c["got"])}, '
                   f'the independent tester expected {json.dumps(c["expected"])}' for c in bad[:12])
    return f"""Your problem was checked by an independent tester who read only the statement. On these inputs your
reference and the tester disagree:
{ex}
Statement (FROZEN; you may not change it):
{item['statement']}
Your reference:
```python
{item['reference']}
```
If your reference does not follow your statement, return a corrected reference that does. If the tester is wrong and
your reference follows the statement exactly, return the reference unchanged.
Reply with ONE ```json code block: {{"reference": "<python source defining f>"}}."""


# ---- phases ------------------------------------------------------------------------------------------------------------
def slots_for(vendor, seed):
    q = QUOTA[vendor]; rng = random.Random(f'{seed}|{vendor}'); slots = []
    for part, n in (('A_single', q['A_single']), ('A_multi', q['A_multi']), ('B', q['B'])):
        for i in range(n):
            kinds = [['list[int]']] if part == 'A_single' else [rng.choice(MULTI_KINDS)] if part == 'A_multi' else [None]
            slots.append({'slot': f'{vendor}-{part}-{i:03d}', 'part': part[0], 'level': 1 + i % 4, 'kinds': kinds[0]})
    for i in range(q['C']):
        slots.append({'slot': f'{vendor}-C-{i:02d}', 'part': 'C', 'level': None, 'kinds': ['list[int]']})
    return slots


def build_item(slot, d, vendor, model_name):
    """A parsed author reply -> an item with computed outputs, or (None, reason)."""
    if not isinstance(d, dict): return None, 'unparseable'
    need = ('title', 'statement', 'params', 'returns', 'reference', 'public_inputs', 'visible_inputs')
    if not all(k in d for k in need): return None, 'missing keys'
    kinds = slot['kinds'] or [p[1] for p in d['params']]
    if slot['kinds'] and [p[1] for p in d['params']] != slot['kinds']: return None, 'wrong signature'
    pub, vis = d['public_inputs'], d['visible_inputs']
    if not (isinstance(pub, list) and isinstance(vis, list) and len(pub) >= 3 and len(vis) >= 8): return None, 'too few examples'
    pub, vis = pub[:3], vis[:8]
    if not all(args_ok(a, kinds, slot['part']) for a in pub + vis): return None, 'inputs out of bounds'
    outs, err = compute(d['reference'], pub + vis)
    if outs is None: return None, f'reference: {err}'
    if slot['part'] == 'A' and not all(out_ok_A(o) for o in outs): return None, 'output kind or bound'
    if slot['part'] == 'B' and all(kind in ('int', 'list[int]') for kind in kinds) and all(out_ok_A(o) for o in outs):
        return None, 'part B must use general types'
    return {'id': slot['slot'], 'part': slot['part'], 'level': slot['level'], 'author_vendor': vendor, 'author_model': model_name,
            'title': str(d['title'])[:120], 'statement': d['statement'], 'params': d['params'], 'returns': d['returns'],
            'kinds': kinds, 'reference': d['reference'],
            'public': [{'args': a, 'output': o} for a, o in zip(pub, outs[:3])],
            'visible': [{'args': a, 'output': o} for a, o in zip(vis, outs[3:])]}, None


def phase_author(a):
    out = Path(a.out); st = out / 'state'; st.mkdir(parents=True, exist_ok=True)
    m = Model(a.url, a.model, a.vendor, a.system_extra, a.temperature, a.top_p, a.max_tokens)
    done = {x['id'] for x in load(st / f'items_{a.vendor}.jsonl')} | {x['slot'] for x in load(st / f'author_failed_{a.vendor}.jsonl')}
    titles = [x['title'] for x in load(st / f'items_{a.vendor}.jsonl')]
    todo = [s for s in slots_for(a.vendor, a.seed) if s['slot'] not in done and not any(i.startswith(s['slot']) for i in done)]
    stats = {'ok': 0, 'failed': 0}

    def work(slot):
        why = 'no valid reply'
        for att in range(a.attempts):
            seed = int(hashlib.sha256(f'{a.seed}|{slot["slot"]}|{att}'.encode()).hexdigest()[:8], 16)
            try:
                if slot['part'] == 'C':
                    text, fin = m.ask(family_prompt(slot, titles[-20:]), seed)
                    d = last_json(text)
                    tasks = (d or {}).get('tasks') if isinstance(d, dict) else None
                    if not isinstance(tasks, list) or len(tasks) != 6:
                        why = 'family: not 6 tasks'; continue
                    built = []
                    for j, t in enumerate(tasks):
                        if not isinstance(t, dict): break
                        t = dict(t, params=[['a0', 'list[int]']], returns='int | list[int] | bool',
                                 public_inputs=(t.get('visible_inputs') or [])[:3], visible_inputs=t.get('visible_inputs') or [])
                        sub = dict(slot, slot=f'{slot["slot"]}-t{j + 1}', part='C')
                        it, why = build_item(dict(sub, part='A'), dict(t, visible_inputs=(t['visible_inputs'] + t['visible_inputs'])[:8]), a.vendor, a.model)
                        if it is None:
                            why = f'family task: {why}'; break
                        it.update(id=sub['slot'], part='C', family=slot['slot'], order=j + 1, theme=str(d.get('theme'))[:80],
                                  visible=it['visible'][:6])
                        built.append(it)
                    if len(built) != 6: continue
                    for it in built: append(st / f'items_{a.vendor}.jsonl', it)
                    with lock: titles.append(str(d.get('theme'))[:80]); stats['ok'] += 1
                    return
                text, fin = m.ask(author_prompt(slot, list(titles)), seed)
                it, why = build_item(slot, last_json(text), a.vendor, a.model)
                if it is not None:
                    it['author_attempts'] = att + 1
                    append(st / f'items_{a.vendor}.jsonl', it)
                    with lock: titles.append(it['title']); stats['ok'] += 1
                    return
            except Exception as e:  # noqa: BLE001  (network or server failure: count and retry)
                why = f'error {type(e).__name__}'
        append(st / f'author_failed_{a.vendor}.jsonl', {'slot': slot['slot'], 'reason': why})
        with lock: stats['failed'] += 1

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    append(out / 'provenance.jsonl', {'phase': 'author', 'vendor': a.vendor, 'model': a.model, 'calls': m.calls,
                                     'completion_tokens': m.tokens, 'time': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
    print(json.dumps({'phase': 'author', 'vendor': a.vendor, 'slots': len(todo), **stats}))


def phase_import(a):
    st = Path(a.out) / 'state'; st.mkdir(parents=True, exist_ok=True)
    n_ok, n_bad = 0, 0
    for i, d in enumerate(load(a.file)):
        part = d.get('part', 'A')
        kinds = [p[1] for p in d.get('params', [])] or None
        slot = {'slot': d.get('id') or f'{a.vendor}-{part}-{i:03d}', 'part': part if part != 'C' else 'A', 'level': d.get('level'),
                'kinds': kinds if part in ('A', 'C') else None}
        it, why = build_item(slot, d, a.vendor, d.get('author_model', 'claude-subagent'))
        if it is None:
            append(st / f'author_failed_{a.vendor}.jsonl', {'slot': slot['slot'], 'reason': why}); n_bad += 1; continue
        if part == 'C':
            it.update(part='C', family=d.get('family'), order=d.get('order'), visible=it['visible'][:6])
        append(st / f'items_{a.vendor}.jsonl', it); n_ok += 1
    print(json.dumps({'phase': 'import', 'vendor': a.vendor, 'ok': n_ok, 'failed': n_bad}))


def phase_test(a):
    if a.author_vendor == a.tester_vendor:
        raise SystemExit('tester vendor must differ from author vendor')
    st = Path(a.out) / 'state'
    m = Model(a.url, a.model, a.tester_vendor, a.system_extra, a.temperature, a.top_p, a.max_tokens)
    items = load(st / f'items_{a.author_vendor}.jsonl')
    i, n = (int(x) for x in a.share.split('/'))
    items = [x for k, x in enumerate(items) if k % n == i - 1]
    done = {x['id'] for x in load(st / f'tests_{a.author_vendor}.jsonl')}
    todo = [x for x in items if x['id'] not in done]
    stats = {'tested': 0, 'failed': 0}

    def work(item):
        for att in range(a.attempts):
            seed = int(hashlib.sha256(f'{a.seed}|test|{item["id"]}|{att}'.encode()).hexdigest()[:8], 16)
            try:
                text, fin = m.ask(tester_prompt(item), seed)
                cases = last_json(text)
                if not isinstance(cases, list): continue
                seen = {json.dumps(c['args']) for c in item['public'] + item['visible']}
                ok = []
                for c in cases:
                    if isinstance(c, dict) and 'args' in c and 'expected' in c and args_ok(c['args'], item['kinds'], item['part']) \
                            and json.dumps(c['args']) not in seen:
                        seen.add(json.dumps(c['args'])); ok.append(c)
                if len(ok) < HIDDEN_MIN: continue
                outs, err = compute(item['reference'], [c['args'] for c in ok])
                rec = {'id': item['id'], 'tester_vendor': a.tester_vendor, 'tester_model': a.model,
                       'cases': [{'args': c['args'], 'expected': c['expected']} for c in ok], 'ref_error': err}
                append(st / f'tests_{a.author_vendor}.jsonl', rec)
                with lock: stats['tested'] += 1
                return
            except Exception:  # noqa: BLE001
                pass
        append(st / f'tests_failed_{a.author_vendor}.jsonl', {'id': item['id']})
        with lock: stats['failed'] += 1

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, todo))
    append(Path(a.out) / 'provenance.jsonl', {'phase': 'test', 'author_vendor': a.author_vendor, 'tester_vendor': a.tester_vendor,
                                              'model': a.model, 'share': a.share, 'calls': m.calls, 'completion_tokens': m.tokens})
    print(json.dumps({'phase': 'test', 'author': a.author_vendor, 'tester': a.tester_vendor, 'items': len(todo), **stats}))


def agreement(reference, cases):
    outs, err = compute(reference, [c['args'] for c in cases])
    if outs is None:
        return 0.0, None, err
    eq = [json.dumps(o, sort_keys=True) == json.dumps(c['expected'], sort_keys=True) for o, c in zip(outs, cases)]
    return sum(eq) / len(eq), outs, None


def phase_repair(a):
    st = Path(a.out) / 'state'
    m = Model(a.url, a.model, a.vendor, a.system_extra, a.temperature, a.top_p, a.max_tokens)
    items = {x['id']: x for x in load(st / f'items_{a.vendor}.jsonl')}
    tests = {x['id']: x for x in load(st / f'tests_{a.vendor}.jsonl')}
    done = {x['id'] for x in load(st / f'repairs_{a.vendor}.jsonl')}
    stats = {'checked': 0, 'needed': 0, 'changed': 0}

    def work(iid):
        item, t = items[iid], tests[iid]
        ag, outs, err = agreement(item['reference'], t['cases'])
        rec = {'id': iid, 'agreement_before': ag}
        if ag < AGREE_MIN and outs is not None:
            bad = [dict(c, got=o) for c, o in zip(t['cases'], outs) if json.dumps(o, sort_keys=True) != json.dumps(c['expected'], sort_keys=True)]
            seed = int(hashlib.sha256(f'{a.seed}|repair|{iid}'.encode()).hexdigest()[:8], 16)
            try:
                text, fin = m.ask(repair_prompt(item, bad), seed)
                d = last_json(text)
                new = d.get('reference') if isinstance(d, dict) else None
            except Exception:  # noqa: BLE001
                new = None
            rec['repair_requested'] = True
            if isinstance(new, str) and new.strip() and new != item['reference']:
                # the new reference must still reproduce the published examples' inputs without error
                pv, perr = compute(new, [c['args'] for c in item['public'] + item['visible']])
                if pv is not None:
                    rec['new_reference'] = new
                    with lock: stats['changed'] += 1
            with lock: stats['needed'] += 1
        append(st / f'repairs_{a.vendor}.jsonl', rec)
        with lock: stats['checked'] += 1

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(work, [i for i in items if i in tests and i not in done]))
    append(Path(a.out) / 'provenance.jsonl', {'phase': 'repair', 'vendor': a.vendor, 'model': a.model, 'calls': m.calls,
                                              'completion_tokens': m.tokens})
    print(json.dumps({'phase': 'repair', 'vendor': a.vendor, **stats}))


SIMPLE_RULES = {'identity': lambda *a: a[0], 'reverse': lambda *a: a[0][::-1] if isinstance(a[0], list) else None,
                'sorted': lambda *a: sorted(a[0]) if isinstance(a[0], list) else None,
                'sum': lambda *a: sum(a[0]) if isinstance(a[0], list) else None, 'len': lambda *a: len(a[0]) if isinstance(a[0], list) else None,
                'max': lambda *a: max(a[0]) if isinstance(a[0], list) and a[0] else None,
                'min': lambda *a: min(a[0]) if isinstance(a[0], list) and a[0] else None,
                'first': lambda *a: a[0][0] if isinstance(a[0], list) and a[0] else None,
                'last': lambda *a: a[0][-1] if isinstance(a[0], list) and a[0] else None,
                'add': lambda *a: a[0] + a[1] if len(a) > 1 and all(type(x) is int for x in a[:2]) else None}


def phase_finalize(a):
    out = Path(a.out); st = out / 'state'
    kept, dropped = {'A': [], 'B': [], 'C': []}, []
    for vendor in QUOTA:
        items = load(st / f'items_{vendor}.jsonl')
        tests = {x['id']: x for x in load(st / f'tests_{vendor}.jsonl')}
        reps = {x['id']: x for x in load(st / f'repairs_{vendor}.jsonl')}
        for it in items:
            why = None
            t = tests.get(it['id'])
            if t is None: why = 'not tested'
            else:
                ref = reps.get(it['id'], {}).get('new_reference', it['reference'])
                ag, outs, err = agreement(ref, t['cases'])
                if outs is None: why = f'reference fails on tester inputs: {err}'
                elif ag < AGREE_MIN: why = f'tester agreement {ag:.2f} < {AGREE_MIN}'
                else:
                    pv, perr = compute(ref, [c['args'] for c in it['public'] + it['visible']])
                    if pv is None: why = 'reference fails on examples'
                    else:
                        it = dict(it, reference=ref, reference_repaired=ref != it['reference'],
                                  public=[dict(c, output=o) for c, o in zip(it['public'], pv[:3])],
                                  visible=[dict(c, output=o) for c, o in zip(it['visible'], pv[3:])],
                                  hidden=[{'args': c['args'], 'output': o} for c, o in zip(t['cases'], outs)],
                                  tester_vendor=t['tester_vendor'], tester_model=t['tester_model'], tester_agreement=round(ag, 3))
                        if it['part'] in ('A', 'C') and not all(out_ok_A(c['output']) for c in it['hidden']):
                            why = 'hidden output kind or bound'
                        elif len(it['hidden']) < HIDDEN_MIN:
                            why = 'too few hidden cases'
            if why:
                dropped.append({'id': it['id'], 'author_vendor': vendor, 'part': it['part'], 'reason': why}); continue
            # identifiability: a simple rule that fits all visible pairs but fails hidden ones is flagged (kept, counted)
            flags = []
            for name, rule in SIMPLE_RULES.items():
                try:
                    if all(rule(*c['args']) == c['output'] for c in it['visible']) and not all(rule(*c['args']) == c['output'] for c in it['hidden']):
                        flags.append(f'simple rule {name} fits visible only')
                except Exception:  # noqa: BLE001
                    pass
            it['flags'] = flags
            kept[it['part']].append(it)
    # duplicates: identical outputs on the union of both items' inputs (same signature) -> keep the first
    for part, items in kept.items():
        uniq = []
        for it in items:
            dup = False
            for u in uniq:
                if u['kinds'] != it['kinds']: continue
                ins = [c['args'] for c in u['visible'] + u['hidden']] + [c['args'] for c in it['visible'] + it['hidden']]
                o1, _ = compute(u['reference'], ins); o2, _ = compute(it['reference'], ins)
                if o1 is not None and o1 == o2: dup = True; break
            if dup: dropped.append({'id': it['id'], 'author_vendor': it['author_vendor'], 'part': part, 'reason': 'duplicate'})
            else: uniq.append(it)
        kept[part] = uniq
    for part, items in kept.items():
        with open(out / f'fresh1_{part}.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
            for it in items: fh.write(json.dumps(it) + '\n')
    with open(out / 'dropped.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for d in dropped: fh.write(json.dumps(d) + '\n')
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.glob('fresh1_*.jsonl'))}
    counts = {'kept': {p: len(v) for p, v in kept.items()},
              'kept_by_vendor': {p: {v: sum(i['author_vendor'] == v for i in items) for v in QUOTA} for p, items in kept.items()},
              'dropped': len(dropped), 'dropped_reasons': {}, 'flagged_identifiability': sum(bool(i['flags']) for v in kept.values() for i in v),
              'repaired_references': sum(i.get('reference_repaired', False) for v in kept.values() for i in v), 'sha256': hashes}
    for d in dropped:
        r = d['reason'].split(':')[0].split(' <')[0]; counts['dropped_reasons'][r] = counts['dropped_reasons'].get(r, 0) + 1
    (out / 'COUNTS.json').write_text(json.dumps(counts, indent=1), encoding='utf-8')
    print(json.dumps({'phase': 'finalize', 'kept': counts['kept'], 'dropped': counts['dropped'],
                      'flagged': counts['flagged_identifiability'], 'repaired': counts['repaired_references']}))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('phase', choices=('author', 'import', 'test', 'repair', 'finalize'))
    ap.add_argument('--out', default='results/ext3fresh')
    ap.add_argument('--vendor'); ap.add_argument('--author-vendor'); ap.add_argument('--tester-vendor')
    ap.add_argument('--url'); ap.add_argument('--model'); ap.add_argument('--file'); ap.add_argument('--share', default='1/1')
    ap.add_argument('--system-extra', default='', help='prepended to the system prompt (e.g. "Reasoning: high" for gpt-oss)')
    ap.add_argument('--system-file', default=None, help='file whose text is prepended (e.g. Ministral SYSTEM_PROMPT.txt)')
    ap.add_argument('--temperature', type=float, default=1.0); ap.add_argument('--top-p', type=float, default=1.0)
    ap.add_argument('--max-tokens', type=int, default=16384); ap.add_argument('--workers', type=int, default=16)
    ap.add_argument('--attempts', type=int, default=3); ap.add_argument('--seed', type=int, default=20261220)
    ap.add_argument('--quota-scale', type=float, default=1.0, help='scale every quota (smoke tests)')
    a = ap.parse_args(argv)
    if a.system_file:
        a.system_extra = (Path(a.system_file).read_text(encoding='utf-8') + '\n' + a.system_extra).strip()
    if a.quota_scale != 1.0:
        for q in QUOTA.values():
            for k in q: q[k] = max(1, round(q[k] * a.quota_scale))
    {'author': phase_author, 'import': phase_import, 'test': phase_test, 'repair': phase_repair, 'finalize': phase_finalize}[a.phase](a)
    return 0


if __name__ == '__main__':
    sys.exit(main())
