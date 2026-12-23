# SMALL-GUIDE: shared context for the research notes (2026-12-22)

Owner goal: a guide for REI's program search that is as good as the big neural ones (CrossBeam, LambdaBeam) and far
smaller and cheaper, from a paradigm REI has not used. Brief: D:/Repos/rei-build/briefs/small-guide.md.

## The job, without the word "neural"
At every moment of a search REI holds examples (a few input/output pairs), a pool of values already built (each value =
a program plus its outputs on the visible inputs), a set of operators and library entries, and a budget. The guide says
what to build next. It must:
1. use the examples (differ from task to task);
2. rank thousands of choices in microseconds on ONE CPU core, or cheaply rule out most of them;
3. work for a vocabulary that grows after every lesson, without retraining from zero;
4. generalize from what REI has solved to families she has not seen;
5. be trainable for a few dollars, best from her own searches.

## REI facts
- Bottom-up enumeration by level (cost), observational-equivalence dedup: a candidate whose output vector on the
  visible inputs repeats a known one is dropped. 74.9 % of generated candidates repeat a known behaviour.
- The best partial match on a failed task is 0 visible cases at the median; every failure runs out of budget.
- Values are integer lists, integers, booleans, text (strings), short; typically 3 to 10 visible examples.
- Operators: about 60 base first-order (list/number/bool/text), higher-order with element bodies (h_map, h_filter,
  e_mapi, e_scan2 ...), plus a growing library of named entries (each a unary list->list program).
- Already tried in REI (small versions; do not re-propose them as is, but say whether a candidate is "the same thing"):
  NEURO-C2 (CrossBeam-style linear pointer scorer on BUSTLE property bits; +2), NEURO-A (MLP 192-128-64 predicting
  operator presence -> op cost tiers; +5 at work budget, parked), GUIDE-1 (BUSTLE logistic property guidance; neutral),
  FAIL-0 (fragments from failed tasks; no-go), macfac (structure-mapping memory retrieval), MBX (mushroom-body sparse
  bandit), LIB-BOUND (bounded library activation by relevance/utility), TEACH (gated library store, shipped), Probe-style
  per-task adaptation was NOT tried. Background: docs/research/how-others-scale-search.md (do not repeat it).

## Rules for these notes
- Read the ACTUAL CODE where it exists: cite repository, pinned commit (git rev-parse), file and line. Papers are claims.
- External code is read only: clone with `git clone --depth 1` into D:/Repos/arena/small-guide/<name> (or read via
  WebFetch of raw files); never run, build, install or load it; no model checkpoints. No license: read, do not copy.
- Never open concept or family files, custodian folders, test sets or sealed material (D:/automata-eval/).
- Labels: [code] read in a repository (file:line @commit), [paper] the authors' claim (link), [inference] yours.
- For novelty, write "I found no prior use for program synthesis after searching X, Y, Z", never "nobody has done this".
- American spelling, no em dashes.

## For each serious candidate (fill all)
What it replaces (functions 1-5 above); mechanism in five lines; best evidence with numbers and whether the comparison
was fair (equal CPU time? same data?); cost per decision (operations or microseconds); memory; training data and cost;
how it handles a new operator or library entry; what exactly would plug into which REI file; likeliest reason it fails
here; whether REI already tried something like it.
