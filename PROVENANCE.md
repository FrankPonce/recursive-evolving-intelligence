# Provenance

Every file under `engine/`, `docs/imported/` and `lineages/` is a **verbatim** copy of a file at a recorded commit of a
source repository, extracted with `git archive` / `git show` (never from a working tree, so no uncommitted change
entered). `PROVENANCE.json` lists each file with its source repository, ref, commit, source path and SHA-256;
`tests/test_provenance.py` fails if any imported file changes without a record. Everything else in this repository is new.

Since 2026-12-20 the engine (`engine/`) may be changed when the change is recorded (`AGENTS.md` rule 2). Its entries
here and in `PROVENANCE.json` keep describing the files as imported; current hashes of changed engine files are in
`ENGINE-INTEGRITY.json` and each change is listed in `docs/engine-changes.md`. `docs/imported/`, `lineages/` and
`imported/` remain verbatim.

## Sources

| this repository | source repository | ref | commit | what |
|---|---|---|---|---|
| `engine/exnihilo/`, `engine/tests/`, `engine/examples/`, `engine/pyproject.toml`, `engine/PREREG_*.md` | Gravital-Technologies/ex-nihilo | `explore/invention-engine` | `18a151007a81428de09617bad8f1d7f72ad897ee` | the engine: kernel, search, Genesis, Cosmos, procedures, Σ2; its 425 tests; its experiment runners |
| `engine/lineage/rei/` | same | same | same | REI's canonical lineage, checkpoints 0000-0014, history and episodes |
| `engine/research/{hypotheses,capabilities,sealed_hashes}.json`, `engine/research/status.py`, `engine/tools/capabilities.py` | same | same | same | evidence registry, capability registry, sealed-set hashes |
| `engine/results/ob2-factorial-2026-12-02/laws.json`, `engine/results/law-mine2-2026-12-06/`, `engine/results/headroom51-2026-12-06/`, `engine/results/procedure-search1-2026-12-06/`, `engine/results/procedure-search1-rejudge-quiet-2026-12-06/`, `engine/results/prop1-v2-2026-12-02/{witnesses,summary}.json` + `run.log`, `engine/results/v3/demo/native/` | same | same | same | the result files that runners and tests here read (engine-mined material, pilot 1 records, a witness archive, a wasm test fixture) |
| `docs/imported/exnihilo/*.md`, `docs/imported/exnihilo/findings/` | same | same | same | `docs/` of the engine (except FUNDING, IDEA_MACHINE, DATA, RESTRUCTURE_PLAN, WEBSITE_RESTRUCTURE: business or website) |
| `docs/imported/exnihilo/root/` | same | same | same | README, HANDOFF, AGENTS, CLAUDE (agent lessons), VISION_V5, AUDIT_CURRENT, EXPERIMENTS, REPLICATION |
| `docs/imported/exnihilo/from-main/` | same | `main` (local; 1 commit not pushed) | `24e73b56bfedc6d56cf7a599b48c69a7d31a674b` | VISION, EDEN, EDEN_BUILD, EDEN_READINESS, NEURAL_TRANSFER |
| `docs/imported/exnihilo/from-other-branches/EDEN_E0A.explore-eden.md` | same | `explore/eden` | `c978da5a6d29b6a718b752d8bed7903594312042` | EDEN E0-a design and result (§11) |
| `docs/imported/exnihilo/from-other-branches/ARCHITECTURE_FUTURE.md` | same | `explore/architecture-study` (local only) | `cb72b9eb2fdbaffd772a1c83277e5ac44dbef5d1` | architecture study |
| `docs/imported/exnihilo/from-other-branches/PAPER1_DRAFT.md` | same | `docs/paper1` (local only) | `26ced4d5e7c397d3db78a293ba7fe5ae763973fc` | paper 1 skeleton |
| `lineages/rei2/research/rei2/` | automata (REI II worktree `D:/automata-rei2`) | `claude/rei2-start` | `d872660d1f5ab8e5e9017a254da7026330ac524e` | REI II Python research: BABEL 0-4, compose, ground, neuro, memory, learn2, transfer, concept, etc. |
| `lineages/rei2/docs/` | same | same | same | `docs/rei-ii/` (specification, GEN-1, SESSION-STATE, COGNITIVE-EXTENSIONS, ...), `docs/adr/v2.md`, `docs/work-items.json` |
| `docs/imported/automata/main/` (CONSTELLATION.md, REI-PHASE2.md, e3a.json) | automata | `main` | `198eb5311d247657530fe1edf23952cd20f37cdf` | Automata's CONSTELLATION study (typed graphs, G1-G4, E3a), the REI Phase II audit, E3a's raw result |
| `docs/imported/automata/liquid-cortex/` | automata | `claude/liquid-cortex-4b2208` | `98fce61b42b125b7c0ce27636b2254910c2860eb` | LIQUID CORTEX study and its Phase 1 verdict; LIQUID-GEN pre-registration |
| `docs/imported/exnihilo/from-other-branches/QUASAR*.{md,json}` | Gravital-Technologies/ex-nihilo | `claude/exciting-vaughan-47d7b4` | `7257cec4d419f4d8c2ed9fa6439f13bd2032b40d` | QUASAR Q1 write-up and its capability records |
| `lineages/rei2/kotlin-reference/` | same | same | same | REI II Kotlin cognitive core (`core/domain/.../rei2`, `memory/store`) and its tests, **reference only: not built here** (it needs the Automata Gradle build) |
| `imported/exnihilo-multihole/` | Gravital-Technologies/ex-nihilo | `explore/multihole` | `8874e9a14944c661321f96c941eb830e182eb8a4` | multi-hole (parameterized) abstractions: the branch's own kernel `exnihilo/cosmos.py`, pilot, test, pilot records. **Dormant** (`imported/README.md`) |
| `imported/exnihilo-scaffolding/` | same | `explore/scaffolding` | `744dc944a2ad7c5a324defa1dcaf8578815e2b5a` | `exnihilo/scaffold.py`, its pilot, the pilot and library-ablation records. **Dormant** |
| `imported/exnihilo-architecture-study/` | same | `explore/architecture-study` | `cb72b9eb2fdbaffd772a1c83277e5ac44dbef5d1` | P1b value reweighting inside the enumerator (`examples/arch_study/p1b_reweighted_enum.py`, `p1_policy_vs_enum.py`), P1 summaries. **Dormant** |
| `imported/automata-mbx/` | automata | `main` | `198eb5311d247657530fe1edf23952cd20f37cdf` | MBX v0 learner and controls, benchmark, synthetic requests, v0 result, `docs/benchmarks/mbx-v0.md` (negative). **Dormant** |

