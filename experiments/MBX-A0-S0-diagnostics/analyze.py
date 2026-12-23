"""Analysis of MBX-A0 / MBX-S0 diagnostic records (run.py outputs). Hidden validity is the primary outcome.

    py -3.12 -I analyze.py OUT > OUT/analysis.md

Refinements after Astra's review of 7c16e43 (analysis only; the executed interventions are unchanged):
  - sampling weights computed separately for the trunk-visible-solved and trunk-visible-unsolved strata of each cell;
  - binding opportunities reported with and without exact-fit recall (activation bypassed); headline counts exclude it;
  - ACT's own fourth memory enters the feature-sufficiency ranking with intervention delta 0, and overriding ACT is
    scored (beneficial / harmful / neutral overrides), so a ranker pays for wrong overrides;
  - trajectory-aware evaluation splits: hold out a whole stream (trajectory) when there are two or more, else a family;
  - S0: overlap of tasks recovered by alternative schedules with tasks recovered by FIXED at 4x the allowance;
  - changed work, changed program, observed participation and changed hidden validity are reported separately.
"""
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf-8')] if Path(p).exists() else []


def hid(b):
    return bool(b and b.get('hidden_ok'))


def table(head, rows):
    print('| ' + ' | '.join(head) + ' |')
    print('|' + '---|' * len(head))
    for r in rows:
        print('| ' + ' | '.join(str(x) for x in r) + ' |')
    print()


def weights(out, prof, recs):
    """Population weight per selected task: (captured in its (family, cell, trunk-solved?) stratum / capture rate) /
    selected in that stratum."""
    sample = json.loads((out / 'sample.json').read_text())[prof]
    rates = json.loads((out / 'trunk_config.json').read_text())['rates']
    w = {}
    for t in sample['tasks']:
        c = sample['cells'][f"{t['family']}|{t['cell']}"]
        solved = bool(t.get('trunk') and t['trunk'].get('program'))
        cap = (c['captured'] - c['unsolved_captured']) if solved else c['unsolved_captured']
        sel = (c['selected'] - c['unsolved_selected']) if solved else c['unsolved_selected']
        w[t['key']] = (cap / rates.get(t['phase'], 1.0)) / max(sel, 1)
    return w


