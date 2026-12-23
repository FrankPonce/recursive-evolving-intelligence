# Level-3 diagnosis (development; J0, J1, K0, K1; these families are tuned-on)

Script: `D:/Repos/rei-build/l3/diag.py` and `diag2.py`, outside the repository. They execute the authors' reference
code there, with `python -I`. For each family: `Rei` (recursive library) runs L0-L2 as in DEV-1, and then every L3
task is checked.

**Shape of L3 tasks.** 66 of 81 are plain chains of 3-4 concepts (`c5(c6(c1(xs)))`). The rest are concatenations (9),
element-wise sums (4) and 1 other.

**Bottleneck 1: missing pieces.**
- Only 14 of 24 concepts have an exact library entry by the end of L2 (per family: 3/6, 4/6, 3/6, 4/6).
- Only 6 of 66 chains have every concept in the library.

**Bottleneck 2: compositions cannot be written down.**
- For all 6 of those chains, composing the matching library entries gives a program of 41 to 161 nodes.
- That is beyond the kernel's limits (`cosmos.MAX_NODES` = 48, `MAX_DEPTH` = 9), so it cannot even execute: 0 of 6
  fit.
- Library entries are inlined (macros and substitution). An entry that reads its input twice copies the whole earlier
  chain twice, so sizes multiply.
- This is a hard ceiling. No amount of search can reach L3 while abstractions are inlined.

**Consequence for the design (DEV-3).** Library entries must become **named operators**: invented primitives called
by name. Each call then counts as one node, and the size of a composition grows with the number of concepts, not with
their expansions. This is the DreamCoder/Stitch notion of abstraction, and it is also what makes recursion literal: an
entry built on earlier entries calls them by name.
