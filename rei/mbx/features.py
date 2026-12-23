"""Observation encoding: the versioned 256-dimension feature registry (registry v0.2) and its extractors.

Blocks: task 0-63, candidate memory 64-127, task-memory relation 128-191, reasoning/context 192-223, validity
224-255. `REGISTRY` is the single source of truth: docs/research/mbx-ii-feature-schema.md tables are generated from it
(`python -m rei.mbx.features --markdown`). Every value is computed exactly (ints, Fractions), normalized by a fixed
rule, and converted to Q12 by round half away from zero. Undefined values are 0 and clear their group's validity bit.
No extractor executes a program: relation features use the outputs CTX recall already computed.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from typing import Optional

from rei.mbx.config import FEATURE_SCHEMA_VERSION
from rei.mbx.domains import integer_lists as D
from rei.mbx.fixedpoint import cnt, q12, rank_score, sclip
from rei.mbx.types import FAIL, Candidate, LearnerTask, MemoryRecord, ReasoningObservation, canon

N_FEATURES = 256
TASK, MEMORY, RELATION, CONTEXT, VALIDITY = range(0, 64), range(64, 128), range(128, 192), range(192, 224), range(224, 256)


@dataclass(frozen=True)
class Spec:
    idx: int
    name: str
    norm: str            # bit | frac | sclip | cnt | rank | reserved
    const: int = 0       # cnt constant
    valid: Optional[int] = None   # validity bit governing this feature (None: always defined when computed)
    text: str = ''


_R = []


def _f(idx, name, norm, text, const=0, valid=None):
    _R.append(Spec(idx, name, norm, const, valid, text))


# ---- task block (0-63): visible cases only ---------------------------------------------------------------------------
_f(0, 'in_kind_list', 'bit', 'all inputs are lists')
_f(1, 'in_kind_number', 'bit', 'all inputs are numbers (booleans excluded)')
_f(2, 'in_kind_other', 'bit', 'neither of the above')
_f(3, 'out_kind_list', 'bit', 'all outputs are lists')
_f(4, 'out_kind_number', 'bit', 'all outputs are numbers (booleans excluded)')
_f(5, 'out_kind_bool', 'bit', 'all outputs are booleans')
_f(6, 'out_kind_other', 'bit', 'none of the above')
_f(7, 'n_cases', 'cnt', 'number of visible cases', 4)
for i, (nm, txt) in enumerate([('in_len_min', 'min input length'), ('in_len_mean', 'mean input length'),
                               ('in_len_max', 'max input length')]):
    _f(8 + i, nm, 'cnt', txt + ' (all inputs lists)', 8, 224)
for i, (nm, txt) in enumerate([('out_len_min', 'min output length'), ('out_len_mean', 'mean output length'),
                               ('out_len_max', 'max output length')]):
    _f(11 + i, nm, 'cnt', txt + ' (all outputs lists)', 8, 224)
LIST_PREDS = [  # (idx, name, predicate, text)
    (14, 'len_eq', D.p_len_eq, 'frac |y| = |x|'), (15, 'len_lt', D.p_len_lt, 'frac |y| < |x|'),
    (16, 'len_gt', D.p_len_gt, 'frac |y| > |x|'),
    (20, 'in_sorted', D.p_in_sorted, 'frac input non-decreasing (numeric, length >= 2)'),
    (21, 'out_sorted', D.p_out_sorted, 'frac output non-decreasing'), (22, 'in_desc', D.p_in_desc, 'frac input non-increasing'),
    (23, 'out_desc', D.p_out_desc, 'frac output non-increasing'), (24, 'out_unique', D.p_out_unique, 'frac output has no duplicates'),
    (25, 'dup_preserved', D.p_dup_preserved, 'frac every element shared by x and y has equal multiplicity (defined when they share one)'),
    (26, 'out_subseq_in', D.p_out_subseq_in, 'frac y is a subsequence of x'),
    (27, 'in_subseq_out', D.p_in_subseq_out, 'frac x is a subsequence of y'), (28, 'reverse', D.p_reverse, 'frac y = reverse(x)'),
    (29, 'perm', D.p_perm, 'frac multiset(y) = multiset(x)'), (30, 'multisubset', D.p_multisubset, 'frac multiset(y) within multiset(x)'),
    (31, 'subset', D.p_subset, 'frac set(y) within set(x)'), (32, 'new_elems', D.p_new_elems, 'frac y has an element not in x'),
    (33, 'all_new', D.p_all_new, 'frac y non-empty and disjoint from x'), (34, 'prefix', D.p_prefix, 'frac y is a prefix of x'),
    (35, 'suffix', D.p_suffix, 'frac y is a suffix of x'), (36, 'head_agree', D.p_head_agree, 'frac y[0] = x[0] (both non-empty)'),
    (37, 'last_agree', D.p_last_agree, 'frac y[-1] = x[-1] (both non-empty)'),
]
for idx, nm, _, txt in LIST_PREDS:
    _f(idx, nm, 'frac', txt, valid=227 if idx in (20, 21, 22, 23) else 224)
_f(17, 'len_ratio', 'sclip', 'mean (|y| - |x|) / max(|x|, 1) over list cases', valid=224)
_f(18, 'any_empty_in', 'bit', 'some list input is empty', valid=224)
_f(19, 'any_empty_out', 'bit', 'some list output is empty', valid=224)
_f(38, 'pos_agree', 'frac', 'mean (# positions with x_i = y_i) / max(|x|, |y|, 1)', valid=224)
_f(39, 'in_mag', 'cnt', 'mean |v| over numeric input elements', 10, 225)
_f(40, 'out_mag', 'cnt', 'mean |v| over numeric output elements', 10, 226)
for i, (nm, txt, vb) in enumerate([('in_pos', 'input elements > 0', 225), ('in_neg', 'input elements < 0', 225),
                                    ('in_zero', 'input elements = 0', 225), ('out_pos', 'output elements > 0', 226),
                                    ('out_neg', 'output elements < 0', 226), ('out_zero', 'output elements = 0', 226)]):
    _f(41 + i, nm, 'frac', 'fraction of numeric ' + txt, valid=vb)
_f(47, 'in_even', 'frac', 'fraction of integer input elements that are even', valid=225)
_f(48, 'out_even', 'frac', 'fraction of integer output elements that are even', valid=226)
NUM_PREDS = [
    (49, 'sum_preserved', D.p_sum_preserved, 'frac sum(y) = sum(x) (numeric lists)', 229),
    (50, 'num_eq_sum', D.p_int_eq_sum, 'frac numeric y = sum(x)', 228), (51, 'num_eq_max', D.p_int_eq_max, 'frac y = max(x)', 228),
    (52, 'num_eq_min', D.p_int_eq_min, 'frac y = min(x)', 228), (53, 'num_eq_len', D.p_int_eq_len, 'frac y = |x|', 228),
    (54, 'num_in_x', D.p_int_in_x, 'frac y is an element of x', 228),
    (55, 'elem_offset', D.p_elem_offset, 'frac equal-length numeric lists with constant y_i - x_i', 229),
    (57, 'elem_ge', D.p_elem_ge, 'frac equal-length numeric lists with y_i >= x_i', 229),
    (58, 'elem_le', D.p_elem_le, 'frac equal-length numeric lists with y_i <= x_i', 229),
    (59, 'max_kept', D.p_max_kept, 'frac max(y) = max(x) (non-empty numeric lists)', 231),
    (60, 'min_kept', D.p_min_kept, 'frac min(y) = min(x)', 231),
]
for idx, nm, _, txt, vb in NUM_PREDS:
    _f(idx, nm, 'frac', txt, valid=vb)
_f(56, 'affine_all', 'bit', 'one rational (a, b) with y_i = a x_i + b fits every element of every equal-length numeric case; undefined (degenerate) with < 2 distinct x values', valid=230)
_f(61, 'len_rel_consistent', 'bit', 'the same class among {eq, lt, gt} in every case (all lists)', valid=224)
_f(62, 'num_rel_consistent', 'bit', 'elem_offset holds in all defined cases or in none', valid=229)
_f(63, 'conditional_hint', 'frac', 'number of the 21 list predicates (14-16, 20-37) holding in some but not all defined cases, / 21', valid=224)

# ---- memory block (64-127) ------------------------------------------------------------------------------------------
_f(64, 'm_in_list', 'bit', 'origin inputs are all lists', valid=235)
_f(65, 'm_out_list', 'bit', 'origin outputs are all lists', valid=235)
_f(66, 'm_out_number', 'bit', 'origin outputs are all numbers', valid=235)
_f(67, 'm_out_other', 'bit', 'origin outputs otherwise', valid=235)
_f(68, 'ast_size', 'cnt', 'nodes of the program (input variable included)', 8)
_f(69, 'expanded_size', 'cnt', 'nodes with private dependencies inlined (undefined if > 512 or cyclic)', 24, 232)
_f(70, 'depth', 'cnt', 'maximum nesting depth', 4)
_f(71, 'n_private_deps', 'cnt', 'size of the private dependency closure', 2)
_f(72, 'n_named_calls', 'cnt', 'nodes calling a named entry (library, memory or private dependency)', 2)
_f(73, 'has_higher_order', 'bit', 'uses a higher-order operator (h_map, h_filter, positional e_*)')
_f(74, 'has_conditional', 'bit', 'uses d_ifl or d_ifn')
for c, nm in enumerate(D.CATEGORY_NAMES):
    _f(75 + c, 'op_' + nm, 'frac', f'fraction of program nodes in operator category "{nm}"')
_f(99, 'act_count', 'cnt', 'times this memory filled the learned slot in a resolved learning decision (this REI)', 4)
_f(100, 'use_count', 'cnt', 'of those, times its operator appeared in the accepted program', 2)
_f(101, 'recall_reuse', 'cnt', 'exact-fit recall hits reported for this memory', 2)
_f(102, 'use_rate', 'frac', '(use_count + 1) / (act_count + 2)')
_f(103, 'exec_cost', 'cnt', 'mean charged visits per recall execution (when reported)', 64, 233)
_f(104, 'exec_fail_rate', 'frac', 'fraction of reported recall executions that failed', valid=233)
_f(105, 'age_steps', 'cnt', 'logical experience steps since storage', 50, 234)
_f(106, 'sessions_since', 'cnt', 'session boundaries since storage', 2, 234)
_f(107, 'evidence_cases', 'cnt', 'number of cases it was verified on', 4)
_f(108, 'via_deduce', 'bit', 'stored from a deduce solution')
_f(109, 'via_bidir', 'bit', 'stored from a bidir solution')
_f(110, 'via_reibest', 'bit', 'stored from a REI-best peer solution')
_f(111, 'via_other', 'bit', 'stored from another or unknown route')
_f(112, 'built_on_memory', 'bit', 'its program calls a memory operator (d_m...)')
for i, (src, nm) in enumerate([(14, 'origin_len_eq'), (29, 'origin_perm'), (31, 'origin_subset'), (32, 'origin_new'),
                               (21, 'origin_out_sorted'), (4, 'origin_out_number')]):
    _f(113 + i, nm, 'frac', f'task feature {src} computed on the origin cases', valid=235)

# ---- relation block (128-191): recall outputs o_j = a(x_j) ----------------------------------------------------------
_f(128, 'ctx_similarity', 'frac', 'mean similarity(o_j, y_j), exact rational recomputation of the engine formula (failed case: 0); CTX\'s float ranking is not recomputed')
_f(129, 'shortlist_rank', 'rank', '1 - r/(N-1) for CTX shortlist rank r of N')
_f(130, 'exec_success', 'frac', 'fraction of cases executed without failure (STRUCTURALLY 1 on CTX shortlists, which drop failing memories)')
_f(131, 'exact_cases', 'frac', 'fraction of cases with o_j = y_j')
_f(132, 'out_len_rel', 'sclip', 'mean (|o| - |y|)/max(|y|, 1) over list cases', valid=238)
_f(133, 'kind_compatible', 'frac', 'fraction of cases with kind(o) = kind(y)')
_f(134, 'one_step', 'frac', 'rei.solver.Rei.one_step(o, y) / 3 (0, 1/6, 1/3 or 1)')
AGREE = [p for p in LIST_PREDS] + [p[:4] for p in NUM_PREDS if p[0] in (49, 55, 57, 58, 59)]
assert len(AGREE) == 26
for i, (src, nm, _, _) in enumerate(AGREE):
    _f(135 + i, 'agree_' + nm, 'frac', f'fraction of cases where predicate {src} agrees on (x, o) and (x, y), over cases where both are defined', valid=237)
_f(161, 'y_selectable_from_o', 'frac', 'fraction of list cases with multiset(y) within multiset(o): relational evidence that y could be selected from o, NOT proof of usefulness', valid=238)
_f(162, 'o_elements_in_y', 'frac', 'fraction of list cases with set(o) within set(y)', valid=238)
_f(163, 'o_len_eq_y', 'frac', 'fraction of list cases with |o| = |y|', valid=238)
_f(164, 'sim_gain', 'sclip', 'mean over executed cases of similarity(o, y) - similarity(x, y)', valid=242)
_f(165, 'exec_cost_visible', 'cnt', 'charged visits of recall\'s runs on these inputs, per case (when reported)', 64, 239)
_f(166, 'any_failure', 'bit', 'some case failed to execute (STRUCTURALLY 0 on CTX shortlists)')
_f(168, 'kind_mismatch', 'bit', 'some executed case has kind(o) != kind(y)')
_f(169, 'same_session', 'bit', 'stored in the current session (boundary signal; never context identity)', valid=245)
_f(170, 'origin_distance', 'frac', 'Hamming distance of binarized (>= 1/2) list predicates between origin cases and this task, over predicates defined on both', valid=235)
_f(171, 'anchor_shared_category_fraction', 'frac', 'fraction of the anchors sharing an operator category (other than input and constant) with this memory: structural overlap, not established complementarity', valid=240)
_f(172, 'anchor_output_redundancy', 'frac', 'max over anchors of the fraction of executed cases where o equals the anchor\'s output', valid=240)
_f(173, 'anchor_dependency', 'bit', 'this memory calls an anchor or an anchor calls it (operator names, transitively through private deps)', valid=240)
_f(174, 'scope_rank', 'rank', '1 - r/(S-1) for rank r among the S in-scope executable memories', valid=246)
_f(175, 'anchor_output_novelty', 'frac', 'fraction of executed cases where o differs from every anchor\'s output (structural complementarity evidence)', valid=240)
_f(176, 'exact_gain_over_anchors', 'frac', 'fraction of cases where o = y and no anchor output = y', valid=240)
_f(177, 'element_coverage_gain', 'frac', 'mean over list cases of |(y within o) minus (y within anchor outputs)| / |y|', valid=244)

# ---- reasoning / context block (192-223) ----------------------------------------------------------------------------
_f(192, 'budget_left', 'frac', 'remaining fraction of the task allowance after recall', valid=243)
_f(193, 'n_searchable', 'cnt', 'searchable operators (vocabulary + anchors)', 16, 247)
_f(194, 'n_private', 'cnt', 'privately executable dependencies of vocabulary and anchors', 16, 247)
_f(195, 'n_eligible', 'cnt', 'eligible learned-slot candidates', 8)
_f(196, 'slots_filled', 'frac', 'already selected slots / 4')
_f(197, 'anchors_sim_mean', 'frac', 'mean exact ctx_similarity of the anchors', valid=240)
_f(198, 'anchors_sim_max', 'frac', 'max exact ctx_similarity of the anchors', valid=240)
_f(199, 'anchors_size_mean', 'cnt', 'mean program nodes of the anchors', 8, 240)
for i, v in enumerate(('deduce', 'bidir', 'reibest', 'recall')):
    _f(200 + i, 'recent_via_' + v, 'frac', f'fraction of the last 20 resolved learning events accepted via {v}', valid=241)
_f(204, 'recent_fail_rate', 'frac', 'fraction of the last 20 resolved learning events without an accepted program', valid=241)
_f(205, 'recent_slot_use', 'frac', 'fraction of the last 20 resolved learning events whose learned-slot memory was used', valid=241)
_f(206, 'session_position', 'cnt', 'learning-phase tasks so far in this session', 20, 248)
_f(207, 'sessions_elapsed', 'cnt', 'session boundaries observed by this REI', 4, 248)

# ---- validity bits (224-255) ----------------------------------------------------------------------------------------
VALIDITY_TEXT = {
    224: 'all visible inputs and outputs are lists', 225: 'some numeric element in list inputs',
    226: 'some numeric element in list outputs', 227: 'some sortedness predicate defined (numeric lists, length >= 2)',
    228: 'some numeric-output relation defined', 229: 'some equal-length numeric case (or numeric lists for sum)',
    230: 'affine relation non-degenerate (>= 2 distinct x values)', 231: 'non-empty numeric lists on both sides',
    232: 'expanded size computable', 233: 'recall execution history reported for this memory',
    234: 'memory age known', 235: 'origin cases stored', 236: 'at least one case executed',
    237: 'some agreement predicate defined', 238: 'some case with list o and list y', 239: 'visible execution cost reported',
    240: 'anchors present', 241: 'at least 5 resolved learning events in history', 242: 'similarity gain defined',
    243: 'remaining budget known', 244: 'element coverage gain defined', 245: 'session membership known',
    246: 'scope rank known', 247: 'operator counts known', 248: 'session position known',
}
for b, txt in VALIDITY_TEXT.items():
    _f(b, 'valid_' + str(b), 'bit', txt)

_named = {s.idx for s in _R}
for i in range(N_FEATURES):
    if i not in _named:
        _R.append(Spec(i, f'reserved_{i}', 'reserved', text='reserved (always 0)'))
REGISTRY = tuple(sorted(_R, key=lambda s: s.idx))
BY_IDX = {s.idx: s for s in REGISTRY}
assert len(REGISTRY) == N_FEATURES and len({s.name for s in REGISTRY}) == N_FEATURES
STRUCTURALLY_DEGENERATE_ON_SHORTLIST = (130, 166, 236)   # executable-shortlist filtering makes these constant


def normalize(spec: Spec, raw) -> Optional[Fraction]:
    if raw is None:
        return None
    if spec.norm == 'bit':
        return Fraction(int(bool(raw)))
    if spec.norm in ('frac', 'rank'):
        v = Fraction(raw)
        if not 0 <= v <= 1:
            raise ValueError(f'{spec.name}: {v} outside [0, 1]')
        return v
    if spec.norm == 'sclip':
        return sclip(Fraction(raw))
    if spec.norm == 'cnt':
        return cnt(raw, spec.const)
    raise ValueError(f'{spec.name}: reserved feature given a value')


# ---- extractors ------------------------------------------------------------------------------------------------------

def _mean(vals):
    vals = [v for v in vals if v is not None]
    return (sum(vals, Fraction(0)) / len(vals)) if vals else None


def _numeric_elems(vals):
    return [e for v in vals if D.is_list(v) for e in v if D.is_num(e)]


def task_block(task: LearnerTask) -> dict:
    """idx -> raw value (None: undefined) for 0-63, plus task validity bits."""
    xs = [x for x, _ in task.cases]
    ys = [y for _, y in task.cases]
    cases = task.cases
    r = {}
    all_in_list, all_out_list = all(D.is_list(x) for x in xs), all(D.is_list(y) for y in ys)
    r[0], r[1] = all_in_list, all(D.is_num(x) for x in xs)
    r[2] = not (r[0] or r[1])
    r[3], r[4], r[5] = all_out_list, all(D.is_num(y) for y in ys), all(type(y) is bool for y in ys)
    r[6] = not (r[3] or r[4] or r[5])
    r[7] = len(cases)
    if all_in_list and xs:
        ls = [len(x) for x in xs]
        r[8], r[9], r[10] = min(ls), Fraction(sum(ls), len(ls)), max(ls)
    if all_out_list and ys:
        ls = [len(y) for y in ys]
        r[11], r[12], r[13] = min(ls), Fraction(sum(ls), len(ls)), max(ls)
    for idx, _, pred, _ in LIST_PREDS:
        r[idx] = D.frac_true(cases, pred)
    lc = [(x, y) for x, y in cases if D.is_list(x) and D.is_list(y)]
    if lc:
        r[17] = _mean([Fraction(len(y) - len(x), max(len(x), 1)) for x, y in lc])
        r[38] = _mean([D.pos_agree(x, y) for x, y in lc])
    if any(D.is_list(x) for x in xs):
        r[18] = any(D.is_list(x) and len(x) == 0 for x in xs)
    if any(D.is_list(y) for y in ys):
        r[19] = any(D.is_list(y) and len(y) == 0 for y in ys)
    for base, vals in ((39, xs), (40, ys)):
        el = _numeric_elems(vals)
        if el:
            r[base] = _mean([abs(Fraction(e)) for e in el])
    for base, vals in ((41, xs), (44, ys)):
        el = _numeric_elems(vals)
        if el:
            r[base] = Fraction(sum(e > 0 for e in el), len(el))
            r[base + 1] = Fraction(sum(e < 0 for e in el), len(el))
            r[base + 2] = Fraction(sum(e == 0 for e in el), len(el))
    for idx, vals in ((47, xs), (48, ys)):
        ints = [e for e in _numeric_elems(vals) if D.is_int(e)]
        if ints:
            r[idx] = Fraction(sum(e % 2 == 0 for e in ints), len(ints))
    for idx, _, pred, _, _ in NUM_PREDS:
        r[idx] = D.frac_true(cases, pred)
    r[56] = D.affine_all(cases)
    if all_in_list and all_out_list and cases:
        cls = {(len(y) > len(x)) - (len(y) < len(x)) for x, y in cases}
        r[61] = len(cls) == 1
    offs = [D.p_elem_offset(x, y) for x, y in cases]
    offs = [v for v in offs if v is not None]
    if offs:
        r[62] = all(offs) or not any(offs)
    fr = [r.get(idx) for idx, _, _, _ in LIST_PREDS]
    if any(v is not None for v in fr):
        r[63] = Fraction(sum(v is not None and 0 < v < 1 for v in fr), len(LIST_PREDS))
    v = {224: all_in_list and all_out_list and bool(cases), 225: bool(_numeric_elems(xs)), 226: bool(_numeric_elems(ys)),
         227: any(r.get(i) is not None for i in (20, 21, 22, 23)), 228: any(r.get(i) is not None for i in (50, 51, 52, 53, 54)),
         229: any(r.get(i) is not None for i in (49, 55, 57, 58)), 230: r.get(56) is not None, 231: r.get(59) is not None}
    return {**r, **{b: bool(x) for b, x in v.items()}}


def _binarized_preds(cases):
    out = {}
    for idx, _, pred, _ in LIST_PREDS:
        f = D.frac_true(cases, pred)
        if f is not None:
            out[idx] = f >= Fraction(1, 2)
    return out


def memory_block(rec: MemoryRecord, counters=None) -> dict:
    """idx -> raw value for 64-127 plus memory validity bits. counters: (act, use, recall_reuse, cost_sum, cost_n,
    fail_n) kept by MBX for this memory (None: all zero)."""
    act, use, reuse, cost_sum, cost_n, fail_n = counters or (0, 0, 0, 0, 0, 0)
    r = {}
    p = rec.program
    deps = dict(rec.deps)
    if rec.cases:
        ins = [x for x, _ in rec.cases]
        outs = [y for _, y in rec.cases]
        r[64], r[65], r[66] = all(D.is_list(x) for x in ins), all(D.is_list(y) for y in outs), all(D.is_num(y) for y in outs)
        r[67] = not (r[65] or r[66])
        tb = task_block(LearnerTask(rec.cases))
        for i, src in enumerate((14, 29, 31, 32, 21, 4)):
            r[113 + i] = Fraction(int(tb[src])) if src == 4 else tb.get(src)
    allnodes = D.nodes(p)
    ops = [q[0] for q in allnodes]
    r[68] = len(allnodes)
    r[69] = D.expanded_size(p, deps)
    r[70] = D.depth(p)
    r[71] = len(deps)
    r[72] = sum(1 for o in ops if o in deps or D._is_lib(o) or D._is_mem(o))
    r[73] = any(o in D.HIGHER for o in ops)
    r[74] = any(o in ('d_ifl', 'd_ifn') for o in ops)
    cats = Counter(D.category(o) for o in ops)
    for c in range(len(D.CATEGORY_NAMES)):
        r[75 + c] = Fraction(cats.get(c, 0), len(ops)) if ops else Fraction(0)
    r[99], r[100], r[101] = act, use, reuse
    r[102] = Fraction(use + 1, act + 2)
    if cost_n:
        r[103] = Fraction(cost_sum, cost_n)
        r[104] = Fraction(fail_n, cost_n)
    if rec.age_steps is not None:
        r[105] = rec.age_steps
    if rec.sessions_since is not None:
        r[106] = rec.sessions_since
    r[107] = len(rec.cases)
    via = rec.via
    r[108], r[109] = via == 'deduce', via == 'bidir'
    r[110] = via not in (None, 'deduce', 'bidir', 'recall')
    r[111] = via in (None, 'recall')
    r[112] = any(D._is_mem(o) for o in ops)
    v = {232: r[69] is not None, 233: bool(cost_n), 234: rec.age_steps is not None or rec.sessions_since is not None,
         235: bool(rec.cases)}
    return {**r, **v}


def _names_closure(rec: MemoryRecord):
    names = set(D.ops_of(rec.program))
    for _, body in rec.deps:
        names |= set(D.ops_of(body))
    return names | {n for n, _ in rec.deps}


def relation_block(task: LearnerTask, cand: Candidate, anchors=()) -> dict:
    cases = task.cases
    xs = [x for x, _ in cases]
    ys = [y for _, y in cases]
    os_ = list(cand.outputs)
    n = len(cases)
    ex = [j for j in range(n) if os_[j] is not FAIL]
    r = {}
    r[128] = sum((D.similarity_exact(os_[j], ys[j]) for j in ex), Fraction(0)) / n if n else None
    r[129] = rank_score(cand.shortlist_rank, cand.shortlist_size)
    r[130] = Fraction(len(ex), n) if n else None
    r[131] = Fraction(sum(canon(os_[j]) == canon(ys[j]) for j in ex), n) if n else None
    lc = [j for j in ex if D.is_list(os_[j]) and D.is_list(ys[j])]
    if lc:
        r[132] = _mean([Fraction(len(os_[j]) - len(ys[j]), max(len(ys[j]), 1)) for j in lc])
        r[161] = Fraction(sum(all(D.ms(os_[j])[k] >= c for k, c in D.ms(ys[j]).items()) for j in lc), len(lc))
        r[162] = Fraction(sum(set(D.ms(os_[j])) <= set(D.ms(ys[j])) for j in lc), len(lc))
        r[163] = Fraction(sum(len(os_[j]) == len(ys[j]) for j in lc), len(lc))
    r[133] = Fraction(sum(D.kind(os_[j]) == D.kind(ys[j]) for j in ex), n) if n else None
    r[134] = (D.one_step(os_, ys) / 3) if len(ex) == n and n else Fraction(0)
    any_agree = False
    for i, (src, _, pred, _) in enumerate(AGREE):
        vals = []
        for j in ex:
            a, b = pred(xs[j], os_[j]), pred(xs[j], ys[j])
            if a is not None and b is not None:
                vals.append(a == b)
        if vals:
            r[135 + i] = Fraction(sum(vals), len(vals))
            any_agree = True
    if ex:
        r[164] = _mean([D.similarity_exact(os_[j], ys[j]) - D.similarity_exact(xs[j], ys[j]) for j in ex])
    if cand.exec_cost_visible is not None and n:
        r[165] = Fraction(cand.exec_cost_visible, n)
    r[166] = len(ex) < n
    r[168] = any(D.kind(os_[j]) != D.kind(ys[j]) for j in ex)
    if cand.record.same_session is not None:
        r[169] = cand.record.same_session
    if cand.record.cases:
        a, b = _binarized_preds(cand.record.cases), _binarized_preds(cases)
        common = sorted(set(a) & set(b))
        if common:
            r[170] = Fraction(sum(a[i] != b[i] for i in common), len(common))
    if cand.scope_rank is not None and cand.scope_size:
        r[174] = rank_score(cand.scope_rank, cand.scope_size)
    cov = None
    if anchors:
        mine = {D.category(o) for o in D.ops_of(cand.record.program)} - {D.CATEGORY_NAMES.index('input'), D.CATEGORY_NAMES.index('constant')}
        shared = [bool(mine & {D.category(o) for o in D.ops_of(a.record.program)}) for a in anchors]
        r[171] = Fraction(sum(shared), len(anchors))
        red = []
        for a in anchors:
            both = [j for j in ex if a.outputs[j] is not FAIL]
            red.append(Fraction(sum(canon(os_[j]) == canon(a.outputs[j]) for j in both), len(both)) if both else Fraction(0))
        r[172] = max(red)
        mine_names = _names_closure(cand.record)
        r[173] = any(a.record.op_name in mine_names or cand.record.op_name in _names_closure(a.record) for a in anchors)
        if ex:
            r[175] = Fraction(sum(all(a.outputs[j] is FAIL or canon(os_[j]) != canon(a.outputs[j]) for a in anchors) for j in ex), len(ex))
        r[176] = Fraction(sum(canon(os_[j]) == canon(ys[j]) and not any(a.outputs[j] is not FAIL and canon(a.outputs[j]) == canon(ys[j]) for a in anchors) for j in ex), n) if n else None
        gains = []
        for j in lc:
            if not ys[j]:
                continue
            my = D.ms(ys[j])
            got = my & D.ms(os_[j])
            covered = Counter()
            for a in anchors:
                if a.outputs[j] is not FAIL and D.is_list(a.outputs[j]):
                    covered |= my & D.ms(a.outputs[j])
            gains.append(Fraction(sum((got - covered).values()), len(ys[j])))
        if gains:
            cov = _mean(gains)
            r[177] = cov
    v = {236: bool(ex), 237: any_agree, 238: bool(lc), 239: cand.exec_cost_visible is not None, 240: bool(anchors),
         242: bool(ex), 244: cov is not None, 245: cand.record.same_session is not None,
         246: cand.scope_rank is not None and bool(cand.scope_size)}
    return {**r, **v}


def context_block(task: LearnerTask, anchors, n_eligible: int, reasoning: Optional[ReasoningObservation], history,
                  slots: int = 4) -> dict:
    """history: sequence of (accepted, via, slot_used) for the last resolved learning events (oldest first)."""
    reasoning = reasoning or ReasoningObservation()
    r = {}
    if reasoning.budget_left is not None:
        r[192] = Fraction(reasoning.budget_left)
    if reasoning.n_searchable is not None:
        r[193] = reasoning.n_searchable
    if reasoning.n_private is not None:
        r[194] = reasoning.n_private
    r[195] = n_eligible
    r[196] = Fraction(len(anchors), slots)
    if anchors:
        sims = [sum((D.similarity_exact(o, y) for o, (_, y) in zip(a.outputs, task.cases) if o is not FAIL), Fraction(0)) / max(len(task.cases), 1) for a in anchors]
        r[197], r[198] = sum(sims, Fraction(0)) / len(sims), max(sims)
        r[199] = Fraction(sum(len(D.nodes(a.record.program)) for a in anchors), len(anchors))
    h = list(history)
    if h:
        acc = [e for e in h if e[0]]
        for i, v in enumerate(('deduce', 'bidir', 'reibest', 'recall')):
            r[200 + i] = Fraction(sum(_route(e[1]) == v for e in acc), len(h))
        r[204] = Fraction(sum(not e[0] for e in h), len(h))
        r[205] = Fraction(sum(bool(e[2]) for e in h), len(h))
    if reasoning.session_position is not None:
        r[206] = reasoning.session_position
    if reasoning.sessions_elapsed is not None:
        r[207] = reasoning.sessions_elapsed
    v = {241: len(h) >= 5, 243: reasoning.budget_left is not None,
         247: reasoning.n_searchable is not None and reasoning.n_private is not None,
         248: reasoning.session_position is not None and reasoning.sessions_elapsed is not None}
    return {**r, **v}


def _route(via):
    if via in ('deduce', 'bidir', 'recall'):
        return via
    return 'reibest' if via else None


def to_vector(*blocks) -> list:
    """Assemble raw block values into the Q12 vector (undefined -> 0; validity bits as given)."""
    raw = {}
    for b in blocks:
        raw.update(b)
    vec = [0] * N_FEATURES
    for idx, val in raw.items():
        spec = BY_IDX[idx]
        if spec.norm == 'reserved':
            continue
        if spec.valid is not None and not raw.get(spec.valid, False):
            continue                                  # group undefined: the feature stays 0
        nv = normalize(spec, val)
        if nv is not None:
            vec[idx] = q12(nv)
    return vec


# Per-case evaluation counts of each block (the number of predicate / statistic evaluations the extractors above
# perform for one case); each evaluation is charged the elements it scans. Update together with the extractors.
TASK_EVALS_PER_CASE = 48          # 21 list predicates, 11 numeric predicates, 16 kind/length/statistic passes
RELATION_EVALS_PER_CASE = 64      # 26 agreement predicates on (x, o) and (x, y), 12 relation statistics
ANCHOR_EVALS_PER_CASE = 4         # redundancy, novelty, exact gain, coverage gain per anchor
STRUCTURE_PASSES = 8              # node, depth, operator, category, call, expansion and closure passes


def _size(v):
    return (len(v) if D.is_list(v) else 1) + 1


def task_cost(task: LearnerTask) -> int:
    """`mbx_features` units of task_block + context_block: evaluations x elements scanned (an explicit operation-count
    model, calibrated against time like every counter). Charged identically whether or not anything is cached."""
    return TASK_EVALS_PER_CASE * sum(_size(x) + _size(y) for x, y in task.cases) + 32


def candidate_cost(task: LearnerTask, cand: Candidate, anchors=()) -> int:
    """`mbx_features` units of memory_block + relation_block for one candidate (same model)."""
    rec = cand.record
    units = STRUCTURE_PASSES * (len(D.nodes(rec.program)) + sum(len(D.nodes(b)) for _, b in rec.deps))
    units += TASK_EVALS_PER_CASE * sum(_size(x) + _size(y) for x, y in rec.cases)
    for j, ((x, y), o) in enumerate(zip(task.cases, cand.outputs)):
        units += RELATION_EVALS_PER_CASE * (_size(x) + _size(y) + _size(o))
        units += ANCHOR_EVALS_PER_CASE * sum(_size(o) + _size(a.outputs[j]) + _size(y) for a in anchors)
    return units


def feature_cost(task: LearnerTask, cand: Optional[Candidate] = None, anchors=()) -> int:
    """Total `mbx_features` units for the task part, plus one candidate when given."""
    return task_cost(task) + (candidate_cost(task, cand, anchors) if cand is not None else 0)


def coverage(vectors) -> dict:
    """Per-feature nonzero rate and constancy over a set of observation vectors (degeneracy report)."""
    n = len(vectors)
    out = {}
    for s in REGISTRY:
        vals = [v[s.idx] for v in vectors]
        out[s.name] = {'nonzero': Fraction(sum(x != 0 for x in vals), n) if n else None, 'constant': len(set(vals)) <= 1}
    return out


def markdown_tables() -> str:
    rows = ['| idx | name | norm | validity bit | definition |', '|---|---|---|---|---|']
    for s in REGISTRY:
        norm = f'cnt({s.const})' if s.norm == 'cnt' else s.norm
        text = s.text.replace('|', '\\|')
        valid = '-' if s.valid is None else s.valid
        rows.append(f'| {s.idx} | {s.name} | {norm} | {valid} | {text} |')
    return '\n'.join(rows)


if __name__ == '__main__':
    import sys
    if '--markdown' in sys.argv:
        print(f'<!-- generated from rei/mbx/features.py REGISTRY ({FEATURE_SCHEMA_VERSION}) -->')
        print(markdown_tables())
