"""P3 VERIFIER: a learned verifier over MULTIHYP's candidate set (owner priority: cut REI's wrong answers).

When several programs fit the visible cases, pick the one that generalizes (LEVER-style ranking: score each candidate
from the task, the program and its EXECUTION on inputs REI generates), and optionally abstain on low confidence.
Default OFF; `installed()` (or the single-shot extra 'VERIFIER') switches it on. Preregistration and frozen rule:
experiments/VERIFIER/PREREG.md.

Built on rei/multihyp.py, not beside it: MULTIHYP produces the hypotheses (incumbent = REI's first fit, alternatives from
REI's other components, CONST-1's constraint stage and constant re-solves, all inside the solve's allowance) and
groups them by behaviour on visible + probe inputs. The verifier replaces MULTIHYP's selection:
    p(h) = model(features(task, h, all hypotheses))
    chosen = argmax p; the incumbent is kept unless p(best) >= p(incumbent) + MARGIN
    abstain (no program) if the model enables it and p(chosen) < TAU
MARGIN and TAU are fixed on generated tuning data and stored in the model file (never tuned on benchmark material).

Features (FEATURE_VERSION; visible cases and REI's own probe inputs only, never held-out outputs): program size and
depth (expanded) and their rank within the set; constants (count, arbitrary ones, magnitude, constants copied from the
visible outputs); route one-hot and incumbent flag; conditional / modular / higher-order / library operator counts; on
probe inputs: error rate, output-kind agreement with the visible outputs, length-relation consistency, preservation
of the task's sound relational signature (rei/relate.py), output magnitude blow-up; agreement: strategies producing
the same behaviour, behaviour-group share, per-probe agreement with the other hypotheses, number of groups.

Runtime is standard library only (REI has no dependencies): the model is a small MLP (or logistic regression) stored as
JSON and evaluated in plain Python (about 2,000 multiply-adds per hypothesis). Training is offline
(experiments/VERIFIER/train.py, numpy or PyTorch). Work: probe executions go through the hypotheses' runners, which use
the metered kernel under work mode, inside MULTIHYP's lower alternatives limit; the model's arithmetic is not a work
counter (recorded in STATS['model_evals']).
"""
from __future__ import annotations

import contextlib
import json
import math
from pathlib import Path

from rei import engine as _engine  # noqa: F401  (engine/ on sys.path)
from exnihilo.cosmos import dump  # noqa: E402

FEATURE_VERSION = 'verifier-feat-v1'
MODEL_PATH = Path(__file__).resolve().parent / 'verifier_model.json'
ROUTES = ('deduce', 'bidir', 'macfac-v1', 'conceptgraph-v1', 'decompose-v1', 'mh-const', 'const1', 'compose1')
COND_OPS = frozenset({'d_gt', 'd_ifn', 'd_ifl', 'equal'})
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
STATS = {'solves': 0, 'selections': 0, 'replaced': 0, 'abstained': 0, 'model_evals': 0, 'no_model': 0}
CAPTURE = None             # a list: every selection appends its hypotheses (data generation only)
_MODEL = [None, None]      # (path, model)


# ---- features --------------------------------------------------------------------------------------------------------
def _kind(v):
    if isinstance(v, bool):
        return 'bool'
    if isinstance(v, int):
        return 'int'
    if isinstance(v, list):
        return 'list'
    return 'other'


def _walk(p):
    if isinstance(p, list) and p and isinstance(p[0], str):
        yield p[0]
        for c in p[1:]:
            yield from _walk(c)


def _len_rel(x, y):
    if not (isinstance(x, list) and isinstance(y, list)):
        return None
    return '=' if len(y) == len(x) else '<' if len(y) < len(x) else '>'


def _nums(v):
    if isinstance(v, bool):
        return []
    if isinstance(v, int):
        return [v]
    if isinstance(v, list):
        return [u for e in v for u in _nums(e)]
    return []


def _parse(b):
    if b == 'err':
        return None, True
    try:
        return json.loads(b), False
    except ValueError:
        return None, True


