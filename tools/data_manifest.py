"""Build data/MANIFEST.json: every dataset, held-out set and model that REI's results depend on but that stays outside
git, with path, SHA-256, size, author/provenance, license and role. Only bytes are hashed; no item content is read into
the repository. Directories get a tree hash: SHA-256 over sorted lines "<relative path> <file sha256>".

    python tools/data_manifest.py          # rebuild (on the owner's machine, where the paths exist)
"""
import hashlib
import json
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
EXN = Path('D:/Repos/old/ex nihilo/ex nihilo')
EVAL = Path('D:/automata-eval')

ENTRIES = [
    # (id, path, role, author / provenance, license, in_git)
    ('babel-heldout-v1', EVAL / 'custodian/babel-heldout-v1.jsonl', 'custodian held-out (spent: BABEL-2, BABEL-4)',
     'Gemini, from lineages/rei2/research/rei2/babel/HELDOUT-BRIEF.md; saved by the owner; implementer never saw items',
     'owner-held evaluation data; model-provider terms apply; not for redistribution', False),
    ('massive-heldout-maths', EVAL / 'custodian/massive-heldout-maths-questions.jsonl', 'custodian held-out (REI II)',
     'owner-held selection', 'derived from MASSIVE (CC BY 4.0)', False),
    ('babel-train-deepseek-v1', EVAL / 'babel-train/external-deepseek-v1.jsonl', 'external training wording (BABEL-4 X)',
     'DeepSeek via free chat, run by the owner; 249 of 400 kept by blind ingest', 'owner-held; model-provider terms apply', False),
    ('clinc150-data-full', EVAL / 'rei2-v1/data/data_full.json', 'evaluation (CLINC halves A design / B held out by position)',
     'Larson et al. 2019, oos-eval repository commit 828f809', 'CC BY 3.0 (upstream README)', False),
    ('sgd', EVAL / 'rei2-v1/sgd', 'evaluation (dialogue state tracking)', 'Google Schema-Guided Dialogue', 'CC BY-SA 4.0', False),
    ('massive-1.1', EVAL / 'massive/massive-1.1.tar.gz', 'evaluation (MASSIVE en-US; design half odd ids)', 'Amazon MASSIVE 1.1', 'CC BY 4.0', False),
    ('minilm-onnx', EVAL / 'models/minilm-onnx-1110a24', 'model weights (NEURO-1 encoder; interface only)',
     'sentence-transformers/all-MiniLM-L6-v2, ONNX export at revision 1110a24', 'Apache-2.0', False),
    ('babel2-ft-verifier', EVAL / 'babel/ft-verifier', 'model weights (BABEL-2 verifier, fp32 and INT8)',
     'fine-tuned by the implementer from MiniLM on implementer-written data', 'derived from Apache-2.0 weights; owner-held', False),
    ('rule-list-functions', EXN / 'data/rule-list-functions', 'external benchmark (50 dev / 200 untouched eval tasks)',
     'Rule, Piantadosi, Tenenbaum via BIG-bench list_functions, commit ead529883f0c5ae137d30132d491ebf0a7d17d70',
     'Apache-2.0; canary string: never include in training corpora', False),
    ('exnihilo-external', EXN / 'data/external', 'independently authored families (sealed or spent)', 'Codex (isolated) per engine/research/sealed_hashes.json', 'owner-held', False),
    ('exnihilo-ext2', EXN / 'data/ext2', 'EXT-2 external material', 'Kimi (paid inference, 2026-12-07) per engine docs §69', 'owner-held; model-provider terms apply', False),
    ('exnihilo-competence', EXN / 'data/competence', 'competence seeds (untouched seed 6909 noted in §70)', 'engine generator', 'owner-held', False),
]
IN_GIT = [
    ('law-mine2', REPO / 'engine/results/law-mine2-2026-12-06', 'development material (ISO-1, §51)', 'mined by the engine (Ruler-style)', 'same as repository', True),
    ('ob2-laws', REPO / 'engine/results/ob2-factorial-2026-12-02/laws.json', 'development material (pilot 1, R0)', 'mined by COSMOS (OB2)', 'same as repository', True),
    ('rei-lineage', REPO / 'engine/lineage/rei', 'REI canonical lineage checkpoints 0000-0014', 'the organism; provenance inside', 'same as repository', True),
    ('sealed-hashes', REPO / 'engine/research/sealed_hashes.json', 'hashes of EX NIHILO sealed families', 'engine registry', 'same as repository', True),
]


def fhash(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def describe(path):
    if not path.exists(): return {'present': False}
    if path.is_file(): return {'present': True, 'kind': 'file', 'sha256': fhash(path), 'bytes': path.stat().st_size}
    files = sorted(f for f in path.rglob('*') if f.is_file() and '__pycache__' not in f.parts)
    lines = [f'{f.relative_to(path).as_posix()} {fhash(f)}' for f in files]
    return {'present': True, 'kind': 'directory', 'files': len(files), 'bytes': sum(f.stat().st_size for f in files),
            'tree_sha256': hashlib.sha256('\n'.join(lines).encode()).hexdigest()}


def main():
    out = {'built_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'note': 'paths outside git are on the owner machine; tree_sha256 = sha256 of sorted "<relpath> <sha256>" lines', 'entries': []}
    for i, p, role, author, lic, ing in ENTRIES + IN_GIT:
        shown = p.relative_to(REPO).as_posix() if ing else p.as_posix()
        out['entries'].append(dict(id=i, path=shown, role=role, author=author, license=lic, in_git=ing, **describe(p)))
    (REPO / 'data').mkdir(exist_ok=True)
    (REPO / 'data' / 'MANIFEST.json').write_text(json.dumps(out, indent=1) + '\n')
    for e in out['entries']: print(e['id'], e.get('present'), e.get('bytes'), (e.get('sha256') or e.get('tree_sha256') or '')[:16])


if __name__ == '__main__':
    main()
