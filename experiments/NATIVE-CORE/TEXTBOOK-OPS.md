# Textbook operators in Rust: how to charge them identically (a note, nothing is built)

**Build only if TEXTBOOK-2 confirms PICK6.** The operators (`d_tb_<name>`, `experiments/TEXTBOOK-1/offer.py` on `claude/textbook-1`) run in Python. In TEXTBOOK-1 PICK6 took over twice BASE's wall time.

## What must stay the same

Per call, in this order (`offer.apply`), all as `visits_logical`:

1. **Wrong input** (not a plain list of plain ints, a bool counts as wrong; or a parameter that is no plain int): charge 1, operator error.
2. **Steps** from the input alone: `n + 1`; `n² + 1` for the 18 functions in `QUADRATIC`; `n + Σ isqrt(|x|)` for the two in `ROOTS`; own formulas for `window_sums`, `repeat_each` and `extend_by_last_two`. More than 100,000: charge 1, operator error.
3. **Before the work:** charge `ceil(steps / 8)`.
4. Run the function. Any failure is an operator error; the charge of 3 stays.
5. Result not plain ints up to 10¹² in size: operator error, nothing more charged.
6. **After the work:** charge `ceil(values / 8)`, where a number counts as one value.

The evaluator's own visit of the operator's node comes on top, as for every operator.

## Where the charge must land

| caller | today | in Rust |
|---|---|---|
| enumerator, batch | counters are written to Python and read back around each operator call; the allowance is checked only after the candidate | add to the mirror directly, no check inside the operator |
| `execute`, `fits`, `first_fit` | each charge checks the allowance at once, **inside** the operator, before the program's own visits are charged | charge and check at the same two points, so an allowance ends at the same place with the same counters |
| no work meter (real time) | nothing is charged | nothing |

**An error keeps its charges.** A failing program's own visits are 0 in the enumerator, but what its operators charged stays. So the operator's charge must not go through the kernel's fuel counter: it needs its own path to the meter.

## Design

- One Rust function per textbook function, plus one shared wrapper with the six steps above. The `_k<k>` variants are the same function with a fixed parameter.
- **Numbers:** `i64` with checked arithmetic. On any overflow, or an input outside `i64`, the call goes to Python **before anything is charged**. So Rust computes first and charges after, in the same order and amounts; the allowance check still sits at the two points. Step counts are computed in 128 bits.
- **Python's rules by hand:** floor division and modulo for negative numbers, stable sorts, order of first appearance, and which inputs are errors.
- **Identity:** the kernel takes the Rust version only for the very function objects made by `offer.spec`, as it does for the base operators. `spec` keeps them in `_SPECS`, so they are stable within a process. Everything else keeps running in Python.
- **`textbook.py` stays unedited** and remains the reference. Switch: `REI_TEXTBOOK` = `native`, `python`, `check`.
- `picker`: runs before the solve in Python and has its own charge at the start of the solve. Leave it until a profile says it matters.

## How to test it

1. **Every function against `textbook.py`:** at least 100,000 made-up inputs each (empty, one element, negative, repeated, near 10¹² and near `i64`, bools, nested lists, parameters below 0 and above the length). Compared: value, error, both charges.
2. **Every allowance end:** for short programs, limits at every unit boundary around the two charges; same stop, same counters.
3. **Check mode** over the TEXTBOOK-1 task files in PICK6, then rows of PICK6 equal in every field, then Gate 0. No task is looked at for this; only equal or not equal is reported.
4. Wall time with three runs per arm.

## Do first

**Profile PICK6 for one short run.** The extra time has three possible sources, and only the first is what this note removes: the Python functions with the counter hand-over around each call; larger pools, because more operators give more programs that differ; and new kernels, because the operator table changes with each task. If the first is below a third of the extra time, the operators are not the next piece to move.

**Size, my estimate:** about 700 lines of Rust for all 100 functions, or fewer if only those of the picker's shelf are moved. It adds no solves at the same work budget.
