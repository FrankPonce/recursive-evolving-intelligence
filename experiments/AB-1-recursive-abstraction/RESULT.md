# AB-1 result: REI's recursive loop compounds where it can start, but starts in only half the families

Pre-registration: `PREREG.md`, frozen at commit `1f4abd0`. The run happened once, on the sealed families G1-G4: 10 s per
task, 18 workers, 628 s in total. Result files:
- `results/ab1-sealed.json`: aggregates only;
- `results/G0-dev10.json`: the development family, with libraries and solved ids, because G0 is readable.

Label: **independent machine-authored tasks (Sonnet, same vendor as the implementer)**.

## Numbers (tasks solved, judged on the hidden cases)

| family | L0 none | L1 none / onestep / recursive | L2 none / onestep / recursive | L3 none / onestep / recursive | controls (all arms) |
|---|---|---|---|---|---|
| G1 | 8/12 | 1 / 2 / 2 | 0 / 0 / 0 | 0 / 0 / 0 | 0 |
| G2 | 8/12 | 3 / 5 / 5 | 0 / 1 / **3** | 0 / 0 / **1** | 0 |
| G3 | 9/12 | 2 / 4 / 4 | 0 / 0 / **3** | 0 / 0 / **1** | 0 |
| G4 | 7/12 | 2 / 2 / 2 | 0 / 0 / 0 | 0 / 0 / 0 | 1 |
| *G0 (development)* | *9/12* | *3 / 5 / 5* | *0 / 0 / 8* | *0 / 0 / 2* | *0* |

onestep+ equaled onestep in every family: level 0 never yields more than 4 candidates, so the size control cannot grow.

**Growth of the recursive library** (round: entries added / entries built on an earlier entry):

| family | round 0 | round 1 | round 2 |
|---|---|---|---|
| G1 | 3 / 0 | 3 / 0 | 0 |
| G2 | 3 / 0 | 6 / 3 | **6 / 6** |
| G3 | 4 / 0 | 6 / 4 | **8 / 8** |
| G4 | 3 / 0 | 2 / 0 | 0 |

## Readings (as pre-registered)

- **Primary (Q1): fails.** Recursive − onestep on levels 2 and 3 (158 tasks), against the three required conditions:
  - the difference is **+7**, below the required 8;
  - the interval is [2, 12], above zero, so this condition holds;
  - only **2 of 4** families are positive (G2 +3, G3 +4); 3 were required.
  - The result has 7 wins and **0 losses**.
- **Q2 (recursion): holds.** All 14 round-2 entries (pooled) contain an earlier entry. The requirement was at least
  half.
- **Q3 (harm): holds.**
  - Recursive − none on controls is 0, within the allowed −2.
  - Recursive − none on levels 2 and 3 is +8 (8 wins, 0 losses).
  - Onestep − none on levels 1-3 is +6 (6 wins, 0 losses), a CA2-style one-step gain.
- **Decision as written:** the primary fails, so there is no claim that REI's learning compounds on independent
  tasks. The loop needs rework before such a claim.

## What it shows (interpretation)

1. **Where the loop starts, it compounds, and recursively.**
   - In G2, G3 and G0, the recursive arm solves level-2 and level-3 tasks that neither plain search nor a one-step
     library solves. G0 adds 10, G2 4 and G3 4.
   - Every round-2 abstraction is built from earlier abstractions.
   - Across all five families it never lost a task to the other arms (17 wins, 0 losses including G0), and it never
     hurt controls.
   - This is the first measured instance of REI's learning compounding over rounds on tasks she did not author.
2. **Where the loop can't start, nothing compounds.** In G1 and G4, REI solved only 2 of 12 level-1 concepts, so the
   level-1 experience held almost nothing to abstract. Round 2 then added no entries, and level 2 stayed at 0. The
   split follows the level-1 reach exactly:
   - G2 and G3 solved 4-5 concepts at level 1, and gained;
   - G1 and G4 solved 2, and did not.
3. **The binding constraint is reach, not abstraction.**
   - Plain search solves 7-9 of 12 single steps and 1-3 of 12 concepts.
   - At level 2 or 3 it solves 0 of 157 tasks without a library, and only 8 with the recursive one.
   - The loop multiplies what search can reach. It cannot create the first rungs.
4. **Absolute capability is still low.** The best arm solves 8 of 158 level-2 and level-3 tasks (5 %) and 1 of 40
   controls.

## Consequence

- **Next is search reach** (ADR 0003's agreed order: curriculum, then search). The target is the level-1 solve rate,
  because AB-1 shows that it gates everything above it. The candidate routes:
  - faster enumeration (PULSAR fast paths);
  - type-directed or deductive pruning (EVENT HORIZON's AB1-0 headroom diagnostic);
  - lambda bodies that can use learned number → number abstractions, which the list-only library cannot yet hold;
  - solving a concept by decomposing it into level-0 steps found earlier.
- **Then repeat AB-1** on fresh sealed families (G-style brief, new authors) with the improved search. The same
  primary endpoint applies, at the same or a higher bar.
- **Still unused and sealed:** the F-series families F1-F4 (ungraded) remain available for a later test of reach on
  natural, ungraded tasks.
