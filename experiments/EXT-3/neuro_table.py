"""NEURO-PARALLEL-1 evolving comparison table (Astra's directive, owner-approved, 2026-12-20). Development material only.

Builds one table from shared-benchmark runs (cross1.py output directories) and the language-model harness outputs:
  rows     current native3 (cross1 config B), + operator prediction (NEURO-A), + intermediate guidance (NEURO-B),
           + parallel portfolio (PARALLEL-B), the full neuro-symbolic configuration, Qwen3.5-2B thinking off and on
           (row labels map cross1 configuration names; any configuration present is shown)
  columns  solve rate (hidden-valid / hidden-scored), median per-task latency, peak RAM, CPU seconds, energy
  also     lost and new solves vs current native3 on the same task ids; generated and executed (retained) candidates;
           candidate throughput (generated per CPU second); neural scoring cost (plugin stat neural_s, as a share of
           CPU seconds); speculative and discarded portfolio work (plugin stats speculative_units / discarded_units,
           LABELED speculative)
Fixed-work (v7 virtual clock) and fixed-wall runs are separate tables; the original pilot (pilot_rei_dev_10s.json, the
first Qwen run) is a separate, frozen section. Aspirations are flagged for prioritization only (not gates):
  > 30 of the 72 scored tasks; about 3x fewer generated candidates at comparable solves; neural overhead under 10 %.

    python -I experiments/EXT-3/neuro_table.py --set ext3_dev77 \
        --rei work=results/neuro/work --rei wall=results/neuro/wall \
        --label B="current native3" --label B+NA="+ operator prediction (NEURO-A)" ... \
        --qwen "Qwen3.5-2B thinking off=experiments/EXT-3/results/verda/llm_dev_off.json" \
        --qwen "Qwen3.5-2B thinking on=experiments/EXT-3/results/verda/llm_dev_on.json" --qwen-idle-w 34.9 \
        --out experiments/EXT-3/results/neuro_table
"""
import argparse
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASPIRE_SOLVES, ASPIRE_CAND_RATIO, ASPIRE_NEURAL = 30, 3.0, 0.10


def rei_rows(run_dir, set_name):
    """Per configuration: per-task rows (static jobs on the set) and the summary record."""
    d = Path(run_dir)
    jobs = [json.loads(l) for l in open(d / 'jobs.jsonl', encoding='utf-8') if l.strip()]
    summ = json.load(open(d / 'summary.json', encoding='utf-8'))
    out = {}
    for j in jobs:
        if j.get('kind') != 'static' or j.get('set') != set_name or 'error' in j:
            continue
        out.setdefault(j['config'], []).extend(j['rows'])
    return out, summ.get('static', {}).get(set_name, {}), json.load(open(d / 'config.json', encoding='utf-8'))


def qwen_row(path, idle_w):
    r = json.load(open(path, encoding='utf-8'))
    rows = r['rows']; s = r['summary']
    scored = [x for x in rows if x.get('hidden_pass') is not None]
    lat = sorted(sum(c.get('latency_s') or 0 for c in x['calls']) for x in rows)
    g = s.get('gpu') or {}
    energy = round(g['energy_j'] - idle_w * g['seconds'], 1) if g.get('energy_j') and idle_w is not None else g.get('energy_j')
    return {'solved_ids': {x['id'] for x in scored if x['hidden_pass']}, 'scored': len(scored),
            'solves': sum(bool(x['hidden_pass']) for x in scored),
            'median_latency_s': round(statistics.median(lat), 2) if lat else None,
            'peak_ram': 'GPU: BF16 weights about 4.5 GB (vLLM KV reservation is not the footprint)',
            'cpu_s': None, 'energy_j': energy, 'energy_note': f"GPU, net of {idle_w} W idle" if idle_w is not None else 'GPU, gross',
            'completion_tokens': s.get('completion_tokens'), 'workers': s.get('workers'),
            'latency_note': f"per task, sum of call latencies under {s.get('workers')}-way concurrency"}


