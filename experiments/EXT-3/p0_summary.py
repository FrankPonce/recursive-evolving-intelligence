"""PRIORITY 0 combined screen: summary and the per-mode integration rule (results of verda_p0_screen.sh).

Single-shot (v7 10 s, single shot, fresh state): per material and combined, hidden-valid and wrong fits for NEW, NEW+ALL
and NEW+ALL+M2r+W2 (= the integrated single-shot profile, Rei(mode='single-shot')). Rule (integrate what wins, revert if
worse): the profile stays the single-shot default if its combined hidden-valid >= NEW+ALL's and its wrong fits <= NEW+ALL's
+ 2; otherwise the best arm by (hidden-valid, then fewer wrong fits) is named as the replacement.
Lifelong: cascade FIXED trajectories under REI_LEGACY_DEFAULTS=1 / the lifelong default / REI_PROFILE=single-shot, 4 dev
rotations; per configuration the exam hidden-valid total read from the cascade's streams. The lifelong default stays
unless the single-shot profile's exam total is higher (then the single-shot mechanisms are measured safe for lifelong).

    python -I experiments/EXT-3/p0_summary.py results/p0
"""
import json
import sys
from pathlib import Path

SS_ARMS = ('NEW+ALL', 'NEW+ALL+M2r+W2', 'NEW+ALL+M2r+W2+COND+M', 'NEW+ALL+M2r+W2+COVER+M')


def single_shot(root):
    out, tot = {}, {a: {'hidden_valid': 0, 'wrong_fit': 0, 'tasks': 0} for a in SS_ARMS}
    for d in sorted(root.glob('ss_*')):
        f = d / 'summary.json'
        if not f.exists():
            continue
        arms = json.load(open(f, encoding='utf-8'))['arms']
        out[d.name] = {a: {k: arms[a][k] for k in ('tasks', 'hidden_valid', 'wrong_fit', 'compiled_disagree', 'errors')}
                       for a in arms}
        for a in SS_ARMS:
            if a in arms:
                for k in ('hidden_valid', 'wrong_fit', 'tasks'):
                    tot[a][k] += arms[a][k]
    out['combined'] = tot
    ref, prof, cm, vm = (tot[a] for a in SS_ARMS)
    better = lambda x, y: x['hidden_valid'] > y['hidden_valid'] and x['wrong_fit'] <= y['wrong_fit']  # noqa: E731
    verdict = {'profile': ('keep the integrated single-shot profile' if prof['hidden_valid'] >= ref['hidden_valid']
                           and prof['wrong_fit'] <= ref['wrong_fit'] + 2 else 'revert the single-shot default to NEW+ALL')}
    # an extra joins only if, WITH MULTIHYP, it adds solves without adding wrong fits over the profile
    cands = [(name, t) for name, t in (('COND+MULTIHYP', cm), ('COVER+MULTIHYP', vm)) if better(t, prof)]
    if cands:
        name, t = max(cands, key=lambda c: (c[1]['hidden_valid'], -c[1]['wrong_fit']))
        verdict['extras'] = f"adopt {name} into the single-shot profile ({t['hidden_valid']} hidden-valid, {t['wrong_fit']} wrong fits vs the profile's {prof['hidden_valid']} / {prof['wrong_fit']})"
    else:
        verdict['extras'] = 'keep COND, COVER and MULTIHYP off (none adds solves without adding wrong fits over the profile)'
    verdict['wrong_fits'] = {a: tot[a]['wrong_fit'] for a in SS_ARMS}
    return out, verdict


def exam_total(cdir):
    """Exams as LANG-2b Stage B counts them (stage_b_gate.exams): solve records whose phase is not 'learn', from the
    cascade's FIXED__<stream>.jsonl files; hidden-valid, wrong fits and controls."""
    n = solved = wrong = control = 0
    for f in Path(cdir).glob('FIXED__*.jsonl'):
        for line in open(f, encoding='utf-8'):
            r = json.loads(line)
            if r.get('kind') != 'solve' or r.get('phase') == 'learn':
                continue
            n += 1; ok = bool(r.get('hidden_ok')); solved += ok
            wrong += bool(r.get('fit')) and not ok; control += ok and r.get('level') == 'control'
    return {'exams': n, 'hidden_valid': solved, 'wrong_fits': wrong, 'controls_hidden_valid': control}


def main(argv=None):
    root = Path((argv or sys.argv[1:])[0])
    ss, verdict = single_shot(root)
    life = {name: exam_total(root / f'lifelong_{name}') for name in ('legacy', 'lifelong', 'singleshot')
            if (root / f'lifelong_{name}').exists()}
    lv = None
    if {'lifelong', 'singleshot'} <= set(life):
        lv = ('single-shot mechanisms are safe and better in trajectories: consider them for lifelong'
              if life['singleshot']['hidden_valid'] > life['lifelong']['hidden_valid'] else
              'keep the lifelong default (DECOMPOSE + STORE-1); single-shot mechanisms stay single-shot only')
    rep = {'single_shot': ss, 'single_shot_verdict': verdict, 'lifelong': life, 'lifelong_verdict': lv}
    (root / 'P0_SUMMARY.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
