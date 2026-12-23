#!/usr/bin/env bash
# NATIVE-CORE, one build-and-test round: compiler, unit tests, comparisons with Python. No staged data, no timing for the gate.
# It goes on after a failure where that makes sense and collects every error, so that one round shows them all.
# Ubuntu, root, 4 vCPU, under 10 minutes. From the root of an archive or checkout: bash experiments/NATIVE-CORE/verda_build_test.sh
# Result: results/native-core-build/ : summary.txt, ALL-ERRORS.log (complete compiler output and every failed test), single logs.
# Exit 0 only if everything passed.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; OUT="$ROOT/results/native-core-build"
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT/tests"; ERR="$OUT/ALL-ERRORS.log"; : > "$ERR"; FAILED=0; T0=$(date +%s)
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONPATH PYTHONHASHSEED || true
say() { echo "[$(( $(date +%s) - T0 )) s] $*" | tee -a "$OUT/summary.txt"; }
fail() { FAILED=1; say "FAILED: $1"; { echo; echo "######## $1"; cat "$2"; } >> "$ERR"; }
finish() { [ "$FAILED" = 0 ] && say "ALL PASSED" || { say "SOMETHING FAILED, all errors: $ERR"; tail -c 6000 "$ERR"; }; exit "$FAILED"; }

{ cat .git_archival.txt 2>/dev/null; lscpu | grep 'Model name'; nproc; python3 --version; } > "$OUT/env.txt" 2>&1

# 1 tools
export DEBIAN_FRONTEND=noninteractive
for i in $(seq 1 24); do
  { apt-get update -qq && apt-get install -y -qq python3-venv python3-dev build-essential curl; } > "$OUT/tools.log" 2>&1 && break; sleep 5
done
[ -x "$HOME/.cargo/bin/cargo" ] || curl -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal >> "$OUT/tools.log" 2>&1
. "$HOME/.cargo/env" 2>> "$OUT/tools.log"
[ -x /opt/v/bin/maturin ] || { python3 -m venv /opt/v && /opt/v/bin/pip install -q "maturin>=1.7,<2"; } >> "$OUT/tools.log" 2>&1
{ [ -x /opt/v/bin/maturin ] && cargo --version; } >> "$OUT/tools.log" 2>&1 || { fail "tools" "$OUT/tools.log"; finish; }
say "tools ready"

# 2 compiler: the check first, on every target, with its complete output; then the build that the tests load
export PYO3_PYTHON=/opt/v/bin/python
(cd native/rei_native && cargo check --all-targets --locked) > "$OUT/cargo_check.log" 2>&1 && say "cargo check passed, $(grep -c '^warning' "$OUT/cargo_check.log") lines with warnings" || fail "cargo check" "$OUT/cargo_check.log"
BUILT=0
if [ "$FAILED" = 0 ]; then
  rm -rf native/rei_native/dist native/rei_native/target/pyimport
  if (cd native/rei_native && /opt/v/bin/maturin build --release -o dist -i /opt/v/bin/python && mkdir -p target/pyimport \
      && python3 -c "import glob, zipfile; zipfile.ZipFile(glob.glob('dist/*.whl')[0]).extractall('target/pyimport')") > "$OUT/build.log" 2>&1
  then BUILT=1; say "build passed"; else fail "build" "$OUT/build.log"; fi
fi

# 3 tests, 4 at a time, each file in its own process. Without a build the native ones skip and the Python side is still tested.
TESTS="test_old_text_writer test_native_text test_native_meter test_native_run test_mh2 test_meta1 test_cover test_portfolio test_phase_accounting test_specgap test_whymissed test_const_compose test_induce_sm test_onerei test_value_pool test_native_nc2 test_neuro_c2 test_stage_pools test_native_row_pools test_native_lookup test_native_after_work_mode test_build_table test_big_units test_backend test_import_order test_seq_limits test_v7 test_work test_multihyp test_provenance test_records"
export OUT
printf '%s\n' $TESTS | xargs -P 4 -I{} bash -c 'timeout 400 python3 -m unittest -v tests.{} > "$OUT/tests/{}.log" 2>&1; echo $? > "$OUT/tests/{}.exit"'
for t in $TESTS; do
  if [ "$(cat "$OUT/tests/$t.exit" 2>/dev/null)" = 0 ]; then say "$t: $(tail -n 1 "$OUT/tests/$t.log"), $(grep -E '^Ran ' "$OUT/tests/$t.log")"; else fail "$t (exit $(cat "$OUT/tests/$t.exit" 2>/dev/null))" "$OUT/tests/$t.log"; fi
done
for t in test_old_text_writer test_native_text test_native_meter test_native_run; do
  if [ "$BUILT" = 1 ] && grep -q skipped "$OUT/tests/$t.log"; then fail "$t skipped tests although a build is there" "$OUT/tests/$t.log"; fi
done

grep -oh 'ORDER counters.*' "$OUT/tests/test_native_meter.log" | tee -a "$OUT/summary.txt" || true

# 4 for information only: microseconds per call, Python and Rust
if [ "$BUILT" = 1 ]; then python3 experiments/NATIVE-CORE/per_call.py > "$OUT/per_call.txt" 2>&1 && tee -a "$OUT/summary.txt" < "$OUT/per_call.txt" || fail "per_call.py" "$OUT/per_call.txt"; fi

# 5 for information only: COMPOSE-1 and NEURO-C2 with 20 s of real time, Python and Rust pools (at most 3 minutes, both stages at once)
if [ "$BUILT" = 1 ]; then
  PIDS=()
  for s in compose neuro; do timeout 240 python3 experiments/NATIVE-CORE/stage_times.py 20 $s > "$OUT/stage_times_$s.jsonl" 2> "$OUT/stage_times_$s.err" & PIDS+=($!); done
  i=0; for s in compose neuro; do wait "${PIDS[$i]}" || fail "stage_times.py $s" "$OUT/stage_times_$s.err"; i=$((i+1)); cat "$OUT/stage_times_$s.jsonl" | tee -a "$OUT/summary.txt"; done
fi
finish