def rei_summary(rows, rec):
    scored = [x for x in rows if x.get('has_hidden', x.get('hidden') is not None)]
    solved = {x['id'] for x in rows if x.get('hidden')}
    stats = rec.get('plugin_stats') or {}
    neural = sum(v.get('neural_s', 0) for v in stats.values())
    spec = sum(v.get('speculative_units', 0) for v in stats.values())
    disc = sum(v.get('discarded_units', 0) for v in stats.values())
    retained = sum(v.get('retained', 0) for v in stats.values())
    c = rec.get('counters') or {}
    cpu = rec.get('cpu_s') or sum(x.get('cpu_s') or 0 for x in rows)
    return {'solved_ids': solved, 'scored': len(scored), 'solves': len(solved),
            'median_latency_s': rec.get('median_task_wall_s'), 'peak_ram': rec.get('rss_peak_mb'), 'cpu_s': round(cpu, 1),
            'energy_j': rec.get('energy_j'), 'energy_note': 'CPU package (RAPL)' if rec.get('energy_j') else 'not exposed',
            'generated': c.get('generated'), 'executed': c.get('executed'), 'retained': retained or None,
            'throughput': rec.get('candidates_per_cpu_s'), 'neural_s': round(neural, 2) if neural else 0,
            'neural_share': round(neural / cpu, 3) if cpu and neural else 0.0,
            'speculative_units': spec or 0, 'discarded_units': disc or 0, 'wrong_fit': rec.get('wrong_fit')}


def fmt(v, nd=1):
    if v is None: return 'n/a'
    if isinstance(v, float): return f'{v:.{nd}f}'
    return str(v)


def table(rows, base_key):
    base = rows.get(base_key)
    hdr = ('| configuration | solves | solve rate | median latency (s) | peak RAM (MB) | CPU s | energy (J) | lost / new vs native3 '
           '| generated | executed | retained | candidates per CPU s | neural s (share) | speculative / discarded units |')
    lines = [hdr, '|' + '---|' * 14]
    for name, r in rows.items():
        lost = new = None
        if base and name != base_key:
            lost = len(base['solved_ids'] - r['solved_ids']); new = len(r['solved_ids'] - base['solved_ids'])
        rate = r['solves'] / r['scored'] if r['scored'] else None
        lines.append(f"| {name} | {r['solves']}/{r['scored']} | {fmt(rate * 100 if rate is not None else None)} % | {fmt(r['median_latency_s'], 2)} "
                     f"| {fmt(r['peak_ram'])} | {fmt(r['cpu_s'])} | {fmt(r['energy_j'])} | "
                     f"{'-' if lost is None else f'{lost} / {new}'} | {fmt(r.get('generated'))} | {fmt(r.get('executed'))} | "
                     f"{fmt(r.get('retained'))} | {fmt(r.get('throughput'))} | "
                     f"{fmt(r.get('neural_s'), 2)} ({fmt((r.get('neural_share') or 0) * 100)} %) | "
                     f"{fmt(r.get('speculative_units'))} / {fmt(r.get('discarded_units'))} (speculative) |" if 'generated' in r else
                     f"| {name} | {r['solves']}/{r['scored']} | {fmt(rate * 100 if rate is not None else None)} % | {fmt(r['median_latency_s'], 2)} "
                     f"| {r['peak_ram']} | n/a | {fmt(r['energy_j'])} | {'-' if lost is None else f'{lost} / {new}'} | "
                     f"{fmt(r.get('completion_tokens'))} tokens | n/a | n/a | n/a | n/a | n/a |")
    return lines


