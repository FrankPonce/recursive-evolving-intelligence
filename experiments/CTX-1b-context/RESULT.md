# CTX-1b result (2026-12-19)

**Verdict under the frozen rule: P (LOCAL+MEM+ACT) is NOT adopted.** Two independent reasons:
1. **Rule 1 fails on the family criterion.** 4 of 8 families have a positive returning mean; the frozen minimum is 5.
2. **Integrity fails on two of nine counts:**
   - 4 of 40 determinism pairs differ in their budget counters;
   - 90 solves overshot the per-task allowance by more than the 0.05 reference-s bound (at most 0.17 s).

The other rules pass:
- rule 1's sum and win/loss criteria;
- rule 2 (no harm on new contexts);
- rule 3 (controls);
- rule 4 (manipulation).

This is recorded as a negative result under the pre-registered rule. Nothing was rerun or tuned. The material is spent
for confirmatory use.

Run: freeze commit `d9e8a5d` (PLAN "Frozen"), 4 Verda CPU.16V.64G (3 × EPYC 7B12, 1 × EPYC 7B13), launched 16:33 and
finished 19:03; about $1.42. Every machine verified the sealed hashes (16 of 16) before starting. Complete: 200 of 200
sessions, 11,200 exams.

## Performance (primary: 4 streams × 1 replicate; the determinism replicate is excluded)

L1-L3 hidden-valid solves over sessions 2-8, mean per stream:

| arm | FRESH | LOCAL | LOCAL+MEM | **LOCAL+MEM+ACT (P)** | LOCAL+MEM+RAND |
|---|---|---|---|---|---|
| mean per stream | 9.25 | 9.25 | 9.25 | **13.25** | 9.25 |

FRESH, LOCAL, LOCAL+MEM and RAND produced identical per-session counts. Only relevance-based activation changed what
was solved.

**P − LOCAL**

| | blocks | sum | W/L/T | positive families | rule | outcome |
|---|---|---|---|---|---|---|
| returning | 16 | **+13** | **7/0/9** | **4 of 8** | sum > 0, W > L, ≥ 5 of 8 families | sum and W/L pass; families **fail** |
| new contexts | 12 | +3 | 3/1/8 | 3 of 8 | sum ≥ −3 | **pass** |
| controls | per-stream mean +1.75 (+3, +5, −1, 0) | | | | ≥ −2 per stream | **pass** |

- Returning family means: F0 0, **F1 +4.0**, F2 +1.0, F3 0, F4 0, F5 0, F6 +0.5, F7 +1.0. The gain is concentrated
  in F1.
- **Cold-start recurrence** (returning blocks; reported, not part of the rule): +13, 7/0/9, **5 of 8** families.
- **Overlap sensitivity** (the 38 sealed overlap ids excluded; 595 rows across arms): returning +11, 7/0/9, 4 of 8;
  new contexts +2.

**Attribution**
- **Relevance, P − RAND, returning** (rule 1 criteria): +11, 7/2/7, 3 of 8 families. The sum and W/L pass, the
  families fail, so the gain is not credited to relevance under the frozen criteria.
- **New contexts:** P − RAND +5.
- **P − LOCAL+MEM and P − FRESH** equal P − LOCAL (+13 returning, +3 new).
- **LOCAL − FRESH** = 0 in every block, as CARRY-1 predicted.

**Manipulation (frozen rule 4): passes.**
- 3,175 of 3,196 eligible paired tasks (99.3 %) had different ACT and RAND activated sets.
- Both arms activated 3.987 memories per task on average (comparable opportunity). Only-ACT 0, only-RAND 0,
  neither 4.

## Integrity

| count (must be 0) | value |
|---|---|
| exam state changes (11,200 exams) | 0 |
| restore fingerprint mismatches | 0 |
| task errors | 0 |
| trajectory inconsistencies | 0 |
| lockstep violations | 0 |
| **budget violations** (task spend > 10 + 0.05 reference s) | **90** (71 in the primary replicates) |
| missing dependencies | 0 |
| determinism missing pairs | 0 (exact coverage, 40 of 40) |
| **determinism differing pairs** | **4** |

**Determinism detail.** All 40 pairs (5 arms × 8 sessions of `F0-F3:XYZW`, primary on machine 0, replicate on machine
1, both EPYC 7B12) are identical in:
- every row: outcome, route and program hash;
- the learned-state fingerprints.

