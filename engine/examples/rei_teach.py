"""Teach REI a mechanism by a recorded, reversible migration (docs/INVENTION_ENGINE.md 32.3). The previous checkpoint
stays; REI's vocabulary, archive, observations and self-knowledge are carried unchanged.

Usage: python examples/rei_teach.py portfolio [--lineage lineage/rei]
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo.lineage import Lineage  # noqa: E402

LESSONS = {'portfolio': [('representation portfolio (29.4): up to three provisional bases per acquisition, at most three live, eviction by estimate', '1', 'examples/eh_robust.py acquire_k; examples/rei_live.py'),
                         ('usefulness-aware gate (29.4): re-acquire, excluding tried bases, when every live version is entered 3+ times with estimate < 1/2', '1', 'examples/rei_live.py')],
           'reasoning-interface': [('shared reasoning interface (40): raw search through peers scheduled-v1 and typed-v1 (row operators, corrected contracts, strict-v1) with the fixed split 0.5/0.5; structured episodes (objective, actions)', '1', 'exnihilo/reasoning.py; examples/rei_live.py')],
           'program-acquisition': [('first-class programs (43): program values and pg_ operators, transitive evaluation bounds', '1', 'exnihilo/programs.py'),
                                   ('anti-unification (44): least general patterns over rewrite pairs', '1', 'exnihilo/antiunify.py'),
                                   ('progressive evaluation (43.4): search on a sample of cases, re-score kept programs on all', '1', 'examples/transform_acquire.py'),
                                   ('bounded folds (45): e_fold0, e_reduce, e_scan0', '1', 'exnihilo/folds.py')],
           'recognition': [('contextual recognition (52, 56): reasoning peer contextual-v1 orders forward search by the newest non-archived recognition-prior entry (adj over parent, slot, child root; tiers 0/1/2, nothing unreachable); uniform when none', '1', 'exnihilo/guidance.py; exnihilo/reasoning.py'),
                           ('task-conditioned prior selector G3-count (52.6): OPTIONAL, NOT ENABLED (52.8: confident wrong picks on human-authored tasks; benefit not established)', '0', 'examples/guidance_g3.py')],
           'reasoning-best-d': [('numeric extension v1 (63): d_div, d_floor, e_fold2, e_fold2h', '1', 'exnihilo/numeric.py'),
                                ('language extension v2 (69.1, 69.2): e_mapi, e_mapw, e_filteri, e_filterw, e_scan2, e_scan2h, e_fix, and numeric sort d_nsort (the kernel sort is textual)', '1', 'exnihilo/positional.py'),
                                ('active semantic memory (61, 65): behavioural recall of verified executables, guarded composition, selective retention', '1', 'exnihilo/semantic_memory.py'),
                                ('MAC/FAC two-stage retrieval, peer macfac-v1 (SEMANTIC_COGNITION 4.2)', '1', 'exnihilo/macfac.py; exnihilo/reasoning.py'),
                                ('typed concept graph, peer conceptgraph-v1 (SEMANTIC_COGNITION 4.3); false-fit warning (SC-2)', '1', 'exnihilo/concept_graph.py; exnihilo/reasoning.py'),
                                ('scheduled-best-v1 (68): typed forward + backward witnesses + folds + numeric + library macros', '1', 'exnihilo/reasoning.py'),
                                ('goal-directed decomposition with dynamic body synthesis, peer decompose-v1 (69.9; COMP-1 supported: 156 vs 137 of 240, p=0.0019)', '1', 'exnihilo/decompose.py; exnihilo/reasoning.py'),
                                ('reasoning configuration rei-best-d-v1 (69.13, chosen by the fixed rule of PREREG_COMP1): plan macfac-v1 0.25, conceptgraph-v1 0.15, decompose-v1 0.60, first fit wins; in-stream memory on', '1', 'state[rei][reasoning]; examples/rei_console.py')],
           'memory-integrity': [('memory integrity (35.1): append-only hash-chained episodic store, nothing dropped; bounded active memory with a recorded retention rule (keep-first-v0)', '1', 'exnihilo/lineage.py')]}


CONFIG = {'reasoning-best-d': {'version': 'rei-best-d-v1', 'plan': [['macfac-v1', 0.25], ['conceptgraph-v1', 0.15], ['decompose-v1', 0.60]],
                                'mode': 'first', 'language': ['folds', 'numeric', 'positional-v2'], 'in_stream_memory': True,
                                'evidence': 'PREREG_COMP1.md; results/comp1-2026-12-07/analysis.json'}}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('lesson', choices=sorted(LESSONS)); ap.add_argument('--lineage', default=str(ROOT / 'lineage' / 'rei')); a = ap.parse_args()
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip(); lin = Lineage(a.lineage)

    def up(state):
        have = {x['mechanism'] for x in state['rei']['architecture']}
        for mech, ver, where in LESSONS[a.lesson]:
            if mech not in have: state['rei']['architecture'].append({'mechanism': mech, 'version': ver, 'commit': commit, 'note': where, 'at': None})
        if a.lesson in CONFIG: state['rei']['reasoning'] = dict(CONFIG[a.lesson], commit=commit)
        return state
    name = lin.migrate(up, 2, f'taught: {a.lesson} (commit {commit[:9]})'); print('migrated to', name)


if __name__ == '__main__':
    main()
