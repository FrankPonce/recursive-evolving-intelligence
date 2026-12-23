# rei/knowledge: shipped, versioned knowledge stores

The stores are plain UTF-8 JSON (no pickles, no code), so they are portable across machines, Python versions and future
REI ports. `textbook_v1.py` is the exception: it is Python source, run only after its sha256 matches. `MANIFEST.json` pins every file by sha256, schema and version. Loaders refuse a file that does not match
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

## textbook_v1.py (version `textbook-v1`)

100 ordinary list functions, written by an author who saw no task material: taught knowledge, not REI's own. `rei/textbook.py` offers a solve
at most 6 of the first 50, chosen from its visible cases. On by default in single shot (placement `first`), off in lifelong learning: `experiments/TEXTBOOK-DEFAULT`
(`rei.defaults.TEXTBOOK_DEFAULT`; `REI_TEXTBOOK=0 | first | last`). Byte-identical to `experiments/TEXTBOOK-1/textbook.py`.
