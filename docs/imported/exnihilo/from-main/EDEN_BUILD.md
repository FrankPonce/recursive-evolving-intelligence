# EDEN build: tracks, dependencies, ownership and the contract between them (2026-12-05)

Asked for in `research/chatgpt_outbox.md` (31). Target: tangible results by 2026-12-12. This file is the working
contract for parallel sessions; it is deliberately short. Design: `docs/EDEN_E0A.md`. Evidence: `docs/EDEN_READINESS.md`.
The organism is provisionally named **REI** (organism 001); Genesis is its cognitive architecture.

## Tracks and what each needs

| track | deliverable | needs | branch | owner |
|---|---|---|---|---|
| A instrument | rule families, world generator, interface with step counts, frozen test, control organisms, E0-a run | nothing | `explore/eden` | EDEN lead session |
| B loop | observe, act, predict, learn loop on Genesis; rule store; journal writer | A's world module (contract below) | `explore/eden-loop` from `explore/eden` | session `eden-loop` |
| C memory | archive, checkpoints, exact resume, capped working set, lineage records | A's world module | with B (same files) | session `eden-loop` |
| D planet | Godot 4 investigation: gate G3 benchmark, a small spherical region that renders a run directory, a body moved by journal events | the run-directory contract only | `explore/eden-planet` | session `eden-planet` |
| E observatory | static, read-only browser page over a run directory | the run-directory contract only | `explore/eden-observatory` | session `eden-observatory` |
| F stability | long headless sequences, the stability gate of `docs/EDEN_E0A.md` section 9 | B and C working | after B, C | not started |

Order that follows: A's world module first (hours), then B+C, D and E in parallel; E0-a's run decides gate G1
while B is being built; the first developmental reading (E0-A section 5) needs A's readings and B; F last.

## Contract 1: the Python world (track A provides; B, C, F use)

`exnihilo/eden/world.py`
- `make_world(seed) -> dict`: bounded JSON, deterministic. Holds places, panels, mechanisms and hidden rules.
- `World(data)`: the only object an organism touches.
  - `observe() -> dict`: `{'at': place_id, 'kind': 'panel'|'mechanism'|'path', 'shown': [...], 'state': [...], 'exits': [place_id, ...]}`. Only what is at the organism's place. Never a rule, a family or a verdict it has not earned.
  - `goto(place_id)`, `submit(row) -> bool`, `set(state)`, `act(action_id) -> state`. Each call is one real step; `world.steps` counts them.
  - `save(path)`, `World.load(path)`: exact.
- `exnihilo/eden/rules.py`: `truth(rule, x)` is for the world and the scorer only. Organism code must not import it.

## Contract 2: the run directory (B and C write; D and E read; nothing else is shared)

```
run/
  world.json          world as generated, without organism position
  places.json         [{id, kind, label, lat, lon}] positions on the unit sphere, for viewers
  state.json          {step, period, at, organism: {genesis_hash, rules: n, library: n}}   rewritten atomically
  journal.jsonl       one event per line, append-only
  archive.jsonl       one observed transition per line, append-only
  scores.jsonl        frozen-test results per period and per organism (counts only)
  requests.jsonl      requests from a person, fixed schema, validated as data
  checkpoints/<period>/{genesis.json, rules.json, world.json}
```
Journal line: `{"i": n, "step": n, "period": n, "event": str, "provenance": "taught"|"acquired", "ref": archive index or null, ...}`.
Events: `moved`, `observed`, `predicted`, `refuted`, `rule_proposed` (program, cases, operations), `rule_replaced`,
`panel_solved`, `panel_failed`, `library_changed` (hash before, hash after), `checkpoint`, `fork` (id, parent hash,
purpose), `intervention`, `test` (counts). A viewer shows only what these lines say.

## Rules for every track
- No edit to `exnihilo/search.py`, `cosmos.py`, `memory.py` (pinned closure). New code is additive.
- Budgets in counted operations; wall-clock time is reported and is never the budget.
- Taught mechanisms are labelled taught in the journal. No fabricated thought, intention or discovery in any view.
- Nothing is rented, deployed or published without Frank's explicit approval. No download without his approval.
- Each track commits on its own branch and does not push. Integration happens on `explore/eden`.
