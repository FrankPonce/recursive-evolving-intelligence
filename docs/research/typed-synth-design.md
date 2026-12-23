# TYPED-SYNTH: generic procedures, typed retrieval and composition, and HOLE-1 typed (design and frozen rule, 2026-12-21)

**Task (owner, via the main session):**
1. POLY-1's remainder: generic procedures persisted with their schema and dependency closure, retrieved by `specialize`
   on the new task's types, so an acquired integer procedure solves a string, token or state task without new
   full-program synthesis.
2. Type-restricted retrieval and composition (HOUDINI, Valkov et al., NeurIPS 2018, sections 3-5).
3. HOLE-1 typed: `synthesize(rows, constraints, grammar, budget, expected_type)` on seqtypes types.

The priority is solve rate against Qwen3.5-2B. Base: main `e1d975a`, branch `claude/typed-synth`.

## 1. What is built

### `rei/poly.py`: POLY-1 generic procedures and the POLY stage

**The record.** A generic procedure is an acquired program stored with four things:
- its principal schema, `seqtypes.generalize` at its origin type (for example `Seq[a:EQ] -> Seq[a]`);
- its private dependency closure: named library entries and CTX memories it calls, transitively. It is executed in
  expanded (compacted) form, so it runs with nothing installed;
- its origin types;
- the specializations it has solved.

**Sources.** Everything REI has acquired: her solved pool, the preloaded memory corpus, the lessons, and the CTX store.
- Schemas are cached per (program, origin, dependencies), process-level and content-addressed. They are recorded, not
  charged, like memory loading and consolidation.
- Programs that ignore their input (constants) are never retrieved.

**Persistence.**
- `rei.poly` holds `{'specs', 'uses', 'types'}`.
- Only `Rei.learn` changes it, so `exam()` tasks stay independent.
- Schemas are recomputed from the procedures and are never stale.

**The POLY stage** takes a share of `SHARE` = 0.05 of a solve and runs before REI's plan; unused time passes on. It
uses the task's types: declared `task['types']`, otherwise `seqtypes.infer_types` of its cases.
1. **Exact reuse with type-restricted retrieval.**
   - Only procedures are executed whose schema specializes to the task's input type and whose output unifies with the
     task's output type.
   - They are ranked by uses, then same-type before cross-type, then size.
   - The first that reproduces every visible case wins. There is no synthesis.
2. **Typed modular composition (HOUDINI §§3-5):**
   - `g ∘ f` with `f : T_in -> M` and `g : M -> T_out`. Types are checked before anything runs, with the K = 12
     smallest per side.
   - **Projection** `f(arg_i)` for packs: the typed selectors compose with any procedure whose schema fits argument i.
   - **Higher-order lifts** `e_map` / `e_mapn` / `e_filter (f)` when the input is a sequence of sequences (lists of
     strings).
   - In HOUDINI's terms, the library of typed modules is REI's acquired procedures. The higher-order combinators are
     REI's map / filter operators, and the type system restricts which compositions are enumerated at all.
3. **Partial reuse:** HOLE-1 (`rei/hole1.py`) on the type-compatible procedures, with typed holes (below).

**Charging:**
- one `retrieval` per type check (procedure or pair);
- kernel executions as `executions` + visits;
- HOLE-1 as `hole1` charges;
- clock reads as solver clock reads (accounting unchanged).

**Switches:**
- single-shot extra `POLY` (`Rei(ss_extras=('POLY',))`, `REI_SS_EXTRAS=POLY`, bench arm `NEW+ALL+M2r+W2+POLY`);
- `poly.installed(S=True)`;
- cross1 plugin `rei.poly:plugin`, with stats.

### `rei/hole1_typed.py`: HOLE-1 typed synthesize