# ---- A0 ------------------------------------------------------------------------------------------------------------
def a0(out):
    allr = load(out / 'a0.jsonl')
    rs = [r for r in allr if 'error' not in r]
    w = weights(out, 'a0', rs)
    print(f'## A0: activation headroom ({len(rs)} records, {len(allr) - len(rs)} errors)\n')
    ver = sum(r['verified'] for r in rs)
    contam = sum(b.get('contaminated', False) for r in rs for b in r.get('branches', []))
    bind_all = [r for r in rs if r['verified'] and r.get('binding')]

    def recall_bypassed(r):
        act = next(b for b in r['branches'] if b['kind'] == 'ACT')
        return bool(r['inspect'].get('exact')) or act.get('via') == 'recall'
    bind = [r for r in bind_all if not recall_bypassed(r)]
    print(f'- verified captures: {ver}/{len(rs)}; contaminated branches: {contam}')
    print(f'- binding (shortlist > 4): {len(bind_all)}; of these, exact-fit recall bypasses activation in '
          f'{len(bind_all) - len(bind)}; **binding opportunities analysed: {len(bind)}**\n')
    per, tax = [], Counter()
    for r in bind:
        B = defaultdict(list)
        for b in r['branches']:
            B[b['kind']].append(b)
        act, none = B['ACT'][0], B['NONE'][0]
        a, n = hid(act), hid(none)
        size4 = B['ACT'] + B['RANDOM'] + B['SLOT4'] + B['PAIR'] + B['OUTSIDE']
        d = [hid(b) - a for b in B['SLOT4']]
        cls = None
        if not a:
            if any(hid(b) for b in B['SLOT4']) or any(hid(b) for b in B['RANDOM'] if len(set(b['ids']) - set(act['ids'])) == 1):
                cls = 'ranking'
            elif any(hid(b) for b in B['OUTSIDE']):
                cls = 'retrieval'
            elif any(hid(b) for b in B['PAIR'] + B['RANDOM']):
                cls = 'combination'
            elif any(hid(b) for b in B['ACTx4']):
                cls = 'search reach'
            else:
                cls = 'unknown (analyst: acquisition / abstraction / representation / composition / generalization)'
            tax[cls] += 1
        per.append({'r': r, 'act': a, 'none': n, 'best4': any(hid(b) for b in size4), 'd': d,
                    'slot_any': any(x > 0 for x in d), 'slot_all_harm': a and bool(d) and all(x < 0 for x in d),
                    'interference': n and not a, 'cls': cls, 'wt': w.get(r['key'], 1.0), 'B': B})
    if not per:
        print('no binding records\n'); return
    S = lambda f: sum(bool(f(p)) for p in per)  # noqa: E731
    W = lambda f: sum(p['wt'] * bool(f(p)) for p in per)  # noqa: E731
    rows = [['ACT solves (hidden)', lambda p: p['act']], ['NONE solves', lambda p: p['none']],
            ['headroom vs ACT (some tested 4-set solves, ACT does not)', lambda p: p['best4'] and not p['act']],
            ['headroom vs NONE', lambda p: p['best4'] and not p['none']],
            ["SLOT-4 headroom (a replacement of ACT's fourth solves, ACT does not)", lambda p: p['slot_any'] and not p['act']],
            ["tasks where every SLOT-4 replacement loses ACT's solve", lambda p: p['slot_all_harm']],
            ['interference (NONE solves, ACT does not)', lambda p: p['interference']]]
    table(['quantity (binding, recall excluded)', 'count', 'stratum-weighted estimate'],
          [[name, S(f), f'{W(f):.1f}'] for name, f in rows])
    mechanism(per)
    print('**Failure taxonomy (ACT-unsolved binding tasks)**\n')
    table(['class', 'tasks'], tax.most_common())
    for key, label in (('family', 'family'), ('cell', 'cell'), ('stream', 'stream')):
        g = defaultdict(lambda: [0, 0, 0, 0])
        for p in per:
            k = p['r']['meta'][key]
            g[k][0] += 1; g[k][1] += p['act']; g[k][2] += p['slot_any'] and not p['act']; g[k][3] += p['best4'] and not p['act']
        print(f'**Per {label}**\n')
        table([label, 'binding tasks', 'ACT solves', 'SLOT-4 headroom', 'headroom vs ACT'], [[k] + v for k, v in sorted(g.items())])
    feature_sufficiency(per)
    fam = defaultdict(int)
    for p in per:
        fam[p['r']['meta']['family']] += p['slot_any'] and not p['act']
    tot = S(lambda p: p['slot_any'] and not p['act'])
    print('**Against the development hypotheses (proposal §5.5; frozen only in a PREREG)**\n')
    print(f'- net SLOT-4 headroom >= 8: {tot} -> {"yes" if tot >= 8 else "no"}')
    print(f'- headroom vs ACT >= 12: {S(lambda p: p["best4"] and not p["act"])}')
    if tot:
        print(f'- SLOT-4 headroom in >= 4 families: {sum(v > 0 for v in fam.values())}; largest family share {max(fam.values()) / tot:.0%}')
    else:
        print('- no SLOT-4 headroom in any family')
    print()


