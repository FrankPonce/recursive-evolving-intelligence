#!/usr/bin/env bash
# POOL-SIGN screen (2026-12-22): the single-shot default with element pools sampled on negative values too (extra POOLSIGN)
# against the default, equal work. Frozen rule: experiments/POOL-SIGN/PREREG.md, one iteration. Development material only.
# Main session launches on Verda; SMOKE=1 first. Archive root = this branch, plus staged data as
# experiments/SEQ-DEFAULT/verda_seq_screen.sh: data/dev/S0A..S3B-io.json (or data/dev9io), data/ext3/dev_native_all.jsonl.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/pool-sign; [ "${SMOKE:-0}" = 1 ] && OUT=results/pool-sign-smoke; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; ARMS=NEW+ALL+M2r+W2,NEW+ALL+M2r+W2+POOLSIGN
LIM=""; SECS=10; if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 6"; SECS=1; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done; test -f "$DEV83"
sha256sum "$IO"/S*-io.json "$DEV83" data/cross1/strings_dev.jsonl experiments/POOL-SIGN/tasks/signed.jsonl | tee "$OUT/data_sha256.txt"
grep -q 69c4426df58f8528324c3dda5d1d1acb10e08d2c03a1aaed74942186599713b2 "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_poolsign tests.test_profiles tests.test_import_order tests.test_work tests.test_lang_str tests.test_argcompose > "$OUT/unit.log" 2>&1 \
  || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 screen, work ${SECS} s, both arms"
run() { python3 -I experiments/EXT-3/bench_mode.py "$OUT/$1" "${@:2}" --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/$1.log" 2>&1; tail -n 1 "$OUT/$1.log" | cut -c1-300; }
run dev592 --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'
run dev83 --tasks "$DEV83"
run sm55 --io-dir experiments/SM-0/dev --io-glob 'SM0-*-io.json'
run strings --tasks data/cross1/strings_dev.jsonl --no-compile
run signed --tasks experiments/POOL-SIGN/tasks/signed.jsonl

step "3 summary (frozen rule)"
python3 -I experiments/POOL-SIGN/summary.py "$OUT"
echo "POOL-SIGN DONE in $(( ($(date +%s) - T0) / 60 )) min"
