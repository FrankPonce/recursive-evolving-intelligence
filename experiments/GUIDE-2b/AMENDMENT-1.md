# GUIDE-2b, Amendment 1 (2026-12-22): library name, run machine, thread limits

Recorded after the first Verda smoke, before any measurement. It applies to the freeze of 5cdc4ff. It changes no bar, arm,
data, split, key or charge; `PLAN.md` stays as frozen.

## 1. The smoke stopped at the unit gate (no measurement)

- **Job:** gd1, freeze 5cdc4ff, Verda, 16 vCPU (AMD EPYC 9655), Python 3.12.3, gcc 13.3.0. It stopped after about 1
  minute, at the unit gate. No world was recorded and nothing was measured. Peak memory was 1,834 MB.
- **Cause:** the script compiled `featk.c` to `experiments/GUIDE-2b/featk.so`, next to `featk.py`. On Linux,
  `import featk` prefers an extension module named `featk.so` over `featk.py`, and fails with "dynamic module does not
  define module export function (PyInit_featk)". `test_guide2b` and `test_guide2b_kernel` failed on import; the
  SMALL-GUIDE and provenance tests passed.
- **Fix:** the library is built as `_featk_native.so` (`_featk_native.dll` on Windows), which cannot be imported as
  `featk`. This is changed in `verda_guide2b.sh` and in `featk.lib_path()`, and the name is added to `.gitignore`. The
  tests never name the file.
- **Also changed:** the `env.txt` line no longer stops the script if `lscpu` prints no "Model name" (`|| true`).

## 2. Checked on Linux before the new freeze (laptop, WSL Ubuntu, gcc 15.2, 64-bit)

The kernel had never been loaded through Python on Linux, so these checks were run first:
- **Build and symbols:** `gcc -O2 -shared -fPIC -Wall` gives no warnings in `featk.c`. `nm -D --defined-only` shows the
  single exported symbol `featk` (T), with plain C linkage.
- **64-bit equality, through a C driver:** the Linux build gave 0 mismatches against the Python reference in 215,016
  value-target pairs, covering all kinds: 7,921 int, 3,456 bool, 18,805 flat list, 980 int-and-bool list, 4,932 list
  without numbers, 2,897 other, 4,324 flagged.
- **The real loader** (`featk.load`, `featk.features` through ctypes, in a throwaway venv with numpy):
  - the library loaded as `_featk_native.so`, and `import featk` loaded `featk.py`;
  - 0 mismatches in 120,000 value-target checks, with and without relations.
- **Script and loader read again for Linux problems:**
  - The library path is absolute (`HERE`), so spawn workers find it.
  - ctypes takes int64 counts, a C int flag and void pointers to contiguous numpy arrays of the declared dtypes.
  - Models are pickled under the module name `guide2b`, and the workers can import it.
  - Every `cp` under `set -e` copies a file that exists at that point, or ends in `|| true`.

No other change was needed.

## 3. Run machine and thread limits

- **Machine:** Verda has no 32-core machine in stock, so the smoke, and the full run if none returns, runs on a 16 vCPU
  machine.
  - W is the number of physical cores (`rei.bench.physical_cpus`), as printed in the log.
  - Constants and replays both run with W processes, so every charge stays a ratio measured under the run's own load,
    and the factors do not depend on the machine's size.
- **The 2-hour limit** (a cost limit) is judged on the smoke's projection converted to 32 workers: projected minutes ×
  W / 32. Only if that is above about 2 hours do the plan's cuts apply, in their order:
  1. `new_ops` to 2 targets per world;
  2. SOFT+TASK at weight 20 only;
  3. fewer worlds.
- **Thread limits:** the main session's launch wrapper exports `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and
  `MKL_NUM_THREADS` = 1 for the smoke and the full run, so W numpy processes do not oversubscribe the cores. No frozen
  file sets them.
