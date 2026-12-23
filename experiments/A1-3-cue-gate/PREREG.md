# A1-3 pre-registration: more varied external training wording (X2) under EXPAND-strict

Roadmap item A1. This is written and committed before the single scoring run on held-out v4. The code is in this
folder: `harness3.py`, `a13.py` and `run_heldout3.py`, plus A1-2's `a12.py`. The BABEL lineage is imported verbatim and
never edited. Label of any result: **machine-authored independent wording, same vendor as the implementer**
(section 6).

## 1. Question and how it changed during development

A1-3 set out to cut BABEL-X's own wrong actions. A1-2's E inherits all 7 of its wrong actions on v3 from X's base
picks. Development (section 5) found no gate that does this cheaply: a cue-consistency veto, reranking and a margin
rule each lose about one correct action per wrong one avoided.

The data route did raise helpfulness on dev. X2 is the tagger and verifier retrained on internal wording, DeepSeek's
249 requests and 247 new Sonnet-written requests, including hard cases.

The question tested here: **does X2 make EXPAND-strict more helpful (E2 against E) without adding wrong actions, and
does that hold on other-vendor wording?**

## 2. Arms (fixed by this commit)

| arm | what it is |
|---|---|
| **E2** | EXPAND-strict (A1-2's `decide_strict`, unchanged) on X2 |
| E | A1-2's configuration (X with EXPAND-strict) |
| X2 | X2's own decisions on its own candidates |
| X | BABEL-X |
| Y | BABEL-2, the safe baseline |

- **X2's thresholds.** θ_x = 0.74 is picked by the BABEL-2 rule on VAL templates, not tuned here. θ_y = 0.80 is
  unchanged.
- **Training data.** `external-sonnet-v1.jsonl` (SHA-256 `4ed1f3cc…`) holds 500 requests, written by three Sonnet
  subagents from the verbatim `TRAIN-BRIEF.md`. Four batches used the brief's four voices. The fifth targeted hard
  cases: unusual exclusions, implicit one/all, must-not-act requests that mention events, and three or more
  constraints.
- **Blind ingest** (`train_ingest.py`) kept 247 requests, 52 of them gold null. It dropped:
  - 148 containing a dev-set test phrase;
  - 100 near a request in held-out v1, v2 or v3 or in the Sonnet dev set;
  - 5 with span errors.

  The ingested file is `ingested-sonnet-v1.json`, and the runner records its SHA-256. v4 did not exist when the training
  data was written and filtered.
- **Caches.** The X2 verifier is cached at `D:/automata-eval/babel/a1-3-cache/x2-verifier.pt`. The runner records
  both cache hashes and the ingest hash.

## 3. Material

- **Held-out v4 (decisive).** 80 requests from the verbatim v1 brief, written by a new Sonnet subagent that could read
  only the brief and the validator.
  - File: `D:/automata-eval/custodian/babel-heldout-v4-sonnet.jsonl`, SHA-256
    `a76cdd4bf9d931827fbd59c907b7c84e7ccda47b2ca370f6de7d667b77c47096`.
  - Validator: 80 lines, 0 errors, all quotas full, 10 gold null (so n_act = 70), 8 pairs.
  - Unseen by the implementer.
- **Held-out v1 (pre-registered secondary: the other-vendor check).** Written by Gemini, SHA prefix `d9f77586`. It is
  spent, but it is the only non-Sonnet set. Because X2's new data is Sonnet-written, a gain that appears only on
  Sonnet wording would be a vendor-style effect.
- **References on v4:** the verbatim `heldout.py` (NEURO-1, C0, the oracle).

## 4. Runs (once each, local CPU)

```
D:/venvs/babel2/Scripts/python.exe experiments/A1-3-cue-gate/run_heldout3.py \
    --items D:/automata-eval/custodian/babel-heldout-v4-sonnet.jsonl --out D:/automata-eval/babel/a1-3-v4.json
D:/venvs/babel2/Scripts/python.exe experiments/A1-3-cue-gate/run_heldout3.py \
    --items D:/automata-eval/custodian/babel-heldout-v1.jsonl --out D:/automata-eval/babel/a1-3-v1.json
(cd lineages/rei2/research/rei2/babel && D:/venvs/babel2/Scripts/python.exe heldout.py \
    --items D:/automata-eval/custodian/babel-heldout-v4-sonnet.jsonl --ft-ckpt D:/automata-eval/babel/ft-verifier/ft-verifier.pt \
    --int8 D:/automata-eval/babel/ft-verifier/ft-verifier-int8_fu8.onnx --out D:/automata-eval/babel/heldout-v4-result.json)
```

## 5. Development record (seen and used)

| arm | Sonnet dev (160; 142 to act on) correct / wrong | implementer dev (58; 50 to act on) correct / wrong |
|---|---|---|
| Y | 18 / 2 | 24 / 3 |
| X | 43 / 9 | 25 / 4 |
| E | 55 / 9 | 26 / 4 |
| X2 | 53 / 8 | 24 / 3 |
| **E2** | **62 / 9** | 25 / 3 |
| E + cue veto τ 0.7 (`a13.py`) | 52 / 6 | 24 / 3 |
| E2 + cue veto τ 0.7 | 53 / 7 | 23 / 2 |

- **Gold among candidates on Sonnet dev:** X 63, X2 68, expanded 109 for both.
- **Margin gate on E2** (asking when the top two acting readings are within m): the wrong-to-correct ratio of the
  removed acts is about 1:3 for every m from 0.02 to 0.15. It is not used.
- **The Sonnet dev set's gain is not seen on the implementer's dev set:** E2 is 25/3 against E's 26/4. The training
  data and the Sonnet dev set share a vendor, but no dev request is in the training data (ingest filter).

## 6. Predictions and readings

- **P1 (decisive, v4; n_act = 70):** both of the following hold.
  - E2 correct − E correct ≥ max(3, 0.04 × n_act) = 3. On dev, +7 of 142 (4.9 %), which would be +3.4 of 70.
  - E2 wrong ≤ E wrong + 1.
- **P2 (other vendor, v1; n_act = 71):** E2 correct ≥ E correct − 1 and E2 wrong ≤ E wrong + 1, so no regression on
  Gemini wording. A1-2 measured E on v1 at 24 correct and 4 wrong; the run recomputes it.
- **P3 (descriptive):**
  - X2 against X;
  - gold among candidates;
  - must-not-act handling;
  - per-category counts;
  - NEURO-1, C0 and the oracle on v4;
  - Y against everything.
- **Decision.**
  - **If P1 and P2 hold:** E2 becomes A1's helpful configuration, and external training wording is confirmed as the
    main lever.
  - **If P1 holds and P2 fails:** the gain is vendor-specific. Record it as such, keep E, and get non-Sonnet
    training and test data (the owner pastes from another vendor) before the next claim.
  - **If P1 fails:** the dev gain did not transfer. Keep E.
  - **Either way:** cutting X's own wrong actions remains open. It needs a new verifier objective, not gates.

## 7. Disclosures

- **Same vendor throughout.** The training data (new part), the dev set and v2-v4 are all Sonnet-written, and the
  implementer is Claude. v1 (Gemini) is the only other-vendor check, and it is spent: its aggregates were seen in
  A1-1 and A1-2.
- **No gold double-labeling,** in any set.
- **The 5-hour usage limit** interrupted the three training-data authors. All five batch files were complete
  (100 lines each) when checked afterwards, and none was edited by the implementer. The implementer did not read the
  training items; ingest prints counts only.
- **One author** (Claude) designed everything here.
