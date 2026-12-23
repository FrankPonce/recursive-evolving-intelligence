# EXT-3 capability ranking, coverage step 0 (2026-12-20)

**Directive:** Astra's development directive (owner-approved): rank the next capability by (development problems newly
representable) × (then solved).

**How to reproduce:**
- `experiments/EXT-3/capability_rank.py` reads `results/compat_audit_p2.json` (audit with Phase-2 packing and the phase
  map `PHASE_OF`) and writes `results/capability_rank.json`.
- It is re-run after every coverage step. Measured solves then replace the prior.
- It ranks direct function induction only. Natural-language programming is a separate track.

## Ranking

The prior is REI's dev accuracy on compatible tasks at 10 reference s:
- MBPP+: 4/14 = 28.6 % (95 % CI 11.7-54.6 %);
- other sources: the pooled EvalPlus rate, 4/20 = 20 %.

| rank | phase | dev problems newly representable (that phase alone) | full benchmarks (all splits) | expected dev solves (prior) | note |
|---|---|---|---|---|---|
| 1 | **3C strings and chars** | **21** (MBPP+ 10, HumanEval+ 10, LCB 1) | **100** | **5.1** | lang-str's current work; another 36 (full) once combined with 3B |
| 2 | 3G general algorithmic programming | 20 (all LCB) | 116 (112 are AtCoder stdin) | 4.0, an upper bound | almost entirely stdin I/O of competitive problems; the 20 % prior is surely optimistic for them |
| 3 | **3B multi-argument and scalar** | 12 (MBPP+ 9, HumanEval+ 3) | 54 | 3.2 | mostly EvalPlus's bool-as-int inputs, plus untested integer scalars; another 33 (full) with floats |
| 4 | 3E nested sequences and matrices (incl. tuples) | 8 | 30 | 2.1 | another 26 (full) with 3B |
| 5 | 3D sets, dicts, frequency tables | 1 | 2 | 0.3 | rare as a sole blocker |
| 6 | 3F state machines and graphs | 0 | 0 | 0 | cannot be detected from argument types; the fresh set and SM-1 decide its value |

## Requirement sets that unlock the most problems

Full benchmarks; the dev count is in parentheses.

| requirement set | tasks |
|---|---|
| 3G alone | 116 (20) |
| 3C | 100 (21) |
| 3B | 54 (12) |
| 3B + 3C | 36 (7) |
| 3B + floats | 33 (6) |
| 3B + kernel bounds | 33 (5) |
| 3E | 30 (8) |
| 3B + 3E | 26 (8) |
| kernel bounds alone | 16 (1) |
| 3B + floats + kernel bounds | 15 (4) |

## Recommendations

1. **3C strings (lang-str) is the right next step:**
   - top score on dev and on the full benchmarks;
   - typed multi-argument strings (3B + 3C) add 36 more;
   - lang-str's typed argument selection covers exactly that pairing.
2. **3B next, and it should include floats.**
   - Floats are not in the phase list, but "floats + 3B" blocks 33 tasks (6 dev).
   - The 3B tasks themselves are cheap: EvalPlus's bool-as-int inputs need booleans accepted where integers are
     declared, and integer scalars need REI's search tested on number inputs.
3. **3E nested sequences after that** (30, plus 26 with 3B).
4. **3G as defined is mostly stdin parsing of AtCoder problems.**
   - It is a front-end (parse text into typed arguments), not a reasoning capability.
   - A declared stdin-to-arguments parser would unlock it in format, but the low expected solve rate on
     competitive problems puts it after 3B and 3E in practice.
5. **Kernel bounds** (lists over 256 items, |v| > 1e12; 16 alone, 33 with 3B) come from the pinned engine's
   `cosmos.bounded`. They need an owner decision on whether the kernel bound can change. Nothing to build in `rei/`.
6. **3D and 3F barely appear in these public benchmarks.** Their priority should come from the fresh set's part B
   counts (sealed; aggregate counts only) and from SM-1.

## Caveats

- The development split is small (83 MBPP+, 32 HumanEval+, 37 LCB). The priors have wide intervals.
- Phase mapping is by argument and output types only. A task can still need operators that no phase names.
- No problem-specific compiler logic: every capability enters `rei/to_python.py` as a general operator profile
  validated by the differential test.

