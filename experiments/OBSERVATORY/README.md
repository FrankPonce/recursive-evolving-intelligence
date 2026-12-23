# OBSERVATORY-1: inspecting REI's actual reasoning (P0 events, P2 neural inspection, P3 counterfactual replay)

Branch `claude/observatory` (from main 44658fa). Everything is opt-in. Recording is OFF by default, and with it OFF no
function is wrapped.

## P0: event interface (`rei/observe.py`)
- Use `with observe.recording('SUMMARY' | 'DETAILED' | 'DEEP', path=None): ...`. Events land in `observe.EVENTS` and,
  given a path, in a JSONL file.
- In bench_mode, `REI_OBSERVE=DETAILED` writes `trace-w<worker>.jsonl` next to the rows. Every episode carries the task
  id in `provenance.tag`.

**Schema `rei-observe-v1`**, one object per line, with these fields:

| field | meaning |
|---|---|
| schema | `rei-observe-v1` |
| episode | one outermost Rei.solve |
| event | id, unique in the recording |
| order | logical order within the episode |
| kind | the event kind (list below) |
| parent | the enclosing TASK_RECEIVED or open STRATEGY_STARTED |
| deps | ids of the events this one depends on |
| mechanism | module or stage |
| source | route, peer or MH2 source |
| inputs, outputs | what went in and what came out |
| rule | the decision rule applied |
| work_units | meter units since the episode began; read with `Meter.units()`, never charged |
| wall_s | real seconds since the episode began |
| provenance | schema, feature version, model version, tag |

**Kinds** (minimum level in brackets): TASK_RECEIVED [S], STRATEGY_STARTED / STRATEGY_FINISHED [S],
CANDIDATE_SELECTED [S], SOLUTION_VERIFIED [S], KNOWLEDGE_ACQUIRED / REUSED / ARCHIVED [S], PREDICTION_FAILED [S],
MODEL_REVISED [S], EPISODE_TRUNCATED [S], MEMORY_RETRIEVED / MEMORY_ACTIVATED [D], HYPOTHESIS_CREATED / REJECTED /
GROUPED [D], PROBE_GENERATED [D], HYPOTHESES_DISAGREE [D], NEURAL_INFERENCE [D].
- DEEP adds the probe-level detail: case content, group behaviors (truncated), and verifier layer activations.
- PREDICTION_FAILED and MODEL_REVISED are defined but have no emitter yet. TEACH, study and NEURO-C2 are the natural
  emitters.

**Observation points.** Existing records and functions are extended, not duplicated:
- the scheduler's stage caps (`note_cap`, folded into the stage's STRATEGY_STARTED; a skipped stage gets a
  STRATEGY_FINISHED);
- deduce, bidir, CONST-1, COMPOSE-1b, the specialists (`run_post`), and every REI-best peer (`reasoning.run`, with
  memory retrieval from its info);
- MH2's `collect_mh2` / `group_mh2` / `select_mh2` (candidates, groups, probes, disagreement, the cap's rejections,
  selection);
- the verifier's CAPTURE hook (NEURAL_INFERENCE);
- `Rei.learn` / `consolidate` (knowledge acquired, reused, archived).

Nothing per native candidate is logged. Enumerators are summarized by their own counters (generated, levels), and
each episode's buffer is bounded (MAX_EVENTS 4,000; the overflow is counted).

**Files and forks:**
- *File mode:* `recording(level, path)` TRUNCATES the file when it opens, so the file equals the recording's EVENTS.
  `append=True` adds to an existing file instead; bench_mode uses it, matching its appended rows, and tags episodes.
- *Forked children:* rei/portfolio.py runs members as `os.fork()` children on multi-core machines. A child inherits the
  file object's unflushed buffer, and re-writes the parent's pending lines when it flushes or exits. Verda smoke run 1
  shows this: 247 file lines for 119 events.
  - The recorder therefore flushes before every fork (`os.register_at_fork(before=...)`).
  - A child stops recording; its events stay in the child.
  - The parent records the portfolio as one STRATEGY (executor, winner). `REI_PORTFOLIO=seq` traces every member.
  - Tested by `TestFiles` (two consecutive recordings, append, a forked child that flushes). On the old recorder the
    fork test gives 4 lines for 2 events.

**Hard requirements, as tested:**
- *No effect on decisions:* `tests/test_observe.py` runs the single-shot default profile at work budgets with tracing
  OFF and then DEEP. Programs, routes, units, every budget counter and the solve records are identical.
