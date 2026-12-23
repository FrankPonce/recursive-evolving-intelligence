# CAPABILITY-0 operator matrix (machine-generated)

Stages: language (39 ops, strict=None), deduce (66 ops, strict=None), bidir (66 ops, strict=None), store (66 ops, strict=None), recall (66 ops, strict=None), consolidate (66 ops, strict=None), RB:macfac-v1 (76 ops, strict=strict-v1), RB:conceptgraph-v1 (76 ops, strict=strict-v1), RB:decompose-v1 (76 ops, strict=strict-v1), RB:decompose-v2 (76 ops, strict=strict-v1), RB:decompose-v2-nd (76 ops, strict=strict-v1)

## Availability (I = installed) and execution of each operator's witness

| operator | kind | language | deduce | bidir | store | recall | consolidate | RB:macfac-v1 | RB:conceptgraph-v1 | RB:decompose-v1 | RB:decompose-v2 | RB:decompose-v2-nd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `abs` | f | I | I | I | I | I | I | I | I | I | I | I |
| `add` | f | I | I | I | I | I | I | I | I | I | I | I |
| `adjacent` | f | I | I | I | I | I | I | I | I | I | I | I |
| `chars` | f | I | I | I | I | I | I | I | I | I | I | I |
| `columns` | f | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) |
| `concat` | f | I | I | I | I | I | I | I | I | I | I | I |
| `d_cons` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_div` | f | - | - | - | - | - | - | I | I | I | I | I |
| `d_drop` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_even` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_every2` | f | I | I | I | I | I | I | I | I | I | I | I |
| `d_fdiv` | f | I | I | I | I | I | I | I | I | I | I | I |
| `d_floor` | f | - | - | - | - | - | - | I | I | I | I | I |
| `d_gt` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_head` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_ifl` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_ifn` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_init` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k0` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k1` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k2` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k3` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k4` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k5` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k6` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k7` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k8` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_k9` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_last` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_nsort` | f | I | I | I | I | I | I | I | I | I | I | I |
| `d_nth` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_product` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_scan` | f | I | I | I | I | I | I | I | I | I | I | I |
| `d_single` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_snoc` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_tail` | f | - | I | I | I | I | I | I | I | I | I | I |
| `d_take` | f | - | I | I | I | I | I | I | I | I | I | I |
| `delta` | f | I | I | I | I | I | I | I | I | I | I | I |
| `e_filter` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_filteri` | h | I | I | I | I | I | I | I | I | I | I | I |
| `e_filterw` | h | I | I | I | I | I | I | I | I | I | I | I |
| `e_fix` | h | I | I | I | I | I | I | I | I | I | I | I |
| `e_fold0` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_fold2` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_fold2h` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_map` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_mapi` | h | I | I | I | I | I | I | I | I | I | I | I |
| `e_mapn` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_mapw` | h | I | I | I | I | I | I | I | I | I | I | I |
| `e_reduce` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_scan0` | h | - | - | - | - | - | - | I | I | I | I | I |
| `e_scan2` | h | I | I | I | I | I | I | I | I | I | I | I |
| `e_scan2h` | h | I | I | I | I | I | I | I | I | I | I | I |
| `equal` | f | I | I | I | I | I | I | I | I | I | I | I |
| `flatten` | f | I | I | I | I | I | I | I | I | I | I | I |
| `graph` | f | I | I | I | I | I | I | I | I | I | I | I |
| `h_filter` | h | - | I | I | I | I | I | I | I | I | I | I |
| `h_map` | h | - | I | I | I | I | I | I | I | I | I | I |
| `histogram` | f | I | I | I | I | I | I | I | I | I | I | I |
| `intersect` | f | I | I | I | I | I | I | I | I | I | I | I |
| `items` | f | I | I | I | I | I | I | I | I | I | I | I |
| `keys` | f | I | I | I | I | I | I | I | I | I | I | I |
| `length` | f | I | I | I | I | I | I | I | I | I | I | I |
| `lines` | f | I | I | I | I | I | I | I | I | I | I | I |
| `lower` | f | I | I | I | I | I | I | I | I | I | I | I |
| `pair` | f | I | I | I | I | I | I | I | I | I | I | I |
| `render` | f | I | I | I | I | I | I | I | I | I | I | I |
| `reverse` | f | I | I | I | I | I | I | I | I | I | I | I |
| `rows` | f | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) | I (no witness) |
| `sort` | f | I | I | I | I | I | I | I | I | I | I | I |
| `subtract` | f | I | I | I | I | I | I | I | I | I | I | I |
| `sum` | f | I | I | I | I | I | I | I | I | I | I | I |
| `unique` | f | I | I | I | I | I | I | I | I | I | I | I |
| `values` | f | I | I | I | I | I | I | I | I | I | I | I |
| `words` | f | I | I | I | I | I | I | I | I | I | I | I |
| `zip` | f | I | I | I | I | I | I | I | I | I | I | I |

