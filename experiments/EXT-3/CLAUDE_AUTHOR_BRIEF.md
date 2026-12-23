# EXT-3 FRESH-1: brief for blind Claude authors (custodian use; 2026-12-20)

**How this brief is used:**
- The main session gives this brief to Claude subagents acting as custodial authors.
- The implementer (the EXT-3 session) wrote it and never sees what the authors produce.
- Authors write ONLY to the custodian area the main session names, for example
  `D:\automata-eval\ext3-fresh\claude\`. They report back counts and SHA-256 hashes only, never problem text.
- The main session stages the merged file as `data/ext3fresh/claude_authored.jsonl` for the Verda job
  (`experiments/EXT-3/verda_fresh_author.sh`).
- On Verda an independent tester from ANOTHER vendor (OpenAI gpt-oss-20b or Mistral Ministral-3-14B) writes the hidden
  tests from your statement alone, and the reference outputs are computed in a sandbox.
- **No repair round for Claude items:** the GPU job cannot call Claude. An item whose reference disagrees with the
  tester on more than 10 % of cases is dropped. Make each statement exactly match its reference.

## Who writes what

- **Total Claude share:** 60 single-list problems, 40 multi-argument problems, 30 general-type problems and 3
  families of 6.
- **Split across 5 authors** so no single context writes everything:

  | author | single-list problems (part A) | multi-argument problems (part A) | general types (part B) | families (part C) |
  |---|---|---|---|---|
  | 1 | 12 | 8 | 6 | - |
  | 2 | 12 | 8 | 6 | - |
  | 3 | 12 | 8 | 6 | - |
  | 4 | 12 | 8 | 6 | 1 |
  | 5 | 12 | 8 | 6 | 2 |

- **Difficulty within each author's share:** spread evenly over levels 1-4.
  - Level 1: one step (a single transformation or aggregate).
  - Level 2: two composed steps.
  - Level 3: position, a sliding window, running state or a counted loop.
  - Level 4: conditional or multi-stage logic, or a classic algorithmic idea (two pointers, prefix sums, greedy,
    simple DP).

## Rules

1. **Originality:**
   - Invent new problems.
   - Do not reproduce or paraphrase MBPP, HumanEval, LeetCode, Codeforces, AtCoder, Project Euler, BIG-bench
     (list_functions), PSB2, ARC, Advent of Code or textbook exercises. If you recognize one, replace it.
   - No web search.
   - Do not read anything else in the custodian area, or REI's experiments, curricula or test families.
2. **Reference solution:** plain deterministic Python 3, standard library only, no I/O and no randomness. A top-level
   function `f` with exactly the declared parameters, under 0.1 s per call.
3. **The statement is the specification:** it alone must determine the output for every valid input, including empty
   lists, ties, negatives and extremes.
4. **Examples:**
   - Give inputs only; outputs are computed by running your reference.
   - Give 3 public inputs (shown with the statement), plus 8 visible inputs chosen so that the rule is identifiable
     from the 8 input/output pairs alone, with no simpler rule fitting all 8. Families give 6 visible inputs per task.
5. **Bounds for single-list, multi-argument and family problems:**
   - integers in -999..999, lists of 0..20 integers;
   - the output is an integer (|v| ≤ 10^9), a list of integers, or a bool.
6. **Multi-argument signatures (part A):** use only these: `(list[int], int)`, `(int, int)`, `(list[int], list[int])`,
   `(list[int], int, int)`, `(int, int, int)`.
7. **General types (part B):** at least one argument or the return value is NOT an integer or a list of integers
   (strings, floats, nested lists, dicts with string keys, mixed). Keep inputs small and JSON-representable.
8. **Families (part C):** 6 tasks over one integer list each, ordered easy to hard. Later tasks reuse earlier ones as
   parts (for example task 2 = task 1 followed by a filter; task 5 combines tasks 2 and 3). Different families use
   different concepts.

## Output format: JSON Lines, one problem per line

```
{"id": "claude-<author#>-<A|B|C>-<nnn>", "part": "A" | "B" | "C", "level": 1-4 (null for C),
 "title": "...", "statement": "40-200 words (C: 20-120)",
 "params": [["a0", "list[int]"], ["a1", "int"]], "returns": "int",
 "reference": "def f(a0, a1):\n    ...\n",
 "public_inputs": [[...], [...], [...]], "visible_inputs": [[...] x 8 (C: x 6)],
 "family": "claude-<author#>-F<k>" (C only), "order": 1-6 (C only), "author_model": "<model id>"}
```

Each element of `public_inputs` and `visible_inputs` is the LIST OF ARGUMENTS of one call. For example
`[[3, 1, 2], 2]` for `f(a0=[3, 1, 2], a1=2)`, and `[[5, 4]]` for a one-argument `f([5, 4])`.

## Self-check before reporting

- Run each reference on its public and visible inputs, without printing them to anything outside the custodian area:
  - it must not raise;
  - outputs must be within the bounds;
  - results must be identical on a second run.
- Ids must be unique, and the counts per part must match the table.
- **Report:** counts per part, failures fixed, and the SHA-256 of your file.
