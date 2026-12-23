# ASK-SPEC: what the custodian check needs

**Input:** `results/ask-spec/derive/specs.jsonl`, written on Verda and never committed.

One line per failed task: `{"id": "S0A:...", "specs": [spec, ...]}`. Each spec has:
- `kind`: `map`, `filter` or `branch`.
- `how`: `map`, `filter`, `concat-prefix`, `concat-suffix`, `zip+` or `zip-`.
- `list_pairs`: `[[u_i, w_i], ...]`, one pair per visible case. For map and filter, u_i is REI's pool value on case i
  and w_i is the case's output. For branch, u_i is the case's input and w_i is the remainder the missing branch must
  produce.
- `element_pairs` (map and filter only): `[[a, b], ...]`. For map, distinct element pairs with b = g(a). For filter,
  `[a, true]` for a kept value and `[a, false]` for a dropped one.

**Own match.** A task has an own match if one of its own concepts satisfies at least one of its specs:
- **list level:** c(u_i) == w_i for every pair in `list_pairs`; or
- **element level** (map and filter): c(a) == b for every element pair (for filter, truthiness of c(a) == b), for an
  element-valued concept.

**Placebo match.** The same test with placebo concepts: as many concepts as the task's own set, from other families,
drawn as ORACLE-2's arm P draws them.

**Return:** `matches.jsonl`, one line per failed task: `{"id": ..., "own_match": bool, "placebo_match": bool}`.
Nothing else leaves the custodian.

**Scoring** (main session): `python3 -I experiments/ASK-SPEC/score.py results/ask-spec/derive/summary.jsonl
oracle2_ids.json matches.jsonl --json results/ask-spec/score.json`.
