"""EXT-3 language-model arm: prompt, generate, extract code, execute in the sandbox, retry by policy, score (skeleton).

The model is an external baseline only; nothing here touches REI. Backends (stdlib HTTP only, no SDK):
  dry      canned responses from a JSON file (plumbing tests; no model)
  ollama   local Ollama server, POST /api/chat (`think` switches thinking on/off for models that support it)
  openai   any OpenAI-compatible server (vLLM, llama.cpp `llama-server`), POST /v1/chat/completions; thinking via
           `chat_template_kwargs: {enable_thinking: bool}` (Qwen3.5's documented switch for vLLM / SGLang)
Modes (Track 1, identical examples):
  program  the model sees exactly the visible examples REI sees and must write `f(xs)`; scored on the hidden cases
           (matched information: primary)
  predict  the model also sees the hidden INPUTS and predicts outputs directly (more information than REI; secondary)
Track 2 (natural language) uses the benchmark's own prompt plus the same visible examples (`--track nl`).
Retry policies (frozen per arm in the preregistration):
  none          one attempt (pass@1)
  visible-k     up to k attempts; after each, the code runs on the VISIBLE examples in the sandbox; on failure the
                first failing example and the error are fed back; stops at the first visible pass. This mirrors REI,
                which also checks candidates against the visible examples before answering.
Sampling: the model card's recommended settings per thinking mode (design doc section 5); a fixed seed per
(task, attempt). Recorded per call: prompt / completion tokens (thinking included), latency, the raw response hash.

    python experiments/EXT-3/llm_harness.py TASKS.jsonl --backend dry --responses dry.json --out OUT.json
    python experiments/EXT-3/llm_harness.py TASKS.jsonl --backend openai --url http://127.0.0.1:8000 \
        --model Qwen/Qwen3.5-2B --think off --policy visible-3 --max-tokens 4096 --out OUT.json
"""
import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sandbox  # noqa: E402

# Qwen3.5-2B model card (huggingface.co/Qwen/Qwen3.5-2B, read 2026-12-20): recommended sampling, text tasks
SAMPLING = {'on': {'temperature': 1.0, 'top_p': 0.95, 'top_k': 20, 'min_p': 0.0, 'presence_penalty': 1.5},
            'on-code': {'temperature': 0.6, 'top_p': 0.95, 'top_k': 20, 'min_p': 0.0, 'presence_penalty': 0.0},
            'off': {'temperature': 1.0, 'top_p': 1.0, 'top_k': 20, 'min_p': 0.0, 'presence_penalty': 2.0},
            'greedy': {'temperature': 0.0, 'top_p': 1.0, 'top_k': 1, 'min_p': 0.0, 'presence_penalty': 0.0}}

SYSTEM = 'You are an expert Python programmer. Answer with one Python code block.'


def call_args(task, x):
    """Arguments of one call. Phase-2 packed tasks (rei/packing.py, args-v1) are shown and run as the ORIGINAL
    multi-argument call: the same information REI receives as one packed value (the packing is reversible)."""
    pk = task.get('packing')
    return list(x) if pk and pk['arity'] > 1 else [x]


def _kinds_text(task):
    pk = task.get('packing')
    if not pk or pk['arity'] == 1:
        return 'takes a list of integers', 'f(xs)'
    names = {'int': 'an integer', 'list[int]': 'a list of integers'}
    params = ', '.join(f'a{i}' for i in range(pk['arity']))
    return ('takes ' + str(pk['arity']) + ' arguments (' + ', '.join(f'a{i}: {names[k]}' for i, k in enumerate(pk['kinds'])) + ')',
            f'f({params})')


def prompt_program(task):
    what, sig = _kinds_text(task)
    ex = '\n'.join(f'f({", ".join(json.dumps(a) for a in call_args(task, c["input"]))}) == {json.dumps(c["output"])}'
                   for c in task['cases'])
    return (f'A hidden function f {what}. Here are input-output examples:\n\n' + ex +
            f'\n\nWrite a Python function `{sig}` that reproduces these examples and generalizes the rule. Use only the '
            'standard library. Reply with a single ```python code block defining f.')


