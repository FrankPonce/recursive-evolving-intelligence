"""ARENA-1 runner: one system (one adapter process) over one task file, one task at a time. Standard library only.

    python3 -I arena.py OUT.jsonl --tasks visible.jsonl --hidden hidden.jsonl --limit 30 --replicate 0 -- ADAPTER CMD...

The runner owns the clock, the hidden cases and the verdicts; an adapter sees hidden inputs only after its solve has
returned. A task counts as solved within the limit when a program came back within limit + tolerance (5 % of the limit, at
most 1 s, the same for every system; measured here, around the request) and its outputs equal the expected ones.
An adapter that does not answer within limit + GRACE seconds is killed and restarted; that task is unsolved.
--replicate k starts the task order k * n/3 tasks later, so replicates do not share an order (as bench_mode --arm-offset).
An existing output file is never appended to or replaced.
"""
import argparse
import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

GRACE, APPLY_S, START_S = 20.0, 30.0, 600.0


def same(a, b):
    """exact equality of JSON values, types included (True is not 1)"""
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def tolerance(limit):
    return min(1.0, 0.05 * limit)


class Adapter:
    def __init__(self, cmd, log):
        self.cmd, self.log, self.p, self.starts = cmd, log, None, 0

    def start(self):
        self.starts += 1
        self.p = subprocess.Popen(self.cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log,
                                  start_new_session=(os.name == 'posix'))
        self.q = queue.Queue(); p, q = self.p, self.q

        def pump():
            for line in p.stdout: q.put(line)
            q.put(None)
        threading.Thread(target=pump, daemon=True).start()
        return self.ask({'op': 'hello'}, START_S)

    def ask(self, msg, timeout):
        """the answer, or None if the process died or did not answer in time (then it is killed)"""
        try:
            self.p.stdin.write((json.dumps(msg) + '\n').encode('utf-8')); self.p.stdin.flush()
            line = self.q.get(timeout=timeout)
        except (queue.Empty, OSError):
            line = None
        if line is None:
            self.kill(); return None
        return json.loads(line)

    def kill(self):
        if self.p is None: return
        try:
            if os.name == 'posix': os.killpg(self.p.pid, signal.SIGKILL)
            else: self.p.kill()
        except (ProcessLookupError, PermissionError):
            pass
        self.p.wait(); self.p = None


def judge(outputs, expected):
    return [('v' in o and same(o['v'], e)) for o, e in zip(outputs, expected)]


def run_task(ad, t, hid, limit, max_values):
    row = {'id': t['id'], 'set': t['set'], 'n_inputs': len(t['inputs'][0]), 'n_visible': len(t['outputs']), 'n_new_hidden': 0}
    if ad.p is None and ad.start() is None:
        return dict(row, found=False, error='adapter did not start')
    if ad.ask({'op': 'reset'}, START_S) is None:
        return dict(row, found=False, error='adapter lost in reset')
    c0 = ad.ask({'op': 'resources'}, APPLY_S) or {}
    w0 = time.perf_counter()
    r = ad.ask({'op': 'solve', 'inputs': t['inputs'], 'outputs': t['outputs'], 'limit': limit, 'max_values': max_values},
               limit + GRACE)
    wall = time.perf_counter() - w0
    row['wall_s'] = round(wall, 4)
    if r is None:
        return dict(row, found=False, error='no answer in time or process lost')
    row.update({k: r[k] for k in ('found', 'solve_s', 'program', 'info', 'unrepresentable', 'error') if k in r})
    row['found'] = bool(r.get('found')); row['in_time'] = wall <= limit + tolerance(limit); row['strict_in_time'] = wall <= limit
    c1 = ad.ask({'op': 'resources'}, APPLY_S) or {}
    if c0.get('cpu_s') is not None and c1.get('cpu_s') is not None: row['cpu_s'] = round(c1['cpu_s'] - c0['cpu_s'], 3)
    row.update({k: c1[k] for k in ('rss_peak_mb', 'gpu_peak_mb') if k in c1})
    if not row['found']:
        return row
    h = hid.get(t['id']) or {'inputs': [], 'outputs': []}      # hidden cases that are not already visible
    seen = {json.dumps(x, sort_keys=True) for x in t['inputs']}
    new = [i for i, x in enumerate(h['inputs']) if json.dumps(x, sort_keys=True) not in seen]
    hx, hy = [h['inputs'][i] for i in new], [h['outputs'][i] for i in new]
    row['n_new_hidden'] = len(new)
    for name, x, y in (('fit', t['inputs'], t['outputs']), ('hidden', hx, hy)):
        if not x: row[name] = None; continue
        a = ad.ask({'op': 'apply', 'inputs': x}, APPLY_S) if ad.p else None
        if a and 'outputs' in a: row[name] = all(judge(a['outputs'], y))
        else: row[name + '_apply_error'] = (a or {}).get('error', 'no answer')
        k = ad.ask({'op': 'check', 'inputs': x, 'outputs': y}, APPLY_S) if ad.p else None
        if k and 'ok' in k:                                     # the system's own verdict: a cross-check, or the fallback
            row[name + '_own'] = k['ok']; row.setdefault(name, k['ok'])
        row.setdefault(name, False)
    return row


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--tasks', required=True); ap.add_argument('--hidden', required=True)
    ap.add_argument('--limit', type=float, required=True); ap.add_argument('--max-values', type=int)
    ap.add_argument('--replicate', type=int, default=0); ap.add_argument('--set', help='only this task set')
    ap.add_argument('--label', required=True)
    argv = list(sys.argv[1:] if argv is None else argv)
    k = argv.index('--') if '--' in argv else len(argv)
    a, cmd = ap.parse_args(argv[:k]), argv[k + 1:]
    if not cmd: ap.error('no adapter command')
    tasks = [json.loads(l) for l in open(a.tasks, encoding='utf-8') if l.strip()]
    hid = {h['id']: h for h in (json.loads(l) for l in open(a.hidden, encoding='utf-8') if l.strip())}
    if a.set: tasks = [t for t in tasks if t['set'] == a.set]
    if len({t['id'] for t in tasks}) != len(tasks) or not tasks: sys.exit('task ids missing or repeated')
    k = (a.replicate * len(tasks) // 3) % len(tasks); tasks = tasks[k:] + tasks[:k]
    out = Path(a.out)
    if out.exists(): sys.exit(f'{out} exists; not touched')
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'x', encoding='utf-8', newline='\n') as f, open(out.with_suffix('.stderr.log'), 'ab') as log:
        ad = Adapter(cmd, log); t0 = time.time(); hello = ad.start()
        if hello is None: sys.exit('adapter did not start; see ' + str(out.with_suffix('.stderr.log')))
        head = {'header': True, 'label': a.label, 'limit': a.limit, 'max_values': a.max_values, 'replicate': a.replicate,
                'tolerance': tolerance(a.limit), 'n_tasks': len(tasks), 'start_s': round(time.time() - t0, 1), 'hello': hello}
        f.write(json.dumps(head) + '\n')
        for t in tasks:
            row = run_task(ad, t, hid, a.limit, a.max_values)
            f.write(json.dumps(row) + '\n'); f.flush()
        if ad.p: ad.ask({'op': 'quit'}, 10); ad.kill()
        f.write(json.dumps({'footer': True, 'starts': ad.starts, 'total_s': round(time.time() - t0, 1)}) + '\n')


if __name__ == '__main__':
    main()
