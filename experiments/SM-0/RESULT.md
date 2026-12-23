# SM-0 RESULT: development headroom screen for state machines (2026-12-20)

**Label:** development, diagnostic. Material: the 6 SM-0 development families (13 machines, 55 tasks) generated in this
branch. Nothing sealed was read. Design and rules: `docs/research/sm-0-proposal.md`. Its go rule (6.2) and failure
classification (6.3) were committed at `98a4376` **before** any screen row was read.

Run: REI's default core at `1ffbb03` + this branch's harness (`screen.py`). Each task was solved from the same fixed
pre-task state, in its own `exam()`, with nothing learned. Accounting v7; Python reference backend locally (no native
build on the laptop); 2 workers. 1× = 10 reference seconds, 4× = 40 (diagnostic). Wall time 279 s (1×) and 686 s (4×).
Integrity: 0 state changes, 0 errors, 0 over-allowance accepts.

## 1. Counts

Hidden-valid (12 new cases of length 4-9 per task; never seen by REI):

| format (ability) | tasks | expressible within caps, current language | fit 1× | **hidden-valid 1×** | hidden-valid 4× | wrong fits 1× / 4× | long hidden (12-16) valid 1× |
|---|---|---|---|---|---|---|---|
| T (learn) | 13 | 8 | 3 | **3** | 3 | 0 / 0 | 3 |
| P (predict) | 13 | 7 | 3 | **3** | 3 | 0 / **3** | 3 |
| O (predict) | 11 | 4 | 0 | **0** | 0 | 0 / 0 | 0 |
| C1 (plan, horizon 1) | 13 | 8 | 1 | **1** | 1 | 0 / 0 | 1 |
| C2 (plan) | 5 | 0 (4 with the prototype `e_bfs`) | 0 | **0** | 0 | 0 / 0 | n/a |
| **all** | **55** | **27** | 7 | **7** | **7** | 0 / 3 | 7 |

By machine class (hidden-valid 1× = 4×): arithmetic 6 of 12; conditional **0 of 22**; table-like 1 of 21.

**4× changes nothing.** It solves no new task and adds 3 wrong fits on P. They all come from bidir, which assembles
visible-fitting statistics (for example `d_single(d_nth(x, d_min(delta(x))) - d_min(delta(x)))`) that fail on the hidden
cases.

**Every solve is an arithmetic shortcut, not a state machine.** REI built no program with a state register
(`e_scan2`/`e_scan2h`) on any task, at either allowance:

| task | program found |
|---|---|
| parity-T, modk32-T, modk53-T | `h_map(d_mod(x, k), d_scan(x))`: the prefix sum mod k, 7 nodes |
| the same three P tasks | `h_map(d_mod(x, k), d_single(sum(x)))`: the sum mod k, 8 nodes |
| random3x2s11-C1 | `h_map(d_mod(x + 1, 2), x)`: a property of this particular random machine, which happens to make the inverse model arithmetic |

These programs are correct and generalize to every length (the long cases pass), but they exist only for commutative
counters. Nothing was solved where order matters: reset, saturation, walls, locks.

## 2. Go rule (proposal 6.2), applied as committed

| ability | E (expressible now) | S 1× | S 4× | headroom H |
|---|---|---|---|---|
| learn (T) | 8 | 3 | 3 | **5** |
| predict (P + O) | 11 | 3 | 3 | **8** |
| plan (C1 + C2; C2 counts 0 without `e_bfs`) | 8 | 1 | 1 | **7** (all C1) |

- H = 20 ≥ 8 and S4 − S1 = 0 ≤ H/2 = 10: **GO for SM-1.**
- **First ability by the rule: predict** (largest H among abilities needing no new primitive; planning is excluded
  because C2 needs `e_bfs`).
- **Sensitivity, reported and not used to override the rule.** Three of predict's 8 headroom tasks (reset3-P,
  reset5-P, satreset4-P) are evidence-limited: the 8 visible final states do not identify the machine (section 4).
  Excluding them gives predict 5 and learn 5, and the tie rule would pick learn. The ranking is therefore fragile, and the
  recommendation below accounts for this.
- No task was solved without a within-caps reference.

## 3. Why the failures fail (proposal 6.3, at 4×; 48 tasks)

| label | tasks | by format |
|---|---|---|
| **representation** (no within-caps reference in the current language) | **18** | fuel 9, nodes + fuel 8, depth 1. T 5, P 1, O 7, C1 5. All table-like machines and the conditional O tasks at the fuel edge |
| **search reach** (a within-caps reference exists and was not found) | **16** | T 5, O 4, C1 7. LANG-2b's `synthesize` finds the body from supervised rows for **7** of them (T 2, C1 5) |
| **missing primitive** (C2: no constructor for a variable-length plan) | **5** | C2 5 |
| **evidence** (P/O: the visible cases do not determine the machine) | **6** | P 6 |
| wrong fit | 3 | overfit 2 (symparity2-P, random3x2s11-P; identifiable evidence), evidence 1 (reset3-P) |

