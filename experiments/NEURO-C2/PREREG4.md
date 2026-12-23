# NEURO-C2 run 4: v2, v3 and the current default on the same integrated base (frozen rule)

**Status:** frozen 2026-12-21, before any run-4 result. This is option (b) from RESULT3.md, agreed with the main session,
and it also answers Astra's request from today's review: compare v2, v3 and the current default on the same integrated
base, with the repeated wall comparison.

Earlier records stay as history:
- RESULT-CONFIRM.md: NC2 v2 was not put into the default (wall dev83 31 → 30 on a single run);
- RESULT3.md: v3's offline gate failed.

PREREG3's offline gate does not apply here.

## Base

`claude/neuro-c2` with main 1e3e9e7 merged (merge 0264715). The current main default is:
- single-shot: D_COVER4 + MH2V, TEACH's taught store loaded, NC2 off;
- scheduler2's portfolio with the MH2V selector, which turns on by itself on multi-core layouts (`REI_PORTFOLIO=auto`).

The script runs one worker per physical core, as main's measurements do. On Turin 16V that gives 8 workers with
2 vCPUs each, so the portfolio is on in every arm.

NC2 wraps the whole ordinary solve, portfolio included. It runs only when that solve returned no program, and only on
the allowance it left.

## Arms (bench_mode)

| arm | contents |
|---|---|
| `NEW+ALL+M2r+W2` | the current main default |
| `NEW+ALL+M2r+W2+NC2` | default + NC2, scorer v2 (`rei/neuro_c2_model.json`, nc2-c8dcb7aceab8) |
| `NEW+ALL+M2r+W2+NC2V3` | default + NC2, scorer v3 (`rei/neuro_c2_model_v3.json`, nc2-b6a59c527b20) |

## Runs (`experiments/NEURO-C2/verda_prereg4.sh`, SMOKE=1 first)

- single shot, work 10 s, fresh state, native3, seq-8192, on dev592, dev83 and SM55;
- wall 10 s on dev83, **three independent runs per arm** (`wall_dev83_r1`, `_r2`, `_r3`).

## Frozen rule

Each NC2 arm is compared with the current default. The arm is **adopted** (into the single-shot default, with its
scorer) only if all of these hold:
1. hidden-valid is not lower on any work set (dev592, dev83, SM55);
2. hidden-valid is higher in total over the work sets;
3. total wrong fits over the work sets are not higher;
4. the **median of the three wall 10 s dev83 runs** of hidden-valid is not lower (owner rule for wall gates).

**If both NC2 arms pass,** the one with more total work hidden-valid is adopted. On a tie, the one with fewer total
work wrong fits; then v2.

**If neither passes,** NC2 stays opt-in with scorer v2, and nothing changes.

**Reported regardless:**
- per-task differences between the three arms;
- NC2-route answers (hidden-valid and wrong) per arm;
- each wall run per arm;
- whether run 2's three NC2 tasks recur.

## Base note (added 2026-12-21 when merging main 9a21cca, before any run-4 result; the rule is unchanged)

Main's portfolio guards (c60da8b) change one fact in the base description above:
- `REI_PORTFOLIO=auto` stays serial while a work meter is active;
- it counts distinct physical cores per worker.

This script runs 8 unpinned workers on Turin 16V (2 vCPUs = 1 physical core each). So the portfolio is **off in every
run, work and wall, in all three arms**. That is the current main default for this layout. NC2 still wraps the whole
ordinary solve. The frozen rule and the arms do not change.
