"""Give REI a transferred recognition prior (docs/INVENTION_ENGINE.md section 56). Requires the 'recognition' lesson.

Fits the contextual grammar (exnihilo/guidance.py) on the experience corpus of a recognition run (programs fitting visible
cases in its experience phase) and registers it as vocabulary entry recN, kind recognition-prior, provenance transferred,
with the source file's sha256, the corpus size and the recorded scope. Commits one checkpoint.
  python examples/rei_recognition.py [--from results/guidance-r1-2026-12-06] [--lineage lineage/rei]
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import guidance  # noqa: E402
from exnihilo.lineage import Lineage, Mind  # noqa: E402

SCOPE = ('within-distribution gain on the CA2 generator: G2 106 and 108 of 160 against uniform 76 and 70 (52.2, 52.5), '
         'identical under strict-v1 (52.7); no transfer to human-authored Rule et al. tasks (14 against 16, 52.4); '
         'selection by task similarity not established (52.8)')


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--from', dest='src', default=str(ROOT / 'results' / 'guidance-r1-2026-12-06'))
    ap.add_argument('--lineage', default=str(ROOT / 'lineage' / 'rei')); a = ap.parse_args()
    lin = Lineage(a.lineage); parent = lin.head_name(); g = lin.current(); m = Mind(g)
    if not any(x['mechanism'].startswith('contextual recognition') for x in m.r['architecture']): sys.exit('REI has not been taught recognition')
    raw = (Path(a.src) / 'rows.jsonl').read_bytes()
    corpus = [r['found'] for r in map(json.loads, raw.decode().splitlines()) if r.get('phase') == 'experience' and r.get('found') is not None]
    adj = sorted([list(k) + [v] for k, v in guidance.fit_context(corpus).items()])
    n = sum(1 for k in m.r['vocabulary'] if k.startswith('rec')) + 1; eid = f'rec{n}'
    src = Path(a.src).resolve().relative_to(ROOT).as_posix() + '/rows.jsonl'
    m.add_entry(eid, 'recognition-prior', {'mechanism': 'contextual grammar (52)', 'adj': adj, 'corpus_programs': len(corpus), 'scope': SCOPE},
                'transferred', 'development', {'from': 'recognition experiment R1 (CA2 generator experience)', 'source': src,
                                               'sha256': hashlib.sha256(raw).hexdigest()})
    name = lin.commit(g, 'recognition-prior', {'entry': eid, 'provenance': 'transferred', 'corpus_programs': len(corpus), 'triples': len(adj)}, parent=parent)
    print(json.dumps({'checkpoint': name, 'entry': eid, 'corpus_programs': len(corpus), 'triples': len(adj)}))


if __name__ == '__main__':
    main()
