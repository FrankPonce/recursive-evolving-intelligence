# SM-1 preregistration: state-machine hypotheses for LANG-2b body induction (Stage A frozen 2026-12-20)

Status: **Stage A frozen** by this commit, before the Stage A screen was run. Stage B (blind confirmatory families) is
specified in section 8 and is frozen separately, when the custodian's material exists. Label: development for Stage A,
confirmatory for Stage B.

Background: `docs/research/sm-0-proposal.md` and `experiments/SM-0/RESULT.md` (SM-0: GO, first ability predict, built on
learn's mechanism). The main session accepted the result and gave these requirements:
- treat learn (T, C1) as the mechanism's first test either way;
- because LANG-2b I1 failed its Stage B (I1 256 vs B1 286 exams at equal work, B0 220), every gate is against
  **max(B0, B1)**, where B1 is DECOMPOSE on every solve;
- add an evidence guard and a wrong-fit guard;
- keep `rei/induce.py`'s behavior byte-identical for its own hypotheses.

## 1. Question

Do two state-machine mechanisms inside REI's shared solver, both feeding LANG-2b's `synthesize`, raise hidden-valid
solves on state-machine tasks at equal v7 work, beyond both the incumbent and the strongest fixed schedule, without
harming the integer-list substrate?
- **M1, supervised state:** the observed-state scan and previous-input scan hypotheses.
- **M2, latent state:** exact table completion, then `synthesize`.

## 2. Mechanism (code at the freeze commit; `rei/induce_sm.py`)

`SMInducer` subclasses `induce.Inducer`. `rei/induce.py` is not modified. `cores` first yields everything I1 yields,
unchanged, and only then tries the SM hypotheses, at deduce chain depth 0, within SM_SHARE = 0.5 of deduce's remaining
time.

| level | hypothesis | rows / search | program |
|---|---|---|---|
| SM1 (M1) | scan_state (same length) | (s = previous target element or 0, x = input element) → target element | `e_scan2(pair(body, 0), input)` |
| SM1 (M1) | scan_prev (same length) | (p = previous input element or 0, n = input element) → target element | `e_scan2(pair(body, d_last(input)), input)` |
| SM2 (M2) | latent_final (every target of length 1) | exact DFS completion of the transition table, Q from 1 + max target up to 6, then rows = completed cells | `d_single(d_last(e_scan2(...)))` |
| SM2 (M2) | latent_obs (same length, at most 3 distinct target values) | DFS completion of the table and an output map, states numbered by first use, smallest Q first; two syntheses | `h_map(out body, e_scan2(...))` |

- **Guards:** integer lists; for SM2, at most 4 distinct input values, all in 0..9, and targets in 0..9.
- **Charges** (existing counters only):
  - `synthesize` charges as in LANG-2b;
  - the completion search charges `generated` per search node, `visits_logical` per simulated step, and `executed`
    per complete consistent table;
  - stops are exact under v7.
- **Search limits:** at most 4 consistent tables per call; 200,000 search nodes.
- The body grammar is LANG-2b I1's, as frozen: + − × mod div abs, constants 0-10 plus data constants, at most 7 grammar
  nodes. **No conditional operator.** The SM-0 diagnostic therefore predicts that conditional and table-like machines
  stay out of reach (the representation failures). This arm does not include CONST-1 literals or the table literal.

## 3. Parameters fixed before the screen, and what was seen

- SM_SHARE = 0.5 was set from one cost probe: at 0.30, `scan_state` on SM0-D1-symparity2-T received 3,904 of the
  10,814 `synthesize` candidates its body needs (a real-time diagnostic count). No solve count was used.
- **Seen before the freeze** (functional smokes; listed so they can be discounted): 3 dev tasks × arms B0/B1/M2/OFF at
  2 s (no solves except none; OFF = B0 on all 3), and arm M1 at 10 s on symparity2-T (not solved) and reset3-C1 (solved,
  hidden-valid, via the induced scan_prev body). Also the SM-0 1×/4× screen of generator v1, the evaluator-side
  diagnostics on v1 and v2, and real-time unit checks of `cores` on 9 dev v2 tasks (outside the solver).

## 4. Material

**SM dev, generator v2** (`experiments/SM-0/dev/`, sha256 prefix of the concatenated io files `1d4168b36fa868d8`):
- 13 machines, 55 tasks: T 13, P 13, O 11, C1 13, C2 5;
- P and O have 24 visible cases (nested: T and C1 use the first 8 of the same pool);
- hidden sets are deduplicated on the converted input.

v1 → v2 counts are in `experiments/SM-0/gen_v2_counts.json`:

| | v1 | v2 |
|---|---|---|
| visible P/O cases | 8 | 24 |
| hidden repeating visible | 5 | 0 |
| internal hidden duplicates | 3 | 0 |
| P identified | 5/13 | 11/13 |
| O identified | 8/11 | 8/11 |
| expressible within caps | 31 | 31 |

**Evidence classes** (material property, exact identification on the visible cases; `results_diag_v2.json`):
- **identified:** the first consistent machine at minimal Q predicts every hidden case. 19 of 24 P/O tasks.
- **undetermined:** the search cap was hit before any machine was found. 5 tasks: modk53-P, modk53-O, reset5-P,
  reset5-O, track6-O.
- No P/O task in v2 is evidence-limited (a found machine failing hidden).

**Regression suite:** the 592-task integer-list development screen (sessions S0A, S0B, S1A, S1B, S2A, S2B, S3A, S3B;
`data/dev/S[0-3][AB]-io.json` in the Verda archive). It is the same material as const-compose's screen. This session
never reads it.

## 5. Arms and run

`experiments/SM-1/screen.py`:
- REI's default configuration (CTX off);
- fixed pre-task state, one `exam()` per task, nothing learned;
- a fresh v7 meter and a fresh inducer per solve;
- Python reference backend (exact; Gate 0 equivalence makes native3 a speed choice only);
- 10 reference seconds.

| arm | schedule | induction | allowance | role |
|---|---|---|---|---|
| B0 | FIXED | none | 1× | incumbent |
| B1 | DECOMPOSE | none | 1× | strongest fixed schedule |
| I1 | FIXED | LANG-2b I1 | 1× | ablation, reported (separates I1's own hypotheses from SM's) |
| M1 | FIXED | I1 + SM1 | 1× | gated |
| M2 ("M1+M2") | FIXED | I1 + SM2 | 1× | gated |
| B1+M2 | DECOMPOSE | I1 + SM2 | 1× | reported only (would need its own prereg) |
| B2X4 | FIXED | none | 4× | descriptive only |
| OFF | FIXED | SMInducer constructed, not installed | 1× | identity check |

Runs:
- **SM dev:** all 8 arms × 55 tasks.
- **Regression:** B0, OFF, M1, M2 × 592 tasks.
- **Determinism replicate:** M2 × 55 SM tasks, rerun with a different dealing (`--shard`/worker split), compared row by
  row on (task, fit, hidden_ok, program, units).

## 6. Outcomes and gates (Stage A)

Notation: H(arm, set) = hidden-valid solves on that set; WF = wrong fits (visible fit, hidden fail). Learn set = T + C1
(26 tasks). Predict set = P + O (24 tasks). Identified predict set = the 19 identified P/O tasks. Base = max(B0, B1),
taken per set.

**G1, learn (M1's test; the first test either way):**
1. H(M1, learn) − Base(learn) ≥ +3, and
2. at least +2 of that margin comes from tasks where M1's solution was produced by an SM hypothesis (recorded
   `induced` and `sm_log`), not by I1's own hypotheses.

**G2, predict (M2's test; the targeted ability):**
1. H(M2, predict) − Base(predict) ≥ +3;
2. H(M2, predict) − H(M1, predict) ≥ +2 (latent completion must add over supervised-state hypotheses);
3. **evidence guard:** both margins also hold on the identified predict set alone, so gains cannot come only from
   undetermined tasks, where a correct guess would be luck.

**G3, wrong-fit guard** (for each of M1 and M2): WF(Mx, SM dev) ≤ WF(Base arm) + 1, where the base arm is whichever of
B0, B1 has more hidden-valid solves on all 55 (ties: B0).

**G4, regression** (integer lists, 592 tasks):
1. OFF identical to B0 on every row (task, fit, hidden_ok, program, units);
2. H(Mx) ≥ H(B0) − 2;
3. WF(Mx) ≤ WF(B0) + 2;
4. median work units per task ≤ 1.05 × B0's.

**G5, integrity, all 0:**
- errors;
- state changes;
- over-allowance accepts;
- OFF/B0 differences on SM dev;
- determinism-replicate differences.

**Decisions.**
- **M1 passes Stage A** if G1, G3 (M1), G4 (M1) and G5 hold.
- **M2 passes** if G2, G3 (M2), G4 (M2) and G5 hold. M2 contains M1, so an M2 pass with an M1 fail is reported as
  "latent completion adds, supervised-state hypotheses alone do not meet G1".
- A passing arm goes to Stage B. A failing arm is recorded as a negative, and is not retuned on this material.

**Reported, not gated:**
- per format, ability, class and machine;
- I1 and B1+M2;
- B2X4 (extra compute: whether Mx at 1× reaches B0 at 4× is reported, LANG-2b's bar, but not a gate here);
- long-hidden validity (fuel-bound);
- C2 (expected 0: no `e_bfs`);
- work per solve;
- SM hypothesis logs.

## 7. Sample size and expectations (stated before the run)

- Stage A is small: 26 learn and 24 predict tasks. Its gates are a mechanism screen (a +3 bar, as in LANG-2b Stage A),
  not a significance test. Adoption requires Stage B.
- From SM-0's diagnostics, `synthesize` finds bodies for at most 5 T and 9 C1 tasks in real time. Under v7 and
  SM_SHARE some of these may not fit the allowance. For predict, arithmetic machines are within reach; conditional and
  table-like ones are not (no conditional in the grammar), so G2 is demanding.
- A failure of G2 with a pass of G1 would point at representation (literals and a conditional grammar, an M3 arm) as the
  next step, as SM-0 recommended.

## 8. Stage B (confirmatory; to be frozen when the custodian's material exists)

- **Material:** the SMC pool from the blind author's brief (`sm-0-proposal.md` section 7), converted with generator v2
  (P/O 24 visible cases, hidden deduplication) using custodian seeds, and validated by `validate.py` (to be written
  before authoring: format, exact conversion, non-isomorphism to dev, reachability). Implementers never read it.
- **Arms:** only those that passed Stage A, plus B0, B1, B2X4 (descriptive) and OFF.
- **Gates:** G1-G5 with the same structure. Thresholds scale with the pool (expected about 110 tasks). The ability gain
  must be ≥ +6 and pass an exact one-sided sign test on discordant tasks against Base, p ≤ 0.05, Holm across M1/M2. Also
  ≥ 0 in at least two thirds of the families. The regression gate is unchanged.
- **Determinism replicate** on a second machine.

## 9. Cost

- **SM dev:** 7 arms at 10 s plus B2X4 at 40 s, over 55 tasks (6,050 reference seconds), plus the replicate (550).
- **Regression:** 4 × 592 × 10 s (23,680 reference seconds).
- Total about 30,000 reference seconds; Python runs at about 0.5 wall-seconds per reference second, so about 4.2
  CPU-hours. On a 32-vCPU Verda machine, about 15 minutes wall time: under $1 at $0.40/h.
- Script: `experiments/SM-1/verda_sm1.sh` (LF; `smoke`, then `full`). The main session launches it.

## Deviations (recorded after the freeze)

1. **Harness, launch script only, before any arm ran** (2026-12-20). The first Verda launch of `verda_sm1.sh` from
   `afe8879` stopped within a minute. Under `set -e`, `git rev-parse HEAD >> $O/env-$1.txt` failed because the archive
   has no `.git`. The custodian relaunched with that one line changed to
   `(git rev-parse HEAD 2>/dev/null || echo afe8879-archive) >> $O/env-$1.txt`; everything else was byte-identical to
   `afe8879`. The same change is applied on the branch. No arm, task, gate or parameter is affected. (`screen.py`
   records the commit with a non-failing `git rev-parse`, which gives an empty string in the archive; the archive
   provenance is the custodian's.)

## 10. Stage A′ (addendum, 2026-12-20, written before the A′ run)

Approved by the main session after Stage A. The new REI default is DECOMPOSE on every solve (B1) + STORE-1 + native3.
STORE-1 acts only when a solution is learned, and native3 is exact under v7, so in this static exam-mode screen the new
default equals B1. Stage A′ is one Verda run (`experiments/SM-1/verda_sm1_aprime.sh`). The code is Stage A's, plus an
`i1=False` flag in `SMInducer` (default unchanged) and the arms below in the same harness.

**Runs:**
- SM dev (v2, 55 tasks): M2s, B1r, B1+M2r, B1+M2sr; plus B0, B1, M2 again, for cross-run identity with Stage A.
- 592 integer-list regression: I1, M2s, B1, B1r, B1+M2r, B1+M2sr; plus B0 again, for identity.

**Arms:**

| arm | schedule | induction | role |
|---|---|---|---|
| M2s | FIXED | SM2 hypotheses only (I1's own hypotheses off) | gated (Stage A′) |
| I1 (on the 592) | FIXED | LANG-2b I1 | measurement: the exact static I1 number on the regression (Stage A's construction argument says ≥ 129) |
| B1r | DECOMPOSE with deduce 0.2 (from decompose; macfac and conceptgraph keep their absolute time) | none | tuning |
| B1+M2r | the same | I1 + SM2 | tuning |
| B1+M2sr | the same | SM2 only | tuning |

**Gates for M2s** (Base = max(B0, B1) per set, as in Stage A; B0 and B1 from this run):
1. learn: H(M2s) − Base ≥ +3, of which at least +2 from SM-produced programs;
2. predict: H(M2s) − Base ≥ +3, and ≥ +3 on the 19 identified tasks;
3. wrong fits on SM dev ≤ the base arm's + 1;
4. regression (592): H ≥ B0 − 2, WF ≤ B0 + 2, median work units ≤ 1.05 × B0's;
5. integrity, all 0:
   - errors, state changes, over-allowance accepts;
   - B0, B1 and M2 on SM dev, and B0 on the 592, differing from Stage A's rows on (task, fit, hidden_ok, program or
     program hash, units).

**M2s passes Stage A′** if 1-5 hold. Only then can it replace M2 in Stage B.

**Tuning arms (reading rule, not a gate).** "M2 is additive to the new default under the rebalance" if
H(B1+M2r) − max(H(B1), H(B1r)) ≥ +3 on SM dev **and** ≥ 0 on the 592 regression. The same rule is read for B1+M2sr.
B1r − B1 on both sets is the cost or benefit of the rebalance alone. A tuning result is not adopted from this run: any
change to the default schedule needs its own preregistration on the default's own material.
