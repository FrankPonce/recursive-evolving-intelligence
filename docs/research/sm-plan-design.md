# SM planning track: planning over learned transition programs (design and first development result)

2026-12-20. This follows Astra's development directive (owner-approved, 90 % build): move past isolated rule induction
toward planning, in this order:
1. learn observable transition functions;
2. predict states after action sequences;
3. infer missing intermediate states;
4. build a state-transition graph where feasible;
5. find action sequences reaching a target by bounded BFS over the learned transition program, with work charged;
6. verify plans by forward execution.

The directive also says: no standalone puzzle solver; everything stays tied to persistent acquisition; use the shared
type interface and the shared search. Label: development. Nothing here is preregistered or adopted.

## 1. What exists for steps 1-6

| step | mechanism | where | status |
|---|---|---|---|
| 1 learn observable transitions | `scan_state` / `scan_prev` hypotheses → LANG-2b `synthesize` | `rei/induce_sm.py` (SM1) | Stage A passed (M1, learn +4) |
| 2 predict states after action sequences | `latent_final` (P) | SM2 | Stage A passed (M2, predict +4) |
| 3 infer missing intermediate states | exact table completion (`latent_final`, `latent_obs`) | SM2 | Stage A passed (part of M2) |
| 4 transition graph | `sm_plan.transition_graph(body, n_actions, starts)`: executes the learned body (charged) and returns the reachable graph, or None beyond the bounds | `rei/sm_plan.py` | new |
| 5 plan | `e_bfs(body, [start, target, n])`: bounded BFS over the learned program as an ordinary operator; `plan_on_graph` for checking | `rei/sm_plan.py` | new |
| 6 verify | `sm_plan.verify_plan`: forward execution of the learned body along each plan (charged); deduce then verifies the whole program on the visible cases | `rei/sm_plan.py` | new |

**How planning stays tied to acquisition.**
- The planning hypothesis (`SMInducer` level SM3) reads only programs REI has acquired: `Rei.solutions` and its
  library, which persist in her state and checkpoints (`induce_sm.bind_rei(rei)`). It extracts transition bodies from
  them:
  - every `e_scan2(pair(body, 0), ...)` whose body reads only the state (`d_head`) and the action (`d_last`);
  - two exact translations of running-state programs REI commonly finds: `d_scan(x)` = the scan with `s + x`, and
    `h_map(d_mod(x, k), d_scan(x))` = the scan with `(s + x) mod k`. They are exact because
    (a + b) mod k = ((a mod k) + b) mod k.
- A scan body sees `[s0, s1, x]`. `e_bfs` calls its body on `[s, a]`. So `d_head` and `d_last` mean "state" and "action"
  in both places, and **a learned transition body is reused verbatim as the planner's model.**
- For a planning task ([start, target] → action list), each acquired body (most recent first, at most 16) and each action
  count is checked in three steps: graph (step 4), canonical plans for every visible case (step 5), forward execution
  of every visible plan (step 6). Survivors are emitted as `e_bfs(body, d_snoc(input, n))`. A solved plan program is an
  ordinary program that `learn` and consolidation can keep.
- With nothing acquired, the hypothesis yields nothing. There is no fallback planner.

**Charging.**
- Graph construction runs the body through `rei.deduce.execute`, which work mode patches, so executions and visits are
  charged.
- The plan check charges `generated` per (body, action count) and `visits_logical` per graph edge × case; a consistent
  body charges `executed`.
- `e_bfs` body calls inside a program run through the kernel evaluator (visits, fuel).

**Shared types.** States, actions and traces are flat integer lists. `sm_plan._as_state` and `_as_action` are the
single adapter point for LANG-STR's `rei/seqtypes.py` when it lands. There is no separate type system.

**The language addition.** `e_bfs` is an `installed()` layer (like language v2), Python only. The native kernel falls
back to Python on unknown operators. In planning arms it is part of the language, so REI's enumerators can also see it.
Adopting it into REI's default language is a separate, preregistered decision with native parity.

## 2. First development result: learn, then plan (`experiments/SM-1/plan_screen.py`)

**Material:** 13 strongly connected machines with at least 4 states, from dev v2 and the Stage B stream families (modk
×4, reset ×2, satreset ×2, track ×4, random 4×2). Each has a T task and a C2 task: 8 visible plans; hidden 12, or 4
for 4-state machines; 108 hidden plans in total.

**Protocol:** v7, 10 reference seconds per solve, Python backend, every job from the same fixed REI state:
- **own:** REI solves T with learning on, then the C2 exam;
- **oracle:** the reference T program is learned instead, an upper bound that separates model learning from planning;
- **none:** C2 with nothing learned.

| arm / mode | T acquired | C2 hidden-valid (exact canonical plan) | hidden plans valid under the true machine |
|---|---|---|---|
| B1 (new default), own | 4 | 0 | 0 / 108 |
| B1, oracle | 12 | 0 | 0 / 108 |
| B1, none | 0 | 0 | 0 / 108 |
| **PL** (B1 + SM3, I1 off, `e_bfs`), own | 4 | **4** | 32 / 108 |
| **PL, oracle** | 12 | **11** | **102 / 108** |
| PL, none | 0 | 0 | 0 / 108 |

Readings:
1. **Planning works whenever the model has been learned.** With REI's own acquisition, all 4 machines whose T it
   learned are planned exactly. In every case the model was a prefix-sum program, exactly translated. With a correct
   model, 11 of 13 are planned exactly. Every emitted plan reaches its target, and optimality holds by construction.
2. **The bottleneck is learning the model, not planning.** REI learns T only for the mod-k counters here. Reset,
   saturating and track machines need conditional bodies, which I1's grammar cannot build (SM-0 and Stage A found the
   same).
3. **Nothing plans without acquisition** (none: 0), and the new default alone plans nothing even with a correct model
   (B1 oracle: 0). The capability comes from the planning hypothesis over acquired programs.
4. **The two oracle misses are known limits:**
   - random4x2: no reference program within the caps (a representation limit);
   - track7: 2 of 12 hidden plans exceed the kernel's fuel, because BFS calls the 17-node body once per explored
     (state, action). This is SM-0's fuel finding again, now limiting plan length.

## 3. Next, in the directive's order

1. **Model learning for conditional machines** (the bottleneck): a conditional in the body grammar plus compact
   literals (CONST-1 A), or the table literal from table completion. This is the representation arm SM-0 recommended,
   and it would lift both T (step 1) and planning (step 5) for reset, saturating, track and lock machines.
2. **Fuel for planning:** literals shrink body cost per call. A per-call fuel scope for `e_bfs` bodies is the
   alternative, but it is a kernel-semantics question, so it is flagged and not done.
3. **Integration with Stage B:** add C2 exams on learned machines to the stream material (a planning variant of the
   streams), so planning is measured inside trajectories with persistent acquisition.
4. **Shared types:** switch the adapter to `rei/seqtypes.py` when LANG-STR delivers it.
