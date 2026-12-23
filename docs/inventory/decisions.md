# Decisions, lessons and unfinished plans, with provenance

Extracted 2026-12-16 from Claude memory files and session transcripts under `<home>/.claude/`,
`.claude-abo/` and `.claude-fiu/` (`projects/*/memory/*.md` and `*.jsonl`), by keyword scripts
(`D:/Repos/rei-build/scan_transcripts.py`, kept outside the repository). Only the owner's own typed messages and memory
files were scanned. Entries are paraphrased; no transcript is copied, and personal details are left out. "cfg" names the
config folder; dates are the message or memory dates.

## Decisions by the owner

| date | provenance | decision |
|---|---|---|
| 2026-11-30 | cfg `.claude`, ex-nihilo memory `user-goal-ex-nihilo.md` | EX NIHILO was first aimed at idea generation for startups and hackathons; interest in a minimal non-LLM "cognitive seed" that invents its own ways of thinking |
| 2026-11-30 | `.claude` memory `feedback-results-over-speed.md` | a speedup must provably not change decisions |
| 2026-11-30 | `.claude` memory `feedback-preregister-before-claims.md` | treat pilots as hypotheses; claims need sealed, pre-registered tests (two small-seed pilots had failed replication) |
| 2026-12-03 | `.claude` transcript, ex-nihilo | no LLM, PyTorch or neural weights inside the organism; it "thinks but isn't really a language model" and will later express itself multimodally |
| 2026-12-04 | `.claude-fiu` memory `organism-should-be-alien-not-an-slm.md` | learned parts are allowed, but the organism must not become a generic LLM/SLM; it should develop "in an entirely different way" |
| 2026-12-04 | `.claude-fiu` memory `scaffolding-is-welcome-if-replaceable.md` | teach and improve REI freely and fast, provided everything taught is replaceable live; always attribute taught vs acquired gains |
| 2026-12-04 | `.claude-fiu` memory `astra-messages-are-input-not-orders.md` | forwarded research-partner messages are input; disagree where the evidence says so |
| 2026-12-05 | `.claude-fiu` transcript; engine docs §32 | REI is one persistent individual (canonical lineage) so improvements are cumulative |
| 2026-12-05 | engine docs `EDEN_E0A.md` §11 | after E0-a failed gate G1, the EDEN redesign is recorded and deferred |
| 2026-12-06 | `.claude-fiu` transcript | small Verda budgets approved that day for G3 and hosting questions (historical; current rule: no paid compute without approval) |
| 2026-12-06 | engine docs §47 | EDEN's release criterion is REI-A vs REI-B, not a benchmark score |
| 2026-12-07 | `.claude-fiu` transcript; engine docs §68 | three steps: assemble "REI-best", run a fair rematch against a local LLM on fresh independent tasks (EXT-2), and extend REI's language |
| 2026-12-09 | `.claude-abo` automata memory `compute-routing-rule.md` | (Automata) long jobs went to Verda on-demand within a small authorized budget; superseded for this project by "no paid compute without approval" |
| 2026-12-14 | `.claude` transcript, automata | the owner asked whether REI was being made smart or only a good agent; answer: mostly a good agent, so GEN-1 became REI II's headline measure |
| 2026-12-15 | `.claude-abo` automata memory `dataset-authoring-policy.md` | datasets are authored by Astra, Gemini or Claude, or by any model through a free chat the owner runs; record the author; the final test author must differ from the training-data author |
| 2026-12-16 | `.claude-abo` transcript, automata | REI gets her own repository (this one), separate from rei-ii |

## Lessons (evidence-backed)

| lesson | provenance |
|---|---|
| The engine optimizes whatever is cheapest to measure; every reward needs an adversary | `docs/imported/exnihilo/root/VISION_V5.md` |
| Small-seed pilots shrink or vanish on replication | `.claude` memory, 2026-11-30; VISION_V5 progress log 2026-12-01 |
| At fixed quality, the cheapest "improvement" is to think less (pilot 1) | engine docs §49.1, §55 |
| Whenever a CPU budget binds, results depend on machine load; concurrency inflates CPU up to 2.5x | engine docs §49.2, §53.1 |
| Check the judging material's headroom before comparing arms (ID1, G3, E0-a) | engine docs §52.8; `findings/ID1.md` |
| Implementer-written development data overstated performance about 3x against independent wording | `lineages/rei2/research/rei2/babel/README.md`, held-out v1 (2026-12-15) |
| Unverified reuse ships wrong answers (94/400 in TRANSFER-3b) | `lineages/rei2/docs/rei-ii/SESSION-STATE.md` |

## Unfinished plans found in the sources

- REI-A vs REI-B and the freeze manifest (engine docs §47, §53, §55): not started. Now roadmap P1.
- EH2-A registered round: blocked on a budget-design question since 2026-12-04 (`HANDOFF.md` of ex-nihilo).
- OUROBOROS v0 protocol: drafted, not frozen.
- OURO-ACQ sealed confirmation: family sealed by Codex on `claude/ouro-acq-confirm-964d8d`, not run.
- CUMULUS (engine docs §73): structured synthesizer built, headroom 7/10 with an oracle library; paused at the owner's
  request on 2026-12-07.
- EDEN E0-a re-run with part B redesigned: deferred.
- Paper 1 (`PAPER1_DRAFT.md`): skeleton; results and discussion are placeholders.
- REI II: GEN-1 items (owner), held-out v2 for BABEL (new author), BABEL arm F, CONCEPT-2, TRANSFER-3c.

## Style

New text in this repository uses American spelling (owner's preference recorded 2026-12-01 in the `.claude-abo`
ex-nihilo memory). Imported documents are verbatim and keep their original spelling.
