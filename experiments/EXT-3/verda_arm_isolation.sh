#!/usr/bin/env bash
# ARM-ISOLATION (2026-12-22): the single-shot default as two identical arms in one run, and alone, on SM55 and dev83 at equal
# work. Expected: 0 differing rows (experiments/EXT-3/ARM_ISOLATION.md). A harness check, not an experiment: no arm is judged.
# Main session launches on Verda; SMOKE=1 first. Archive root = this branch, plus staged data/ext3/dev_native_all.jsonl
# (SM55 is in the repository). Output: results/arm-isolation/ (exit status 1 if any row differs).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/arm-isolation; [ "${SMOKE:-0}" = 1 ] && OUT=results/arm-isolation-smoke; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
DEV83=data/ext3/dev_native_all.jsonl; ARM=NEW+ALL+M2r+W2
LIM=""; SMK=""; SECS=10; if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 24"; SMK=--smoke; SECS=2; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 data"
test -f "$DEV83"; ls experiments/SM-0/dev/SM0-*-io.json > /dev/null
sha256sum "$DEV83" experiments/SM-0/dev/SM0-*-io.json > "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_arm_isolation tests.test_meta1 tests.test_profiles > "$OUT/unit.log" 2>&1 \
  || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 the default twice in one run, then alone, work ${SECS} s"
run() {
  rm -rf "${OUT:?}/$1"          # rows are appended: never mix with an earlier attempt
  python3 -I experiments/EXT-3/bench_mode.py "$OUT/$1" "${@:2}" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/$1.log" 2>&1 \
    || { tail -n 20 "$OUT/$1.log"; exit 1; }
  tail -n 1 "$OUT/$1.log" | cut -c1-300
}
for K in twin single; do
  A=$ARM; [ "$K" = twin ] && A="$ARM,$ARM@2"
  run "sm55_$K" --io-dir experiments/SM-0/dev --io-glob 'SM0-*-io.json' --arms "$A"
  run "dev83_$K" --tasks "$DEV83" --arms "$A"
done

step "3 comparison"
RC=0; python3 -I experiments/EXT-3/arm_isolation_check.py "$OUT" $SMK || RC=$?
echo "ARM-ISOLATION DONE in $(( ($(date +%s) - T0) / 60 )) min, status $RC"
exit $RC
