# From Python to a Rust REI: roadmap (2026-12-22, corrected with the Verda profile)

Shares come from Verda job `ptr1` (`PROFILE.md`): 724 single-shot tasks at work 10 s and 222 lifelong solves. They replace the laptop figures of the first version.
**Read them as whole-function shares, good to about a quarter of their value.** The split between Rust and Python is known only as a range: Python takes 83 to 89 % of single shot and 68 to 76 % of lifelong.

**What it gives.** A faster and cheaper REI, and one that can run without Python. **No solve is added at the same work budget**, since charges stay as they are. Whether a faster REI solves more within
a wall-clock limit is not measured.

## 1. What is REI herself

| part | code lines (no blanks, comments, docstrings) | future |
|---|---|---|
| files that ran in the profile | 13,177 | |
| **functions that ran while solving or learning** | **7,266** (single shot 6,507, lifelong 3,305, learning and harness calls 960) | **Rust**, except the 809 below |
| of these: adapters between the two languages | 745 | disappear |
| of these: harness and records | 64 | Python |
| all of `rei/` and `engine/exnihilo/` | 26,298 | the rest stays Python: unadopted mechanisms, studies, vision, checkpoints, tools |
| Rust today | 6,561 plus Unicode tables | the core to build on |

So about 6,460 Python lines are to be ported. It is still a lower bound: one lifelong stream and one task set do not reach every path.

## 2. What the profile changed

1. **NEURO-C2 is 39 % of single shot, not 18 %**, and 20 % is one function, the scoring of pool values. Its arithmetic can be ported before the core.
2. **`row_pools` is 21.9 % of lifelong but only 1.4 % of single shot** (18 % in the dry run, inflated by tiny budgets).
3. **New: COMPOSE-1 and NEURO-C2 still use the Python enumerator** although the Rust one exists. The Python enumerator's runs are 23 % of single shot. A probe on 20 tasks gave equal answers and charges. That is a few lines of Python and no Rust,
   so it goes before the NEURO-C2 arithmetic.
4. Reading programs again is about 2 to 3 % of single shot. It is a foundation for later stages, not a win of its own.

## 3. Order

Stage numbers are those of the first version; the table is in the order of work. "Python" is the Python time in per cent of single shot / lifelong. Shares overlap where one stage calls another, so they do not add up.
Rust lines are estimates, 2 to 3 per Python line as in the ports so far.

| stage | Python that runs (lines) | Python ss / life | new Rust | depends on | what must match, besides rows and charged units |
|---|---|---|---|---|---|
| **1a Row pools** through the existing builder; **adopted**, `../NATIVE-ROW-POOLS`: lifelong 19.3 % less, single shot 1.4 % less | - | 1.4 / 21.9 | 0 | - | programs, levels, order |
| **1b Stage pools** (`../NATIVE-NC2`: done, 20.9 % less wall time, default after its follow-up gate; work budgets only): COMPOSE-1 and NEURO-C2 use the existing Rust enumerator | - | up to 21 / 0 | 0 | - | stage records, every charged counter |
| **3a NEURO-C2, arithmetic** (done, `../NATIVE-NC2`: 28.6 % less wall time, default): scores, softmax, sampler | `neuro_c2`, about 110 of 353 | 23 / 0 | 300 | - | Python 3.12's corrected `sum()`, `exp`, random draws, ties |
| **2 Core**, in five steps (`../NATIVE-CORE/PLAN.md`): programs and values stay in Rust, Python holds handles; library operators, literals, strict checks and the work meter in Rust; library operators inside the pool builder | `cosmos`, `strict`, `pulsar`, `work`, `search`, `typed`, operator files (1,044) | JSON 19 / 18; `cosmos`, `pulsar`, `strict`, `work` 32 / 41 | 2,300 | - | value as JSON text (it is a sort key and a digest), number bounds, error kinds, where the allowance runs out |
| **3b NEURO-C2, the rest**: pool values, features, its loop | `neuro_c2`, about 240 | 7 to 9 / 0 | 500 | 2 | behaviour keys, property bytes |
| **4 Decompose and backward search** | 395 | 11 / about 22 after 1a | 900 | 1a, 2 | order of subgoals, dictionary order, clock reads as charges |
| **5 Memory peers**: macfac, concept graph, semantic memory | 314 | 5 / 23 | 900 | 2 | float similarity and its ties, seeded samples, graph order |
| **6 Compose and body induction** (with cover, hole, state machines) | 1,337 | 18, about 5 after 1b / 0 | 3,500 | 2, 4 | candidate order, first-fit ties |
| **7 Deduce, constants, witnesses** | 1,036 | 9 / 1 | 2,200 | 2 | order of constants (built from sets), rounding of quotients |
| **8 Several hypotheses and verifier** | 595 | under 1 / 0, without its re-runs | 1,400 | 2 to 7 | probe draws, model scores (rounded to 9 digits already), group order |
| **9 Control**: schedule, profiles, routing, text and typed inputs | 1,114 | 2 / under 1 | 3,000 | all above | stage caps, time left, budget of nested solves |
| **After 9: a single-shot solve needs no Python** | | | about 15,000 in all | | |
| **10 Lifelong solving, learning, consolidation** | 269, plus parts of `solver` | not separated | 1,200 | 9 | library order, admission, digests |
| **After 10: she solves and learns without Python** | | | | | |
| **11 Storage**: lineage, checkpoints, a command and a library interface | not reached by the profile | - | 1,000 | 10 | files byte for byte, so old memories load |

