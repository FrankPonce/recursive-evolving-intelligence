# CAP-1 result: REI's resource caps are not binding (2026-12-20)

**Question:** were REI's own caps the limit on realizability and on autonomous discovery? The caps are:
- program size 48;
- program depth 9;
- 256 node visits per execution;
- evaluation depth 24.

CLASSIFY-V attributed 8 verified-construction failures to them.

**Answer: no, for both witness execution and autonomous search.** Relaxing them, per stage or together, changes almost
nothing in what REI can verify or find. The binding limits are construction and representation.

## CAP-1A: custodian witness execution

Python reference, run on `rei.caps.execute` (4c9fa18), each witness isolated. Summary:
`D:\Repos\rei-build\classify\cap1a_summary.json` (counts only).

- 37 CLASSIFY-V witnesses (the original program set); 24 verify at the original caps.
- Relaxation adds only 2:
  - one never-held witness verifies at fuel 512 (fuel only);
  - one ever-held calibration witness needs 72 nodes / depth 13 / fuel 1024 / evaluation depth 36 together.
- Size-only or depth-only relaxation adds none. Size 72 turns 2 size/depth failures into 1 fuel failure and 1 invalid
  construction.
- Evaluation depth 48 adds none.
- The widest profile tested (96 / 18 / 1024 / 48) verifies 26. The 11 still failing fail for reasons other than caps:
  4 fail the visible cases, 4 are invalid constructions, 1 other error, 2 still beyond 96 nodes or depth 18.

## CAP-1B: autonomous discovery at fixed v7 work

Setup:
- CPS-FULL's concept screen (MBX-A0-S0-diagnostics, unchanged) on spent F and DEV material.
- Branches from real captured states, at 1× and 4× the allowance, backend native2. No reference programs, no hints.
- Arms:
  - C0: original caps;
  - C1: verify and concept stages at 72 / 13 / 1024 / 36;
  - C1b: C1 plus the construct stage relaxed the same way. Broad enumeration is unchanged in every arm.
- Commits: C0/C1 at ab64a9e, C1b at 9130e1e.

| material, group | C0 hidden-valid | C1 | C1b |
|---|---|---|---|
| DEV never held | 9 / 19 | 9 / 19 | 9 / 19 |
| DEV ever held | 4 / 5 | 4 / 5 | 4 / 5 |
| F never held | 2 / 36 | 2 / 36 | 2 / 36 |
| F ever held | 10 / 12 | 10 / 12 | 10 / 12 |

- C1-only 0, C1b-only 0, C0-only 0.
- 0 errors, 0 not built, 0 contamination, 0 memory errors. F never held 2/36 reproduces CPS-FULL.
- Work units:
  - C1 = C0 in all 72 rows;
  - C1b differs from C0 in 47 of 72 rows (DEV 11, F 36): relaxing construction changes the search path, not the
    outcome.

**Wiring check** (`cap1b_instrument.py`, `results/cap1b_instrument_*.json`):
- Setup: one F capture, an unsolved concept, 1×.
- The verify, concept and construct stages ran 84,808 executions.
- In C0, C1 and C1b alike there were 0 programs beyond 48 nodes / depth 9, 0 executions beyond 256 visits, and 0
  cap rejections. Maxima: 21 nodes, depth 8, 239 visits; verification sees 11 nodes at most.
- Native2 and Python REI-best gave identical counts.

Why relaxing verify and concept alone is inert:
- verification only sees programs built under the original caps;
- learned concepts were acquired under them.

What bounds construction is its own search structure: deduce chains of 3 or fewer, body levels, pools, budgets.

## What remains from CAP-1

- `rei/caps.py`: per-stage caps (broad / construct / verify / concept), off by default, defaults byte-identical, plus
  `caps.execute` and `caps.hard_limits`.
- Native parity under relaxed caps: the Verda deep suite at 4c9fa18 PASSED (kernel, enumerator, search native2 and
  native3 under four profiles, 0 mismatches).
- The cap inventory and the per-operator native-support table: `NOTES.md`, `native_support.py`.
