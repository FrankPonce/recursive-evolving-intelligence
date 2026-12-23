"""CROSS-1 shared development benchmark (Astra's directive, owner-approved, 2026-12-20). Development material only.

ONE script, run after integration milestones on any code base (an integration commit made by make_integration.sh),
with cumulative configurations built from PLUGINS:
    B            strongest incumbent (REI's new defaults: bench_mode's NEW arm = DECOMPOSE schedule + STORE-1 switch)
    B+P          + polymorphic reuse        B+P+A  + Stitch abstractions      B+P+A+W  + witness-based instantiation
    B+P+A+W+G    + BUSTLE guidance          Full   + dream replay and bounded activation
A plugin is `NAME=module:callable`; the callable takes keyword options and returns a context manager that switches the
mechanism on inside it (and off on exit). It may also expose `stats()` (a dict, read after each task) for mechanism
provenance, e.g. reuse counts. Plugins come from the sessions that build them; a plugin that cannot be imported makes
its configuration (and every later cumulative one) "not available", recorded, never silently dropped.

Two kinds of measurement per configuration, all from the SAME starting state (a fresh fork of checkpoint 14, CTX off):
  static     every task of every static set solved ONCE in its own exam() (nothing learned between tasks)
  transfer   per pair: learn on the SOURCE set (REI's loop: learn from visible fits, consolidate every 11 attempts, easy
             to hard), then solve the TARGET set in exam(); the NO-SOURCE control solves the same target from the fresh
             state under the same configuration. Transfer = target solves(after source) - target solves(control).
             Actual cross-domain reuse = target solutions that call library entries learned on the source, plus what
             plugins report in stats().
Recorded per task: visible fit, hidden validity (kernel), work units, wall and CPU time; per job: peak RSS, energy where
readable. Regressions = tasks configuration B solves that a configuration does not (per set).

    python -I experiments/EXT-3/cross1.py OUT --material experiments/EXT-3/cross1_material.json \
        --plugin P=rei.poly:installed --plugin A=rei.stitch:installed ... --stack P,A,W,G,DA \
        [--budget work:10] [--backend native3] [--workers 8] [--limit N]
`--stack` lists plugin names in cumulative order; the last configuration is reported as "Full". Plugin options can be
given as NAME=module:callable?key=value&key2=value2 (values parsed as JSON when possible).
"""
import argparse
import importlib
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path
from urllib.parse import parse_qsl

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(HERE))
CONSOLIDATE_EVERY = 11
LEVEL_RANK = {0: 0, 1: 1, 2: 2, 3: 3, 'L0': 0, 'L1': 1, 'L2': 2, 'L3': 3, 'control': 9}


# ---- plugins and configurations ----------------------------------------------------------------------------------------
def parse_plugin(spec):
    name, target = spec.split('=', 1)
    path, _, query = target.partition('?')
    mod, _, fn = path.partition(':')
    opts = {}
    for k, v in parse_qsl(query):
        try: opts[k] = json.loads(v)
        except ValueError: opts[k] = v
    return name, {'module': mod, 'callable': fn or 'installed', 'options': opts}


def load_plugin(p):
    mod = importlib.import_module(p['module'])
    return getattr(mod, p['callable'])


def configurations(stack, plugins):
    """[(config name, [plugin names])] cumulative; availability checked by importing (in the parent, cheaply)."""
    out, cur, broken = [('B', [])], [], None
    for i, n in enumerate(stack):
        cur = cur + [n]
        name = 'Full' if i == len(stack) - 1 and len(stack) > 1 else 'B+' + '+'.join(cur)
        out.append((name, list(cur)))
    avail = {}
    for n in stack:
        try:
            load_plugin(plugins[n]); avail[n] = True
        except Exception as e:  # noqa: BLE001
            avail[n] = f'{type(e).__name__}: {e}'
    return out, avail


def config_ctx(names, plugins):
    import contextlib
    import bench_mode as BM
    st = contextlib.ExitStack()
    st.enter_context(BM.arm_ctx('NEW'))                  # B: the strongest incumbent
    live = []
    for n in names:
        fn = load_plugin(plugins[n])
        obj = fn(**plugins[n]['options'])
        st.enter_context(obj)
        live.append((n, obj))
    return st, live


