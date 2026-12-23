# LANG-2b Stage A: custodian run notes (frozen before results)

Preregistration: `docs/research/lang-2b-prereg.md` at 08db703 (MBX branch). Gate: one joint verdict on
T = T_F ∪ T_DEV (prereg §4, §5.1). Files stay in the custodian area (`D:\automata-eval\ctx1b\classify\`); only
digests and counts leave it.

## Target set T (frozen 2026-12-20, before Stage A was launched)

| file | entries | sha256 |
|---|---|---|
| `T_F.json` | 9 | ad31e5b74199cd14551e223ea0301a100277a81a7aa56b62751eba141a1cf33d |
| `T_DEV.json` | 4 | 7ea33701342402538c8af78806a2b83f64645b3bcf3488edd3015c58bcd5084b |
| `CAT_T.json` (optional category map) | 13 | 583e7c37d099b79750332d4a261a8f15750a41e7f5339f3c9ca4417c557fdc2b |

|T| = 13 (≥ 10, so the sample rule is met).

**Definition used.** A concept is in T if it is never held in the A0/S0 trunks, reached by neither CPS nor CPS-FULL,
and has a CLASSIFY-V verified witness (visible and hidden correct) under the original caps, without A2 probe operators
(which are not in REI's language).

- **T_F:** v2b verification of the original program set (`v2b_rows_F.jsonl`). 9 of 18 unreached concepts are
  verified, none of them using A2.
- **T_DEV:** a new blind DEV CLASSIFY plus CLASSIFY-V. A fresh Sonnet classifier used the corrected brief v3 on
  all 24 DEV concepts, then got one pass/fail revision round (no outputs shown), as on F.
  - First pass: 20 of 24 verified.
  - Revision of the 4 failures: 0 of 4 verified.
  - Unreached DEV concepts: 8, of which 5 have a verified witness. 1 uses an A2 probe operator and is excluded, for
    consistency with T_F. That leaves 4.
- **CAT_T:** CLASSIFY primary label per target (F: majority of runs 1-3; DEV: the single run). WINDOW 6,
  FILTER_PRED 2, MAP_ARITH 2, STRUCTURAL 2, INDEX_SIMPLE 1.

## Recorded deviations

1. **DEV CLASSIFY:** one classifier run, not two plus a tie-break. T depends only on CLASSIFY-V verification; the
   labels feed only the optional category spread. MBX agreed.
2. **A2 exclusion:** stated above. It is applied identically to both materials; no T_F entry was affected.

## Run

The archive is the MBX branch at 3e57158 (the arms are unchanged at 59419eb; only the gate script changed), with the
CPS-FULL data layout. It ran on Verda via `bash experiments/LANG-2b/verda_lang2b_stageA.sh`. The gate is run by the
custodian with `stage_a_gate.py` at 59419eb, using `--targets T_F.json,T_DEV.json --categories CAT_T.json`.

## Harness deviation (recorded before any arm result was seen)

The first launch (04:47) stopped at the check gate. The I1 real-material smoke on 2 F concepts passed, but
`python3 -I -m unittest tests.test_induce` failed on Linux ("No module named 'tests'": `-I` drops the working
directory from `sys.path`). No arm ran. The relaunch changed only that one line in the archive copy (to
`python3 -m unittest tests.test_induce`); everything else is byte-identical to 3e57158. MBX has been asked to apply
the same fix on its branch.
