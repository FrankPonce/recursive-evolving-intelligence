"""Record a differential-test corpus for REI-NATIVE: real enumerated programs executed by the Python reference kernel.

    python record_trace.py OUT.jsonl IO.json [IO.json ...] [--tasks 30] [--cands 4000]

For each task's visible inputs: enumerate with REI's enumerator in REI's search contexts (as rei.bench.probe), keep
the observationally distinct trial programs, and execute every program on every visible input of this task AND of the
next task (cross-inputs exercise type and error paths). Each line: {"p": program, "x": input, "out": dump(output) or
null, "err": exception class or null}. Hidden cases are never read.
"""
import collections, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from rei import engine  # noqa: F401
from rei import backend as _backend; _backend.apply('python')  # noqa: E402  Python reference (native3 is REI's default: rei/backend.py)
from rei import bench
from exnihilo.cosmos import dump, execute
from exnihilo.schedule import ResumableEnumerator

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)


def main():
    a = sys.argv[1:]; out = Path(a[0]); files = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and not a[i - 1].startswith('--')]
    ntask = int(a[a.index('--tasks') + 1]) if '--tasks' in a else 30
    ncand = int(a[a.index('--cands') + 1]) if '--cands' in a else 4000
    tasks = []
    for f in files:
        d = json.load(open(f))
        for t in d['tasks']:
            tasks.append([c['input'] for c in t['cases']])          # visible cases only
    tasks = tasks[:ntask]
    freq, n, errs = collections.Counter(), 0, collections.Counter()
    with bench._search_contexts(), out.open('w') as fh:
        for i, xs in enumerate(tasks):
            e = ResumableEnumerator({'t': {'train': xs, 'probe': xs}}, ()); e.run(0.0)
            e.arm({'cases': [{'input': x, 'output': {'__no_target__': i}} for x in xs]}); e.slice(cands=ncand)
            progs = [t['program'] for t in e.trials]
            inputs = xs + tasks[(i + 1) % len(tasks)]
            for p in progs:
                stack = [p]
                while stack:
                    q = stack.pop(); freq[q[0]] += 1; stack.extend(c for c in q[1:] if isinstance(c, list))
                for x in inputs:
                    try: o, er = dump(execute(p, x, {})), None
                    except ERR as ex: o, er = None, type(ex).__name__
                    errs[er] += 1; n += 1
                    fh.write(json.dumps({'p': p, 'x': x, 'out': o, 'err': er}) + '\n')
            print(i, len(progs), n, flush=True)
    print('evaluations', n, 'errors', dict(errs))
    print('operator frequency', freq.most_common())


if __name__ == '__main__':
    main()
