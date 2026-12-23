# ISO-2 result

Pre-registration: `PREREG.md`. The design was frozen at commit `c3d8ad2`; the claims hash was frozen at `a842727`,
which is the commit every Verda job ran (`EXN_SOURCE_COMMIT`). `run.py` is unchanged since then. Result files are in
`results/`:

- the six search histories `search-{ARM}-{REP}.jsonl` (30 evaluations each);
- `judge.jsonl` (24 of 24 judge runs);
- `summary.json`, written by the frozen `summarise()`;
- `provenance.json`, written by the local `summarise` run.

0 errors, 0 bound runs, maximum work over budget 0. Label: **development**, one author (PREREG section 8).

## Readings (as computed by `summarise()`)

Judged held-out AUC on the 1,502 held-out LIST2 laws, at budgets 15k to 960k and seeds 1 to 3. Each arm has 6 values
(2 replicates × 3 seeds). Each baseline has 3 values.

| arm | held-out AUC mean (SD) | validation AUC mean | n |
|---|---|---|---|
| RANDOM | 0.666 (0.010) | 0.687 | 6 |
| EXPERIENCE | 0.657 (0.032) | 0.674 | 6 |
| EVOLUTION | 0.656 (0.028) | 0.672 | 6 |
| V10-FIXED-NOKEEP | 0.633 (0.030) | 0.657 | 3 |
| V2-FIXED | 0.473 (0.060) | 0.514 | 3 |

- **R1 (decisive): no arm beats V10.** Each arm's lead over V10 and the threshold it had to reach, which is
  max(0.03, 2 × the larger SD):

  | arm | lead over V10 | threshold |
  |---|---|---|
  | RANDOM | +0.033 | 0.059 |
  | EVOLUTION | +0.023 | 0.059 |
  | EXPERIENCE | +0.024 | 0.065 |

  All three arms lead V10, but none clears its threshold. The thresholds are set mostly by V10's own spread across
  seeds (SD 0.030).
- **R2: no experiential advantage.** EXPERIENCE minus RANDOM is −0.009 and EXPERIENCE minus EVOLUTION is +0.001;
  the threshold is 0.065.
- **R3: five of six bests drop `keep`.**
  - The exception is EVOLUTION-1, which keeps three `keep` steps and has the lowest fitness, 0.637.
  - A no-keep procedure first appeared at evaluation 2 or 4 in every replicate.
  - Only EXPERIENCE-1 evaluated V10 itself, at evaluation 6 through `prune` (the first generated evaluation). V10
    stayed its best. Its judged values equal V10's on every seed, which also checks that judging is deterministic.
- **R4: small generalization gaps.** Judged validation AUC is within 0.016 of search fitness. Held-out AUC is
  0.011–0.026 below validation.
- **R5 (decision, as written in the PREREG): no arm beats V10, so ISO v1's searchable headroom is exhausted by
  dropping `keep`.**
  - Design language v2 (roadmap P2/P3) before the freeze.
  - V10 is REI-A's fixed procedure.
  - Mechanism: no experiential advantage shown.

## What the searches found (interpretation, not a pre-registered reading)

- **The arms converged on one shape: anti-unify, then a wide search with the whole budget.** EXPERIENCE-0's best is
  `antiunify; search 64 1.0`, which is V10 with k = 64 instead of 16.
  - EVOLUTION-0's best has the same core plus no-op steps. Its judged values equal EXPERIENCE-0's on every seed.
  - RANDOM-1's best (`search 64 0.83` after anti-unify) is close behind.
  - This is the no-keep form of ISO-1's V6-WIDE. In ISO-1, V6-WIDE was the only variant that kept `keep` and still
    reached FIXED.
- **Paired by seed, the wide procedures lead V10 on every seed.** This comparison is exploratory; the PREREG's rule
  compares means against 2 × SD.

  | best procedure | seed 1 | seed 2 | seed 3 |
  |---|---|---|---|
  | EXPERIENCE-0 / EVOLUTION-0 (`search 64 1.0`) | +0.050 | +0.011 | +0.081 |
  | RANDOM-1 (`search 64 0.83`) | +0.040 | +0.011 | +0.071 |
  | RANDOM-0 (`search 32 0.83` + `search 8 0.05`) | +0.018 | +0.004 | +0.053 |
  | EVOLUTION-1 (with `keep`) | +0.004 | −0.042 | +0.035 |
  | EXPERIENCE-1 (= V10) | 0 | 0 | 0 |

  The wide procedures score 0.673–0.685 on all three seeds, while V10 ranges from 0.603 to 0.662. Wide search seems
  to remove much of V10's sensitivity to the seed.
  - With three seeds this remains a hypothesis. It would need its own pre-registration: a paired test over more
    seeds, with `search 64 1.0` named in advance.
  - The fixed rule above stands. ISO-2 does not claim that wide search beats V10.
- **Equal work units, not equal CPU.** Iso-compute bounds work units, not CPU. The wide procedures used about 2.5
  times V10's CPU per judge run (about 4,000–5,000 s against about 1,700 s) on the same machine at the same budgets.
  Any claim that they are better must state this cost.
- **Experience did not help, but it did not hurt either.** EXPERIENCE-0 reached the shared optimum at evaluation 28,
  and EVOLUTION-0 at evaluation 22. EXPERIENCE-1's `prune` found V10 at once, then made no further progress. Pilot 1
  found the same pattern: the taught generators find the obvious edit fast and then stall.

## Deviations from the pre-registration

1. **Venue.**
   - **Searches.** The six searches ran on 4-vCPU on-demand machines:
     - RANDOM and EVOLUTION on CPU.4V.16G (FIN-01 and FIN-02);
     - EXPERIENCE on CPU-TURIN.4V.16G (FIN-03), because the other types were not available.

     Coverage, work and fitness do not depend on the machine. However, EXPERIENCE's `prune` and `rate` read
     measured step CPU (`step_cpu`), so its proposal stream depends on the machine and on timing noise.
     EXPERIENCE's search is therefore not bit-reproducible on other hardware. RANDOM's and EVOLUTION's are.
   - **Judging.** All 24 judge runs ran in parallel on one 32-vCPU on-demand machine (CPU-TURIN.32V.128G, FIN-03),
     not four machines. Judged values are deterministic (see R3), so the venue does not affect them.
2. **Compute and cost.**

   | phase | CPU s | Verda spend |
   |---|---|---|
   | search | 37,970 | $0.66 (balance $436.14 → $435.48) |
   | judging | 59,849 | $0.60 ($435.49 → $434.89) |
   | total | 97,819 | about $1.25 |

   The estimate was about 160,000–190,000 CPU s and $4–8. The run used about half the CPU and less than a third of
   the cost. Wall time was 48–257 minutes per search (EVOLUTION-0 drifted toward k = 64) and 84 minutes for judging.
3. **No interruptions.** No search was resumed. Every machine was deleted by its controller when its job exited; the
   deletion watchdog had nothing to delete. The "poll failed but instance listed" lines in the logs are harmless: they
   appear while `JOB_EXIT` does not exist yet.
4. **Progress peeks.** While the run was going, the owner was given progress reports, including the best procedures
   and their search fitness. No judged value was seen before all judge runs were complete. Nothing in the code or the
   design changed.