## Excluded on purpose

- Product and commercial code: Automata app and UI (`app/`), the opportunity and campus connectors, the Gravital website
  (`site/`, `tools/site/`), brand film, studio, deck, funding and application documents.
- REI II product documents: APP-WIRING, CAMPUS-CONNECTORS, OPPORTUNITY-SCOUT, PRODUCT-TRACK, OBJECTIVE-WORKFLOWS,
  MULTIMODAL-WORKFLOWS; the `opportunities/` and `campus/` research folders; the compiled phone benchmark jar; the
  specification PDF (its Markdown source is included).
- Private and held-out data, raw evaluation outputs and model weights: referenced by path and SHA-256 in `docs/DATA.md`.
- EX NIHILO's research conversation logs (`research/*_outbox.md`, `research/log/`), `data/` (1.2 GB, includes sealed
  families) and most of `results/` (644 MB): available in the source repository and its bundle.

## History

Source histories are preserved outside this repository as verified git bundles in `D:/Repos/rei-history/` (hashes and
verification in `docs/inventory/SOURCES-REPORT.md` section 4). This repository's own history starts at the import.

## Notes on verbatim content

- Some imported documents contain local Windows paths of the owner's machine and the owner's first name in working
  notes; they are kept verbatim. No credentials, email addresses or phone numbers were found by a pattern scan.
- `docs/imported/exnihilo/root/CLAUDE.md` is the engine's agent-lessons file; it is kept for its lessons, under a
  directory where it is not loaded automatically.
