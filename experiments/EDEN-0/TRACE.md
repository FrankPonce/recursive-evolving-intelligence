# EDEN-0 decision trace (OBSERVATORY-1 x COGNITION-1)

Open `results/trace/viewer.html` in a browser. It is one replayable episode of the existing demo: E2, family 1,
exploring layout 1, then transfer to layout 2.

**How it reads:**
1. Each step first shows the grid and REI's decision: every candidate action with its disagreement and novelty, the
   reason, and the tie-break.
2. "What did she expect?" reveals the model's prediction and, where her hypotheses disagree, each value with how many
   programs predict it.
3. "Advance" reveals what happened:
   - which component predictions failed, with the hypothesis ids;
   - which hypotheses were eliminated or synthesized, with their executable programs;
   - whether a component had to be resynthesized;
   - and, for a revision, the selector's next choice and the plan from the same post-observation state under the old
     and the revised model.

## How it works
- `rei/eden_trace.py` hooks rei/worldmodel.py's functions while a recording is open. It records only what those calls
  computed. rei/worldmodel.py and experiments/EDEN-0/demo.py are unchanged.
- **Events** (schema `rei-observe-v1`):
  - CANDIDATE_SELECTED: the decision;
  - HYPOTHESES_DISAGREE: the competing predictions;
  - KNOWLEDGE_ACQUIRED: the step summary, with the expected and observed outcome;
  - PREDICTION_FAILED: component-level contradictions;
  - HYPOTHESIS_REJECTED / CREATED;
  - MODEL_REVISED, with its impact;
  - STRATEGY_STARTED / FINISHED: plans;
  - KNOWLEDGE_REUSED: a plan in the transfer layout.
- PREDICTION_FAILED and MODEL_REVISED, the two kinds the Observatory had no emitter for, now have one.
- **The revision impact** runs on the pristine (uncharged) kernel execute. It swaps hypothesis lists and the cell cache
  and then restores them, so nothing is charged and nothing in the model changes.
- `experiments/EDEN-0/trace_demo.py OUT --verify` runs the demo with and without recording, compares the two, and
  writes the trace, the viewer and a report. `tests/test_eden_trace.py` is the gate.

## Rules for the rendered sentences
- Sentences are rendered from recorded fields only.
- "I chose action a because its score ... is the highest" appears only when the selector's own scores single out the
  action. Ties say "tie at score s; I took the smallest id".
- When navigation chose the action, the sentence says so.
- "Novelty decided it" appears only when the chosen action's disagreement was 0 and its novelty positive.
- Agreement is shown as program counts. There is no confidence percentage anywhere.
- When the model had no grounded full prediction, because the action's effect had never been observed, the viewer says
  so, and it still shows which component hypotheses the observation contradicted.

## Verified (laptop, Python backend)
**Identity:** recording on vs off gives the same action sequence, learned programs, competitor counts and charged work
units (`results/trace/report.json`, and the unit test with a 16-step budget).

**Size and overhead:**

| level | events | trace size | wall | overhead |
|---|---|---|---|---|
| OFF | 0 | 0 | 7.06 s | 0 |
| SUMMARY | 117 | 83 KB | about 9.4 s | about 30 % |
| DETAILED | 147 | 147 KB | 9.15 s | +29.6 % |

- The viewer is 48 KB.
- The overhead is mostly the uncharged old-vs-revised comparisons, including two plan searches per revision. They are
  wall time only, never work. `tracing(compare=False)` skips them.
- The laptop was shared with other sessions, so the overhead figures are indicative.

**Linux (WSL):** tests.test_eden_trace and tests.test_observe, 13 OK.

## What the episode shows (DETAILED)
- 45 steps: 41 exploration decisions (20 by score, 20 by navigation, 1 with nothing informative left), then plans.
- 13 contradicted predictions, 13 eliminations, 14 synthesis events and 12 revisions.
- Revision impact, 12 revisions:
  - 10 kept the same next action under the old and revised model;
  - 2 changed it (old model action 2, revised model action 0);
  - all 12 kept the same plan.
  Both outcomes are shown step by step in the viewer.
