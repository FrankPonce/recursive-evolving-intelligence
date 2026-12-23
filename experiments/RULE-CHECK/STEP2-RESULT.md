# RULE-CHECK step 2: result (2026-12-22). DEAD under the frozen rule; the attack part is dropped

Run once at `6a31c6b` ([plan](STEP2-PLAN.md), [counts](results/step2.json)), on the owner's laptop: one process, 4 minutes; nothing in it depends on
speed. Development evidence: 736 TEACH programs on generated list tasks, 178 wrong and 558 right. Integrity passed.

| 5 questions, mean of 10 seeds | near | broad | attack |
|---|---|---|---|
| **wrong programs exposed (178)** | 54.2 % | **74.5 %** | **76.2 %** |
| lowest and highest seed | 51.1 to 56.7 | 70.2 to 77.5 | 73.0 to 81.5 |
| exposed by an input inside the task's domain | 39.4 % | 14.7 % | 25.0 % |
| right programs rejected needlessly (558) | 0.5 % | 6.2 % | 5.8 % |
| "right" programs shown wrong inside the domain | 1.3 % | 1.4 % | 1.6 % |

1. **Neither broad nor attack reaches 80 %: dead.**
2. **The attack gains 1.7 points over broad (10 needed): dropped.** Edits that still fit existed for only 77 of the 178 wrong programs.

**Readings (they decide nothing)**
- Inputs matter: broad exposes 20 points more than inputs close to the worked ones.
- Most of that gain comes from inputs the task never meant. About four in five of broad's exposures use one (negatives, larger values, longer
  lists). Such an error counts only if the lesson's rule is meant to hold there.
- The number of questions matters more than how they are chosen. With 20 broad questions 97.0 % are exposed and 8.2 % of the right programs
  are rejected needlessly; with 20 near ones, 71.1 % and 1.0 %. The plan listed these counts as descriptive, so they are a lead, not a pass.
- One needless rejection means the program and the reference differ on an input outside the domain, where the reference's own answer may be
  an accident of its Python (a negative first item used as a slice bound, for example).

**Limits.** Integer lists only; easier errors than floor-root's; the three wrong procedures of CURRICULUM-2b were not tested; exposing an error does not repair it.
