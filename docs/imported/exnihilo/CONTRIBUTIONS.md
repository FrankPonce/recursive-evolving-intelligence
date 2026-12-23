# Contribution ledger (human and AI)

Required for disclosure (e.g. ICML 2027 AI statements, ACM policy) and for separating teacher-supplied knowledge from
autonomous learning (GENESIS.md §7). Frank Ponce is responsible for scientific direction, resource decisions and all
conclusions. Raw evidence, frozen protocols and negative results live in `results/`, `PREREG_*.md`, `docs/RESULTS.md`; the
research conversation in `research/*_outbox.md` and `research/log/` (Codex prompts and outputs verbatim).

| Contributor | Model / version (as known) | Substantive contributions |
|---|---|---|
| Frank Ponce (human) | — | Project vision (EX NIHILO, Genesis, Cosmos); direction; approvals of protocols, downloads, publication; funding applications (Emergent Ventures written personally) |
| Claude (implementation, experiments) | Claude Code; Claude Opus 5.5 (`claude-opus-5-5`) in the 2026-12-01 sessions | Engine and experiment code (memory, libenum, profiler, substrates, H28 harness, HD1), running experiments, analyses, documentation, mailbox posts |
| Astra (theory, strategy) | ChatGPT (Frank's account) | Research directions (memory safeguards, regimes, coalitions, Genesis spec, logic curriculum, H28 design, Cosmos track, loop gates, five pillars); H28 seed `astra.json`; recorded in `research/chatgpt_outbox.md` |
| Codex (adversarial review, independent authoring) | Codex CLI 0.172.0, configured model `gpt-6-astra` (OpenAI; likely same family as Astra) | Critiques that found real errors (RESULTS corrections); dev and sealed task families authored in read-only/isolated sandboxes; H28 conventional seed |
| Opus subagent (H28 designer) | fresh Claude subagent, spec-only sandbox | H28 seed `opus.json` (found the JSON-text `sort` quirk) |

## Per-result attribution (append as results are added)
| Result | Hypothesis from | Design | Implementation / run | Review | Independent of the designers? |
|---|---|---|---|---|---|
| L-P, S-P, LA | Frank + Astra | Claude, Astra | Claude | Codex | no (dev) |
| CF-R | Astra | Claude | Claude | Codex | no (dev) |
| BC | Codex (D7) | Claude | Claude | Codex (found censoring) | no (dev) |
| LE | Codex | Codex/Claude | Claude | Codex (near-copy, cost matching) | family by Codex |
| LF | Frank (question) | Claude | Claude | pending | BIG-bench (external data) |
| H28-v1 | Astra | Astra, Claude | Claude | — | family by isolated Codex; seeds by four designers |
| HD1 | Astra | Claude, revised by Codex critique | Claude | Codex (design) | targets: dev list modelled on Arthur–Polak |
