"""Isolated execution of candidate Python for EXT-3 (REI's compiled programs and language-model code alike).

One call runs a candidate module in a FRESH interpreter process (`python -I -S`: no user site, no site-packages, no
PYTHON* environment variables, the script directory not on sys.path) inside an empty temporary working directory, with
a wall-clock timeout and a cap on captured output. The candidate never shares a process with the harness, REI or the
model. The child receives the tests on stdin as JSON and returns one JSON line per test.

Hardening applied where the platform allows it:
  * Linux: RLIMIT_AS (memory), RLIMIT_CPU, RLIMIT_NOFILE, RLIMIT_FSIZE, no core files (via `prlimit`), a new session;
    and, when
    `unshare` is available without privileges, a private network namespace (`unshare -rn`: no network at all).
  * Windows (development laptop): timeout and output cap only. Confirmatory runs execute on Linux (Verda).
The same function serves both systems, so both are scored by identical code.

Scoring: a test passes when the candidate returns without raising and the JSON serialization of its result equals the
expected value's (REI's kernel compares `json.dumps(..., sort_keys=True)`; for the integer-list tasks used here this is
exact equality). Benchmarks with float tolerance are scored by their own checker (not used for the native tier).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

RUNNER = r'''
import json, sys
def _dump(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False)
src = open("candidate.py", encoding="utf-8").read()
spec = json.loads(sys.stdin.read())
ns = {"__name__": "candidate"}
try:
    exec(compile(src, "candidate.py", "exec"), ns)
    fn = ns[spec["entry"]]
except BaseException as e:
    print(json.dumps({"load_error": type(e).__name__ + ": " + str(e)[:300]})); sys.exit(0)
for t in spec["tests"]:
    try:
        v = fn(*t["args"])
        try:
            ok = _dump(v) == _dump(t["expected"])
            got = _dump(v)[:200]
        except BaseException as e:
            ok, got = False, "unserializable: " + type(e).__name__
        print(json.dumps({"ok": ok, "got": got}))
    except BaseException as e:
        print(json.dumps({"ok": False, "error": type(e).__name__ + ": " + str(e)[:200]}))
    sys.stdout.flush()
'''


def _limits(mem_mb, cpu_s):
    """rlimits through util-linux `prlimit` (an exec wrapper), not preexec_fn: preexec_fn is unsafe when the harness
    runs requests in threads."""
    if not shutil.which('prlimit'):
        return []
    return ['prlimit', f'--as={mem_mb * 2 ** 20}', f'--cpu={cpu_s}', '--nofile=32', f'--fsize={2 ** 20}', '--core=0', '--']


def _unshare_ok():
    if not sys.platform.startswith('linux') or not shutil.which('unshare'):
        return False
    try:
        return subprocess.run(['unshare', '-rn', 'true'], capture_output=True, timeout=5).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


_UNSHARE = None


def run_tests(code, entry, tests, timeout=10.0, mem_mb=1024, python=None, max_out=1_000_000):
    """tests: [{'args': [...], 'expected': value}]. Returns {'passed', 'total', 'results', 'load_error', 'timeout',
    'wall_s', 'isolation'}."""
    global _UNSHARE
    python = python or sys.executable
    d = tempfile.mkdtemp(prefix='ext3sb_')
    try:
        with open(os.path.join(d, 'candidate.py'), 'w', encoding='utf-8') as f:
            f.write(code)
        with open(os.path.join(d, 'runner.py'), 'w', encoding='utf-8') as f:
            f.write(RUNNER)
        cmd = [python, '-I', '-S', 'runner.py']
        kw, iso = {}, ['fresh-process', 'isolated-mode', 'empty-cwd', 'timeout']
        if sys.platform.startswith('linux'):
            kw['start_new_session'] = True
            lim = _limits(mem_mb, int(timeout) + 1)
            if lim:
                cmd = lim + cmd; iso.append('rlimits')
            if _UNSHARE is None:
                _UNSHARE = _unshare_ok()
            if _UNSHARE:
                cmd = ['unshare', '-rn'] + cmd; iso.append('no-network')
        env = {'PATH': os.environ.get('PATH', ''), 'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''),
               'PYTHONHASHSEED': '0', 'PYTHONIOENCODING': 'utf-8'}
        t0 = time.perf_counter()
        try:
            p = subprocess.run(cmd, input=json.dumps({'entry': entry, 'tests': tests}), capture_output=True, text=True,
                               cwd=d, timeout=timeout, env=env, encoding='utf-8', **kw)
            out, to = p.stdout[:max_out], False
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b'')
            out = (out.decode('utf-8', 'replace') if isinstance(out, bytes) else out)[:max_out]; to = True
        wall = time.perf_counter() - t0
        lines = [json.loads(x) for x in out.splitlines() if x.strip().startswith('{')]
        if lines and 'load_error' in lines[0]:
            return {'passed': 0, 'total': len(tests), 'results': [], 'load_error': lines[0]['load_error'], 'timeout': to,
                    'wall_s': wall, 'isolation': iso}
        res = lines[:len(tests)]
        res += [{'ok': False, 'error': 'timeout' if to else 'no result'}] * (len(tests) - len(res))
        return {'passed': sum(bool(r.get('ok')) for r in res), 'total': len(tests), 'results': res, 'load_error': None,
                'timeout': to, 'wall_s': wall, 'isolation': iso}
    finally:
        shutil.rmtree(d, ignore_errors=True)



VALUES_RUNNER = r"""
import json, sys
src = open("candidate.py", encoding="utf-8").read()
spec = json.loads(sys.stdin.read())
ns = {"__name__": "candidate"}
try:
    exec(compile(src, "candidate.py", "exec"), ns)
    fn = ns[spec["entry"]]
