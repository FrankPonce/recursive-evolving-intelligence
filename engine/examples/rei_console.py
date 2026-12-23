"""Talk to REI, look into her state, teach a copy of her (docs/INVENTION_ENGINE.md section 60).

  python examples/rei_console.py brain                         what REI is made of and what she knows
  python examples/rei_console.py ask '[[[3,1,2],[1,2,3]], [[5,4],[4,5]]]' [--secs 10] [--peers scheduled-v1,typed-v1,contextual-v1]
        REI tries to find a rule for the examples with her own reasoning peers, then explains what she did
  python examples/rei_console.py teach NAME '["reverse", ["sort", ["input"]]]' --examples '[[[3,1,2],[3,2,1]]]' [--fork FORKNAME]
        a lesson: verified on its examples by the trusted evaluator, stored as provenance 'taught' in a FORK
        (forks/<FORKNAME>.json, never the canonical lineage)

Nothing here changes lineage/rei. `ask` runs on a copy; its attempt is not recorded in REI's memory.
"""
import argparse
import contextlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import cosmos, folds, positional, pulsar, reasoning  # noqa: E402
from exnihilo.cosmos import dump, execute, size  # noqa: E402
from exnihilo.genesis import Genesis, _ctx  # noqa: E402
from exnihilo.lineage import Lineage, Mind  # noqa: E402

FORKS = ROOT / 'forks'


def brain(g, lin=None):
    r = Mind(g).r; voc = r['vocabulary']; out = []
    out.append(f"I am {r['identity']['name']} (lineage {r['identity']['lineage_id']}), at checkpoint {lin.head_name() if lin else 'fork'}.")
    out.append(f"I have spent {r['resources'].get('acquisition', 0):.0f} CPU seconds acquiring knowledge and {r['resources'].get('reasoning', 0):.0f} reasoning.")
    out.append(f"I remember {r['episodes']['count']} episodes (hash-chained) and {r['experiences']['count']} observations.")
    out.append('Mechanisms I was taught:')
    for a in r['architecture']: out.append(f"  - {a['mechanism'][:110]}")
    kinds = Counter((v['kind'], v['provenance'], v['status']) for v in voc.values())
    out.append('What I know (kind, how I got it, status):')
    for (k, p, s), n in sorted(kinds.items()): out.append(f'  - {n} x {k}, {p}, {s}')
    for k, v in sorted(voc.items()):
        pl = v.get('payload', {})
        if v['kind'] == 'program-transformation':
            what = pl.get('pattern') or pl.get('program'); out.append(f"  {k}: {pl.get('mechanism')} transformation, explains {pl.get('training_coverage')} training laws: {json.dumps(what)[:90]}")
        elif v['kind'] == 'recognition-prior':
            top = [t for t in pl.get('adj', []) if t[3] == 0][:6]
            out.append(f"  {k}: recognition prior from {pl.get('corpus_programs')} programs ({v['provenance']}); my favourite links: " + ', '.join(f'{a}<-{c}' for a, _, c, _ in top))
        elif v['kind'] == 'basis-representation': out.append(f"  {k}: a representation I acquired myself ({v['status']})")
        elif v['kind'] == 'taught-program': out.append(f"  {k}: taught program {json.dumps(pl.get('program'))[:80]} (verified on {pl.get('examples')} examples)")
    return '\n'.join(out)


def ask(g, pairs, secs, peers=None):
    """peers=None: REI's own reasoning configuration (state['rei']['reasoning'], taught by migration, 69.14), else an
    equal split over the named peers."""
    task = {'cases': [{'input': i, 'output': o} for i, o in pairs]}; lines = []
    cfg = g.state['rei'].get('reasoning') or {}
    if peers: plan = tuple((p, 1.0 / len(peers)) for p in peers)
    else: plan = tuple((p, s) for p, s in cfg.get('plan', [['scheduled-v1', 0.5], ['typed-v1', 0.5]])); peers = [p for p, _ in plan]
    with (positional.installed() if 'positional-v2' in cfg.get('language', []) and 'e_mapi' not in cosmos.HIGHER else contextlib.nullcontext()):
        return _ask(g, task, pairs, secs, plan, peers, lines)


def _ask(g, task, pairs, secs, plan, peers, lines):
    r = reasoning.solve(g, task, secs, plan=plan)
    for a in r.get('attempts', []):
        lines.append(f"  - with {a['peer']} I spent {a['cost']['cpu']:.1f} CPU s and {(a['info'] or {}).get('generated', '?')} candidates: "
                     + ('found a rule that fits every example.' if a['fits_visible'] else 'nothing fit every example.'))
    p = r.get('program')
    if p is None: return 'I could not find a rule within my budget.\n' + '\n'.join(lines)
    with reasoning._context(r.get('peer') or peers[0], g):
        check = [dump(execute(p, i, {})) == dump(o) for i, o in pairs]
    return (f"I think the rule is: {json.dumps(p)}  (size {size(p)})\n"
            f"It reproduces {sum(check)} of {len(check)} examples. What I tried:\n" + '\n'.join(lines))


def teach(name, program, pairs, fork):
    FORKS.mkdir(exist_ok=True); path = FORKS / f'{fork}.json'
    if path.exists(): g = Genesis.load(str(path))
    else: g = Lineage(str(ROOT / 'lineage' / 'rei')).fork()
    with _ctx(g.state['substrate']):
        ok = []
        for i, o in pairs:
            try: ok.append(dump(execute(program, i, {})) == dump(o))
            except Exception: ok.append(False)
    if len(ok) < 2: return 'Lesson rejected: a lesson needs at least 2 examples (an empty list would pass vacuously). Nothing stored.'
    if not all(ok): return f'Lesson rejected: the program reproduces {sum(ok)} of {len(ok)} of its own examples. Nothing stored.'
    m = Mind(g); m.add_entry(name, 'taught-program', {'program': program, 'examples': len(pairs), 'teacher': 'Claude (console)'},
                             'taught', 'development', {'from': 'rei_console teach', 'fork': fork})
    g.state['library'].append({'body': program, 'cost': 1, 'born': len(g.state['history']), 'taught': name})   # usable as a building block by her reasoner
    g.save(str(path))
    return f"Lesson '{name}' verified on {len(pairs)} examples, stored as taught knowledge and as a building block in fork {path.relative_to(ROOT)} (canonical REI unchanged)."


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('cmd', choices=('brain', 'ask', 'teach')); ap.add_argument('args', nargs='*')
    ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--peers', default=None, help='default: the reasoning configuration stored in REI')
    ap.add_argument('--examples', default='[]'); ap.add_argument('--fork', default='rei-taught')
    ap.add_argument('--use-fork', action='store_true', help='ask the taught fork instead of canonical REI'); a = ap.parse_args()
    pulsar.profile('accelerated'); lin = Lineage(str(ROOT / 'lineage' / 'rei'))
    with folds.installed(): run(a, lin)              # REI was taught folds (checkpoint 10); the console switches them on (section 60)


def run(a, lin):
    if a.cmd == 'brain':
        src = FORKS / f'{a.args[0]}.json' if a.args else None
        print(brain(Genesis.load(str(src)), None) if src else brain(lin.current(), lin))
    elif a.cmd == 'ask':
        g = Genesis.load(str(FORKS / f'{a.fork}.json')) if a.use_fork else lin.fork()
        print(ask(g, json.loads(a.args[0]), a.secs, a.peers.split(',') if a.peers else None))
    else: print(teach(a.args[0], json.loads(a.args[1]), json.loads(a.examples), a.fork))


if __name__ == '__main__':
    main()
