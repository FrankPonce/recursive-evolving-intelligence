# ASK-1 pre-test (audit O2): can today's REI acquire the 12 hard concepts from examples alone?

**Status:** plan, with the rule frozen before any search result (2026-12-22). This is a custodian job on development and
spent material only.

**Sources:** the audit (`docs/audit/2026-12-22-full-audit.md`, O2 and section 5) and `docs/research/ask-1-proposal.md`,
stage 1.

**Branch:** `claude/ask1-pretest`, from main af68c25. No new solver code.

## Groups (`groups.json`, keys only)

Taken from ORACLE-2's rows (ced97ab):
- **H12:** concepts whose four single-concept dev592 tasks today's default (arm A, work 10 s) fails, all four;
- **E12:** concepts where it solves at least one. E12 is the positive control.

## 1. Search test (`pretest.py search`)

**Case sets** (custodian-side, generated on Verda from the staged concept files):
- 3 independent sets per concept, deterministic per concept key and set index;
- each set: 32 visible and 32 hidden inputs, all distinct and disjoint;
- the n-case task uses the first n visible inputs, for n in {8, 16, 32} (8 within 16 within 32);
- inputs follow the family's own input distribution (lengths and values of every input in its staged io sessions);
- the reference concept computes every output.

**Solves:** today's default single-shot REI (as `bench_mode`), at work 10, 60, 180 and 600 reference s, one pinned worker
per physical core, native3.
- Each job (concept, set, n) runs the budgets in increasing order.
- A job stops at the first budget whose program is exact on all 32 hidden cases. A solved cell is not rerun at larger
  budgets; acquisition is read as monotone in the budget.

**Acquired at cell (n, b):** a majority of the case sets (2 of 3) were exact on the hidden cases at some budget ≤ b with
n visible cases.

## 2. Expressibility (`pretest.py express`)

For each H12 concept the custodian wrote a program in REI's **current** language (today's operators and higher-order
forms; no opaque operator, no library entry) and verified it by running it.
- **Where:** `data/ask1/witnesses.json`, outside git and staged on Verda.
- **Verification:** every case set's visible and hidden inputs plus 500 extra inputs from the family's input
  distribution. Outputs must equal the reference's.
- **Sizes:** node counts under the kernel's limits (48 nodes, depth 9). A program that breaks the limits counts as
  failing.
- **Two outcomes kept apart:** "not found by the custodian" is not "not expressible", and the counts report them
  separately.
- **Generic forms:** each verified witness is also tagged with the operator forms it uses (element-wise body, a whole-list
  value broadcast across the list, paired rows, composed constants). These are reported as counts, never as programs.

**Disclosed before the freeze:** the expressibility part was done first, locally, on the default input distribution
(lengths 3–10, values 0–99).
- All 12 H12 concepts have a verified witness within the limits, sizes 6–41 nodes.
- Two first drafts broke the limits (58 nodes; depth 11). Shorter equivalents fit: an integer identity, and dropping
  guards for empty inputs, which the families never use.
- The Verda run re-verifies every witness on each family's own input distribution, and the rule uses that count. Unless
  that re-verification fails, the rule's outcome is therefore GO or SEARCH; it can only be LANGUAGE if Verda finds
  witness failures.
- No search result was seen before this freeze.

## 3. Frozen rule (proposal corrected before any search result)

| verdict | condition |
|---|---|
| **INVALID** | the positive control fails: fewer than 8 of the 12 E12 acquired at any cell (the generator or harness, not REI, would be in doubt), or the unit gate fails |
| **GO** | some single cell (n, b) has ≥ 4 H12 acquired. ASK-1 stage 1 goes ahead with the cheapest such cell (smallest budget, then fewest cases) |
| **SEARCH IS THE LIMIT** | otherwise (≤ 3 H12 at every cell), and ≥ 6 H12 with a verified witness. Lessons need more than examples: worked steps or sub-concepts. The record names the smallest such lesson from the witnesses' generic forms |
| **LANGUAGE IS THE LIMIT** | otherwise (≤ 3 H12 at every cell), and < 6 verified witnesses. The record reports the missing operator forms in general terms that reveal no task |

INCOMPLETE (no verdict): a fatal worker, any row error, or a missing (concept, set, n) job.

**Corrections to the proposal:**
1. **"At some cell on a majority of case sets"** means the *same* cell (n, b) for 2 of 3 sets, with budgets monotone.
   Different sets solving at different cells do not add up.
