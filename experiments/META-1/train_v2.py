"""META-1 v2 policy model (PREREG2.md): P(MH2 replaces the incumbent | decision-time features), trained on Stage A's
generated TRAIN split (every budget, applicable samples), the same features and fitter as Stage B (analyze.py).

    python -I experiments/META-1/train_v2.py STAGE_A_RESULTS TASKS.jsonl OUT_MODEL.json
Writes the model (kind 'v2', tau 0.05, pool cap 1.0 s) and prints held-out statistics (generated held-out split).
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TAU, CAP = 0.05, 1.0


def _analyze():
    spec = importlib.util.spec_from_file_location('meta1_analyze', HERE / 'analyze.py')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def main():
    A = _analyze()
    root, tpath, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    tasks = {}
    for l in open(tpath, encoding='utf-8'):
        if l.strip():
            t = json.loads(l); tasks[t['id']] = t
    S, _ = A.collect(root, tasks)
    samples = [s for s in S['mh2'] if s['applicable'] and (s['with'].get('mh') or {}).get('candidates')]
    lab = lambda s: bool((s['with'].get('mh') or {}).get('replaced'))
    tr = [s for s in samples if s['split'] == 'train']; ho = [s for s in samples if s['split'] == 'heldout']
    m = A.fit_logistic([s['features'] for s in tr], [lab(s) for s in tr])
    body = {'kind': 'v2', 'decision': 'mh2', 'replace': m, 'tau': TAU, 'pool_cap': CAP, 'n_train': len(tr),
            'trained_on': {'stage_a': str(root).replace('\\', '/'), 'tasks_sha256': hashlib.sha256(tpath.read_bytes()).hexdigest(),
                           'label': 'mh.replaced (default rows), applicable, train split, every budget'}}
    body['version'] = 'meta1-mh2-v2-' + hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:12]

    def stats(ss):
        run = [s for s in ss if A.apply(m, s['features']) >= TAU]
        rep = [s for s in ss if lab(s)]
        cor = [s for s in ss if s['dhv'] > 0 or (s['dhv'] == 0 and s['dwrong'] < 0)]
        return {'samples': len(ss), 'mh2 run': len(run), 'skip rate': round(1 - len(run) / max(1, len(ss)), 3),
                'replacements': len(rep), 'replacements kept (MH2 run)': sum(1 for s in rep if A.apply(m, s['features']) >= TAU),
                'MH2 corrections': len(cor), 'corrections kept': sum(1 for s in cor if A.apply(m, s['features']) >= TAU),
                'saved work share of MH2 work': round(sum(max(0, s['dunits']) for s in ss if A.apply(m, s['features']) < TAU)
                                                      / max(1, sum(max(0, s['dunits']) for s in ss)), 3)}
    body['stats'] = {'train': stats(tr), 'heldout': stats(ho)}
    out.write_text(json.dumps(body, sort_keys=True), encoding='utf-8')
    print(json.dumps({'version': body['version'], **body['stats']}, indent=1))


if __name__ == '__main__':
    main()
