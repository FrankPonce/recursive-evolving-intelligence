# ASK-1 pre-test: notes written after the freeze (2026-12-22)

`PLAN.md` stays exactly as frozen at **e71b203**, the commit of the run of record. Notes written after that freeze are
kept here (AGENTS.md rule 5). Nothing here changes the rule or the verdict.

## Runs

**The stopped earlier job.** An earlier job at **4515dcd** was started and stopped after about 5 minutes, with no result
read. It was replaced by **e71b203**, with the same rule plus descriptive tracing.

**The run of record** is e71b203, running since 06:39 on Verda (`rei-build/akp2`) with DETAILED traces on all 24
concepts and every case count and budget.

**Two corrections to `PLAN.md`'s e71b203 addendum,** recorded here and not edited there:
- "still before any run" was not quite right, because the 4515dcd job had already been started (and was stopped unread);
- the tracing did not become a separate step. Commit 44b987e's edit of `PLAN.md` said the frozen run was 4515dcd,
  untraced, with tracing as a later step two. That edit has been reverted.

**`verda_trace.sh`** (44b987e) is a separate descriptive trace job on the same case sets. It is not needed and will not
be launched; it remains only as a fallback if the run of record's step 5 (trace analysis) fails.

## Allowance jitter (audit D6)

META1V2's work bank lives on the one `Rei` per worker, and jobs are dealt from a queue. A solve's effective allowance can
therefore vary by up to about 1 reference s with timing; native is fixing it. This is negligible at 60 s and above. Any
near-miss at 10 s will be reported with this caveat.

## Custodian probe of the two 6-node H12 concepts (local, synthetic inputs, OUTSIDE the rule)

This probe ran on the laptop while the run of record was in progress, without reading any of its results. It used:
- synthetic inputs (lengths 3–10, values 0–99), not the staged io or the run's case sets;
- the default single-shot profile, Python backend, 8 visible and 32 hidden cases.

Findings:
- every operator of the custodian's witness is offered;
- deduce builds the form: one of the two concepts was found at work 60 s, through take with a CONST-1 literal, and the
  program is hidden-exact;
- at work 10 s no strategy found either concept;
- the other concept is missed even at 60 s;
- bidir's own reach on these could not be read: today's recorder does not report a strategy's stop reason or the size it
  reached. The failure profiler session is adding that event.

Provisional labels (low confidence; the run's traces decide):
- the first: right form, too slow at 10 s (search speed rather than missing pieces);
- the second: unresolved.
