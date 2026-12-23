# PROP-1B — Do acquired witnesses help Cosmos discover NEW witnesses? (design, written before any run; 2026-12-02)

Status: development pilot design. Not a preregistration. Written and committed before the runner touched the
operator set below.

## Question
PROP-1A showed that witnesses Cosmos acquired (18 certified, `results/prop1-v2-2026-12-02/witnesses.json`) make
Genesis's bidirectional engine solve more tasks. PROP-1B asks whether the same acquired witnesses also make
**discovery itself** better: when Cosmos meets an operator it has no witness for, does searching for that operator's
witness with the bidirectional engine (forward table + acquired witnesses) find more, better or cheaper witnesses than
forward enumeration alone? That is a first, narrow form of "reasoning that helps acquire reasoning".

## Mechanism (the only change against PROP-1A discovery)
A witness slot (operator f, form, argument j) is turned into a synthesis task exactly as in PROP-1A
(`prop1_witness.samples`: 10 sampled examples, inverse `x = W(y)`, decompose `arg_j = W(y)`, one-sided
`arg_j = W([y, other])`). The task is then solved by:
1. forward enumeration (accelerated FastGuided, PULSAR accelerated profile) for a fixed **candidate** budget C;
2. if forward found nothing that fits all samples: the behavior table of that same forward run, and the corrected
   generic backward engine `prop1_parity.Gen1Counted` (unchanged, imported) with witness set W_arm, for a fixed
   **operation** budget O, depth 3. Every proposal is rebuilt and kind-checked by the engine; the returned program must
   fit all samples.
The found program is then classified on the exhaustive bounded domain exactly as in PROP-1A (certified = reconstruction
holds on every point where f is defined; partial >= 50 %; rejected otherwise). Decompose pairs are classified jointly.

