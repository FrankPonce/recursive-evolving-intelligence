# MH2V.1: the verifier sees MH2's whole group support (frozen rule)

**Status:** frozen 2026-12-21, before any MH2V.1 benchmark result. Branch `claude/mh2v1`, from main 44658fa.

## The defect (NEURO-A, claude/observatory 46bd7af, experiments/OBSERVATORY/mh2v1_audit.py)

MH2 hands `verifier.select()` the incumbent plus ONE representative per kept behavior group. The verifier then regroups
only those, so its agreement features describe the representatives:
- `agree` falls to 1;
- `group_share` becomes 1/n;
- `n_groups_frac` and `in_largest_group` lose MH2's support.

The local DEEP trace lost support for 9 of 9 handed-off hypotheses. A 6-source incumbent group reached the verifier as
`agree` = 0.25 (1 source).

## How the verifier was trained (feature semantics)

`experiments/VERIFIER/gen.py` (claude/verifier-p3) captured the training hypotheses under MULTIHYP version 1 with no
verifier model loaded. That version passed `select()` the incumbent and EVERY alternative:
- deduplicated by syntax, with the first route kept;
- capped at `MAX_HYP` = 8;
- regrouped by the verifier on its own probes (`multihyp.probes`).

So at training time:
- `agree` = distinct routes (`via`) among the syntax-distinct programs of a behavior group. Variants from one route
  counted once, and two routes that found the identical program counted once, because the duplicate was dropped
  first.
- `group_share`, `n_groups_frac`, `in_largest_group` and `probe_agreement` were computed over the whole hypothesis set.

**MH2V.1 restores parity.** MH2 passes every syntax-distinct member of its kept groups:
- the incumbent, then each group's simplest member, then the rest round-robin, in collection order;
- syntax duplicates keep their first route;
- capped at `verifier.MAX_MEMBERS` = 32 so that no kept group is dropped.

The verifier computes every feature over that set exactly as in training, with the same probes and the same code. The
chosen hypothesis maps back to its MH2 group, and MH2 returns that group's program as before. **No retraining is
needed.**

Two known differences from the training distribution, recorded and not corrected:
1. Training sets had at most 8 hypotheses; MH2's can have more. `n_hyps` is already clipped at 8 in the features, and
   the share features are ratios.
2. An identical program found by two routes counts once, as in training. Counting it twice would be a new feature
   definition, needing feature v2 and retraining.

**Unchanged:** candidate generation, grouping, the cap, rerank-only (an abstention keeps the incumbent), and the lower
work limit that keeps the incumbent when selection is exhausted.

**Extra and arm:**
- `MH2V1` (replaces MH2V in the profile);
- `NEW+ALL+M2r+W2+MH2V1` = the current main default with MH2V replaced by MH2V1.

The portfolio-with-selector (main's multi-core default) uses the same `select_mh2`, so it gets MH2V.1 in that arm too.

## Run (`experiments/MH2V1/verda_mh2v1.sh`, SMOKE=1 first)

Arms:
- `NEW+ALL+M2r+W2`: the current main default (D_COVER4 + MH2V + TEACH, portfolio auto);
- `NEW+ALL+M2r+W2+MH2V1`.

Runs:
- single shot, work 10 s, fresh state, native3, seq-8192, on dev592, dev83 and SM55;
- wall 10 s on dev83, three independent runs per arm.

## Frozen rule

MH2V.1 replaces MH2V in the single-shot default only if all of these hold, vs the current default:
1. hidden-valid is not lower on any work set;
2. hidden-valid is higher in total over the work sets;
3. total wrong fits over the work sets are not higher;
4. the median of the three wall 10 s dev83 runs of hidden-valid is not lower.

Otherwise MH2V.1 stays an opt-in extra.

**Reported regardless:**
- per-task differences, and which way each selection changed (incumbent kept vs replaced, in both arms);
- verifier hypotheses per selection (`n_hyps`);
- selections exhausted;
- each wall run;
- MULTIHYP-2's two flips, if they recur.

## Base note (added 2026-12-21 when merging main 9a21cca, before any MH2V.1 result; the rule is unchanged)

Main's portfolio guards (c60da8b) keep `REI_PORTFOLIO=auto` serial while a work meter is active, and count physical
cores per worker. On this script's layout (8 unpinned workers on Turin 16V, 1 physical core each), the portfolio is
off in every run of both arms. So this run measures MH2V.1 through MH2's own selection after the serial solve. The
portfolio path, which shares `select_mh2`, is not exercised here.
