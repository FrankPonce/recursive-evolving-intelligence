# SM-0: state-machine development families and headroom screen

Design: `docs/research/sm-0-proposal.md`. Result: `RESULT.md` (on dev-v1). Follow-up: `docs/research/sm-1-prereg.md`, `experiments/SM-1/`. Development material only; nothing sealed is read.

| file | what it does |
|---|---|
| `machines.py` | machine families as plain data (`delta`, `lam`, start 0), canonical relabeling, minimization, canonical plans; `dev_machines()` = the 13 dev machines (fixed seeds) |
| `tasks.py` | conversion to REI tasks `{id, level, cases, hidden, sm}` in five formats (T, P, O, C1, C2); `GEN_VERSION` 1 or 2 |
| `dev/SM0-D{1..6}-io.json`, `-src.json` | the development families, **generator v2** (SM-1's material: P/O 24 visible cases, hidden deduplicated on the converted input); `python -I tasks.py` |
| `dev-v1/` | generator v1, the material SM-0 screened (`python -I tasks.py --v1` rewrites it byte-identically); before/after counts in `gen_v2_counts.json` |
| `refs.py` | expressibility: smallest verified reference program per task in the current language, binding caps (nodes, depth, fuel), and two measured representation variants (CONST-1 literals, table literal) |
| `prims.py` | PROTOTYPE `e_bfs`, used only by `refs.py` to size planning references; never installed in REI's solver |
| `screen.py` | the headroom screen: REI's default core, fixed pre-task state, one `exam()` per task, v7 work allowance (1× = 10 reference s, 4× diagnostic); `--native` = GATE-0's native3 switch set |
| `diag.py` | evaluator-side: LANG-2b `synthesize` (pinned MBX commit `17ad059`, loaded read-only with `git show`) on supervised rows of T and C1; exact identifiability of the visible evidence for P and O |
| `analyze.py` | applies the proposal's go rule (6.2) and failure classification (6.3), as committed before the screen was read |
| `verda_sm0.sh` | LF; `smoke` / `full` / `diag` on Verda (native3, 8 workers). `diag.py` needs the git history (it reads `rei/induce.py` from a commit) |

Local reproduction (Python 3.12; at most 2 workers on the laptop):

```
py -3.12 -I experiments/SM-0/tasks.py
py -3.12 -I experiments/SM-0/refs.py experiments/SM-0/results_refs.json
py -3.12 -I experiments/SM-0/screen.py experiments/SM-0/results/screen1x --scales 1 --workers 2
py -3.12 -I experiments/SM-0/screen.py experiments/SM-0/results/screen4x --scales 4 --workers 2
py -3.12 -I experiments/SM-0/diag.py experiments/SM-0/results_diag.json
py -3.12 -I experiments/SM-0/analyze.py experiments/SM-0/results_analysis.json
```
