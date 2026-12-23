# EFFORT-1 inventory: which solver decisions can the saved runs answer?

Next-cycle item 5 (HANDOFF.md, main ddfa933): when does extra effort change the outcome enough to justify its cost?

This inventory was made before any benefit number was computed. Sources:
- saved bench_mode outputs under `D:/Repos/rei-build/*/out` (read-only), 730 runs scanned by `inventory.py` (paths,
  arms, budgets and row counts only; `inventory.json`);
- committed results;
- the Observatory (`rei/observe.py`, `experiments/OBSERVATORY`).

Runs on spent or sealed material were skipped by path, unopened. Nothing under `D:\automata-eval` was opened.

## The validity rule

A decision's effect can be estimated **only where both alternatives were actually run on the same task**: in the
same run (same commit, same configuration) and under a work budget, where runs are deterministic.
- Anywhere else, an estimate would be a guess about a counterfactual nobody ran.
- Pairs across runs are not used: the default changed between runs (COVER-4, MH2V, TEACH, NC2, META1V2).
- Wall-budget pairs are kept for reporting only. The value below uses work units.

## Answerable: the alternative was run, paired within one run

| decision | action vs alternative | dev pairs (work 10 s, run dirs under rei-build) | generated pairs |
|---|---|---|---|
| **mh2**: after an incumbent, generate and select alternatives | MH2V on vs off | `mh2/candidates-p1-run2` (+MH2V vs default; 3 sets), `mhc/mh2v-confirm` (default vs -preMH2V; 3 sets) | `m1a/meta1-a` (default vs -noMH2V), 6 budgets 10–13 s |
| **nc2**: after an ordinary failure, run NC2 on the leftover | NC2 on vs off | `nc2/neuro-c2` (run 2, +NC2 vs default), `ncc/nc2-confirm` (default vs -preNC2), `nc4b/nc2-prereg4` (+NC2 vs default); 3 sets each | `m1a/meta1-a` (default vs -preNC2), 6 budgets |
| **sel**: which hypothesis to keep, given MH2's groups | MH2V.1 (whole group support to the verifier) vs MH2V (representatives) | `mv1/mh2v1` (3 sets) | none |
| **budget-up**: a larger allowance from the start | default at B > 10 s vs at 10 s | none for any default: dev at 13 s exists only for META-1 v1's policy (a different arm) | `m1a/meta1-a`, 10 vs 10.5, 11, 11.5, 12, 13 s |
| **budget-retry**: after a failure at 10 s, retry at 60 s | retry vs stop | none | committed `experiments/TEACH/results/2026-12-21/solve`: 862 tasks failed at 10 s and were retried at 60 s |
| **spec**: activate the COVER-4 specialist on a routed task | on vs off | none in the current configuration | `m1a/meta1-a` (default vs -noSPEC), 6 budgets |

**Excluded on purpose:**
- `nc1/neuro-c2`: NEURO-C2 run 1 used the "split" placement, which is a different action.
- `mh1/candidates-p1`: P1 run 1 had MH2's incumbent-protection bug (fixed in b2479f5).
- every run at a budget below 10 s: those are smoke runs.
- `m1d/meta1-default` (META1V2 on vs off): a composite of three changes (policy, bank, bonus), not one decision.

## Not answerable from saved material

- **A "second look" at a found program** (re-check it on more probes, or re-solve it) as an alternative to returning
  it. That was never run separately, except inside MH2's own probes, which the sel pair covers.
- **More budget on dev for any default configuration.** No run kept the arm fixed and varied the allowance on dev.
- **Reallocating allowance between stages inside a solve** (scheduler caps). Never run as an alternative; it only
  changes as a side effect of a larger allowance.
- **Anything about the current main default** (META1V2 in the default and later changes) beyond `m1d`, which mixes
  three changes.
- **Tracker switching.** LIQUID-1 did not save per-event predictions, and the question is TRACKER-SEL's
  (claude/tracker-sel) and EDEN lesson 2's (claude/eden-eye2). Not duplicated here.
- **The Observatory's traces** record what REI chose (groups, verifier scores, routes) but not what the unchosen
  alternative would have returned. They can explain a decision, not price it.
