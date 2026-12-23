# PREREG_PROP1A: confirmation of acquired witness functions (frozen 2026-12-02, committed before any confirmation result was seen)

**Question (Astra).** Do the witness functions Cosmos acquired autonomously (PROP-1A v2 archive), deployed through the
corrected generic backward engine, raise Genesis's valid solves on **fresh** task families at fixed time? The
comparison is against PULSAR forward search, compute-matched forward search, sham witnesses, and the same engine with
hand-written witnesses.

**Development history this protocol follows** (docs/RESULTS.md PROP-1A):
- v1/v2 were negative.
- The parity diagnostic found the deployment defect.
- On development families 1–3 at 10 s, the corrected-engine replicate gave: B 144, B+ 145, SHAM 147, HAND 176,
  COSMOS 206, HAND-G 210.

The engine was corrected on those families, hence this confirmation.

## Frozen mechanism
- **Witness archive:** `results/prop1-v2-2026-12-02/witnesses.json`, with 18 certified witnesses and 246.2 discovery
  CPU s. It is used as is: no re-discovery, and no `--v3` discovery.
- **Engine and schedule:** `examples/prop1_witness.py --v3`, which uses the corrected generic engine
  `examples/prop1_parity.py` `Gen1Counted`.
  - **Validation contracts:** a witness proposal is accepted only if the operator rebuilds the goal from the proposed
    values on every example, and the values have the kernel's declared argument kinds. Rejections continue the search,
    and one-sided scans are fused. Every assembled program is executed on the visible cases before it is returned;
    validity is then judged on hidden cases.
  - **Schedule (W20R):** forward search takes 20 % of the budget, then backward search on the forward behaviour table
    (depth 3), then forward search resumes for the remainder.
- **Execution profile:** `accelerated`, the PULSAR forward engine (`pulsar_ob1.FastGuided`).
- **Runner:** `examples/prop1a_confirm.py`. `run` refuses to start if any file in its import closure, or the archive,
  differs from the hashes below.

## Families and tasks
- **Families:** CA2 generator seeds **54–63**, `ca2_diag.generate(sd, 8, 40)`, related + unrelated = 80 tasks per
  family, **800 tasks**.
- **Freshness checked before freezing:** no file in `examples/`, `results/`, `docs/`, `research/` (excluding sealed)
  or `PREREG_*.md` uses them as task ids (`s54:`…`s63:`), `family` fields or `generate(54..63, …)`. Every textual hit
  was incidental (counts such as "families": 56 in an unrelated pilot, and numbers in prose).
- **Note:** the generator seeds each family's probe inputs with `seed + 1`, so family 53's probe RNG equals seed 54.
  That affects probe inputs only, not concepts or tasks.
- **Same generator:** these are new seeds from the development generator, not independently authored families. A
  later external-generalization test needs independently authored families (Astra) and is not part of this protocol.

## Arms (all in one shuffled job list, shuffle seed 54)
| arm | meaning |
|---|---|
| B | PULSAR forward search only, 10 s |
| B+ | B plus amortized discovery CPU: 246.2 s / 800 tasks = 0.31 s more per task |
| SHAM | corrected engine, random well-typed programs of matched size in the same witness slots |
| HAND | PROP-0's original engine with hand-written witnesses (reference) |
| HAND-G | corrected engine with PROP-0's hand-written witnesses |
| COSMOS | corrected engine with the 18 acquired certified witnesses |

**Budget:** 10 s wall per task, 12 worker processes. Each run stops at the first program that reproduces the visible
cases.

## Endpoints and analysis (fixed)
- **Primary:** COSMOS − B in valid (hidden-case) solves, as the paired per-family difference over the 10 families.
  The 95 % CI is a percentile bootstrap over families (10,000 resamples, seed 0).
- **Verdict:**
  - **CONFIRMED** if the CI lower bounds of COSMOS − B, COSMOS − B+ and COSMOS − SHAM are all > 0.
  - **PARTIAL** if only COSMOS − B is > 0.
  - **NOT CONFIRMED** otherwise.
- **No equivalence claim:** COSMOS − HAND-G is reported with its CI, but no equivalence to hand-written witnesses is
  claimed in either direction.
- **Secondary (descriptive):**
  - paired gained and lost tasks for every contrast
  - families improved
  - visible-only fits (overfit)
  - backward solutions returned vs valid
  - censored mean time to a *valid* solution (unsolved or invalid = 10 s)
  - effective search reach: operator-count histogram of valid backward programs, against development's completed
    forward level 3
  - CPU, wall time and peak working set (MB) per arm
  - acquisition amortization: discovery CPU per task and per extra valid solve over B
- **Analysis code:** `prop1a_confirm.py analyze`.