4 pairs differ only in budget counters: FRESH s6, and LOCAL+MEM s2, s3, s4.
- Charged work differs by under 0.1 %.
- Exhausted-task counts differ by 1-5 (for example 71 vs 66).
- Concept-memo hit counts also differ (for example 8,015 vs 8,141). The memo is a per-process cache, and process
  history differs between the machines: machine 1 ran 10 jobs on 8 workers, machine 0 ran 5.
- **Candidate cause (unverified):** a memo hit and a memo miss reach the allowance check at different points near
  exhaustion, so where an unsolved task stops can depend on the process's earlier jobs. Outcomes were unaffected in
  these pairs.
- Both final smokes had shown exact determinism (40 of 40 and 80 of 80), but at 1 reference s per task.

**Budget-violation detail.**
- 71 of 16,000 primary solves (0.44 %) spent more than 10.05 reference s; the maximum was 10.17 (1.7 % over).
- By arm: FRESH 6, LOCAL 6, LOCAL+MEM 6, ACT 25, RAND 28.
- The records keep only per-session counts and maxima, so whether any overshooting solve succeeded inside its overshoot
  cannot be determined from them.
- The ACT/RAND excess is symmetric across the primary contrast's control. It cannot by itself explain P − RAND, since
  RAND overshot as often as ACT.

**Speed flags (informational):** 9 % of sessions.

## What this does and does not show

- Descriptively, relevance-based activation of persistent dependency-complete memory was the only intervention that
  changed outcomes: 16 more L1-L3 solves over 4 streams (13 returning, 3 new), no returning losses, and no harm on new
  contexts or controls.
- Under the frozen rule it is not adopted. The gain is too concentrated (4 of 8 families), and integrity did not hold
  exactly.
- The integrity failures are small (sub-0.1 % accounting differences, sub-2 % overshoots in 0.44 % of solves). They do
  not change any outcome row in the determinism pairs. Still, the frozen rule says any nonzero count fails, and that is
  what is recorded.

## Next (for the owner's and advisor's decision; not run)

1. Diagnose the counter divergence: reproduce the 4 pairs locally with memo state controlled (cold memo per task, or
   memo disabled) and check whether the counters converge. Also locate the code path that charges past the allowance
   check (maximum 0.17 s).
2. If the memo or check placement is the cause: fix, re-verify determinism across processes with different histories
   (not only the same process), and only then consider a fresh confirmatory run on new sealed material. These F
   families are spent.

Files: `results/ctx1b-summary.json` (merged summary), `results/ctx1b-determinism.json`, `results/ctx1b-check.log`,
`results/ctx1b-merge.log`. Session records (private): `D:\automata-eval\ctx1b-full\`.

## Erratum (2026-12-19, after the advisor's review; the original text above is left unchanged)

Neither correction changes the verdict, the rule evaluation, the paired analyses or the manipulation check. All four
were already computed on the primary replicates only.

1. **RAND is not identical to the other controls.** Above, "FRESH, LOCAL, LOCAL+MEM and RAND produced identical
   per-session counts" is wrong for RAND.
   - FRESH, LOCAL and LOCAL+MEM are identical session by session.
   - RAND has the same aggregate mean (9.25) but different outcomes per stream:

   | stream | LOCAL | RAND | ACT |
   |---|---|---|---|
   | F0-F3:XYZW | 7 | 7 | 14 |
   | F0-F3:ZWXY | 11 | 12 | 18 |
   | F4-F7:XYZW | 10 | 8 | 11 |
   | F4-F7:ZWXY | 9 | 10 | 10 |
   | total | 37 | 37 | 53 |

   ACT exceeds LOCAL in all four streams.
2. **The per-arm totals in the frozen summary included the determinism replicate.** These are the cold-start,
   control, realized-computation and mechanism totals. Corrected, primary replicate only (`erratum.py` →
   `results/ctx1b-erratum.json`):

   | primary only | FRESH | LOCAL | LOCAL+MEM | ACT | RAND |
   |---|---|---|---|---|---|
   | cold starts (reported 12 / 12 / 12 / 31 / 16) | 10 | 10 | 10 | 23 | 13 |
   | controls (reported 180 / 180 / 186 / 190 / 173) | 140 | 140 | 144 | 147 | 134 |
   | solutions using an activated memory | 0 | 0 | 0 | 118 | 23 |

The original `results/ctx1b-summary.json` and the session records are preserved as produced.
