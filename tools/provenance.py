"""Provenance and integrity of imported files, kept as two separate records.

PROVENANCE.json (the ORIGINAL record): every imported file mapped to its source repository, ref, commit and source
path, with the SHA-256 of the bytes as imported. Existing entries are never rewritten: they are the evidence of what
was imported, so that divergence from the original stays visible.

ENGINE-INTEGRITY.json (the CURRENT record): since the owner's decision of 2026-12-20 the engine (engine/) may be
changed when the change is recorded. This file lists every engine file whose bytes differ from PROVENANCE.json, with
its original SHA-256 (from PROVENANCE.json) and its current SHA-256, and engine files added after the import.
docs/imported/, lineages/ and imported/ stay verbatim and never appear here.

    python tools/provenance.py check     # used by tests/test_provenance.py
    python tools/provenance.py engine    # after a recorded engine change: rewrite ENGINE-INTEGRITY.json
    python tools/provenance.py build     # after a NEW import only: add entries for new files outside engine/

check fails when a verbatim file differs from PROVENANCE.json, or an engine file matches neither its original hash
nor its current hash in ENGINE-INTEGRITY.json (an unrecorded engine change), or a file has no record at all.
The history of each engine change is in git (`git log -- engine/...`) and in docs/engine-changes.md.
"""
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXN = 'Gravital-Technologies/ex-nihilo (local clone C:/Users/frank/source/repos/ex nihilo)'
AUT = 'automata (worktree D:/automata-rei2 of C:/Users/frank/source/repos/automata)'
IE = ('explore/invention-engine', '18a151007a81428de09617bad8f1d7f72ad897ee')
RULES = [  # (prefix in this repo, source repo, ref, commit, function: local relative path -> source path)
    ('engine/', EXN, *IE, lambda p: p[len('engine/'):]),
    ('docs/imported/exnihilo/root/', EXN, *IE, lambda p: p.split('/')[-1]),
    ('docs/imported/exnihilo/from-main/', EXN, 'main', '24e73b56bfedc6d56cf7a599b48c69a7d31a674b', lambda p: 'docs/' + p.split('/')[-1]),
    ('docs/imported/exnihilo/from-other-branches/EDEN_E0A', EXN, 'explore/eden', 'c978da5a6d29b6a718b752d8bed7903594312042', lambda p: 'docs/EDEN_E0A.md'),
    ('docs/imported/exnihilo/from-other-branches/ARCHITECTURE_FUTURE', EXN, 'explore/architecture-study', 'cb72b9eb2fdbaffd772a1c83277e5ac44dbef5d1', lambda p: 'docs/ARCHITECTURE_FUTURE.md'),
    ('docs/imported/exnihilo/from-other-branches/PAPER1_DRAFT', EXN, 'docs/paper1', '26ced4d5e7c397d3db78a293ba7fe5ae763973fc', lambda p: 'docs/PAPER1_DRAFT.md'),
    ('docs/imported/exnihilo/', EXN, *IE, lambda p: ('docs/findings/' if '/' in p[len('docs/imported/exnihilo/'):] or p.endswith(('ID1.md',)) else 'docs/') + p.split('/')[-1]),
    ('lineages/rei2/research/', AUT, 'claude/rei2-start', 'd872660d1f5ab8e5e9017a254da7026330ac524e', lambda p: p[len('lineages/rei2/'):]),
    ('lineages/rei2/docs/', AUT, 'claude/rei2-start', 'd872660d1f5ab8e5e9017a254da7026330ac524e', lambda p: 'docs/' + p[len('lineages/rei2/docs/'):]),
    ('lineages/rei2/kotlin-reference/', AUT, 'claude/rei2-start', 'd872660d1f5ab8e5e9017a254da7026330ac524e', lambda p: p[len('lineages/rei2/kotlin-reference/'):]),
]
RULES += [  # second inventory pass (2026-12-17): REI history outside the first import
    ('docs/imported/automata/main/e3a.json', AUT, 'main', '198eb5311d247657530fe1edf23952cd20f37cdf', lambda p: 'research/constellation/results/e3a.json'),
    ('docs/imported/automata/main/', AUT, 'main', '198eb5311d247657530fe1edf23952cd20f37cdf', lambda p: 'docs/research/' + p.split('/')[-1]),
    ('docs/imported/automata/liquid-cortex/', AUT, 'claude/liquid-cortex-4b2208', '98fce61b42b125b7c0ce27636b2254910c2860eb', lambda p: 'docs/research/' + p.split('/')[-1]),
    ('docs/imported/exnihilo/from-other-branches/QUASAR_capabilities_q1', EXN, 'claude/exciting-vaughan-47d7b4', '7257cec4d419f4d8c2ed9fa6439f13bd2032b40d', lambda p: 'results/quasar_q1/capabilities_q1.json'),
    ('docs/imported/exnihilo/from-other-branches/QUASAR', EXN, 'claude/exciting-vaughan-47d7b4', '7257cec4d419f4d8c2ed9fa6439f13bd2032b40d', lambda p: 'docs/QUASAR.md'),
]
RULES += [('lineages/automata/constellation/', AUT, 'main', '198eb5311d247657530fe1edf23952cd20f37cdf', lambda p: 'research/constellation/' + p.split('/')[-1])]
RULES += [  # capability audit action 3 (2026-12-17): never-imported capabilities, verbatim and DORMANT (imported/README.md)
    ('imported/exnihilo-multihole/', EXN, 'explore/multihole', '8874e9a14944c661321f96c941eb830e182eb8a4', lambda p: p[len('imported/exnihilo-multihole/'):]),
    ('imported/exnihilo-scaffolding/', EXN, 'explore/scaffolding', '744dc944a2ad7c5a324defa1dcaf8578815e2b5a', lambda p: p[len('imported/exnihilo-scaffolding/'):]),
    ('imported/exnihilo-architecture-study/', EXN, 'explore/architecture-study', 'cb72b9eb2fdbaffd772a1c83277e5ac44dbef5d1', lambda p: p[len('imported/exnihilo-architecture-study/'):]),
    ('imported/automata-mbx/', 'automata (C:/Users/frank/source/repos/automata)', 'main', '198eb5311d247657530fe1edf23952cd20f37cdf', lambda p: p[len('imported/automata-mbx/'):]),
]
RULES.sort(key=lambda r: -len(r[0]))   # most specific prefix wins
SKIP = ('__pycache__', '.pyc', 'engine/data/', 'imported/README.md')   # engine/data: local copies of external data, gitignored (benchmarks/BASELINE.md)


