"""ARENA-1 wire protocol, adapter side. Standard library only; runs on Python 3.8 (outside systems) and 3.12 (REI).

One adapter process per system. One JSON object per line on stdin, one JSON object per line on stdout:
  {"op": "hello"}                               -> system, version, settings, supported operations
  {"op": "reset"}                               -> clear everything carried from task to task (not timed)
  {"op": "solve", "inputs": [[arg, ...], ...], "outputs": [...], "limit": seconds, "max_values": n or null}
                                                -> found, solve_s, program (text), info
  {"op": "apply", "inputs": [[arg, ...], ...]}  -> outputs of the LAST program: [{"v": value} or {"e": error}, ...]
  {"op": "check", "inputs": ..., "outputs": ...}-> ok: the system's own verdict on these cases (optional)
  {"op": "resources"}                           -> peak memory and CPU seconds of the process
  {"op": "train"} / {"op": "checkpoint"}        -> unsupported unless the system implements them
  {"op": "quit"}
Inputs are lists of arguments, one list per example. Hidden cases reach an adapter only after its solve has returned
(apply sends inputs without outputs; check is REI's cross-check only). Anything a system prints goes to stderr.
"""
import json
import os
import sys
import time
import traceback


def resources():
    try:
        import resource
        a, b = resource.getrusage(resource.RUSAGE_SELF), resource.getrusage(resource.RUSAGE_CHILDREN)
        return {'rss_peak_mb': round(max(a.ru_maxrss, b.ru_maxrss) / 1024.0, 1),
                'cpu_s': round(a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime, 3)}
    except ImportError:                                   # Windows (unit tests only)
        return {'rss_peak_mb': None, 'cpu_s': round(time.process_time(), 3)}


def serve(adapter):
    """Answer requests until quit or end of input. `adapter` has methods named after the operations."""
    out = os.fdopen(os.dup(1), 'w', encoding='utf-8', newline='\n')
    os.dup2(2, 1); sys.stdout = sys.stderr                # nothing but answers on the protocol channel
    inp = os.fdopen(os.dup(0), 'r', encoding='utf-8')

    def reply(d):
        out.write(json.dumps(d) + '\n'); out.flush()
    for line in inp:
        if not line.strip():
            continue
        msg = json.loads(line); op = msg.pop('op')
        if op == 'quit':
            reply({'ok': True}); break
        if op == 'resources':
            r = resources(); extra = getattr(adapter, 'resources', None)
            if extra: r.update(extra())
            reply(r); continue
        fn = getattr(adapter, op, None)
        if fn is None:
            reply({'unsupported': op}); continue
        try:
            reply(fn(**msg))
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            reply({'error': (type(e).__name__ + ': ' + str(e))[:300]})
