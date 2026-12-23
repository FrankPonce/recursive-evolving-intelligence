# STRING-FIX: raw strings with declared types are now encoded (2026-12-22)

**The defect.** `rei.lang_str.solve` encoded raw Python strings only when a task declared no types. A task with raw
strings AND declared types reached the solver unencoded, and every string operator refused it. It invalidated
ARGCOMP-1's `A-upper` and `A-spaces` and CS-1's `C-digits` and `C-vowels`, in every arm
(`experiments/ARGCOMP-1/RESULT.md`, "A harness defect").

**The fix.** Such a task is encoded at its declared types (`rei/lang_str.py`, one condition; the raw-value change of
`e053512`, nothing else from TYPED-SYNTH). `tests/test_lang_str.py` covers it through the real `Rei.solve` path and
fails without the fix.

**What the Verda script does** (`verda_string_fix.sh`):

1. **Regression.** The single-shot default at work 10 s on dev592, dev83 and SM55, in two copies of the tree that differ
   only in `rei/lang_str.py` (`baseline/lang_str.py.txt` is main's file). Expected and required: every row identical
   (route, program, correctness, work units). These sets hold no strings, so any difference is a fault in the change.
2. **Correction run, descriptive only.** The four string tasks above, unchanged, in ARGCOMP-1's six arms. It corrects
   what those tasks measured. It does not reopen either experiment: the frozen verdicts and results stay as they are,
   and `A-upper`, `A-spaces` and `C-digits` were already examined during diagnosis, so this is not fresh evidence.
