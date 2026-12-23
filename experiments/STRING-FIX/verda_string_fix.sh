#!/usr/bin/env bash
# STRING-FIX (2026-12-22): regression of the raw-string encoding fix against main, then the descriptive correction run
# (experiments/STRING-FIX/README.md). Development material only. Main session launches on Verda; SMOKE=1 first.
# Archive root = this branch, plus staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh: data/dev/S0A..S3B-io.json (or
# data/dev9io) and data/ext3/dev_native_all.jsonl. Output: results/string-fix/ (exit status 1 if any row differs).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=$ROOT/results/string-fix; [ "${SMOKE:-0}" = 1 ] && OUT=$ROOT/results/string-fix-smoke; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; ARM=NEW+ALL+M2r+W2
LIM=""; SECS=10; if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 6"; SECS=1; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done; test -f "$DEV83"
sha256sum "$IO"/S*-io.json "$DEV83" experiments/ARGCOMP-1/tasks/eval.jsonl experiments/CS-1/tasks/eval.jsonl | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_lang_str tests.test_seqtypes tests.test_argcompose tests.test_cs1 tests.test_profiles > "$OUT/unit.log" 2>&1 \
  || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 baseline tree: the same files except main's rei/lang_str.py"
BASE="$ROOT/../string-fix-base"; rm -rf "$BASE"; mkdir -p "$BASE"
tar -C "$ROOT" --exclude=./results --exclude=./.git -cf - . | tar -C "$BASE" -xf -
cp experiments/STRING-FIX/baseline/lang_str.py.txt "$BASE/rei/lang_str.py"
diff -rq --exclude=results --exclude=.git --exclude=__pycache__ "$ROOT" "$BASE" | tee "$OUT/tree_diff.txt" || true
[ "$(wc -l < "$OUT/tree_diff.txt")" = 1 ]

step "3 regression, work ${SECS} s"
for T in base fix; do
  D=$ROOT; [ "$T" = base ] && D=$BASE
  run() { ( cd "$D" && python3 -I experiments/EXT-3/bench_mode.py "$OUT/${T}_$1" "${@:2}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM ) > "$OUT/${T}_$1.log" 2>&1; tail -n 1 "$OUT/${T}_$1.log" | cut -c1-300; }
  run dev592 --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'
  run dev83 --tasks "$DEV83"
  run sm55 --io-dir experiments/SM-0/dev --io-glob 'SM0-*-io.json'
done

step "4 correction run (descriptive): the four affected string tasks, six arms"
python3 -I experiments/STRING-FIX/compare.py --tasks "$OUT/string_tasks.jsonl"
REI_EDUCATED_ARGCOMPOSE=0 python3 -I experiments/ARGCOMP-1/run.py "$OUT/strings" --tasks "$OUT/string_tasks.jsonl" --secs "$SECS" --workers 4 > "$OUT/strings.log" 2>&1
tail -n 2 "$OUT/strings.log"

step "5 comparison"
RC=0; python3 -I experiments/STRING-FIX/compare.py "$OUT" || RC=$?
echo "STRING-FIX DONE in $(( ($(date +%s) - T0) / 60 )) min, status $RC"
exit $RC