- *Same result at every level:* `experiments/OBSERVATORY/identity.py` does the same on generated tasks with an OFF vs
  OFF control (numbers below).
  - The control exposed that recorded-only cache statistics (memo hits, cache builds) differ between the first and
    second pass in one process. That is by design in rei/work.py (never budgeted), so the check compares decisions and
    budget counters and reports full equality separately.
- *Visible material only:* a recording refuses a task that reaches Rei.solve with any key other than cases, types or
  packing. The recorder records only what REI computed itself. Harness-side hidden checks (bench `hidden_kernel`,
  `mh_oracle`) run outside episodes and emit nothing.

## P2: neural inspection (`rei/verifier.py` `explain`)
- **Per hypothesis, the verifier's computation:** `explain(model, x)` returns the raw features, the normalized values,
  each layer's pre-activations and activations (45 -> 32 -> 16 -> 1), the logit and p. With no ablation it equals
  `predict()`.
- **What NEURAL_INFERENCE records:** named features (DETAILED), the full explanation (DEEP), the margin
  p(best) - p(incumbent), the model margin, and the feature and model versions.
- **Offline ablations** (`experiments/OBSERVATORY/verifier_ablation.py TRACE...`): for each input feature (set to its
  training mean) and each hidden unit (zeroed), the number of recorded decisions that change and the mean |delta p|.
  Counts only, with no hidden test. It first checks that the recorded scores are reproduced. Dev episodes come from a
  bench run with `REI_OBSERVE=DETAILED`.

## P3: counterfactual replay (`rei/counterfactual.py`)
`replay(task, variants)` re-solves one task (visible cases only) on fresh experimental forks. A persistent Rei is
refused, so the living lineage is never touched.
- **Variants:** another allowance; profile extras (NO_SPECIALIST, NO_MH2V, MH2); suppressed semantic memories (archived
  on the fork only); an alternative knowledge snapshot; modified attributes (activation, retention, ...).
- **Report:** program, route, units, strategies, MH2 selection, and differences from the baseline.

## MH2V.1 audit (`experiments/OBSERVATORY/mh2v1_audit.py`)
MH2 passes the incumbent plus one representative per other behavior group to `verifier.select()`. The verifier then
regroups only those representatives, on its own probes. So:
- `agree`, the distinct routes in the verifier-side group, falls to 1 for almost every hypothesis;
- `group_share` becomes 1/n;
- `n_groups_frac` and `in_largest_group` describe the representatives, not MH2's candidate set.

**Finding (generated tasks, DEEP trace):** every hypothesis lost support. For example, an incumbent group backed by 6
MH2 sources reached the verifier with `agree` = 0.25, which is 1 source, the same as a single-source alternative.
- Local DEEP trace: 6 episodes, 9 handed-off hypotheses, all multi-source in MH2. Support was lost for 9 of 9. Only 2
  were still multi-source after regrouping, by accidental collision of representatives on the verifier's probes. In 2
  of 6 episodes MH2's support differed between hypotheses while the verifier saw equal agreement.
- The Verda run repeats this on dev traces, counts only.

**Information is lost**, so MH2V.1 (passing MH2's group support into the verifier's
agreement features) is confirmed for const-compose.

## Measured locally (laptop, Python backend, generated tasks, work 2 s)
**Identity** (`identity.py`, 16 tasks per level):

| level | rows identical (decisions and budget) | identical including recorded-only counters | OFF/OFF control | events |
|---|---|---|---|---|
| SUMMARY | 16 / 16 | 16 / 16 | 16 / 16 | 223 |
| DETAILED | 16 / 16 | 16 / 16 | 16 / 16 | 359 |
| DEEP | 16 / 16 | 16 / 16 | 16 / 16 | 359 |

**Wall overhead:** not measurable on the busy laptop. The OFF baseline itself ranged from 15 to 33 s across passes
(+155 %, +3 %, -38 %). The recorder's own costs, measured directly:

| item | cost |
|---|---|
| emit() | 1.5 us per event |
| verifier explain() (DEEP, per hypothesis) | 176 us |
| predict() | 96 us |
| median DEEP episode | 32 events, about 19 KB of JSON |

That is well under 1 ms of recorder work per episode at SUMMARY and DETAILED, plus about 0.2 ms per handed-off
hypothesis at DEEP, against solves of 1 to 10 s. `verda_observatory.sh` measures the real wall overhead on dev83 as
the median of 3 interleaved repetitions per level (the owner's wall rule). It checks row identity across all levels,
and it records DETAILED dev traces for the ablations and the MH2V.1 counts.
