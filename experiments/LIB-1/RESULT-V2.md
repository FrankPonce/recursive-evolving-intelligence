# LIB-BOUND v2 result: KEEP OFF (outcomes identical to v1); v1 is the lifelong default (main 6e268f6)

**Run:** code 0e157e6 (`claude/libbound-v2`, main 1e3e9e7 + v2). The run log confirms "libbound version 2".
- Duration: 66 minutes including the smoke.

**Records:** `results-v2/` holds the verdict, environment, data hashes, unit log, run log and the cascade analyses. Raw rows
are at `D:\Repos\rei-build\lb2\out\results\lib1-v2` (and `-smoke`).

**Rule:** frozen in `CONFIRM-V2.md` before the run.

## Verdict

Every outcome equals v1's confirmation (`RESULT-CONFIRM.md`):

| measure | BASE → LB |
|---|---|
| exams | 379 → 409 |
| learning hidden-valid | 861 → 915 |
| lifelong wrong fits | 86 → 65 |
| controls | 237 → 231 |
| ZYXW exams | 51 → 49 |

- The replicate is identical, and single shot is identical.
- **KEEP OFF**, by the same single condition: no stream more than 1 exam below.
- Per the owner's decision, the main session merged the default-on commit with **v1** (main 6e268f6).

## Why v2 never differed in outcome (from the rows)

Comparing v2's solve rows with v1's (task, phase, fit, hidden validity, program hash, work units, operators offered):
- 18 of 24 stream files are identical;
- the other 6 (LB and LB_rep on YXWZ, YZWX and ZYXW) differ in **8 solves**, in work units and operators offered only,
  never in fit or hidden validity. Examples:
  - S1-A-L0-03 (YXWZ and YZWX): solved in both, 1.42 vs 0.86 reference seconds;
  - S2-B-L1-03 (ZYXW): unsolved in both, offered 7 vs 4.

So the single-phase path **was** taken, but rarely, and only on solves where it did not change the result. On almost every
solve the bound removed something, for two reasons:

1. **Memories.** The cascade activates the top `r = 4` recalled memories by default. LIB-BOUND keeps at most 8
   procedures, but at most 2 that have never contributed (probation), and it drops behaviourally redundant ones. Once the
   store holds a few unproven memories, the default activation is not a subset of LIB-BOUND's selection, so
   `cut_nothing` is false.
2. **Library entries.** The same applies to library entries: probation allows 1 unproven entry, and the cap is 4.

**Correction to `RESULT-CONFIRM.md`.** There I read "operators offered equal (4 = 4)" on three ZYXW losses as "the bound
removed nothing". That was wrong: equal counts do not mean equal sets. The memories differed (probation and redundancy
replaced some), so those solves were cut, and v2 splits them exactly as v1 did. The late-solve losses there are therefore
a consequence of the selection (which memories a solve sees) plus the split, not of a needless split. v2's single-phase
rule addresses only the needless case, and that case is rare.

A fix in this direction would have to change what is selected, for example letting the default activation's memories
through. That would be a different mechanism and is not pursued; v1 ships.
