"""Lifelong memory: abstractions that persist across runs and must keep earning their search priority.

Memory is a set of reusable computational capabilities open to revision, competition and replacement, never a set of
truths. Accumulated abstractions create path dependence (Einstellung); the safeguards below exist so that experiments
can measure when that dependence helps or harms later discovery, instead of assuming either.

Value is multidimensional (an entry is not worthless because it stopped producing novelty):
  exploratory   new distinctions opened by programs that apply the entry (training inputs, native measure)
  enabling      leave-one-out counterfactual: new distinctions with minus without the entry (same seeds, same trials)
  instrumental  leave-one-out on distinctions per work unit (does it make discovery cheaper?)
  transfer      distinctions opened in domains other than the ones it was born in
  coalition     pairs tested together: joint effect and synergy = joint - (single a + single b); value that is
                invisible under single removal. Targeted pairs (most co-used) are matched by random pairs at equal compute.

Retention vs search priority. Entries are never deleted (archival retention). Search priority is what moves:
an entry idle for `dormant_after` imports AND with no positive enabling, instrumental or coalition value becomes
*dormant* (not imported), revivable in a domain where it was never tried (`revival_quota`).

Regimes.
  research   a strictly isolated memory-free control run (fresh state, never imports) runs alongside every episode on the
             same seed and trials. It drives demotion of the import budget and re-derivation. Interpretable comparisons.
  discovery  no separate control run; the portfolio bandit allocates between memory-using and memory-free arms
             dynamically (its random floor is the explicit exploration budget) and demotion uses in-run evidence.
In both, the in-run memory-free arms (blind, learned) never see imported entries, abstractions derived from them
(cosmos.memory_free), or a learned model fitted on programs that used them. Memo caches are pure functions of
base programs, so they cannot leak memory.

Other safeguards: re-derivation (control rediscovers an entry's behaviour from scratch -> re-earned; never rediscovered
after `question_after` attempts -> questioned: must show positive value to be imported; a smaller rediscovered form is
added as a variant), diversity caps (operator family, per-operator share, store), competing selectors (counterfactual /
random / popularity / adjacent / recency / compression), sham memory (random programs of equal count and size).

Native measure: distinct non-trivial partitions of the roots' TRAINING inputs made by novel programs, and per work unit.
Probes and task panels are never read here. Off by default: nothing runs unless a caller imports memory.
"""
from __future__ import annotations
import argparse
import copy
import json
import math
import os
import random
import time
from pathlib import Path
from . import cosmos
from .cosmos import IDENT, digest, dump, infer, execute, size, refs, redundant, partition, new_state, step, wrap

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)
SCHEMA = 'exnihilo-memory-v1'
SELECTORS = ('counterfactual', 'random', 'popularity', 'adjacent', 'recency', 'compression')
DIMENSIONS = ('enabling', 'instrumental')

POLICY = {
    'regime': 'research',     # research: isolated control lineage; discovery: adaptive in-run allocation
    'selector': 'counterfactual',
    'budget': 12,             # max imports per run (adapted by demotion, never above this)
    'min_budget': 2,          # demotion floor: memory stays on probation so evidence keeps flowing
    'untested_quota': 4,      # import slots for entries without a counterfactual test yet
    'revival_quota': 1,       # import slots for dormant entries never tried in this domain
    'family_cap': 2,          # entries per operator family in one import
    'operator_share': 0.5,    # any one base operator in at most this share of the import budget
    'store_family_cap': 6,    # active entries per family in the store
    'max_active': 128,
    'dormant_after': 3,       # consecutive idle imports (no value on any dimension) before dormancy
    'question_after': 3,      # re-derivation attempts without rediscovery before an entry is questioned
    'gate_blind': True,       # blind/learned arms never see memory or its derivatives
    'window': 5,              # demotion evidence window (episodes)
    'cf_entries': 3, 'cf_trials': 200, 'cf_reps': 2,
    'coalitions': True,       # per episode: one targeted pair + one matched random pair
    'consolidate': True,      # add new abstractions from each run to the store
}
# Ablation: the path-dependence risk itself. Popularity ranking, nothing goes dormant, no caps, blind arm sees memory,
# no control lineage, no counterfactual or coalition tests.
UNSAFE = {**POLICY, 'regime': 'none', 'selector': 'popularity', 'untested_quota': 0, 'revival_quota': 0,
          'family_cap': None, 'operator_share': None, 'store_family_cap': None, 'max_active': None,
          'dormant_after': None, 'question_after': None, 'gate_blind': False, 'cf_entries': 0, 'coalitions': False}
