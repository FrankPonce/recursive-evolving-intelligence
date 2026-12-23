# ISO-1 pre-registration: does REI-B's procedure language have compositional headroom under iso-compute?

Status: **frozen before the reporting run.** Written 2026-12-16 by Claude (implementer) for the owner. The runner
(`experiments/ISO-1/run.py`), `rei/isocompute.py` and this file are committed together; the reporting run happens once,
on that commit, and its output is committed unchanged afterwards. Negative results are kept.

## 1. Question

Procedure-search pilot 1 (engine docs section 49.1) found that every optimiser "beat" REI's fixed acquisition procedure
only by searching less: the genome could set its own search budget, and fitness priced CPU. Before REI-B is allowed to
mutate its machinery (roadmap P1), two things must hold:

1. the compute budget is outside the genome, so spending less cannot win (this is built: `rei/isocompute.py`, ISO
   language v1, with `search k share` and a worst-case share of at most 1 per procedure);
2. the procedure language has **headroom**: some composed procedure, chosen with hindsight from a fixed list, does
   materially better than the simple procedures at the same compute. Section 64 of the engine docs requires this check
   before REI-A/REI-B; without headroom, REI-A/REI-B would measure a ceiling of the language, not development.

ISO-1 answers (2) for ISO language v1 on the existing mined-law material. It is a **diagnostic with oracle selection**,
not a test of autonomous improvement, and all of its evidence is development evidence.

## 2. Material and organism (all existing; nothing new authored for this test)

- Laws: `engine/results/law-mine2-2026-12-06/{NUM,LIST2,COND,HO}.json` (Ruler-style certified laws mined by the
  engine, section 51.1). Splits exactly as `engine/examples/headroom51.py` (`material()`, seeds 5101 and 5102):
  300 acquisition / 100 validation per family (3:1 for COND and HO), and MIXED (100 per family).
  LIST2 held-out: the laws past the first 400 of the same shuffle (1,502 laws), scored at the largest budget only.
- Validation scoring: first-fit simplification over the candidates in coverage order, smaller and agreeing on 16 probes
  (`TA.probe_lists(433, 16)`, at least 8 defined), as in sections 49 and 51 (`procedure_search.simplify`).
- Organism: REI checkpoint `0011-f92431c6810001ee` (hash-verified on load), the one pilot 1 and the 51.1 headroom check
  used. Runs inside `folds.installed()` as `headroom51.py` does.

## 3. Variants (fixed list; no other procedure is evaluated)

Simple (the three procedures of section 51, translated to shares):

| id | procedure |
|---|---|
| V0-AU | `antiunify` |
| V1-S | `search 16 1.0` |
| V2-FIXED | `antiunify; search 16 1.0; keep 0.05` |

Composed (orders, allocations, restarts, a conditional, and ablations of FIXED):

| id | procedure |
|---|---|
| V3-RESIDUAL | `antiunify; residual; search 16 1.0; keep 0.05` |
| V4-ITERATIVE | `antiunify; residual; search 16 0.33; residual; search 16 0.67; keep 0.05` |
| V5-SEARCHFIRST | `search 16 1.0; residual; antiunify; keep 0.05` |
| V6-WIDE | `antiunify; search 64 1.0; keep 0.05` |
| V7-RESTARTS | `antiunify; repeat 3 [search 8 0.33]; keep 0.05` |
| V8-CONDITIONAL | `antiunify; if explained >= 0.7 then [keep 0.05] else [residual; search 16 1.0; keep 0.05]` |
| V9-NOKEEP | `antiunify; residual; search 16 1.0` |
| V10-FIXED-NOKEEP | `antiunify; search 16 1.0` |

## 4. Compute and seeds

- Budgets (total search candidates, set by the evaluator): N in {15,000; 60,000; 240,000; 960,000}, log-spaced by 4.
  Each N is a separate contract run. 960,000 candidates is about 80 unloaded CPU s (12,000 per CPU s, section 53.1).
- Anytime AUC = mean validation coverage over the four budgets.
- Seeds (they change only which k cases each search samples): LIST2 and MIXED 0, 1, 2; NUM, COND, HO 0.
- At most 5 worker processes (section 53.1); the CPU ceiling per run is 7,200 s and must not bind. Coverage and
  candidate counts are deterministic; CPU is reported, never scored.
- Estimated cost: about 99 jobs, roughly 10,000 CPU s, about 40-60 minutes wall on the owner's PC. Local only; no paid
  or institutional compute.

## 5. Readings (computed by `summarise()` in the runner, exactly as written there)

- **R1 (per primary material, LIST2 and MIXED; reported):** best non-FIXED variant's mean AUC minus V2-FIXED's.
  Headroom over FIXED if the difference is at least max(0.03, 2 x the larger seed SD of the two).
- **R1b (decisive, per primary material):** best composed variant (V3-V10) minus the best simple variant (V0-V2), same
  threshold. This is the section-64 headroom check: an oracle-selected methodological change beyond the base procedures.
- **R2 (decision):** if R1b holds on LIST2 or MIXED, ISO v1 has compositional headroom and the next step is ISO-2
  (procedure search arms under iso-compute, separately pre-registered). If not, REI-B over ISO v1 would test a ceiling;
  the next step is a richer procedure language (roadmap P3: typed micro-operators, P2: structural trace observables),
  and the freeze waits for it.
- **R3 (secondary, seed 0, NUM/LIST2/COND/HO):** per-family oracle choice of variant against the best single variant
  across the four families; selection headroom if the mean gain is at least 0.03. Supports or undercuts the case for
  conditional dispatch on richer observables (roadmap P2).
- **R4 (descriptive):** whether the ranking by AUC differs from the ranking by coverage at the largest budget.
- Also reported: V0-AU minus V2-FIXED (does "doing less" still help under iso-compute?), LIST2 held-out counts, every
  per-budget coverage, bound runs, errors and work against budget.

## 6. Integrity rules

- A variant that raises an error is scored 0 at every budget and the error is reported.
- Any run whose CPU ceiling binds is reported separately; none is expected.
- No re-run after seeing results. If the run is interrupted, the partial `rows.jsonl` is kept and the remainder is
  completed on the same commit, with the interruption recorded.

## 7. Disclosures (what was known before freezing)

- The material is development material: the engine used it for the 51.1 headroom check (AU, S and FIXED coverages per
  family were known: LIST2 0.54 / 0.65 / 0.69, MIXED 0.67 / 0.60 / 0.82, at 240k and 1.44M candidates).
- Pilot 1's arm bests (on different material) were known and informed V9.
- A smoke run on LIST2, seed 0, at budgets 1,000 and 4,000 only, with V0-V3 (scratch output outside the repository)
  showed V0-AU 0.54 against V2-FIXED 0.33: at tiny budgets FIXED's `keep 0.05` discards useful anti-unification
  patterns. **Because of this, R1b (beyond the best simple procedure) was made the decisive reading instead of R1, and
  V10-FIXED-NOKEEP was added.** Both changes were made before the reporting run.
- One author (Claude) wrote the variants, the readings and the code. No independently authored material is involved,
  so no reading here can support a claim beyond "headroom exists or not on this development material".
