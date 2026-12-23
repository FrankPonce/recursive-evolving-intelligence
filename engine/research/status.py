"""Evidence registry -> docs/STATUS.md (Astra's audit: one machine-readable source of truth for status tables).

research/hypotheses.json is the registry. Every entry gets the structured fields below (free-text 'status' is kept as
'note'). Run after any result changes:   python research/status.py
  pillar         I Genesis, II Cosmos, III representation, IV loop, V grounding, M method (baselines, measurement)
  dev            open | planned | supported | mixed | not-supported | refuted
  confirmatory   none | pending | confirmed | failed     (only sealed, preregistered, one-shot tests set this)
  contribution   reproduced | integration | original (only 'original' supports novelty claims)
  effect         short quantitative summary;  limitations  list of strings;  evidence  where to look
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
DEFAULTS = {  # one-time structuring of entries written before the schema existed (2026-12-01)
    'E1': ('II', 'supported', 'confirmed', 'portfolio > random/random6 on deep tasks at equal TRIALS', ['vs random only; plain enumeration wins at equal wall-clock (BC1)', 'panel written by the same agent']),
    'E2': ('II', 'supported', 'confirmed', 'Heaps-law growth of distinctions', []),
    'E5': ('II', 'supported', 'confirmed', 'representation drives real-data discovery (PowerCons)', ['one dataset']),
    'L1': ('I', 'supported', 'none', 'memory > none in 3 portfolio pilots', ['dev effects shrink; pilots disagree in size']),
    'L2': ('I', 'supported', 'none', 'remembered > matched non-remembered libraries +0.75 [0.36, 1.16]', []),
    'S1': ('I', 'not-supported', 'none', 'random scaffolding does not help', []),
    'C1': ('M', 'refuted', 'none', 'per-entry counterfactual credit reliability ~0', []),
    'C2': ('M', 'open', 'none', '', []),
    'LA1': ('I', 'open', 'none', 'convex-leaning retention curve', []),
    'H18': ('III', 'not-supported', 'none', 'invented two-hole templates 0', []),
    'H19': ('III', 'planned', 'none', '', []),
    'H18b': ('III', 'planned', 'none', '', []),
    'BC1': ('M', 'refuted', 'none', 'plain enumeration 7/7 vs portfolio 1.6 at 60 s', []),
    'BC2': ('I', 'open', 'none', '', []),
    'SI1': ('I', 'planned', 'none', '', []),
    'LE1': ('I', 'not-supported', 'none', '1/12 shortcut, near-copy', []),
    'LF1': ('III', 'mixed', 'none', 'list_functions coverage 6 -> 32 -> 43 with designed substrate', ['progress of our design, not learning']),
    'HO1': ('III', 'mixed', 'none', '30 -> 43 with map/filter; per-element/conditional 0', []),
    'CT1': ('I', 'planned', 'none', '', []),
    'H28': ('I', 'not-supported', 'failed', 'sealed: floor effect; list_functions: every seed worse than empty', ['v2 (capacity to improve) not run']),
    'HD1': ('II', 'not-supported', 'none', 'enumeration wins, lead grows with n; no archive option value', ['random-circuit objectives favour enumeration']),
    'CA1': ('III', 'mixed', 'none', 'access control removes the harm (priced +3 on list_functions); no gain on HD1', []),
    'CA2': ('I', 'supported', 'pending', '+11.2 [8.8, 13.5] per 40 related tasks, 6/6 seeds', ['generated families built to favour reuse', 'acquisition outside per-task budget']),
    'DC1': ('I', 'supported', 'none', '+3..+15 training tasks over 2 rounds, 5/5 seeds', ['DreamCoder mechanism, not new']),
    'DL1': ('IV', 'not-supported', 'none', '0 solves via library-derived laws, 5 seeds', ['only inverse laws tested']),
}
PILLARS = {'I': 'Genesis: developmental intelligence', 'II': 'Cosmos: open-ended invention', 'III': 'Endogenous representation',
           'IV': 'Co-development loop', 'V': 'Real-world grounding', 'M': 'Method and baselines'}


def normalise(H):
    for h in H:
        d = DEFAULTS.get(h['id'])
        if 'dev' not in h and d:
            if 'status' in h: h['note'] = h.pop('status')
            h['pillar'], h['dev'], h['confirmatory'], h['effect'], h['limitations'] = d
        h.setdefault('pillar', 'M'); h.setdefault('dev', 'open'); h.setdefault('confirmatory', 'none')
        h.setdefault('effect', ''); h.setdefault('limitations', [])
    return H


def render(H):
    lines = ['# Status (generated from research/hypotheses.json by research/status.py; do not edit by hand)', '',
             'dev = development evidence; confirmatory = sealed, preregistered, one-shot tests only.', '']
    for p, name in PILLARS.items():
        rows = [h for h in H if h['pillar'] == p]
        if not rows: continue
        lines += [f'## {p}. {name}', '', '| id | claim | dev | confirmatory | contribution | effect | limitations |', '|---|---|---|---|---|---|---|']
        for h in rows:
            lines.append(f"| {h['id']} | {h['claim'][:110]} | {h['dev']} | {h['confirmatory']} | {h.get('contribution', '')} | {h['effect']} | {'; '.join(h['limitations'])} |")
        lines.append('')
    return '\n'.join(lines)


if __name__ == '__main__':
    path = HERE / 'hypotheses.json'; H = normalise(json.loads(path.read_text(encoding='utf-8')))
    path.write_text(json.dumps(H, indent=1), encoding='utf-8')
    (ROOT / 'docs' / 'STATUS.md').write_text(render(H) + '\n', encoding='utf-8')
    print(f'{len(H)} entries -> docs/STATUS.md')