# Ablation: memory without consolidation machinery (carry the most recent abstractions; no credit, dormancy, control).
RAW = {**UNSAFE, 'selector': 'recency', 'gate_blind': True}


def policy(base=None, **overrides):
    p = {**(base or POLICY), **overrides}
    if p['selector'] not in SELECTORS: raise ValueError('selector')
    if p['regime'] not in ('research', 'discovery', 'none'): raise ValueError('regime')
    return p


# ---------------------------------------------------------------------------------------------------------------- store

def new_store():
    return {'schema': SCHEMA, 'generation': 0, 'budget': None, 'entries': {}, 'coalitions': {}, 'episodes': [], 'verdicts': []}


def load(path):
    p = Path(path)
    if not p.exists(): return new_store()
    store = json.loads(p.read_text(encoding='utf-8'))
    if store.get('schema') != SCHEMA: raise ValueError('memory schema')
    return store


def save(store, path):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(store, sort_keys=True, separators=(',', ':')), encoding='utf-8'); os.replace(tmp, p)


def operators(p):
    out = set(); stack = [p]
    while stack:
        q = stack.pop()
        if q != IDENT: out.add(q[0]); stack.extend(q[1:])
    return out


def family(p, k):
    return k + ':' + '|'.join(sorted(operators(p)))


def _stat(): return {'n': 0, 'sum': 0.0, 'sumsq': 0.0}


def _push(c, d): c['n'] += 1; c['sum'] += d; c['sumsq'] += d * d


def mean_of(c): return c['sum'] / c['n'] if c['n'] else None


def credit_mean(e, dim='enabling'): return mean_of(e['value'][dim])


def _entry(program, k, outk, gen, prov, meta=None):
    meta = meta or {}
    return {'program': program, 'input_kind': k, 'output_kind': outk, 'family': family(program, k), 'size': size(program),
            'status': 'active', 'born': gen, 'provenance': [prov], 'birth_domains': [prov['domain']] if prov.get('domain') else [],
            'adjacent_possible': meta.get('adjacent_possible', 0), 'compression': meta.get('compression', 0),
            'imports': 0, 'uses': 0, 'idle': 0, 'domains': [],
            'value': {'exploratory': 0, 'transfer': 0, 'enabling': _stat(), 'instrumental': _stat()},
            'dormant': None, 'revived': [], 'rederive': {'attempts': 0, 'found': 0, 'same_form': 0, 'forms': []},
            'questioned': False, 'variant_of': meta.get('variant_of')}


def add(store, program, k, gen, prov, meta=None):
    """Add (or merge into) a content-addressed entry. Returns its id, or None if not a valid base program."""
    try:
        if redundant(program) or any(op.startswith('p_') for op in operators(program)): return None
        outk = infer(program, k, {})
    except ERR: return None
    pid = 'p_' + digest([k, program])[:24]; e = store['entries'].get(pid)
    if e is None: store['entries'][pid] = _entry(program, k, outk, gen, prov, meta)
    else:
        if len(e['provenance']) < 50: e['provenance'].append(prov)   # independent reinvention is evidence too
        if prov.get('domain') and prov['domain'] not in e['birth_domains']: e['birth_domains'].append(prov['domain'])
    return pid


def _coalition_positive(store, pid):
    for c in store['coalitions'].values():
        if pid in c['members'] and c['joint']['n'] and mean_of(c['joint']) > 0 and mean_of(c['synergy']) > 0: return True
    return False


