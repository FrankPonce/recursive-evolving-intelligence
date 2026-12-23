# NATIVE-LOOKUP: the check promised in RESULT.md, in the full language (2026-12-22)

**PASS. The lookup by version stays the default.**

RESULT.md says that two gates covered reduced operator tables only and that both checks would run once more in the full language. They ran in Verda job `ptr1` (commit d8c9fcb, `counters_language.py`):

| 724 tasks, single shot, work 10 s, native3, full language | |
|---|---|
| tasks whose answer, charged units or any work counter differ between the old lookup and the debug mode of the new one | 0 |
| fast answers compared with the old lookup | 25,997,059 |
| kernels looked up again after a table change | 751,109 |
| answers on plain tables, which have no version | 0 |
| table changes without a new version | 0 |

Not covered: the lifelong profile in debug mode. Its rows and charged units were equal under gate 4 of the experiment, in the full language.

Output: `../PY-TO-RUST/results/lookup_language.md`.
