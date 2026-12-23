# AB-1 development notes (2026-12-17): the recursive loop cannot start on natural tasks

**Material.** Five families were written blind by Sonnet subagents from `D:/automata-eval/ab1/authoring/brief.txt`. The
authors wrote Python reference functions, not REI's DSL:
- F0: development, readable;
- F1-F4: sealed and unused (SHA-256 in `D:/automata-eval/ab1/sealed/*-io.json` and the validator logs).

Each family has 6 concepts and 12 level-1, 20 level-2, 20 level-3 and 10 control tasks. All passed the validator and
materialized with 0 tasks dropped.

**Finding (F0 development only).** Plain enumeration (`exnihilo.search`, A3 plus map/filter, the CA2 setup) solves:
- 0 of 12 level-1 tasks at 10 s;
- 1 of 22 level-1 and control tasks at 60 s. The one solved is `xs + reversed(xs)`.

The recursive loop has nothing to compress, so every arm scores 0.

**Why:**
1. **Search depth.** The enumerator runs at about 600 programs per second on this machine. It completes 3 levels in
   20 s, about 11,700 programs. Natural one-line concepts need depth 4-10. Examples:
   - "absolute neighbor differences" is `map(abs, delta(xs))`, depth 4 and size 5, and is not reached in 60 s;
   - "keep elements above the mean" needs a filter whose body compares with `sum/len`.
2. **Higher-order bodies.** The `h_map` and `h_filter` bodies found in 20 s are only constants (`d_k0`-`d_k9`). Bodies
   such as `abs`, `+ 5` or `* 3 + 1` sit at deeper levels.
3. **Substrate bug.** The base `sort` primitive sorts by text (`sorted(x, key=dump)`), so `[5, 33, 49]` becomes
   `[33, 49, 5]`. REI has no numeric sort. Natural tasks use numeric sort constantly. Changing `sort` would alter
   earlier results, so a fix must be a new operator.
4. **Why CA2 worked.** CA2's author wrote tasks in REI's own DSL, as 4-5-node programs, which are reachable by
   construction. AB-1's authors wrote what a programmer would write.

**Consequence.** On natural tasks, the binding limit of REI's core is not abstraction reuse but **reach**: how deep
search gets before a library exists. A recursive loop can only bootstrap from tasks it can already solve.

**Options (ranked):**
1. **Graded curriculum plus substrate fixes.**
   - Have the authors add a level 0 of 1-2-step tasks (the building blocks of their concepts), so the loop can
     bootstrap.
   - Add a numeric sort and other missing numeric operators as a new substrate.
   - Re-author the sealed families with level 0, so F1-F4 stay unseen.
2. **Search capability.** Faster enumeration (PULSAR fast paths), type-directed or deductive pruning (EVENT HORIZON's
   AB1-0 headroom diagnostic), and better lambda-body enumeration. This is the deeper fix, and engineering-heavy.
3. **Both**, with option 1 first, because it measures the recursive loop now. Option 2 is then measured as the
   increase in reach.
