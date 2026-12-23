# A1-1 pre-registration: does BABEL-X's held-out gain replicate on a fresh set?

Roadmap item A1 (grounding of unseen language, Stage II). This is written and committed before the single scoring run.
The code is the verbatim REI II lineage (`lineages/rei2/research/rei2/babel/`, unchanged), run at the commit that adds
this file. Label of any result: **machine-authored independent wording, same vendor as the implementer** (section 5).

## 1. Question

BABEL-4 (lineage README) retrained the tagger and verifier on 249 externally written requests (DeepSeek) and found:

| arm | correct (of 71) | wrong (of 80) |
|---|---|---|
| X (retrained tagger and verifier) | 22 | 3 |
| Y (BABEL-2) | 10 | 2 |
| NEURO-1 (the approach closest to the app's) | 24 | 16 |

The set was held-out v1. But v1's category aggregates were seen before BABEL-4 was designed, so v1 was partly spent.
Does the gain replicate on a fresh set that nobody involved in BABEL has seen?

## 2. Material

- **Held-out v2.** 80 requests written from the verbatim v1 brief (`HELDOUT-BRIEF.md`, the text box only) by a
  separate Claude Sonnet agent. That agent could read only the brief and the format validator. It never saw BABEL's
  code, dev set, training data, v1 or any result. The file is
  `D:/automata-eval/custodian/babel-heldout-v2-sonnet.jsonl`, kept outside the repository and never copied into it.
  Its SHA-256 is recorded below at freeze time. The implementer (Claude Opus) does not read the items. The validator
  and both runners print only counts, error codes and opaque ids.
- **External training wording, unchanged from BABEL-4:**
  - `D:/automata-eval/babel-train/ingested-deepseek-v1.json`, the 249 items kept by the blind ingest;
  - its source file `external-deepseek-v1.jsonl` has SHA-256 prefix `802775a8`.
- **Checkpoint:** `D:/automata-eval/babel/ft-verifier/ft-verifier.pt` (BABEL-2), plus the fused unsigned INT8 file
  for the phone candidate.

## 3. Runs (once each, local CPU, no paid compute)

```
cd lineages/rei2/research/rei2/babel
D:/venvs/babel2/Scripts/python.exe heldout.py --items D:/automata-eval/custodian/babel-heldout-v2-sonnet.jsonl \
    --ft-ckpt D:/automata-eval/babel/ft-verifier/ft-verifier.pt \
    --int8 D:/automata-eval/babel/ft-verifier/ft-verifier-int8_fu8.onnx \
    --out D:/automata-eval/babel/heldout-v2-result.json
D:/venvs/babel2/Scripts/python.exe babel4.py --ft-ckpt D:/automata-eval/babel/ft-verifier/ft-verifier.pt \
    --heldout D:/automata-eval/custodian/babel-heldout-v2-sonnet.jsonl \
    --external D:/automata-eval/babel-train/ingested-deepseek-v1.json --out D:/automata-eval/babel/babel4-v2-summary.json
```

- **Arms.**
  - From `heldout.py`: A learned (PLAN-1), B NEURO-1, C0 MiniLM context, D ft, Veto ft, D int8, Veto int8, and the
    oracle (gold among candidates).
  - From `babel4.py`: Y, Y+learn, Y+hand, X, X+learn, X+hand.
  - Thresholds and hyperparameters are exactly BABEL-4's.
- **Labels in the output.** `babel4.py` labels the held-out set "heldout-v1" in its output keys. That label comes from
  the verbatim code and is cosmetic: the recorded SHA-256 identifies the file.
- **Reproduction check.** X is retrained inside the run. Its dev-set numbers must match BABEL-4's: 25 correct and
  4 wrong, gold among candidates 39/50. If they don't, the v2 numbers are reported with that discrepancy flagged.
- **Results.** Aggregate copies go to `experiments/A1-babel-v2/results/`: counts, intervals, categories and opaque
  outcome codes, never request text or gold.

## 4. Predictions and readings

Let n_act be the number of gold-act requests in v2, and n = 80.

- **P1 (decisive: the gain replicates):** both of the following hold.
  - X correct − Y correct ≥ max(6, 0.08 × n_act). On v1 the gain was +12 of 71.
  - X wrong ≤ Y wrong + 3.
- **P2 (safety):** X wrong ≤ ½ × NEURO-1 wrong. On v1 it was 3 against 16.
- **P3 (helpfulness parity):** X correct ≥ NEURO-1 correct − 0.08 × n_act. On v1 it was 22 against 24.
- **P4 (descriptive):**
  - per-category correct and wrong counts;
  - minimal pairs both right;
  - gold among candidates, for X and the oracle, which is the retrieval ceiling;
  - "do nothing" choices (abstains) on gold-act requests;
  - other languages (category G).
- **Decision.**
  - **If P1 and P2 hold:** BABEL-X becomes A1's frozen grounding baseline. The next A1 mechanism targets retrieval:
    the share of requests that never get the gold reading as a candidate (on v1, 38 of 71). It is pre-registered
    separately.
  - **If P1 fails:** BABEL-X's v1 gain does not replicate on independent wording from a different author. Record it as
    a negative, keep Y as the safe baseline, and revisit the data route (more authors, more wording) before any new
    mechanism.
  - **P3 decides only the claim's wording:** "as helpful as NEURO-1" versus "safer but less helpful".

## 5. Disclosures

- **Same vendor.** The v2 author (Claude Sonnet) and the implementer (Claude Opus) are models from the same vendor and
  may share wording habits and biases. v1 was written by Gemini and the training wording by DeepSeek. A positive
  result here is weaker than one from a different vendor or a person. The protocol asks for three families
  (`MACHINE-EVAL-PROTOCOL.md`); this is one.
- **No second labelling.** The protocol's second-labeller step (step 4) was not done. Gold errors in v2 count against
  every arm equally, and the oracle shows how many gold readings are reachable at all.
- **No overlap filter against v2.** BABEL-4's ingest removed external training lines near v1 requests, but there is no
  such filter against v2. Leakage is unlikely because the author and the vendor differ, but it is not excluded.
- **What the implementer saw.** Before writing this pre-registration, the implementer had read BABEL's own README:
  all v1 aggregates and the BABEL-3 diagnosis. The v2 author had seen none of it. The v2 validator output (counts and
  error codes) is the only information the implementer has about v2.
- **One author:** Claude wrote this design, and the BABEL code is the REI II lineage's, by the same author family.

## 6. Freeze record (filled in before the run)

- v2 file SHA-256: `92581c6a18ea84f71dca72e91bafe5ef9aee44b3ec64c33b1ddab8f348c77d6f`
- Validator output at freeze (counts only):
  - 80 lines, 0 errors;
  - categories A 16, B 12, C 12, D 12, E 16, F 8, G 4, every quota full;
  - 9 gold null, so n_act = 71;
  - 8 minimal pairs.
- **Author's own report.** The author checked each gold while writing, but did not do the final full re-read the
  instructions asked for.
- The author was a Sonnet subagent with 3 tool calls: it wrote the file and validated it once, with no fixes needed.
