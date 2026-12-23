"""EXT-1 language-model baseline (research/ext1_baselines.md): a local Ollama model on Rule et al.'s sanitized tasks.

  python examples/ext1_llm_baseline.py OUT_DIR --model qwen3:4b --material development|evaluation [--limit N]

Visible pairs in, a Python f(x) out, up to 3 attempts with feedback on visible failures, AST-whitelisted code run in a
separate process with a timeout; hidden cases only score. Files are hash-checked before reading (as ext1_run.py).
"""
import argparse
import ast
import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ext1_run as E  # noqa: E402

PROMPT = ('Each example maps an input list of integers to an output. Write a Python function `f(x)` that reproduces all '
          'examples and generalises the rule. Reply with one Python code block only.')
ALLOWED_IMPORTS = {'math', 'itertools', 'collections', 'functools', 'statistics'}
BANNED_NAMES = {'open', 'exec', 'eval', 'compile', '__import__', 'globals', 'locals', 'getattr', 'setattr', 'delattr', 'vars', 'input', 'breakpoint'}
RUNNER = '''import json, sys
ns = {}
exec(compile(open(sys.argv[1]).read(), "f", "exec"), ns)
out = []
for x in json.loads(open(sys.argv[2]).read()):
    try: out.append(["ok", ns["f"](x)])
    except Exception as e: out.append(["err", type(e).__name__])
print(json.dumps(out))
'''


def safe(code):
    try: tree = ast.parse(code)
    except SyntaxError: return False
    for n in ast.walk(tree):
        if isinstance(n, ast.Import) and any(a.name.split('.')[0] not in ALLOWED_IMPORTS for a in n.names): return False
        if isinstance(n, ast.ImportFrom) and (n.module or '').split('.')[0] not in ALLOWED_IMPORTS: return False
        if isinstance(n, ast.Name) and n.id in BANNED_NAMES: return False
        if isinstance(n, ast.Attribute) and n.attr.startswith('__'): return False
    return any(isinstance(n, ast.FunctionDef) and n.name == 'f' for n in tree.body)


def run_code(code, inputs, timeout=5):
    with tempfile.TemporaryDirectory() as d:
        Path(d, 'f.py').write_text(code); Path(d, 'in.json').write_text(json.dumps(inputs)); Path(d, 'r.py').write_text(RUNNER)
        try:
            r = subprocess.run([sys.executable, '-I', 'r.py', 'f.py', 'in.json'], cwd=d, capture_output=True, text=True, timeout=timeout)
            return json.loads(r.stdout) if r.returncode == 0 else None
        except Exception: return None


def chat(model, messages):
    body = json.dumps({'model': model, 'messages': messages, 'stream': False, 'options': {'temperature': 0, 'seed': 5804, 'num_predict': 4096}}).encode()
    r = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=body, headers={'Content-Type': 'application/json'})
    d = json.loads(urllib.request.urlopen(r, timeout=900).read())
    return d['message']['content'], d.get('eval_count', 0)


def extract(text):
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.S)
    m = re.findall(r'```(?:python)?\s*(.*?)```', text, flags=re.S)
    return (m[-1] if m else text).strip()


def solve(model, task):
    vis = task['visible']; ex = '\n'.join(f'f({json.dumps(c["input"])}) == {json.dumps(c["output"])}' for c in vis)
    msgs = [{'role': 'user', 'content': f'{PROMPT}\n\nExamples:\n{ex}'}]; kept, tokens, attempts = None, 0, 0
    for _ in range(3):
        attempts += 1; text, n = chat(model, msgs); tokens += n; code = extract(text)
        got = run_code(code, [c['input'] for c in vis]) if safe(code) else None
        if got is not None and all(g[0] == 'ok' and json.dumps(g[1]) == json.dumps(c['output']) for g, c in zip(got, vis)): kept = code; break
        kept = code if safe(code) else kept
        fails = [] if got is None else [(c['input'], c['output'], g[1]) for g, c in zip(got, vis) if not (g[0] == 'ok' and json.dumps(g[1]) == json.dumps(c['output']))]
        fb = 'The code was rejected or crashed. ' if got is None else 'These examples fail (input, expected, got): ' + json.dumps(fails[:4]) + '. '
        msgs += [{'role': 'assistant', 'content': text}, {'role': 'user', 'content': fb + 'Fix f. Reply with one Python code block only.'}]
    return kept, tokens, attempts


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--model', required=True)
    ap.add_argument('--material', required=True, choices=('development', 'evaluation')); ap.add_argument('--limit', type=int, default=None)
    ap.add_argument('--workers', type=int, default=1, help='parallel requests; the protocol is unchanged (temperature 0, fixed seed)')
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = E.task_ids(a.material, a.limit); E.verify_hashes(a.material, ids); rows = []

    def one(tid):
        t = json.loads((E.SAN / a.material / f'{tid}.json').read_text()); w0 = time.time()
        try: code, tokens, attempts = solve(a.model, t)
        except Exception: code, tokens, attempts = None, 0, 0
        def ok(cases):
            got = run_code(code, [c['input'] for c in cases]) if code and safe(code) else None
            return got is not None and all(g[0] == 'ok' and json.dumps(g[1]) == json.dumps(c['output']) for g, c in zip(got, cases))
        vis_ok, hid_ok = ok(t['visible']), ok(t['hidden'])
        return {'task': tid, 'hidden_valid': vis_ok and hid_ok, 'visible_only': vis_ok and not hid_ok, 'attempts': attempts, 'tokens': tokens,
                'wall': round(time.time() - w0, 1), 'code': code}
    from concurrent.futures import ThreadPoolExecutor, as_completed
    with (out / 'rows.jsonl').open('w') as f, ThreadPoolExecutor(a.workers) as ex:
        for fut in as_completed([ex.submit(one, tid) for tid in ids]):
            r = fut.result(); rows.append(r); f.write(json.dumps(r) + '\n'); f.flush()
            print(r['task'], r['hidden_valid'], r['attempts'], r['wall'], flush=True)
    summ = {'protocol': 'research/ext1_baselines.md', 'model': a.model, 'material': a.material, 'tasks': len(ids),
            'hidden_valid': sum(r['hidden_valid'] for r in rows), 'visible_only': sum(r['visible_only'] for r in rows),
            'wall_total_s': round(sum(r['wall'] for r in rows), 1), 'tokens_total': sum(r['tokens'] for r in rows),
            'solved': sorted(r['task'] for r in rows if r['hidden_valid'])}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'solved'}, indent=1))


if __name__ == '__main__':
    main()