def mechanism(per):
    """Changed work, changed program, observed participation and changed hidden validity, kept apart."""
    n = work = prog = part = hidc = ben = harm = 0
    used_rank, vis, n_kind, via, exh = Counter(), Counter(), Counter(), Counter(), 0
    for p in per:
        B = p['B']; act = B['ACT'][0]
        via[str(act['via'])] += 1
        exh += bool((act['solve'] or {}).get('exhausted'))
        for k, bs in B.items():
            for b in bs:
                n_kind[k] += 1; vis[k] += b['program'] is not None
                if b['program'] is not None:
                    mem = set((b.get('knowledge') or {}).get('memories') or [])
                    for mid, rk in zip(b['ids'], b['ranks']):
                        if 'd_m' + mid[:10] in mem:
                            used_rank['anchor (rank 0-2)' if rk is not None and rk < 3 else ('rank 3' if rk == 3 else 'rank >= 4')] += 1
        for b in B['SLOT4']:
            n += 1
            work += (b['solve'] or {}).get('units') != (act['solve'] or {}).get('units')
            prog += b['program'] != act['program']
            tm = set(((b.get('knowledge') or {}).get('transitive') or {}).get('memories') or [])
            part += ('d_m' + b['ids'][-1][:10]) in tm
            dh = hid(b) - hid(act)
            hidc += dh != 0; ben += dh > 0; harm += dh < 0
    print('**What the fourth-slot interventions changed (SLOT-4, against ACT)**\n')
    table(['level', 'replacements'], [['changed work spent', f'{work}/{n}'], ['changed the found program (visible)', f'{prog}/{n}'],
                                      ["replacement memory participated in the program (direct or transitive)", f'{part}/{n}'],
                                      ['changed hidden validity', f'{hidc}/{n} (beneficial {ben}, harmful {harm})']])
    print(f'- ACT route: {dict(via)}; ACT exhausted its allowance on {exh}/{len(per)}')
    print('- visible-fit rate by branch kind: ' + ', '.join(f'{k} {vis[k]}/{n_kind[k]}' for k in sorted(n_kind)))
    print(f'- activated memories called directly by accepted programs, by rank: {dict(used_rank)}\n')


def feature_sufficiency(per):
    """Within-task ranking over ACT's own fourth memory (delta 0) and every SLOT-4 replacement (delta = hidden change).
    Ridge regression on the MBX feature vectors, trained on held-out-trajectory data (whole streams held out when there
    are two or more, else families). Scored: beneficial-replacement recall@1, pairwise accuracy (beneficial vs other),
    and the outcomes of the ranker's top choice whenever it overrides ACT (beneficial / harmful / neutral)."""
    try:
        import numpy as np
    except ImportError:
        print('(numpy unavailable: feature sufficiency skipped)\n'); return
    items = []
    for p in per:
        r = p['r']; feats = r.get('features') or {}
        act = p['B']['ACT'][0]; a = hid(act)
        cands = []
        if len(act['ids']) == 4 and act['ids'][-1] in feats:
            cands.append((3, 0, feats[act['ids'][-1]], True))
        for b in p['B']['SLOT4']:
            mid = b['ids'][-1]
            if mid in feats:
                cands.append((b['ranks'][-1], hid(b) - a, feats[mid], False))
        if len(cands) >= 2:
            items.append((r['meta']['stream'], r['meta']['family'], cands))
    streams = sorted({s for s, _, _ in items})
    split = 'stream' if len(streams) >= 2 else 'family'
    groups = streams if split == 'stream' else sorted({f for _, f, _ in items})
    labelled = sum(any(d != 0 for _, d, _, _ in c) for _, _, c in items)
    print(f'**Feature sufficiency** (held out by {split}; {len(items)} tasks; {labelled} with any nonzero delta)\n')
    if len(groups) < 2 or not labelled:
        print('- not computable: fewer than two held-out groups, or no replacement changed hidden validity.\n'); return
    res = {k: {'rec': [0, 0], 'pair': [0, 0], 'over': Counter()} for k in ('model', 'ctx (= keep ACT)')}
    for g in groups:
        tr = [(d, x) for s, f, c in items if (s if split == 'stream' else f) != g for _, d, x, _ in c]
        X = np.array([x for _, x in tr], dtype=float) / 4096.0
        y = np.array([d for d, _ in tr], dtype=float)
        wv = np.linalg.solve(X.T @ X + np.eye(X.shape[1]), X.T @ y)
        for s, f, c in items:
            if (s if split == 'stream' else f) != g:
                continue
            scored = {'model': [(float(np.array(x, dtype=float) / 4096.0 @ wv), -rk, d, isact) for rk, d, x, isact in c],
                      'ctx (= keep ACT)': [(-rk, -rk, d, isact) for rk, d, _, isact in c]}
            for name, sc in scored.items():
                top = max(sc)
                if not top[3]:
                    res[name]['over']['beneficial' if top[2] > 0 else 'harmful' if top[2] < 0 else 'neutral'] += 1
                if any(d > 0 for *_, d, _ in [(None, None, d, i) for _, _, d, i in sc]):
                    res[name]['rec'][1] += 1; res[name]['rec'][0] += top[2] > 0
                for i in sc:
                    for j in sc:
                        if i[2] > 0 and j[2] <= 0:
                            res[name]['pair'][1] += 1; res[name]['pair'][0] += (i[0], i[1]) > (j[0], j[1])
    table(['ranker', 'beneficial recall@1', 'pairwise (beneficial vs other)', 'overrides of ACT: beneficial / harmful / neutral'],
          [[k, f"{v['rec'][0]}/{v['rec'][1]}", f"{v['pair'][0]}/{v['pair'][1]}",
            f"{v['over']['beneficial']} / {v['over']['harmful']} / {v['over']['neutral']}"] for k, v in res.items()])


