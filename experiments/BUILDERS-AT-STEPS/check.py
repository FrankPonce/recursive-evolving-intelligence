"""ceiling.py --check: both runners as separate processes on made-up tasks, normally and with faults; everything they print or write is searched
for the planted secret words. Prints one line per check, never the output itself. Exit code 1 if any check fails."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import made_up as M  # noqa: E402


def main():
    bad = 0

    def say(name, ok):
        nonlocal bad
        bad += not ok; print(('ok      ' if ok else 'FAILED  ') + name, flush=True)
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); M.main(d); texts = []

        def run(script, out, *args):
            r = subprocess.run([sys.executable, str(HERE / script), str(d / out), *map(str, args)], capture_output=True, timeout=900)
            texts.append((r.stdout + r.stderr).decode('utf-8', 'replace'))
            if (d / out).exists(): texts.append((d / out).read_text(encoding='utf-8')); return r.returncode, json.loads(texts[-1])
            return r.returncode, None
        fam = ('--families', d / 'families', '--made-up')
        _, c = run('ceiling.py', 'c.json', '--tasks', d / 'ids.jsonl', *fam)
        say('measurement 1: known paths found, no-path task not found, faulty reference counted as an error',
            c is not None and (c['tasks'], c['reached'], c['covered at 0.3 s'], c.get('error other')) == (4, 3, 2, 1))
        _, o = run('order.py', 'o.json', '--tasks', d / 'blind.jsonl', '--made-up')
        say('measurement 2: known paths found right, no other task answered', o is not None and not o['errors'] and o['at 5.0 s'] == {'right': 2, 'wrong': 0, 'net': 2})
        code, x = run('order.py', 'x1.json', '--tasks', d / 'ids.jsonl', '--made-up'); say('measurement 2 refuses a file with ids', code != 0 and x is None)
        code, x = run('ceiling.py', 'x2.json', '--tasks', d / f'{M.SECRETS[0]}.jsonl', *fam); say('measurement 1 stops on a missing file', code != 0 and x is None)
        code, x = run('order.py', 'x3.json', '--tasks', d / f'{M.SECRETS[0]}.jsonl', '--made-up'); say('measurement 2 stops on a missing file', code != 0 and x is None)
        f = d / 'families' / 'S0.json'; whole = f.read_text(encoding='utf-8'); f.write_text(whole.replace('def solve(xs):', 'def quokka(:'), encoding='utf-8')
        _, x = run('ceiling.py', 'x4.json', '--tasks', d / 'ids.jsonl', *fam); say('code that cannot be parsed is counted by type', x is not None and x.get('error SyntaxError') == 4)
        f.write_text(whole[:-40], encoding='utf-8')
        code, x = run('ceiling.py', 'x5.json', '--tasks', d / 'ids.jsonl', *fam); say('measurement 1 stops on a broken family file', code != 0 and x is None)
        say('no secret word in anything printed or written', not any(w in t for w in M.SECRETS for t in texts))
    print('CHECK PASSED' if not bad else f'CHECK FAILED: {bad}'); return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