Readings:
1. **Representation dominates, and its form is fuel.** For 17 of the 18 representation failures, fuel (256 node visits
   per execution) is a binding cap. A scan body runs once per step, and `d_ifn` evaluates both branches. With compact
   literals (CONST-1 A), 6 more tasks fit; with a table literal, all 55 do (proposal 3.1-3.3). This is a different
   picture from CAP-1 on list tasks, where caps did not bind.
2. **Search depth, where the program is expressible.** References are 15-33 nodes. REI's search never assembled an
   `e_scan2` body: deduce has no scan hypothesis, and the enumerator does not reach bodies of this size. Compute does not
   help (4× = 1×).
3. **Missing primitive:** every C2 task. Multi-step planning needs search; `e_bfs` is the proposed minimal primitive.
4. **Evidence:** P with 8 final states underdetermines conditional and lock machines. For example, reset5-P has at least
   200 machines with 5 states consistent with the visible cases, and none of them generalizes. This is a property of the
   material, so the P format needs more evidence (section 5).

## 4. Diagnostics (`diag.py`; evaluator-side, not REI's behavior)

**LANG-2b `synthesize` on supervised rows** (MBX `17ad059`, unchanged, 2 s real time per call):

| | REI solved (1×) | I1 grammar: body found, hidden-valid (long-valid) | I1 + equality/min/max (diagnostic): hidden-valid (long-valid) |
|---|---|---|---|
| T (rows (s, x) → s') | 3 / 13 | **5** (5) | 4 (5) |
| C1 (rows (p, n) → a) | 1 / 13 | **9** (8) | **10** (7) |

The observed-state hypothesis alone would add about 2 T tasks (symparity2, track6) and about 8 C1 tasks on dev. That is
the cheapest gain available. The extended grammar adds little within I1's 7-node body limit, because conditional
transitions (reset, saturation) need larger bodies.

**Identifiability** (exact smallest-machine search on the visible cases):

| | tasks | Q_min = true Q | first consistent machine generalizes | every consistent machine generalizes | search cap hit (no machine found) |
|---|---|---|---|---|---|
| P | 13 | 12 | 5 | 4 | 3 (1) |
| O | 11 | 11 | 8 | 4 | 4 (3) |

O's per-step observations identify machines much better than P's single final state. Table completion on O therefore
has a real chance; on P it needs more cases.

## 5. Recommendation

1. **Target prediction first, as the committed rule says. Build it on learn's mechanism.** The predict mechanism
   (latent-state table completion that hands rows to `synthesize`) contains the learn mechanism (the observed-state
   scan hypothesis for LANG-2b) as its first step. So SM-1's arms M1 → M2 build learn and then predict. Each must add
   something over the arm below (proposal 6.4). On dev, M1 alone is the cheapest win: about +2 T and +8 C1 from
   `synthesize`.
2. **Before any confirmatory material is authored, fix the P format's evidence:** for example 24-32 visible cases, as
   the G pools' nested 8/16/32 evidence does, chosen on dev by the identifiability diagnostic. Also deduplicate C1's
   converted inputs (defect below). Both are generator changes, decided on dev only.
3. **Compact literals (M3) are needed for conditional O and for any table-like machine.** Without them, SM-1 would
   largely measure the fuel rule. The table literal should be ordered by description length, as proposal 3.3 states.
4. **Planning (C2) comes last.** It needs `e_bfs` (a preregistered language addition with native parity) and
   plan-consistent table completion.
5. Keep the integer-list regression gate (proposal 6.4, gate 5) for every arm.

## 6. Defects and deviations (recorded)

- **C1 hidden repeats.** C1's input is the state trace, and distinct action sequences can give the same trace. 5 hidden
  cases in 3 C1 tasks repeat a visible input (symparity2 3, reset3 1, lock3a2 1). None of these tasks was solved, so no
  count changes. The dev files are kept as screened (pinned in `tests/test_sm0.py`); SM-1's converter must deduplicate
  on the converted input.
- **Analysis correction before reporting.** The first version of `analyze.py` labeled an identification search that hit
  its node cap without finding any machine as "evidence". The committed rule (6.3) says "evidence" only when the first
  consistent machine fails the hidden cases. The script was corrected to that wording after the rows had been read and
  before any count was reported. The correction moves 3 failures (O for modk53, reset5 and track6) from "evidence" to
  their next label (search reach 2, representation 1). The fourth undetermined case, modk53-P, was solved.
- **Reference sizes are upper bounds** from my candidate forms (REI found 7-node programs where my references have 13).
  "Expressible" counts are therefore lower bounds.
- **Not run:** the Verda script (`verda_sm0.sh`, LF) and `screen.py --native` (GATE-0's native3 switch set) are
  untested, because there is no native build on the laptop and this session does not launch cloud machines. A native3
  replicate should match these rows exactly under v7; the main session may launch `smoke`, then `full`.

## 7. Files

`results/screen1x`, `results/screen4x` (rows), `results_refs.json` (references, caps, representation variants),
`results_diag.json` (synthesize, identifiability), `results_analysis.json` (everything above, machine-readable),
`analyze.py`.