# ---- S0 ------------------------------------------------------------------------------------------------------------
def s0(out):
    allr = load(out / 's0.jsonl')
    rs = [r for r in allr if 'error' not in r]
    print(f'## S0: strategy headroom ({len(rs)} records, {len(allr) - len(rs)} errors)\n')
    ok = [r for r in rs if r['verified']]
    print(f"- verified: {len(ok)}/{len(rs)}; equivalence gate passed: {sum(r.get('equivalence', False) for r in ok)}/{len(ok)}; "
          f"contaminated branches: {sum(b.get('contaminated', False) for r in ok for b in r['branches'])}\n")
    w = weights(out, 's0', rs)
    names = ['FIXED', 'DEDUCE', 'FORWARD', 'BACKWARD', 'MEMORY', 'DECOMPOSE', 'FIXEDx4']
    agg = {n: [0, 0, 0] for n in names}
    gainA, gainX = set(), set()
    cellh = defaultdict(lambda: [0, 0, 0, 0])
    route = defaultdict(Counter)
    wt_gain = 0.0
    for r in ok:
        B = {b['schedule']: hid(b) for b in r['branches']}
        f = B.get('FIXED', False)
        for n in names:
            v = B.get(n, False)
            agg[n][0] += v; agg[n][1] += v and not f; agg[n][2] += f and not v
        for b in r['branches']:
            if b.get('program') is not None:
                route[b['schedule']][str(b.get('via'))] += 1
        ga = any(B.get(n) for n in names[1:6]) and not f
        gx = B.get('FIXEDx4', False) and not f
        if ga:
            gainA.add(r['key']); wt_gain += w.get(r['key'], 1.0)
        if gx:
            gainX.add(r['key'])
        c = r['meta']['cell']
        cellh[c][0] += 1; cellh[c][1] += f; cellh[c][2] += ga; cellh[c][3] += gx
    table(['schedule', 'hidden-valid solves', 'beneficial vs FIXED', 'harmful vs FIXED'], [[n] + agg[n] for n in names])
    print(f'- best-schedule headroom at 1x (some non-FIXED schedule solves, FIXED does not): {len(gainA)} '
          f'(stratum-weighted {wt_gain:.1f})')
    print(f'- recovered by FIXED at 4x: {len(gainX)}; **overlap with the schedule-recovered tasks: {len(gainA & gainX)}** '
          f'(schedule-only {len(gainA - gainX)}, 4x-only {len(gainX - gainA)})\n')
    table(['cell', 'tasks', 'FIXED solves', 'best-schedule headroom', 'FIXEDx4 headroom'], [[k] + v for k, v in sorted(cellh.items())])
    print('**Route of visible-fit programs by schedule**\n')
    table(['schedule', 'routes'], [[n, dict(route[n])] for n in names])


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    out = Path(sys.argv[1])
    print(f'# MBX-A0 / MBX-S0 diagnostics: {out.name}\n')
    print('LABELLED DIAGNOSTICS (spent or development material); hidden validity primary; nothing here is confirmatory.\n')
    a0(out)
    s0(out)


if __name__ == '__main__':
    main()