## Acquisition and reuse of witnesses (list -> int list operators)

| operator | home | store | recall | activated from deduce | activated from decompose-v1 | library filter | checkpoint |
|---|---|---|---|---|---|---|---|
| `concat` | language | stored | ok | ok | ok | passes | ok |
| `d_cons` | deduce | stored | ok | ok | ok | passes | ok |
| `d_drop` | deduce | stored | ok | ok | ok | passes | ok |
| `d_every2` | language | stored (already a memory: duplicate) | ok | ok | ok | passes | ok |
| `d_ifl` | deduce | stored | ok | ok | ok | passes | ok |
| `d_init` | deduce | stored | ok | ok | ok | passes | ok |
| `d_nsort` | language | stored (already a memory: duplicate) | ok | ok | ok | passes | ok |
| `d_scan` | language | stored | ok | ok | ok | passes | ok |
| `d_single` | deduce | stored | ok | ok | ok | passes | ok |
| `d_snoc` | deduce | stored | ok | ok | ok | passes | ok |
| `d_tail` | deduce | stored (already a memory: duplicate) | ok | ok | ok | passes | ok |
| `d_take` | deduce | stored | ok | ok | ok | passes | ok |
| `delta` | language | stored (already a memory: duplicate) | ok | ok | ok | passes | ok |
| `e_filteri` | language | stored | ok | ok | ok | passes | ok |
| `e_filterw` | language | stored | ok | ok | ok | passes | ok |
| `e_fix` | language | stored | ok | ok | ok | passes | ok |
| `e_fold2` | RB:macfac-v1 | rejected: not executable in REI context | unknown operator | unknown operator | ok | rejected: unknown operator | n/a (not stored) |
| `e_fold2h` | RB:macfac-v1 | rejected: not executable in REI context | unknown operator | unknown operator | ok | rejected: unknown operator | n/a (not stored) |
| `e_mapi` | language | stored | ok | ok | ok | passes | ok |
| `e_mapn` | RB:macfac-v1 | rejected: not executable in REI context | unknown operator | unknown operator | ok | rejected: unknown operator | n/a (not stored) |
| `e_mapw` | language | stored | ok | ok | ok | passes | ok |
| `e_scan0` | RB:macfac-v1 | rejected: not executable in REI context | unknown operator | unknown operator | ok | rejected: unknown operator | n/a (not stored) |
| `e_scan2` | language | stored | ok | ok | ok | passes | ok |
| `e_scan2h` | language | stored | ok | ok | ok | passes | ok |
| `flatten` | language | stored | ok | ok | ok | passes | ok |
| `h_filter` | deduce | stored | ok | ok | ok | passes | ok |
| `h_map` | deduce | stored | ok | ok | ok | passes | ok |
| `intersect` | language | stored | ok | ok | ok | passes | ok |
| `reverse` | language | stored (already a memory: duplicate) | ok | ok | ok | passes | ok |
| `sort` | language | stored | ok | ok | ok | passes | ok |
| `unique` | language | stored | ok | ok | ok | passes | ok |
| `values` | language | stored | ok | ok | ok | passes | ok |

## Native execution of witnesses (where installed)

- Python path (operator not native here): 5 operators (d_div, d_floor, lines, lower, words)
- native: 72 operators

## Limits

```
{
 "MAX_NODES": 48,
 "MAX_DEPTH": 9,
 "fuel per execute (node visits)": 256,
 "expansion depth limit": 24,
 "digit-built constant sizes": {
  "0": 2,
  "5": 2,
  "9": 2,
  "10": 5,
  "13": 8,
  "25": 11,
  "37": 11,
  "50": 8,
  "99": 11,
  "100": 11,
  "128": 17,
  "250": 17,
  "999": 20
 }
}
```
