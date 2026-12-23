# imported/: capabilities copied verbatim, DORMANT

Capability audit action 3 (`docs/inventory/CAPABILITY-MATRIX.md` §5), 2026-12-17. These are verbatim copies (via
`git archive`) of capabilities that the engine import (`engine/` = `explore/invention-engine` at `18a1510`) never
contained. Each file is recorded in `PROVENANCE.json` (`tools/provenance.py`, rules for `imported/`).

**Dormant means:** nothing in `rei/`, `engine/` or `experiments/` imports them, and nothing puts these folders on
`sys.path`. Adopting one means porting it into `rei/` (citing the source file), then running a development ablation
before using it in any registered run.

| folder | source | commit | what | status at source |
|---|---|---|---|---|
| `exnihilo-multihole/` | ex-nihilo `explore/multihole` | `8874e9a` | H18-lite: arity-generic, multi-hole (parameterized) abstractions. **The branch's own `exnihilo/cosmos.py`**, a kernel forked on 2026-12-01 from `2928828`, is not the engine's kernel; the pilot, its test and its pilot records are included | development pilot |
| `exnihilo-scaffolding/` | ex-nihilo `explore/scaffolding` | `744dc94` | `exnihilo/scaffold.py`: structural scaffolding decomposition with credit reliability; the pilot and its records; the library-retention ablation (+0.85 [0.30, 1.35], dev) | development |
| `exnihilo-architecture-study/` | ex-nihilo `explore/architecture-study` | `cb72b9e` | P1b: value reweighting inside the enumerator (`p1b_reweighted_enum.py`, which builds on `p1_policy_vs_enum.py`) and its summaries ("never fewer solves, 1.68× fewer executions") | development |
| `automata-mbx/` | automata `main` | `198eb53` | MBX v0, a mushroom-body sparse associative learner, with its control learners (kNN, LinUCB, frequency), benchmark, synthetic DeepSeek-written requests and the v0 result | **negative** on procedure selection (LinUCB 0.897 > MBX 0.878 > kNN 0.820); never tested on search |

Adoption order and rationale are in `docs/inventory/CAPABILITY-MATRIX.md` and `docs/HANDOVER-2026-12-17.md` §5.
