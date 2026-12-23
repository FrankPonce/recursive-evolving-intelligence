# The change LOOK-VALUE 2 would make in rei/ (written 2026-12-22; NOT implemented)

**New file `rei/look_value.py`**, no imports from REI, EDEN or a renderer:

    class LookCount:
        look(kind, gap) -> bool                 # would she look at this close call?
        seen(kind, gap, looked, right)          # what came of it
        to_state() / from_state(s)
    CLOSE 0.2, COST 0.14, START 0.3 (weight 2), SKIP 10, RUN 3        # the frozen constants

It is `Recheck` of `look_recheck_sim.py`, line for line in behaviour. **Stored per kind, four whole numbers:** looks that ended right,
looks, close calls skipped since the last re-check, re-checks right in a row.

**`rei/inhabit.py`:**
| where | change |
|---|---|
| `__init__` | `look_rule = 'shift'` (today, the default) or `'count'`; `look_count = LookCount()`; `look_call = None` |
| `look_value` | with `'count'`: `go = look_count.look(kind, gap)` in place of the `look_shift` formula. The other guards stay: she has touched something before, she is not already as close as a look would take her. |
| `choose` | when it picks a thing to touch after comparing two: `look_call = {kind, gap of the FIRST view, looked}`. Not set when a guard forbade the look (a skip she did not choose must not count), when the look did not bring both things back into view, or when `look_policy` is `never` / `always`. |
| `_touch` | after a real touch: `look_count.seen(**look_call, right = the sound came)`; then, or if the thing was not reached, `look_call = None` |
| `_after_look` | still records both views; updates `look_shift` only under `'shift'` |
| `to_state` / `from_state` | below |

**Saved and restored.** `to_state` adds `look_rule`, `look_call` (so a save between looking and touching loses nothing) and `look_count` as a
list `[[kind, right, looks, skipped, row], ...]`, because JSON has no tuple keys; `from_state` turns the kinds back into tuples. A
state without these keys was saved before the change: it loads as `'shift'` and behaves as it did.

**What a "kind" is.** The looks of the two things she compares, from her structured senses (shape, colour, radius, height; both in a
fixed order), plus the sort of look (closer, or round to the back). Exact match. **A thing she has never met** is a key that is not
in the table, so it starts at START: she looks at a close call, as today, and then learns about it. No knowledge passes between
kinds. The limit of this: two stones that differ by a millimetre are different kinds, and in a world where no two things are alike
she would treat everything as new and learn nothing. Lesson 6 has two exact kinds, so it is enough there. Grouping similar things
is a separate question, not simulated.

**Regression, before it is merged** (all headless, `sketch_eye.py`):
1. *Off means today.* One lesson with a fixed seed, recorded at the commit before the change: decisions, journal and `to_state` with
   `look_rule = 'shift'` equal the record, apart from the new keys. Must be recorded first, from the old code.
2. A state saved by the old code loads, continues, and gives the same next decisions as the old code.
3. `LookCount` makes the same decisions as `Recheck` in the frozen script on the same 1,000 trials.
4. Saved and restored in the middle, also between a look and the touch, it continues exactly as without the break.
5. A look forbidden by a guard, an incomplete look and an unreached stone leave the four numbers unchanged.
6. `rei/look_value.py` imports nothing but the standard library.
The existing look tests stay as they are, under `'shift'`.

**Open, known before writing any code:** she does not unlearn a kind that stops being useful (RESULT.md); "right" means the touched thing
gave the sound, so the rule is tied to a goal with a clear outcome; the default stays `'shift'` until lesson 6 has been judged.
