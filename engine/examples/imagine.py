"""Imagination engine CLI: unbuilt capability combinations for an upcoming event (the engine imagines, an LLM renders).

  python examples/imagine.py --date 2027-02-12 [--domains health,safety] [--k 12] [--event treehacks-2026]

Prints, per domain, skeletons from the adjacent possible (two capabilities each established in the domain, never combined
anywhere) and exaptations (a pair proven elsewhere, never used in this domain), with growth of each technology.
Pipe the output to an LLM with the instruction at the bottom; then check its drafts with `idea_certify.py check`.
Uses only projects that ended before --date. Evidence and limits: PREREG_IMAGINE.md.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import imagination as I  # noqa: E402
from idea_judge import load  # noqa: E402
import idea_certify as C  # noqa: E402

RENDER = ("For each skeleton, invent one concrete hackathon project a team of 4 can demo in 36 hours: who the user is, the moment of "
          "friction it removes, how capability A and capability B work together (that combination is the novelty; do not drop either), "
          "and the demo. Keep the domain. Then run `idea_certify.py check` on your drafts and drop near-copies of earlier projects.")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--date', required=True); ap.add_argument('--domains', default='')
    ap.add_argument('--k', type=int, default=12)
    ap.add_argument('--event', default=None, help='certifier event whose top-hackathon data may be added (must end before --date)')
    a = ap.parse_args(); T = date.fromisoformat(a.date).toordinal()
    rows = [r for r in load() if r['n'] < T]
    if a.event: C.select(a.event); rows += [r for r in C.elite_rows() if r['n'] < T]
    h = I.History(rows, T)
    if a.event:   # the big corpus ends Jan 2025: measure growth within ONE source (top hackathons) so dates past it stay honest
        elite = [r for r in C.elite_rows() if r['n'] < T]
        if elite and max(r['n'] for r in elite) > max(r['n'] for r in rows if r not in elite): h.growth = I.History(elite, T).growth
    domains = [d for d in a.domains.split(',') if d] or list(I.DOMAINS)
    out = {}
    for d in domains:
        import random
        rng = random.Random(0)
        adj = I.generate_one(h, d, 'adjacent', a.k // 2, rng)
        ex = I.generate_one(h, d, 'exaptation', a.k - len(adj), rng, exclude=adj)
        out[d] = [{'skeleton': I.describe((d, x, y)), 'mechanism': kind,
                   'growth': {x: round(h.growth[x], 2), y: round(h.growth[y], 2)}} for kind, ps in (('adjacent', adj), ('exaptation', ex)) for x, y in ps]
    print(json.dumps({'cutoff': a.date, 'projects_seen': len(rows), 'ideas': out, 'render_instruction': RENDER}, indent=1))


if __name__ == '__main__':
    main()
