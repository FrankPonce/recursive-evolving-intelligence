# TYPES-1: more kinds of data in and out of REI (design, 2026-12-23)

**Aim:** REI takes and returns more than flat integer lists. Off by default, one switch: `REI_TYPES=1`. `REI_LEGACY_DEFAULTS=1` always wins.

**What reading the code showed:** most of the machinery exists. The types, text as lists of character codes, argument selectors and row operators
are there. Missing is a front door: something that looks at the raw values, chooses the kinds, converts them, and converts the answer back.
Today only raw text gets this, and only inside the single-shot solve.

**The main risk, and how it is avoided:** a task whose values are only integers and flat integer lists is handed on as the same object. Nothing is
installed for it, so its rows cannot differ. New operators exist only during a task that declares, or visibly contains, a new kind.

| step | what it needs | what it can break |
|---|---|---|
| **1. Front door** (existing kinds) | One converter at the start of `Rei.solve` and `Rei.learn`, so single shot and lifelong both use it: raw text, lists of texts, several arguments declared with `arity`, nested lists when declared. The answer is checked and returned in the caller's kinds. | Learned entries that use an operator later tasks lack: such programs must stay out of the library. Work budgets: conversion is not charged. |
| **2. Cheap conversions** | True/false argument: stays true/false. Position with both numbers and true/false: numbers, true = 1 (Python's own equality; this is what EvalPlus's extra inputs do). List of true/false: list of 1/0, turned back on output, with one extra operator (true/false to 1/0), only when the output needs it. Tuple: list, and an output tuple comes back as a tuple. Tuple of different kinds: fixed positions with selectors. | A wrong guess of the kind from few examples. Rule: unseen values that do not fit the chosen kinds count as failed, never as solved. |
| **3. Decimals** | A written rule first. Values are already allowed in the kernel, but compared by their exact text: `1.0` is not `1`, and `0.1 + 0.2` is not `0.3`. Search finds programs by looking results up exactly, so a tolerance cannot be used there. Proposal: round to a fixed number of digits for the lookup, and check the final answer with a declared tolerance. Overflow, infinity and "not a number" are failures. | Everything that compares values, natively and in Python. It is the only step that may touch the engine, so it comes after 1 and 2 and needs its own equivalence tests. |
| **4. Text by default** | Largely done by step 1. Text tasks already have their own operators, also natively. Left: a no-harm check on the default, and texts over the length limits. | Nothing for integer lists. TEXT-ABILITIES shows that REI then *accepts* text tasks but still misses many (5 of 44 tests, 25 of 44 controls). |

**Order:** 1, 2, 3, 4. Dictionaries, sets, `None` and lists of mixed kinds stay out, and the front door leaves them exactly as today.

**What to expect.** By first blocker, steps 1 and 2 cover at most 125 of MBPP+'s 378 tasks (true/false argument 56, tuples 35, lists of true/false 13, several
arguments 21) and 20 of HumanEval+'s 164. Text is 115 and 77 more. This is the number REI could *read*, not solve. It is an upper limit, because many of
these tasks also contain decimals or values beyond the bounds.

**Check:** one frozen comparison, switch off against on: identical rows on the integer sets, net gain on fresh tasks with the new kinds.

## Steps 1 and 2 as built (2026-12-23)

`rei/types1.py`, called first by `Rei.solve` and `Rei.learn`. Small hooks in `rei/lang_str.py`, `rei/deduce.py`, `rei/seqtypes.py` and
`rei/to_python.py`. **The engine was not changed**, so `docs/engine-changes.md` has no new row.

- **How to use it:** `REI_TYPES=1`, then pass plain Python values. Several arguments: `task['arity'] = n`, each input a list of n arguments.
  `types1.answer(rei, result, x)` runs the found program on a new input and returns the caller's kinds.
- **Added to the plan while building:** a first step in deduce (`first_step`), because several arguments could be read but hardly combined. It maps or
  filters a list with a number argument, turns a list into true/false by one test, and chooses between two values by a condition. It exists only
  during a front-door task. Front-door tasks also get the eight general sequence operators that text tasks already had.
- **Not declared, not taken:** `[[1, 2], 3]` without `arity` is solved as today. So are decimals, dictionaries, sets, `None`, lists of mixed kinds, and
  outputs that hold both tuples and lists at the same place.

**Made-up tasks** (`made_up.py`, 42 tasks, 2 reference seconds, one run per arm). I wrote them and used their misses to build `first_step`, so the numbers
show that the paths work and nothing about how often they help:

| group | tasks | right, off | right, on | wrong, on |
|---|---:|---:|---:|---:|
| several arguments | 10 | 5 | 10 | 0 |
| true/false argument or result, mixed positions | 8 | 3 | 7 | 0 |
| lists of true/false | 9 | 2 | 8 | 1 |
| tuples | 10 | 1 | 10 | 0 |
| text | 5 | 3 | 5 | 0 |

With the switch off, Python tuples and text pairs raise an error at once, so part of the difference is acceptance, not reasoning. The wrong answer
(`any_true`) had visible cases that allow a simpler rule. The miss (`longer`: is the first list longer than the second?) was not found at 2 s.

**Tested:** `tests/test_types1.py`: kinds, there and back, unseen values, solves in single shot and lifelong, nothing left behind, learning, the first step
against compiled Python, and identical programs, routes and work units on 6 integer tasks in both modes with the switch on and off.

**Not tested yet:** the 724 development tasks with the switch on (identity is argued from the code and checked on 6 tasks), the full test suite,
and wall-clock solves in parallel workers: the test for forked workers runs on Linux only, and the Windows worker pool did not start for lack of memory.

## Step 3 as built: decimals (2026-12-23)

The rule is `DECIMALS-RULE.md`. The code is `rei/decimals.py`, reached only from the front door, with its own switch: `REI_TYPES_DECIMALS=1` together with
`REI_TYPES=1`. Without it a task with a decimal is solved as before, and the check of steps 1 and 2 cannot contain decimals.

- **One comparison**, `same`, decides the visible check, the hidden check and the runner's score. Rounded texts serve only to look results up.
- **Python and native.** The enumeration uses the native fit test with the same comparison (`run.rs`) and the same lookup text (`text.rs`). The search
  from the output backward stays in Python for these tasks. `decimals.NATIVE[0] = False` runs everything in Python, as the reference.
- **`cosmos.dump` was not changed**, against my first idea: operators such as `unique` and `sort` use it, so their meaning would have changed. The rounded
  text replaces it only inside the search modules, and only during a decimal task.
- **Small deviation from the rule:** while `decompose` looks for a piece, the piece's inputs can be the rounded copies. The final check always runs the
  whole program on the true inputs.
- **Added operators, decimal tasks only:** a real division (`d_quot`) and a small arithmetic step (one or two operations on the numbers at hand).
- **No `engine/` file was changed.** `docs/engine-changes.md` has a note on the native part.

**Made-up decimal tasks** (16, `made_up.py --only dec`, 10 reference seconds): right 10 with the switch off, 15 with it on, none wrong. I tuned on them, so this
shows that the paths work and nothing about how often they help. The miss is `c * 9 / 5 + 32` (scale and offset, both constants). Results that must be
rounded need a rounding operator, which does not exist; a possible next building block.

**Tested** (`tests/test_decimals.py`): 60,000 random comparisons and lookup texts equal in Python and native; 6 decimal tasks with the same program, route
and work units in both; integer tasks unchanged, also after a decimal task in the same process.

## Can learned text entries stay in the library now? No (2026-12-23)

I asked this after the library restore was merged, with a local probe on made-up tasks.

1. A program that uses text operators never becomes an entry or a memory, even without my exclusion. Consolidation and the memory store run after the
   task, when those operators are gone, and drop it.
2. Put into the library by force, such an entry does run by its name with the restore on. But `onerei.Learner.evidence()` executes the entry's **body**, not
   its name, so an entry whose operators must be restored always fails there and is never offered. That may be why LIB-RESTORE counted 0 installs that
   needed a restore. It is not specific to text, and not changed here.
3. A forced entry changed the work units of later integer tasks (52,991,693,390 to 53,000,069,300, same program). Rows would no longer be identical.

Learning from text therefore needs entries that keep their operators and are offered only to tasks of the same kind. The exclusion stays until then.

## For taught functions of these kinds (2026-12-23)

`rei/kinds.py`: `operator(fn, ins, out)` makes a kernel operator from a Python function and its annotations, `arguments(task, ins)` gives the programs that
supply its arguments, `result_fits` compares its result with the task's answers. It is not used by any default; the textbook will call it.

A list of tuples of any length and a list of (text, number) pairs are held already, in and out. In 16 made-up tasks at 3 reference seconds (grids, integer
pairs, dictionaries as pairs), all entered the front door and 13 were solved, right on one unseen input each. Not found: transposing a grid, adding 1 to
every entry of a grid, adding 1 to every value of a dictionary. These are what taught functions should supply.