def plugin_stats(live):
    out = {}
    for n, obj in live:
        s = getattr(obj, 'stats', None)
        if callable(s):
            try: out[n] = s()
            except Exception as e: out[n] = f'stats failed: {e}'  # noqa: BLE001
    return out


# ---- material ----------------------------------------------------------------------------------------------------------
def load_set(spec, limit=0):
    tasks = []
    if 'jsonl' in spec:
        for l in open(ROOT / spec['jsonl'] if not Path(spec['jsonl']).is_absolute() else spec['jsonl'], encoding='utf-8'):
            if l.strip():
                t = json.loads(l); tasks.append({'id': t['id'], 'cases': t['cases'], 'hidden': t.get('hidden', []), 'level': t.get('level')})
    if 'io_dir' in spec:
        d = Path(spec['io_dir']); d = d if d.is_absolute() else ROOT / d
        for s in spec['sessions'].split(','):
            for t in json.load(open(d / f'{s}-io.json', encoding='utf-8'))['tasks']:
                tasks.append({'id': f"{s}:{t['id']}", 'cases': t['cases'], 'hidden': t.get('hidden', []), 'level': t.get('level')})
    return tasks[:limit] if limit else tasks


def available(spec):
    p = spec.get('jsonl') or spec.get('io_dir')
    if p is None: return False
    p = Path(p); p = p if p.is_absolute() else ROOT / p
    return p.exists()


# ---- one job: a configuration on a static set chunk, or a transfer pair (with source) or its control -------------------
def job(args):
    kind, cfg_name, names, plugins, set_name, tasks, src_tasks, run = args
    try:
        import bench_mode as BM
        BM.configure(run['backend'])
        from rei import solver
        from rei.solver import Rei, language
        import rei.work as W
        solver.warm_process(1.0)
        rei = Rei()
        kind_b, secs = run['budget']
        rows, learned_names, src_summary = [], set(), None
        e0 = BM.rapl()

        def solve(t, learn):
            st, live = config_ctx(names, plugins)
            with st:
                w0, c0 = time.perf_counter(), time.process_time()
                meter = W.Meter()
                exam = rei.exam() if not learn else _null()
                # fixed-work: the v7 virtual clock and strict allowance; fixed-wall: the same meter in counting-only mode
                # (virtual=False: REI's real clock governs, the counters are recorded), so both modes report candidates
                with W.work_mode(meter, virtual=(kind_b == 'work')), exam:
                    r = rei.solve({'cases': t['cases']}, secs)
                p = r.get('program')
                row = {'id': t['id'], 'has_hidden': bool(t['hidden']), 'found': p is not None, 'via': r.get('via'), 'wall_s': round(time.perf_counter() - w0, 3),
                       'cpu_s': round(time.process_time() - c0, 3), 'units': meter.units(),
                       'counters': {k: meter.c.get(k, 0) for k in ('generated', 'executed', 'visits_logical', 'executions', 'witness_ops')}}
                if p is not None:
                    row['fit'] = bool(r['ok'](t['cases']))
                    row['hidden'] = bool(r['ok'](t['hidden'])) if t['hidden'] else None
                    from rei.solver import calls
                    used = calls(p) & learned_names
                    row['calls_source_entries'] = sorted(used)
                    if learn and row['fit']:
                        rei.learn({'cases': t['cases']}, p, r.get('via'), t['id'])
                row['plugin_stats'] = plugin_stats(live)
                return row

        with language():
            if kind == 'transfer':
                n0 = set(rei.names()); att = 0; fits = 0
                for t in sorted(src_tasks, key=lambda t: LEVEL_RANK.get(t.get('level'), 5)):
                    r = solve(t, learn=True); att += 1; fits += bool(r.get('fit'))
                    if att % CONSOLIDATE_EVERY == 0:
                        st, _ = config_ctx(names, plugins)
                        with st: rei.consolidate()
                st, _ = config_ctx(names, plugins)
                with st: rei.consolidate()
                learned_names = set(rei.names()) - n0
                src_summary = {'source_tasks': len(src_tasks), 'source_fits': fits, 'library_entries_learned': len(learned_names)}
            for t in tasks:
                rows.append(solve(t, learn=False))
        e1 = BM.rapl()
        from rei import runinfo
        return {'kind': kind, 'config': cfg_name, 'set': set_name, 'run': run['tag'], 'rows': rows, 'source': src_summary, 'applied': runinfo.applied(),
                'rss_peak_mb': BM.rss_peak_mb(), 'energy_j': ({k: (e1[k] - e0[k]) / 1e6 for k in e0 if k in e1} if e0 and e1 else None)}
    except BaseException:  # noqa: BLE001
        return {'kind': kind, 'config': cfg_name, 'set': set_name, 'run': run.get('tag'), 'error': traceback.format_exc()[-2000:]}