2. **The positive control gates the result.** E12 must reach 8 of 12, or nothing can be concluded about H12.
3. **"Acquired" is exactness on 32 fresh hidden cases**, stricter than ASK-1's 20. Visible-fit programs that fail the
   hidden cases are counted and reported, never counted as acquired.
4. **Expressibility is counted only within the kernel's limits and only when verified.**

**What a GO does not show:** that a lesson pipeline (types, worked examples, storage as a named entry) works. It shows
only that examples suffice for search at that budget and case count.

## 4. Open count (`open_count.py`; from ORACLE-2's existing rows, counts only, not part of the rule)

H12 concepts per task: the concepts a task still lacks after ordinary lifelong learning, which can reach E12 on its own.

| H12 concepts per task | of the 409 failures | of the 300 failures D recovered |
|---|---|---|
| 0 (37 of these have no resolvable concepts) | 89 | 43 |
| 1 | 193 | 169 |
| 2 | 108 | 82 |
| 3 or more | 19 | 6 |

Output: `results/open_count.json`.

## Run (`verda_pretest.sh`; SMOKE=1 first)

Smoke and full runs write separate folders (`results/ask1-pretest-smoke/`, `results/ask1-pretest/`).

| run | contents | estimate |
|---|---|---|
| smoke | 2 concepts, 1 set, n = 8, budgets 1 and 2 s | about 10 min |
| full | 24 concepts × 3 sets × 3 case counts = 216 jobs | about 3.3 h on 8 workers |

The full-run estimate is a worst case: every H12 job runs all four budgets, 108 × 850 s, plus about 2,000 s of E12
jobs, about 94,000 s of work in all.

**Staged, never in git:**
- `data/oracle2/families/S0..S3.json`;
- `data/ask1/witnesses.json`;
- `data/dev/S*-io.json`, of which only the input length and value distribution is read.

**Commit afterwards (aggregates only):** `verdict.md`, `verdict.json`, `express/express.json`, `search/config.json`,
`search/status.json`, `data_sha256.txt`, `env.txt`, `unit.log`.

**Never commit:** `search/rows.jsonl` (per-case-set rows; counts and flags only, but raw), logs, or anything under
`data/`.

## Disclosures

- The material is development (dev592 families written by same-vendor model subagents). The generated case sets come from
  the same reference concepts.
- The witnesses were written by the custodian, who knows the reference code. They show expressibility, not
  discoverability.
- One machine type, one run.

## Addendum before any run (2026-12-22): what REI tries (owner request; descriptive, NOT part of the rule)

The search step records DETAILED traces with the existing recorder (`rei/observe.py`, `REI_OBSERVE=DETAILED`). That
recorder changed no row in OBSERVATORY-1 and only wraps existing functions.
- It covers every cell of all 24 concepts.
- Each episode is labelled with keys only (`concept|set|n|budget`).
- The raw traces contain task cases and stay with the custodian (`results/ask1-pretest/traces/`, never in git).

`analyze_traces.py` reports counts only, per concept under a neutral number (H01..H12, E01..E12, in `groups.json`
order):

**Strategies:** runs, work spent, work allotted, found, and the inferred stop.
- **work-bound:** spent ≥ 90 % of its allotment and found nothing;
- **ended early:** found nothing and spent less (its space or its own limits ended first);
- **skipped:** no time left.

**Hypotheses** (MH2) created and rejected, by source and rule.

**Wrong fits** from the rows.

**For each H12 concept with a witness:**
- whether every operator it uses is offered in the solve's language;
- its size and depth;
- its generic forms;
- a failure label with confidence:

| label | confidence | basis |
|---|---|---|
| never had the pieces | high | an operator of the witness is not offered |
| built a program but chose another | medium | a visible-fit program failed the hidden cases (the witness itself need not have been built) |
| had the pieces, no strategy builds that form | medium | every strategy ended early at the largest budget |
| right form but too deep | low | strategies were work-bound at the largest budget |

**A gap in the recorder:**
- deduce, bidir and COMPOSE do not report why they stopped or how large a program they reached;
- only the memory-based peers report `generated`;
- so "how far the search was from the witness" can only be inferred from work spent against allotment.

The smallest event to add, named here and **not** added to `rei/`: outputs
`{'stop': 'found' | 'allowance' | 'space', 'level_done', 'max_size', 'generated'}` on those three strategies'
`STRATEGY_FINISHED` events.

**The rule and verdict are unchanged.** The runner gains opt-in tracing (`--traces`, plus the per-episode tag), so the
freeze moves to this commit, still before any run. Local check: a tiny traced run with synthetic families gives the
same rows as untraced, and the analyzer runs on it.
