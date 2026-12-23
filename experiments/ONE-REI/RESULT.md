# ONE REI: result (frozen PLAN.md, commit 0645233)

**Verdict under the frozen rule: FAIL.** On dev592 L2+L3 (320 tasks), learning ON solves 16 against OFF's 9: +7, where
+20 was required. Wrong fits are 1 in both arms, the same task (S0B:S0-B-L3-04). The identity gate passes: OFF reproduced bench_mode's default rows on
592 of 592 tasks. **ONE REI stays off by default**; nothing changes in the defaults.

**Run:**
- commit 0645233 (main ee8d0e9 plus ONE REI);
- launched once by the main session on Verda, AMD EPYC 7B12, work 10 reference s, native3, after a clean smoke run;
- outputs in `D:/Repos/rei-build/or1/out/results/one-rei`. `runs/tasks.jsonl` contains task inputs and stays out of
  git.

Aggregates are copied to `results/one-rei/`: the summary, the environment, data hashes, the runner configuration, the
bench_mode reference summary, and `diagnosis.json`, which holds counts only. No rows, programs or task inputs.
Development material only.

| | OFF | ON |
|---|---|---|
| **L2+L3 hidden-valid / wrong (320)** | **9 / 1** | **16 / 1** |
| L2 (160) | 9 | 16 |
| L3 (160) | 0 | 0 |
| L0 (96) | 96 | 96 |
| L1 (96) | 34 | 33 |
| controls (80) | 43 | 41 |
| OFF on all 592 (scoreboard of record 182 / 2) | 182 / 2 | |
| work on L2+L3 (units) | 3.033e14 | 3.133e14, plus 1.12e12 for eligibility checks |

L2+L3 per family, OFF → ON:

| family | OFF | ON |
|---|---|---|
| S0 | 7 | 9 |
| S1 | 0 | 5 |
| S2 | 0 | 0 |
| S3 | 2 | 2 |

There are 7 gains and 0 losses on L2+L3:
- 6 of the 7 came through compose1 and 1 through decompose-v1;
- every one called 2–4 stored entries, born at L0 (6 uses) or L1 (7 uses);
- 48 ON solves used a stored entry overall: 45 hidden-valid and 3 wrong (one each in L1, L3 and controls).

## Diagnosis (descriptive, from the existing rows only; no rerun, no variant)

**1. Was +20 within reach?** Barely, if at all.
- ORACLE-2 found that only 43 of the 300 failures it could recover use only concepts whose single-concept task REI
  already solves. Those are the only concepts this loop can learn from her own solutions; the others need a concept she
  never solves alone (257 of 300).
- Those 43 span all levels, L1 included, so at most 43 L2+L3 tasks were reachable here. +20 would have needed about
  half of them.
- ON reached 7, about 16 % of that bound. L3 stayed at 0. Most L3 tasks need two or more concepts, and nearly always
  one she cannot solve alone.

**2. Does the loop start only where she learns enough level-1 concepts?** Not simply.

| family | L1 hidden-valid (ON) | L2 gain |
|---|---|---|
| S0 | 11 | +2 |
| S1 | 7 | +5 |
| S2 | 5 | 0 |
| S3 | 10 | 0 |

- S3 learned as much at L1 as S0 and gained nothing; S1 learned less and gained most.
- What separates S1 is that its L2 tasks compose entries she kept: its gains each call 2–4 stored entries (L0 whole
  solutions with L1 subtrees) through compose1.
- So the loop starts where a family's harder tasks are compositions of its easier solutions, not where the L1 count is
  highest. That matches AB-1 and AB-2, where the loop compounds only when the rungs connect.

**3. Did the cap cut off an entry that would have been useful later?** The rows cannot say.
- The cap bound on every one of the 496 ON solves that had eligible entries: 12,528 of 16,496 behaviour groups were
  cut.
- Of 184 stored entries, 154 were offered at least once, 21 were ever used, and 30 were never offered: 25 of those 30
  in S1, the family with the gains.
- Rows record only how many groups were cut, not which. Whether a never-offered entry would have solved a later task
  is a counterfactual the run did not record.
- What the rows do show: the entries that did the work were mostly whole L0 solutions (14 of the 21 used entries),
  which rank high on evidence. A larger cap would mostly add entries that were eligible but, on the evidence, less
  related to the task.
- That S1 has 25 never-offered entries is the one place a cut may have mattered. It is the first thing to examine,
  not a finding.

**4. The lost L1 and control tasks.** There were 4 losses and 1 gain outside L2+L3 (controls 43 → 41 net, L1 34 → 33):

| task | mechanism |
|---|---|
| S0A:S0-A-L1-05 | **displaced**: OFF solved via bidir at 4.7 s of work; ON was offered 8 entries, used none, and ran out of allowance |
| S0B:S0-B-C-06 | **displaced**: OFF solved via NC2 at 9.1 s; ON offered 8, used none, exhausted. The extra vocabulary used up the leftover that NC2 had |
| S3A:S3-A-C-03 | **displaced**: OFF solved via decompose-v1 at 8.0 s; ON offered 8, used none, exhausted |
| S2B:S2-B-C-05 | **wrong entry**: a learned entry led compose1 to a visible fit that fails the hidden cases, where OFF's MH2V selection found the correct program |

The gain outside L2+L3 was control S1B:S1-B-C-01, via compose1 with a stored entry.

So three of the four losses are dilution: eight offered entries, none used, enlarged the search enough to miss a
solution found late. One is a wrong fit through a learned entry. The ranking cannot tell an eligible but unrelated
entry from a useful one, which is how one-phase offering costs a few late solves.

## What it means

- **Learning inside today's solver works, but too little to pass the rule here.** The identity gate held. Every gain is
  traceable to stored entries, with no losses on L2+L3.
- The size of the effect is bounded by what dev592's families let her learn without a teacher (ORACLE-2's 43), and by
  whether a family's harder tasks are compositions of its easier ones (S1 yes; S2 and S3 no).
- **The cost of offering is real but small:** 3 late solves displaced and 1 wrong fit outside the scored levels.
- **Limits:**
  - one run, development material, one budget;
  - the per-entry cut was not recorded;
  - the diagnosis's reach bound comes from ORACLE-2's counts over all levels, not L2+L3 alone;
  - the design choices (one phase, cap 8, evidence ranking) were themselves chosen from dev592 aggregates.