**Signature:** `synthesize(rows, constraints, grammar, budget, expected_type, base=None, var_types=None)`:
- **constraints:** exact targets, or `None` for an unconstrained row (partial constraints);
- **predicate requirements:** `expected_type` Bool;
- **capabilities:** `grammar.var_caps` is filled from `seqtypes.caps_of`, for SM-0's COND / COVER guards.
- **Integer path:** all-Int goes to `base` (default `rei.induce.synthesize`, looked up at call time, so COND / COVER
  apply). The integer path is unchanged.
- **Typed path:** a typed bottom-up enumeration over variables, constants of the right type, and scalar operators
  admitted by their seqtypes signatures:
  - equality on EQ types;
  - `d_gt` only on ORD types;
  - arithmetic only on Int;
  - character classes and case maps only on Char.
  So token and state bodies can only compare.
- **Aggregates:** count targets are never turned into manufactured element labels; bodies are checked against the
  row-level constraints given.
- **`typed_solvers(task, in_type)`:** routes `hole1`'s `fn` / `pred` holes over non-Int elements here.

**Not built: removing deduce / LANG-2b's int-only assumptions inside `Inducer.cores`.** Chars arrive there as code-point
ints, but the solver does not pass declared types into deduce. The typed path is reached through HOLE-1 and POLY. Wiring
types into deduce is the next step if the measurements justify it.

## 2. Frozen default-on rule (written 2026-12-21, before any screen result)

**Arms:**
- the single-shot default `NEW+ALL+M2r+W2` (= `Rei(mode='single-shot')`, seq-8192, v8);
- versus the same plus POLY, `NEW+ALL+M2r+W2+POLY`.

**Settings:** work budget 10 reference s, fresh state, learning off, native3 backend.

**Sets:**
- dev592;
- dev83 (the 77-task EXT-3 dev file);
- SM55;
- the 30-task string dev set `data/cross1/strings_dev.jsonl`.

**POLY goes into the single-shot defaults if all of the following hold:**
1. hidden-valid is not lower on any set;
2. hidden-valid is higher on at least one set;
3. total wrong fits (fit visible, fail hidden) across the four sets are not higher;
4. the unit gate passes: `tests.test_poly`, `tests.test_seqtypes`, `tests.test_lang_str` and the existing P0 unit list.

If met, POLY is added to the single-shot profile. `REI_LEGACY_DEFAULTS=1` keeps the old path, and so does the profile
without the extra.

**Trajectories** (descriptive, not part of the rule): the int → string transfer pair.
- Learn on dev sessions S0A, S1A, S2A, S3A at 10 s, in lifelong mode with LANG-STR on. Consolidate every 12 tasks.
- Then examine the string set, with POLY off vs on.
- Reported: hidden-valid on the string set, POLY reuse counts (exact / cross-type / composed / projected / lifted /
  partial), and how many string solves call a procedure learned on integers.

## 3. Expectations (stated before results)

**Single-shot:** the reusable sources are the preloaded corpus and lessons, so expect small effects.
- The preloaded corpus is about 94 typed procedures, mostly structural.
- The search finds the trivial ones (reverse, tail) anyway.
- POLY mainly shortcuts them and could add wrong fits where a corpus procedure fits by accident.

**Trajectories:** the point of POLY-1. Procedures learned on integers enter typed retrieval for string tasks. Gains are
expected to the extent that the string set shares concepts with the integer curriculum.

## 4. Lifelong screen: frozen rule (written 2026-12-21, after the single-shot result and before any lifelong result)

**The single-shot result was KEEP OFF** (rule 2 failed: every set was equal, at 175/2, 20/10, 12/0 and 24/5). Then
the main session relayed the owner's rule: integrate what makes REI better. POLY's value is lifelong, so it is screened
in learning trajectories (`experiments/TYPED-SYNTH/lifelong.py`, `lifelong_summary.py`, `verda_lifelong.sh`).

