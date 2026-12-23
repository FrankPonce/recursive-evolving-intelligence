# Independent evaluation of EX NIHILO

This is for an **external evaluator**: a classmate, PhD student or researcher who is willing to try to prove the engine
wrong. The goal is evidence the development side (the author, Claude, Astra) could not have tuned towards: **tasks the
developers never see**, run on a **frozen** engine.

Two kinds of external evidence, both valuable:
1. **Blind evaluation** (this harness): you write private tasks and run the frozen engine and its baselines on them.
2. **Replication**: you re-run a reported experiment from `docs/REPRODUCE.md` and check the numbers in `docs/RESULTS.md`.

## Blind evaluation, step by step

1. **Get the frozen engine.** Clone the repository at the commit you were given, then run
   `python examples/external_eval.py fingerprint`. It prints the git commit and the sha256 of every engine file, and
   `engine_modified_since_commit` must be `false`. Python 3.10+, standard library only.
2. **Write tasks privately** in `tasks.json`. Do not share them, describe them, or show them to the author or to any AI
   assistant until your results are reported.
   ```json
   [{"id": "my-task-1", "root": "list",
     "cases": [{"input": [5, 3, 9], "output": 2}, {"input": [1, 1, 4, 2], "output": 3}]}]
   ```
   * `root` is `text` (inputs are strings), `list` (lists of numbers) or `records` (lists of objects). These are the
     engine's exploration roots. You can supply your own roots with `--cases CASES.json`, in the format
     `{"name": {"train": [...], "probe": [...]}}`, 3–64 distinct values each, all of one JSON kind.
   * 2–64 cases per task, computed by **your own** code (any language). Outputs are JSON values.
   * Tasks may be anything computable from the input. The engine has no literals and a fixed operator set
     (`exnihilo/cosmos.py: OPS`), so some tasks will be unreachable. That is a legitimate finding.
3. **Check and commit to your tasks before running.** Run `python examples/external_eval.py check tasks.json`. It
   reports problems without printing contents, and prints `tasks_sha256`. Record that hash somewhere timestamped before
   running: an OSF preregistration (https://osf.io), an email to yourself, or a public post. This proves the tasks did not
   change after you saw results.
4. **Run once.**
   ```
   python examples/external_eval.py run tasks.json results.json --arms none,random,random6 --seeds 10 --trials 3000 --workers 4
   ```
   If you were also given a frozen memory store (`STORE.json`, with its sha256), add the memory arms:
   `--arms none,random6,memory,sham,allmem --memory STORE.json`. The script refuses to overwrite results.json, so the
   evaluation is one-shot. Runtime: roughly 30–60 s per arm per seed at 3,000 trials on one core.
5. **Report** `results.json`. It contains engine fingerprints, `tasks_sha256`, solved counts per arm and seed, paired
   bootstrap intervals, work units and wall-clock seconds. Task ids are replaced by salted hashes (pass `--show-ids` if you
   are happy to reveal ids). Task contents are never written. Publish the tasks afterwards if you like, so others can check.

## What the arms mean
| arm | what it is |
|---|---|
| `none` | EX NIHILO portfolio search, empty library (the engine's best-evidenced mode) |
| `random` | blind search, 1–3 random operators per program |
| `random6` | strong blind control: chains of 1–6 random operators |
| `memory` | portfolio with a warm start from a lifelong-memory store (`exnihilo/memory.py`, default policy) |
| `sham` | same as memory, but each imported abstraction is replaced by a random program of the same size and kind |
| `allmem` | carries every active memory entry (up to 48) with no selection |

The question the harness answers: **on tasks nobody on the development side has seen, does EX NIHILO solve more than blind
search at the same number of trials, and does memory beat sham memory?** Equal trials are not equal compute, so look at
`mean_work` and `mean_seconds` too.

## Rules that protect the result
* Development agents never see the tasks before the results are reported. If they do, the result becomes development data.
* One run per task file. A new attempt needs new tasks.
* Report failures and nulls as they are.
