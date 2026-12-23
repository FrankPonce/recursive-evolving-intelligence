"""Iso-compute acquisition procedures with anytime scoring (ISO language v1; docs/roadmap.md item P0, ISO-1).

Why: in procedure-search pilot 1 (engine/docs section 49.1) every optimiser beat REI's fixed procedure only by searching
less, because the genome could set its own search budget (`search k secs`) and fitness priced CPU. Here the budget is
taken out of the genome:

* A search step is ``["search", k, share]``: it may enumerate ``share * N`` candidates, where N is the total budget the
  *evaluator* sets. Shares come from a fixed grid, and the worst-case sum of shares over any execution path must be at
  most 1, so no procedure can obtain more compute than another. Unused budget is simply unused: fitness never prices
  compute, so spending less cannot raise a score.
* Fitness is the anytime AUC: the mean validation coverage over a log-spaced grid of budgets N (performance profile of
  the procedure as a contract algorithm). A procedure wins only by being better per unit of search, at every scale.

Everything else (antiunify, residual, reset, keep, rescore, if/repeat over the four observables) keeps the engine's
semantics: an ISO procedure is translated into an engine procedure (engine/exnihilo/procedures.py) for each N and run
by the engine's trusted interpreter with a CPU budget large enough never to bind (binding is reported, never hidden).
"""
from . import engine  # noqa: F401  (puts engine/ on sys.path)

from exnihilo import procedures  # noqa: E402

RATE = 12000                       # engine convention: `search k secs` enumerates secs * RATE candidates (section 49)
SHARES = (0.05, 0.1, 0.17, 0.25, 0.33, 0.5, 0.67, 0.83, 1.0)
KS = (4, 8, 16, 32, 64)
CPU_CEILING = 7200.0               # never meant to bind; runs report 'bound' if it does
WORK_STEPS = ('antiunify', 'search', 'residual', 'rescore', 'keep', 'reset')


def _max_share(steps):
    """Worst-case total search share over any execution path (if: max of branches; repeat: n times its body)."""
    total = 0.0
    for s in steps:
        op = s[0]
        if op == 'search': total += s[2]
        elif op == 'if': total += max(_max_share(s[2]), _max_share(s[3]))
        elif op == 'repeat': total += s[1] * _max_share(s[2])
    return total


def _check(steps, depth=0):
    if not isinstance(steps, list) or not steps: raise ValueError('a step list is non-empty')
    for s in steps:
        if not isinstance(s, list) or not s: raise ValueError(f'bad step {s!r}')
        op = s[0]
        if op == 'search':
            if not (len(s) == 3 and s[1] in KS and s[2] in SHARES):
                raise ValueError(f'search takes k in {KS} and a share in {SHARES} (no seconds, no candidate counts): {s!r}')
        elif op == 'if':
            if len(s) != 4: raise ValueError('if takes a condition and two step lists')
            _check(s[2], depth + 1); _check(s[3], depth + 1)
        elif op == 'repeat':
            if len(s) != 3: raise ValueError('repeat takes n and a step list')
            _check(s[2], depth + 1)
        elif op not in WORK_STEPS:
            raise ValueError(f'unknown step {s!r}')


def validate(proc):
    """ISO v1 grammar, plus the engine's own limits (length, nesting, primitive count, condition grid) and share <= 1."""
    _check(proc)
    if _max_share(proc) > 1.0 + 1e-9: raise ValueError(f'worst-case search share {_max_share(proc):.2f} exceeds 1')
    procedures.validate(to_engine(proc, 12000))          # engine limits; any budget gives the same structure
    return proc


def to_engine(proc, budget):
    """Translate for total budget `budget` (candidates): search k share -> search k (share * budget / RATE) seconds-equivalent."""
    def tr(steps):
        out = []
        for s in steps:
            op = s[0]
            if op == 'search': out.append(['search', s[1], round(s[2] * budget / RATE, 6)])
            elif op == 'if': out.append(['if', list(s[1]), tr(s[2]), tr(s[3])])
            elif op == 'repeat': out.append(['repeat', s[1], tr(s[2])])
            else: out.append(list(s))
        return out
    return tr(proc)


def run(proc, g, train, budget, seed=0):
    """One run at total budget `budget` candidates. Returns the engine's result dict plus 'budget' and 'work'."""
    validate(proc)
    r = procedures.run(to_engine(proc, budget), g, train, CPU_CEILING, seed, cand_rate=RATE, finalize=True, reserve=0.0)
    r['budget'] = budget; r['work'] = r['searched']
    return r


def auc(coverages):
    """Anytime AUC over a log-spaced budget grid: the mean coverage (equal weight per budget on the log scale)."""
    if not coverages: raise ValueError('no checkpoints')
    return sum(coverages) / len(coverages)


def anytime(proc, g, train, budgets, seed, score):
    """Run `proc` once per budget (each a separate contract run) and score each candidate set with `score(candidates)`,
    which returns a coverage in [0, 1]. Returns per-budget rows and the AUC."""
    rows = []
    for b in budgets:
        r = run(proc, g, train, b, seed)
        rows.append({'budget': b, 'coverage': score(r['candidates']), 'work': r['work'], 'cpu': r['cpu'],
                     'candidates': len(r['candidates']), 'bound': r['bound'], 'cands': r['candidates']})
    return {'rows': rows, 'auc': round(auc([x['coverage'] for x in rows]), 6)}
