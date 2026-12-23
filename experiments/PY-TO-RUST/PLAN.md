# PY-TO-RUST: what is worth moving from Python to Rust (plan, written before the profile run)

**Question** (the owner, 2026-12-22): can the Python be converted to Rust already? The profile decides what, in which order, and where to stop.

**What a port can and cannot do.** Scores are set by charged work, 10 reference seconds per task. A port leaves every charge as it is, so it makes REI faster and cheaper and
**adds no solve at the same work budget**. Under a wall-clock budget the same machine would get more search done per task; what that adds in solves is a separate measurement
and is not claimed here.

## Step 1: profile in the full language (`verda_profile.sh`)

The earlier shares were measured in a reduced language (`../PROCEDURE-WALL/ERRATUM-LANGUAGE.md`). This time the production harnesses run themselves:

- **All 724 single-shot tasks**, default profile, work 10 s, native3. The task was a stratified sample; the whole set takes about three minutes, so nothing has to be sampled.
- **One lifelong stream**, S0-S3:XYZW, its first 3 sessions.
- The branch contains NATIVE-LOOKUP (adopted), so the profile shows the system as it is now.
- Beside the lifelong runs: NATIVE-LOOKUP's counters and debug mode, once in the full language (`lookup_language.md`). A difference there fails the job.
- The report also lists the source lines REI uses while solving and while learning, for the sizes in `ROADMAP.md`.
- Each run twice, plain and with the profiler. The rows must be identical, charged units included.

| instrument | gives |
|---|---|
| sampler, about every 1 to 2 ms (`hook/sitecustomize.py`) | own time per function, line, stage and caller; Rust as its own entry, apart from the Python line that called it |
| wrapper around every Rust entry point | calls and seconds; a second opinion on the sampler |
| replay of sampled `execute_one` calls (`crossing.py`) | the border: the empty call, reading the program, values in and out, exceptions |

JSON is not a border cost: Python and Rust exchange Python objects. JSON is how Python compares values (`cosmos.dump`), and it is listed under its callers.

**Guard.** The profiler checks at the start of every solve that the full language is active; one solve without it fails the report. `rei.bench.require_language()` does the same
for any other script, and `tests/test_bench.py` rejects new experiment scripts that time or meter a Rei and never name the language.

## Step 2: ranked list

Per candidate: share of the wall time, ceiling (total time if the item cost nothing), size of the change, exactness risk (float sums, random draws, hash order). A cheaper change in Python counts too.

## Step 3: ports, one per commit, in that order

Gates for each: identical rows and identical charged units on the 724 and on a lifelong stream, unit suites, a switch back to Python. The Python path stays the reference.
**Stop when the next item's ceiling is under 5 % of the wall time.** Code that costs little time stays in Python, where experiments are quick to change.

## Known limits

- The profiler slows the run; the report states by how much. Wrapper time counts as Rust time for very short calls.
- Python runs a waiting thread only between instructions, so a sample can land just after the work it measures. The report compares the sampler with two clocks
  (solves within 5 %, Rust calls within 25 %) and fails if they disagree more. In the dry run the sampler gave Rust calls about 15 % more time than the clock did, so read Rust shares as slightly high.
- Dry run on the laptop, 8 tasks at work 3 s and 76 lifelong solves at work 0.2 s: all checks pass. Its shares are not results.

## Second profile (added 2026-12-22, before it runs)

The same script on main once NATIVE-NC2's step 1b is settled. Changes since job `ptr1`:

- Time in Rust calls counts each second once, also when Rust calls Python and that Python calls Rust again. The 25 % tolerance is unchanged.
- A third arm: ONE REI's lifelong loop (`../ONE-REI-2/run.py`, arm ONE), plain and profiled, same stream and sessions as today's lifelong arm. The profiled rows must equal the plain ones, charged units and work outside solves included.
- Time outside solves is listed by part.
- NATIVE-LOOKUP's counter runs are gone; that check is done.
- 4 sessions instead of 3 in both lifelong arms, to include one returning family. For a comparison with `ptr1`, use shares, not seconds.
- ONE REI's work before each solve, by session: running the learned entries and ranking them, extrapolated to larger libraries.
- Expected length 40 to 60 minutes instead of 21: ONE REI's first four sessions took 1,386 s without a profiler in its own run.
