"""MAC/FAC-style two-stage retrieval over semantic memory (docs/SEMANTIC_COGNITION.md section 4.2). Default off.
After Forbus, Gentner and Law, "MAC/FAC: A model of similarity-based retrieval" (Cognitive Science 1995).

MAC ("many are called"): a cheap, non-structural filter. Every remembered executable (and each of its one-step
variants, as semantic_memory.variants builds them) gets a content vector when it is first seen: relational features of
its input/output behaviour on a fixed battery of inputs, computed once and cached (a storage-time cost, reported
separately). The task gets the same vector from its visible examples. MAC scores by the cosine of the two vectors, keeps
the best and everything within `mac_margin` of it (Forbus et al.: 10 %), at least `k_min` and at most `k_max` items.

FAC ("few are chosen"): structural evaluation of the shortlist only. In MAC/FAC this is SME's structural alignment; here
it is execution-grounded: each shortlisted variant is run on the task's visible inputs and scored by
semantic_memory.similarity (exact output 1; otherwise length and positional agreement). The output has the same form
as semantic_memory.activate, so semantic_memory.search consumes it unchanged, with its execution count charged.

Reproduced faithfully: the two stages, a cheap vector dot product before an expensive structural evaluation, and the
within-10 % selection rule. Adapted: the content vectors are relational behaviour features, not functor counts of a
predicate-calculus description; FAC is execution, not SME. Original: variant-level shortlisting (a memory composed with
a unary operator is a retrieval candidate of its own) and a battery-encoded memory, so MAC never executes at task time.
"""
import math
import random
from collections import Counter

from . import cosmos
from . import semantic_memory as SM
from .cosmos import dump, size

BATTERY_SEED = 9101


def battery(n=12, seed=BATTERY_SEED):
    """Generic probe inputs for encoding memories: integer lists, lengths 0..8, values 0..19 (fixed seed)."""
    rng = random.Random(seed); xs = [[], [3], [5, 5]]
    while len(xs) < n: xs.append([rng.randint(0, 19) for _ in range(rng.randint(2, 8))])
    return xs


def _is_sub(y, x):
    it = iter(x); return all(v in it for v in y)


