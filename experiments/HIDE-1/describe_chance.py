"""HIDE-1, added after the run (2026-12-23): a chance baseline for "describing". For a sample of unseen tasks, the
specs are rederived exactly as in the run (rei.specgap pool with the condition's held pieces; generic specs) and each
item's specs are tested against the hidden pieces of OTHER tasks. No solve is run. Counts only.
    py -3.12 describe_chance.py ROWS.jsonl OUT.json N_TASKS"""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hide1 as H

rows = [json.loads(x) for x in Path(sys.argv[1]).read_text(encoding='utf-8').splitlines() if x.strip()]
n = int(sys.argv[3])
seeds = sorted(r['seed'] for r in rows if r['split'] == 'unseen' and 'items' in r)
seeds = sorted(random.Random('hide-1-describe-chance').sample(seeds, min(n, len(seeds))))
from rei import engine  # noqa: F401
from rei.solver import Rei, language
from rei import specgap
import contextlib
rei = Rei(mode='single-shot')
items = []
with language():
    for s in seeds:
        t = H.make_task('unseen', s)
        f, g, d = tuple(t['f']), tuple(t['g']), [tuple(x) for x in t['distract']]
        held = [f, g] + d[:4]
        for cond, hide in (('F', f), ('G', g)):
            pieces = [p for p in held if p != hide] + [d[4]]
            vis = t['cases']; ys = [c['output'] for c in vis]
            with H.Held(rei, pieces):
                vals, owned = specgap.pool(rei, {'cases': vis})
                with contextlib.ExitStack() as st:
                    specgap._enter(st, rei, {'cases': vis})
                    specs = specgap.derive({'cases': vis}, vals, owned)
                gen = H.generic_specs(vals, ys)
            items.append({"seed": s, "cond": cond, "hidden": hide, "specs": specs, "gen": gen}); print(len(items), flush=True, file=sys.stderr)
own = [H.describes(it['hidden'], it['specs'], it['gen']) for it in items]
cross_sg = cross_gg = cross_n = 0
for a in items:
    for b in items:
        if a['seed'] == b['seed']:
            continue
        sg, gg = H.describes(b['hidden'], a['specs'], a['gen'])
        cross_sg += sg; cross_gg += gg; cross_n += 1
out = {'tasks': len(seeds), 'items': len(items),
       'own': {'specgap': sum(x for x, _ in own), 'generic': sum(y for _, y in own), 'either': sum(x or y for x, y in own)},
       'other_tasks_pieces': {'pairs': cross_n, 'specgap': cross_sg, 'generic': cross_gg,
                              'specgap_rate': round(cross_sg / cross_n, 5), 'generic_rate': round(cross_gg / cross_n, 5)}}
Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding='utf-8'); print(json.dumps(out, indent=1))
