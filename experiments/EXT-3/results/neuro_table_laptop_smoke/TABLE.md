# NEURO-PARALLEL-1 comparison table: LAPTOP SMOKE (2 s budgets, unpinned Windows laptop, test plugin; development only)

Set: `ext3_dev77`. Solve rate = hidden-valid / hidden-scored. Lost / new = against the current native3 row on the same task ids.
Speculative portfolio work is labeled and reported apart from charged work. Aspirations are for prioritization, not gates.

## Fixed-work mode (budget work:2, backend native3)

| configuration | solves | solve rate | median latency (s) | peak RAM (MB) | CPU s | energy (J) | lost / new vs native3 | generated | executed | retained | candidates per CPU s | neural s (share) | speculative / discarded units |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| current native3 | 15/72 | 20.8 % | 0.32 | 84.9 | 21.8 | n/a | - | 314145 | 306278 | n/a | 14410.3 | 0 (0 %) | 0 / 0 (speculative) |
| + fake neural plugin (TEST ONLY) | 15/72 | 20.8 % | 0.32 | 98.9 | 19.1 | n/a | 0 / 0 | 314145 | 306278 | n/a | 16447.4 | 0.08 (0.4 %) | 770 / 308 (speculative) |
| Qwen3.5-2B thinking off | 6/72 | 8.3 % | 41.41 | GPU: BF16 weights about 4.5 GB (vLLM KV reservation is not the footprint) | n/a | 65300.1 | 12 / 3 | 423894 tokens | n/a | n/a | n/a | n/a | n/a |
| Qwen3.5-2B thinking on | 17/72 | 23.6 % | 43.84 | GPU: BF16 weights about 4.5 GB (vLLM KV reservation is not the footprint) | n/a | 92292.5 | 7 / 9 | 673808 tokens | n/a | n/a | n/a | n/a | n/a |

- Qwen3.5-2B thinking off: latency = per task, sum of call latencies under 16-way concurrency; energy = GPU, net of 34.9 W idle; the same Qwen run appears in both modes (it has no work or wall budget).
- Qwen3.5-2B thinking on: latency = per task, sum of call latencies under 24-way concurrency; energy = GPU, net of 34.9 W idle; the same Qwen run appears in both modes (it has no work or wall budget).
- REI rows: latency = median per-task wall time; CPU seconds = solver process CPU time; energy = not exposed on this machine; executed = candidates evaluated for observational equivalence (retained needs a backend or plugin counter).

Aspirations: current native3: over_30=False, neural_under_10pct=True, candidate_reduction_x=1.0, about_3x_fewer_at_comparable_solves=False; + fake neural plugin (TEST ONLY): over_30=False, neural_under_10pct=True, candidate_reduction_x=1.0, about_3x_fewer_at_comparable_solves=False

## Fixed-wall mode (budget wall:2, backend native3)

| configuration | solves | solve rate | median latency (s) | peak RAM (MB) | CPU s | energy (J) | lost / new vs native3 | generated | executed | retained | candidates per CPU s | neural s (share) | speculative / discarded units |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| current native3 | 26/72 | 36.1 % | 0.84 | 94.2 | 59.9 | n/a | - | 3234737 | 3171441 | n/a | 54002.3 | 0 (0 %) | 0 / 0 (speculative) |
| + fake neural plugin (TEST ONLY) | 26/72 | 36.1 % | 0.85 | 117.9 | 58.4 | n/a | 1 / 1 | 3829734 | 3757855 | n/a | 65577.6 | 0.08 (0.1 %) | 770 / 308 (speculative) |
| Qwen3.5-2B thinking off | 6/72 | 8.3 % | 41.41 | GPU: BF16 weights about 4.5 GB (vLLM KV reservation is not the footprint) | n/a | 65300.1 | 23 / 3 | 423894 tokens | n/a | n/a | n/a | n/a | n/a |
| Qwen3.5-2B thinking on | 17/72 | 23.6 % | 43.84 | GPU: BF16 weights about 4.5 GB (vLLM KV reservation is not the footprint) | n/a | 92292.5 | 17 / 8 | 673808 tokens | n/a | n/a | n/a | n/a | n/a |

- Qwen3.5-2B thinking off: latency = per task, sum of call latencies under 16-way concurrency; energy = GPU, net of 34.9 W idle; the same Qwen run appears in both modes (it has no work or wall budget).
- Qwen3.5-2B thinking on: latency = per task, sum of call latencies under 24-way concurrency; energy = GPU, net of 34.9 W idle; the same Qwen run appears in both modes (it has no work or wall budget).
- REI rows: latency = median per-task wall time; CPU seconds = solver process CPU time; energy = not exposed on this machine; executed = candidates evaluated for observational equivalence (retained needs a backend or plugin counter).

Aspirations: current native3: over_30=False, neural_under_10pct=True, candidate_reduction_x=1.0, about_3x_fewer_at_comparable_solves=False; + fake neural plugin (TEST ONLY): over_30=False, neural_under_10pct=True, candidate_reduction_x=0.84, about_3x_fewer_at_comparable_solves=False

## Original pilot (frozen; Python backend, 10 reference s; first Qwen run)

- REI (pilot configuration): 20/72 hidden-valid.
- Qwen3.5-2B thinking on (pilot): 17/72 hidden-valid.
