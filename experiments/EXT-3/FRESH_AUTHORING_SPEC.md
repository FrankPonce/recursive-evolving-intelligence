# EXT-3 fresh problem set: authoring specification (DRAFT, 2026-12-20; supersedes CUSTODIAN_BRIEF.md)

**Purpose:** the fresh set decides the EXT-3 headline. Public benchmarks are context only (Astra, 2026-12-20).

**Who sees what:**
- Authors and test writers work in separate sessions started by the main session.
- The implementer (the EXT-3 session) wrote this spec and never sees problems, tests or per-item results. It receives
  only file hashes and aggregate validation counts.

## 1. Roles and separation

| role | produces | sees |
|---|---|---|
| **Author** (per vendor, section 6) | statement, signature, reference solution, visible examples | this spec |
| **Independent tester** (a different session, ideally a different vendor from the author) | hidden test INPUTS written from the statement and signature only, never from the reference code | the statement, the signature and the visible examples |
| **Validator** (script plus a third session) | expected hidden outputs (reference run on the tester's inputs, in an isolated sandbox), consistency verdicts | everything; reports aggregates only |

**Why the tester is independent:** an author's own hidden tests tend to probe what the author's reference already
handles. A tester working from the statement probes what the statement promises. When reference and statement
disagree on a tester input, the validator flags the item and the author must fix the statement or the reference
before the freeze.

## 2. Size and composition (one set, FRESH-1, 390 problems + 10 continual families; revised after the pilot review)

| part | problems | argument kinds | used for |
|---|---|---|---|
| **A: REI-representable** | 300 | single flat integer list (180); several integer / integer-list arguments, as in Phase 2 packing (120) | headline Tracks 1 and 2: both systems can answer |
| **B: general** | 90 | strings, floats, nested lists, records, mixed (any JSON-representable Python types) | coverage (metric 1) and complete-set accuracy (metric 3); the model's breadth |
| **C: continual families** | 10 families × 6 tasks | as A | Track 4 (learning efficiency, transfer) |

- **Difficulty:** four levels, spread evenly within A and B.
  - Level 1: one step.
  - Level 2: two composed steps.
  - Level 3: position, window, running state or a counted loop.
  - Level 4: conditional, multi-stage, or a classic algorithmic idea (two pointers, prefix sums, greedy, simple DP).
  - At least 30 % of A and B are levels 3-4.
- **Sizing** (prospective; exact McNemar, two-sided α = 0.05, 80 % power; computed 2026-12-20). The pilot discordance
  rate was 21/72 = 29 %.

  | minimum practically meaningful difference | discordance 29 % | discordance 35 % |
  |---|---|---|
  | 10 points | 250 pairs | 300 pairs |
  | 15 points | 150 pairs | 150 pairs |

  Part A therefore has 300 independent problems, with no families inside A, so pairs are independent. The analysis is
  stratified by author vendor (a stratified McNemar / Mantel-Haenszel test). Family dependence exists only in part C,
  which is analyzed separately with the family as the cluster (cluster bootstrap).

## 3. One problem, two forms

Every problem in A and B is delivered in BOTH forms of the same hidden function:
1. **Natural-language form (Track 2):** a statement in 40-200 words, the signature (`def f(a0: list[int], a1: int) -> int`),
   and 3 public examples.
2. **Example-based form (Track 1):** no statement. The signature, 8 visible examples chosen so that the rule is
   identifiable from them alone, and nothing else.

Both forms share one hidden test set, so example-based and natural-language accuracy are measured on identical
items.

## 4. Format (JSON Lines, one problem per line)

```
{"id": "F1-A-0001", "part": "A", "level": 1-4, "author_vendor": "...", "statement": "...",
 "signature": {"name": "f", "params": [["a0", "list[int]"], ["a1", "int"]], "returns": "int"},
 "reference": "<python source, standard library only, defines f>",
 "public": [3 cases], "visible": [8 cases], "hidden": [>= 30 cases, from the independent tester]}
```

- **Case form:** `{"args": [...], "output": ...}`.
- **Bounds for part A:** integers -999..999 in inputs, |outputs| ≤ 10^9, lists of 0-20 items. Include edge cases:
  empty list, single item, duplicates, negatives, all equal.
- **Part C** adds `"family"` and `"order"`. Later tasks reuse earlier ones as parts; across families, use different
  concepts.

## 5. Rules for authors and testers

1. **Originality:** new problems only.
   - Do not reproduce or paraphrase MBPP, HumanEval, LeetCode, Codeforces, AtCoder, Project Euler, BIG-bench
     list_functions, PSB2, ARC, Advent of Code, or textbook exercises you recall.
   - Replace any problem you recognize.
   - No web search.
2. **Determinism:** references must be deterministic, run in under 1 s per case, and use no randomness, I/O or
   floating-point output for part A.
3. **Unambiguous examples:** for the example-based form, no simpler rule may explain all 8 visible examples but fail
   the hidden ones. The validator checks this against a small bank of simple rules.
4. **Isolation:** authors write only to their assigned folder in the custodian area (`D:\automata-eval\ext3\<role>\`).
   They do not read REI's repository experiments, test families or any other custodian folder.
5. **Reporting:** report back only counts, validation results and SHA-256 hashes. Never problem text.

## 6. Diversifying authorship beyond one vendor (options for the owner)

| option | how | cost and practicality | bias it removes |
|---|---|---|---|
| **a. Three-vendor split (recommended)** | parts A and B split evenly among Claude (Sonnet subagent), Gemini, and an OpenAI model; the tester for each item comes from a different vendor than its author | needs the owner's API access and approval for two external services. Precedent: the BABEL held-out set was written by Gemini (`docs/DATA.md`) | any single vendor's style. Results are reported per author vendor as a robustness check |
| b. Two-vendor split | Claude plus Gemini only | one external service | most of (a) |
| c. Human-authored core | the owner (or recruited students) writes 30-50 problems of part A; machine authors fill the rest | slow; strongest independence | model-authorship artifacts |
| d. Single vendor (Claude only) | the current draft | no external services | none; it shares the implementer's vendor. Report as a limitation |

- **Excluded as authors:** Alibaba / Qwen models (the competitor's vendor).
- **Per-author-vendor reporting:** results are always reported both pooled and per author vendor.

## 6b. Owner decision (2026-12-20) and the chosen authors

**Constraints:**
- other vendors only where they need no intervention from them: no new accounts, keys or paid APIs, and no gated
  models;
- no Qwen/Alibaba-derived models (including DeepSeek-R1-Distill-Qwen);
- no third-party re-quantizations.

**Chosen:**

| vendor | author model (verified 2026-12-20 on the official page) | served | tests the items of |
|---|---|---|---|
| OpenAI | `openai/gpt-oss-20b` @ `6cee5e81`; Apache-2.0, ungated, 21B MoE in MXFP4 (fits 16 GB) | vLLM 0.19.1 on Verda, `Reasoning: high` | Mistral, and half of Claude |
| Mistral AI | `mistralai/Ministral-3-14B-Reasoning-2512` @ `5d85865c`; Apache-2.0, ungated, 14B BF16 | vLLM 0.19.1 (Mistral format, `--reasoning-parser mistral`) | OpenAI, and half of Claude |
| Anthropic | blind Claude subagents (`CLAUDE_AUTHOR_BRIEF.md`) | custodian | (none: Claude does not test on Verda) |

**Candidates considered and not chosen:**
- `Mistral-Small-3.2-24B-Instruct-2506`: ungated, but older and not a reasoning model; 24B BF16 needs more than 48 GB
  with KV cache.
- `DeepSeek-V2-Lite-Chat`: custom "other" license, 2024.
- Newer DeepSeek-V4 and Mistral-Large/Small-4 models: far beyond one GPU.
- `google/gemma-3-27b-it`: gated.

**Harness:** `fresh_author.py`, run by `verda_fresh_author.sh`.
- **Fixed rules:** the tester vendor always differs from the author's; the statement is frozen once tested; one
  reference-only repair round for the open-weight authors.
- **Keeping an item:** tester agreement ≥ 0.9 and at least 30 hidden cases.
- **Dropped:** items failing either rule, counted with reasons; Claude items that fail are dropped, since there is
  no repair round.

## 7. Validation gates before the freeze

1. **Script:** schema, bounds, unique ids; the reference passes all public, visible and hidden cases in the sandbox;
   no two part-A problems agree on the union of their inputs; the hidden cases cover the declared edge cases.
2. **Validator session:** statement vs reference consistency on the tester's inputs; example-identifiability (rule 3);
   originality spot check (does the problem resemble a known benchmark item?).
3. **Fixes:** items failing a gate are fixed by their author, or dropped, before the preregistration freeze. After the
   freeze nothing changes. Dropped items are counted in the report.
