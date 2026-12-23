# CLASSIFY: blind construct and expressibility classification of concepts (LANG-2 step 0b; custodian only)

**Purpose.** EXPR-2's automated bounded search cannot decide expressibility on its own. On F's ever-held concepts,
EXPR-2 found programs for only 5 of 12, while REI's own full solver found 10 of 12. Its "none" therefore does not mean
"beyond REI's language". This step classifies each concept by hand, as LANG-1 did, by a classifier that reads the
concept code.

The implementation sessions (MBX, main) never see the code. They receive labels and counts only, as the material was
authored.

## 1. Who does what

- **Custodian (the main session in its custodian role):**
  - prepares the input file;
  - launches the classifier subagents with this brief;
  - runs `classify_aggregate.py`;
  - passes on only the aggregate output.
- **Classifier (a fresh subagent per run):**
  - reads this brief, the operator inventory (§3) and the concept sources;
  - writes one JSON line per concept (§5).
  - It never sees which concepts REI held, or any diagnostic result: the inputs are blind.
- **Two independent classifier runs.** Disagreements on `primary` or `rei_expressible` go to a third run, on those
  concepts only. The majority wins; with three different answers, the result is `uncertain`.

## 2. Input (prepared by the custodian)

`classify_input.jsonl` has one line per concept: `{"id": <digest>, "source": <the concept's Python definition>}`.
- **Population:** every F concept in the acquirability audit (48: never held and ever held mixed). The ever-held
  concepts are the calibration set. Optionally, the 24 development concepts as a second file.
- **Order:** shuffled with a fixed seed. No group, family, label or diagnostic field.
- The digest is `analyst.op_id(family, label, source)`, as in every other diagnostic.

## 3. REI's language (give this to the classifier verbatim)

A program maps an integer list to an integer list. It is a tree of operators applied to the input.

- **List → list:**
  - `reverse`, `d_nsort` (numeric sort), `sort` (text order), `unique` (first occurrences);
  - `d_tail` (drop first), `d_init` (drop last), `d_every2` (`xs[::2]`), `d_take k`, `d_drop k`;
  - `delta` (neighbour differences), `d_scan` (running sum), `adjacent` (neighbour pairs), `flatten`.
- **Two lists → list:** `concat`, `zip` (a list of pairs, which no element operator can consume), `intersect`.
- **List → number:** `sum`, `length`, `d_max`, `d_min`, `d_head`, `d_last`, `d_product`, `d_nth k`.
  - These are usable only at list level, never inside an element body.
- **Number ↔ list:** `d_cons v xs`, `d_snoc xs v`.
- **Element operators.** The body is an expression over its stated inputs only. It uses add, subtract, multiply,
  floor-division, modulus, `abs`, comparisons (greater, equal, even) and `d_ifn(cond, a, b)`. Integer constants of any
  size can be built.
  - `h_map(body(x), xs)`, `h_filter(pred(x), xs)`;
  - `e_mapi(body(i, x), xs)`, `e_filteri(pred(i, x), xs)`: i is the position from 0;
  - `e_mapw(body(left, x, right), xs)`, `e_filterw(...)`: the immediate neighbours, with the element itself at the
    edges;
  - `e_scan2(body(s0, s1, x) -> (s0', s1'), xs)`: two-number running state from (0, 0), output s0 after each element.
    `e_scan2h` is the same with state starting at the first element;
  - in REI-best's stage only:
    - `e_fold0` (from 0), `e_reduce` (from the first element), `e_scan0` (running, from 0): the body sees
      `[acc, x]` and returns a number;
    - `e_fold2` / `e_fold2h`: two-number fold state, the body sees `[s0, s1, x]`;
    - **row operators** `e_map` (row → row), `e_mapn` (row → number) and `e_filter` (row → bool) over a **list of
      lists**, for example zip's pairs. So `e_mapn(body([u, v]), zip(a, b))` combines two lists element-wise.
  - `e_fix(body: list -> list, xs)`: repeat until unchanged, at most 16 times.
- **Not available:**
  - an element body that reads a whole-list quantity (the list's length, sum, max, min, first or last, or another
    element by position);
  - state larger than two numbers;
  - any loop other than the folds, scans and `e_fix` above.
- **Correction (2026-12-20, after CLASSIFY-V).** An earlier version of this section listed "a body that combines
  elements of two different lists" as unavailable. It is available, via `zip` and `e_mapn`. A1 below is therefore
  not a gap: a `with_A1` answer means `yes` with `e_mapn ∘ zip`.