def prompt_nl(task):
    ex = '\n'.join(f'assert {task["entry"]}({json.dumps(c["input"])}) == {json.dumps(c["output"])}' for c in task['cases'])
    return (task['prompt'].strip() + '\n\nYour code should pass these tests:\n' + ex +
            f'\n\nReply with a single ```python code block defining `{task["entry"]}`.')


def prompt_predict(task):
    return (prompt_program(task).split('\n\nWrite')[0] + '\n\nApply the same rule to these inputs and reply with a JSON list '
            'of the outputs, in order, inside a ```json code block:\n' + '\n'.join(json.dumps(c['input']) for c in task['hidden']))


def feedback_msg(res, task, entry):
    for c, r in zip(task['cases'], res['results']):
        if not r.get('ok'):
            got = r.get('error') or r.get('got')
            shown = ', '.join(json.dumps(a) for a in call_args(task, c['input']))
            return (f'Your function fails on {entry}({shown}): expected {json.dumps(c["output"])}, got {got}. '
                    'Fix it and reply with the full corrected ```python code block.')
    if res.get('load_error'):
        return f'Your code does not load: {res["load_error"]}. Reply with the full corrected ```python code block.'
    return 'Your function does not pass the examples. Reply with the full corrected ```python code block.'


def strip_think(text):
    """The final answer without reasoning. Qwen3.5's template opens <think> in the PROMPT when thinking is on, so the
    completion is `reasoning ... </think> answer`: keep what follows the last </think>."""
    t = re.sub(r'<think>.*?</think>', '', text or '', flags=re.S)
    return t.split('</think>')[-1]


def final_answer(text, think):
    """None when thinking was on but never closed (truncated or looping): no answer, scored as a failure."""
    if think and '</think>' not in (text or ''):
        return None
    return strip_think(text)


def extract(text, lang='python'):
    blocks = re.findall(r'```(?:' + lang + r'|py)?\s*\n(.*?)```', strip_think(text), flags=re.S)
    return blocks[-1] if blocks else strip_think(text)


# ---- backends ----------------------------------------------------------------------------------------------------------
def _post(url, body, timeout):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


class Dry:
    def __init__(self, path):
        self.resp = json.loads(Path(path).read_text())

    def chat(self, messages, task_id, attempt, **kw):
        r = self.resp.get(f'{task_id}#{attempt}', self.resp.get(task_id, ''))
        return {'text': r, 'prompt_tokens': None, 'completion_tokens': None, 'latency_s': 0.0}


class Ollama:
    def __init__(self, url, model, think, sampling, max_tokens, ctx):
        self.url, self.model, self.think, self.s, self.max_tokens, self.ctx = url.rstrip('/'), model, think, sampling, max_tokens, ctx

    def chat(self, messages, task_id, attempt, seed=0):
        body = {'model': self.model, 'messages': messages, 'stream': False, 'think': self.think,
                'options': {**{k: v for k, v in self.s.items()}, 'seed': seed, 'num_predict': self.max_tokens, 'num_ctx': self.ctx}}
        t0 = time.perf_counter(); r = _post(self.url + '/api/chat', body, 3600); dt = time.perf_counter() - t0
        m = r.get('message', {})
        return {'text': m.get('content', ''), 'thinking': m.get('thinking'), 'prompt_tokens': r.get('prompt_eval_count'),
                'completion_tokens': r.get('eval_count'), 'latency_s': dt}


class OpenAI:
    def __init__(self, url, model, think, sampling, max_tokens):
        self.url, self.model, self.think, self.s, self.max_tokens = url.rstrip('/'), model, think, sampling, max_tokens

    def chat(self, messages, task_id, attempt, seed=0):
        body = {'model': self.model, 'messages': messages, 'max_tokens': self.max_tokens, 'seed': seed,
                'temperature': self.s['temperature'], 'top_p': self.s['top_p'], 'presence_penalty': self.s['presence_penalty'],
                'top_k': self.s['top_k'], 'min_p': self.s['min_p'],
                'chat_template_kwargs': {'enable_thinking': bool(self.think)}}
        t0 = time.perf_counter(); r = _post(self.url + '/v1/chat/completions', body, 3600); dt = time.perf_counter() - t0
        m = r['choices'][0]['message']; u = r.get('usage', {})
        det = u.get('completion_tokens_details') or {}
        return {'text': m.get('content') or '', 'thinking': m.get('reasoning_content'), 'prompt_tokens': u.get('prompt_tokens'),
                'completion_tokens': u.get('completion_tokens'), 'reasoning_tokens': det.get('reasoning_tokens'),
                'latency_s': dt, 'finish_reason': r['choices'][0].get('finish_reason')}


