"""REI's birth (docs/INVENTION_ENGINE.md section 32). Run once; refuses if the lineage exists.

Checkpoint 0 is the Genesis that the EH2 experiments start from (the PROP-1 witness archive, admitted through EX-0
receiver checks: taught), with the mechanisms built so far recorded as taught architecture. Its vocabulary of acquired
representations is empty: experimental acquisitions are not imported; REI's own history starts here.

Usage: python examples/rei_birth.py [lineage/rei]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
from exnihilo.lineage import Lineage, Mind  # noqa: E402

TAUGHT = [('witness-archive (PROP-1, EX-0 admitted)', '1', 'exnihilo/witnesses.py'),
          ('representation phases with rank-halving time (eh_phases.halving)', '1', 'examples/eh_phases.py'),
          ('self-knowledge: success-count-v1, static-v0 rollback', '1', 'exnihilo/selfknowledge.py'),
          ('coordinate acquisition by exact description length (24.5)', '1', 'examples/eh_basis.py'),
          ('robust coordinate acquisition with exceptions (29.2)', '1', 'examples/eh_robust.py'),
          ('retention: set-greedy-v1, shortest-v0 rollback', '1', 'exnihilo/retention.py')]


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'lineage' / 'rei'
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    g = Genesis()
    for c in W.load_archive(): g.admit_witness(c)
    lin = Lineage.birth(path, g, note='birth: the EH2 experiments\' starting Genesis; acquired vocabulary empty')
    g2 = lin.current(); m = Mind(g2)
    for mech, ver, where in TAUGHT: m.teach(mech, ver, commit, note=where)
    name = lin.commit(g2, 'teach', {'mechanisms': [t[0] for t in TAUGHT], 'commit': commit}, parent=lin.head_name())
    print('REI born:', m.r['identity'], 'checkpoints', lin.checkpoints(), 'genesis state hash', g2.state_hash())


if __name__ == '__main__':
    main()
