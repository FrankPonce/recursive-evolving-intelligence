# LANG-STR / POLY-1: strings as sequences on REI's shared type system (RESULT, development, 2026-12-20)

**Design:** `docs/research/lang-str-design.md`. It is revised to the sequence representation (main-session directive,
Astra's CROSS-1 / POLY-1).

**Code:**
- `rei/seqtypes.py` (the shared type interface);
- `rei/seqops.py` (primitives);
- `rei/lang_str.py` (activation, pools, sequence backward step, raw-value entry, plugin);
- additive hooks in `rei/solver.py`;
- `rei/to_python.py` (primitives plus `boundary_wrapper`);
- `experiments/EXT-3/compat_audit.py --strings` (seqtypes-v0 types; bounds on the encoding);
- `experiments/EXT-3/pilot_rei.py --lang-str`.

**The switch:** `rei.solver.LANG_STR` (default off). It is type-directed by `task['types']`:
- strings → the string layer;
- a Pack input → generic selectors;
- anything else → nothing installed.

**Tests:** `tests/test_seqtypes.py` (8) and `tests/test_lang_str.py` (6) pass, as do `test_to_python` and
`test_packing` (23 in all, OK).
- The kernel-vs-compiled differential has 0 mismatches over the enumerated layer programs in both profiles.

## 0. First deliverable: integer algorithms on characters, tokens and states, without rediscovery

`tests/test_seqtypes.py::test_first_deliverable_execution` runs the integer-sequence programs of six algorithms on
`Str`, `Seq[Tok]` and `Seq[State]`. `seqtypes.applies` admits each one, and the decoded outputs are exact:

| algorithm | program | schema |
|---|---|---|
| consecutive dedup | `e_mapn(d_head, d_runs x)` | `Seq[a:EQ+SCALAR] -> Seq[a]` |
| reversal | `reverse x` | `Seq[a] -> Seq[a]` |
| run grouping | `d_runs x` | |
| positional selection | `d_every2 x`, `d_nth(x, 2)` | `Seq[a] -> a` |
| equality filtering | `d_remove(d_a0l x, d_a1n x)` | `Pack[Seq[a:EQ], a] -> Seq[a]` |
| repeated-half detection | `equal(take(x, len/2), drop(x, len/2))` | `Seq[a:EQ] -> Bool` |

**Refused, as they should be:**
- `h_map(x + 3)` on `Char` (no ARITH);
- `d_nsort` on `Tok` (no ORD);
- a `Pack[Seq[Int], Int]` procedure on `Pack[Str, Int]` (Char vs Int tag).

## 1. Representable share (EXT-3 audit)

The same pinned data and command as EXT-3, with `--strings`. Strings are encoded as code lists, so the kernel's list
bound caps them at 256 characters.

| benchmark | Phase 2 | v1 text kind (`c5fa4a9`) | **sequences (seqtypes-v0)** |
|---|---|---|---|
| MBPP+ (378) | 13.5 % | 29.4 % | **25.1 %** (95) |
| HumanEval+ (164) | 20.1 % | 54.3 % | **35.4 %** (58) |
| LCB v6 slice (175) | 18.3 % | 26.9 % | **26.9 %** (47) |
| list_functions (250) | 100 % | 100 % | 100 % |

**The cost of the sequence representation is the 256-item bound.** HumanEval+'s plus inputs often carry long strings.
Lifting it needs a kernel bound change: `cosmos.py` is pinned, so that is an owner or Astra decision.

## 2. Dev pilots (10 reference s, learning off, kernel and compiled verdicts agree on every row)

### EXT-3 representable dev subset (non-list_functions, 52 tasks)

Both arms see the encoded values. OFF is the existing core on code lists.

| | n | OFF hidden | ON hidden |
|---|---|---|---|
| MBPP+ integer | 14 | 4 | 4 |
| MBPP+ string | 10 | 3 | **4** (+`d_join(reverse(d_words x), ' ')`) |
| HumanEval+ integer / string | 6 / 8 | 0 / 0 | 0 / 0 |
| LCB v6 (public tests only) | 14 | n/a | n/a |
| **total** | 52 | **7** | **8** |

- OFF now solves MBPP+ 269 (`ord` = `d_head`) and 456 (reverse each string) with no layer at all. That is the
  representation transferring.
- 0 kernel / compiled disagreements; compiled programs are scored on raw benchmark values through `boundary_wrapper`.

### CROSS-1 strings_dev (`data/cross1/strings_dev.jsonl`, 30 synthetic dev tasks mirroring the integer dev concepts)

| arm | visible fit | hidden pass |
|---|---|---|
| OFF (existing machinery on code lists; deduce solves 7 string tasks unchanged) | 16 | **12** |
| ON | 29 | **24** |

**Solved by the integer machinery unchanged:**
- reverse;
- drop first / last;
- every other;
- sort;
- palindrome;
- mirror;
- rotate;
- first / last char;
- length.

**Added by the layer:**
- case maps (`h_map(d_cup)`);
- character filters (`h_filter(d_cdigit)`);
- dedup / runs / run lengths;
- words, reverse words, word count;
- spaces → `_` (inferred literal);
- typed selectors (take k, remove / count via pack).

**Missed:**
- letters only, where the threshold body overfits;
- count upper;
- halves equal;
- count char;
- has char;
- upper ∘ reverse ∘ dedup.

## 3. Regression on the integer-list dev screen (592 tasks)

**Local, every 20th task (30), both arms, 10 s, Python reference:**
- OFF == ON on all 30: identical programs and identical integer work units;
- hidden 5 vs 5;
- the layer installed on 0 tasks;
- results in `results/regress_seq_stride20_*`.

**Earlier defect, caught and fixed:** a clock read in the bidir hook when the layer was inactive.

**Full run:** `experiments/LANG-STR/verda_langstr.sh smoke|full`, for the main session to launch. Pass rule: 0
differing and hidden ON − OFF ≥ −2.

## 4. v1 (text kind, superseded) for reference

On 59 dev tasks: OFF 5 → ON 8 hidden. Files: `results/pilot_dev_*` and the earlier audit numbers above.

## 5. Next

1. POLY-1 persistence of generic procedures with schemas and dependency closures, retrieved by `specialize`.
2. HOLE-1 typed `synthesize`.
3. Native port of seqops (native session).
4. The 256-character bound (decision needed).
5. Floats.
