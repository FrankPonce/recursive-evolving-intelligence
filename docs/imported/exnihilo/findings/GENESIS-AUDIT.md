# Genesis resource and portability audit (2026-12-01)

Engineering measurement, not a research hypothesis. Script: `examples/genesis_audit.py`; full output:
`results/genesis-audit-2026-12-01/report.json` (includes every checkpoint's sizes); package: `genesis-package.zip`.

## What was measured, separately

| Component | Measured |
|---|---|
| Learned cognitive state (33 saved M4 checkpoints, 3 lineages) | 7,302 to 29,341 bytes raw JSON; 1,180 to 2,884 bytes xz-compressed |
| Runtime (exact import closure of `exnihilo.genesis`, 13 modules) | 178,654 bytes of Python source |
| Third-party imports in that closure | none (modulefinder; only the standard library) |
| Runnable package: runtime + learned checkpoint + driver + task file | 191,635 bytes raw; 64,221 bytes zipped (deflate 9) |
| 3.5-inch floppy capacity | 1,474,560 bytes: the raw package uses 13%, the zip 4.4% |
| Peak working set of the driver process | 29,507,584 bytes (28.1 MiB) |

Excluded from every size above: the Python interpreter (3.12 here) and the operating system.

## Clean run

The package was copied to a fresh temporary folder and run with `python -I -S` (isolated mode: no site-packages, no
user site, no PYTHONPATH, script directory added explicitly), with socket creation disabled inside the process, in a
single process (`workers=1`, one CPU core in use). Starting checkpoint: `results/m4v1-2026-12-01/seed8/r0.json`, a real
learned organism (35 solved problems, 8-entry library), not an empty one.

| Step | Result |
|---|---|
| Reload the transferred checkpoint | state hash `6f930dfb97e7f4e0` |
| Retention: re-solve its 35 learned problems (rebuilt from its own programs on fresh CA2-style inputs) | 35 of 35, 122 s |
| Continued learning: 12 problems a later checkpoint of the same lineage had learned | 11 newly solved (35 to 46 total), 61 s; state hash changed to `26b5fb0af0975b12` |

## Scope of the claim

Supported: the learned cognitive state of the current Genesis prototype is measured in kilobytes; the complete
native runtime plus a learned checkpoint fits on a 1.44 MB floppy disk with room to spare (excluding the Python
interpreter); it runs with no third-party packages, with networking disabled in-process, on one core, in about 28 MiB of
memory; a transferred checkpoint keeps what it learned and keeps learning.

Not claimed: capabilities comparable to language models (Genesis solves narrow list-program problems); true
air-gapped operation (the machine stayed online; sockets were blocked in-process); other operating systems; timing on
other hardware. Retention problems are re-derived from the checkpoint's own programs, so 35 of 35 shows persistence
and transfer, not generalization.
