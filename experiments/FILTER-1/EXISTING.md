# What REI already has of "find the arguments by lookup" (read at 6a1a258)

| part | operators | how | when | what is missing |
|---|---|---|---|---|
| bidir's backward pass (`engine/exnihilo/backward.py`) | the 7 with certified witnesses: add, subtract, pair, d_cons, d_snoc, d_single, reverse | the witness computes the missing argument, one probe per pool entry; depth 3 | once, after the first 20 % of bidir's share | every other operator of its language; nothing after the pool grows |
| COMPOSE-1b (`rei/compose1.py`) | concat; zip with add, subtract, mul, max, min | complement lookup, also from partial constraints (case, position, value) | once, on its own pool | all other operators; only list targets |
| deduce (`rei/deduce.py`) | map, filter, filter-map cores behind 0 to 3 structural steps | element functions read off aligned pairs | once | needs aligned elements |
| decompose (`engine/exnihilo/decompose.py`) | map, filter, aggregates over the 400 smallest subprograms | element goals, then enumeration of bodies | after its forward search | bodies are enumerated, not looked up |
| the enumerators themselves (bidir forward and continuation, macfac, conceptgraph, decompose forward) | all (63 first-order and 17 higher-order in the peers' context) | none: every combination of the last level is run on every example and then compared | always | **everything** |

So the lookup exists for operators somebody wrote an inverse for. It does not exist for the rest, nor inside the searches of macfac and
conceptgraph, where no witness is used at all. The largest remaining piece is one lookup for **any** operator, inside every enumerator.
That is what the replay measures (`replay.py`, class `Lookup`):

- arguments are grouped by their value on one example; the operator runs once per distinct value tuple; only groups that give the target
  survive; only survivors are split by the next example;
- it uses no property of the operator, so it is exact and a new operator (a learned concept, a macro) needs no work;
- it is not an inverse: it still touches each distinct value tuple once. Where a certified witness exists, the witness is cheaper.

Relation to the sources, which I read in part (abstract, introduction and overview as far as the text could be fetched):
- Merlin (arXiv 2511.02491) prunes by a distance to the target that is designed per domain and **gives up completeness**. REI's
  partly correct programs carry almost no signal, and its operators change with learning, so I did not take the metric.
- Synthphonia (PLDI 2025) keeps requests open while enumeration goes on, with per-domain term dispatchers. The replay's step B is
  the simple form of this: new entries of a level are looked up as arguments one level deeper.
- The multi-way intersection paper (OOPSLA 2025) concerns version spaces: constrain by all examples together instead of building
  the full set of one example first. The lookup follows this in spirit: only survivors meet the next example.
- Unate filtering (TCAD 2023) was not read. Its counterpart here needs no unateness, because small values are compared directly.
No outside code was read or run.
