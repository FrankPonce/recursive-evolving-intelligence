# ISO-1 result

Pre-registration: `PREREG.md`, frozen at commit `85b6034`. Runner `run.py` unchanged since then; the remainder was
completed with `complete.py`, which calls the frozen `run.job` and `run.summarise`. Result file: `results/summary.json`
(99 of 99 jobs, 0 errors, 0 bound runs, max work over budget 0). Label: **development (oracle selection)**, one author,
development material (PREREG section 7).

## Readings (as computed by `summarise()`)

| reading | LIST2 | MIXED |
|---|---|---|
| R1: best non-FIXED minus V2-FIXED (mean anytime AUC) | V9-NOKEEP **+0.118** (threshold 0.033): headroom | V10-FIXED-NOKEEP **+0.212** (threshold 0.03): headroom |
| R1b (decisive): best composed minus best simple | V9-NOKEEP 0.677 vs V2-FIXED 0.558, **+0.118**: headroom | V10-FIXED-NOKEEP 0.793 vs V0-AU 0.667, **+0.126**: headroom |
| V0-AU minus V2-FIXED ("doing less") | -0.018 | +0.086 |
| R4: top by AUC differs from top by final coverage? | yes (V9 by AUC, V10 by final; 0.677 vs 0.676 AUC) | no (V10 both) |

- **R2 (decision): R1b holds on both primary materials, so ISO v1 has headroom by the pre-registered rule; the next step
  is ISO-2** (roadmap P0b), pre-registered separately.
- **R3: no selection headroom.** A per-family oracle choice of variant gains 0.0013 over the best single variant
  (V9-NOKEEP); the threshold is 0.03. This gives no support for conditional dispatch over these families (roadmap P2).
- LIST2 held-out laws solved at the largest budget (seed 0, of 1,502): V10 1,066, V9 987, V1 964, V6 963, V2 917,
  V5 912, V7 906, V3/V4/V8 825, V0 788.

Full table (mean AUC, SD over seeds, coverage at 960k): `paper/tables/T2-iso1.md`, generated from the summary.

## What the headroom consists of (interpretation, not a pre-registered reading)

The decisive reading passes, but for a narrower reason than "composition helps":

- Both winners are the two **no-keep** variants. V10-FIXED-NOKEEP is V2-FIXED with its final `keep 0.05` removed. V9
  adds `residual` before the search. They tie on LIST2 (0.677 vs 0.676), and V10 is ahead on MIXED (0.793 vs 0.769).
- Among the variants that keep `keep 0.05`, none of the composed ones beats V2-FIXED on either primary material:
  residual (V3), iteration (V4), search-first (V5), restarts (V7) and conditional (V8) all fall between 0.47 and 0.56.
  The only variant at or above FIXED is wider search (V6, 0.58).
- So the measured headroom is "do not prune with `keep 0.05` under this budget accounting". The smoke run had already
  hinted at this (PREREG section 7), which is why V10 was added before the run. By the frozen rule V3-V10 count as
  "composed", so R1b holds. Read substantively, ISO v1's composition operators showed **no** headroom beyond dropping
  `keep`.
- Consequence for ISO-2: its pre-registration should use V10-FIXED-NOKEEP (`antiunify; search 16 1.0`) as the
  baseline arm. A procedure-search arm counts as an improvement only if it beats V10, not V2. If ISO-2 finds nothing
  beyond V10, the language-v2 route (P2/P3) applies as R2's negative branch describes.

## Deviations from the pre-registration (all recorded in `results/summary.json` and here)

1. **Cost and venue.** PREREG section 4 estimated about 10,000 CPU s and "local only; no paid compute". The run used
   about 183,000 CPU s (about 18 times the estimate; V6-WIDE alone 3,200-9,700 s per job), mostly in coverage scoring.
2. **Interruption and completion.** The local run was stopped after 32 jobs because the owner needed the PC. The
   remainder ran on the same commit via `complete.py`, as section 6 allows:
   - 2026-12-16: ten Verda on-demand shards (FIN-01/02/03, 4 or 8 vCPU, 2 or 4 workers each). The owner approved paid
     compute in chat and chose on-demand only.
   - Nine shards returned 57 rows. Shard 3's 10 jobs were lost: the deletion watchdog misread one live controller as
     none (PowerShell `.Count` on a single object) and deleted the machine.
   - The six cheap lost jobs (five V0-AU and V7 HO) were rerun locally.
   - 2026-12-17: the four remaining MIXED jobs (V2 s0, V6 s0, V5 s1, V9 s2) ran on four on-demand machines. A first
     attempt at 01:35 was aborted after about 10 minutes by a local network drop and produced no rows. The second
     attempt, started 01:48 with a network-tolerant controller, returned all four.

   Coverage and candidate counts are deterministic and CPU is never scored, so mixed machine types and worker counts
   do not affect the readings. Total Verda spend was about $2.1.
3. **Partial-results exposure.** Before the run finished, a dry test of `complete.py` with stub jobs printed readings
   that mixed the 32 real LIST2 rows with stub values. Nothing in the design or the code changed afterwards.
4. **Row files.** The rows are split across `rows.jsonl` and `rows.shard-*.jsonl` (`--merge` appends the shard rows
   to `rows.jsonl` without duplicates). The four 2026-12-17 rows are in `rows.shard-r3-*.jsonl`, filtered from the
   fetched files, which also contained the shard rows already present.