**Why this order.** 1a, 1b and 3a need no redesign and cover the largest single items of both profiles. The core comes next, because every later stage gets cheaper and faster with values and programs kept in Rust. Stages 4 and 5
come before 6 and 7 for the lifelong profile. After each adopted stage the shares change; the order of 4 to 7 is checked again after the core.

**No stop rule for stages 7 to 11** (decision of the main session for the owner): the goal is a fully native REI. These stages follow the fast ones and never delay work that raises her score.

**Each stage is usable on its own:** Rust behind the same Python function, a switch back, the Python version kept.

**Mechanisms still being tested are ported after adoption only.** While they are tests, they plug in as Python stages. The core must therefore keep a way to call Python; the pure Rust build leaves it out.

## 4. What truly blocks a full port

| | verdict |
|---|---|
| numpy | **no blocker**: only `inhabit`, `perception`, `vision` and `liquid` import it, none on the solving path. Training stays Python; models are plain numbers in JSON files |
| float sums | solvable: reproduce the corrected `sum()` of 3.12 and the order of terms, then compare bit for bit |
| `exp`, `log` | same system library on the same machine; another platform (the phone) can differ in the last digit, today too |
| random draws | solvable: Python's generator (Mersenne Twister) with `random`, `randint`, `choice`, `sample` |
| dictionary order | solvable: insertion-ordered maps |
| set order | **the one to watch**: order over a Python set can depend on its history. Each place needs a check that the result is sorted or order-free. Where it is not, the Python gets a sort first, as its own change with its own gate |
| operators created while she runs | solvable: learned ones are programs, so Rust can store them as programs. Only operators written as Python code need a counterpart; the kernel has them for almost all |
| whole numbers without limit | mostly bounded (1e12) by the language; intermediate results need a check |

## 5. How the two versions are kept from drifting apart

1. **One shared test set**, stored as data and read by both: recorded calls per function with results, errors and charges; the 724 tasks; one lifelong stream; random programs.
2. **Until stage 9 passes, Python is the reference.** Any difference is a Rust fault, or both are changed in one commit.
3. **From stage 9 on** each stage hands over once it has been the default through one full scoreboard without a difference. Rust is then the reference for adopted mechanisms and its Python version is frozen, for tests only.
4. **A change of behaviour after that** is made in Rust. New ideas start as Python plug-ins and must pass their own experiment before a port.
5. The check runs before every merge that touches either side.

## 6. Gate and cost per stage

Identical rows and charged units on the 724 and one lifelong stream, unit suites in both modes, one commit, one switch. On Verda such a gate took 56 minutes for NATIVE-LOOKUP (three timing pairs). A correctness-only gate is shorter.

**Next:** a new profile, then the core (`../NATIVE-CORE/PLAN.md`).