# Coverage step 1: strings (3C, LANG-STR seqtypes-v0, lang-str 9885001; measured 2026-12-20)

**Code base:** `claude/rei-integrated` with lang-str `9885001`. Strings are lists of code points. Compiler tables and
string tables both checked with no differences; tests pass.

## Representable, full benchmarks (`compat_audit.py --strings`, `results/compat_audit_s1.json`)

| benchmark | before (packing only) | after strings | of which text tier |
|---|---|---|---|
| MBPP+ | 13.5 % | 25.1 % (95/378) | 35 |
| HumanEval+ | 20.1 % | 35.4 % (58/164) | 15 |
| LCB v6 | 18.3 % | 26.9 % (47/175) | 7 |

## Measured solves

52 non-list-functions dev tasks (the development split's representable MBPP+, HumanEval+ and LCB tasks), 10
reference s, lifelong default configuration (`results/pilot_rei_dev_str_{off,on}_10s.json`):

| tier | tasks (hidden-scored) | lang-str off | lang-str on | fit but wrong on hidden (on) |
|---|---|---|---|---|
| text | 14 (13) | 3 | **4** | 6 |
| native | 16 (11) | 3 | 3 | 5 |
| packed (multi-argument) | 20 (12) | 0 | 0 | 5 |
| kernel-scalar | 2 (2) | 0 | 0 | 1 |
| **all** | 52 | 6 | **7** | 17 |

- **Compiled check:** kernel and compiled verdicts agree everywhere (0 disagreements). Typed tasks are scored on the
  benchmark's raw values through `boundary_wrapper`.
- **Measured score for 3C:** 4 hidden-valid out of 14 newly representable text dev tasks. The prior predicted 5.1.
- **The two problems on these tasks:**
  - overfitting: EvalPlus gives only 2-3 visible examples;
  - multi-argument tasks: 0 solved even with typed selectors.

## Next ranking (strings covered; `results/capability_rank_s1.json`)

| rank | phase | dev newly representable | full | score (prior) |
|---|---|---|---|---|
| 1 | 3G (almost all AtCoder stdin) | 20 | 121 | 4.0, an upper bound |
| 2 | 3B multi-argument / scalar (bool-as-int, scalars) | 12 | 56 | 3.2 |
| 3 | 3E nested sequences / tuples | 10 | 35 | 2.7 |
| 4 | 3D sets / dicts | 2 | 4 | 0.5 |

**Kernel bounds** now block **63** tasks alone (9 dev), plus 39 with 3B. Most are strings longer than 256 characters
since the code-point encoding: the second-largest single blocker after stdin. The 256-item bound lives in the pinned
engine (`cosmos.bounded`), so this is an owner decision.

**Recommendation:**
- Solving matters more than coverage now. Multi-argument tasks are representable but 0 are solved, and text tasks
  overfit.
- MULTIHYP (fewer wrong fits) and typed argument selection that actually reaches the arguments are the levers.
- In coverage terms, 3B, then 3E. 3G is a stdin parser front end.

## Step 1 follow-up: why packed tasks solve 0 (LANG-STR selector trace, lang-str pilot_seq_on_10s.json)

**Selectors fire, and they do not fix solving.** Every packed dev task was offered exactly its signature's selectors
(one per argument), and 12 of the 13 visible fits use them. Of the 7 hidden-scored fits, 1 passes (MBPP+ 101, which
also passed without selectors).

**The failures:**
- overfits to 3 visible cases: histogram tricks, words/join where the reference uses replace, a scan/min trick for max
  subarray, an argument selected where primality or min/max arithmetic is needed;
- programs out of reach in 10 s: string XOR, interval primality, an argmax with a custom score, top-k sorted, LCB
  combinatorics.

**Levers:**
1. Generalization from 3 visible cases, through a simplicity or verification prior (MULTIHYP).
   - Not acceptable: giving REI EvalPlus inputs from the hidden set. That breaks the matched-information rule, and
     MBPP+'s visible cases already are its base inputs.
2. Program reach for multi-step arithmetic and argmax (COND/COVER, CONST-1, HOLE-1).

**Consequence for priorities:** on the public benchmarks the next gains come from solving quality, not from new
representation.