class _null:
    def __enter__(self): return self
    def __exit__(self, *a): return False


# ---- report ------------------------------------------------------------------------------------------------------------
# Standard plugin stat keys the comparison table reads (NEURO-PARALLEL-1); plugins may report any others too:
#   neural_s          seconds spent in neural scoring (operator prediction, guidance)
#   neural_calls      neural scoring calls
#   speculative_units work units spent on speculative portfolio branches (charged or not, as the plugin declares)
#   discarded_units   speculative work whose results were discarded
#   retained          candidates retained after observational equivalence, if the plugin or backend counts them
STAT_KEYS = ('neural_s', 'neural_calls', 'speculative_units', 'discarded_units', 'retained')


def _sum_stats(rows):
    """Per plugin: numeric stats summed over tasks (each task enters a fresh plugin object)."""
    out = {}
    for x in rows:
        for pname, st in (x.get('plugin_stats') or {}).items():
            if not isinstance(st, dict): continue
            agg = out.setdefault(pname, {})
            for k, v in st.items():
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    agg[k] = agg.get(k, 0) + v
    return out


def report(results, configs, avail):
    by = {}
    for r in results:
        if 'error' in r: continue
        key = (r['kind'], r['config'], r['set'], r['run'])
        e = by.setdefault(key, {'rows': [], 'rss': [], 'source': r.get('source'), 'energy': None})
        e['rows'] += r['rows']; e['rss'].append(r.get('rss_peak_mb'))
        if r.get('energy_j'):
            e['energy'] = round((e['energy'] or 0) + sum(r['energy_j'].values()), 1)
    summ = {'availability': avail, 'configs': [c for c, _ in configs], 'static': {}, 'transfer': {},
            'errors': [{'config': r['config'], 'set': r['set'], 'error': r['error'][-400:]} for r in results if 'error' in r]}
    solved = lambda rows: {x['id'] for x in rows if x.get('hidden')}  # noqa: E731
    for (kind, cfg, s, run), e in sorted(by.items()):
        rows = e['rows']
        rec = {'tasks': len(rows), 'scored': sum(bool(x.get('has_hidden')) for x in rows), 'hidden_valid': len(solved(rows)), 'visible_fit': sum(bool(x.get('fit')) for x in rows),
               'wrong_fit': sum(x.get('fit') is True and x.get('hidden') is False for x in rows),
               'units': sum(x.get('units') or 0 for x in rows), 'wall_s': round(sum(x['wall_s'] for x in rows), 1),
               'median_task_wall_s': sorted(x['wall_s'] for x in rows)[len(rows) // 2] if rows else None,
               'rss_peak_mb': max([x for x in e['rss'] if x] or [None]) if any(e['rss']) else None,
               'source_entry_reuse': sum(bool(x.get('calls_source_entries')) and bool(x.get('hidden')) for x in rows),
               'cpu_s': round(sum(x.get('cpu_s') or 0 for x in rows), 1),
               'median_task_cpu_s': sorted(x.get('cpu_s') or 0 for x in rows)[len(rows) // 2] if rows else None,
               'counters': {k: sum((x.get('counters') or {}).get(k, 0) for x in rows)
                            for k in ('generated', 'executed', 'visits_logical', 'executions', 'witness_ops')},
               'plugin_stats': _sum_stats(rows), 'energy_j': e.get('energy')}
        c = rec['counters']; rec['candidates_per_cpu_s'] = round(c['generated'] / rec['cpu_s'], 1) if rec['cpu_s'] else None
        if e['source']: rec['source'] = e['source']
        base = by.get((kind, 'B', s, run))
        if base and cfg != 'B':
            b = solved(base['rows']); m = solved(rows)
            rec['vs_B'] = {'gains': len(m - b), 'regressions': len(b - m)}
        if kind == 'static':
            summ['static'].setdefault(s, {})[cfg] = rec
        else:
            summ['transfer'].setdefault(s, {}).setdefault(cfg, {})[run] = rec
    for s, cfgs in summ['transfer'].items():
        for cfg, runs in cfgs.items():
            if 'with_source' in runs and 'no_source' in runs:
                runs['transfer'] = runs['with_source']['hidden_valid'] - runs['no_source']['hidden_valid']
    return summ


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--material', required=True)
    ap.add_argument('--plugin', action='append', default=[]); ap.add_argument('--stack', default='')
    ap.add_argument('--budget', default='work:10'); ap.add_argument('--backend', default='native3')
    ap.add_argument('--workers', type=int, default=2); ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--chunk', type=int, default=40, help='tasks per static job')
    a = ap.parse_args(argv)
    plugins = dict(parse_plugin(s) for s in a.plugin)
    stack = [s for s in a.stack.split(',') if s]
    for n in stack:
        if n not in plugins: sys.exit(f'--stack names {n} but no --plugin {n}=... was given')
    configs, avail = configurations(stack, plugins)
    runnable, ok = [], True
    for name, names in configs:
        ok = ok and all(avail.get(n) is True for n in names)
        if ok: runnable.append((name, names))
    mat = json.load(open(a.material, encoding='utf-8'))
    kind, secs = a.budget.split(':'); run_cfg = {'budget': (kind, float(secs)), 'backend': a.backend}
    jobs, skipped = [], []
    for s in mat.get('static', []):
        if not available(s): skipped.append(s['name']); continue
        tasks = load_set(s, a.limit)
        for name, names in runnable:
            for i in range(0, len(tasks), a.chunk):
                jobs.append(('static', name, names, plugins, s['name'], tasks[i:i + a.chunk], None, dict(run_cfg, tag='static')))
    for p in mat.get('transfer', []):
        if not (available(p['source']) and available(p['target'])): skipped.append(p['name']); continue
        src = load_set(p['source'], a.limit); tgt = load_set(p['target'], a.limit)
        for name, names in runnable:
            jobs.append(('transfer', name, names, plugins, p['name'], tgt, src, dict(run_cfg, tag='with_source')))
            jobs.append(('transfer', name, names, plugins, p['name'], tgt, [], dict(run_cfg, tag='no_source')))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from rei import runinfo
    meta = {'run': runinfo.static(), 'configs': configs, 'runnable': [c for c, _ in runnable], 'availability': avail, 'plugins': plugins,
            'material': mat, 'skipped_material': skipped, 'budget': a.budget, 'backend': a.backend, 'jobs': len(jobs),
            'started': time.time()}
    (out / 'config.json').write_text(json.dumps(meta, indent=1, default=str), encoding='utf-8')
    t0 = time.time()
    with get_context('spawn').Pool(a.workers) as pool:
        results = []
        for r in pool.imap_unordered(job, jobs):
            results.append(r)
            with open(out / 'jobs.jsonl', 'a', encoding='utf-8') as fh: fh.write(json.dumps(r, default=str) + '\n')
    meta['applied'] = [r.get('applied') for r in results]             # per job: backend in force and fallbacks (audit D7)
    (out / 'config.json').write_text(json.dumps(meta, indent=1, default=str), encoding='utf-8')
    summ = report(results, configs, avail); summ['wall_total_s'] = round(time.time() - t0, 1); summ['skipped_material'] = skipped
    (out / 'summary.json').write_text(json.dumps(summ, indent=1, default=str), encoding='utf-8')
    short = {s: {c: (v['hidden_valid'], v.get('vs_B')) for c, v in cs.items()} for s, cs in summ['static'].items()}
    tshort = {s: {c: v.get('transfer') for c, v in cs.items()} for s, cs in summ['transfer'].items()}
    print(json.dumps({'runnable': meta['runnable'], 'static': short, 'transfer': tshort, 'errors': len(summ['errors']),
                      'skipped_material': skipped}))
    return 1 if summ['errors'] else 0


if __name__ == '__main__':
    sys.exit(main())
