"""COMPOSE-1b Stage B gate (docs/research/compose-1b-stageB-prereg.md). Derived from stage_b_gate_const.py:
CONST-1 Stage B gate: LANG-2b §5.2's rules (docs/research/lang-2b-prereg.md, adopted by const-1-proposal.md §6.III),
applied by MBX's own gate function (experiments/LANG-2b/stage_b_gate.py, unchanged) to the cascade outputs of one K arm.
Provenance is CONST-1's: a "constructed" solve is a const1-route solve (rec['const1']); "reuse" is a later hidden-valid
solve calling a memory or library entry derived from one (rec['reuse_const']). Also reports the CONST-specific counts:
const1-route solves and their hidden validity, programs stored expanded / skipped, library rejections (recorded only).

    py -3.12 -I stage_b_gate_const.py OUT_DIR[,OUT_DIR2] --arm K-SABC [--dev-streams N] [--out GATE.json]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'experiments' / 'LANG-2b'))
sys.path.insert(0, str(ROOT / 'experiments' / 'MBX-A0-S0-diagnostics'))
import stage_b_gate as G  # noqa: E402
import run as D  # noqa: E402


def as_induced(rows_by_stream):
    """CONST provenance mapped onto the gate's fields (copies; the files are not changed)."""
    out = {}
    for s, rs in rows_by_stream.items():
        out[s] = [dict(r, induced=bool(r.get('compose1')), reuse_induced=r.get('reuse_compose') or 0) if r.get('kind') == 'solve' else r
                  for r in rs]
    return out


def const_counts(rows_by_stream):
    """COMPOSE counts (the name is kept from the CONST-1 wrapper)."""
    from collections import Counter
    sol = [r for rs in rows_by_stream.values() for r in rs if r.get('kind') == 'solve']
    ses = [r for rs in rows_by_stream.values() for r in rs if r.get('kind') == 'session']
    k = [r for r in sol if r.get('compose1')]
    ctrl = Counter(); 
    for r in sol:
        if r['phase'] != 'learn' and r['level'] == 'control' and r['hidden_ok']:
            ctrl[r['si']] += 1
    return {'compose1 solves': len(k), 'compose1 hidden-valid': sum(bool(r['hidden_ok']) for r in k),
            'compose1 exam solves (hidden-valid)': sum(bool(r['hidden_ok']) for r in k if r['phase'] != 'learn'),
            'routes (how)': dict(Counter(r.get('compose_how') for r in k)),
            'library entries matching compose programs': sum(len(r.get('lib_compose_new') or []) for r in ses),
            'later hidden-valid reuse of compose knowledge': sum(bool(r.get('hidden_ok')) and (r.get('reuse_compose') or 0) > 0 for r in sol),
            'controls by session (pre-specified diagnostic)': [ctrl[i] for i in range(8)]}


def main():
    dirs = sys.argv[1].split(',')
    arm = D.opt('--arm', 'P-1b')
    A = G.rows_of(dirs, arm)
    arms = {'ARM': as_induced(A), 'B0': G.rows_of(dirs, 'FIXED'), 'B1': G.rows_of(dirs, 'B1'), 'B2X2': {}, 'B2X4': {}}
    n_dev = int(D.opt('--dev-streams', '0'))
    g = G.gate(arms, n_dev)
    g = {k.replace('induced', 'COMPOSE-stage'): v for k, v in g.items()}
    out = {'arm': arm, 'development streams completed (declared)': n_dev, **g, 'COMPOSE-1b counts': const_counts(A)}
    if D.opt('--out'):
        Path(D.opt('--out')).write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))


if __name__ == '__main__':
    main()