def seed_of(task_id, attempt, base):
    return int(hashlib.sha256(f'{base}|{task_id}|{attempt}'.encode()).hexdigest()[:8], 16)


VISIBLE_KEYS = ('id', 'cases', 'prompt', 'entry', 'packing')


def run_task(model, task, mode, policy, base_seed, track, think=False, history='bounded'):
    """The model only ever receives `view`, built from the visible cases (and the benchmark prompt for Track 2). Hidden
    cases are used after generation, for scoring in the sandbox, and nowhere else."""
    view = {k: task[k] for k in VISIBLE_KEYS if k in task}
    entry = view.get('entry', 'f') if track == 'nl' else 'f'
    k = 1 if policy == 'none' else int(policy.split('-')[1])
    if mode == 'predict':      # secondary mode: the hidden INPUTS (never outputs) are part of the prompt by design
        user = prompt_predict({**view, 'hidden': [{'input': c['input']} for c in task['hidden']]})
    else:
        user = prompt_nl(view) if track == 'nl' else prompt_program(view)
    messages = [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': user}]
    calls, code, vis = [], '', None
    for att in range(k):
        r = model.chat(messages, view['id'], att, seed=seed_of(view['id'], att, base_seed))
        text = r.get('text') or ''
        ans = final_answer(text, think)
        rec = {k2: r.get(k2) for k2 in ('prompt_tokens', 'completion_tokens', 'reasoning_tokens', 'latency_s', 'finish_reason')}
        rec.update({'response_sha256': hashlib.sha256(text.encode()).hexdigest()[:16], 'answer': ans is not None,
                    'chars_total': len(text), 'chars_answer': len(ans or ''), 'repetitive': repetitive(text)})
        calls.append(rec)
        if mode == 'predict':
            try: pred = json.loads(extract(ans or '', 'json'))
            except ValueError: pred = None
            ok = isinstance(pred, list) and len(pred) == len(task['hidden']) and all(
                json.dumps(p, sort_keys=True) == json.dumps(c['output'], sort_keys=True) for p, c in zip(pred, task['hidden']))
            return {'id': view['id'], 'hidden_pass': ok, 'attempts': 1, 'calls': calls}
        complete = ans is not None and bool(re.search(r'```(?:python|py)?\s*\n.*?```', ans, flags=re.S))
        code = extract(ans) if ans is not None else ''
        vis = sandbox.run_tests(code, entry, [{'args': call_args(view, c['input']), 'expected': c['output']} for c in view['cases']])
        rec['outcome'] = call_outcome(r, ans, complete, vis)
        if vis['passed'] == vis['total'] or att == k - 1:
            break
        # history: 'raw' = pilot v1 (the answer as returned, reasoning stripped); 'bounded' = v2 (approved 2026-12-20):
        # a complete answer is replaced by its code block only; a cut-off or code-less answer by a one-line summary
        if history == 'raw':
            prev = ans if ans is not None else '(no answer)'
        elif complete:
            prev = '```python\n' + code.strip()[:6000] + '\n```'
        else:
            prev = (f'(previous answer omitted: {r.get("completion_tokens") or "?"} tokens, '
                    f'{"cut off at the token limit" if r.get("finish_reason") == "length" else "no complete code block"})')
        fb = feedback_msg(vis, view, entry)
        if not complete:
            fb = 'Your previous answer did not contain a complete ```python code block. Reply with a short, complete solution.'
        messages += [{'role': 'assistant', 'content': prev}, {'role': 'user', 'content': fb}]
    hid = sandbox.run_tests(code, entry, [{'args': call_args(view, c['input']), 'expected': c['output']} for c in task['hidden']]) \
        if task['hidden'] else None
    hidden_pass = None if hid is None else hid['passed'] == hid['total']
    final = calls[-1].get('outcome')
    if final == 'visible_pass' and hidden_pass is not None:
        final = 'pass' if hidden_pass else 'hidden_fail'
    return {'id': view['id'], 'visible_pass': vis['passed'] == vis['total'], 'hidden_pass': hidden_pass,
            'hidden_passed_tests': hid and hid['passed'], 'attempts': len(calls), 'calls': calls, 'outcome': final,
            'load_error': vis.get('load_error'), 'isolation': vis.get('isolation')}


OUTCOMES = ('truncated', 'repetitive', 'no_answer', 'no_code', 'invalid_syntax', 'load_error', 'runtime_error',
            'visible_fail', 'visible_pass', 'hidden_fail', 'pass')


def repetitive(text, n=40):
    """Repetitive generation: in a long text, the share of 40-character chunks that already occurred is >= 50 %."""
    if len(text) < 2000:
        return False
    chunks = [text[i:i + n] for i in range(0, len(text) - n, n)]
    return (len(chunks) - len(set(chunks))) / len(chunks) >= 0.5


def call_outcome(r, ans, complete, vis):
    """One call's failure class (first that applies), separating generation failures from execution and test failures."""
    if r.get('finish_reason') == 'length':
        return 'repetitive' if repetitive(r.get('text') or '') else 'truncated'
    if ans is None:
        return 'no_answer'
    if not complete:
        return 'no_code'
    le = vis.get('load_error') or ''
    if le:
        return 'invalid_syntax' if le.startswith(('SyntaxError', 'IndentationError', 'TabError')) else 'load_error'
    if vis['passed'] == vis['total']:
        return 'visible_pass'
    if any(x.get('error') for x in vis['results']):
        return 'runtime_error'
    return 'visible_fail'


class GpuSampler:
    """Samples `nvidia-smi` power draw and memory every second in a background thread; integrates energy (J)."""
    def __init__(self, period=1.0):
        import threading, subprocess as sp
        self.samples, self.period = [], period
        try:
            self.p = sp.Popen(['nvidia-smi', '--query-gpu=power.draw,memory.used', '--format=csv,noheader,nounits',
                               '-lms', str(int(period * 1000))], stdout=sp.PIPE, text=True)
        except OSError:
            self.p = None; return
        self.t = threading.Thread(target=self._read, daemon=True); self.t.start()

    def _read(self):
        for line in self.p.stdout:
            try:
                parts = [float(x) for x in line.split(',')]
                n = len(parts) // 2       # several GPUs: sum power, sum memory
                self.samples.append((time.time(), sum(parts[0::2][:n] or parts[:1]), sum(parts[1::2][:n] or [0])))
            except ValueError:
                pass

    def stop(self):
        if self.p is None:
            return {'available': False}
        self.p.terminate()
        try: self.p.wait(timeout=5)
        except Exception: pass  # noqa: BLE001
        s = self.samples
        if len(s) < 2:
            return {'available': True, 'samples': len(s)}
        e = sum((b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(s, s[1:]))
        return {'available': True, 'samples': len(s), 'seconds': round(s[-1][0] - s[0][0], 1), 'energy_j': round(e, 1),
                'mean_w': round(sum(x[1] for x in s) / len(s), 1), 'max_w': max(x[1] for x in s),
                'peak_mem_mib': max(x[2] for x in s), 'method': 'nvidia-smi power.draw, 1 s, trapezoid'}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('tasks')
    ap.add_argument('--backend', choices=('dry', 'ollama', 'openai'), required=True)
    ap.add_argument('--responses'); ap.add_argument('--url', default='http://127.0.0.1:11434'); ap.add_argument('--model')
    ap.add_argument('--think', choices=('on', 'off'), default='off')
    ap.add_argument('--sampling', default=None, help='key of SAMPLING (default: the card setting for --think)')
    ap.add_argument('--mode', choices=('program', 'predict'), default='program')
    ap.add_argument('--track', choices=('examples', 'nl'), default='examples')
    ap.add_argument('--policy', default='none', help="'none' or 'visible-K'")
    ap.add_argument('--max-tokens', type=int, default=4096); ap.add_argument('--ctx', type=int, default=16384)
    ap.add_argument('--seed', type=int, default=20261220); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--workers', type=int, default=1, help='concurrent requests (vLLM batches them)')
    ap.add_argument('--gpu-energy', action='store_true', help='sample nvidia-smi power every second')
    ap.add_argument('--history', choices=('bounded', 'raw'), default='bounded',
                    help="retry history: 'bounded' (v2, default) or 'raw' (the original pilot's protocol)")
    ap.add_argument('--save-responses', default=None, help='JSONL file for raw responses (keep outside git; for diagnosis)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    s = SAMPLING[a.sampling or a.think]
    think = a.think == 'on'
    model = (Dry(a.responses) if a.backend == 'dry' else Ollama(a.url, a.model, think, s, a.max_tokens, a.ctx)
             if a.backend == 'ollama' else OpenAI(a.url, a.model, think, s, a.max_tokens))
    tasks = [json.loads(l) for l in open(a.tasks, encoding='utf-8') if l.strip()]
    if a.limit: tasks = tasks[:a.limit]
    gpu = GpuSampler() if a.gpu_energy else None
    t0 = time.perf_counter()

    import threading
    lock = threading.Lock()
    if a.save_responses:
        base_chat = model.chat

        def chat(messages, task_id, attempt, **kw):
            r = base_chat(messages, task_id, attempt, **kw)
            with lock, open(a.save_responses, 'a', encoding='utf-8') as fh:
                fh.write(json.dumps({'id': task_id, 'attempt': attempt, 'finish_reason': r.get('finish_reason'),
                                     'completion_tokens': r.get('completion_tokens'), 'text': r.get('text')}) + '\n')
            return r
        model.chat = chat

    def one(t):
        try:
            r = run_task(model, t, a.mode, a.policy, a.seed, a.track, think, a.history)
        except Exception as e:  # noqa: BLE001  (an infrastructure failure is recorded, never silently dropped)
            r = {'id': t['id'], 'error': f'{type(e).__name__}: {e}', 'hidden_pass': None if not t['hidden'] else False,
                 'calls': [], 'attempts': 0}
        print(json.dumps({k: r.get(k) for k in ('id', 'visible_pass', 'hidden_pass', 'attempts', 'error')}), flush=True)
        return r
    if a.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(a.workers) as ex:
            rows = list(ex.map(one, tasks))          # results in task order
    else:
        rows = [one(t) for t in tasks]
    wall = time.perf_counter() - t0
    energy = gpu.stop() if gpu else None
    calls = [c for r in rows for c in r['calls']]
    tok = [c.get('completion_tokens') or 0 for c in calls]
    scored = [r for r in rows if r.get('hidden_pass') is not None]
    summ = {'tasks': len(rows), 'hidden_scored': len(scored), 'hidden_pass': sum(bool(r['hidden_pass']) for r in scored),
            'visible_pass': sum(bool(r.get('visible_pass')) for r in rows), 'errors': sum('error' in r for r in rows),
            'calls': len(calls), 'completion_tokens': sum(tok), 'prompt_tokens': sum(c.get('prompt_tokens') or 0 for c in calls),
            'truncated_calls': sum(c.get('finish_reason') == 'length' for c in calls),
            'no_answer_calls': sum(not c.get('answer', True) for c in calls),
            'latency_s_sum': round(sum(c.get('latency_s') or 0 for c in calls), 2), 'wall_s': round(wall, 2),
            'workers': a.workers, 'gpu': energy,
            'outcomes': {o: sum(r.get('outcome') == o for r in rows) for o in OUTCOMES},
            'call_outcomes': {o: sum(c.get('outcome') == o for c in calls) for o in OUTCOMES}}
    cfg = {k: getattr(a, k) for k in ('backend', 'model', 'think', 'mode', 'track', 'policy', 'max_tokens', 'ctx', 'seed', 'workers', 'history')}
    cfg['harness_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    cfg['sandbox_sha256'] = hashlib.sha256((HERE / 'sandbox.py').read_bytes()).hexdigest()
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({'config': dict(cfg, sampling=s), 'summary': summ, 'rows': rows}, indent=1))
    print('SUMMARY', json.dumps(summ))
    return 0


if __name__ == '__main__':
    sys.exit(main())