- **Hypothetical additions** (for the `with_A1` / `with_A2` answers):
  - **A1** `zipwith(body(u, v), a, b)`: element-wise over two lists, length of the shorter;
  - **A2** `e_mapS` / `e_filterS(stat, body(s, x), xs)`: the body also sees one statistic s of the whole list (length,
    sum, max, min, first or last).

## 4. Taxonomy

### `labels` (all that apply) and `primary` (the one construct that makes the concept hardest)

| code | construct |
|---|---|
| `MAP_ARITH` | element-wise arithmetic on single elements (constants allowed) |
| `FILTER_PRED` | keep elements by a predicate on the element alone |
| `COND_ELEM` | per-element if/else |
| `STAT_IN_ELEM` | a whole-list statistic used inside an element operation (needs A2) |
| `TWO_LIST_ELEMWISE` | element-wise combination of two derived lists (needs A1) |
| `WINDOW` | depends on the immediate neighbours only |
| `INDEX_SIMPLE` | depends on the element's position, in ways `e_mapi` / `e_filteri` can express |
| `INDEX_BEYOND` | position arithmetic beyond `e_mapi` (relative to the length, reverse positions, positions of other elements) |
| `SCAN_SMALL` | running state that fits in two numbers |
| `SCAN_LARGE` | running state beyond two numbers (stack, several counters, look-back beyond one) |
| `MULTI_PASS` | nested iteration: an element compared with others, or several passes with dependence between them |
| `SORT_KEY` | sorting or reordering by a derived key |
| `GROUP_RUNS` | grouping, runs of equal or related consecutive elements, segmentation |
| `CONSTANTS` | several or unusual constants, essential to the behavior |
| `SHAPE_CHANGE` | output length or structure not derived from the input elements (repetition, padding, generation) |
| `STRUCTURAL` | only structural list operations (slicing, reversing, sorting, de-duplication) |
| `OTHER` | none of the above: describe it in `note` |

### `rei_expressible` (judged against §3)

| value | meaning |
|---|---|
| `yes` | a program exists in REI's language today |
| `with_A1` | only with A1 |
| `with_A2` | only with A2 |
| `with_A1_A2` | only with both |
| `with_other` | needs something else not in §3: describe it in `note` |
| `no` | not expressible even with A1 and A2, and nothing simple would fix it |
| `uncertain` | the classifier cannot tell |

### Other fields

- `rei_ops`: for `yes` / `with_*`, the operator names a program would use, as a list of names from §3. No bodies.
- `est_size`: for `yes` / `with_*`, an estimated operator-tree size in nodes (count each operator, variable and
  constant once). Otherwise null.

## 5. Output schema (one JSON line per concept, nothing else)

```json
{"id": "<digest>", "labels": ["FILTER_PRED", "STAT_IN_ELEM"], "primary": "STAT_IN_ELEM",
 "rei_expressible": "with_A2", "rei_ops": ["e_filterS"], "est_size": 6, "note": ""}
```

**Hard rules for the classifier:**
- never copy code, identifiers, literal values or comments from the source into any field;
- `note` is at most 12 words, describes a construct in general terms, and is empty unless `OTHER` or `with_other`
  applies;
- one line per input id, valid JSON, no other output.

## 6. Self-check before the real run (fake concepts; written for this brief, not material)

The custodian first runs both classifier instances on these ten fakes. The real run starts only if each instance
matches at least 8 of 10 expected `primary` labels and 8 of 10 expected `rei_expressible` values.

```python
def k01(xs): return [3 * v + 2 for v in xs]                                       # MAP_ARITH, yes
def k02(xs): return [v for v in xs if v % 3 == 1]                                 # FILTER_PRED, yes
def k03(xs): return [v for v in xs if v * len(xs) > sum(xs)]                      # STAT_IN_ELEM, with_A2
def k04(xs): return [a - b for a, b in zip(xs, sorted(xs))]                       # TWO_LIST_ELEMWISE, with_A1
def k05(xs): return [xs[i] + (xs[i + 1] if i + 1 < len(xs) else xs[i]) for i in range(len(xs))]   # WINDOW, yes
def k06(xs): return [v + i for i, v in enumerate(xs)]                             # INDEX_SIMPLE, yes
def k07(xs): return [v for v in xs if sum(1 for w in xs if w < v) % 2 == 0]       # MULTI_PASS, no
def k08(xs):                                                                      # GROUP_RUNS, no
    out = []
    for v in xs:
        if out and out[-1][0] == v: out[-1][1] += 1
        else: out.append([v, 1])
    return [c for _, c in out]
def k09(xs): return sorted(xs, key=lambda v: (v % 5, v))                          # SORT_KEY, no (or with_other)
def k10(xs): return [v if v > 10 else -v for v in xs]                             # COND_ELEM, yes
```

