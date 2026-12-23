#!/usr/bin/env bash
# ASK-RETRY (experiments/ASK-RETRY/PLAN.md; decision fixed before any run): of the dev592 tasks today's default fails at
# work 10 s, how many open at work 60 s (all) and 600 s (a seeded random 50)? Development material. Main session
# launches on a Verda CPU machine; SMOKE=1 first (tiny budgets, separate folder).
# Archive root = claude/ask-retry at the freeze commit (based on audit-candidate 6a1a258), plus staged data, NEVER in git:
#   data/dev/S0A..S3B-io.json (or data/dev9io)   dev592 io (visible + hidden cases)
# Steps (results/ask-retry/; only aggregates are committed):
#   1 native build; unit gate (tests.test_ask_retry, tests.test_provenance)
#   2 base: dev592, arm NEW+ALL+M2r+W2, work 10 s, native3, --no-compile
#   3 select: failed set from the base rows; seeded sample of 50 (seed 20261222)
#   4 retry-60: every failed task at work 60 s
#   5 retry-600: the sample at work 600 s
#   6 summary (counts only) and the decision
# Usage (archive root): SMOKE=1 bash experiments/ASK-RETRY/verda_ask_retry.sh ; then bash experiments/ASK-RETRY/verda_ask_retry.sh
# Commit only: summary.json sample600_ids.txt env.txt data_sha256.txt unit.log run.log (rows and task files: never)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/ask-retry; [ "${SMOKE:-0}" = 1 ] && OUT=results/ask-retry-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2; RT="python3 -I experiments/ASK-RETRY/retry.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_ARM \
  REI_ORACLE2_FAMILIES REI_OBSERVE REI_BACKEND || true
if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 24"; B0=1; B1=2; B2=3; else LIM=""; B0=10; B1=60; B2=600; fi

step "0 data (hashes only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_ask_retry tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

set -f
step "2 base: dev592 at work ${B0} s"
rm -rf "$OUT/base"
$BM "$OUT/base" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$B0" --backend native3 \
  --workers "$W" --no-compile $LIM > "$OUT/base.log" 2>&1
tail -n 1 "$OUT/base.log"

step "3 select the failed set and the seeded sample"
$RT select "$OUT/base" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --out "$OUT/sel"
cp "$OUT/sel/sample600_ids.txt" "$OUT/sample600_ids.txt"

step "4 retry: every failed task at work ${B1} s"
rm -rf "$OUT/r60"
$BM "$OUT/r60" --tasks "$OUT/sel/failed.jsonl" --arms $ARM --budget "work:$B1" --backend native3 --workers "$W" \
  --no-compile > "$OUT/r60.log" 2>&1
tail -n 1 "$OUT/r60.log"

step "5 retry: the sample at work ${B2} s"
rm -rf "$OUT/r600"
$BM "$OUT/r600" --tasks "$OUT/sel/sample600.jsonl" --arms $ARM --budget "work:$B2" --backend native3 --workers "$W" \
  --no-compile > "$OUT/r600.log" 2>&1
tail -n 1 "$OUT/r600.log"
set +f

step "6 summary (counts only)"
$RT summary "$OUT/base" "$OUT/r60" "$OUT/r600" --sample "$OUT/sample600_ids.txt" --json "$OUT/summary.json" > "$OUT/summary.log" 2>&1 \
  || { tail -n 30 "$OUT/summary.log"; exit 1; }
python3 -I -c "import json; s = json.load(open('$OUT/summary.json')); print(json.dumps(s['integrity'])); print(json.dumps(s['retry60_failed'])); print(json.dumps(s['sample50_at_600s'])); print(s['decision'])"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
