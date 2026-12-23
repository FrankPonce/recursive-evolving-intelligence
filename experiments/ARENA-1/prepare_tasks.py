"""Turn an outside benchmark's own files into the arena's visible.jsonl and hidden.jsonl. Prints counts only.

    python3 -I prepare_tasks.py crossbeam REPO OUT_DIR
    python3 -I prepare_tasks.py lambdabeam REPO OUT_DIR
Names, descriptions and reference programs are dropped: no system and no log receives them. The outside Python file with
LambdaBeam's tasks is parsed as text (ast), never executed. Task order is the benchmark's own file order.
"""
import ast
import json
import sys
from pathlib import Path


def crossbeam(repo):
    vis, hid = [], []
    for s, f in (('sygus', 'sygus/sygus_benchmarks.json'), ('new', 'new/new_benchmarks.json')):
        for i, t in enumerate(json.loads((repo / 'crossbeam/data' / f).read_text(encoding='utf-8'))):
            tid = f'cb-{s}-{i:03d}'
            for rows, ex in ((vis, t['trainExamples']), (hid, t['testExamples'])):
                rows.append({'id': tid, 'set': s, 'inputs': [e['inputs'] for e in ex], 'outputs': [e['output'] for e in ex]})
    return vis, hid


def lambdabeam(repo):
    d = repo / 'lambdabeam/data/deepcoder'
    tree = ast.parse((d / 'deepcoder_tasks.py').read_text(encoding='utf-8'))
    lists = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
    renamed = ast.literal_eval(lists['RENAMING_MAP'])
    held = {h['name']: h for h in json.loads((d / 'held_out_test_cases.json').read_text(encoding='utf-8'))}
    vis, hid = [], []
    for s, var in (('handwritten', 'HANDWRITTEN_TASKS'), ('synthetic', 'SYNTHETIC_TASKS')):
        for i, call in enumerate(lists[var].elts):
            kw = {k.arg: ast.literal_eval(k.value) for k in call.keywords if k.arg in ('name', 'inputs_dict', 'outputs')}
            h = held.get(kw['name']) or held[renamed[kw['name']]]
            for rows, ins, outs in ((vis, kw['inputs_dict'], kw['outputs']), (hid, h['held_out_inputs_dict'], h['held_out_outputs'])):
                rows.append({'id': f'lb-{s}-{i:03d}', 'set': s, 'outputs': outs,
                             'inputs': [[v[j] for v in ins.values()] for j in range(len(outs))]})
    return vis, hid


if __name__ == '__main__':
    which, repo, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    vis, hid = {'crossbeam': crossbeam, 'lambdabeam': lambdabeam}[which](repo)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (('visible', vis), ('hidden', hid)):
        with open(out / f'{name}.jsonl', 'x', encoding='utf-8', newline='\n') as f:
            f.writelines(json.dumps(r) + '\n' for r in rows)
    sets = {s: sum(r['set'] == s for r in vis) for s in dict.fromkeys(r['set'] for r in vis)}
    print(json.dumps({'benchmark': which, 'tasks': len(vis), 'sets': sets}))