def aspirations(rows, base_key):
    base = rows.get(base_key); out = {}
    for name, r in rows.items():
        if 'generated' not in r: continue
        a = {'over_30': r['solves'] > ASPIRE_SOLVES, 'neural_under_10pct': (r.get('neural_share') or 0) < ASPIRE_NEURAL}
        if base and base.get('generated') and r.get('generated'):
            ratio = base['generated'] / r['generated']
            a['candidate_reduction_x'] = round(ratio, 2)
            a['about_3x_fewer_at_comparable_solves'] = ratio >= ASPIRE_CAND_RATIO and r['solves'] >= base['solves'] - 1
        out[name] = a
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--set', default='ext3_dev77')
    ap.add_argument('--rei', action='append', default=[], help='MODE=cross1 output dir (MODE: work or wall)')
    ap.add_argument('--label', action='append', default=[], help='CONFIG=row label')
    ap.add_argument('--qwen', action='append', default=[], help='LABEL=llm_harness output JSON')
    ap.add_argument('--qwen-idle-w', type=float, default=None)
    ap.add_argument('--pilot-rei', default=str(HERE / 'results' / 'pilot_rei_dev_10s.json'))
    ap.add_argument('--pilot-qwen', action='append', default=[], help='LABEL=JSON of the ORIGINAL pilot (frozen section)')
    ap.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    labels = dict(x.split('=', 1) for x in a.label)
    qwen = {}
    for q in a.qwen:
        lab, path = q.split('=', 1); qwen[lab] = qwen_row(path, a.qwen_idle_w)
    md = ['# NEURO-PARALLEL-1 comparison table (development; generated by neuro_table.py)', '',
          f'Set: `{a.set}`. Solve rate = hidden-valid / hidden-scored. Lost / new = against the current native3 row on the same task ids.',
          'Speculative portfolio work is labeled and reported apart from charged work. Aspirations are for prioritization, not gates.', '']
    report = {'set': a.set, 'modes': {}}
    for spec in a.rei:
        mode, d = spec.split('=', 1)
        per, recs, cfg = rei_rows(d, a.set)
        rows = {}
        for c in per:
            rows[labels.get(c, c)] = rei_summary(per[c], recs.get(c, {}))
        rows.update(qwen)
        base_key = labels.get('B', 'B')
        md += [f"## Fixed-{mode} mode (budget {cfg.get('budget')}, backend {cfg.get('backend')})", ''] + table(rows, base_key) + ['']
        md += [f"- {k}: latency = {v['latency_note']}; energy = {v['energy_note']}; the same Qwen run appears in both modes "
               "(it has no work or wall budget)." for k, v in qwen.items()]
        md += [f"- REI rows: latency = median per-task wall time; CPU seconds = solver process CPU time; energy = "
               f"{'CPU package (RAPL)' if any(r.get('energy_j') for r in rows.values() if 'generated' in r) else 'not exposed on this machine'}; "
               "executed = candidates evaluated for observational equivalence (retained needs a backend or plugin counter).", '']
        asp = aspirations(rows, base_key)
        md += ['Aspirations: ' + '; '.join(f"{k}: " + ', '.join(f'{x}={y}' for x, y in v.items()) for k, v in asp.items()), '']
        report['modes'][mode] = {k: {kk: (sorted(vv) if isinstance(vv, set) else vv) for kk, vv in v.items()} for k, v in rows.items()}
        report['modes'][mode + '_aspirations'] = asp
    # frozen original pilot
    pilot = json.load(open(a.pilot_rei, encoding='utf-8'))
    pr = [x for x in pilot['rows'] if x['n_hidden'] > 0]
    md += ['## Original pilot (frozen; Python backend, 10 reference s; first Qwen run)', '',
           f"- REI (pilot configuration): {sum(bool(x.get('hidden_kernel')) for x in pr)}/{len(pr)} hidden-valid."]
    for q in a.pilot_qwen:
        lab, path = q.split('=', 1); r = qwen_row(path, a.qwen_idle_w)
        md.append(f"- {lab}: {r['solves']}/{r['scored']} hidden-valid.")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    (out / 'TABLE.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    (out / 'table.json').write_text(json.dumps(report, indent=1, default=str), encoding='utf-8')
    print('\n'.join(md))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