**Arms.** Every job is a fresh REI in the lifelong default, `Rei()` = DECOMPOSE + STORE-1. LANG-STR is on in every arm;
it is type-directed, so integer tasks are unaffected.
- `L`: the lifelong default;
- `L+P`: plus POLY-1;
- `L+P+TD`: plus POLY-1 and TYPED-DEDUCE (`rei/deduce_typed.py`: declared types into deduce's body and predicate cores).

**Settings:** work budget 10 reference s, consolidation every 12 tasks.

**Units.** Streams and trajectories score differently:
- **Streams:** the 8 dev592 sessions, each its own online stream (scored when first solved, learning on). They are
  grouped S0 to S3, A + B.
- **Trajectories:** learn the source set online, then examine the target set (exam per task, learning off):
  - int → str: S0A to S3A → the 30 string tasks;
  - str → int: strings → S0B, S1B;
  - int → state: S0A to S3A → SM55.

**Rule for POLY** (`L+P` against `L`). Adopt into the lifelong default iff all four hold:
1. hidden-valid is not lower on any stream group or trajectory;
2. total hidden-valid is higher;
3. total wrong fits are not higher;
4. the unit gate passes and no job errors.

`REI_LEGACY_DEFAULTS=1` keeps the old path.

**Rule for TYPED-DEDUCE** (`L+P+TD`). Adopted together with POLY iff:
- it meets (1)-(4) against `L`;
- its total hidden-valid is at least that of `L+P`;
- its total wrong fits are at most those of `L+P`.

## 5. Lifelong run 2, fix 1: frozen rule (written 2026-12-21, before any run-2 result; one iteration only)

**Run 1 result (`6f971c6`):** POLY and TYPED-DEDUCE were both KEEP OFF; rule 1 failed for both. The two failing losses
were `S1-B-L0-08` (S1 −1) and `SM0-D1-parity-C1` (int → state −1). Both were budget displacement:
- POLY found nothing in either solve;
- the plan then received `seconds` minus POLY's spend, so each stage's fractional share shrank (deduce's cap went from
  1.0 s to at most 0.95 s);
- the default had solved both tasks in an early stage (deduce at 1.006 s, bidir at 1.56 s);
- with POLY, both solves ended with no fit and the full allowance spent.

**Fix 1, the only change.** `poly.installed` now calls REI's plan with the original `seconds`. The per-solve work
allowance (`rei/work.py`, `meter.limit`, set in `Rei.solve`) still caps the total, so POLY's spend comes out of the end
of the plan instead of shrinking every stage.
- Unit test `tests/test_poly.py::PolyCapsTest`: with POLY on and finding nothing, deduce and bidir receive exactly the
  default's caps. The test fails on the run-1 code path.
- Fix 2 (cheaper empty stages) is not part of this run.

**Run 2 setup.** Same script (`verda_lifelong.sh`), same arms (L, L+P, L+P+TD), same units (8 dev592 streams grouped
S0 to S3; trajectories int → str, str → int, int → state), same machine type (Turin 32V, 16 workers), work 10 s.

**Rule, unchanged from section 4.**
- POLY (L+P vs L) is adopted into the lifelong default iff:
  1. hidden-valid is not lower on any stream group or trajectory;
  2. total hidden-valid is higher;
  3. total wrong fits are not higher;
  4. the unit gate passes and no job errors.
- TYPED-DEDUCE is adopted with POLY iff L+P+TD meets (1)-(4) against L, its total hidden-valid is at least that of L+P,
  and its total wrong fits are at most those of L+P.

**One iteration.** This is the last try of POLY in the lifelong default for now. If the rule is not met, the outcome
goes to the owner with the other near-misses, with no further tuning.

**Projection, stated before the run:**
- L+P about 184 / 11: run 1's 182 / 11 with S1 and int → state restored;
- L+P+TD about 185 / 10;
- L as in run 1 (182 / 13).

The remaining risk is solves the default finishes in the last few percent of its budget (mostly REI-best), which POLY's
spend could push past the allowance.

**Determinism check (reported, not gated).** The L arm's rows are compared task by task with run 1's L rows
(via, fit, hidden, units). Run 1's own S2A stream diverged ±4 between arms, which makes this worth seeing.
