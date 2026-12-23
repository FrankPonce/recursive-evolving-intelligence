# META-1 Stage C: result (rule in PREREG.md, frozen before any META-1 data)

**Verdict:** KEEP THE FIXED POLICY. The learned MH2 policy (extra `META1`) stays opt-in. Conditions 1, 2, 4 and 5 fail;
3 and 6 hold. This is the failure projected in RESULT-AB.md before the run.

**Run:**
- commit b4fb056 (archive: claude/meta-1c);
- launched by the main session on Verda, AMD EPYC 9655 (Turin) 16V, 8 workers, 22 min;
- SMOKE=1 first;
- unit gates OK.

Results: `results/meta1-c/` (`summary.json`) and `results/meta1-c-smoke/`.

Fixed = the default at 10 s. Learned = META1 at B_L = 13 s.

| set | fixed: hidden-valid / wrong | learned: hidden-valid / wrong | fixed work (s-eq) | learned work (s-eq) | MH2 skipped / run (learned) |
|---|---|---|---|---|---|
| dev592 | 182 / 2 | **185** / 2 | 4,834 | 5,625 | 119 / 67 |
| dev83 | 25 / 6 | **23 / 9** | 533 | 604 | 21 / 15 |
| SM55 | 36 / 1 | **37** / 1 | 383 | 283 | 37 / 1 |
| **total** | **243 / 9** | **245 / 12** | **5,750** | **6,513 (+13%)** | |
| wall dev83, 3 runs | 30 / 11; 479.5, 485.4, 483.6 s (median 483.6) | 30 / 12; 493.1, 494.6, 492.3 s (median 493.1) | | | |

Rule:
1. Matched work: **fails**, +13%.
2. Not lower on any set: **fails**, dev83 25 → 23.
3. Higher in total: holds, 243 → 245.
4. Wrong fits not higher: **fails**, 9 → 12.
5. Matched latency: **fails**, median 493.1 vs 483.6 s.
6. Median wall hidden-valid not lower: holds, 30 = 30.

## Per task

**Five gains, all from the larger allowance, none from skipping MH2:**
- dev592 S0A:S0-A-L2-11, S1A:S1-A-L1-12, S1B:S1-B-L1-12, all via conceptgraph at 11.8–12.9 s of work;
- dev83 list_functions/c229, via conceptgraph at 10.9 s;
- SM55 SM0-D3-satreset4-P, via deduce at 2.9 s. This is solved quickly under the larger allowance, because stage caps
  scale with the allowance.

**Three losses, the +3 wrong fits: skipping MH2 removed its wrong-fit protection.** On dev83 list_functions/c070,
c116 and c026:
- the ordinary solve's incumbent was a compose1 program that fits the visible cases but is wrong;
- in the fixed policy, MH2 replaced it with a hidden-valid deduce program (`multihyp:deduce`);
- the learned policy skipped MH2 and returned the wrong compose1 program.

These three tasks are both the dev83 drop (25 → 23, with c229 gained) and the whole wrong-fit increase.

**Why the policy skipped them.** Stage B's gain label was a correctness change caused by MH2, and on the generated
train split that happened only twice. On generated tasks MH2's replacements are almost always neutral. Over all
budgets, it replaced the incumbent on 38 of about 310 solved tasks per budget: 2 corrected, 1 made worse, the rest
unchanged. Replacing a compose1 incumbent happens about 23% of the time there.

So the model could not learn that a likely replacement, especially of a compose1 incumbent, is where MH2's protection
lives. On dev that protection is exactly what MH2V was adopted for.

## Work

Unsolved tasks consumed the whole 13 s allowance: NC2 takes the leftover. Those +3 s per unsolved task outweighed the
savings from skipping MH2 on dev (about 31% solved), as projected. On SM55, where 67% are solved, the learned policy did
use less work (283 vs 383).

## What v2 changes (new frozen rule, PREREG2.md)

1. A suite-level work pool instead of a uniform allowance: extra allowance comes only from work already saved.
2. MH2 is skipped only where it is predicted almost never to replace the incumbent, so its wrong-fit protection is
   kept.
