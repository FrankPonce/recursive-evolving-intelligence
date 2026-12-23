# rei/knowledge: shipped, versioned knowledge stores

The stores are plain UTF-8 JSON (no pickles, no code), so they are portable across machines, Python versions and future
REI ports. `textbook_v*.py` are the exception: they are Python source, run only after their sha256 matches. `MANIFEST.json` pins every file by sha256, schema and version. Loaders refuse a file that does not match
(`rei.teach.default_store`).

## teach_store_v1.json (schema `teach-store-v1`, version `teach-v1`)

P4 TEACH, Autonomous profile (self-acquired only). It is ON by default in the single-shot and lifelong profiles
(`rei.defaults.teach_ctx`), and off under REI_LEGACY_DEFAULTS=1, REI_TEACH=0, `Rei(taught=False)`, or the extra
`NO_TEACH`. Evidence: `experiments/TEACH/RESULT.md`.

| field | meaning |
|---|---|
| `entries` | 64 taught library entries `{name, body, count, size}`. `body` is a REI term (nested lists; the input is `["input"]`), list to list. `name` = `d_l` + sha256(body)[:8], the same rule REI uses for her own entries |
| `memories` | 621 verified programs `{program, cases, family, source}`. The cases are generated, never evaluation material. They are not loaded by default (TAUGHT+M was worse) |
| `provenance` | profile, sources, seed, row counts (rows, fit, hidden_valid, dream, dream_dev_match, bad_rows) |
| `counts` | items, behaviors, entries, rejected |

**Use.** A taught entry reaches a solve only through the visible-case gate (`rei.teach.gate`: outputs equal to the
targets, or one map / filter / reordering away; at most 4 per solve; the gate's executions are charged).

**New versions.** Write a new file (`teach_store_v2.json`) with a new version. Never edit a shipped file in place.

## The textbook: textbook_v1.py, textbook_v2.py, ...

**A volume is a file, its hash and a `volume` number in `MANIFEST.json`; no code changes.** `picker`: how many of its functions, from the first,
the picker looks at. `steps`: the cost of single functions as text over `n`, `xs`, `k`; a function without one gets a cautious cost, which refuses
large values. On integer lists REI uses the functions on a list of integers or one integer, with at most one more integer; on other tasks (text,
true/false, tuples, grids, several arguments) every function in its own form (`rei/textbook_kinds.py`).

| setting | effect |
|---|---|
| `REI_TEXTBOOK=0 / first / last` | off, or its place in the solve |
| `REI_TEXTBOOK_VOLUMES=1-4` | the volumes in use (default `1-4`: `rei.defaults.TEXTBOOK_VOLUMES`) |
| `REI_TEXTBOOK_PROBE=0` | on by default. Integer lists: every function is compared with the task. The first `picker` functions of the first volume keep their 6 places; the 10 closest others compete for `REI_TEXTBOOK_ADDED` places more. Without it, only the first `picker` functions of a volume |
| `REI_TEXTBOOK_ADDED=0` | (2) with 0 the 50 closest functions replace the usual ones, and all compete for the 6 places |
| `REI_TEXTBOOK_SHORTLIST=30` | how many go to the picker in that case (50) |
| `REI_TEXTBOOK_SECOND=0` | (2) the last 2 places of the offer for functions that fit after another one |
| `REI_TEXTBOOK_KINDS=0` | nothing of their own for tasks that are not integer lists |

`python -m rei.textbook` prints how many functions of each volume are used and how many are skipped for their types.

Volume 2: text, numbers, true/false, pairs. Volume 3: more of these and lists. Volume 4: counting, grids, search, graphs, recursion.

## textbook_v1.py (version `textbook-v1`)

100 ordinary list functions, written by an author who saw no task material: taught knowledge, not REI's own. `rei/textbook.py` offers a solve
at most 6 of the first 50 (and, since build 2, 2 more from all volumes), chosen from its visible cases. On by default in single shot (placement `last`), off in lifelong learning: `experiments/TEXTBOOK-DEFAULT`
(`rei.defaults.TEXTBOOK_DEFAULT`; `REI_TEXTBOOK=0 | first | last`). Byte-identical to `experiments/TEXTBOOK-1/textbook.py`.