except BaseException as e:
    print(json.dumps({"load_error": type(e).__name__ + ": " + str(e)[:200]})); sys.exit(0)
for args in spec["args"]:
    try:
        v = fn(*args)
        print(json.dumps({"value": v}, allow_nan=False))
    except BaseException as e:
        print(json.dumps({"error": type(e).__name__ + ": " + str(e)[:200]}))
    sys.stdout.flush()
"""


def run_values(code, entry, args_list, timeout=60.0, mem_mb=1024, python=None):
    """Run `entry(*args)` for each argument list in a fresh isolated process (same isolation as run_tests). Returns
    ({'value': v} or {'error': msg} per call, load_error, timed_out). Values must be JSON-serializable. Used to compute
    reference outputs for authored problems: the reference is untrusted model output, so it only ever runs here."""
    global _UNSHARE
    python = python or sys.executable
    d = tempfile.mkdtemp(prefix='ext3sv_')
    try:
        with open(os.path.join(d, 'candidate.py'), 'w', encoding='utf-8') as f:
            f.write(code)
        with open(os.path.join(d, 'runner.py'), 'w', encoding='utf-8') as f:
            f.write(VALUES_RUNNER)
        cmd, kw = [python, '-I', '-S', 'runner.py'], {}
        if sys.platform.startswith('linux'):
            kw['start_new_session'] = True
            cmd = _limits(mem_mb, int(timeout) + 1) + cmd
            if _UNSHARE is None:
                _UNSHARE = _unshare_ok()
            if _UNSHARE:
                cmd = ['unshare', '-rn'] + cmd
        env = {'PATH': os.environ.get('PATH', ''), 'SYSTEMROOT': os.environ.get('SYSTEMROOT', ''), 'PYTHONHASHSEED': '0',
               'PYTHONIOENCODING': 'utf-8'}
        try:
            p = subprocess.run(cmd, input=json.dumps({'entry': entry, 'args': args_list}), capture_output=True, text=True,
                               cwd=d, timeout=timeout, env=env, encoding='utf-8', **kw)
            out, to = p.stdout[:5_000_000], False
        except subprocess.TimeoutExpired as e:
            out = e.stdout or ''; out = out.decode('utf-8', 'replace') if isinstance(out, bytes) else out; to = True
        lines = []
        for x in out.splitlines():
            if x.strip().startswith('{'):
                try: lines.append(json.loads(x))
                except ValueError: lines.append({'error': 'unparseable output'})
        if lines and 'load_error' in lines[0]:
            return [], lines[0]['load_error'], to
        res = lines[:len(args_list)]
        return res + [{'error': 'timeout' if to else 'no result'}] * (len(args_list) - len(res)), None, to
    finally:
        shutil.rmtree(d, ignore_errors=True)