def feature_names():
    names = ['bias_task_nvis', 'in_list', 'in_int', 'out_list', 'out_int', 'out_other',
             'log_size', 'size_minus_min', 'size_rank', 'is_min_size', 'log_depth',
             'n_const', 'n_arbitrary', 'log_max_const', 'const_in_vis_out', 'frac_round_const',
             'incumbent'] + [f'route_{r}' for r in ROUTES] + ['route_other',
             'n_cond_ops', 'n_mod', 'n_higher', 'n_library', 'n_ops',
             'probe_err', 'probe_kind_match', 'len_rel_consistent', 'len_rel_defined', 'sig_preserved', 'sig_empty',
             'blowup', 'agree', 'group_share', 'in_largest_group', 'probe_agreement', 'n_groups_frac', 'n_hyps',
             'n_probes_frac']
    return names


def features(task, hs, n_vis):
    """One feature vector per hypothesis. hs: dicts with 'program', 'via', 'incumbent', 'beh' (dumped outputs on the
    visible inputs then the probe inputs, 'err' for errors) and 'agree'. Visible cases and probes only."""
    from rei import multihyp as MH, relate
    from rei.const1 import sizes
    cases = task['cases']
    xs = [c['input'] for c in cases]; ys = [c['output'] for c in cases]
    nprobe = len(hs[0]['beh']) - n_vis if hs else 0
    probes_x = MH.probes(cases)[:nprobe]
    in_k = _kind(xs[0]); out_ks = {_kind(y) for y in ys}; out_k = out_ks.pop() if len(out_ks) == 1 else 'other'
    rels = {_len_rel(x, y) for x, y in zip(xs, ys)}
    vis_rel = rels.pop() if len(rels) == 1 and None not in rels else None
    sig = frozenset(r for r in relate.signature(xs, ys) if r in relate.SOUND)
    vis_out_nums = set(_nums(ys))
    scale = max([abs(v) for v in _nums(xs) + _nums(ys) + _nums(probes_x)] + [1])
    szs = [sizes(h['program']) for h in hs]
    exp = [s['expanded_nodes'] for s in szs]
    mn = min(exp); order = sorted(set(exp))
    groups = {}
    for h in hs:
        groups.setdefault(h['beh'], []).append(h)
    largest = max(len(g) for g in groups.values())
    out = []
    for h, s, e in zip(hs, szs, exp):
        cs = s['constants']
        arb = sum(1 for v in cs if abs(v) >= 10 and v % 5)
        rnd = sum(1 for v in cs if v % 5 == 0 or abs(v) < 10)
        ops = list(_walk(h['program']))
        f = [n_vis / 8.0, in_k == 'list', in_k == 'int', out_k == 'list', out_k == 'int', out_k == 'other',
             math.log1p(e), min(e - mn, 20) / 20.0, order.index(e) / max(1, len(order) - 1), e == mn,
             math.log1p(s['expanded_depth']),
             min(len(cs), 6) / 6.0, min(arb, 4) / 4.0, math.log1p(max([abs(v) for v in cs] + [0])) / 7.0,
             any(v in vis_out_nums and abs(v) >= 2 for v in cs), (rnd / len(cs)) if cs else 1.0,
             bool(h['incumbent'])]
        via = str(h['via'] or '')
        via = via.split(':')[-1]
        f += [via == r for r in ROUTES] + [via not in ROUTES]
        f += [min(sum(o in COND_OPS for o in ops), 6) / 6.0, min(sum(o == 'd_mod' for o in ops), 4) / 4.0,
              min(sum(o[:2] in ('h_', 'e_') for o in ops), 4) / 4.0, min(sum(o.startswith('d_l') for o in ops), 4) / 4.0,
              math.log1p(len(ops)) / 4.0]
        pb = h['beh'][n_vis:]
        outs = [_parse(b) for b in pb]
        errs = sum(1 for _, er in outs if er)
        ok = [(x, o) for x, (o, er) in zip(probes_x, outs) if not er]
        kind_m = sum(1 for _, o in ok if _kind(o) == out_k)
        if vis_rel is not None and ok:
            lr = sum(1 for x, o in ok if _len_rel(x, o) == vis_rel) / len(ok); lr_def = 1.0
        else:
            lr, lr_def = 1.0, 0.0
        if sig and ok:
            sp = 0
            for x, o in ok:
                try:
                    sp += sig <= relate.case_relations(x, o)
                except ERR:
                    pass
            sp /= len(ok)
        else:
            sp = 1.0
        blow = sum(1 for _, o in ok if any(abs(v) > 10 * scale for v in _nums(o)))
        agree_probe = 0.0
        if nprobe and len(hs) > 1:
            for j in range(n_vis, n_vis + nprobe):
                agree_probe += sum(1 for g in hs if g is not h and g['beh'][j] == h['beh'][j]) / (len(hs) - 1)
            agree_probe /= nprobe
        f += [errs / nprobe if nprobe else 0.0, kind_m / len(ok) if ok else 0.0, lr, lr_def, sp, not sig,
              blow / len(ok) if ok else 0.0, min(h.get('agree', 1), 4) / 4.0, len(groups[h['beh']]) / len(hs),
              len(groups[h['beh']]) == largest, agree_probe, len(groups) / len(hs), min(len(hs), 8) / 8.0,
              nprobe / 16.0]
        out.append([float(v) for v in f])
    return out