def features(pairs):
    """Relational behaviour features averaged over (input, output) pairs; lists of numbers as inputs."""
    acc = Counter(); n = 0
    for x, y in pairs:
        if not isinstance(x, list): continue
        n += 1; f = {}
        if isinstance(y, bool): f['out:bool'] = 1; f['bool:true'] = int(y)
        elif isinstance(y, (int, float)):
            f['out:number'] = 1
            f['num:in_x'] = int(y in x); f['num:eq_len'] = int(y == len(x)); f['num:zero'] = int(y == 0)
            nums = [v for v in x if isinstance(v, (int, float))]
            if nums:
                f['num:eq_sum'] = int(y == sum(nums)); f['num:eq_max'] = int(y == max(nums)); f['num:eq_min'] = int(y == min(nums))
                f['num:eq_head'] = int(y == x[0]); f['num:eq_last'] = int(y == x[-1]); f['num:ge_max'] = int(y >= max(nums))
                f['num:le_len'] = int(0 <= y <= len(x))
        elif isinstance(y, list):
            f['out:list'] = 1; lx, ly = len(x), len(y)
            f['len:eq'] = int(ly == lx); f['len:lt'] = int(ly < lx); f['len:gt'] = int(ly > lx); f['len:0'] = int(ly == 0)
            f['len:1'] = int(ly == 1); f['len:minus1'] = int(ly == lx - 1); f['len:plus1'] = int(ly == lx + 1)
            f['len:double'] = int(lx > 0 and ly == 2 * lx); f['len:half'] = int(lx > 1 and ly in (lx // 2, (lx + 1) // 2))
            try:
                cx, cy = Counter(map(dump, x)), Counter(map(dump, y))
                f['el:multisubset'] = int(all(cy[k] <= cx[k] for k in cy)); f['el:subset'] = int(set(cy) <= set(cx))
                f['el:perm'] = int(cx == cy); f['el:new'] = int(bool(set(cy) - set(cx))); f['el:all_new'] = int(ly > 0 and not (set(cy) & set(cx)))
                if all(isinstance(v, (int, float)) for v in y) and ly > 1:
                    f['ord:sorted'] = int(all(a <= b for a, b in zip(y, y[1:]))); f['ord:desc'] = int(all(a >= b for a, b in zip(y, y[1:])))
                f['ord:unique'] = int(len(set(cy)) == ly)
                f['ord:prefix'] = int(y == x[:ly]); f['ord:suffix'] = int(ly <= lx and y == x[lx - ly:]); f['ord:subseq'] = int(_is_sub(y, x))
                f['ord:reverse'] = int(y == x[::-1]); f['ord:x_prefix'] = int(y[:lx] == x and ly >= lx); f['ord:x_subseq'] = int(_is_sub(x, y))
                f['pos:head'] = int(bool(x) and bool(y) and y[0] == x[0]); f['pos:last'] = int(bool(x) and bool(y) and y[-1] == x[-1])
                f['pos:agree'] = sum(a == b for a, b in zip(x, y)) / max(lx, ly, 1)
                if ly == lx and lx and all(isinstance(v, (int, float)) for v in x + y):
                    d = [b - a for a, b in zip(x, y)]
                    f['ar:ge'] = int(all(v >= 0 for v in d)); f['ar:le'] = int(all(v <= 0 for v in d)); f['ar:offset'] = int(len(set(d)) == 1)
            except TypeError: pass
        else: f['out:other'] = 1
        acc.update(f)
    return {k: v / n for k, v in acc.items()} if n else {}


def cosine(a, b):
    num = sum(v * b.get(k, 0.0) for k, v in a.items())
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


_CACHE = {}   # (memory id, variant) -> content vector; memory ids are content-addressed, so the cache is sound


def encode(g, max_entries=256):
    """Content vectors for every memory variant not yet encoded. Returns the number of executions spent (storage-time
    cost; charged once per memory over the organism's life, reported separately from task budgets)."""
    xs = battery(); spent = 0
    for k, p in SM.memories(g)[:max_entries]:
        for q, how in SM.variants(p):
            if (k, how) in _CACHE: continue
            pairs = []
            for x in xs:
                ok, out = SM._run(q, x); spent += 1
                if ok and not (isinstance(out, dict) and out.get('__undefined__')): pairs.append((x, out))
            _CACHE[(k, how)] = (q, features(pairs) if len(pairs) >= 3 else {})
    return spent


def activate(g, task, limit=8, k_min=8, k_max=24, mac_margin=0.10, max_entries=256, fac=True, shortlist=None):
    """Two-stage retrieval. Returns semantic_memory.activate's format (list of dicts with 'executions' charged).
    fac=False: MAC alone (top `limit` by cosine, no execution at task time). shortlist: replace MAC by a given list of
    (memory id, variant) keys (the random-shortlist control)."""
    cases = task['cases'][:8]; tv = features([(c['input'], c['output']) for c in cases]); mems = dict(SM.memories(g)[:max_entries])
    keys = [kh for kh in _CACHE if kh[0] in mems]
    if shortlist is None:
        scored = sorted(((cosine(tv, _CACHE[kh][1]), kh) for kh in keys), key=lambda t: (-t[0], size(_CACHE[t[1]][0]), t[1]))
        best = scored[0][0] if scored else 0.0
        short = [kh for s, kh in scored if s >= best * (1 - mac_margin)][:k_max]
        if len(short) < k_min: short = [kh for _, kh in scored[:k_min]]
        mac = {kh: s for s, kh in scored}
    else: short, mac = list(shortlist), {}
    if not fac:
        out = []; seen = set()
        for kh in short:
            if kh[0] in seen: continue
            seen.add(kh[0]); out.append({'id': kh[0], 'program': mems[kh[0]], 'best': _CACHE[kh][0], 'how': kh[1], 'similarity': None, 'score': round(mac.get(kh, 0.0), 4)})
            if len(out) >= limit: break
        for d in out: d['executions'] = 0
        return out
    best_by_mem, execs = {}, 0
    for kh in short:
        q = _CACHE[kh][0]; sc = 0.0
        for c in cases:
            ok, o = SM._run(q, c['input']); execs += 1
            if not ok: sc = -1; break
            sc += SM.similarity(o, c['output'])
        if sc < 0: continue
        sc /= len(cases); k = kh[0]
        if k not in best_by_mem or sc > best_by_mem[k]['score']:
            best_by_mem[k] = {'id': k, 'program': mems[k], 'best': q, 'how': kh[1], 'similarity': round(sc, 4), 'score': round(sc, 4), 'mac': round(mac.get(kh, 0.0), 4)}
    out = sorted(best_by_mem.values(), key=lambda d: (-d['score'], size(d['program']), d['id']))[:limit]
    for d in out: d['executions'] = execs
    return out


def random_shortlist(g, rng, k=24, max_entries=256):
    mems = dict(SM.memories(g)[:max_entries]); keys = sorted(kh for kh in _CACHE if kh[0] in mems)
    return rng.sample(keys, min(k, len(keys)))
