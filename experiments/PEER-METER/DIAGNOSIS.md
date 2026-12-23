# PEER-METER: diagnosis before any product code

Source read at a1f43ba. Evidence: `probe.txt` (metered cost by phase, local, SM-0 development tasks and synthetic
8 and 32 case tasks) and `traces.txt` (saved OBSERVATORY traces, 10 s, an older default run). Lifelong not measured.

The overrun is real and the assumed candidate price (83 us) is too low. But pricing is only one of three causes, and
an abort at the share would lose answers.

## 1. Price of a candidate
Metered per generated candidate, inside the slices:

| peer | SM tasks | 8 cases | 32 cases |
|---|---|---|---|
| macfac-v1 | 326 us | 163 us | 493 us |
| conceptgraph-v1 | 506 us | 242 us | 947 us |

Node visits per executed candidate drive it; they grow with case count and list length.

## 2. macfac-v1: a fixed guard of 20,000 candidates outside the share
- A share of 0.3 to 0.6 s converts to about 3,500 to 7,500 candidates. `cands - used - 20000` is then negative, so
  the composed, memory-guided search gets 0 candidates. All enumeration is `_plain`. Memory acts only by direct recall.
  Composition needs a share above about 1.67 s.
- All 5 dev592 final answers from macfac were recalled in the first 64 to 96 executions; the guard then ran its 20,000
  candidates (3.3 to 3.6 s spent against 0.62 s). All 5 are hidden-valid. Raising at the share discards all 5.

## 3. conceptgraph-v1: fixed work that uses the whole share before enumeration
Reference seconds per solve:

| phase | SM tasks | 8 cases | 32 cases |
|---|---|---|---|
| build the graph (operators + memories) | 0.335 | 0.337 | 0.337 |
| chain checks (up to 3,000) | 0.283 | 0.265 | 0.293 |
| fixed total | 0.618 | 0.601 | 0.630 |
| share | 0.293 | 0.520 | 0.630 |

The graph is built from a fixed battery and the memories, not from the task, and is rebuilt in every solve. With a
strict share this peer does no enumeration at all, and on small shares it does not finish the graph: the switch would
in practice nearly turn the peer off. The build cost depends on how many memories are loaded.

## 4. What the freed work can buy (OBSERVATORY traces)
| | finds | after its share | spent / allotted | s per find |
|---|---|---|---|---|
| conceptgraph dev592 | 5 | 5 | 778 / 275 s | 156 |
| macfac dev592 | 67 | 17 | 543 / 284 s | 8.1 |
| conceptgraph dev83 | 3 | 3 | see traces.txt | |
| macfac dev83 | 16 | 5 | see traces.txt | |

- No late conceptgraph find was the final answer in dev592; in dev83 two were, both hidden-wrong.
- decompose-v1, which inherits the freed work, uses only 48% of what it gets, at 103 s per find.
- 312 of 409 unsolved dev592 tasks end with allowance left over. Only 97 there and 10 in dev83 exhaust it, so about 107
  tasks can gain, by about 1.7 s each. Reaching +3 is possible but not likely.

## Proposed switch (off by default, not written)
One deadline per peer, from its cap:
1. pass `seconds=` (what remains of the share) to the slices beside `cands`; both backends already check it before
   every candidate, so they stop at the same one;
2. the graph build and the chain checks count toward the deadline and stop at the same check in both backends;
3. the guard runs on what remains of the share, not on a fixed 20,000 candidates;
4. a program already found is always returned, never discarded by a stop.

Point 3 weakens the guard for recalled programs, so wrong fits must be watched; the frozen rule already limits them.

## Different hypotheses, not part of this switch
- Reuse the graph between solves while the memories are unchanged (0.34 s per solve).
- Scale the 20,000-candidate guard to the share, so that macfac's composed search runs at 10 s.
