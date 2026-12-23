"""How many made-up development tasks have an output deduce cannot read (number, yes/no, one character)? Prints counts only.
Sets that are closed to this session (dev592, dev83) are left out. python -I count_scalar_outputs.py (repository root)"""
import glob
import json


def scalar(t): return not any(isinstance(c['output'], list) or isinstance(c['output'], str) and len(c['output']) != 1 for c in t['cases'])


def lines(p): return [json.loads(x) for x in open(p, encoding='utf-8') if x.strip()]


res = {r['id']: r for r in json.load(open('experiments/LANG-STR/results/strings_dev_on_10s.json', encoding='utf-8'))['rows']}
sets = {'strings_dev': lines('data/cross1/strings_dev.jsonl'), 'ARGCOMP-1': lines('experiments/ARGCOMP-1/tasks/eval.jsonl'), 'CS-1': lines('experiments/CS-1/tasks/eval.jsonl'),
        'SM-0 dev': [t for p in sorted(glob.glob('experiments/SM-0/dev/SM0-*-io.json')) for t in json.load(open(p, encoding='utf-8'))['tasks']]}
for name, ts in sets.items():
    if name == 'strings_dev':                          # declared types decide here (a text of length 1 is still a text)
        s = [t for t in ts if t['types']['out'] in ('Int', 'Bool', 'Char')]
        missed = [t for t in s if not res[t['id']]['hidden_kernel']]
        print(f'{name}: {len(s)} of {len(ts)}; not solved in the LANG-STR run: {len(missed)}')
    else: print(f'{name}: {sum(map(scalar, ts))} of {len(ts)}')