def protected(store, pid):
    """Value beyond immediate novelty keeps an entry's search priority."""
    e = store['entries'][pid]
    return any((credit_mean(e, d) or 0) > 0 for d in DIMENSIONS) or _coalition_positive(store, pid)


# ------------------------------------------------------------------------------------------------------------ selection

def _available(e, kinds):
    return e['input_kind'] in kinds and all(op in cosmos.OPS for op in operators(e['program']))


def _rank(cands, selector, rng):
    if selector == 'random': out = sorted(cands, key=lambda x: x[0]); rng.shuffle(out); return out
    key = {'popularity': lambda x: (-x[1]['uses'], x[0]),
           'adjacent': lambda x: (-x[1]['adjacent_possible'], x[0]),
           'recency': lambda x: (-x[1]['born'], x[0]),
           'compression': lambda x: (-x[1]['compression'], x[0])}[selector]
    return sorted(cands, key=key)


def _score(e):
    """Search priority of a tested entry: enabling value, then instrumental, then transfer."""
    return (credit_mean(e) or 0) + (credit_mean(e, 'instrumental') or 0) / 10 + .1 * min(3, e['value']['transfer'])


def select(store, kinds, domain, rng, pol):
    """Choose which entries a run imports. Returns [(pid, reason)]."""
    budget = store['budget'] if store['budget'] is not None else pol['budget']
    cands = sorted((pid, e) for pid, e in store['entries'].items() if e['status'] == 'active' and _available(e, kinds))
    chosen = []; fam = {}; opc = {}
    opmax = math.ceil(pol['operator_share'] * budget) if pol['operator_share'] else None

    def fits(pid, e, extra=0):
        if any(pid == c for c, _ in chosen) or len(chosen) + extra >= budget: return False
        if pol['family_cap'] and fam.get(e['family'], 0) >= pol['family_cap']: return False
        if opmax and any(opc.get(op, 0) >= opmax for op in operators(e['program'])): return False
        return True

    def take(pid, e, why):
        chosen.append((pid, why)); fam[e['family']] = fam.get(e['family'], 0) + 1
        for op in operators(e['program']): opc[op] = opc.get(op, 0) + 1

    def fill(seq, why, limit):
        for pid, e in seq:
            if len(chosen) >= limit: return
            if fits(pid, e) and len(chosen) < limit: take(pid, e, why)

    revival = []
    if pol['revival_quota']:
        revival = sorted((pid, e) for pid, e in store['entries'].items()
                         if e['status'] == 'dormant' and _available(e, kinds) and domain not in e['domains'])
        rng.shuffle(revival)
    room = budget - min(pol['revival_quota'] or 0, len(revival), max(0, budget - 1))
    if pol['selector'] == 'counterfactual':
        valued = sorted(((pid, e) for pid, e in cands if e['value']['enabling']['n'] and _score(e) > 0),
                        key=lambda x: (-_score(x[1]), -x[1]['value']['enabling']['n'], x[0]))
        untested = sorted(((pid, e) for pid, e in cands if not e['value']['enabling']['n'] and not e['questioned']),
                          key=lambda x: (-x[1]['adjacent_possible'], x[1]['born'], x[0]))
        quota = min(pol['untested_quota'], max(1, room // 3)) if untested else 0
        fill(valued, 'credit', room - quota)
        # Complementary pairs enter together, even when neither member shows value alone.
        for key, c in sorted(store['coalitions'].items(), key=lambda x: (-(mean_of(x[1]['synergy']) or 0), x[0])):
            if not (c['joint']['n'] and mean_of(c['joint']) > 0 and mean_of(c['synergy']) > 0): continue
            members = [(p, store['entries'][p]) for p in c['members'] if p in store['entries']]
            if len(members) != 2 or any(e['status'] != 'active' or not _available(e, kinds) for _, e in members): continue
            new = [(p, e) for p, e in members if not any(p == q for q, _ in chosen)]
            if new and len(chosen) + len(new) <= room - quota and all(fits(p, e, i) for i, (p, e) in enumerate(new)):
                for p, e in new: take(p, e, 'coalition')
        fill(untested, 'untested', room); fill(valued, 'credit', room)
    else:
        fill(_rank(cands, pol['selector'], rng), pol['selector'], room)
    fill(revival, 'revival', budget)
    return chosen


def warm_start(s, store, chosen, pol, sham_seed=None):
    """Copy chosen entries into a fresh state's library, flagged 'memory'. With sham_seed, each entry is replaced by a
    random well-typed program of the same input kind and size (the sham-memory control)."""
    kinds = {w['kind'] for w in s['worlds'].values() if w['depth'] == 0}; imported = []
    rng = random.Random(sham_seed) if sham_seed is not None else None
    for pid, why in chosen:
        e = store['entries'][pid]
        if e['input_kind'] not in kinds: continue
        program = e['program']
        if rng is not None:
            program = sham_program(rng, e['input_kind'], e['size'])
            if program is None: continue
            pid = 'p_' + digest([e['input_kind'], program])[:24]
        try: outk = infer(program, e['input_kind'], {})
        except ERR: continue
        if pid in s['lib']: continue
        s['lib'][pid] = {'program': program, 'input_kind': e['input_kind'], 'output_kind': outk, 'dependencies': [],
                         'world': 'memory', 'born': 0, 'memory': True,
                         'abstraction': {'memory': why, 'sham': rng is not None}}
        imported.append(pid)
    s['memory'] = {'imported': imported, 'sham': rng is not None}
    if not pol['gate_blind']: s['memory_ungated'] = True
    return imported


def sham_program(rng, k, target, attempts=300):
    """A random, non-redundant, well-typed base-operator program of input kind k with `target` nodes (or closest)."""
    best = None
    for _ in range(attempts):
        p = IDENT
        for _ in range(target):
            q = wrap(rng, p, k, {}, [IDENT])
            if q == p or size(q) > target: break
            p = q
        if p != IDENT and not redundant(p):
            if size(p) == target: return p
            if best is None or abs(size(p) - target) < abs(size(best) - target): best = p
    return best


# ------------------------------------------------------------------------------------------------------------- measures

def _uses(s, t):
    w = s['worlds'].get(t['world']); deps = set(refs(t['program']))
    if w:
        for q in w['recipe']: deps |= refs(q)
        if w.get('law'): deps |= refs(w['law'])
    return deps


_CONDS = {}


def base_conditions(s, root):
    """Fixed measurement inputs: a root's training inputs closed under base kind-preserving operators only (no
    programs of the run), so memory and control runs are measured on identical inputs. Training data only."""
    key = digest(s['worlds'][root]['train'])
    if key not in _CONDS:
        if len(_CONDS) > 256: _CONDS.clear()
        _CONDS[key] = cosmos.conditions(s, root)
    return _CONDS[key]


def measure(s, start=0):
    """Native measure: new non-trivial partitions of each root's base conditions (training-derived) opened by novel
    programs, attributed to the library entries those programs used; also split into memory-using vs memory-free-arm
    trials. Failures count as a value (where a function is undefined is a distinction too)."""
    seen = set(); opened = {}; used = {}; work = 0; mem_ids = set(s.get('memory', {}).get('imported', []))
    conds = {r: base_conditions(s, r) for r, w in s['worlds'].items() if w['depth'] == 0}
    split = {'memory': [0, 0], 'free': [0, 0]}  # [distinctions, work]
    for t in s['trials']:
        if t['trial'] <= start: continue
        u = t.get('work', {}).get('units', 0); work += u
        side = 'free' if t.get('arm') in ('blind', 'learned') else 'memory' if t.get('ok') and _uses(s, t) & mem_ids else None
        if side: split[side][1] += u
        if not t.get('novel') or not t.get('ok') or t['world'] not in s['worlds']: continue
        w = s['worlds'][t['world']]
        try:
            e = cosmos.compact(cosmos.compose_world(w, t['program']), s['lib'])
            part = partition(cosmos.outputs(e, conds[w['root']])); deps = _uses(s, t)
        except ERR: continue
        for d in deps: used[d] = used.get(d, 0) + 1
        if len(set(part)) < 2 or (w['root'], part) in seen: continue
        seen.add((w['root'], part))
        if side: split[side][0] += 1
        for d in deps: opened[d] = opened.get(d, 0) + 1
    return {'distinctions': len(seen), 'work': work, 'rate': len(seen) / max(1, work) * 1000, 'opened': opened,
            'used': used, 'split': split}


def _co_used(s, pids):
    """Pairs of imported entries ranked by how many novel programs applied both."""
    counts = {}; ids = set(pids)
    for t in s['trials']:
        if not t.get('novel') or not t.get('ok'): continue
        both = sorted(_uses(s, t) & ids)
        for i, a in enumerate(both):
            for b in both[i + 1:]: counts[(a, b)] = counts.get((a, b), 0) + 1
    return sorted(counts, key=lambda k: (-counts[k], k))


def counterfactual(s0, singles, pairs, pol, mode='portfolio'):
    """Removal replays from the warm-started state, identical seeds in every branch. Imported entries have no
    dependants at trial 0, so removing one removes nothing else. Returns per-entry (enabling, instrumental) deltas,
    per-pair joint deltas and synergies, and the work spent."""
    singles_out = {pid: [] for pid in singles}; pairs_out = {pair: [] for pair in pairs}; work = 0
    for rep in range(pol['cf_reps']):
        seeds = [int(digest([s0['seed'], 'memory-cf', rep, j])[:16], 16) for j in range(pol['cf_trials'])]
        def run(without):
            nonlocal work
            b = copy.deepcopy(s0)
            for pid in without: b['lib'].pop(pid, None)
            b['memory'] = {**b['memory'], 'imported': [p for p in b['memory']['imported'] if p not in without]}
            for sd in seeds: step(b, seed=sd, mode=mode)
            m = measure(b); work += m['work']; return m
        base = run(()); single = {}
        for pid in sorted(set(singles) | {p for pair in pairs for p in pair}):
            m = run((pid,)); single[pid] = (base['distinctions'] - m['distinctions'], base['rate'] - m['rate'])
            if pid in singles_out: singles_out[pid].append(single[pid])
        for pair in pairs:
            m = run(pair); joint = base['distinctions'] - m['distinctions']
            pairs_out[pair].append((joint, joint - single[pair[0]][0] - single[pair[1]][0]))
    return singles_out, pairs_out, work


def rederive(store, control, gen):
    """The isolated memory-free control is a from-scratch search with current primitives. An entry is re-earned on a
    root when some control program has exactly its behaviour on that root's training inputs."""
    roots = {r: w for r, w in control['worlds'].items() if w['depth'] == 0}; sigs = {}
    for t in control['trials']:
        if t.get('ok') and t['world'] in control['worlds']:
            sigs.setdefault(control['worlds'][t['world']]['root'], {}).setdefault(t['signature'], t)
    found = set(); variants = []
    for pid, e in sorted(store['entries'].items()):
        if e['status'] != 'active': continue
        for r, w in sorted(roots.items()):
            if w['kind'] != e['input_kind']: continue
            try: out = [execute(e['program'], x, {}) for x in w['train']]
            except ERR: continue
            if len({dump(x) for x in out}) < 2: continue
            e['rederive']['attempts'] += 1
            t = sigs.get(r, {}).get(digest(out))
            if t is None: continue
            e['rederive']['found'] += 1; found.add(pid)
            try: form = cosmos.compact(cosmos.compose_world(control['worlds'][t['world']], t['program']), control['lib'])
            except ERR: form = None
            if form == e['program']: e['rederive']['same_form'] += 1
            elif form is not None:
                if len(e['rederive']['forms']) < 5 and form not in e['rederive']['forms']: e['rederive']['forms'].append(form)
                if size(form) < e['size']: variants.append((pid, form, e['input_kind']))
    for pid, form, k in variants:
        add(store, form, k, gen, {'gen': gen, 'source': 'rederivation', 'variant_of': pid}, {'variant_of': pid})
    return sorted(found)


# -------------------------------------------------------------------------------------------------------- consolidation

def _dormant(e, gen, reason):
    e['status'] = 'dormant'; e['dormant'] = {'gen': gen, 'reason': reason}


def consolidate(store, s, pol, domain, run_id, control=None, cf=None, coal=None, coal_kind=None):
    """The 'long sleep' after a run: update value on every dimension, admit new abstractions, re-derive from the
    control lineage, move idle valueless entries to dormancy, enforce caps. Nothing is ever deleted."""
    store['generation'] += 1; gen = store['generation']; imported = s.get('memory', {}).get('imported', [])
    m = measure(s); events = []
    for pid, deltas in (cf or {}).items():
        for enabling, instrumental in deltas:
            _push(store['entries'][pid]['value']['enabling'], enabling); _push(store['entries'][pid]['value']['instrumental'], instrumental)
    for pair, rows in (coal or {}).items():
        key = '+'.join(pair)
        c = store['coalitions'].setdefault(key, {'members': list(pair), 'joint': _stat(), 'synergy': _stat(), 'kinds': {}})
        c['kinds'][coal_kind.get(pair, '?')] = c['kinds'].get(coal_kind.get(pair, '?'), 0) + len(rows)
        for joint, syn in rows: _push(c['joint'], joint); _push(c['synergy'], syn)
    for pid in imported:
        e = store['entries'].get(pid)
        if e is None: continue
        e['imports'] += 1; e['uses'] += m['used'].get(pid, 0); opened = m['opened'].get(pid, 0)
        e['value']['exploratory'] += opened
        if opened and domain not in e['birth_domains']: e['value']['transfer'] += opened
        if domain not in e['domains']: e['domains'].append(domain)
        if e['status'] == 'dormant':
            if opened: e['status'] = 'active'; e['idle'] = 0; e['revived'].append(gen); events.append(('revived', pid))
            continue
        e['idle'] = 0 if opened else e['idle'] + 1
        if pol['dormant_after'] and e['idle'] >= pol['dormant_after'] and not protected(store, pid):
            _dormant(e, gen, 'idle on every value dimension'); events.append(('dormant', pid))
    if pol['consolidate']:
        for pid, v in sorted(s['lib'].items()):
            if v.get('memory') or 'abstraction' not in v: continue
            a = v['abstraction']
            add(store, v['program'], v['input_kind'], gen, {'gen': gen, 'run': run_id, 'domain': domain, 'root': v['world'], 'trial': v['born']},
                {'adjacent_possible': a.get('adjacent_possible', 0), 'compression': a.get('compression', 0)})
    if control is not None:
        rederive(store, control, gen)
        if pol['question_after']:
            for e in store['entries'].values():
                e['questioned'] = e['rederive']['attempts'] >= pol['question_after'] and e['rederive']['found'] == 0
    _caps(store, pol, gen, events)
    return m, events


def _caps(store, pol, gen, events):
    def weakest(items):  # lowest search priority first (untested counts as 0), then least exploratory, then oldest
        return sorted(items, key=lambda x: (_score(x[1]), x[1]['value']['exploratory'], x[1]['born'], x[0]))
    if pol['store_family_cap']:
        fams = {}
        for pid, e in store['entries'].items():
            if e['status'] == 'active': fams.setdefault(e['family'], []).append((pid, e))
        for items in fams.values():
            for pid, e in weakest(items)[:max(0, len(items) - pol['store_family_cap'])]:
                _dormant(e, gen, 'diversity cap'); events.append(('dormant', pid))
    if pol['max_active']:
        active = [(pid, e) for pid, e in store['entries'].items() if e['status'] == 'active']
        for pid, e in weakest(active)[:max(0, len(active) - pol['max_active'])]:
            _dormant(e, gen, 'capacity'); events.append(('dormant', pid))


def judge(store, pol, mem, ctrl=None):
    """Adapt the import budget from evidence. research: memory run vs the isolated memory-free control run (native
    measure per work unit). discovery: memory-using vs memory-free-arm trials inside the run (cheaper, confounded by
    arm differences; a production signal, not experimental evidence)."""
    if ctrl is not None: a, b = mem['rate'], ctrl['rate']
    else:
        (dm, wm), (df, wf) = mem['split']['memory'], mem['split']['free']
        if not wm or not wf: return None, None
        a, b = dm / wm, df / wf
    verdict = 'memory' if a > b else 'control' if a < b else 'tie'
    store['verdicts'].append(verdict)
    recent = [v for v in store['verdicts'][-pol['window']:] if v != 'tie']
    budget = store['budget'] if store['budget'] is not None else pol['budget']; change = None
    need = math.ceil(0.6 * pol['window'])
    if len(recent) >= 3 and recent.count('control') >= min(need, len(recent)):
        new = max(pol['min_budget'], budget // 2); change = 'demoted' if new < budget else None; budget = new
    elif len(recent) >= 3 and recent.count('memory') >= min(need, len(recent)):
        new = min(pol['budget'], budget + 2); change = 'restored' if new > budget else None; budget = new
    store['budget'] = budget
    return verdict, change


# --------------------------------------------------------------------------------------------------------------- episode

def run_fresh(seed, cases, trials, mode='portfolio', self_relate=False):
    """A strictly isolated memory-free run: fresh state, nothing imported (the research control lineage)."""
    s = new_state(seed, cases); s['mode'] = mode
    if self_relate: s['self_relate'] = True
    for _ in range(trials): step(s, mode=mode)
    return s


def episode(store, cases, seed, trials, domain, pol=None, mode='portfolio', run_id=None, sham_seed=None, self_relate=False):
    """One lifelong step: select, warm start, run; isolated control (research); counterfactual singles and coalitions;
    consolidate; judge. Every unit of work spent (control and replays included) is the cost of acquiring experience."""
    pol = pol or POLICY; run_id = run_id or f'{domain}:{seed}'
    if store['budget'] is None: store['budget'] = pol['budget']
    t0 = time.perf_counter()
    s = new_state(seed, cases); s['mode'] = mode
    if self_relate: s['self_relate'] = True
    kinds = {w['kind'] for w in s['worlds'].values()}
    rng = random.Random(int(digest([seed, store['generation'], domain, 'memory-select'])[:16], 16))
    chosen = select(store, kinds, domain, rng, pol)
    imported = warm_start(s, store, chosen, pol, sham_seed)
    s0 = copy.deepcopy(s) if pol['cf_entries'] and imported and sham_seed is None else None
    for _ in range(trials): step(s, mode=mode)
    main_seconds = time.perf_counter() - t0
    control = ctrl = None; ctrl_seconds = 0.0
    if pol['regime'] == 'research':
        t1 = time.perf_counter(); control = run_fresh(seed, cases, trials, mode, self_relate)
        ctrl = measure(control); ctrl_seconds = time.perf_counter() - t1
    cf = coal = None; coal_kind = {}; cf_work = 0; t2 = time.perf_counter()
    if s0 is not None:
        known = [p for p in imported if p in store['entries']]
        singles = sorted(known, key=lambda p: (store['entries'][p]['value']['enabling']['n'], p))[:pol['cf_entries']]
        pairs = []
        if pol['coalitions'] and len(known) >= 4:
            co = _co_used(s, known)
            if co: pairs.append(co[0]); coal_kind[co[0]] = 'targeted'
            pool = [tuple(sorted(rng.sample(known, 2))) for _ in range(20)]
            rand = next((p for p in pool if p not in pairs), None)
            if rand: pairs.append(rand); coal_kind[rand] = 'random'
        cf, coal, cf_work = counterfactual(s0, singles, pairs, pol, mode)
    cf_seconds = time.perf_counter() - t2
    mem, events = consolidate(store, s, pol, domain, run_id, control, cf, coal, coal_kind)
    verdict = change = None
    if pol['regime'] in ('research', 'discovery') and imported: verdict, change = judge(store, pol, mem, ctrl)
    rep = {'gen': store['generation'], 'run': run_id, 'domain': domain, 'seed': seed, 'trials': trials,
           'imported': imported, 'reasons': dict(chosen) if sham_seed is None else {}, 'sham': sham_seed is not None,
           'memory': {k: mem[k] for k in ('distinctions', 'work', 'rate', 'split')},
           'control': {k: ctrl[k] for k in ('distinctions', 'work', 'rate')} if ctrl else None,
           'verdict': verdict, 'budget_change': change, 'budget': store['budget'],
           'counterfactual': cf, 'coalitions': {'+'.join(k): {'kind': coal_kind[k], 'rows': v} for k, v in (coal or {}).items()},
           'events': events,
           'cost': {'work': mem['work'] + (ctrl['work'] if ctrl else 0) + cf_work, 'main_work': mem['work'],
                    'control_work': ctrl['work'] if ctrl else 0, 'cf_work': cf_work,
                    'seconds': main_seconds + ctrl_seconds + cf_seconds, 'main_seconds': main_seconds,
                    'control_seconds': ctrl_seconds, 'cf_seconds': cf_seconds},
           'store': summary(store)}
    store['episodes'].append({k: rep[k] for k in ('gen', 'run', 'domain', 'seed', 'trials', 'imported', 'memory', 'control', 'verdict', 'budget_change', 'budget', 'cost')})
    return s, rep


def summary(store):
    es = list(store['entries'].values()); fams = {}
    for e in es:
        if e['status'] == 'active': fams[e['family']] = fams.get(e['family'], 0) + 1
    syn = {}
    for c in store['coalitions'].values():
        for kind, n in c['kinds'].items():
            if c['synergy']['n']: syn.setdefault(kind, []).append(mean_of(c['synergy']))
    return {'generation': store['generation'], 'budget': store['budget'], 'entries': len(es),
            'active': sum(e['status'] == 'active' for e in es), 'dormant': sum(e['status'] == 'dormant' for e in es),
            'tested': sum(bool(e['value']['enabling']['n']) for e in es),
            'positive_enabling': sum((credit_mean(e) or 0) > 0 for e in es),
            'positive_instrumental': sum((credit_mean(e, 'instrumental') or 0) > 0 for e in es),
            'transferred': sum(e['value']['transfer'] > 0 for e in es),
            'questioned': sum(e['questioned'] for e in es), 'rederived': sum(e['rederive']['found'] > 0 for e in es),
            'coalitions_tested': len(store['coalitions']),
            'mean_synergy': {k: sum(v) / len(v) for k, v in sorted(syn.items())},
            'families': len(fams), 'largest_family_share': max(fams.values()) / max(1, sum(fams.values())) if fams else 0}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Inspect a lifelong memory store.')
    ap.add_argument('store'); ap.add_argument('cmd', choices=('status', 'entries', 'episodes', 'coalitions'))
    a = ap.parse_args(argv); store = load(a.store)
    if a.cmd == 'status': out = summary(store)
    elif a.cmd == 'episodes': out = store['episodes']
    elif a.cmd == 'coalitions': out = store['coalitions']
    else:
        out = [{'id': pid, 'status': e['status'], 'program': e['program'], 'enabling': credit_mean(e),
                'instrumental': credit_mean(e, 'instrumental'), 'tests': e['value']['enabling']['n'],
                'exploratory': e['value']['exploratory'], 'transfer': e['value']['transfer'], 'imports': e['imports'],
                'domains': e['domains'], 'questioned': e['questioned'], 'rederived': e['rederive']['found'], 'dormant': e['dormant']}
               for pid, e in sorted(store['entries'].items(), key=lambda x: (x[1]['status'], -_score(x[1]), x[0]))]
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