**Leakage rules.** The unfamiliar operators are black boxes to discovery: they are NOT installed in the DSL during
discovery (so a self-inverse operator cannot answer with itself, and no operator's inverse is a primitive), and no
witness for them exists anywhere visible to the discovery arms. They are installed only (a) to sample and classify,
through their own implementation, and (b) in the downstream deployment substrate. Evaluation answers are never shown
to discovery: downstream tasks are generated after discovery, from a separate seed.

## Arms (Astra)
All arms share ONE forward run per slot instance (same samples, same table); they differ only in the backward step.
| arm | discovery step after the shared forward run |
|---|---|
| FWD | none (original accelerated Genesis, forward only, C candidates) |
| COSMOS | Gen1Counted with Cosmos's 18 acquired certified witnesses (v2 archive) |
| HAND | Gen1Counted with PROP-0's 8 human-written witnesses (`prop1_parity.HAND_W`) |
| SHAM | Gen1Counted with matched sham witnesses (`prop1_parity.cosmos_W(..., sham=True)`: same slots, random well-typed programs of matched size) |
| FWD+ | forward only with k*C candidates, k fixed after the smoke test so that FWD+ mean CPU >= the largest backward arm's mean CPU (equivalent extra compute) |

## Operator set (fixed before running; chosen by this session; none is in the discovery catalog)
All are list/number operators implemented in Python inside the runner. Domain restrictions follow the kernel's own
convention (`d_head` raises on `[]`): an operator raises ValueError where stated. Expected witness forms are my
predictions, written down so that "found" can be compared with "expressible"; they are not given to any arm.

Tier E: easy controls (a witness of <= 3 nodes exists; forward should suffice; tests no-harm)
| op | definition | expected witnesses |
|---|---|---|
| `d_duphead(x)` | `[x0] + x`, len >= 1 | inverse `d_tail(y)` |
| `d_plus7(n)` | `n + 7` | inverse `subtract(y, d_k7)` |
| `d_wrap(n, x)` | `[n] + x + [n]` | dec0 `d_head(y)`; dec1 `d_init(d_tail(y))`; one-sided similar |

Tier M: a witness exists that one acquired witness step plus table entries can build (single reuse)
| op | definition | expected witnesses |
|---|---|---|
| `d_rotl(x)` | `x[1:] + x[:1]`, len >= 1 | inverse `d_cons(d_last(y), d_init(y))` (one d_cons decompose) |
| `d_revtail(x)` | `x[:1] + reverse(x[1:])`, len >= 1 | self-inverse, `d_cons(d_head(y), reverse(d_tail(y)))` (6 nodes) |
| `d_plus13(n)` | `n + 13` | inverse `subtract(y, add(d_k9, d_k4))` (5 nodes; one subtract one-sided step) |
| `d_ins1(x, n)` | insert n at index 1, len(x) >= 1 | dec0 `d_cons(d_head(y), d_tail(d_tail(y)))`; dec1 `d_nth(y, d_k1)`; one-sided similar, deeper |
| `d_lin(a, b)` | `a + b + 7` | one-sided either arg `y - other - 7`; decompose NOT determined (expected none) |
| `d_diff2(a, b)` | `2a - b` | one-sided arg1 `2a - y` (one subtract one-sided step); arg0 needs halving: NOT expressible; decompose NOT determined |

Tier H: needs >= 2 acquired witness steps chained (Astra: keep distinct from single reuse)
| op | definition | expected witnesses |
|---|---|---|
| `d_swapends(x)` | swap first and last, len >= 2 | self-inverse, `d_cons(d_last(y), d_snoc(d_init(d_tail(y)), d_head(y)))` (9 nodes; d_cons then d_snoc decompose) |
| `d_rotl2(x)` | `x[2:] + x[:2]`, len >= 2 | inverse `d_cons(d_last(d_init(y)), d_cons(d_last(y), d_init(d_init(y))))` (9 nodes; two d_cons decompositions) |

Slots: 7 unary (inverse) + 4 binary x 4 (decompose 0/1, one-sided 0/1) = 23. Five are expected inexpressible
(d_lin decompose x2, d_diff2 decompose x2, d_diff2 one-sided arg0): they measure false discoveries only.
Each slot is run on 3 sample seeds (69 slot instances per arm).

Not covered on purpose (kept minimal): concat- and d_mul-shaped operators (the acquired set has no concat/d_mul
witness; HAND does). No inverse in this set needs them, so HAND and COSMOS differ mainly in the acquired one-sided
variants and `d_single`.

## Single reuse vs composition
The backward engine returns a program tree; the runner tags every node produced by a witness step. Each found witness
is labelled by its derivation: `forward` (0 witness steps), `single` (1 step), `composed` (>= 2 steps). Composition is
performed by the hand-designed engine (recursion through inverse/decompose); one-sided steps do not recurse in
Gen1Counted. So "composed" means acquired witnesses chained by a fixed generic procedure, not a learned
witness-construction procedure. A learned procedure is not tested here.

## Measures
1. Discovery: per arm, slot instances with a certified / partial / rejected / no witness; for tiers E/M/H separately;
   derivation label; false discoveries on the inexpressible slots.
2. Cost: forward candidates, backward operations, CPU seconds per slot instance.
3. Downstream utility: tasks generated after discovery (separate seed) whose reference program is
   `f(P(x))` or `f(P1(x), P2(x))` for each unfamiliar f, with P random well-typed base programs (3-5 nodes), 8 visible
   + 8 hidden cases. New ops are installed in the substrate for every arm (forward can use f as a primitive). Per task:
   one forward run (C_d candidates), one table, then Gen1Counted (O_d ops) with
   - BASE: acquired PROP-1A witnesses only
   - BASE + new witnesses from discovery arm X, for X in FWD, COSMOS, HAND, SHAM, FWD+ (certified + partial; best
     sample seed per slot = the first certified, else partial)
   - ORACLE: BASE + human-written correct witnesses for the new ops (deployment ceiling; never visible to discovery).
   Valid = fits the hidden cases. Forward-solved tasks count for every arm.

## Budgets and machine
Deterministic counts (C, O, C_d, O_d fixed after the smoke test and recorded), at most 6 workers. Worker count and
machine load (CPU %) are recorded at start and end. Wall time is recorded, never decides.

## Reading rules (dev)
- "Acquired witnesses change discovery" only if COSMOS finds certified witnesses in slots where FWD and FWD+ find none,
  and SHAM does not. Report the tier and derivation of each.
- HAND vs COSMOS tells whether human witnesses help discovery more than acquired ones.
- Downstream: report BASE, each +NEW arm and ORACLE paired on the same tables. A gain is credited to discovery only
  through tasks where the new witness is used in the returned program.
- One pilot does not establish a result (lesson: dev effects shrink). If positive, write a draft confirmation protocol;
  do not run it.
