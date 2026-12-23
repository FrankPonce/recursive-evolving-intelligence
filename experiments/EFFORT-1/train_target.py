"""EFFORT-1 test predictor (TEST-PLAN.md): P(budget-up pays | visible-case task features), trained on META-1 Stage A's
generated tasks only (default at 10.5-13 s vs default at 10 s, same run; label V > 0 with the estimate's lambda).

    python -I experiments/EFFORT-1/train_target.py OUT_MODEL.json
"""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    spec = importlib.util.spec_from_file_location('effort1_estimate', HERE / 'estimate.py')
    E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
    vc = E.visible_cases()
    R10 = E.rows(E.GEN / 'work_10'); X, y = [], []
    for B in E.BUDGETS[1:]:
        for (arm, tid), ra in E.rows(E.GEN / f'work_{B:g}').items():
            if arm != E.D or (E.D, tid) not in R10 or tid not in vc:
                continue
            rb = R10[(E.D, tid)]
            v = (E.A.hv(ra) - E.A.hv(rb)) - (E.A.wrong(ra) - E.A.wrong(rb)) - E.LAMBDA * ((ra.get('units') or 0) - (rb.get('units') or 0))
            X.append([float(f) for f in E.A.task_features({'cases': vc[tid]})]); y.append(v > 0)
    m = E.A.fit_logistic(X, y)
    flagged = sum(1 for x in X if E.A.apply(m, x) >= 0.5)
    body = {'kind': 'budget-target', 'model': m, 'threshold': 0.5, 'features': 'meta1.task_features (12, visible cases)',
            'n_train': len(X), 'positives': sum(y), 'flagged_on_train': flagged,
            'trained_on': 'META-1 Stage A generated tasks (rei-build m1a meta1-a, tasks sha256 033b381c), budget-up samples, label V > 0, lambda 1.65e-13'}
    body['version'] = 'effort1-target-' + hashlib.sha256(json.dumps(m, sort_keys=True).encode()).hexdigest()[:12]
    Path(sys.argv[1]).write_text(json.dumps(body, sort_keys=True), encoding='utf-8')
    print(json.dumps({k: body[k] for k in ('version', 'n_train', 'positives', 'flagged_on_train')}))


if __name__ == '__main__':
    main()
