# SM-1 Stage A RESULT: M1 PASSES, M2 PASSES (development; small absolute numbers)

**Rule:** `docs/research/sm-1-prereg.md`, frozen at `afe8879` before the screen. There is one recorded harness deviation
(the launch script's `git rev-parse` line, before any arm ran; deviation 1).

**Run** (custodian, Verda):
- AMD EPYC 9655, 32 workers, 11.8 min;
- Python 3.12.3 reference backend, accounting v7, 10 reference seconds;
- SM dev generator v2 (io sha256 prefix `1d4168b36fa868d8`, 55 tasks), 8 arms;
- integer-list regression: the 592-task dev screen (io prefix `144536a160704a93`), arms B0, OFF, M1, M2;
- determinism replicate: M2 on SM dev with a different dealing (29 workers).

**Verification here:** `gate.py` rerun on the delivered rows gives a JSON identical to the custodian's `gate.json`
(`results/gate_recomputed.json`). SM rows, the replicate and the gate are in `results/stageA/`. The regression is
summarized without task content in `results/stageA/reg_summary.json`.

## 1. Counts on 55 SM dev tasks (hidden-valid; wrong fits)

| arm | all | learn (T + C1, 26) | predict (P + O, 24) | predict, identified (19) | T | P | O | C1 | C2 | wrong fits | long hidden valid |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 | 4 | 4 | 0 | 0 | 3 | 0 | 0 | 1 | 0 | 0 | 4 |
| B1 (DECOMPOSE) | 5 | 4 | 1 | 1 | 3 | 1 | 0 | 1 | 0 | 0 | 5 |
| I1 (ablation) | 5 | 4 | 1 | 1 | 3 | 0 | 1 | 1 | 0 | 0 | |
| **M1** | **9** | **8** | 1 | 1 | 3 | 0 | 1 | **5** | 0 | 0 | 9 |
| **M2** (M1 + latent completion) | **13** | 8 | **5** | **4** | 3 | **2** | **3** | 5 | 0 | 0 | 11 |
| B1+M2 (reported only) | 10 | 7 | 3 | 3 | 3 | 1 | 2 | 4 | 0 | 0 | |
| B2X4 (B0 at 4×, descriptive) | 4 | 4 | 0 | 0 | 3 | 0 | 0 | 1 | 0 | 0 | 4 |

The numbers are small, and they should be read as such. The material is 55 dev tasks. M1 gains +4 on learn over
max(B0, B1). M2 gains +4 on predict over max(B0, B1) and +4 over M1. Four times the compute adds nothing (B2X4 = B0).
Planning (C2) is 0 in every arm, as expected without `e_bfs`.

## 2. Gates (sm-1-prereg.md section 6)

| gate | requirement | observed | |
|---|---|---|---|
| G1 learn | M1 − max(B0, B1) ≥ +3; at least +2 from SM-produced programs | +4 (8 − 4); all 4 from SM programs | pass |
| G2 predict | M2 − max(B0, B1) ≥ +3; M2 − M1 ≥ +2; both on the identified tasks too | +4, +4; identified +3, +3 | pass, both at the threshold on the identified set |
| G3 wrong fits | ≤ base + 1 | 0 in every arm | pass |
| G4 regression (592) | OFF = B0; H ≥ B0 − 2; WF ≤ B0 + 2; median units ≤ 1.05× | OFF = B0 on every row; B0 114 / 7 WF; M1 and M2 **129** / 7 WF; median units ratio 1.000 | pass |
| G5 integrity | all 0; replicate identical | 0 errors, 0 state changes, 0 over-allowance accepts, OFF = B0 on SM, replicate 55/55 identical | pass |

**Decision: M1 passes Stage A; M2 passes Stage A.** Both go to Stage B (section 6; drafted, not frozen).

## 3. What was solved, and how

M2's 9 solves beyond B0:
- **8 are programs produced by the SM hypotheses**, every one a state register (`e_scan2`):
  - inverse models (C1): parity, modk32, modk53, reset3, from `scan_prev`;
  - final states (P): parity, modk32, from `latent_final`;
  - observation traces (O): modk32, modk53, from `latent_obs`, with output bodies such as `(s − k)` floor-divided by
    `−k`, which equals `[s = 0]` on the states 0..k−1.
- **1 is I1's own window hypothesis:** random3x2s11-O, solved as `e_mapw(left × x)`, a property of that machine.

**Long hidden** (lengths 12-16): 11 of M2's 13 solves are also valid on the long cases. The two O programs (24 nodes)
exceed fuel there, which is the fuel limit SM-0 described.

**Not solved by any arm:**
- every conditional machine's T, P and O (reset, saturating, track, symparity);
- every lock and every random-machine T, P and C2 task.

These were predicted in the prereg. I1's grammar has no conditional, so latent completion finds the machine (identified
in 19 of 24 P/O tasks) but `synthesize` finds no body for its table within 7 grammar nodes. symparity2-T and track6-T
have arithmetic bodies, but they cost about 10,800 and 85,000 `synthesize` candidates, which does not fit SM_SHARE under
v7.

