#!/usr/bin/env bash
# BUDGET-60 (PLAN.md): today's default at 10 and 60 reference seconds. SMOKE=1 first. Totals only are committed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
if [ "${SMOKE:-0}" = 1 ]; then OUT="$ROOT/results/budget-60-smoke"; LIM=(--limit 4); LO=1; HI=2; else OUT="$ROOT/results/budget-60"; LIM=(); LO=10; HI=60; fi
[ ! -e "$OUT" ] || { echo "$OUT exists (one run)"; exit 1; }
mkdir -p "$OUT"
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
sha256sum data/dev/S*-io.json data/ext3/dev_native_all.jsonl > "$OUT/data_sha256.txt"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
{ lscpu | grep 'Model name'; python3 --version; echo "workers $W"; } | tee "$OUT/env.txt"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$ROOT/data/dev" --dev83 "$ROOT/data/ext3/dev_native_all.jsonl" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
for s in "$LO" "$HI"; do echo "=== $(date -u +%H:%M) work $s"
  python3 experiments/EXT-3/bench_mode.py "$OUT/w$s" --tasks "$OUT/tasks/all.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$s" --backend native3 \
    --workers "$W" --no-compile > "$OUT/w$s.log" 2>&1 || { tail -n 15 "$OUT/w$s.log"; exit 1; }
  tail -n 1 "$OUT/w$s.log" | cut -c1-300; done
echo "=== done"