# ---- model (plain Python) --------------------------------------------------------------------------------------------
def load(path=None):
    path = str(path or MODEL_PATH)
    if _MODEL[0] == path:
        return _MODEL[1]
    p = Path(path)
    m = json.loads(p.read_text(encoding='utf-8')) if p.exists() else None
    if m is not None and m.get('feature_version') != FEATURE_VERSION:
        raise ValueError(f"verifier model {path} was trained on {m.get('feature_version')}, runtime is {FEATURE_VERSION}")
    _MODEL[0], _MODEL[1] = path, m
    return m


def predict(model, x):
    """P(generalizes) for one feature vector: standardize, dense layers with ReLU, sigmoid output."""
    STATS['model_evals'] += 1
    v = [(a - mu) / sd for a, mu, sd in zip(x, model['mean'], model['std'])]
    layers = model['layers']
    for i, L in enumerate(layers):
        v = [b + sum(w * a for w, a in zip(row, v)) for row, b in zip(L['W'], L['b'])]
        if i < len(layers) - 1:
            v = [a if a > 0 else 0.0 for a in v]
    z = max(-60.0, min(60.0, v[0]))
    return round(1.0 / (1.0 + math.exp(-z)), 9)      # rounded: the same decision on every platform's float sums


def explain(model, x, ablate_features=(), ablate_units=()):
    """OBSERVATORY-1 P2: the verifier's computation for one feature vector, layer by layer (plain Python, the same
    arithmetic as predict()). Returns {features (raw), normalized, layers: [{pre, post}], logit, p}. Offline ablations:
    `ablate_features` (feature indices) are set to their training mean (normalized 0); `ablate_units` ((layer, unit)
    pairs) are zeroed after the activation. With no ablation, p equals predict(model, x)."""
    v = [(a - mu) / sd for a, mu, sd in zip(x, model['mean'], model['std'])]
    for i in ablate_features:
        v[i] = 0.0
    out = {'features': [round(a, 6) for a in x], 'normalized': [round(a, 6) for a in v], 'layers': []}
    layers = model['layers']
    for li, L in enumerate(layers):
        pre = [b + sum(w * a for w, a in zip(row, v)) for row, b in zip(L['W'], L['b'])]
        post = [a if a > 0 else 0.0 for a in pre] if li < len(layers) - 1 else pre
        for (al, au) in ablate_units:
            if al == li and li < len(layers) - 1:
                post[au] = 0.0
        out['layers'].append({'pre': [round(a, 6) for a in pre], 'post': [round(a, 6) for a in post]})
        v = post
    z = max(-60.0, min(60.0, v[0]))
    out['logit'] = round(v[0], 9)
    out['p'] = round(1.0 / (1.0 + math.exp(-z)), 9)
    return out