## Machine diagnostics and the compromised-run rule (fixed before the run)
**Before starting** (no outcome has been seen, so not starting is not selection):
- record the CPU load and a single-process forward-throughput probe (sentinel: candidates executed in 2 s on dev
  family 1 tasks, after a warm-up)
- do not start if the load is > 30 %, or if the probe median is < 85 % of the machine reference (57,000, measured
  2026-12-02)

**Calibration burst:** the real arm mix on **development** family 1 (10 tasks × 6 arms), with 12 interleaved sentinels
at the same worker count. Its sentinel median is the load-matched baseline.

**During the run:** 48 sentinels are interleaved in the job list.

**After the run:** the single-process probe is repeated.

**Compromised** means the in-run sentinel median is < 75 % of the calibration median, or the post-run probe median is
< 85 % of the pre-run median.

**If the run is compromised:**
- It is still analysed and reported in full.
- The whole confirmation is rerun once, unchanged, with 8 workers into a new directory.
- That rerun becomes the primary analysis only if it is not itself compromised. Both runs are reported.
- No run is discarded, whatever its result.

## Interpretation fixed in advance
- No arm, witness, engine or analysis changes after the run starts. Results are reported whatever the verdict,
  including in `research/hypotheses.json` (PROP-1A confirmatory field) and `docs/RESULTS.md`.
- **What a confirmation would show:** on fresh concept families from the same generator, Cosmos-acquired witnesses
  improve Genesis's fixed-time solving beyond forward search and both controls.
- **What it would not show:**
  - generalization to independently authored tasks
  - correctness of the witnesses beyond their bounded certification domain (soundness at use time comes from
    per-use checks and execution)
  - equivalence to hand-written witnesses
- **Kept on record:** the v1/v2 negative runs and both development v3 runs.

## Pinned files (sha256)
| file | sha256 |
|---|---|
| `examples/ca2_diag.py` | 8a55957db9c40005c871acbd287485be82b9375b49163d5edb09eac08ec97427 |
| `examples/ob1_diag.py` | eae9285988a52b5f5825f793571c5fd1900b82699fd386c6fc102fae348cbd14 |
| `examples/ob1_engine.py` | 7260972746da52bbde28c3e5e288575314b2587b25e63087f2deafad7f32b34d |
| `examples/ob1_run.py` | f43d86066e55692c19fac86c8bb8c2bbcdfef9caa80b1f2fb06248c5a53858e0 |
| `examples/ob2_laws.py` | b5a91eca6891988be0fa470e9e31e0726453934e8e9ec79fa52eebb69dda7298 |
| `examples/prop0_bidir.py` | 0f52a96b7d47f264d1e48c17096f9b7da797aba1300a7847c03a19897718e85f |
| `examples/prop1_parity.py` | f8760b4de38c4e223d7e532902f66fcf9986b12fdffd5321d6a75bef5e322031 |
| `examples/prop1_witness.py` | 8a61dd88b4c4653d3307e982322dcf535818c771d0f4120068ccb0d49ee0c5ed |
| `examples/prop1a_confirm.py` | 061af03cb5c89e401ab52668ed1a281edb15224789cbdc1791e56c9fdab4b9c4 |
| `examples/pulsar_bench.py` | ce41660ddc43c28d65159b7804cb043b1982bd77fdbb33450d465481bf067f9e |
| `examples/pulsar_ob1.py` | 8db72be317441b4d3ba4ac368649e9be5598adb26ce086ee6586f8f0145eeea0 |
| `examples/seed_eval.py` | 856883a12b655a26f3d6f5cc7cab1bd039e373ea498e16776f044ada91b0fe96 |
| `exnihilo/__init__.py` | 48ceb4b6b8cc328a473e8de07b3ad2fe828ba7ea1fffe90e973ab0d8466eb488 |
| `exnihilo/cosmos.py` | 2883af15c12c71fdacd5d8f5a7d4cda1b3d0eb395f167b1eab3598080f70e0d3 |
| `exnihilo/domains.py` | 3cf59048361f9abd5ffd33418d9b570d7dd01bb0799ac5a4ac19804a2fec6791 |
| `exnihilo/memory.py` | 93ba9a0acb2556864ff1eb5784acad4bb7036bb2b7f5cb688db33391b610dbfb |
| `exnihilo/pulsar.py` | 6ec4a46722495573b50ea2683bf20ca4fd1f7ca4973c6b0888e6dcb4755ccce0 |
| `exnihilo/search.py` | 399ea0e1862a4fc216037d86fe242ff96dd7eb358adc3e12c33e5954d7dc5064 |
| `exnihilo/substrates.py` | 5db75e3a9fc3a13912a40c81b3d38f6325341130f7878397b544ca54e70d11e4 |
| `results/prop1-v2-2026-12-02/witnesses.json` | 4dd72670ef03a770a8ca048aa5d255036f863ca4b56c02ea33503f03e71e5a1c |
