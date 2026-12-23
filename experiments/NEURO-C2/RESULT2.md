# NEURO-C2 run 2 (144016d): ADOPTED under PREREG2

**Run:** Verda Turin 16V, smoke then full run, 0 errors, launched by the main session. Rows: `results/run2/` (and
`run2-smoke/`).

**Changes since run 1:**
- placement `unused`: the ordinary solve gets the full allowance; NEURO-C2 runs only on the allowance a failing solve
  leaves;
- scorer v2: nc2-feat-v2, model nc2-c8dcb7aceab8.

| set | default (D_COVER4 + MH2V) | + NC2 |
|---|---|---|
| work dev592 | 175 / 2 | **177 / 2** |
| work dev83 | 24 / 6 | **25 / 6** |
| work SM55 | 36 / 1 | 36 / 1 |
| total (hidden-valid / wrong fits) | 235 / 9 | **238 / 9** |
| wall 10 s dev83 | 31 / 11 | 31 / 11 |

**Frozen rule:**
- not lower on any work set: yes;
- higher in total: 238 > 235;
- wrong fits not higher: 9 = 9;
- wall dev83 not lower: 31 = 31.
- **Verdict: adopted.**

## What NEURO-C2 solved (from rows; all three hidden-valid, no wrong fit by route `neuro_c2`)

| set | task | operator | argument tuple (a, b) | stage pool / proposals | default |
|---|---|---|---|---|---|
| dev592 | S0-B-C-06 | zip_min: element-wise min | (`d_every2(d_nsort(d_init(x)))`, `d_nsort(unique(x))`) | 400 / 397 | unsolved |
| dev592 | S0-B-L2-02 | zip_max: element-wise max | (`d_nsort(unique(x))`, `d_every2(reverse(x))`) | 400 / 606 | unsolved |
| dev83 | list_functions/c174 | zip_min: element-wise min | (`concat(x, d_nsort(x))`, `d_scan(unique(x))`) | 400 / 391 | unsolved |

All three programs have the form `e_mapi(d_min|d_max(d_tail(flatten(input))), zip(a, b))`, REI's base-language
element-wise combination. Both branches are 2-3 structural steps deep:
- far beyond what bottom-up enumeration reaches in the same budget;
- a non-invertible body (min / max), which COMPOSE's exact complements cannot reach;
- and COMPOSE-1b's partial lookup would need both branches in its pool.

**Stage statistics:**
- NEURO-C2 ran on 319 dev592, 32 dev83, 9 SM55 and 25 wall-dev83 failures, the ones that left allowance unused.
- It found 3 programs, all correct.
- Tasks the default solves are unchanged by construction (placement `unused`).

## Reading

- The placement fix removed run 1's schedule perturbation.
- The target-relative features made the scorer useful: missed actions went from about 85 % to about 60 % on generated
  training traces.
- The gains are small but clean: +3 with no wrong fit and no loss.
- **Next sources of improvement:**
  - more training data from TEACH / DREAM-1 generators and DREAM-2's missed-step traces;
  - higher-order bodies as operators.
