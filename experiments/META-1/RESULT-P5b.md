# META-1 P5b broader reflexes: KEEP OFF. META-1 P5 stops here (its one remaining iteration)

**Run:** code d9df0e5 (`claude/meta1-reflex`, main 9f087dd + `REI_REFLEX=v2`).
- Duration: 60 minutes.

**Records:** `results-p5b/` holds the verdict, environment, data hashes, unit log, run log and the cascade analyses. Raw
rows are at `D:\Repos\rei-build\rfx2\out\results\meta1-reflex-v2` (and `-smoke`).

**Rule:** frozen in `PLAN-P5b.md` (P5's, unchanged).

## Verdict (REFLEX v2 vs BASE = the 9f087dd default)

| measure | BASE | REFLEX v2 |
|---|---|---|
| lifelong hidden-valid (S0 / S1 / S2 / S3) | 1324 (419 / 262 / 319 / 324) | **1322** (**418** / 262 / 319 / **323**) |
| lifelong wrong fits | 65 | **66** |
| work on 1,322 commonly hidden-valid solves | 2161.7 ref s | 2146.7 ref s (**−0.7 %**) |
| ... exam phases only (408) | 991.1 | 991.4 |
| reflex activations (incorrect) | – | 23 (5) |
| work on the activated tasks | 25.3 ref s | 1.1 ref s |
| single shot dev592 / dev83 / SM55 | 182/2, 25/6, 36/1 | identical |

The rule fails on four conditions:
- hidden-valid total (−2);
- families S0 and S3 (−1 each);
- wrong fits (+1);
- work (−0.7 %, against the required 5 %);
- incorrect activations: 5 of 23 = 22 %, against the 5 % limit.

**KEEP OFF.** META-1 P5 stops, as agreed.

## Reading

- **Broadening worked where intended.** Rank-only candidates and memory / library adapters raised activations from 2
  (P5) to 23. Each activation is far cheaper than the search it replaces: 25.3 → 1.1 ref s over the activated tasks.
- **It still fires too rarely to matter.** All 23 activations are learning solves, all early in the streams (sessions 0
  to 4, plus one in session 7). Most later familiar-memory solves are exams or deeper forms. The census ceiling (about
  10 % of work) assumed every top-3 one-step case would be reached and checked first. In practice the reflex covers 15
  ref s of savings out of 2,162.

## The 5 incorrect activations (adapter family)

All 23 activations are learning solves, so their programs are in the streams' checkpoints (`rei.solutions`). Each one
was classified against the stored memories.

| stream | task | form returned | adapter family | BASE on the same task |
|---|---|---|---|---|
| WXYZ, XWZY, XYZW, ZWXY | S0-A-L1-01 | `reverse(d_nsort(x))` | built-in adapter after a memory, `op(m(x))` | **the same program, also hidden-invalid** (deduce or recall in every stream) |
| ZWXY | S0-A-L1-08 | `m(d_tail(x))`, with `m = h_map(abs(x), d_m3ed5384d3a(x))` | adapter applied **inside** the memory, `m(adapter(x))` | **hidden-valid**, with a different program |

- **4 of the 5 are the default's own wrong answer.** The reflex returned exactly the program BASE returns on
  S0-A-L1-01, and every one of the 8 BASE streams gets that task wrong. The visible cases do not separate the two
  hypotheses. A reflex cannot fix that, but it does not make it worse.
- **1 of the 5 is reflex-specific:** S0-A-L1-08 in ZWXY. The reflex applied the adapter to the memory's input
  (`m(tail(x))`). That fits the visible cases but not the hidden ones, while the default found the correct program.

**For a future attempt:** the risky family is `m(adapter(x))`, which changes what the memory sees. The other forms
(`op(m(x))`, library outer) produced no reflex-specific error here. A reflex should verify beyond the visible cases
before returning, for example:
- MH2V-style probe agreement against an alternative;
- requiring the memory's own stored cases to be preserved under the adapted form;
- preferring `op(m(x))` over `m(op(x))` when both fit.
