# A1-2 pre-registration: candidate expansion with a two-verifier gate (EXPAND-strict)

Roadmap item A1 (grounding of unseen language, Stage II). This is written and committed before the single scoring run
on held-out v3. The code is in this folder: `harness.py`, `a12.py`, `run_heldout.py`. It is REI's own code, built on
the verbatim BABEL lineage, which is imported and never edited. Label of any result: **machine-authored independent
wording, same vendor as the implementer** (section 6).

## 1. Question

A1-1 showed that BABEL-X (the tagger and verifier retrained on external wording) is the most helpful BABEL
configuration, but its ceiling is retrieval: on v2, 26 of 71 requests never got the gold reading as a candidate. Two
questions:

- Can REI generate the missing readings from what the request itself mentions?
- Can it act on them **without adding wrong actions**?

## 2. Mechanisms (fixed by this commit)

- **EXPAND** (`a12.expand`) keeps BABEL's candidates and adds:
  1. one-step neighbors of every acting candidate: every `render.repair` category, using entities only from the
     request; a one/all flip; and dropping spurious extra operations;
  2. entity skeletons: for each operation, readings built only from the people, titles, days, role, and range or
     part-of-day phrases the request contains, with "one" and "all", and for "move" every destination the request
     supports.

  The candidate sets grow on average from 5.3 to 42.4 per request on the dev set.
- **Decision rule, EXPAND-strict ("E")** (`a12.decide_strict`, y_base = 0):
  - If X's own decision on its own candidates acts, it is kept unchanged.
  - Otherwise, the top-scored reading of the expanded set is acted on only if:
    - it is a reading EXPAND added;
    - X scores it at least θ_y;
    - Y (BABEL-2's verifier, trained independently) also scores it at least θ_y.

    θ_y = 0.80 is Y's own threshold, calibrated on VAL templates by the BABEL-2 rule, not tuned here.
  - Otherwise REI asks, which is a safe outcome.
- **EXPAND-strict-safe ("Es")** works like E, but X's base act also needs Y's score at least 0.1 on that reading.
  0.1 was chosen on the dev set (section 5).
- **Comparison arms:**
  - **X**: BABEL-X as in A1-1, retrained on a cached copy;
  - **Y**: BABEL-2, the current safe baseline.

  The X verifier is cached at `D:/automata-eval/babel/a1-2-cache/x-verifier.pt`. It was retrained with the BABEL-4
  recipe and reproduces BABEL-4's dev numbers exactly: Y 24/3 and X 25/4, both with gold among candidates 39/50. The
  runner records the cache's SHA-256.

## 3. Material

- **Held-out v3 (decisive).** 80 requests written from the verbatim v1 brief by a new Sonnet subagent. The subagent
  could read only the brief and the validator, and had no access to BABEL's code, data, results or any other set.
  - File: `D:/automata-eval/custodian/babel-heldout-v3-sonnet.jsonl`, SHA-256
    `12c5db4ea4e547234e7058682ea1df089df52a5a8d113a1b1ab57667225a5209`.
  - Validator: 80 lines, 0 errors, all quotas full, 9 gold null (so n_act = 71), 8 pairs.
  - The implementer has not seen any item.
- **Secondary (descriptive only; both are spent sets):** held-out v1 (Gemini, SHA prefix `d9f77586`) and held-out v2
  (Sonnet, `92581c6a`).
  - Their aggregates were seen before this design. v2's informed the choice of "retrieval plus gate".
  - They are reported for cross-author consistency and cannot confirm anything. v1 is the only other-vendor set.

## 4. Run (once per file, local CPU)

```
D:/venvs/babel2/Scripts/python.exe experiments/A1-2-retrieval-gate/run_heldout.py \
    --items D:/automata-eval/custodian/babel-heldout-v3-sonnet.jsonl --out D:/automata-eval/babel/a1-2-v3.json
```

The same command runs on v1 and v2, with outputs `a1-2-v1.json` and `a1-2-v2.json`. The NEURO-1, C0 and oracle
references come from the verbatim `heldout.py` on v3, with output `heldout-v3-result.json`. Aggregate copies go to
`results/`.

## 5. Development record (Sonnet dev set, 160 items; seen and used for design)

The dev set was written by a separate Sonnet subagent from the same brief, scaled to 160 items:
`D:/automata-eval/babel-dev/babel-dev-sonnet-v1.jsonl`, SHA-256 `6ea7c34a…`, 142 of them to act on.

| arm | correct | wrong | gold among candidates |
|---|---|---|---|
| Y | 18 | 2 | 61 (Y's candidates) |
| X | 43 | 9 | 63 |
| X + EXPAND, plain argmax | 65 | 26 | 109 |
| Y-agreement gate on everything | 34 | 7 | 109 |
| **E** | **55** | **9** | 109 |
| **Es** | **41** | **4** | 109 |

E's 12 extra correct actions all come from the expanded branch, which made 0 wrong actions. On the implementer's
original dev set (50 requests to act on), E gets 26/4 against X's 25/4.

The policies tried were a sweep over the expanded-branch threshold, a margin rule, Y-support levels and base-first
against joint choice (`sweep.py`). E's thresholds are both Y's calibrated θ rather than swept values. Es's 0.1 was
picked from the sweep.

## 6. Predictions and readings (on v3, n_act = 71, n = 80)

- **P1 (decisive: retrieval plus gate helps without harm):** both of the following hold.
  - E correct − X correct ≥ max(4, 0.05 × n_act) = 4. On dev, +12 of 142 (8.5 %); +4 of 71 is 5.6 %.
  - E wrong ≤ X wrong + 1.
- **P2 (retrieval):** gold in expanded candidates − gold in X candidates ≥ 0.2 × n_act = 14.2. On dev, +46 of 142.
- **P3 (safe variant):** Es correct − Y correct ≥ 0.1 × n_act = 7.1, and Es wrong ≤ Y wrong + 2. On dev, +23 and +2.
- **P4 (descriptive):**
  - E acts taken in the expanded branch;
  - per-category counts, minimal pairs and must-not-act handling;
  - comparison with NEURO-1, C0 and the oracle on v3;
  - the same arms on v1 and v2.
- **Decision.**
  - **If P1 holds:** E replaces X as A1's helpful configuration.
  - **If P3 holds:** Es replaces Y as the safe baseline.
  - **If P1 fails on the wrong-action clause:** the gate is not enough, so verifier quality, not retrieval, becomes
    the next A1 target.
  - **If P1 fails on the correct clause:** the dev gain was Sonnet-dev-specific.

## 7. Disclosures

- **Same vendor throughout.** The dev set, v2 and v3 were all written by Claude Sonnet, and the implementer is Claude
  Opus. The design was tuned on Sonnet wording and is tested on Sonnet wording. A v3 gain may partly be a vendor-style
  match. v1 (Gemini) is the only other-vendor check, and it is spent. The owner chose Sonnet subagents as test-set
  authors. A set from another vendor or a person remains the stronger test.
- **Gold not double-labeled** in any set, as the protocol's step 4 asks. Gold errors count against every arm.
- **One author** (Claude) designed the mechanism, the arms, the predictions and the code.
- **The X verifier is a cached retrain**, not the BABEL-4 run's in-memory model. Its dev reproduction is exact.
