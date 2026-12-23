# NATIVE-CORE follow-up gate: PASS (job nf2, commit 848ca00, 2026-12-23)

Rule: [FOLLOWUP.md](FOLLOWUP.md). Output: [followup.md](results/followup/followup.md).

- **Verdict: PASS**, all nine checks.
- Single shot: 259 right / 10 wrong of 724, every row equal to main's of job ng1 in all fields but the clock.
- Lifelong with contexts: 320 rows per run, equal over workers, hash seeds and a cut. ONE REI: 150 rows, Rust by default equal to the Python path.
- Unit tests: 1,253 run in 188 modules. One module fails, `engine/tests/test_eh2a1.py`, which also failed on main in job ng1.
- The first gate's NO VERDICT ([RESULT.md](RESULT.md)) stays as recorded.

Limits: this gate measured no wall time; the savings are those of the first gate. The fix of the real-time overrun with Rust pools is still not measured, so Python pools stay the default under real time.
