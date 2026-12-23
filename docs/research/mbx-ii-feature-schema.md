# MBX II feature schema, registry v0.2 (DRAFT, 2026-12-19; implemented in `rei/mbx/features.py`, not frozen)

This is the action-conditioned observation x(t, a) ∈ Q12^256 that MBX-A reads for task t and candidate memory a. It
follows the specification's allocation (§6.1), the [learning contract](mbx-ii-learning-contract.md) and the
refinements from Astra's review ([proposal](mbx-ii-proposal.md) §0.6).

**Source of truth.** The registry in `rei/mbx/features.py` (`REGISTRY`) is authoritative. The table in §4 is
generated from it with `features.markdown_tables()`, so the document and the code cannot drift. Registry v1 is frozen
before the first performance comparison (Gate 3). A frozen dimension is never repurposed: a change of meaning gets a
new registry version and a new index. Reserved dimensions are zero and are listed explicitly.

## 1. Conventions

- **Sources:**
  - the visible cases of the learner-facing task view (`LearnerTask`, built by an allow-list from `task['cases']`);
  - the candidate memory's stored record (program, private dependencies, origin cases, route);
  - per-memory counters kept by MBX itself;
  - the outputs that `context.recall` already computed;
  - REI's own counters.

  Never hidden cases, reference solutions, concept or family labels, curriculum levels, task ids, or context identity.
  Memory references are lookup and tie-breaking keys only: no feature depends on one.
- **Exact arithmetic.** Every value is an exact int or Fraction. Floats in the data (numbers produced by d_fdiv, for
  example) enter through their exact binary value. Conversion to Q12 is **round half away from zero**:
  `q = sign(v) · ((2·4096·|num| + den) // (2·den))`.
- **Normalizations** (constants frozen with the registry):
  - `frac`: a proportion in [0, 1] (an error if outside);
  - `sclip`: a signed value clipped to [−1, 1];
  - `cnt(c)`: x/(x + c) for a count x ≥ 0;
  - `bit`: 0 or 1;
  - `rank`: 1 − r/(N − 1), with N = 1 giving 1.
- **Booleans are not numbers.** As in `cosmos.kind`, `True`/`False` are their own kind. Numeric predicates are
  undefined on them, and canonical element equality distinguishes `true` from `1`.
- **Partial definition.** "frac P" is the fraction of cases where P holds, *over the cases where P is defined*. A
  feature defined on no case is undefined. Each feature names the validity bit (224-255) of its definedness group.
  - If that bit is 0, the feature is 0 whatever was computed.
  - If the bit is 1 but this particular feature is undefined (for example `dup_preserved` when x and y share no
    element), the feature is 0.
  - Groups are drawn so that features sharing a definedness condition share a bit.
- **Empty lists** are lists: empty inputs and outputs set `any_empty_in` and `any_empty_out`. Sortedness needs
  length ≥ 2, and head/last agreement needs both sides non-empty.
- **Degenerate affine relations.** `affine_all` is undefined (bit 230 = 0) when the equal-length numeric cases offer
  fewer than two distinct x values, since any slope then fits.