def rule(rel):
    for prefix, repo, ref, commit, fn in RULES:
        if rel.startswith(prefix): return {'source_repo': repo, 'ref': ref, 'commit': commit, 'source_path': fn(rel)}
    return None


def scan():
    return scan_root(REPO)


def scan_root(root):
    out = {}
    for top in ('engine', 'docs/imported', 'lineages', 'imported'):
        if not (root / top).exists(): continue
        for f in sorted((root / top).rglob('*')):
            rel = f.relative_to(root).as_posix()
            if f.is_dir() or any(s in rel for s in SKIP): continue
            r = rule(rel)
            if r is None: raise SystemExit(f'no provenance rule for {rel}')
            out[rel] = dict(r, sha256=hashlib.sha256(f.read_bytes()).hexdigest())
    return out


ENGINE = 'engine/'


def check(root=REPO):
    """Return a dict of problem lists (all empty when the records agree with the files)."""
    rec = json.loads((root / 'PROVENANCE.json').read_text(encoding='utf-8'))
    ipath = root / 'ENGINE-INTEGRITY.json'
    integ = json.loads(ipath.read_text(encoding='utf-8'))['files'] if ipath.exists() else {}
    now = scan_root(root)
    out = {'verbatim_changed': [], 'engine_unrecorded': [], 'unrecorded': [], 'integrity_stale': []}
    for k, r in rec.items():
        cur = now.get(k, {}).get('sha256')
        if cur == r['sha256']:
            if k in integ: out['integrity_stale'].append(k)      # recorded as changed, but back to the original
            continue
        if not k.startswith(ENGINE): out['verbatim_changed'].append(k); continue
        e = integ.get(k)
        if e is None or e.get('original_sha256') != r['sha256'] or e.get('current_sha256') != cur:
            out['engine_unrecorded'].append(k)
    for k, v in now.items():
        if k in rec: continue
        e = integ.get(k)
        if k.startswith(ENGINE) and e is not None and e.get('original_sha256') is None and e.get('current_sha256') == v['sha256']:
            continue
        (out['engine_unrecorded'] if k.startswith(ENGINE) else out['unrecorded']).append(k)
    for k in integ:
        if k not in rec and k not in now: out['integrity_stale'].append(k)
    return out


def engine_record(root=REPO):
    rec = json.loads((root / 'PROVENANCE.json').read_text(encoding='utf-8')); now = scan_root(root); files = {}
    for k in sorted(set(rec) | set(now)):
        if not k.startswith(ENGINE): continue
        o = rec.get(k, {}).get('sha256'); c = now.get(k, {}).get('sha256')
        if o == c: continue
        files[k] = {'original_sha256': o, 'current_sha256': c,
                    'status': 'added' if o is None else 'removed' if c is None else 'modified'}
    return {'about': 'Current integrity hashes of engine files that differ from the original import record '
                     '(PROVENANCE.json, never rewritten). Written by tools/provenance.py engine; history in git and '
                     'docs/engine-changes.md.', 'files': files}


def main():
    mode = sys.argv[1].lstrip('-') if len(sys.argv) > 1 else 'check'; path = REPO / 'PROVENANCE.json'
    if mode == 'build':   # add new imports; existing original entries are never rewritten
        rec = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
        new = {k: v for k, v in scan().items() if k not in rec and not k.startswith(ENGINE)}
        rec.update(new); path.write_text(json.dumps(rec, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        print(f'added {len(new)} new import entries to {path.name}; existing entries unchanged')
    elif mode == 'engine':
        d = engine_record(); (REPO / 'ENGINE-INTEGRITY.json').write_text(json.dumps(d, indent=1, sort_keys=True) + '\n', encoding='utf-8')
        print(f'ENGINE-INTEGRITY.json: {len(d["files"])} engine files differ from the original import')
    else:
        rec = json.loads(path.read_text(encoding='utf-8')); out = check()
        n_mod = len(json.loads((REPO / 'ENGINE-INTEGRITY.json').read_text(encoding='utf-8'))['files']) if (REPO / 'ENGINE-INTEGRITY.json').exists() else 0
        print(f'{len(rec)} recorded at import; {n_mod} engine files changed with a record; '
              + ', '.join(f'{len(v)} {k}' for k, v in out.items()))
        for k, v in out.items():
            for f in v[:20]: print(f'  {k}: {f}')
        if out['engine_unrecorded']:
            print('An engine file changed without a record: state the change and its purpose in the commit message, '
                  'add it to docs/engine-changes.md, then run: python tools/provenance.py engine')
        sys.exit(1 if any(out.values()) else 0)


if __name__ == '__main__':
    main()
