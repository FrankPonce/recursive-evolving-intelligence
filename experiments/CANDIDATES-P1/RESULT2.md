# P1 CANDIDATES run 2 (b2479f5): MH2V ADOPTED under PREREG2

**Run:** Verda Turin 16V, full run after a clean smoke, launched by the main session. Single shot, work 10 s, native3,
seq-8192. Rows and summary: `results/run2/` (and `run2-smoke/`).

**The only change since run 1** was the incumbent-protection fix (`RESULT1.md`).

| set | B (NEW+ALL+M2r+W2) | MH2 (reported) | **MH2V (primary)** |
|---|---|---|---|
| dev592 | 175 / 2 | 175 / 2 | 175 / 2 |
| dev83 | 20 / 10 | 23 / 7 | **24 / 6** |
| SM55 | 12 / 0 | 12 / 0 | 12 / 0 |
| total (hidden-valid / wrong fits) | 207 / 12 | 210 / 9 | **211 / 8** |

**Frozen rule (PREREG2), MH2V vs B:**
- not lower on any set: yes (equal on dev592 and SM55);
- higher in total: 211 > 207;
- wrong fits not higher: 8 ≤ 12.
- **Verdict: adopted.**

**Losses vs B per task:** none in either arm. The low-budget skip ("no room") happened once on dev592, where the
incumbent was returned untouched.

## Diversity and oracle ceiling (counts; hidden outcomes judged by the harness after the solve)

| set | candidates per solve (mean) | distinct behaviours (mean) | selection changes MH2 / MH2V | tasks with a hidden-valid candidate | B wrong or unsolved with a hidden-valid candidate | recovered by MH2V |
|---|---|---|---|---|---|---|
| dev592 | 5.19 | 1.10 | 4 / 9 | 169 | 0 | 0 |
| dev83 | 5.06 | 1.62 | 11 / 10 | 23 | 4 | **4** |
| SM55 | 5.17 | 1.33 | 0 / 0 | 12 | 0 | 0 |

## Readings

- **The verifier is useful once the candidates are genuinely different.** On dev83 (the Qwen comparison set) MH2V
  removes 4 of B's 10 wrong fits, turning them into hidden-valid answers. That is every case where a correct candidate
  existed, with no loss anywhere.
- **Candidate generation is now the bottleneck, not selection.** The ceiling equals what was selected on every set:
  no B failure with a correct candidate is left unrecovered. Most solves still produce a single behaviour (1.1 groups
  on dev592). More selection work (VERIFIER) pays only with more diverse candidates.
- **Integration** into the single-shot default follows, with one confirmation check (`verda_confirm.sh`).