`k09` counts as a match for either `no` or `with_other`.

## 7. Aggregation (custodian; `classify_aggregate.py`)

```
py -3.12 -I classify_aggregate.py --runs RUN1.jsonl RUN2.jsonl [RUN3.jsonl] --a0 A0_OUT --expr2 EXPR2_JSONL --full CPSFULL_JSONL
```

The script resolves the runs (majority, then `uncertain`) and reports:
- inter-run agreement;
- counts of `primary`, `labels` and `rei_expressible`, by group (never held / ever held), joined back custodian-side by
  digest;
- the same for the 29 F concepts that nothing reached (CPS / CPS-FULL), and cross-tabs against EXPR-2's readings;
- a calibration line: how many ever-held concepts (which REI found) the classifier calls `no`. That number should be
  near zero.

Output: counts only.

## 8. CLASSIFY-V: constructive verification (a second custodian step)

**Why.** "Expressible" was a judgement, and the classifiers' size estimates are estimates. Before the LANG-2 direction
goes to Astra, each judgement is turned into a kernel-verified existence proof.

**Classifier task.** A fresh subagent receives:
- the concept sources (as in §2);
- the ids the resolved classification marked `yes` or `with_A2`;
- this section and §3.

For each id it writes **one REI program** in term syntax. It may revise once after the custodian reports pass or fail,
with no outputs shown. Output, one JSON line per id: `{"id": "<digest>", "program": <term>}`.

**Term syntax:**
- **Programs:** nested lists. `["input"]` is the operator's input: the whole list at top level.
- **What a body's `["input"]` is:**
  - for `h_map` / `h_filter`: the element;
  - for `e_mapi` / `e_filteri`: `[i, x]`;
  - for `e_mapw` / `e_filterw`: `[left, x, right]`;
  - for `e_scan2` / `e_scan2h`: `[s0, s1, x]`, and the body returns `["pair", a, b]`;
  - for A2's probe operators `e_mapS_<stat>` / `e_filterS_<stat>` (stat in len, sum, max, min, first, last): `[s, x]`.
- Read a body's parts with `["d_head", ["input"]]`, `["d_last", ["input"]]` and `["d_nth", ["input"], ["lit", 1]]`.
- Constants are `["lit", n]`.
- Examples that verify:
  - `["h_map", ["add", ["d_mul", ["input"], ["lit", 3]], ["lit", 2]], ["input"]]`
  - `["e_mapi", ["add", ["d_head", ["input"]], ["d_last", ["input"]]], ["input"]]`
  - `["e_mapw", ["add", ["d_nth", ["input"], ["lit", 1]], ["d_last", ["input"]]], ["input"]]`
  - `["e_filterw", ["d_gt", ["d_nth", ["input"], ["lit", 1]], ["d_head", ["input"]]], ["input"]]`
  - `["h_map", ["d_ifn", ["d_gt", ["input"], ["lit", 10]], ["input"], ["subtract", ["lit", 0], ["input"]]], ["input"]]`
  - `["e_scan2", ["pair", ["add", ["d_head", ["input"]], ["d_last", ["input"]]], ["d_head", ["input"]]], ["input"]]`
  - `["e_mapS_max", ["subtract", ["d_last", ["input"]], ["d_head", ["input"]]], ["input"]]`
- List operators take the list as their last argument: `["d_take", ["input"], ["lit", 3]]`, `["concat", A, B]`,
  `["reverse", A]`.

**Verification (custodian):**
```
py -3.12 -I verify_programs.py --check
py -3.12 -I verify_programs.py programs_F.jsonl --a0 A0_OUT --families FAMILY_JSON_DIR --full CPSFULL_JSONL --out verify_summary_F.json
```
- Each program runs with the kernel on the same task as CPS: visible cases, then hidden.
- Output, counts only: verified hidden-valid / visible-only / wrong / error, and the size and operator-name
  distributions of verified programs, by group (never held, ever held, reached by nothing).
- The programs stay with the custodian.