# ---- selection (replaces multihyp.select while installed) ------------------------------------------------------------
def _behaviours(task, hs):
    from rei import multihyp as MH
    xs = [c['input'] for c in task['cases']] + MH.probes(task['cases'])
    groups = {}
    for h in hs:
        beh = []
        for x in xs:
            try:
                beh.append(dump(h['run'](x)))
            except Exception:  # noqa: BLE001  (an undefined output is a behaviour too)
                beh.append('err')
        h['beh'] = tuple(beh)
        groups.setdefault(h['beh'], []).append(h)
    for h in hs:
        h['agree'] = len({g['via'] for g in groups[h['beh']]})
    return xs, groups


def select(rei, task, incumbent, alts, model_path=None):
    """(chosen hypothesis, record), the interface of multihyp.select. record['abstain'] True: return no program."""
    from rei import multihyp as MH
    hs = [{'program': incumbent['program'], 'via': incumbent['via'], 'run': incumbent['run'], 'incumbent': True}]
    seen = {dump(incumbent['program'])}
    for p, via, run in alts:
        if dump(p) in seen or len(hs) >= MH.MAX_HYP:
            continue
        seen.add(dump(p)); hs.append({'program': p, 'via': via, 'run': run, 'incumbent': False})
    xs, groups = _behaviours(task, hs)
    n_vis = len(task['cases'])
    feats = features(task, hs, n_vis)
    model = load(model_path)
    STATS['selections'] += 1
    inc = hs[0]
    if model is None:                                       # no model: MULTIHYP's own score (recorded)
        STATS['no_model'] += 1
        for h in hs:
            h['p'] = None; h['score'] = MH.score(h, h['agree'])
        best = min(hs, key=lambda h: (h['score'], not h['incumbent'], MH.size_of(h['program']), dump(h['program'])))
        chosen = best if best['score'] < inc['score'] else inc
        abstain = False
    else:
        for h, f in zip(hs, feats):
            h['p'] = predict(model, f)
        best = max(hs, key=lambda h: (h['p'], h['incumbent'], -MH.size_of(h['program']), dump(h['program'])))
        chosen = best if best['p'] >= inc['p'] + model.get('margin', 0.0) and best is not inc else inc
        abstain = bool(model.get('abstain')) and chosen['p'] < model.get('tau', 0.0)
        if abstain and model.get('abstain_scope', 'all') == 'contested':
            # v2 (PREREG2): abstain only when another fitting hypothesis behaves differently on REI's probes, i.e. REI
            # knows she has competing explanations; never on an unchallenged single explanation (RESULT1)
            abstain = len(groups[chosen['beh']]) < len(hs)
    if CAPTURE is not None:
        CAPTURE.append({'hyps': hs, 'features': feats, 'n_vis': n_vis, 'feature_version': FEATURE_VERSION})
    npro = len(xs) - n_vis
    dis = (sum(len({h['beh'][j] for h in hs}) > 1 for j in range(n_vis, len(xs))) / npro) if npro else 0.0
    rec = {'hypotheses': [{'via': h['via'], 'size': MH.size_of(h['program']), 'agree': h['agree'], 'p': h['p'],
                           'incumbent': h['incumbent'], 'program': dump(h['program'])} for h in hs],
           'groups': len(groups), 'disagreement': round(dis, 3), 'replaced': chosen is not inc and not abstain,
           'chosen_via': chosen['via'], 'abstain': abstain, 'verifier': model.get('version') if model else None}
    STATS['replaced'] += rec['replaced']; STATS['abstained'] += abstain
    return chosen, rec


@contextlib.contextmanager
def installed(model_path=None, alt_share=None):
    """MULTIHYP on, with the verifier's selection in place of its Occam score."""
    from rei import multihyp as MH
    real = MH.select
    MH.select = lambda rei, task, inc, alts: select(rei, task, inc, alts, model_path)
    try:
        with MH.installed(S=True, alt_share=alt_share):
            yield
    finally:
        MH.select = real


class plugin:
    """cross1 plugin (NAME=rei.verifier:plugin): MULTIHYP + verifier; stats() = selections, replaced, abstained."""

    def __init__(self, model_path=None, alt_share=None):
        self._cm = installed(model_path, alt_share)

    def __enter__(self):
        for k in STATS:
            STATS[k] = 0
        return self._cm.__enter__()

    def __exit__(self, *exc):
        return self._cm.__exit__(*exc)

    def stats(self):
        return dict(STATS)
