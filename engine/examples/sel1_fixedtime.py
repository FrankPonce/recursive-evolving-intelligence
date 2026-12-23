"""SEL-1 fixed-time check: Genesis end to end at 10 s, selector overhead included (2026-12-02; dev, fresh dev data).

The second-generation witnesses (PROP-1B pilot 1, COSMOS-certified) enter Genesis through EX-0: built as capabilities
(origin cosmos:prop1b-pilot1) and admitted only after the receiver's own re-certification (exnihilo/witnesses.py),
with the new operators installed. Data not used by SEL-0/SEL-1: NEWOP generator seed 779 (8 per operator) and CA2 dev
families 5-6. One shuffled pool; the same saved organisms for every task.
Arms (policy 'bidirectional', W20R):
  G-BASE    first-generation witnesses only, selector 'all'
  G-ALL     first + second generation, selector 'all' (unrestricted activation)
  G-SEL1G   first + second generation, selector 'sel1' (backward.Selective; SEL1-G when progressive=False is passed)
  G-PLAIN   forward only (policy 'plain')

  python examples/sel1_fixedtime.py OUT [--seconds 10] [--workers 12]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import sel0_selection as S0  # noqa: E402

ARMS = ('G-PLAIN', 'G-BASE', 'G-ALL', 'G-SEL1G')
PILOT = ROOT / 'results/prop1b-pilot1-2026-12-02/discovery.json'


def second_generation_caps():
    R = json.loads(PILOT.read_text(encoding='utf-8'))['rows']; caps = []
    for w in B1.best_new(R, 'COSMOS'):
        if w['class'] != 'certified': continue
        ins, o, _ = B1.NEW_OPS[w['op']]
        progs = w['programs'] if w['form'] == 'decompose' else [w['program']]
        I = W.impl(w['op'], ins, o, w['form'], w['arg'] if w['form'] != 'inverse' else 0, progs)
        caps.append(W.capability(I, 'cosmos:prop1b-pilot1', lineage=[f'archive:{W.sha256_file(PILOT)}']))
    return caps


def build_organisms(out):
    with installed(B1.NEW_OPS):
        g1 = Genesis()
        for c in W.load_archive(): g1.admit_witness(c)
        g2 = g1.fork(); adm = []
        for c in second_generation_caps(): ok, info = g2.admit_witness(c); adm.append({'op': c['implementation']['op'], 'form': c['implementation']['form'], 'ok': ok, 'info': str(info)})
    h1 = g1.save(str(out / 'g_first.json')); h2 = g2.save(str(out / 'g_both.json'))
    return {'first': h1, 'both': h2, 'admissions': adm, 'n_first': len(g1.witness_ids()), 'n_both': len(g2.witness_ids())}


def fits(p, cases):
    with installed(B1.NEW_OPS), W.substrate():
        try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
        except Exception: return False


def job(a):
    arm, task, seconds, out = a; pulsar.profile('accelerated')
    # Provenance note: the 2026-12-02 run (results/sel1-fixedtime-2026-12-02, commit 712b88f) forced
    # progressive=False by monkey-patching Selective.__init__ and passed selector='sel1'; that is the named selector
    # 'sel1g' now (same behaviour then; the guard isolation fix of the audit changes the engine since).
    with installed(B1.NEW_OPS):
        g = Genesis.load(str(Path(out) / ('g_first.json' if arm == 'G-BASE' else 'g_both.json')))
        t0 = time.perf_counter(); tk = {'id': task['id'], 'cases': task['cases']}
        if arm == 'G-PLAIN': p = g.reason(tk, seconds=seconds, policy='plain'); how = 'forward' if p is not None else None
        else:
            p = g.reason(tk, seconds=seconds, policy='bidirectional', selector='sel1g' if arm == 'G-SEL1G' else 'all')
            how = getattr(g, 'last_reasoning', {}).get('how')
        wall = time.perf_counter() - t0
    return {'worker_profile': pulsar.profile(), 'arm': arm, 'task': task['id'], 'set': task['set'], 'solved': p is not None, 'valid': p is not None and fits(p, task['hidden']),
            'how': how, 'wall': round(wall, 3)}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); seconds = float(opt('--seconds', 10)); workers = int(opt('--workers', 12))
    org = build_organisms(out)
    ts = S0.tasks_newop(779, 8) + S0.tasks_ca2((5, 6))
    jobs = [(a, t, seconds, str(out)) for a in ARMS for t in ts]; random.Random(779).shuffle(jobs)
    load0 = B1.machine_load(); t0 = time.perf_counter()
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p: rows = p.map(job, jobs, chunksize=1)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    S = {}
    for st in ('NEWOP', 'CA2'):
        R = [r for r in rows if r['set'] == st]; by = {}
        for r in R: by.setdefault(r['task'], {})[r['arm']] = r
        S[st] = {a: {'valid': sum(r['valid'] for r in R if r['arm'] == a), 'visible_only': sum(r['solved'] and not r['valid'] for r in R if r['arm'] == a),
                     'mean_wall': round(sum(r['wall'] for r in R if r['arm'] == a) / max(1, sum(r['arm'] == a for r in R)), 3),
                     'lost_vs_G-BASE': sum(v['G-BASE']['valid'] and not v[a]['valid'] for v in by.values()),
                     'gained_vs_G-ALL': sum(v[a]['valid'] and not v['G-ALL']['valid'] for v in by.values()),
                     'lost_vs_G-ALL': sum(v['G-ALL']['valid'] and not v[a]['valid'] for v in by.values())} for a in ARMS}
        S[st]['tasks'] = len(by)
    pulsar.profile('accelerated')  # the stamp must describe what the workers ran (audit: the parent stamped 'legacy')
    res = {'seconds': seconds, 'workers': workers, 'organisms': org, 'cpu_load_percent_start_end': [load0, B1.machine_load()],
           'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(budget={'wall_seconds': seconds}),
           'worker_profiles': sorted({r['worker_profile'] for r in rows}), 'summary': S}
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: res[k] for k in ('summary', 'cpu_load_percent_start_end', 'wall')}, indent=1))
    print(json.dumps({k: org[k] for k in ('n_first', 'n_both')}), sum(a['ok'] for a in org['admissions']), 'of', len(org['admissions']), 'second-gen admitted')


if __name__ == '__main__':
    main(sys.argv)
