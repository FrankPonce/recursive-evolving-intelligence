"""Long equal-trial ablation: does the learned operator arm help over many trials?

Arms: portfolio (blind + grounded + learned), portfolio without the learned arm,
random, random6. Equal trial counts, so this compares quality per trial, not speed.
Search never sees the panels; they are evaluated after each checkpoint.
Usage: python examples/long_ablation.py OUTDIR [TRIALS] [SEEDS...]
"""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo.cosmos import new_state, initial_cases, step, task_witnesses, frontier_signatures
from exnihilo.evaluation import panels, deep_panels

ARMS = {'portfolio': ('portfolio', None),
        'portfolio-no-learned': ('portfolio', ('blind', 'grounded')),
        'random': ('random', None), 'random6': ('random6', None)}


def main(out, trials=3000, seeds=(11, 42, 73, 101, 137)):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    panel = panels(); deep = [{k: v for k, v in t.items() if k != 'reference'} for t in deep_panels()]
    probes = {k: {'probe': v['probe']} for k, v in initial_cases().items()}
    checkpoints = sorted({c for c in (250, 500, 1000, 2000, trials) if c <= trials})
    rows = []
    for seed in seeds:
        for name, (mode, arms) in ARMS.items():
            s = new_state(seed, initial_cases()); s['mode'] = mode
            if arms: s['arms'] = {a: {'uses': 0, 'reward': 0.0, 'work': 0} for a in arms}
            t0 = time.perf_counter()
            for n in range(1, trials + 1):
                step(s, mode=mode)
                if n in checkpoints:
                    dw = task_witnesses(s, deep)
                    row = {'seed': seed, 'arm': name, 'trials': n, 'seconds': time.perf_counter() - t0,
                           'tasks': len(task_witnesses(s, panel)), 'deep_tasks': len(dw),
                           'deep_witnesses': {k: v['program'] for k, v in dw.items()},
                           'semantics': len(frontier_signatures(s, probes)[0]),
                           'library': len(s['lib'])}
                    rows.append(row); print(json.dumps({k: v for k, v in row.items() if k != 'deep_witnesses'}), flush=True)
                    (out / 'rows.json').write_text(json.dumps(rows, indent=1), encoding='utf-8')
    summary = {}
    for name in ARMS:
        for c in checkpoints:
            rs = [r for r in rows if r['arm'] == name and r['trials'] == c]
            summary[f'{name}@{c}'] = {k: sum(r[k] for r in rs) / len(rs) for k in ('tasks', 'deep_tasks', 'semantics', 'seconds', 'library')}
    (out / 'summary.json').write_text(json.dumps(summary, indent=1), encoding='utf-8')
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], int(a[1]) if len(a) > 1 else 3000, tuple(int(x) for x in a[2:]) or (11, 42, 73, 101, 137))
