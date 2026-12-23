# SCHEDULER2 result (claude/scheduler2 cc8a14a; Verda Turin 16V, 2026-12-21; development material only)

Run: `experiments/SCHEDULER/verda_scheduler2.sh` with BASE = main bac4afe; smoke first, then the full run (119 min).
Records: `results/scheduler2/` (verdict.txt, identity.txt, run.log, every bench_mode row) and `results/scheduler2-smoke/`.
Arm: NEW+ALL+M2r+W2 (single-shot default = profile + D_COVER4 + MH2V).

## Identity with no specialist (rule (a) of both verdicts)
Work 10 s, 8 workers x 1 core: rows identical to main on dev592 / dev83 / SM55 under legacy-256 and seq-8192 (6 of 6).

## Scheduler-installed specialists: DO NOT ADOPT
COND only (rei.poly is not on main, so the POLY part of the rule stays pending), seq-8192, 8 workers x 1 core:

| set | fixed work (work 10 s) none -> cond | fixed latency (wall 10 s) none -> cond |
|---|---|---|
| dev592 | 175/2 -> 174/2 | 193/5 -> 193/5 |
| dev83 | 24/6 -> 23/7 | 31/11 -> 30/12 |
| SM55 | 36/1 -> 36/1 | 42/0 -> 42/1 |

(hidden-valid / wrong fits). COND ran after ordinary reasoning failed on 491 dev592 work tasks and was accepted on 53,
but its reserve (0.1 x S0 from the baseline's tail) cost about as many tail solves as it added: (b) and (c) fail. The
scheduler stays installed with no specialist by default (rows unchanged).

## Portfolio with the selector: DEFAULT FOR MULTI-CORE LAYOUTS
Wall 10 s, 2 workers x 4 cores, seq-8192; every member's fit goes to MH2V's grouping and verifier rerank:

| set | serial | portfolio + selector | selector replaced the incumbent |
|---|---|---|---|
| dev83 | 31/11 | 35/10 | 10 of 77 |
| dev592 | 193/5 | 196/5 | 22 of 592 |

(i) higher in total and not lower on either set, (ii) wrong fits not higher, (iii) identity, (iv) unit gate: all true.
Work-budget determinism: the forked portfolio (4 cores) and the sequential executor (1 core) give identical rows on
dev83 (77 of 77). Compared with PARALLEL-B without the selector (dev592 193/5 -> 201/8, rule (ii) failed), the selector
removes the extra wrong fits.