- **REI's float scores.** CTX ranks memories by a float similarity. That ranking is passed in unchanged, as
  `shortlist_rank`, and is never recomputed. `ctx_similarity` is an *exact rational recomputation* of the same formula
  (35/100 and 65/100 where the engine uses the doubles 0.35 and 0.65). Its Q12 value is within 1 unit of the float's
  (tested on 400 random pairs). `one_step` reproduces `Rei.one_step` exactly (tested). Where a float must be converted
  as-is (LinUCB's score), `q12_float` uses the double's exact binary value.
- **No execution.** No feature triggers a program execution. Relation features use only the outputs recall
  computed. A feature that would need an execution is undefined unless a later registry version adds a charged
  computation.
- **Cost.** `feature_cost` charges `mbx_features` units deterministically, and identically whether or not a pure
  structural part is cached (amendment 8).

## 2. Changes in v0.2 (after Astra's review)

| change | indices |
|---|---|
| "intermediate shape" features are documented as relational evidence, not proof of usefulness (`y_selectable_from_o`) | 161 |
| `anchor_category_overlap` renamed `anchor_shared_category_fraction` (structural overlap, not complementarity) | 171 |
| new structural complementarity features from recall outputs: `anchor_output_novelty`, `exact_gain_over_anchors`, `element_coverage_gain`; redundancy is `anchor_output_redundancy` | 172, 175-177 |
| fuel and exception failures merged into `any_failure` (recall reports no per-memory failure type); 167 reserved | 166-167 |
| kinds named `number` (cosmos semantics: int or float, never bool) instead of `int` | 1, 4, 50-54, 66 |
| `conditional_hint` divides by the 21 list predicates actually tested | 63 |
| finer validity groups (24 bits) so partially defined groups are explicit | 224-248 |
| operator categories audited against the installed language: the positional higher-order operators (e_mapi, e_mapw, e_filteri, e_filterw, e_scan2, e_scan2h, e_fix) were missing in v0. They are now mapped, and category 19 is `hof_scan_fix` | 73, 75-94 |
| the scope rank, session membership and operator counts have their own validity bits | 169, 174, 193-194 |

## 3. Known degenerate features

- **Structurally constant on CTX shortlists.** `context.recall` drops any memory that fails on a visible input, so on
  shortlist candidates `exec_success` (130) is always 1, `any_failure` (166) is always 0, and validity bit 236 is
  always 1. They are kept, so the registry also covers non-shortlist uses (A0's OUTSIDE sets), and are listed in
  `features.STRUCTURALLY_DEGENERATE_ON_SHORTLIST`.
- **Not yet reported by REI.** `exec_cost` (103), `exec_fail_rate` (104) and `exec_cost_visible` (165) need recall
  to report per-memory charged visits. `age_steps` and `sessions_since` (105-106) need storage times. Until the
  structured recall return exists (proposal §12), these are undefined, with their validity bits at 0.
- **Coverage report.** `features.coverage(vectors)` gives each feature's nonzero rate and constancy over a set of
  observations. Development material is screened with it before the registry is frozen. A constant feature is
  flagged, never silently dropped.
- **Leave-family-out evaluation** (A0 feature sufficiency, A1 development) never trains on a trajectory that contains
  any observation from the held-out family.

## 4. Registry (generated)

| idx | name | norm | validity bit | definition |
|---|---|---|---|---|
| 0 | in_kind_list | bit | - | all inputs are lists |
| 1 | in_kind_number | bit | - | all inputs are numbers (booleans excluded) |
| 2 | in_kind_other | bit | - | neither of the above |
| 3 | out_kind_list | bit | - | all outputs are lists |
| 4 | out_kind_number | bit | - | all outputs are numbers (booleans excluded) |
| 5 | out_kind_bool | bit | - | all outputs are booleans |
| 6 | out_kind_other | bit | - | none of the above |
| 7 | n_cases | cnt(4) | - | number of visible cases |
| 8 | in_len_min | cnt(8) | 224 | min input length (all inputs lists) |
| 9 | in_len_mean | cnt(8) | 224 | mean input length (all inputs lists) |
| 10 | in_len_max | cnt(8) | 224 | max input length (all inputs lists) |
| 11 | out_len_min | cnt(8) | 224 | min output length (all outputs lists) |
| 12 | out_len_mean | cnt(8) | 224 | mean output length (all outputs lists) |
| 13 | out_len_max | cnt(8) | 224 | max output length (all outputs lists) |
| 14 | len_eq | frac | 224 | frac \|y\| = \|x\| |
| 15 | len_lt | frac | 224 | frac \|y\| < \|x\| |
| 16 | len_gt | frac | 224 | frac \|y\| > \|x\| |
| 17 | len_ratio | sclip | 224 | mean (\|y\| - \|x\|) / max(\|x\|, 1) over list cases |
| 18 | any_empty_in | bit | 224 | some list input is empty |
| 19 | any_empty_out | bit | 224 | some list output is empty |
| 20 | in_sorted | frac | 227 | frac input non-decreasing (numeric, length >= 2) |
| 21 | out_sorted | frac | 227 | frac output non-decreasing |
| 22 | in_desc | frac | 227 | frac input non-increasing |
| 23 | out_desc | frac | 227 | frac output non-increasing |
| 24 | out_unique | frac | 224 | frac output has no duplicates |
| 25 | dup_preserved | frac | 224 | frac every element shared by x and y has equal multiplicity (defined when they share one) |
| 26 | out_subseq_in | frac | 224 | frac y is a subsequence of x |
| 27 | in_subseq_out | frac | 224 | frac x is a subsequence of y |
| 28 | reverse | frac | 224 | frac y = reverse(x) |
| 29 | perm | frac | 224 | frac multiset(y) = multiset(x) |
| 30 | multisubset | frac | 224 | frac multiset(y) within multiset(x) |
| 31 | subset | frac | 224 | frac set(y) within set(x) |
| 32 | new_elems | frac | 224 | frac y has an element not in x |
| 33 | all_new | frac | 224 | frac y non-empty and disjoint from x |
| 34 | prefix | frac | 224 | frac y is a prefix of x |
| 35 | suffix | frac | 224 | frac y is a suffix of x |
| 36 | head_agree | frac | 224 | frac y[0] = x[0] (both non-empty) |
| 37 | last_agree | frac | 224 | frac y[-1] = x[-1] (both non-empty) |
| 38 | pos_agree | frac | 224 | mean (# positions with x_i = y_i) / max(\|x\|, \|y\|, 1) |
| 39 | in_mag | cnt(10) | 225 | mean \|v\| over numeric input elements |
| 40 | out_mag | cnt(10) | 226 | mean \|v\| over numeric output elements |
| 41 | in_pos | frac | 225 | fraction of numeric input elements > 0 |
| 42 | in_neg | frac | 225 | fraction of numeric input elements < 0 |
| 43 | in_zero | frac | 225 | fraction of numeric input elements = 0 |
| 44 | out_pos | frac | 226 | fraction of numeric output elements > 0 |
| 45 | out_neg | frac | 226 | fraction of numeric output elements < 0 |
| 46 | out_zero | frac | 226 | fraction of numeric output elements = 0 |
| 47 | in_even | frac | 225 | fraction of integer input elements that are even |
| 48 | out_even | frac | 226 | fraction of integer output elements that are even |
| 49 | sum_preserved | frac | 229 | frac sum(y) = sum(x) (numeric lists) |
| 50 | num_eq_sum | frac | 228 | frac numeric y = sum(x) |
| 51 | num_eq_max | frac | 228 | frac y = max(x) |
| 52 | num_eq_min | frac | 228 | frac y = min(x) |
| 53 | num_eq_len | frac | 228 | frac y = \|x\| |
| 54 | num_in_x | frac | 228 | frac y is an element of x |
| 55 | elem_offset | frac | 229 | frac equal-length numeric lists with constant y_i - x_i |
| 56 | affine_all | bit | 230 | one rational (a, b) with y_i = a x_i + b fits every element of every equal-length numeric case; undefined (degenerate) with < 2 distinct x values |
| 57 | elem_ge | frac | 229 | frac equal-length numeric lists with y_i >= x_i |
| 58 | elem_le | frac | 229 | frac equal-length numeric lists with y_i <= x_i |
| 59 | max_kept | frac | 231 | frac max(y) = max(x) (non-empty numeric lists) |
| 60 | min_kept | frac | 231 | frac min(y) = min(x) |
| 61 | len_rel_consistent | bit | 224 | the same class among {eq, lt, gt} in every case (all lists) |
| 62 | num_rel_consistent | bit | 229 | elem_offset holds in all defined cases or in none |
| 63 | conditional_hint | frac | 224 | number of the 21 list predicates (14-16, 20-37) holding in some but not all defined cases, / 21 |
| 64 | m_in_list | bit | 235 | origin inputs are all lists |
| 65 | m_out_list | bit | 235 | origin outputs are all lists |
| 66 | m_out_number | bit | 235 | origin outputs are all numbers |
| 67 | m_out_other | bit | 235 | origin outputs otherwise |
| 68 | ast_size | cnt(8) | - | nodes of the program (input variable included) |
| 69 | expanded_size | cnt(24) | 232 | nodes with private dependencies inlined (undefined if > 512 or cyclic) |
| 70 | depth | cnt(4) | - | maximum nesting depth |
| 71 | n_private_deps | cnt(2) | - | size of the private dependency closure |
| 72 | n_named_calls | cnt(2) | - | nodes calling a named entry (library, memory or private dependency) |
| 73 | has_higher_order | bit | - | uses a higher-order operator (h_map, h_filter, positional e_*) |
| 74 | has_conditional | bit | - | uses d_ifl or d_ifn |
| 75 | op_hof_map | frac | - | fraction of program nodes in operator category "hof_map" |
| 76 | op_hof_filter | frac | - | fraction of program nodes in operator category "hof_filter" |
| 77 | op_aggregate | frac | - | fraction of program nodes in operator category "aggregate" |
| 78 | op_ordering | frac | - | fraction of program nodes in operator category "ordering" |
| 79 | op_slicing | frac | - | fraction of program nodes in operator category "slicing" |
| 80 | op_indexing | frac | - | fraction of program nodes in operator category "indexing" |
| 81 | op_construction | frac | - | fraction of program nodes in operator category "construction" |
| 82 | op_set_multiset | frac | - | fraction of program nodes in operator category "set_multiset" |
| 83 | op_arith_binary | frac | - | fraction of program nodes in operator category "arith_binary" |
| 84 | op_arith_unary | frac | - | fraction of program nodes in operator category "arith_unary" |
| 85 | op_sequence | frac | - | fraction of program nodes in operator category "sequence" |
| 86 | op_predicate | frac | - | fraction of program nodes in operator category "predicate" |
| 87 | op_conditional | frac | - | fraction of program nodes in operator category "conditional" |
| 88 | op_constant | frac | - | fraction of program nodes in operator category "constant" |
| 89 | op_input | frac | - | fraction of program nodes in operator category "input" |
| 90 | op_structure_text | frac | - | fraction of program nodes in operator category "structure_text" |
| 91 | op_library_call | frac | - | fraction of program nodes in operator category "library_call" |
| 92 | op_memory_call | frac | - | fraction of program nodes in operator category "memory_call" |
| 93 | op_other | frac | - | fraction of program nodes in operator category "other" |
| 94 | op_hof_scan_fix | frac | - | fraction of program nodes in operator category "hof_scan_fix" |
| 95 | reserved_95 | reserved | - | reserved (always 0) |
| 96 | reserved_96 | reserved | - | reserved (always 0) |
| 97 | reserved_97 | reserved | - | reserved (always 0) |
| 98 | reserved_98 | reserved | - | reserved (always 0) |
| 99 | act_count | cnt(4) | - | times this memory filled the learned slot in a resolved learning decision (this REI) |
| 100 | use_count | cnt(2) | - | of those, times its operator appeared in the accepted program |
| 101 | recall_reuse | cnt(2) | - | exact-fit recall hits reported for this memory |
| 102 | use_rate | frac | - | (use_count + 1) / (act_count + 2) |
| 103 | exec_cost | cnt(64) | 233 | mean charged visits per recall execution (when reported) |
| 104 | exec_fail_rate | frac | 233 | fraction of reported recall executions that failed |
| 105 | age_steps | cnt(50) | 234 | logical experience steps since storage |
| 106 | sessions_since | cnt(2) | 234 | session boundaries since storage |
| 107 | evidence_cases | cnt(4) | - | number of cases it was verified on |
| 108 | via_deduce | bit | - | stored from a deduce solution |
| 109 | via_bidir | bit | - | stored from a bidir solution |
| 110 | via_reibest | bit | - | stored from a REI-best peer solution |
| 111 | via_other | bit | - | stored from another or unknown route |
| 112 | built_on_memory | bit | - | its program calls a memory operator (d_m...) |
| 113 | origin_len_eq | frac | 235 | task feature 14 computed on the origin cases |
| 114 | origin_perm | frac | 235 | task feature 29 computed on the origin cases |
| 115 | origin_subset | frac | 235 | task feature 31 computed on the origin cases |
| 116 | origin_new | frac | 235 | task feature 32 computed on the origin cases |
| 117 | origin_out_sorted | frac | 235 | task feature 21 computed on the origin cases |
| 118 | origin_out_number | frac | 235 | task feature 4 computed on the origin cases |
| 119 | reserved_119 | reserved | - | reserved (always 0) |
| 120 | reserved_120 | reserved | - | reserved (always 0) |
| 121 | reserved_121 | reserved | - | reserved (always 0) |
| 122 | reserved_122 | reserved | - | reserved (always 0) |
| 123 | reserved_123 | reserved | - | reserved (always 0) |
| 124 | reserved_124 | reserved | - | reserved (always 0) |
| 125 | reserved_125 | reserved | - | reserved (always 0) |
| 126 | reserved_126 | reserved | - | reserved (always 0) |
| 127 | reserved_127 | reserved | - | reserved (always 0) |
| 128 | ctx_similarity | frac | - | mean similarity(o_j, y_j), exact rational recomputation of the engine formula (failed case: 0); CTX's float ranking is not recomputed |
| 129 | shortlist_rank | rank | - | 1 - r/(N-1) for CTX shortlist rank r of N |
| 130 | exec_success | frac | - | fraction of cases executed without failure (STRUCTURALLY 1 on CTX shortlists, which drop failing memories) |
| 131 | exact_cases | frac | - | fraction of cases with o_j = y_j |
| 132 | out_len_rel | sclip | 238 | mean (\|o\| - \|y\|)/max(\|y\|, 1) over list cases |
| 133 | kind_compatible | frac | - | fraction of cases with kind(o) = kind(y) |
| 134 | one_step | frac | - | rei.solver.Rei.one_step(o, y) / 3 (0, 1/6, 1/3 or 1) |
| 135 | agree_len_eq | frac | 237 | fraction of cases where predicate 14 agrees on (x, o) and (x, y), over cases where both are defined |
| 136 | agree_len_lt | frac | 237 | fraction of cases where predicate 15 agrees on (x, o) and (x, y), over cases where both are defined |
| 137 | agree_len_gt | frac | 237 | fraction of cases where predicate 16 agrees on (x, o) and (x, y), over cases where both are defined |
| 138 | agree_in_sorted | frac | 237 | fraction of cases where predicate 20 agrees on (x, o) and (x, y), over cases where both are defined |
| 139 | agree_out_sorted | frac | 237 | fraction of cases where predicate 21 agrees on (x, o) and (x, y), over cases where both are defined |
| 140 | agree_in_desc | frac | 237 | fraction of cases where predicate 22 agrees on (x, o) and (x, y), over cases where both are defined |
| 141 | agree_out_desc | frac | 237 | fraction of cases where predicate 23 agrees on (x, o) and (x, y), over cases where both are defined |
| 142 | agree_out_unique | frac | 237 | fraction of cases where predicate 24 agrees on (x, o) and (x, y), over cases where both are defined |
| 143 | agree_dup_preserved | frac | 237 | fraction of cases where predicate 25 agrees on (x, o) and (x, y), over cases where both are defined |
| 144 | agree_out_subseq_in | frac | 237 | fraction of cases where predicate 26 agrees on (x, o) and (x, y), over cases where both are defined |
| 145 | agree_in_subseq_out | frac | 237 | fraction of cases where predicate 27 agrees on (x, o) and (x, y), over cases where both are defined |
| 146 | agree_reverse | frac | 237 | fraction of cases where predicate 28 agrees on (x, o) and (x, y), over cases where both are defined |
| 147 | agree_perm | frac | 237 | fraction of cases where predicate 29 agrees on (x, o) and (x, y), over cases where both are defined |
| 148 | agree_multisubset | frac | 237 | fraction of cases where predicate 30 agrees on (x, o) and (x, y), over cases where both are defined |
| 149 | agree_subset | frac | 237 | fraction of cases where predicate 31 agrees on (x, o) and (x, y), over cases where both are defined |
| 150 | agree_new_elems | frac | 237 | fraction of cases where predicate 32 agrees on (x, o) and (x, y), over cases where both are defined |
| 151 | agree_all_new | frac | 237 | fraction of cases where predicate 33 agrees on (x, o) and (x, y), over cases where both are defined |
| 152 | agree_prefix | frac | 237 | fraction of cases where predicate 34 agrees on (x, o) and (x, y), over cases where both are defined |
| 153 | agree_suffix | frac | 237 | fraction of cases where predicate 35 agrees on (x, o) and (x, y), over cases where both are defined |
| 154 | agree_head_agree | frac | 237 | fraction of cases where predicate 36 agrees on (x, o) and (x, y), over cases where both are defined |
| 155 | agree_last_agree | frac | 237 | fraction of cases where predicate 37 agrees on (x, o) and (x, y), over cases where both are defined |
| 156 | agree_sum_preserved | frac | 237 | fraction of cases where predicate 49 agrees on (x, o) and (x, y), over cases where both are defined |
| 157 | agree_elem_offset | frac | 237 | fraction of cases where predicate 55 agrees on (x, o) and (x, y), over cases where both are defined |
| 158 | agree_elem_ge | frac | 237 | fraction of cases where predicate 57 agrees on (x, o) and (x, y), over cases where both are defined |
| 159 | agree_elem_le | frac | 237 | fraction of cases where predicate 58 agrees on (x, o) and (x, y), over cases where both are defined |
| 160 | agree_max_kept | frac | 237 | fraction of cases where predicate 59 agrees on (x, o) and (x, y), over cases where both are defined |
| 161 | y_selectable_from_o | frac | 238 | fraction of list cases with multiset(y) within multiset(o): relational evidence that y could be selected from o, NOT proof of usefulness |
| 162 | o_elements_in_y | frac | 238 | fraction of list cases with set(o) within set(y) |
| 163 | o_len_eq_y | frac | 238 | fraction of list cases with \|o\| = \|y\| |
| 164 | sim_gain | sclip | 242 | mean over executed cases of similarity(o, y) - similarity(x, y) |
| 165 | exec_cost_visible | cnt(64) | 239 | charged visits of recall's runs on these inputs, per case (when reported) |
| 166 | any_failure | bit | - | some case failed to execute (STRUCTURALLY 0 on CTX shortlists) |
| 167 | reserved_167 | reserved | - | reserved (always 0) |
| 168 | kind_mismatch | bit | - | some executed case has kind(o) != kind(y) |
| 169 | same_session | bit | 245 | stored in the current session (boundary signal; never context identity) |
| 170 | origin_distance | frac | 235 | Hamming distance of binarized (>= 1/2) list predicates between origin cases and this task, over predicates defined on both |
| 171 | anchor_shared_category_fraction | frac | 240 | fraction of the anchors sharing an operator category (other than input and constant) with this memory: structural overlap, not established complementarity |
| 172 | anchor_output_redundancy | frac | 240 | max over anchors of the fraction of executed cases where o equals the anchor's output |
| 173 | anchor_dependency | bit | 240 | this memory calls an anchor or an anchor calls it (operator names, transitively through private deps) |
| 174 | scope_rank | rank | 246 | 1 - r/(S-1) for rank r among the S in-scope executable memories |
| 175 | anchor_output_novelty | frac | 240 | fraction of executed cases where o differs from every anchor's output (structural complementarity evidence) |
| 176 | exact_gain_over_anchors | frac | 240 | fraction of cases where o = y and no anchor output = y |
| 177 | element_coverage_gain | frac | 244 | mean over list cases of \|(y within o) minus (y within anchor outputs)\| / \|y\| |
| 178 | reserved_178 | reserved | - | reserved (always 0) |
| 179 | reserved_179 | reserved | - | reserved (always 0) |
| 180 | reserved_180 | reserved | - | reserved (always 0) |
| 181 | reserved_181 | reserved | - | reserved (always 0) |
| 182 | reserved_182 | reserved | - | reserved (always 0) |
| 183 | reserved_183 | reserved | - | reserved (always 0) |
| 184 | reserved_184 | reserved | - | reserved (always 0) |
| 185 | reserved_185 | reserved | - | reserved (always 0) |
| 186 | reserved_186 | reserved | - | reserved (always 0) |
| 187 | reserved_187 | reserved | - | reserved (always 0) |
| 188 | reserved_188 | reserved | - | reserved (always 0) |
| 189 | reserved_189 | reserved | - | reserved (always 0) |
| 190 | reserved_190 | reserved | - | reserved (always 0) |
| 191 | reserved_191 | reserved | - | reserved (always 0) |
| 192 | budget_left | frac | 243 | remaining fraction of the task allowance after recall |
| 193 | n_searchable | cnt(16) | 247 | searchable operators (vocabulary + anchors) |
| 194 | n_private | cnt(16) | 247 | privately executable dependencies of vocabulary and anchors |
| 195 | n_eligible | cnt(8) | - | eligible learned-slot candidates |
| 196 | slots_filled | frac | - | already selected slots / 4 |
| 197 | anchors_sim_mean | frac | 240 | mean exact ctx_similarity of the anchors |
| 198 | anchors_sim_max | frac | 240 | max exact ctx_similarity of the anchors |
| 199 | anchors_size_mean | cnt(8) | 240 | mean program nodes of the anchors |
| 200 | recent_via_deduce | frac | 241 | fraction of the last 20 resolved learning events accepted via deduce |
| 201 | recent_via_bidir | frac | 241 | fraction of the last 20 resolved learning events accepted via bidir |
| 202 | recent_via_reibest | frac | 241 | fraction of the last 20 resolved learning events accepted via reibest |
| 203 | recent_via_recall | frac | 241 | fraction of the last 20 resolved learning events accepted via recall |
| 204 | recent_fail_rate | frac | 241 | fraction of the last 20 resolved learning events without an accepted program |
| 205 | recent_slot_use | frac | 241 | fraction of the last 20 resolved learning events whose learned-slot memory was used |
| 206 | session_position | cnt(20) | 248 | learning-phase tasks so far in this session |
| 207 | sessions_elapsed | cnt(4) | 248 | session boundaries observed by this REI |
| 208 | reserved_208 | reserved | - | reserved (always 0) |
| 209 | reserved_209 | reserved | - | reserved (always 0) |
| 210 | reserved_210 | reserved | - | reserved (always 0) |
| 211 | reserved_211 | reserved | - | reserved (always 0) |
| 212 | reserved_212 | reserved | - | reserved (always 0) |
| 213 | reserved_213 | reserved | - | reserved (always 0) |
| 214 | reserved_214 | reserved | - | reserved (always 0) |
| 215 | reserved_215 | reserved | - | reserved (always 0) |
| 216 | reserved_216 | reserved | - | reserved (always 0) |
| 217 | reserved_217 | reserved | - | reserved (always 0) |
| 218 | reserved_218 | reserved | - | reserved (always 0) |
| 219 | reserved_219 | reserved | - | reserved (always 0) |
| 220 | reserved_220 | reserved | - | reserved (always 0) |
| 221 | reserved_221 | reserved | - | reserved (always 0) |
| 222 | reserved_222 | reserved | - | reserved (always 0) |
| 223 | reserved_223 | reserved | - | reserved (always 0) |
| 224 | valid_224 | bit | - | all visible inputs and outputs are lists |
| 225 | valid_225 | bit | - | some numeric element in list inputs |
| 226 | valid_226 | bit | - | some numeric element in list outputs |
| 227 | valid_227 | bit | - | some sortedness predicate defined (numeric lists, length >= 2) |
| 228 | valid_228 | bit | - | some numeric-output relation defined |
| 229 | valid_229 | bit | - | some equal-length numeric case (or numeric lists for sum) |
| 230 | valid_230 | bit | - | affine relation non-degenerate (>= 2 distinct x values) |
| 231 | valid_231 | bit | - | non-empty numeric lists on both sides |
| 232 | valid_232 | bit | - | expanded size computable |
| 233 | valid_233 | bit | - | recall execution history reported for this memory |
| 234 | valid_234 | bit | - | memory age known |
| 235 | valid_235 | bit | - | origin cases stored |
| 236 | valid_236 | bit | - | at least one case executed |
| 237 | valid_237 | bit | - | some agreement predicate defined |
| 238 | valid_238 | bit | - | some case with list o and list y |
| 239 | valid_239 | bit | - | visible execution cost reported |
| 240 | valid_240 | bit | - | anchors present |
| 241 | valid_241 | bit | - | at least 5 resolved learning events in history |
| 242 | valid_242 | bit | - | similarity gain defined |
| 243 | valid_243 | bit | - | remaining budget known |
| 244 | valid_244 | bit | - | element coverage gain defined |
| 245 | valid_245 | bit | - | session membership known |
| 246 | valid_246 | bit | - | scope rank known |
| 247 | valid_247 | bit | - | operator counts known |
| 248 | valid_248 | bit | - | session position known |
| 249 | reserved_249 | reserved | - | reserved (always 0) |
| 250 | reserved_250 | reserved | - | reserved (always 0) |
| 251 | reserved_251 | reserved | - | reserved (always 0) |
| 252 | reserved_252 | reserved | - | reserved (always 0) |
| 253 | reserved_253 | reserved | - | reserved (always 0) |
| 254 | reserved_254 | reserved | - | reserved (always 0) |
| 255 | reserved_255 | reserved | - | reserved (always 0) |

**Operator categories** (75-94), from `rei/mbx/domains/integer_lists.py` `OP_CATEGORIES`:
- 0, hof_map: h_map, e_mapi, e_mapw;
- 1, hof_filter: h_filter, e_filteri, e_filterw;
- 2, aggregate: sum, d_product, d_max, d_min, length;
- 3, ordering: sort, d_nsort, reverse;
- 4, slicing: d_take, d_drop, d_tail, d_init, d_every2;
- 5, indexing: d_head, d_last, d_nth;
- 6, construction: d_cons, d_snoc, d_single, concat, pair, zip, flatten;
- 7, set_multiset: unique, intersect, histogram;
- 8, arith_binary: add, subtract, d_mul, d_fdiv, d_mod;
- 9, arith_unary: abs;
- 10, sequence: delta, d_scan, adjacent;
- 11, predicate: equal, d_gt, d_even;
- 12, conditional: d_ifl, d_ifn;
- 13, constant: d_k0-d_k9;
- 14, input: the input variable;
- 15, structure_text: chars, words, lines, lower, render, rows, columns, items, keys, values, graph;
- 16, library_call: d_l + 8 hex;
- 17, memory_call: d_m + 10 hex;
- 18, other (unmapped: the audit test requires none in the installed language);
- 19, hof_scan_fix: e_scan2, e_scan2h, e_fix.

Learned names count as calls (16, 17), never by identity, so new vocabulary needs no new dimensions.

## 5. Checks (Gate 2; `tests/test_mbx_core.py`)

- **Registry:** 256 unique indices and names; every validity reference lies in 224-255.
- **Hand-built cases:** a sort task; booleans vs numbers; empty lists and partial definitions; a degenerate vs a
  genuine affine relation; relation features computed only from given outputs.
- **Hidden-field injection:** identical observation and vector with or without hidden, id, family, level and
  reference fields.
- **Parity with REI:** exact similarity within 1 Q12 unit of the engine's float; `one_step` equal to `Rei.one_step`.
- **Language audit:** every operator installed by `language()` + `ab_ctx()` (and higher-order) has a category.
