"""Expressibility audit of EXT-2 round 1 failures (docs/INVENTION_ENGINE.md 71.2; Astra's precondition before new mechanisms).

A stratified sample of round-1 evaluation tasks that every REI arm failed (development material; seed 7101, 3 per
family). For each, a hand-written program in REI's current language (canonical + folds + numeric + language v2) is
checked against all 32 cases, or the task is classified with the reason it cannot be written. Size = AST nodes.
Classes: expressible (then: reachable size?), blocked-semantics (eager conditionals, empty-list refusals, edge padding),
blocked-language (no closures / variables, no nested iteration over pairs or subsets, no grouping, no sort-by-key),
blocked-limits (constants, depth).
  python examples/expressibility_audit.py
"""
import contextlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import folds, numeric, positional, pulsar, strict, typed  # noqa: E402
from exnihilo.cosmos import dump, execute, size  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402

X = ['input']; H, L, M = ['d_head', X], ['d_last', X], ['d_nth', X, ['d_k1', X]]


def k(n): return [f'd_k{n}', X]


NINE = k(9)
C101 = ['add', ['d_mul', ['d_mul', ['d_k5', X], k(2)], ['d_mul', ['d_k5', X], k(2)]], k(1)]          # 101 from constants
EVEN_IDX = ['e_filteri', ['d_even', H], X]; ODD_IDX = ['e_filteri', ['d_even', ['add', H, k(1)]], X]

PROGRAMS = {
    'F03': ('expressible', ['e_fold0', ['d_max', ['pair', H, ['abs', L]]], X], 'fold from 0 handles the empty input'),
    'E23': ('expressible', ['sum', ['h_map', ['d_mul', X, X], EVEN_IDX]], ''),
    'F12': ('expressible', ['e_fold0', ['d_ifn', ['equal', L, H], ['add', H, k(1)], H], ['d_nsort', ['unique', X]]], 'mex by a fold over sorted distinct values'),
    'H28': ('expressible', ['sum', ['h_map', ['d_max', ['pair', ['subtract', X, k(2)], k(0)]], ['values', ['histogram', X]]]], ''),
    'G36': ('expressible', ['d_head', ['e_fold2', ['pair', ['d_max', ['pair', H, ['add', M, L]]], H], X]], 'two-number DP state'),
    'G04': ('expressible', ['concat', ['flatten', ['zip', ODD_IDX, EVEN_IDX]], ['d_drop', X, ['d_mul', k(2), ['d_floor', ['d_div', ['length', X], k(2)]]]]], 'no conditional needed'),
    'E05': ('expressible', ['concat', ['flatten', ['zip', ODD_IDX, EVEN_IDX]], ['d_drop', X, ['d_mul', k(2), ['d_floor', ['d_div', ['length', X], k(2)]]]]], 'same as G04'),
    'H06': ('expressible', ['d_mod', ['d_product', ['e_mapi', ['add', H, L], X]], C101], 'constant 101 needs 9 nodes'),
    'G20': ('blocked-semantics', ['d_ifl', ['equal', ['length', X], k(0)], X, ['e_scan2h', ['pair', ['d_max', X], L], X]],
            'running max: e_scan2h refuses [], and the eager d_ifl evaluates it on [] anyway'),
    'F27': ('blocked-semantics', ['e_fix', ['d_ifl', ['d_gt', ['length', ['h_filter', ['d_gt', k(0), X], X]], k(0)], ['d_init', X], X], X],
            'eager d_ifl evaluates d_init([]) ; also e_fix stops after 16 steps'),
    'F28': ('blocked-semantics', ['e_mapw', ['d_ifn', ['equal', H, M], ['d_mul', M, k(2)], M], X],
            'window pads the first element with itself, so it always looks equal to its predecessor'),
    'E31': ('blocked-semantics', None, 'Kadane needs state started from the first element (e_fold2h refuses []), guarded by an eager conditional'),
    'F33': ('blocked-language', None, 'compare each prefix sum with the total: a body cannot see a value computed outside it (no closures or variables)'),
    'F15': ('blocked-language', None, 'longest zero-sum block: needs iteration over pairs of positions'),
    'E33': ('blocked-language', None, 'index triples: nested iteration'),
    'H30': ('blocked-language', None, 'increasing triples: nested iteration'),
    'H34': ('blocked-language', None, 'subset search: no iteration over subsets'),
    'G18': ('blocked-language', None, 'inversions: iteration over pairs'),
    'H09': ('blocked-language', None, 'primality inside a body: no loop or range over numbers inside an element function'),
    'H08': ('blocked-language', None, 'gcd: no primitive; Euclid needs a loop inside a fold step (nested higher-order bodies are not in any pool)'),
    'G14': ('blocked-language', None, 'sort by a computed key: no sort-by-key'),
    'E09': ('blocked-language', None, 'run-length encoding: grouping'),
    'E12': ('blocked-language', None, 'blocks between zeros: grouping'),
    'G28': ('blocked-language', None, 'lengths of increasing runs: grouping'),
}


def main():
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); out = {}
    with folds.installed(), numeric.installed(), _ctx(g.state['substrate']), typed.installed(), strict.installed('strict-v1'), positional.installed():
        for tid, (cls, prog, why) in PROGRAMS.items():
            t = json.loads((ROOT / 'data' / 'ext2-round1' / 'evaluation' / f'{tid}.json').read_text()); cases = t['visible'] + t['hidden']
            res = None
            if prog is not None:
                ok = 0; err = None
                for c in cases:
                    try: ok += dump(execute(prog, list(c['input']), {})) == dump(c['output'])
                    except Exception as e: err = err or f'{type(e).__name__}: {e}'
                res = {'fits': ok, 'of': len(cases), 'first_error': err, 'size': size(prog)}
            out[tid] = {'class': cls, 'program': prog, 'why': why, 'check': res}
            print(f"{tid} {cls:18s} " + (f"{res['fits']}/{res['of']} size {res['size']}" + (f"  ({res['first_error'][:60]})" if res['first_error'] else '') if res else '') + f"  {why[:80]}")
    (ROOT / 'results' / 'expressibility-audit-2026-12-07.json').write_text(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
