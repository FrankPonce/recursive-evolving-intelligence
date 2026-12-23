# MULTIHYP-2 rerun (47d0a2c): KEEP OFF, MULTIHYP-2 stays off (Verda Turin 16V, smoke then full, 0 errors)

Raw outputs: `results/run2/` (and `-smoke`). Frozen rule: PREREG.md (unchanged since f108d3d).

| | B hidden-valid / wrong | W (MH2W) |
|---|---|---|
| dev592, work 10 s | 175 / 2 | 174 / 3 |
| dev83, work 10 s | 24 / 6 | 24 / 6 |
| SM55, work 10 s | 36 / 1 | 36 / 1 |
| total | 235 / 9 | 234 / 10 |
| dev83, wall 10 s | 31 / 11 | 31 / 11 |

Rules 1 to 3 fail; rule 4 (wall) holds, as do the unit gate and the replicate.

## Generation went up as intended
- **Tasks with more than one behavior:** dev592 14 -> 53; dev83 16 -> 26; SM55 6 = 6.
- **Oracle ceiling** (a kept group passes the hidden tests, counts only): dev592 169 -> 170; dev83 23 -> 24.
- **Source of the new candidates:** the `forward` source (REI's forward space on visible + 8 probes). The typed source
  was mostly starved of time, and the composition source harvested rarely.

## Selection is the problem: the flipped tasks (row fields only)
Every changed outcome is a verifier replacement (MH2V selector `verifier-42afed287f85`) of the incumbent by a
widening candidate. Bench rows keep the verifier's decision (replaced / abstain) but not its per-candidate scores, so
no score is available from the rows. The MH2 group record gives size and Occam score.

- **dev592 `S2A:S2-A-L0-06` (correct -> wrong):** incumbent `d_nsort(x)` (compose1; size 2, Occam -6, agreed by 5
  sources) replaced by `d_take(d_nsort(x), 7)`. That candidate came from the widen `forward` source (labeled `bidir`;
  size 5, Occam 5, one source). Kept groups 5, of which 3 hidden-valid.
- **dev592 `S2A:S2-A-L0-08` (correct -> wrong):** incumbent `d_every2(x)` (size 2, 4 sources) replaced by the widen
  candidate `d_every2(d_take(x, 7))` (size 5). Kept groups 5, of which 1 hidden-valid.
- **dev592 `S0A:S0-A-L1-01` (wrong -> correct, the one win):** `reverse(d_nsort(x))` replaced by the widen candidate
  `reverse(d_nsort(unique(x)))`.
- **The rest:** nearly all other replacements swapped a small, multi-source incumbent for an equivalent-on-hidden
  widen variant (an inserted `unique`, `d_take(x, d_k3(d_head(x)))`, and so on), with no outcome change. On dev83 and
  at wall, replacements traded one wrong fit for another.

## Lesson recorded
Widening adds candidates that the current verifier cannot rank reliably. The P3 verifier was trained on hypotheses
from REI's ordinary strategies. Its route one-hot labels widen fits as `bidir`, and it never saw truncation-style
variants (`d_take(..., k)` with a digit constant, inserted `unique`) that agree on every visible case and on the
probes the grouping used.

Here it overrode the Occam signal:
- the incumbents were size 2 to 4 and agreed by 4 to 6 independent sources;
- the replacements were size 5 and came from a single source.

What a future attempt needs before widening can pay:
1. **A verifier retrained** on candidate sets that include widening candidates. Hard negatives would be truncation
   and insertion variants from generated tasks; the route features would mark the widening source separately.
2. **Or a conservative gate:** a widen-only group may replace the incumbent only if it is also simpler or supported by
   a second source.
3. **Probes that separate such variants.** For example, inputs longer than the largest constant would catch
   `d_take(x, 7)`, and inputs with duplicates would catch an inserted `unique`. Then grouping alone splits them, before
   the verifier has to choose.