## 4. Points the main session asked to check

**The +15 on the integer-list regression comes from I1's hypotheses, not from SM.**
- All 15 gains over B0 (0 losses) are programs accepted from I1's hypotheses (`induced` true, `sm_induced` false, via
  deduce). Levels: L0 7, L1 8.
- M1 and M2 are identical on all 592 rows.
- On all 15 gain tasks, I1's program was accepted **before any SM code ran** (an empty SM log). Up to that point M1 runs
  exactly the I1 arm's code path (`SMInducer` yields I1's cores first, unchanged, and deduce is deterministic). So I1
  alone solves these same 15 with the same programs: its static gain on these tasks is at least +15.
- SM code ran on 107 of the 592 tasks. Only there could an I1-only arm differ, and only upward: SM spends deduce time
  after I1's cores, so it can only take time away from I1's later attempts. With 0 losses against B0, there is no sign of
  that.
- **No committed LANG-2b result measures I1 statically on these 592 tasks.** Stage A used the 13-concept target set and
  Stage B used trajectories, so a direct number comparison is not possible from existing records. "Matches" therefore
  rests on the construction argument above. An I1 × 592 add-on (the same harness, `--arms I1`, about 1.6 CPU-hours,
  about 3 min on 32 vCPUs) would give the exact figure. It is offered, not required by any gate.
- SM's own programs on the regression: 3 running-sum tasks solved as `e_scan2(pair(s + x, 0), x)`. B0 solves all three
  too, with other programs, so they change no count.

**B1+M2 is below M2: 10 vs 13.** This is a weak echo of tonight's interference pattern, which the run lets us
attribute:
- DECOMPOSE gives deduce half of B0's share (0.1 vs 0.2), and induction runs inside deduce;
- all three tasks M2 solves and B1+M2 misses run out of deduce's time: modk32-P (SM never started), modk53-C1
  (`scan_prev` stopped after 1,728 candidates) and modk53-O (completion found the machine; no body within the time);
- B1+M2 solves nothing M2 misses.

The combination conflicts over time inside one allowance; it is not an interaction between learned knowledge. Since it
is a reported-only arm, nothing is decided from it.

**Evidence change, v1 to v2.** B0 solved 3 P tasks on generator v1 (8 visible cases), through REI-best's sum-mod-k
program. On v2 (24 visible cases) it solves none: the search exhausts before finding it, and B1 recovers only parity-P.
More evidence makes each fit check cost more work. This affects every arm equally, but it means SM-0's v1 counts and
SM-1's v2 counts are not comparable.

## 5. Reading

- The SM mechanisms do what they were designed to do. With supervised state (C1) or latent state completed exactly
  (P, O), LANG-2b's `synthesize` builds real state-machine programs that generalize to unseen and longer sequences. No
  existing arm builds such programs, at 1× or at 4×.
- The reach is the arithmetic class only. Every conditional or table-like machine stays out of reach, because the body
  grammar has no conditional and the kernel's fuel penalizes conditional bodies (SM-0). Representation is the next
  lever (an M3 arm with literals and a conditional grammar), not compute.
- These are static, exam-mode results on 55 dev tasks. Tonight both LANG-2b I1 and CONST-1 passed static screens and then
  failed in trajectories. **Stage B is the real test.**
