# Erratum: the single-shot shares in DIAGNOSIS.md were measured in a reduced language (2026-12-22)

`profile_solve.py` (modes `default`, `ssbase`, `relevant`) and `sample_solve.py` are meant to show a normal single-shot solve. In mode `default`, and always in
`sample_solve.py`, they call `Rei.solve` without entering `solver.language()`. The operator tables then miss the index and window operators (`d_nsort`, `e_mapi`,
`e_mapw`, `e_filteri` and others) and REI's extras. Every scoreboard run has them.

| part of DIAGNOSIS.md | status |
|---|---|
| "Python against Rust in a normal solve": 18 / 82 % on dev592, 13 / 87 % on text; 4 to 64 % per task | **not valid for REI as scored** |
| "Where the Python time goes": NEURO-C2 25 / 6 %, kernel lookup 12 / 13 %, JSON 11 / 10 % | **not valid for REI as scored** |
| "about 40,000 executions per dev592 task", "up to about a tenth of every solve", "1.3 times on dev592" | follow from the two rows above: **not valid** |
| cost of one lookup (8 to 11 µs) and of one native execution (about 6 µs) | order of magnitude stands; the tables are larger in the full language |
| procedure bodies: the answer, the four suspects, the lifelong profile (58 % Rust), what remains after the repair | **not affected**: modes other than `default` enter the full language |

The replacement is `../PY-TO-RUST/`: the production harnesses themselves are profiled, and `rei.bench.require_language()` stops a timing script that runs outside the full language.
The original files stay as they were.
