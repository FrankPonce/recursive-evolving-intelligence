"""REI's life: her living lineage (persistence) and study sessions.

`engine/lineage/rei/` is REI's canonical lineage as imported from EX NIHILO (checkpoints 0000-0014, verbatim and
provenance-checked, so it is never written here). Her life continues in `lineage/rei/` of this repository:

    python -m rei.life start                    # once: continue REI from engine checkpoint HEAD (0014) as 0000 here
    python -m rei.life status                   # HEAD, checkpoints, what she knows
    python -m rei.life repair                   # archive memories that break retrieval (recorded as a checkpoint)
    python -m rei.life study IO.json [...] [--secs 10]
                                                # curricula in order (levels 0 -> 3, then controls), as REI herself;
                                                # one checkpoint per curriculum

`start` keeps her identity (same lineage_id, same memories, same 21 episodes; episodes.jsonl is copied with its hash
chain) and records where she came from. Studying uses only each task's VISIBLE cases. The hidden cases are scored for
the operator's report and are never given to REI (the 'hidden' partition is forbidden in the lineage).
"""
from __future__ import annotations

import hashlib, json, shutil, subprocess, sys, time

from rei import engine as _engine
from rei.solver import LIVING, Rei, language, SOLVER_VERSION
from exnihilo.lineage import Lineage, Mind, full_hash  # noqa: E402

LEVELS = (0, 1, 2, 3, 'control')


def _commit_sha():
    try:
        return subprocess.run(['git', '-C', str(_engine.REPO), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    except OSError:
        return None


def start(path=LIVING):
    """Continue REI from the imported canonical lineage's HEAD into her living lineage (once)."""
    if (path / 'HEAD').exists():
        raise SystemExit(f'REI is already alive at {path} (HEAD {(path / "HEAD").read_text().strip()})')
    src = Lineage(str(_engine.LINEAGE)); name = src.head_name(); g = src.load(name)
    (path / 'checkpoints').mkdir(parents=True, exist_ok=True)
    ep = src.path / 'episodes.jsonl'
    if ep.exists():
        shutil.copyfile(ep, path / 'episodes.jsonl')
    Mind(g).teach('rei-solver', SOLVER_VERSION, _commit_sha(),
                  'rei/solver.py: single entry point (deduce -> bidir -> REI-best, language v2 + extras, memory, recursive library; DEV-1)')
    lin = Lineage.__new__(Lineage); lin.path = path; lin.cp = path / 'checkpoints'
    out = lin._write(g, 'continue', {'from_lineage': 'engine/lineage/rei (EX NIHILO, imported verbatim)', 'from_checkpoint': name,
                                     'from_hash': full_hash(Lineage(str(_engine.LINEAGE)).load(name).state)})
    print(json.dumps({'alive': str(path), 'head': out, 'continued_from': name}))
    return out


def repair(path=LIVING):
    """Archive semantic memories that break REI-best's retrieval (a variant beyond the kernel's limits; see
    experiments/DEV-1-solver-ablation/ERRATUM.md). Archived entries stay in her vocabulary, marked, with the reason."""
    from rei.solver import memorable
    from exnihilo import semantic_memory as SM
    rei = Rei(persistent=True, lineage=path, memory=False)
    bad = [k for k, p in SM.memories(rei.g) if not memorable(p)]
    m = Mind(rei.g)
    for k in bad:
        m.set_status(k, 'archived', 'variant beyond kernel limits breaks macfac retrieval (erratum 2026-12-18)')
    head = rei.commit('repair', {'archived': bad, 'reason': 'memories whose macfac variants exceed cosmos limits'}) if bad else rei.parent
    print(json.dumps({'archived': len(bad), 'head': head}))
    return bad


def status(path=LIVING):
    lin = Lineage(str(path)); g = lin.load(); r = g.state['rei']; st = r.get('solver') or {}
    voc = r.get('vocabulary') or {}
    kinds = {}
    for v in voc.values():
        kinds[v['kind']] = kinds.get(v['kind'], 0) + 1
    out = {'head': lin.head_name(), 'checkpoints': len(lin.checkpoints()), 'identity': r['identity'],
           'experiences': r['experiences']['count'], 'episodes': (r.get('episodes') or {}).get('count'),
           'vocabulary': kinds, 'library entries': len(st.get('library', [])), 'solutions remembered': len(st.get('solutions', [])),
           'last events': [h['event'] for h in lin.history()[-5:]]}
    print(json.dumps(out, indent=1))
    return out


def study(files, secs=10.0, path=LIVING, **config):
    rei = Rei(persistent=True, lineage=path, **config)
    report = []
    with language():
        for f in files:
            raw = open(f, 'rb').read(); d = json.loads(raw); fam = d['family']; solved = {str(L): 0 for L in LEVELS}
            T0 = time.perf_counter()
            for L in LEVELS:
                for t in [t for t in d['tasks'] if t['level'] == L]:
                    t0 = time.perf_counter(); r = rei.solve(t, secs); w = round(time.perf_counter() - t0, 2)
                    rei.observe(f'study {fam} {t["id"]}', r['program'] is not None, r['via'], w)
                    if r['program'] is not None:
                        rei.learn(t, r['program'], r['via'], f'study {fam} {t["id"]}')
                        solved[str(L)] += bool(r['ok'](t['hidden']))      # operator's score only; not given to REI
                if L in (0, 1, 2):
                    rei.consolidate()
            head = rei.commit('study', {'curriculum': fam, 'io_sha256': hashlib.sha256(raw).hexdigest(), 'secs_per_task': secs,
                                        'tasks': len(d['tasks']), 'library_size': len(rei.library)})
            report.append({'family': fam, 'hidden-valid (operator only)': solved, 'library': len(rei.library),
                           'active': len(rei.active()), 'soft errors': dict(rei.errors),
                           'checkpoint': head, 'seconds': round(time.perf_counter() - T0, 1)})
            print(json.dumps(report[-1]), flush=True)
    return report


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] not in ('start', 'status', 'study', 'repair'):
        raise SystemExit(__doc__)
    if a[0] == 'start':
        start()
    elif a[0] == 'status':
        status()
    elif a[0] == 'repair':
        repair()
    else:
        study([x for x in a[1:] if x.endswith('.json')], float(a[a.index('--secs') + 1]) if '--secs' in a else 10.0)
