# Rebuilding the verifier model used by the default (added 2026-12-22)

MH2V, in the single-shot default, ranks with `rei/verifier_model.json`. Its generator and trainer were only on
`claude/verifier-p3` (44a7d8d); they are now here as files: `families.py`, `gen.py`, `train.py`, `summary.py` and
`verda_verifier.sh`. Source: `docs/audit/2026-12-22-full-audit.md`, D18.

**Checked 2026-12-22:** `train.py` on the saved rows of run 1 gives `rei/verifier_model_v1.json` byte for byte
(sha256 `a0ca5a5a…`, about 2 s on the laptop):

    py -3.12 experiments/VERIFIER/train.py <rows>/gen10 <rows>/gen30 --out <new file>

Always pass `--out`: without it the trainer overwrites the shipped model.

| input rows (outside git, `D:\Repos\rei-build\ver1\out\results\verifier\`) | tasks | files | sha256 of the files joined in name order |
|---|---|---|---|
| `gen10` (work 10 s) | 6,000 | 16 | `919a58cf77f9f028a923b838c59a1de9305bf4477efba459573e990dfe418c50` |
| `gen30` (work 30 s) | 1,500 | 16 | `e9496e00640b67bc11bc491be90986910218948cc3ddf30b64a5971a3bb2f1a0` |

**The shipped model is v2:** v1 with the same weights, `MARGIN` and `TAU`, plus `abstain_scope: contested`,
`derived_from` and a new `version` (`PREREG2.md`). No script made that edit; the difference was checked field by field.

**Not reproducible from main:** the rows. `gen.py` uses the single-shot extra `VERIFIER`, which main does not have, so it
runs only on `claude/verifier-p3`. `verda_verifier.sh` also needs that branch (`tests/test_verifier.py`). The rows were not regenerated, and they exist in one place, on the owner's PC.

Hashes of every learned model are in `data/MODELS.json`, checked by `tests/test_records.py`.
