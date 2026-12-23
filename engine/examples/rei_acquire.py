"""An acquisition session of REI on transferred Cosmos discoveries (design: docs/INVENTION_ENGINE.md section 46).

REI receives Cosmos's laws (recorded as TRANSFERRED: source, sha256, the 400 training laws of 43.1's split), acquires
program transformations with its taught mechanisms (anti-unification on the 400; its own search over the pg_ operators
on a 16-law sample, re-scored on all 400), registers what it finds as ACQUIRED entries naming the mechanism, and
commits one checkpoint. The held-out laws and unfamiliar programs are scored afterwards, outside REI's state.
Usage: python examples/rei_acquire.py OUT [--secs 120] [--lineage lineage/rei]
"""
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import antiunify, programs, pulsar, traces  # noqa: E402
from exnihilo.cosmos import execute, size  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage, Mind  # noqa: E402
import transform_acquire as TA  # noqa: E402


def coverage(T, train):
    c = 0
    for l, r in train:
        try: c += execute(T, programs.quote(l), {}) == programs.quote(r)
        except Exception: pass
    return c


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=120.0)
    ap.add_argument('--lineage', default=str(ROOT / 'lineage' / 'rei')); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    pulsar.profile('accelerated'); lin = Lineage(a.lineage); parent = lin.head_name(); g = lin.current(); m = Mind(g)
    if not any('first-class programs' in x['mechanism'] for x in m.r['architecture']): sys.exit('REI has not been taught first-class programs')
    raw = TA.LAWS.read_bytes(); laws = json.loads(raw)['certified']
    rng = random.Random(431); idx = list(range(len(laws))); rng.shuffle(idx)
    train = [laws[i] for i in idx[:400]]; held = [laws[i] for i in idx[400:2400]]
    session = f"a{sum(1 for h in lin.history() if h['event'] == 'acquisition-session') + 1}"; lawset = f'lawset-ob2-{session}'
    m.add_entry(lawset, 'law-set', {'source': TA.LAWS.relative_to(ROOT).as_posix(), 'sha256': hashlib.sha256(raw).hexdigest(), 'laws': train,
                                    'note': 'the 400 training laws of 43.1 (seed 431); held-out laws are not given to REI'},
                'transferred', 'development', {'from': 'Cosmos (OB2 law mining)', 'session': session})
    actions = []
    t0 = time.process_time(); pats = antiunify.learn(train); au_cpu = time.process_time() - t0
    actions.append({'mechanism': 'anti-unification', 'cpu': round(au_cpu, 4), 'patterns': len(pats)})
    sample = random.Random(1001).sample(train, 16)
    with programs.installed():
        task = {'cases': [{'input': programs.quote(l), 'output': programs.quote(r)} for l, r in sample]}
        t1 = time.process_time(); p, e = traces.search(g, task, seconds=a.secs); s_cpu = time.process_time() - t1
    with _ctx(g.state['substrate']), programs.installed():
        kept = [e.trace['masks'][k]['program'] for k in e.trace['masks']] + ([p] if p is not None else [])
        scored = sorted(((coverage(T, train), T) for T in kept), key=lambda t: -t[0])
    transforms = [(c, T) for c, T in scored if c >= 20]
    actions.append({'mechanism': 'search over pg_ operators with progressive evaluation', 'cpu': round(s_cpu, 1), 'candidates': e.generated, 'transformations': len(transforms)})
    n = sum(1 for k in m.r['vocabulary'] if k.startswith('tf'))
    for lhs, rhs, cnt in pats:
        n += 1; m.add_entry(f'tf{n}', 'program-transformation', {'mechanism': 'anti-unification', 'pattern': [lhs, rhs], 'training_coverage': cnt},
                            'acquired', 'development', {'session': session, 'from_entry': lawset}, {'cpu_acquire': round(au_cpu, 4)})
    for c, T in transforms:
        n += 1; m.add_entry(f'tf{n}', 'program-transformation', {'mechanism': 'search', 'program': T, 'training_coverage': c},
                            'acquired', 'development', {'session': session, 'from_entry': lawset}, {'cpu_acquire': round(s_cpu, 1)})
    m.spend('acquisition', au_cpu + s_cpu)
    m.experience('development', f'cosmos:ob2-laws:{session}', [], outcome={'transformations': len(pats) + len(transforms)},
                 objective='find general program transformations that explain the transferred laws', actions=actions)
    name = lin.commit(g, 'acquisition-session', {'session': session, 'acquired': len(pats) + len(transforms), 'transferred': lawset}, parent=parent)
    voc = Mind(lin.current()).r['vocabulary']
    mine = {k: v for k, v in voc.items() if v['kind'] == 'program-transformation' and v['origin'].get('session') == session}
    pats_r = [v['payload']['pattern'] for v in mine.values() if v['payload']['mechanism'] == 'anti-unification']
    progs_r = [v['payload']['program'] for v in mine.values() if v['payload']['mechanism'] == 'search']
    ops = sorted({op for l, _ in laws for op in TA.chain(l)}); urng = random.Random(432)
    unfamiliar = [TA.unchain([urng.choice(ops) for _ in range(urng.randint(3, 6))]) for _ in range(500)]
    vprobes = TA.probe_lists(433, 16); fprobes = TA.probe_lists(434, 32); res = {}
    with _ctx(g.state['substrate']), programs.installed():
        arms = (('REI-ANTIUNIFY', TA.patterns_arm(pats_r, vprobes)), ('REI-SEARCH', TA.acquired(progs_r, vprobes)),
                ('REI-BOTH', TA.patterns_arm(pats_r, vprobes, then=TA.acquired(progs_r, vprobes))))
        for arm, f in arms:
            cost = {'validation_cpu': 0.0}; simpl = exact = fired = agree = 0
            for l, r in held:
                q = f(l, cost)
                if q is not None and size(q) < size(l): simpl += 1; exact += q == r
            for u in unfamiliar:
                q = f(u, cost)
                if q is not None and size(q) < size(u): fired += 1; agree += TA.agrees(q, u, fprobes, 16)
            res[arm] = {'held_out_simplified': simpl, 'exact': exact, 'of_held_out': len(held), 'unfamiliar_fired': fired,
                        'unfamiliar_confirmed': agree, 'validation_cpu': round(cost['validation_cpu'], 2)}
    summ = {'session': session, 'from_checkpoint': parent, 'to_checkpoint': name, 'actions': actions,
            'entries': {k: {'mechanism': v['payload']['mechanism'], 'coverage': v['payload']['training_coverage']} for k, v in mine.items()},
            'evaluation_outside_REI': res, 'stamp': pulsar.stamp(431, {'search_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
